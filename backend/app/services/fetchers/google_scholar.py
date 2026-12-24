"""
Google Scholar fetcher using SerpAPI.
Docs: https://serpapi.com/google-scholar-author-api

Two functions:
    fetch_metrics(scholar_id)  → aggregate metrics for /faculty
    fetch_papers(scholar_id)   → individual publications for /papers

Pagination:
    SerpAPI returns 20 articles per page. We follow
    `serpapi_pagination.next` until exhausted. Each page costs 1
    SerpAPI credit.

⚠️ Limitations:
    - GS does NOT provide DOIs in the author endpoint
    - Authors come as a single comma-separated string
    - `publication` is a combined "Journal, Year" string
    - No ISSN, ISBN, work type, or WOS UID
"""

import httpx

from app.core.config import settings
from app.utils.logger import get_logger
from app.utils.helpers import safe_int, safe_str, clean_url

logger = get_logger(__name__)

SERPAPI_URL = "https://serpapi.com/search"

# Safety cap — 25 pages × 20 = 500 articles max
MAX_PAGES = 25


# ----------------------------------------------------------------------
# Common
# ----------------------------------------------------------------------
def _empty(status: str = "failed", error: str | None = None) -> dict:
    return {
        "paper_count": 0,
        "citation_count": 0,
        "h_index": 0,
        "i_index": 0,
        "profile_link": "",
        "citation_graph": [],
        "status": status,
        "error": error,
    }


def _append_api_key(url: str) -> str:
    """
    SerpAPI's pagination `next` URL does NOT include the api_key.
    Append it manually, or SerpAPI returns 401.
    """
    if "api_key=" in url:
        return url
    sep = "&" if "?" in url else "?"
    return f"{url}{sep}api_key={settings.SERPAPI_KEY}"


def _params_for(scholar_id: str) -> dict:
    return {
        "engine": "google_scholar_author",
        "author_id": scholar_id,
        "api_key": settings.SERPAPI_KEY,
        "hl": "en",
    }


# ----------------------------------------------------------------------
# METRICS — aggregate numbers for /faculty
# ----------------------------------------------------------------------
async def fetch_metrics(scholar_id: str | None) -> dict:
    """
    Fetch aggregate metrics for one Google Scholar author.
    Paginates to count total articles; reads cited_by.table for the
    aggregate numbers (they come from page 1 only).
    """
    if not scholar_id or not scholar_id.strip():
        return _empty("partial", "No Google Scholar ID provided")

    scholar_id = scholar_id.strip()

    if not settings.SERPAPI_KEY:
        return _empty("failed", "SERPAPI_KEY not configured")

    citations_all = 0
    h_index_all = 0
    i10_index_all = 0
    profile_link = ""
    paper_count = 0

    next_url: str | None = None
    page = 1

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            while True:
                if page == 1:
                    resp = await client.get(SERPAPI_URL, params=_params_for(scholar_id))
                else:
                    resp = await client.get(_append_api_key(next_url))

                if resp.status_code != 200:
                    if page == 1:
                        return _empty(
                            "failed",
                            f"SerpAPI HTTP {resp.status_code}: {resp.text[:200]}",
                        )
                    logger.warning(
                        f"[GS] Pagination stopped at page {page}: "
                        f"HTTP {resp.status_code}"
                    )
                    break

                data = resp.json()

                if "error" in data:
                    if page == 1:
                        return _empty("failed", str(data["error"]))
                    logger.warning(f"[GS] Page {page} error: {data['error']}")
                    break

                if page == 1:
                    cited_by = data.get("cited_by", {}) or {}
                    table = cited_by.get("table", []) or []
                    for row in table:
                        if "citations" in row:
                            citations_all = safe_int(row["citations"].get("all"))
                        elif "h_index" in row:
                            h_index_all = safe_int(row["h_index"].get("all"))
                        elif "i10_index" in row:
                            i10_index_all = safe_int(row["i10_index"].get("all"))

                    # NEW: capture the per-year citation graph
                    graph = cited_by.get("graph", []) or []
                    citation_graph = [
                        {
                            "year": safe_int(g.get("year")),
                            "citations": safe_int(g.get("citations")),
                        }
                        for g in graph
                        if g.get("year") is not None
                    ]

                    author_info = data.get("author", {}) or {}
                    profile_link = clean_url(author_info.get("link"))

                articles = data.get("articles", []) or []
                paper_count += len(articles)

                pagination = data.get("serpapi_pagination", {}) or {}
                next_url = pagination.get("next")
                if not next_url:
                    break

                page += 1
                if page > MAX_PAGES:
                    logger.warning(f"[GS] Stopping pagination at page {page} (safety cap)")
                    break

    except httpx.HTTPError as e:
        if page == 1:
            return _empty("failed", f"HTTP error: {e}")
        logger.warning(f"[GS] HTTP error on page {page}: {e}")
    except Exception as e:
        if page == 1:
            logger.exception(f"[GS] Unexpected error for {scholar_id}")
            return _empty("failed", f"Unexpected error: {e}")
        logger.exception(f"[GS] Unexpected error on page {page}")

    logger.info(
        f"[GS] {scholar_id} → papers={paper_count}, "
        f"citations={citations_all}, h-index={h_index_all}, "
        f"i-index={i10_index_all}"
    )

    return {
        "paper_count": paper_count,
        "citation_count": citations_all,
        "h_index": h_index_all,
        "i_index": i10_index_all,
        "profile_link": profile_link,
        "citation_graph": citation_graph,   # NEW
        "status": "success",
        "error": None,
    }


