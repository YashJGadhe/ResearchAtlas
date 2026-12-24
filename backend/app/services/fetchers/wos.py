"""
Web of Science fetcher using Clarivate Starter API.
Docs: https://developer.clarivate.com/apis/wos-starter

Two functions:
    fetch_metrics(wos_author_id, orcid_id)  → aggregate metrics for /faculty
    fetch_papers(wos_author_id, orcid_id)   → individual publications for /papers

ID strategy (both functions):
    1. If wos_author_id looks like an Author Record ID (XXX-NNNN-YYYY),
       query it first — this is the most reliable path.
    2. Otherwise, or if #1 returns 0 hits, fall back to ORCID.
    3. If both fail, return `partial` with a clear error message.

⚠️ Starter API limits:
    - 50 requests/day (track via response headers)
    - 50 documents per page
    - Only Author Record IDs (AAE-XXXX-YYYY) are indexed as searchable
      identifiers. ResearcherIDs (R-XXXX-YYYY) and new-format IDs
      (LVR-XXXX-YYYY) are NOT indexed for API search.
"""

import re
import httpx

from app.core.config import settings
from app.utils.logger import get_logger
from app.utils.helpers import safe_int, safe_str

logger = get_logger(__name__)

WOS_STARTER_BASE = "https://api.clarivate.com/apis/wos-starter/v1"

# Author Record ID: 3 letters - 4 digits - 4 digits → AAE-1312-2021
AUTHOR_RECORD_RE = re.compile(r"^[A-Z]{3}-\d{4}-\d{4}$")

# ResearcherID: R - 4 digits - 4 digits → R-5522-2019
RESEARCHER_ID_RE = re.compile(r"^R-\d{4}-\d{4}$")

# ORCID: 4-4-4-3 digits + checksum (0-9 or X)
ORCID_RE = re.compile(r"^\d{4}-\d{4}-\d{4}-\d{3}[\dX]$")

# API page size (Starter API caps at 50)
MAX_RESULTS_PER_PAGE = 50
MAX_TOTAL_RESULTS = 500


# ----------------------------------------------------------------------
# Common helpers
# ----------------------------------------------------------------------
def _empty_metrics(status: str = "failed", error: str | None = None) -> dict:
    return {
        "paper_count": 0,
        "citation_count": 0,
        "h_index": 0,
        "i_index": None,
        "profile_link": "",
        "status": status,
        "error": error,
    }


def _detect_id_type(wos_id: str) -> str:
    """Return 'author_record' | 'researcher_id' | 'unknown'."""
    wos_id = wos_id.strip().upper()
    if AUTHOR_RECORD_RE.match(wos_id):
        return "author_record"
    if RESEARCHER_ID_RE.match(wos_id):
        return "researcher_id"
    return "unknown"


def _compute_h_index(citations: list[int]) -> int:
    """h-index = max h such that h papers have >= h citations each."""
    citations_sorted = sorted(citations, reverse=True)
    h = 0
    for i, c in enumerate(citations_sorted, start=1):
        if c >= i:
            h = i
        else:
            break
    return h


def _build_search_url(identifier: str, page: int) -> str:
    """
    Build the WoS Starter API URL with literal parens in the query.
    httpx URL-encodes parentheses; we embed them manually to keep them
    literal — Clarivate rejects the encoded form on some tiers.
    """
    return (
        f"{WOS_STARTER_BASE}/documents"
        f"?q=AI=({identifier})"
        f"&db=WOS"
        f"&limit={MAX_RESULTS_PER_PAGE}"
        f"&page={page + 1}"
    )


async def _query_wos_documents(identifier: str, headers: dict) -> dict:
    """
    Run one WoS query and return a dict shaped like:
        { "status": "success"|"partial"|"failed",
          "error": str | None,
          "hits": [...],
          "total": int }

    Paginates through all pages up to MAX_TOTAL_RESULTS.
    Does NOT raise — always returns a valid dict.
    """
    all_hits: list[dict] = []
    total_results = 0
    page = 0

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            while True:
                url = _build_search_url(identifier, page)
                resp = await client.get(url, headers=headers)

                if resp.status_code == 401:
                    return {"status": "failed", "error": "Invalid WoS API key",
                            "hits": [], "total": 0}
                if resp.status_code == 403:
                    return {"status": "failed", "error": "WoS API access forbidden",
                            "hits": [], "total": 0}
                if resp.status_code == 429:
                    return {"status": "failed", "error": "WoS rate limit exceeded",
                            "hits": all_hits, "total": total_results}
                if resp.status_code == 400:
                    return {"status": "failed",
                            "error": f"WoS 400: {resp.text[:200]}",
                            "hits": [], "total": 0}
                resp.raise_for_status()
                data = resp.json()

                metadata = data.get("metadata", {}) or {}
                hits = data.get("hits", []) or []

                if page == 0:
                    total_results = safe_int(metadata.get("total"))
                    if total_results == 0:
                        return {"status": "partial",
                                "error": f"Identifier '{identifier}' returned 0 hits",
                                "hits": [], "total": 0}

                if not hits:
                    break

                all_hits.extend(hits)
                page += 1

                if page * MAX_RESULTS_PER_PAGE >= total_results:
                    break
                if page * MAX_RESULTS_PER_PAGE >= MAX_TOTAL_RESULTS:
                    break

    except httpx.HTTPError as e:
        logger.warning(f"[WoS] HTTP error for {identifier}: {e}")
        return {"status": "failed", "error": f"HTTP error: {e}",
                "hits": all_hits, "total": total_results}
    except Exception as e:
        logger.exception(f"[WoS] Unexpected error for {identifier}")
        return {"status": "failed", "error": f"Unexpected error: {e}",
                "hits": all_hits, "total": total_results}

    return {"status": "success", "error": None,
            "hits": all_hits, "total": total_results}


