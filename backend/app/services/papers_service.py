"""
Papers service — orchestrates fetching from multiple sources, merging,
deduplication, and storage.

Design:
    - `fetch_and_store(faculty_id, sources)` fetches from each requested
      source in parallel, merges duplicates, and upserts to the
      `publications` collection.
    - Cache: if all requested sources were fetched within CACHE_TTL_HOURS,
      we skip the network unless `force=True`.
    - Idempotency: upserts match on **normalized** DOI or (normalized
      title + year with ±1 year tolerance), so re-fetching never creates
      duplicates even if the sources return the DOI/title with different
      casing or whitespace.
    - Joint authorship is classified by name-matching against the tracked
      faculty list (`joint_detector`), not by affiliation parsing.
"""

import asyncio
import re
import time
from datetime import datetime, timedelta, timezone

from bson import ObjectId

from app.core.database import get_collection
from app.services.fetchers import orcid
from app.services.papers_merger import merge_papers
from app.services.joint_detector import build_faculty_index, classify_paper
from app.core.faculty_order import faculty_sort_key
from app.utils.logger import get_logger
from app.utils.helpers import utc_now

logger = get_logger(__name__)

CACHE_TTL_HOURS = 24

# Supported sources: ORCID is always fetched
ALLOWED_SOURCES = {"orcid", "scopus", "wos", "google_scholar"}

# Grouping identity key for "Group by Paper" (Phase 1)
# Phase 0 audit confirmed: 685/700 docs have normalized_title, 54 have null year.
# Using title|year (DOI only exists on 49/700 docs so it cannot be primary).
GROUP_KEY = {
    "$concat": [
        {"$ifNull": ["$normalized_title", {"$toLower": {"$ifNull": ["$title", ""]}}]},
        "|",
        {"$toString": {"$ifNull": ["$year", "unknown"]}},
    ]
}


# ----------------------------------------------------------------------
# Normalization helpers (used for idempotent upserts)
# ----------------------------------------------------------------------
def _normalize_doi(doi: str | None) -> str | None:
    """Lowercase, strip https://doi.org/ prefix, trim whitespace."""
    if not doi:
        return None
    d = str(doi).strip().lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return d or None


def _normalize_title(title: str | None) -> str:
    """Lowercase + collapse whitespace + strip punctuation for robust matching."""
    if not title:
        return ""
    t = str(title).lower()
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


# ----------------------------------------------------------------------
# Author Deduplication (Fuzzy Matching)
# ----------------------------------------------------------------------
import difflib

def _parse_author_name(name: str) -> tuple[str, set[str]]:
    """
    Extract surname and initials for fuzzy comparison.
    """
    if not name:
        return "", set()
        
    # Remove titles (Dr., Prof., etc.) and punctuation
    clean = re.sub(r"^(dr|prof|professor|mr|mrs|ms)\.?\s+", "", str(name).strip(), flags=re.IGNORECASE)
    clean = re.sub(r"[^\w\s]", "", clean).strip()
    
    parts = clean.split()
    if not parts:
        return "", set()
        
    if len(parts) == 1:
        return parts[0].lower(), set()
        
    surname = parts[-1].lower()
    initials = {p[0].lower() for p in parts[:-1] if p}
    return surname, initials


def _is_same_author(name1: str, name2: str) -> bool:
    """
    Safely checks if two authors are the same person using String Similarity.
    This prevents 'A Khan' from matching 'A Ahmed'.
    """
    s1, i1 = _parse_author_name(name1)
    s2, i2 = _parse_author_name(name2)
    
    if not s1 or not s2:
        return False
        
    # 1. Surnames MUST be at least 85% similar (catches Gaurkhede/Gourkhede)
    similarity = difflib.SequenceMatcher(None, s1, s2).ratio()
    if similarity < 0.85:
        return False
        
    # 2. Initials MUST overlap
    if not i1 or not i2:
        return i1 == i2
    return bool(i1 & i2)


