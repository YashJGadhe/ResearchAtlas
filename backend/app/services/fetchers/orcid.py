"""
ORCID publication fetcher.

Uses the free public ORCID API (no rate limit, no key required).

Two-step flow:
    1. GET /v3.0/{orcid}/works           → summary list
    2. GET /v3.0/{orcid}/work/{put-code} → full details per work

Returns normalized publication dicts ready for the `publications`
collection.
"""

import asyncio
import httpx
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)

ORCID_BASE = "https://pub.orcid.org/v3.0"
HEADERS = {"Accept": "application/json"}

# How many work-detail calls to run in parallel
CONCURRENCY = 5

# Safety cap so we never loop forever
MAX_WORKS = 500


# ----------------------------------------------------------------------
# Parsing helpers
# ----------------------------------------------------------------------
def _extract_title(work_detail: dict) -> str:
    title = work_detail.get("title", {}) or {}
    t = title.get("title", {}) or {}
    return (t.get("value") or "").strip()


def _extract_year(work_detail: dict) -> int | None:
    pub_date = (work_detail.get("publication-date") or {})
    y = pub_date.get("year")
    if not y:
        return None
    try:
        return int(y.get("value"))
    except (ValueError, TypeError):
        return None


def _extract_date(work_detail: dict) -> str | None:
    """Return ISO date string 'YYYY-MM-DD', 'YYYY-MM', or 'YYYY'."""
    pub_date = work_detail.get("publication-date") or {}
    y = pub_date.get("year")
    if not y:
        return None
    year = str(y.get("value") or "").strip()
    if not year:
        return None

    m = pub_date.get("month")
    d = pub_date.get("day")
    month = str(m.get("value") or "").zfill(2) if m else None
    day = str(d.get("value") or "").zfill(2) if d else None

    if month and day:
        return f"{year}-{month}-{day}"
    if month:
        return f"{year}-{month}"
    return year


def _extract_type(work_detail: dict) -> str:
    t = work_detail.get("type")
    return (t or "").strip()


def _extract_journal(work_detail: dict) -> str | None:
    jt = work_detail.get("journal-title")
    if not jt:
        return None
    v = jt.get("value") if isinstance(jt, dict) else jt
    v = (v or "").strip()
    return v or None


def _extract_doi(work_detail: dict) -> str | None:
    ext_ids = (work_detail.get("external-ids") or {}).get("external-id", []) or []
    for eid in ext_ids:
        if (eid.get("external-id-type") or "").lower() == "doi":
            return (eid.get("external-id-value") or "").strip() or None
    return None


def _extract_url(work_detail: dict) -> str | None:
    url = work_detail.get("url")
    if url and isinstance(url, dict):
        return (url.get("value") or "").strip() or None
    return None


def _extract_authors(work_detail: dict) -> list[str]:
    """
    ORCID returns contributors under 'contributors.contributor'.
    Each has 'credit-name' and/or 'contributor-attributes' with role.
    We return a simple list of names (no roles).
    """
    contributors = (work_detail.get("contributors") or {}).get("contributor", []) or []
    names: list[str] = []
    for c in contributors:
        name = (c.get("credit-name") or {}).get("value")
        if not name:
            # try to build from given + family
            attrs = c.get("contributor-attributes") or {}
            given = (attrs.get("given-names") or {}).get("value")
            family = (attrs.get("family-name") or {}).get("value")
            name = " ".join(x for x in (given, family) if x).strip()
        if name:
            names.append(name)
    return names


def _extract_contributors_with_roles(work_detail: dict) -> list[str]:
    """
    Return contributor strings like 'Author: John Doe', 'Editor: Jane Smith'.
    """
    contributors = (work_detail.get("contributors") or {}).get("contributor", []) or []
    out: list[str] = []
    for c in contributors:
        name = (c.get("credit-name") or {}).get("value") or ""
        role = (
            (c.get("contributor-attributes") or {}).get("contributor-role")
            or ""
        )
        if name or role:
            out.append(f"{role.title()}: {name}".strip(": "))
    return out


def _extract_issn(work_detail: dict) -> list[str]:
    """Return all ISSN/ISSN-L values from ORCID external-ids."""
    out: list[str] = []
    ext_ids = (work_detail.get("external-ids") or {}).get("external-id", []) or []
    for e in ext_ids:
        t = (e.get("external-id-type") or "").lower()
        if t in ("issn", "issnl"):
            v = (e.get("external-id-value") or "").strip()
            if v and v not in out:
                out.append(v)
    return out


def _extract_isbn(work_detail: dict) -> list[str]:
    """Return all ISBN values from ORCID external-ids."""
    out: list[str] = []
    ext_ids = (work_detail.get("external-ids") or {}).get("external-id", []) or []
    for e in ext_ids:
        if (e.get("external-id-type") or "").lower() == "isbn":
            v = (e.get("external-id-value") or "").strip()
            if v and v not in out:
                out.append(v)
    return out

def _extract_scopus_eid(work_detail: dict) -> str | None:
    """Scopus EID from external-ids."""
    return _extract_external_id_by_type(work_detail, "eid", "scopus-eid")


def _extract_pubmed_id(work_detail: dict) -> str | None:
    """PubMed ID from external-ids."""
    return _extract_external_id_by_type(work_detail, "pmid", "pubmed")



def _extract_external_id_by_type(
    work_detail: dict, *types: str
) -> str | None:
    """
    Return the first external-id value matching any of the given types.
    Handles case-insensitivity and normalizes 'wosuid' → returns bare value.
    """
    wanted = {t.lower() for t in types}
    ext_ids = (work_detail.get("external-ids") or {}).get("external-id", []) or []
    for e in ext_ids:
        t = (e.get("external-id-type") or "").lower()
        if t in wanted:
            v = (e.get("external-id-value") or "").strip()
            if v:
                return v
    return None