def _build_attempts(wos_author_id: str | None, orcid_id: str | None) -> list[tuple[str, str]]:
    """
    Build the ordered list of (label, identifier) to try.
    Prefers Author Record IDs, falls back to ORCID.
    """
    wos_id = (wos_author_id or "").strip().upper()
    orcid = (orcid_id or "").strip()
    id_type = _detect_id_type(wos_id) if wos_id else "unknown"

    attempts: list[tuple[str, str]] = []

    if id_type == "author_record":
        attempts.append(("wos_author_record", wos_id))
        if orcid and ORCID_RE.match(orcid):
            attempts.append(("orcid_fallback", orcid))
    else:
        if orcid and ORCID_RE.match(orcid):
            attempts.append(("orcid", orcid))
        if wos_id:
            attempts.append(("wos_raw_fallback", wos_id))

    return attempts


# ----------------------------------------------------------------------
# METRICS — aggregate numbers for /faculty
# ----------------------------------------------------------------------
async def fetch_metrics(
    wos_author_id: str | None,
    orcid_id: str | None = None,
) -> dict:
    """
    Fetch aggregate metrics for one WoS author.
    Tries WoS ID first, falls back to ORCID.
    """
    if not wos_author_id and not orcid_id:
        return _empty_metrics("partial", "No WoS ID or ORCID provided")

    if not settings.WOS_API_KEY:
        return _empty_metrics("failed", "WOS_API_KEY not configured")

    headers = {
        "X-ApiKey": settings.WOS_API_KEY,
        "Accept": "application/json",
    }

    attempts = _build_attempts(wos_author_id, orcid_id)
    if not attempts:
        return _empty_metrics(
            "partial",
            "No usable identifier for WoS lookup (bad ID format, no ORCID)",
        )

    last_error: str | None = None
    for label, identifier in attempts:
        result = await _query_wos_documents(identifier, headers)

        if result["status"] == "success":
            hits = result["hits"]
            total = result["total"]

            citation_values: list[int] = []
            total_citations = 0
            for hit in hits:
                # Try multiple possible locations for the citation count
                count = hit.get("citationCount") 
                if count is None:
                    count = hit.get("timesCited")
                if count is None and hit.get("citations"):
                    count = hit["citations"][0].get("count", 0)
                
                paper_citations = safe_int(count) or 0
                
                citation_values.append(paper_citations)
                total_citations += paper_citations
            # for hit in hits:
            #     cite_list = hit.get("citations", []) or []
            #     paper_citations = 0
            #     for c in cite_list:
            #         paper_citations += safe_int(c.get("count"))
            #     citation_values.append(paper_citations)
            #     total_citations += paper_citations

            h_index = _compute_h_index(citation_values)
            profile_link = f"https://www.webofscience.com/wos/author/record/{identifier}"

            logger.info(
                f"[WoS] Succeeded via '{label}' ({identifier}) → "
                f"papers={total}, citations={total_citations}, h-index={h_index}"
            )
            return {
                "paper_count": total,
                "citation_count": total_citations,
                "h_index": h_index,
                "i_index": None,
                "profile_link": profile_link,
                "status": "success",
                "error": None,
            }

        last_error = result.get("error")
        logger.info(f"[WoS] Attempt '{label}' ({identifier}) failed: {last_error}")

    return _empty_metrics(
        "partial",
        f"WoS returned no data. Last error: {last_error or 'unknown'}",
    )


# ----------------------------------------------------------------------
# PAPERS — individual publications for /papers
# ----------------------------------------------------------------------
def _parse_authors(hit: dict) -> list[str]:
    """Extract display names of all authors from names.authors."""
    names = hit.get("names") or {}
    authors_arr = names.get("authors") or []
    if not isinstance(authors_arr, list):
        return []

    out: list[str] = []
    for a in authors_arr:
        if isinstance(a, dict):
            name = safe_str(a.get("displayName"))
            if name:
                out.append(name)
    return out