def _dedup_authors(authors: list[str]) -> list[str]:
    """
    Deduplicate an author list using the safe fuzzy matching.
    """
    if not authors:
        return []
    cleaned = []
    for a in authors:
        if not a:
            continue
        # If it's not a duplicate, add it
        if not any(_is_same_author(a, kept) for kept in cleaned):
            cleaned.append(a.strip())
    return cleaned


# ----------------------------------------------------------------------
# Cache freshness
# ----------------------------------------------------------------------
def _is_cache_fresh(faculty_doc: dict, sources: set[str]) -> bool:
    """Cache is fresh if ALL requested sources were fetched within TTL."""
    ts_map = faculty_doc.get("papers_fetched_at_by_source") or {}
    if not ts_map:
        return False

    now = datetime.now(timezone.utc)
    for s in sources:
        raw = ts_map.get(s)
        if not raw:
            return False
        try:
            ts = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except Exception:
            return False
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if (now - ts) >= timedelta(hours=CACHE_TTL_HOURS):
            return False
    return True


# ----------------------------------------------------------------------
# Source resolution
# ----------------------------------------------------------------------
def _resolve_sources(faculty: dict, requested: list[str] | None) -> list[str]:
    """
    Return the list of sources to fetch, filtered by:
        - What's in ALLOWED_SOURCES
        - What identifiers the faculty actually has
    Defaults to ORCID only when no `requested` is provided.
    """
    ids = faculty.get("identifiers") or {}
    have: set[str] = set()
    if ids.get("orcid_id"):
        have.add("orcid")
    if ids.get("scopus_author_id"):
        have.add("scopus")
    if ids.get("wos_author_id"):
        have.add("wos")
    if ids.get("google_scholar_id"):
        have.add("google_scholar")

    if requested:
        wanted = {s for s in requested if s in ALLOWED_SOURCES}
    else:
        wanted = {"orcid"}

    return sorted(have & wanted)


# ----------------------------------------------------------------------
# Faculty index for joint classification
# ----------------------------------------------------------------------
async def _load_faculty_index():
    """
    Build the joint-publication classifier index from all active faculty names.
    Called once per fetch.
    """
    faculty_col = get_collection("faculty")
    names: list[str] = []
    async for f in faculty_col.find({"deleted_at": None}, {"name": 1}):
        n = f.get("name")
        if n:
            names.append(n)
    return build_faculty_index(names)


