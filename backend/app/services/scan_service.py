"""
Scan service — daily and weekly checks for new publications.

Design:
    - Diff against DB by normalized key (doi or title+year)
    - Only NEW papers trigger notifications + email
    - Quota-aware: bails if the source is blocked
    - Idempotent: dedup_key prevents duplicate emails for the same paper
"""

from bson import ObjectId

from app.core.config import settings
from app.core.database import get_collection
from app.services import notification_service, quota_service
from app.services.fetchers import (
    orcid as orcid_fetcher,
    scopus as scopus_fetcher,
    wos as wos_fetcher,
    google_scholar as gs_fetcher,
)
from app.utils.helpers import safe_str, utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)


# Which sources belong to which scheduled run
DAILY_SOURCES = ["orcid", "scopus"]
WEEKLY_SOURCES = ["wos"]                        # ← was ["google_scholar", "wos"]
MONTHLY_SOURCES = ["google_scholar"]            # ← new — GS is expensive (SerpAPI)


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = safe_str(doi).lower().strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if d.startswith(prefix):
            d = d[len(prefix):]
    return d.strip("/").strip() or None


def _paper_key(paper: dict) -> str:
    """Stable key to detect a 'same' paper across sources."""
    doi = _normalize_doi(paper.get("doi"))
    if doi:
        return f"doi:{doi}"
    title = safe_str(paper.get("title")).lower().strip()
    year = paper.get("year") or ""
    return f"title:{title}|{year}"


async def _existing_keys_for_faculty(faculty_id: str) -> set[str]:
    """All deduplication keys already stored for this faculty."""
    col = get_collection("publications")
    keys: set[str] = set()
    async for doc in col.find(
        {"faculty_id": faculty_id},
        {"doi": 1, "title": 1, "year": 1},
    ):
        keys.add(_paper_key(doc))
    return keys


def _source_fetcher(source: str):
    return {
        "orcid": orcid_fetcher,
        "scopus": scopus_fetcher,
        "wos": wos_fetcher,
        "google_scholar": gs_fetcher,
    }.get(source)


def _id_for_source(source: str, ids: dict) -> str | None:
    return {
        "orcid": ids.get("orcid_id"),
        "scopus": ids.get("scopus_author_id"),
        "wos": ids.get("wos_author_id"),
        "google_scholar": ids.get("google_scholar_id"),
    }.get(source)


async def _store_new_paper(faculty: dict, paper: dict, source: str) -> str | None:
    """
    Insert one paper (if not already present) and return its _id.
    Returns None if it was a duplicate.
    """
    col = get_collection("publications")
    faculty_id = str(faculty["_id"])
    key = _paper_key(paper)
    doi = _normalize_doi(paper.get("doi"))

    # Check dup one more time (race-safe enough for our needs)
    query = {"faculty_id": faculty_id}
    if doi:
        query["$or"] = [{"doi": doi}, {"normalized_doi": doi}]
    else:
        query["title"] = paper.get("title")
        query["year"] = paper.get("year")

    if await col.find_one(query):
        return None

    now = utc_now()
    doc = {
        "faculty_id": faculty_id,
        "faculty_name": faculty.get("name"),
        "title": paper.get("title"),
        "authors": paper.get("authors") or [],
        "year": paper.get("year"),
        "date": paper.get("date"),
        "journal": paper.get("journal"),
        "work_type": paper.get("work_type"),
        "doi": paper.get("doi"),
        "normalized_doi": doi,
        "issn": paper.get("issn") or [],
        "isbn": paper.get("isbn") or [],
        "source_url": paper.get("source_url"),
        "sources": [source],
        "fetched_at": now,
        "created_at": now,
        "scan_detected": True,
    }
    result = await col.insert_one(doc)
    return str(result.inserted_id)