# ----------------------------------------------------------------------
# PAPERS — individual publications for /papers
# ----------------------------------------------------------------------
def _parse_authors(authors_str: str | None) -> list[str]:
    """
    GS returns authors as a single comma-separated string.
    Split carefully — some names contain commas (e.g. 'Smith, John').
    Heuristic: split on ', ' but rejoin single-letter initials.
    """
    if not authors_str:
        return []
    raw = safe_str(authors_str)
    # Replace " and " with comma for consistent splitting
    raw = raw.replace(" and ", ", ")
    parts = [p.strip() for p in raw.split(",") if p.strip()]

    # Heuristic: if a part is 1-3 chars (initials) and next part is short,
    # merge them. E.g. "Smith" "J" → "Smith J"
    merged: list[str] = []
    i = 0
    while i < len(parts):
        cur = parts[i]
        # If current is a short token and there's another short token, merge
        if len(cur) <= 3 and i + 1 < len(parts) and len(parts[i + 1]) <= 3:
            merged.append(f"{cur} {parts[i + 1]}")
            i += 2
        else:
            merged.append(cur)
            i += 1

    return merged


def _extract_year(article: dict) -> int | None:
    y = article.get("year")
    if y is None:
        return None
    try:
        return int(str(y).strip())
    except (ValueError, TypeError):
        return None


def _extract_journal(article: dict) -> str | None:
    """
    `publication` field is usually "Journal Name, Year" or
    "Journal Name, Vol(Issue), Pages, Year". Strip the trailing year
    and return just the publication name.
    """
    pub = safe_str(article.get("publication"))
    if not pub:
        return None

    # Remove the last segment if it looks like a year
    parts = [p.strip() for p in pub.split(",")]
    if parts and parts[-1].isdigit() and 1900 <= int(parts[-1]) <= 2100:
        parts = parts[:-1]
    result = ", ".join(parts).strip()
    return result or None


def _parse_article(article: dict) -> dict | None:
    """Convert one SerpAPI article entry into our normalized paper dict."""
    title = safe_str(article.get("title"))
    if not title:
        return None

    citation_id = safe_str(article.get("citation_id"))
    link = clean_url(article.get("link"))

    # Cited-by count
    cited_by = article.get("cited_by") or {}
    # GS sometimes returns it as a dict with "value"
    if isinstance(cited_by, dict):
        citations = safe_int(cited_by.get("value"))
    else:
        citations = safe_int(cited_by)

    return {
        "source": "google_scholar",
        "title": title,
        "authors": _parse_authors(article.get("authors")),
        "year": _extract_year(article),
        "date": str(_extract_year(article)) if _extract_year(article) else None,
        "journal": _extract_journal(article),
        "work_type": None,
        "contributors": [],
        "doi": None,                       # GS doesn't expose DOI in this endpoint
        "issn": [],
        "isbn": [],
        "wos_uid": None,
        "scopus_eid": None,
        "pubmed_id": None,
        "source_url": link,
        "external_id": citation_id or None,
        "citations": citations,             # GS-specific; not stored in DB
        "raw": article,
    }


async def fetch_papers(scholar_id: str | None) -> dict:
    """
    Fetch all publications for one Google Scholar author.

    Returns:
        { "status": "success"|"partial"|"failed",
          "error": str | None,
          "items": [ normalized paper dicts ] }
    """
    if not scholar_id or not scholar_id.strip():
        return {
            "status": "partial",
            "error": "No Google Scholar ID provided",
            "items": [],
        }

    scholar_id = scholar_id.strip()

    if not settings.SERPAPI_KEY:
        return {
            "status": "failed",
            "error": "SERPAPI_KEY not configured",
            "items": [],
        }

    items: list[dict] = []
    next_url: str | None = None
    page = 1

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            while True:
                if page == 1:
                    resp = await client.get(SERPAPI_URL, params=_params_for(scholar_id))
                else:
                    resp = await client.get(_append_api_key(next_url))

                if resp.status_code != 200:
                    if page == 1:
                        return {
                            "status": "failed",
                            "error": f"SerpAPI HTTP {resp.status_code}: {resp.text[:200]}",
                            "items": items,
                        }
                    logger.warning(
                        f"[GS] Papers pagination stopped at page {page}: "
                        f"HTTP {resp.status_code}"
                    )
                    break

                data = resp.json()

                if "error" in data:
                    if page == 1:
                        return {
                            "status": "failed",
                            "error": str(data["error"]),
                            "items": [],
                        }
                    logger.warning(f"[GS] Papers page {page} error: {data['error']}")
                    break

                articles = data.get("articles", []) or []
                for art in articles:
                    parsed = _parse_article(art)
                    if parsed:
                        items.append(parsed)

                pagination = data.get("serpapi_pagination", {}) or {}
                next_url = pagination.get("next")
                if not next_url:
                    break

                page += 1
                if page > MAX_PAGES:
                    logger.warning(
                        f"[GS] Papers pagination stopped at page {page} (safety cap)"
                    )
                    break

    except httpx.HTTPError as e:
        if page == 1:
            return {"status": "failed", "error": f"HTTP error: {e}", "items": []}
        logger.warning(f"[GS] Papers HTTP error on page {page}: {e}")
    except Exception as e:
        if page == 1:
            logger.exception(f"[GS] Unexpected error for {scholar_id}")
            return {"status": "failed", "error": f"Unexpected error: {e}", "items": []}
        logger.exception(f"[GS] Unexpected error on page {page}")

    logger.info(f"[GS] {scholar_id} → {len(items)} papers parsed")

    return {
        "status": "success" if items else "partial",
        "error": None if items else "No papers parsed",
        "items": items,
    }