# ----------------------------------------------------------------------
# Fetch + merge + store
# ----------------------------------------------------------------------
async def fetch_and_store(
    faculty_id: str,
    sources: list[str] | None = None,
    force: bool = False,
) -> dict:
    """Fetch papers for one faculty from one or more sources, merge, store."""
    faculty_col = get_collection("faculty")
    papers_col = get_collection("publications")

    # ---- Load faculty ----
    try:
        oid = ObjectId(faculty_id)
    except Exception:
        return {
            "faculty_id": faculty_id, "faculty_name": None,
            "cached": False, "total": 0, "inserted": 0, "updated": 0,
            "sources_used": [], "status": "failed",
            "error": "Invalid faculty id",
        }

    faculty = await faculty_col.find_one({"_id": oid})
    if not faculty:
        return {
            "faculty_id": faculty_id, "faculty_name": None,
            "cached": False, "total": 0, "inserted": 0, "updated": 0,
            "sources_used": [], "status": "failed",
            "error": "Faculty not found",
        }

    faculty_name = faculty.get("name", "Unknown")
    ids = faculty.get("identifiers") or {}

    # ---- Resolve sources ----
    sources_to_fetch = _resolve_sources(faculty, sources)
    if not sources_to_fetch:
        return {
            "faculty_id": faculty_id, "faculty_name": faculty_name,
            "cached": False, "total": 0, "inserted": 0, "updated": 0,
            "sources_used": [], "status": "partial",
            "error": "No usable identifiers for the requested sources",
        }

    # ---- Cache check ----
    if not force and _is_cache_fresh(faculty, set(sources_to_fetch)):
        existing = await papers_col.count_documents({"faculty_id": faculty_id})
        return {
            "faculty_id": faculty_id,
            "faculty_name": faculty_name,
            "cached": True,
            "total": existing,
            "inserted": 0,
            "updated": 0,
            "sources_used": sources_to_fetch,
            "status": "success",
            "error": None,
            "per_source_errors": {},
        }

    # ---- Dispatchers (one per source) ----
    async def run_orcid():
        return await orcid.fetch_papers(ids.get("orcid_id"))

    async def run_scopus():
        from app.services.fetchers import scopus as scopus_fetcher
        if not hasattr(scopus_fetcher, "fetch_papers"):
            return {
                "status": "partial",
                "error": "Scopus papers not implemented yet",
                "items": [],
            }
        return await scopus_fetcher.fetch_papers(
            ids.get("scopus_author_id"),
            ids.get("orcid_id"),
        )

    async def run_wos():
        from app.services.fetchers import wos as wos_fetcher
        if not hasattr(wos_fetcher, "fetch_papers"):
            return {
                "status": "partial",
                "error": "WoS papers not implemented yet",
                "items": [],
            }
        return await wos_fetcher.fetch_papers(
            ids.get("wos_author_id"),
            ids.get("orcid_id"),
        )

    async def run_gs():
        from app.services.fetchers import google_scholar as gs_fetcher
        if not hasattr(gs_fetcher, "fetch_papers"):
            return {
                "status": "partial",
                "error": "GS papers not implemented yet",
                "items": [],
            }
        return await gs_fetcher.fetch_papers(ids.get("google_scholar_id"))

    dispatchers = {
        "orcid": run_orcid,
        "scopus": run_scopus,
        "wos": run_wos,
        "google_scholar": run_gs,
    }

    tasks = {
        s: asyncio.create_task(dispatchers[s]())
        for s in sources_to_fetch
    }

    # ---- Await each source, collect papers ----
    per_source_errors: dict[str, str] = {}
    all_papers: list[dict] = []

    for src, task in tasks.items():
        try:
            res = await task
        except Exception as e:
            logger.exception(f"[Papers] {src} fetcher raised")
            res = {"status": "failed", "error": str(e), "items": []}

        items = res.get("items") or []
        for it in items:
            it["source"] = src
        all_papers.extend(items)

        if res.get("status") != "success":
            per_source_errors[src] = res.get("error") or res.get("status")

        logger.info(f"[Papers] {src} → {len(items)} papers")

    # ---- Merge duplicates across sources ----
    merged = merge_papers(all_papers)

    # ---- Build faculty index for joint classification ----
    faculty_index = await _load_faculty_index()

    # ---- Upsert to DB ----
    now = utc_now()
    inserted = 0
    updated = 0

    for item in merged:
        # ---- Clean the authors before classification ----
        cleaned_authors = _dedup_authors(item.get("authors") or [])
        joint = classify_paper(cleaned_authors, faculty_index)

        doc = {
            "faculty_id": faculty_id,
            "faculty_name": faculty_name,
            "sources": item.get("sources") or [],
            "per_source": item.get("per_source") or {},
            "title": item.get("title") or "",
            "authors": cleaned_authors,  # <--- CLEANED HERE
            "year": item.get("year"),
            "date": item.get("date"),
            "journal": item.get("journal"),
            "work_type": item.get("work_type"),
            "contributors": item.get("contributors") or [],
            "doi": item.get("doi"),
            "issn": item.get("issn") or [],
            "isbn": item.get("isbn") or [],
            "wos_uid": item.get("wos_uid"),
            "scopus_eid": item.get("scopus_eid"),
            "pubmed_id": item.get("pubmed_id"),
            "source_url": item.get("source_url"),
            "fetched_at": now,
            # -------- joint classification --------
            "is_any_joint": joint["is_any_joint"],
            "is_internal_joint": joint["is_internal_joint"],
            "is_external_joint": joint["is_external_joint"],
            "is_single_author": joint["is_single_author"],
            "has_no_authors": joint["has_no_authors"],
            "matched_faculty": joint["matched_faculty"],
            "external_authors": joint["external_authors"],
        }

        # Store normalized fields for idempotent matching
        doc["normalized_doi"] = _normalize_doi(doc.get("doi"))
        doc["normalized_title"] = _normalize_title(doc.get("title"))

        # ---- Step 1: find an existing doc for this paper ----
        existing = None

        if doc["normalized_doi"]:
            existing = await papers_col.find_one({
                "faculty_id": faculty_id,
                "normalized_doi": doc["normalized_doi"],
            })

        if not existing and doc["normalized_title"]:
            year = doc.get("year")
            year_clause = [year]
            if isinstance(year, int):
                year_clause = [year - 1, year, year + 1]
            existing = await papers_col.find_one({
                "faculty_id": faculty_id,
                "normalized_title": doc["normalized_title"],
                "year": {"$in": year_clause},
            })

        # ---- Step 2: merge or insert ----
        if existing:
            merged_sources = sorted(
                set(existing.get("sources") or []) | set(doc["sources"])
            )
            old_per_source = existing.get("per_source") or {}
            merged_per_source = {**old_per_source, **doc.get("per_source", {})}

            update_fields: dict = {
                "sources": merged_sources,
                "per_source": merged_per_source,
                "fetched_at": now,
                # Always refresh joint fields (rules may have changed)
                "is_any_joint": doc["is_any_joint"],
                "is_internal_joint": doc["is_internal_joint"],
                "is_external_joint": doc["is_external_joint"],
                "is_single_author": doc["is_single_author"],
                "matched_faculty": doc["matched_faculty"],
                "external_authors": doc["external_authors"],
            }

            # Fill empty scalars with new values
            for f in (
                "doi", "wos_uid", "scopus_eid", "pubmed_id", "journal",
                "work_type", "date", "source_url",
            ):
                if not existing.get(f) and doc.get(f):
                    update_fields[f] = doc[f]

            # Merge arrays
            for f in ("authors", "contributors", "issn", "isbn"):
                old_arr = existing.get(f) or []
                new_arr = doc.get(f) or []
                combined = old_arr + new_arr

                if f in ("authors", "contributors"):
                    # <--- FUZZY DEDUP APPLIED HERE ON UPDATE --->
                    merged_arr = _dedup_authors(combined)
                else:
                    # ISSN, ISBN — exact-string dedup is fine
                    merged_arr = list(dict.fromkeys(combined))

                if merged_arr != old_arr:
                    update_fields[f] = merged_arr

            await papers_col.update_one(
                {"_id": existing["_id"]},
                {"$set": update_fields},
            )
            updated += 1
        else:
            # Dedup authors before insert (though already done above)
            doc["authors"] = _dedup_authors(doc.get("authors") or [])
            doc["contributors"] = _dedup_authors(doc.get("contributors") or [])
            await papers_col.insert_one({**doc, "created_at": now})
            inserted += 1

    # ---- Update faculty timestamps per source ----
    ts_map = faculty.get("papers_fetched_at_by_source") or {}
    for s in sources_to_fetch:
        ts_map[s] = now.isoformat()

    await faculty_col.update_one(
        {"_id": oid},
        {
            "$set": {
                "papers_fetched_at": now,
                "papers_fetched_at_by_source": ts_map,
                "updated_at": now,
            }
        },
    )

    total = await papers_col.count_documents({"faculty_id": faculty_id})

    if per_source_errors:
        logger.warning(
            f"[Papers] {faculty_name} completed with partial errors: "
            f"{per_source_errors}"
        )

    return {
        "faculty_id": faculty_id,
        "faculty_name": faculty_name,
        "cached": False,
        "total": total,
        "inserted": inserted,
        "updated": updated,
        "sources_used": sources_to_fetch,
        "status": "partial" if per_source_errors else "success",
        "error": None,
        "per_source_errors": per_source_errors,
        "fetched_at": now.isoformat(),
    }