# ----------------------------------------------------------------------
# Per-faculty scan
# ----------------------------------------------------------------------
async def scan_faculty(faculty_id: str, sources: list[str]) -> dict:
    """
    Scan one faculty across the given sources. Only NEW papers
    trigger notifications + emails.
    """
    fac_col = get_collection("faculty")
    try:
        oid = ObjectId(faculty_id)
    except Exception:
        return {"error": "Invalid faculty id", "new": 0, "scanned": 0}

    faculty = await fac_col.find_one({"_id": oid, "deleted_at": None})
    if not faculty:
        return {"error": "Faculty not found or deleted", "new": 0, "scanned": 0}

    ids = faculty.get("identifiers") or {}
    existing_keys = await _existing_keys_for_faculty(faculty_id)

    summary = {
        "faculty_id": faculty_id,
        "faculty_name": faculty.get("name"),
        "scanned": 0,
        "new": 0,
        "notified": 0,
        "per_source": {},
    }

    # Get user_id for notifications.
    # A faculty can have role="faculty" OR role="admin" (admin who also
    # holds a faculty record). Match any user linked to this faculty_id.
    user = await get_collection("users").find_one(
        {"faculty_id": faculty_id, "deleted_at": None},
        {"_id": 1, "email": 1, "name": 1, "role": 1},
    )
    user_id = str(user["_id"]) if user else None

    logger.info(
        f"[Scan] Notification target for {faculty.get('name')}: "
        f"user_id={user_id} email={(user or {}).get('email')}"
    )

    for source in sources:
        fetcher = _source_fetcher(source)
        src_id = _id_for_source(source, ids)

        if not fetcher or not src_id:
            summary["per_source"][source] = {"skipped": "no fetcher or id"}
            continue

        # Quota gate
        if not await quota_service.check_and_reserve(source, 1):
            summary["per_source"][source] = {"blocked": "quota"}
            logger.warning(f"[Scan] {source} blocked by quota")
            continue

        # Fetch
        try:
            result = await fetcher.fetch_papers(src_id)
        except Exception as e:
            logger.exception(f"[Scan] {source} fetch failed for {faculty_id}")
            await quota_service.release(source, 1)
            summary["per_source"][source] = {"error": str(e)}
            continue

        status = (result or {}).get("status")
        items = (result or {}).get("items") or []

        new_here = 0
        for paper in items:
            summary["scanned"] += 1
            key = _paper_key(paper)
            if key in existing_keys:
                continue

            paper_id = await _store_new_paper(faculty, paper, source)
            if not paper_id:
                continue

            existing_keys.add(key)
            new_here += 1
            summary["new"] += 1

            # Notify the faculty user (if they have a linked user account)
            if user_id:
                dedup = notification_service.make_dedup_key(
                    user_id, "pub", key
                )
                title_str = safe_str(paper.get("title"))[:120] or "New publication"
                source_label = {
                    "orcid": "ORCID",
                    "scopus": "Scopus",
                    "wos": "Web of Science",
                    "google_scholar": "Google Scholar",
                }.get(source, source)

                notif = await notification_service.create_notification(
                    user_id=user_id,
                    type="publication_new",
                    title="New publication detected",
                    body=f"“{title_str}” was added to your profile.",
                    priority="success",
                    link=f"/papers?faculty_id={faculty_id}",
                    meta={
                        "publication_id": paper_id,
                        "doi": paper.get("doi"),
                        "source": source,
                        "title": paper.get("title"),
                    },
                    dedup_key=dedup,
                    send_email=True,
                    email_context={
                        "recipient_name": user.get("name") or faculty.get("name"),
                        "paper_title": paper.get("title") or "Untitled",
                        "paper_meta": " · ".join(filter(None, [
                            paper.get("journal"),
                            str(paper.get("year")) if paper.get("year") else None,
                            f"DOI: {paper.get('doi')}" if paper.get("doi") else None,
                        ])),
                        "source_label": source_label,
                        "paper_url": f"{settings.FRONTEND_URL}/papers?faculty_id={faculty_id}",
                    },
                )
                if notif:
                    summary["notified"] += 1

        summary["per_source"][source] = {
            "status": status,
            "items_returned": len(items),
            "new": new_here,
        }

    logger.info(
        f"[Scan] {faculty.get('name')} — {summary['new']} new, "
        f"{summary['notified']} notified"
    )
    return summary


# ----------------------------------------------------------------------
# Global scans (called by scheduler)
# ----------------------------------------------------------------------
async def scan_all(sources: list[str]) -> dict:
    """Run a scan for every active faculty across the given sources."""
    col = get_collection("faculty")
    cursor = col.find({"deleted_at": None}, {"_id": 1, "name": 1})

    totals = {
        "faculty_scanned": 0,
        "faculty_with_new": 0,
        "new_total": 0,
        "notified_total": 0,
        "started_at": utc_now().isoformat(),
        "sources": sources,
    }

    async for fac in cursor:
        summary = await scan_faculty(str(fac["_id"]), sources)
        totals["faculty_scanned"] += 1
        if summary.get("new", 0) > 0:
            totals["faculty_with_new"] += 1
        totals["new_total"] += summary.get("new", 0)
        totals["notified_total"] += summary.get("notified", 0)

    totals["finished_at"] = utc_now().isoformat()
    logger.info(
        f"[Scan] Global scan done — {totals['new_total']} new, "
        f"{totals['notified_total']} notified"
    )
    return totals


async def scan_daily() -> dict:
    """Daily scan — ORCID + Scopus (both generous with quota)."""
    return await scan_all(DAILY_SOURCES)


async def scan_weekly() -> dict:
    """Weekly scan — WoS only (50 req/day Starter quota)."""
    return await scan_all(WEEKLY_SOURCES)


async def scan_monthly() -> dict:
    """
    Monthly scan — Google Scholar only.

    SerpAPI free tier = 100 searches/month.
    A full GS scan costs ~1 + ceil(N_papers/20) per faculty = ~65–70 calls.
    Running it weekly would blow the free tier in ~10 days.
    """
    return await scan_all(MONTHLY_SOURCES)