def _parse_work(work_detail: dict, source_url_fallback: str | None = None) -> dict:
    """Convert an ORCID work-detail payload into our normalized dict."""
    return {
        "source": "orcid",
        "title": _extract_title(work_detail),
        "authors": _extract_authors(work_detail),
        "year": _extract_year(work_detail),
        "date": _extract_date(work_detail),
        "journal": _extract_journal(work_detail),
        "work_type": _extract_type(work_detail),
        "contributors": _extract_contributors_with_roles(work_detail),
        "doi": _extract_doi(work_detail),
        "issn": _extract_issn(work_detail),
        "isbn": _extract_isbn(work_detail),
        "wos_uid": _extract_external_id_by_type(work_detail, "wosuid", "wos-uid"),
        "scopus_eid": _extract_scopus_eid(work_detail),
        "pubmed_id": _extract_pubmed_id(work_detail),
        "source_url": _extract_url(work_detail) or source_url_fallback,
        "external_id": (work_detail.get("put-code") and str(work_detail["put-code"])) or None,
        "raw": work_detail,
    }


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------
async def fetch_papers(orcid_id: str | None) -> dict:
    """
    Fetch all publications for one ORCID.

    Returns:
        {
            "status": "success" | "partial" | "failed",
            "error": str | None,
            "items": [ normalized publication dicts ],
        }
    """
    if not orcid_id or not orcid_id.strip():
        return {
            "status": "partial",
            "error": "No ORCID provided",
            "items": [],
        }

    orcid_id = orcid_id.strip()

    try:
        async with httpx.AsyncClient(timeout=30.0, headers=HEADERS) as client:
            # ---- Step 1: fetch works summary ----
            summary_url = f"{ORCID_BASE}/{orcid_id}/works"
            resp = await client.get(summary_url)

            if resp.status_code == 404:
                return {
                    "status": "failed",
                    "error": f"ORCID '{orcid_id}' not found",
                    "items": [],
                }
            if resp.status_code != 200:
                return {
                    "status": "failed",
                    "error": f"ORCID HTTP {resp.status_code}",
                    "items": [],
                }

            data = resp.json()

            # ORCID returns { "group": [ { "work-summary": [ {...} ] } ] }
            #
            # Each "group" represents ONE logical paper, but may contain
            # multiple work-summaries (one per external source: Crossref,
            # Scopus, WoS, Publons...). We want one row per group, not per
            # work-summary — otherwise we'd count the same paper 2-3 times.
            #
            # Strategy: pick the "best" put-code from each group.
            # Preference order:
            #   1. Has a DOI in external-ids
            #   2. Has a URL
            #   3. First entry in the group
            groups = data.get("group", []) or []
            put_codes: list[int] = []

            for g in groups:
                summaries = g.get("work-summary", []) or []
                if not summaries:
                    continue

                chosen: int | None = None

                # 1. Try to find a summary with a DOI
                for ws in summaries:
                    ext = (ws.get("external-ids") or {}).get("external-id", []) or []
                    for e in ext:
                        if (e.get("external-id-type") or "").lower() == "doi":
                            pc = ws.get("put-code")
                            if pc:
                                chosen = pc
                                break
                    if chosen:
                        break

                # 2. Fall back to any summary with a URL
                if not chosen:
                    for ws in summaries:
                        if ws.get("url") and ws.get("url", {}).get("value"):
                            pc = ws.get("put-code")
                            if pc:
                                chosen = pc
                                break

                # 3. Fall back to the first put-code we can find
                if not chosen:
                    for ws in summaries:
                        pc = ws.get("put-code")
                        if pc:
                            chosen = pc
                            break

                if chosen:
                    put_codes.append(chosen)

            if not put_codes:
                return {
                    "status": "partial",
                    "error": "No works found in ORCID profile",
                    "items": [],
                }

            put_codes = put_codes[:MAX_WORKS]
            logger.info(
                f"[ORCID] {orcid_id} → {len(put_codes)} works to fetch details for"
            )

            # ---- Step 2: fetch details concurrently ----
            sem = asyncio.Semaphore(CONCURRENCY)

            async def fetch_one(pc: int) -> dict | None:
                async with sem:
                    try:
                        detail_url = f"{ORCID_BASE}/{orcid_id}/work/{pc}"
                        r = await client.get(detail_url)
                        if r.status_code != 200:
                            return None
                        detail = r.json()
                        return _parse_work(
                            detail,
                            source_url_fallback=f"https://orcid.org/{orcid_id}/work/{pc}",
                        )
                    except Exception as e:
                        logger.warning(f"[ORCID] detail {pc} failed: {e}")
                        return None

            results = await asyncio.gather(*(fetch_one(pc) for pc in put_codes))
            items = [r for r in results if r and r.get("title")]

    except httpx.HTTPError as e:
        logger.warning(f"[ORCID] HTTP error for {orcid_id}: {e}")
        return {
            "status": "failed",
            "error": f"HTTP error: {e}",
            "items": [],
        }
    except Exception as e:
        logger.exception(f"[ORCID] Unexpected error for {orcid_id}")
        return {
            "status": "failed",
            "error": f"Unexpected error: {e}",
            "items": [],
        }

    logger.info(f"[ORCID] {orcid_id} → {len(items)} publications parsed")

    return {
        "status": "success" if items else "partial",
        "error": None if items else "No publications parsed",
        "items": items,
    }