# ----------------------------------------------------------------------
# Fetch papers for ALL active faculty (admin bulk action)
# ----------------------------------------------------------------------
async def fetch_for_all_faculty(
    sources: list[str] | None = None,
    force: bool = False,
    skip_recent_hours: int = 24,
) -> dict:
    """
    Fetch papers for every active faculty, sequentially.

    Sources come from `sources` (defaults to ORCID if not passed).
    Faculty whose requested sources were all fetched within
    `skip_recent_hours` are skipped unless `force=True`.

    Returns an aggregate summary plus per-faculty results.
    """
    faculty_col = get_collection("faculty")
    papers_col = get_collection("publications")

    started = time.time()

    faculty_docs = await (
        faculty_col.find({"deleted_at": None}).sort("name", 1).to_list(length=None)
    )

    processed = 0
    skipped_cached = 0
    successful = 0
    partial = 0
    failed = 0
    total_papers = 0
    per_faculty: list[dict] = []

    for fac in faculty_docs:
        fid = str(fac["_id"])
        fname = fac.get("name", "Unknown")

        # Pre-check cache
        requested = {s for s in (sources or ["orcid"]) if s in ALLOWED_SOURCES}
        if not force and requested and _is_cache_fresh(fac, requested):
            skipped_cached += 1
            existing = await papers_col.count_documents({"faculty_id": fid})
            per_faculty.append({
                "faculty_id": fid,
                "faculty_name": fname,
                "status": "skipped_cached",
                "total": existing,
                "inserted": 0,
                "updated": 0,
            })
            logger.info(f"[Papers:Bulk] Skipping {fname} (cache fresh)")
            continue

        try:
            result = await fetch_and_store(fid, sources=sources, force=force)
        except Exception as e:
            logger.exception(f"[Papers:Bulk] Unhandled error for {fname}")
            result = {
                "faculty_id": fid,
                "faculty_name": fname,
                "status": "failed",
                "error": str(e),
                "total": 0,
                "inserted": 0,
                "updated": 0,
            }

        processed += 1
        total_papers += result.get("total", 0)

        status = result.get("status", "failed")
        if status == "success":
            successful += 1
        elif status == "partial":
            partial += 1
        else:
            failed += 1

        per_faculty.append({
            "faculty_id": fid,
            "faculty_name": fname,
            "status": status,
            "total": result.get("total", 0),
            "inserted": result.get("inserted", 0),
            "updated": result.get("updated", 0),
            "error": result.get("error"),
            "per_source_errors": result.get("per_source_errors", {}),
        })

        logger.info(
            f"[Papers:Bulk] {fname} → status={status}, "
            f"total={result.get('total', 0)}, "
            f"inserted={result.get('inserted', 0)}"
        )

    duration = round(time.time() - started, 2)

    return {
        "total_faculty": len(faculty_docs),
        "processed": processed,
        "skipped_cached": skipped_cached,
        "successful": successful,
        "partial": partial,
        "failed": failed,
        "total_papers": total_papers,
        "duration_seconds": duration,
        "per_faculty": per_faculty,
    }