def _parse_issn(hit: dict) -> list[str]:
    """Extract ISSN + eISSN from identifiers."""
    ids = hit.get("identifiers") or {}
    out: list[str] = []
    for key in ("issn", "eissn"):
        v = safe_str(ids.get(key))
        if v and v not in out:
            out.append(v)
    return out


def _parse_isbn(hit: dict) -> list[str]:
    """Extract ISBN + eISBN from identifiers."""
    ids = hit.get("identifiers") or {}
    out: list[str] = []
    for key in ("isbn", "eisbn"):
        v = safe_str(ids.get(key))
        if v and v not in out:
            out.append(v)
    return out


def _extract_year(hit: dict) -> int | None:
    src = hit.get("source") or {}
    y = src.get("publishYear")
    try:
        return int(y) if y is not None else None
    except (ValueError, TypeError):
        return None


def _extract_date(hit: dict) -> str | None:
    """
    Build a partial ISO date from publishYear / publishMonth when available.
    WoS returns: publishYear (int), publishMonth ("JAN"...), publishDay?
    We return 'YYYY-MM' if month is known, else 'YYYY'.
    """
    src = hit.get("source") or {}
    y = src.get("publishYear")
    if not y:
        return None
    m = safe_str(src.get("publishMonth")).strip().upper()
    month_map = {
        "JAN": "01", "FEB": "02", "MAR": "03", "APR": "04",
        "MAY": "05", "JUN": "06", "JUL": "07", "AUG": "08",
        "SEP": "09", "OCT": "10", "NOV": "11", "DEC": "12",
    }
    if m and m[:3] in month_map:
        return f"{int(y):04d}-{month_map[m[:3]]}"
    return f"{int(y):04d}"


def _extract_work_type(hit: dict) -> str | None:
    """Prefer sourceTypes[0], else types[0]."""
    st = hit.get("sourceTypes") or []
    if isinstance(st, list) and st:
        v = safe_str(st[0])
        if v:
            return v
    t = hit.get("types") or []
    if isinstance(t, list) and t:
        v = safe_str(t[0])
        if v:
            return v
    return None


def _build_source_url(hit: dict) -> str | None:
    """Build a Web of Science record URL from the uid."""
    uid = safe_str(hit.get("uid"))
    if not uid:
        return None
    return f"https://www.webofscience.com/wos/woscc/full-record/{uid}"


def _parse_hit(hit: dict) -> dict | None:
    """Convert a WoS hit into our normalized paper dict."""
    title = safe_str(hit.get("title"))
    if not title:
        return None

    uid = safe_str(hit.get("uid"))
    src = hit.get("source") or {}
    ids = hit.get("identifiers") or {}

    return {
        "source": "wos",
        "title": title,
        "authors": _parse_authors(hit),
        "year": _extract_year(hit),
        "date": _extract_date(hit),
        "journal": safe_str(src.get("sourceTitle")) or None,
        "work_type": _extract_work_type(hit),
        "contributors": [],
        "doi": safe_str(ids.get("doi")) or None,
        "issn": _parse_issn(hit),
        "isbn": _parse_isbn(hit),
        "wos_uid": uid or None,
        "scopus_eid": None,
        "pubmed_id": safe_str(ids.get("pmid")) or None,
        "source_url": _build_source_url(hit),
        "external_id": uid or None,
        "raw": hit,
    }


async def fetch_papers(
    wos_author_id: str | None,
    orcid_id: str | None = None,
) -> dict:
    """
    Fetch all publications for a WoS author.

    Returns:
        {
            "status": "success" | "partial" | "failed",
            "error": str | None,
            "items": [ normalized paper dicts ],
        }
    """
    if not wos_author_id and not orcid_id:
        return {
            "status": "partial",
            "error": "No WoS ID or ORCID provided",
            "items": [],
        }

    if not settings.WOS_API_KEY:
        return {
            "status": "failed",
            "error": "WOS_API_KEY not configured",
            "items": [],
        }

    headers = {
        "X-ApiKey": settings.WOS_API_KEY,
        "Accept": "application/json",
    }

    attempts = _build_attempts(wos_author_id, orcid_id)
    if not attempts:
        return {
            "status": "partial",
            "error": "No usable identifier for WoS lookup",
            "items": [],
        }

    last_error: str | None = None
    for label, identifier in attempts:
        result = await _query_wos_documents(identifier, headers)

        if result["status"] == "success":
            items: list[dict] = []
            for hit in result["hits"]:
                parsed = _parse_hit(hit)
                if parsed:
                    items.append(parsed)

            logger.info(
                f"[WoS] Papers via '{label}' ({identifier}) → "
                f"{len(items)} publications parsed"
            )
            return {
                "status": "success" if items else "partial",
                "error": None if items else "No papers parsed",
                "items": items,
            }

        last_error = result.get("error")
        logger.info(f"[WoS] Papers attempt '{label}' ({identifier}) failed: {last_error}")

    return {
        "status": "partial",
        "error": f"WoS returned no papers. Last error: {last_error or 'unknown'}",
        "items": [],
    }