# ----------------------------------------------------------------------
# Read
# ----------------------------------------------------------------------
async def list_for_faculty(faculty_id: str) -> dict:
    papers_col = get_collection("publications")
    cursor = (
        papers_col
        .find({"faculty_id": faculty_id}, {"_id": 0, "raw": 0})
        .sort([("year", -1), ("title", 1)])
    )
    items = await cursor.to_list(length=None)
    return {"total": len(items), "items": items}


async def clear_for_faculty(faculty_id: str) -> int:
    papers_col = get_collection("publications")
    r = await papers_col.delete_many({"faculty_id": faculty_id})
    await get_collection("faculty").update_one(
        {"_id": ObjectId(faculty_id)},
        {"$unset": {"papers_fetched_at": "", "papers_fetched_at_by_source": ""}},
    )
    return r.deleted_count


# ----------------------------------------------------------------------
# Faculty dropdown
# ----------------------------------------------------------------------
async def faculty_summary_list() -> list[dict]:
    faculty_col = get_collection("faculty")
    papers_col = get_collection("publications")

    out: list[dict] = []
    async for f in faculty_col.find({"deleted_at": None}).sort("name", 1):
        fid = str(f["_id"])
        count = await papers_col.count_documents({"faculty_id": fid})
        ids = f.get("identifiers") or {}
        out.append({
            "id": fid,
            "name": f.get("name", ""),
            "department": f.get("department"),
            "designation": f.get("designation"),
            "orcid_id": ids.get("orcid_id"),
            "scopus_author_id": ids.get("scopus_author_id"),
            "wos_author_id": ids.get("wos_author_id"),
            "google_scholar_id": ids.get("google_scholar_id"),
            "paper_count": count,
            "papers_fetched_at": f.get("papers_fetched_at"),
        })

    # Apply the canonical faculty order
    out.sort(key=lambda f: faculty_sort_key(f["name"]))
    return out


# ----------------------------------------------------------------------
# All-faculty paper listing
# ----------------------------------------------------------------------
async def list_all_papers(limit: int = 5000) -> dict:
    """
    Return papers for all active faculty in one flat list.
    Sorted by faculty name → year → title.
    """
    papers_col = get_collection("publications")
    faculty_col = get_collection("faculty")

    active_ids = [
        str(f["_id"])
        async for f in faculty_col.find({"deleted_at": None}, {"_id": 1})
    ]
    if not active_ids:
        return {"total": 0, "items": []}

    cursor = (
        papers_col
        .find(
            {"faculty_id": {"$in": active_ids}},
            {"_id": 0, "raw": 0},
        )
        .sort([("faculty_name", 1), ("year", -1), ("title", 1)])
        .limit(limit)
    )
    items = await cursor.to_list(length=None)

    logger.info(f"[Papers] Listed {len(items)} papers across all faculty")
    return {"total": len(items), "items": items}


async def list_all_papers_grouped() -> dict:
    """
    All papers grouped by publication identity (normalized_title|year).
    Collapses cross-faculty co-authorship duplicates into one row.

    Phase 0 audit: 700 faculty-paper links -> 633 unique papers (55 cross-faculty groups).
    """
    papers_col = get_collection("publications")
    faculty_col = get_collection("faculty")

    # Only active faculty's papers (same scope as list_all_papers)
    active_ids = [
        str(f["_id"])
        async for f in faculty_col.find({"deleted_at": None}, {"_id": 1})
    ]
    if not active_ids:
        return {"total": 0, "faculty_links": 0, "grouped": True, "items": [], "summary": {}}

    pipeline = [
        {"$match": {"faculty_id": {"$in": active_ids}}},
        {
            "$group": {
                "_id": GROUP_KEY,
                "title": {"$first": "$title"},
                "authors": {"$first": "$authors"},
                "year": {"$first": "$year"},
                "date": {"$first": "$date"},
                "journal": {"$first": "$journal"},
                "doi": {"$first": "$doi"},
                "is_single_author": {"$first": "$is_single_author"},
                "is_internal_joint": {"$first": "$is_internal_joint"},
                "is_external_joint": {"$first": "$is_external_joint"},
                "work_types": {"$addToSet": "$work_type"},
                "sources_lists": {"$push": "$sources"},
                "faculties": {
                    "$addToSet": {"id": "$faculty_id", "name": "$faculty_name"}
                },
                "faculty_count": {"$sum": 1},
                "doc_ids": {"$push": "$_id"},
            }
        },
        {
            "$project": {
                "title": 1, "authors": 1, "year": 1, "date": 1,
                "journal": 1, "doi": 1,
                "is_single_author": 1, "is_internal_joint": 1, "is_external_joint": 1,
                "faculties": 1, "faculty_count": 1, "doc_ids": 1,
                "work_type": {
                    "$let": {
                        "vars": {"wt": {"$ifNull": ["$work_types", []]}},
                        "in": {
                            "$ifNull": [
                                {"$arrayElemAt": [
                                    {"$filter": {
                                        "input": "$$wt",
                                        "as": "w",
                                        "cond": {"$ne": ["$$w", None]},
                                    }},
                                    0,
                                ]},
                                None,
                            ]
                        },
                    }
                },
                "sources": {
                    "$reduce": {
                        "input": "$sources_lists",
                        "initialValue": [],
                        "in": {"$setUnion": ["$$value", {"$ifNull": ["$$this", []]}]},
                    }
                },
            }
        },
        {"$sort": {"year": -1, "title": 1}},
    ]

    items = await papers_col.aggregate(pipeline).to_list(length=None)
    for it in items:
        it["doc_ids"] = [str(x) for x in it.get("doc_ids", [])]
        it["_id"] = str(it["_id"])

    # Document-based counters (same units as existing UI header)
    scope = {"faculty_id": {"$in": active_ids}}
    summary = {
        "single": await papers_col.count_documents({**scope, "is_single_author": True}),
        "internal": await papers_col.count_documents({**scope, "is_internal_joint": True}),
        "external": await papers_col.count_documents({**scope, "is_external_joint": True}),
        "unknown": await papers_col.count_documents({
            **scope,
            "is_single_author": {"$ne": True},
            "is_any_joint": {"$ne": True},
        }),
    }
    total_links = await papers_col.count_documents(scope)

    logger.info(
        f"[Papers] Grouped list: {len(items)} unique papers "
        f"({total_links} faculty links)"
    )
    return {
        "total": len(items),
        "faculty_links": total_links,
        "grouped": True,
        "items": items,
        "summary": summary,
    }


# ----------------------------------------------------------------------
# One-time reclassify (used after rule changes or new faculty added)
# ----------------------------------------------------------------------
async def reclassify_all_papers() -> dict:
    """
    Re-run joint classification against every stored paper.
    Does NOT hit external APIs — pure DB read + write.
    """
    papers_col = get_collection("publications")
    faculty_index = await _load_faculty_index()

    total = 0
    changed = 0

    async for p in papers_col.find({}, {"_id": 1, "authors": 1}):
        total += 1
        joint = classify_paper(p.get("authors") or [], faculty_index)

        r = await papers_col.update_one(
            {"_id": p["_id"]},
            {
                "$set": {
                    "is_any_joint": joint["is_any_joint"],
                    "is_internal_joint": joint["is_internal_joint"],
                    "is_external_joint": joint["is_external_joint"],
                    "is_single_author": joint["is_single_author"],
                    "has_no_authors": joint["has_no_authors"],
                    "matched_faculty": joint["matched_faculty"],
                    "external_authors": joint["external_authors"],
                }
            },
        )
        if r.modified_count:
            changed += 1

    logger.info(f"[Reclassify] {total} papers scanned, {changed} updated")
    return {"total": total, "changed": changed}


# ----------------------------------------------------------------------
# Filter query builder (shared by delete + IEEE export)
# ----------------------------------------------------------------------
def build_paper_filter_query(
    filters: dict,
    faculty_id: str | None = None,
) -> dict:
    """
    Build a MongoDB query from the Papers page filter shape.

    Shared between delete_filtered() and the IEEE export.

    Filters shape:
        {
            "year": ["2024", "2025"],
            "month": "3",
            "dateFrom": "2024-01-01",
            "dateTo": "2024-12-31",
            "workType": ["Journal Article"],
            "source": ["scopus"],
            "quartile": ["Q1"],
            "joint": "any" | "internal" | "external" | "none" | "unknown",
            "query": "deep learning",
            "doi": "has" | "none",
        }
    """
    query: dict = {}
    if faculty_id:
        query["faculty_id"] = faculty_id

    # Year
    years = filters.get("year") or []
    if years:
        query["year"] = {"$in": [int(y) for y in years if str(y).isdigit()]}

    # Month (matches -MM- in date string)
    month = filters.get("month")
    if month:
        target = str(month).zfill(2)
        query["date"] = {"$regex": f"-{target}-"}

    # Date range
    date_from = filters.get("dateFrom")
    date_to = filters.get("dateTo")
    if date_from or date_to:
        rng: dict = {}
        if date_from:
            rng["$gte"] = date_from
        if date_to:
            rng["$lte"] = date_to
        # Only full-date records can satisfy a day-level range;
        # exclude year-only ("2026") strings that leak via prefix matching.
        if query.get("date"):
            query["$and"] = query.get("$and", []) + [
                {"date": {"$regex": r"^\d{4}-\d{2}-\d{2}"}},
                {"date": {**query["date"], **rng}},
            ]
            del query["date"]
        else:
            query["date"] = {"$regex": r"^\d{4}-\d{2}-\d{2}", **rng}

    # Work type
    work_types = filters.get("workType") or []
    if work_types:
        query["work_type"] = {"$in": work_types}

    # Source
    sources = filters.get("source") or []
    if sources:
        query["sources"] = {"$in": sources}

    # Quartile
    quartiles = filters.get("quartile") or []
    if quartiles:
        if "unknown" in quartiles:
            query["$or"] = [
                {"quartile": {"$in": [q for q in quartiles if q != "unknown"]}},
                {"quartile": None},
                {"quartile": {"$exists": False}},
            ]
        else:
            query["quartile"] = {"$in": quartiles}

    # Joint
    joint = filters.get("joint")
    if joint == "any":
        query["is_any_joint"] = True
    elif joint == "internal":
        query["is_internal_joint"] = True
    elif joint == "external":
        query["is_external_joint"] = True
    elif joint == "none":
        query["is_single_author"] = True
    elif joint == "unknown":
        query["has_no_authors"] = True

    # DOI presence
    doi_filter = filters.get("doi")
    if doi_filter == "has":
        query["doi"] = {"$nin": [None, ""]}
    elif doi_filter == "none":
        query["$or"] = query.get("$or", []) + [
            {"doi": None},
            {"doi": ""},
            {"doi": {"$exists": False}},
        ]

    # Free-text search
    text = (filters.get("query") or "").strip()
    if text:
        import re
        rx = {"$regex": re.escape(text), "$options": "i"}
        query["$or"] = query.get("$or", []) + [
            {"title": rx},
            {"faculty_name": rx},
            {"authors": rx},
            {"doi": rx},
            {"journal": rx},
        ]

    return query


# ----------------------------------------------------------------------
# Bulk delete by filter
# ----------------------------------------------------------------------
async def delete_filtered(
    filters: dict,
    faculty_id: str | None = None,
) -> dict:
    """
    Delete papers matching the given filters.
    If faculty_id is None, operates across all faculty.
    Returns: { "deleted": N }
    """
    papers_col = get_collection("publications")
    query = build_paper_filter_query(filters, faculty_id)

    result = await papers_col.delete_many(query)

    # Reset fetch timestamps for the affected faculty so the next
    # fetch hits the sources again.
    if faculty_id:
        await get_collection("faculty").update_one(
            {"_id": ObjectId(faculty_id)},
            {"$set": {
                "papers_fetched_at": None,
                "papers_fetched_at_by_source": {},
            }},
        )

    logger.info(f"[Papers] Bulk deleted {result.deleted_count} papers")
    return {"deleted": result.deleted_count}
