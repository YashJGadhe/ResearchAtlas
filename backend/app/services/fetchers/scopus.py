"""
Scopus fetcher using Elsevier Search API.

Two functions:
    fetch_metrics(scopus_author_id)          → aggregate metrics (used on /faculty)
    fetch_papers(scopus_author_id, orcid_id) → individual publications (used on /papers)

Why Search API:
    Our key is not authorized for the Author Retrieval / METRICS view,
    but the Search API works and returns rich per-paper metadata.

Pagination:
    This API tier caps `count` at 25 per page. We page through all results.
"""

import httpx

from app.core.config import settings
from app.utils.logger import get_logger
from app.utils.helpers import safe_int, safe_str

logger = get_logger(__name__)

SCOPUS_SEARCH_URL = "https://api.elsevier.com/content/search/scopus"

# This API tier rejects `count > 25`.
MAX_RESULTS_PER_PAGE = 25

# Safety cap so we never loop forever on a huge author.
MAX_TOTAL_RESULTS = 2000


# ----------------------------------------------------------------------
# Common helpers
# ----------------------------------------------------------------------
def _empty(status: str = "failed", error: str | None = None) -> dict:
    return {
        "paper_count": 0,
        "citation_count": 0,
        "h_index": 0,
        "i_index": None,
        "profile_link": "",
        "status": status,
        "error": error,
    }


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


def _build_search_url(scopus_author_id: str, start: int) -> str:
    """
    Build the request URL manually.

    We do NOT pass `field=` because:
        - The default fields already include `affiliation`
        - Specifying a custom field list causes APIKEY_INVALID
          for our subscription tier
    """
    return (
        f"{SCOPUS_SEARCH_URL}"
        f"?query=AU-ID({scopus_author_id})"
        f"&count={MAX_RESULTS_PER_PAGE}"
        f"&start={start}"
    )


# ----------------------------------------------------------------------
# METRICS — aggregate numbers for /faculty
# ----------------------------------------------------------------------
async def fetch_metrics(scopus_author_id: str | None) -> dict:
    """
    Fetch aggregate metrics for a Scopus author via the Search API.

    Paginates through all publications, then computes:
        - paper_count = totalResults
        - citation_count = sum(citedby-count)
        - h_index = computed from the citation list
    """
    if not scopus_author_id or not scopus_author_id.strip():
        return _empty("partial", "No Scopus Author ID provided")

    scopus_author_id = scopus_author_id.strip()

    if not settings.SCOPUS_API_KEY:
        return _empty("failed", "SCOPUS_API_KEY not configured")

    headers = {
        "X-ELS-APIKey": settings.SCOPUS_API_KEY,
        "Accept": "application/json",
    }

    citation_values: list[int] = []
    total_citations = 0
    total_results = 0
    start = 0

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            while True:
                url = _build_search_url(scopus_author_id, start)
                resp = await client.get(url, headers=headers)

                if resp.status_code == 401:
                    return _empty("failed", "Invalid Scopus API key")
                if resp.status_code == 403:
                    return _empty(
                        "failed",
                        "Scopus API access forbidden (check subscription)",
                    )
                if resp.status_code == 429:
                    return _empty("failed", "Scopus rate limit exceeded")
                if resp.status_code == 400:
                    els_status = resp.headers.get("X-ELS-Status", "")
                    return _empty(
                        "failed",
                        f"Scopus 400 Bad Request: {els_status or resp.text[:200]}",
                    )
                resp.raise_for_status()
                data = resp.json()

                search_results = data.get("search-results", {}) or {}
                entries = search_results.get("entry", []) or []

                # Scopus returns [{"error": "..."}] when there are no matches.
                if entries and isinstance(entries[0], dict) and "error" in entries[0]:
                    break

                if start == 0:
                    total_results = safe_int(
                        search_results.get("opensearch:totalResults")
                    )
                    if total_results == 0:
                        return _empty(
                            "partial", "Author has no publications in Scopus"
                        )

                if not entries:
                    break

                for entry in entries:
                    c = safe_int(entry.get("citedby-count"))
                    citation_values.append(c)
                    total_citations += c

                start += MAX_RESULTS_PER_PAGE

                if start >= total_results or start >= MAX_TOTAL_RESULTS:
                    break

    except httpx.HTTPError as e:
        logger.warning(f"[Scopus] HTTP error for {scopus_author_id}: {e}")
        return _empty("failed", f"HTTP error: {e}")
    except Exception as e:
        logger.exception(f"[Scopus] Unexpected error for {scopus_author_id}")
        return _empty("failed", f"Unexpected error: {e}")

    if total_results == 0:
        return _empty("partial", "Author has no publications in Scopus")

    h_index = _compute_h_index(citation_values)

    profile_link = (
        f"https://www.scopus.com/authid/detail.uri?authorId={scopus_author_id}"
    )

    logger.info(
        f"[Scopus] {scopus_author_id} → papers={total_results}, "
        f"citations={total_citations}, h-index={h_index}"
    )

    return {
        "paper_count": total_results,
        "citation_count": total_citations,
        "h_index": h_index,
        "i_index": None,
        "profile_link": profile_link,
        "status": "success",
        "error": None,
    }


# ----------------------------------------------------------------------
# PAPERS — individual publications for /papers
# ----------------------------------------------------------------------
def _parse_issn(entry: dict) -> list[str]:
    """Return ISSN + eISSN, deduplicated."""
    out: list[str] = []
    for key in ("prism:issn", "prism:eIssn"):
        v = safe_str(entry.get(key))
        if v and v not in out:
            out.append(v)
    return out


def _parse_isbn(entry: dict) -> list[str]:
    """Normalize Scopus's odd ISBN shapes into a flat list of strings."""
    isbn = entry.get("prism:isbn")
    if not isbn:
        return []

    # Scopus sometimes returns [{"@_fa": "true", "$": "978-..."}]
    if isinstance(isbn, list):
        out: list[str] = []
        for item in isbn:
            if isinstance(item, dict):
                v = item.get("$") or item.get("value")
                if v:
                    out.append(str(v))
            elif isinstance(item, str):
                out.append(item)
        return out

    if isinstance(isbn, dict):
        v = isbn.get("$") or isbn.get("value")
        return [str(v)] if v else []

    return [str(isbn)]


def _parse_authors(entry: dict) -> list[str]:
    """Extract the full author list from `author`, else fall back to dc:creator."""
    authors_field = entry.get("author")
    if not authors_field:
        creator = safe_str(entry.get("dc:creator"))
        return [creator] if creator else []

    if isinstance(authors_field, dict):
        authors_field = [authors_field]
    if not isinstance(authors_field, list):
        return []

    out: list[str] = []
    for a in authors_field:
        if not isinstance(a, dict):
            continue
        name = safe_str(a.get("authname") or a.get("dc:creator"))
        if name:
            out.append(name)
    return out


def _extract_author_affiliations(entry: dict) -> list[dict]:
    """
    Return a list of {name, affiliation} for each author.

    Scopus returns affiliations in one of two shapes:
        - entry.author[].affiliation.affilname  (author-level)
        - entry.affiliation[]                   (paper-level list)

    When only paper-level data is available, we return one entry
    per affiliation. This ensures external-institution affiliations
    are never dropped, even if the author count is smaller.
    """
    authors = _parse_authors(entry)

    # Try author-level first
    authors_field = entry.get("author")
    if isinstance(authors_field, dict):
        authors_field = [authors_field]
    if not isinstance(authors_field, list):
        authors_field = []

    inline: dict[int, str] = {}
    for i, a in enumerate(authors_field):
        if not isinstance(a, dict):
            continue
        affil = a.get("affiliation")
        name = None
        if isinstance(affil, dict):
            name = safe_str(affil.get("affilname"))
        elif isinstance(affil, list) and affil:
            first = affil[0]
            if isinstance(first, dict):
                name = safe_str(first.get("affilname"))
        elif isinstance(affil, str):
            name = safe_str(affil)
        if name:
            inline[i] = name

    # Top-level `affiliation` array
    top_names: list[str] = []
    entry_affil = entry.get("affiliation")
    if isinstance(entry_affil, dict):
        entry_affil = [entry_affil]
    if isinstance(entry_affil, list):
        for a in entry_affil:
            if isinstance(a, dict):
                n = safe_str(a.get("affilname"))
                if n:
                    top_names.append(n)

    # ---- Case 1: only top-level affiliations, no authors ----
    if not authors and top_names:
        return [{"name": None, "affiliation": n} for n in top_names]

    # ---- Case 2: authors + inline affiliations ----
    out: list[dict] = []
    for i, name in enumerate(authors):
        affil = inline.get(i)
        if not affil and top_names:
            affil = top_names[i] if i < len(top_names) else top_names[0]
        out.append({"name": name, "affiliation": affil})

    # ---- Case 3: authors have affiliations, but top-level has MORE ----
    # If we have extra top-level affiliations not yet used, append them
    # as anonymous entries so external-institution detection works.
    used = {a.get("affiliation") for a in out if a.get("affiliation")}
    for name in top_names:
        if name not in used:
            out.append({"name": None, "affiliation": name})

    return out


def _extract_year(entry: dict) -> int | None:
    """Get the year from prism:coverDate (YYYY-MM-DD)."""
    cd = safe_str(entry.get("prism:coverDate"))
    if not cd:
        return None
    try:
        return int(cd[:4])
    except (ValueError, TypeError):
        return None


def _extract_date(entry: dict) -> str | None:
    """Return the coverDate as 'YYYY-MM-DD' or 'YYYY-MM' when partial."""
    return safe_str(entry.get("prism:coverDate")) or None


def _parse_entry(entry: dict) -> dict | None:
    """Convert a Scopus search-result entry into a normalized paper dict."""
    title = safe_str(entry.get("dc:title"))
    if not title:
        return None

    eid = safe_str(entry.get("eid"))
    scopus_id = safe_str(entry.get("dc:identifier"))
    doi = safe_str(entry.get("prism:doi")) or None

    # Scopus returns citations as "citedby-count" (string)
    citations = safe_int(entry.get("citedby-count"))

    # Build a source_url that opens the Scopus record page
    source_url = None
    if eid:
        source_url = f"https://www.scopus.com/record/display.uri?eid={eid}"
    elif scopus_id:
        sid = scopus_id.replace("SCOPUS_ID:", "").strip()
        source_url = f"https://www.scopus.com/record/display.uri?eid=2-s2.0-{sid}"

    return {
        "source": "scopus",
        "title": title,
        "authors": _parse_authors(entry),
        "year": _extract_year(entry),
        "date": _extract_date(entry),
        "journal": safe_str(entry.get("prism:publicationName")) or None,
        "work_type": safe_str(entry.get("subtypeDescription")) or None,
        "contributors": [],
        "doi": doi,
        "issn": _parse_issn(entry),
        "isbn": _parse_isbn(entry),
        "wos_uid": None,
        "scopus_eid": eid or None,
        "pubmed_id": safe_str(entry.get("pubmed-id")) or None,
        "source_url": source_url,
        "external_id": eid or scopus_id or None,
        "citations": citations,
        "raw": entry,
    }


async def fetch_papers(
    scopus_author_id: str | None,
    orcid_id: str | None = None,   # currently unused, reserved for future
) -> dict:
    """
    Fetch all publications for a Scopus author via the Search API.

    Returns:
        {
            "status": "success" | "partial" | "failed",
            "error": str | None,
            "items": [ normalized paper dicts ],
        }
    """
    if not scopus_author_id or not scopus_author_id.strip():
        return {
            "status": "partial",
            "error": "No Scopus Author ID provided",
            "items": [],
        }

    scopus_author_id = scopus_author_id.strip()

    if not settings.SCOPUS_API_KEY:
        return {
            "status": "failed",
            "error": "SCOPUS_API_KEY not configured",
            "items": [],
        }

    headers = {
        "X-ELS-APIKey": settings.SCOPUS_API_KEY,
        "Accept": "application/json",
    }

    items: list[dict] = []
    total_results = 0
    start = 0

    try:
        async with httpx.AsyncClient(timeout=45.0) as client:
            while True:
                url = _build_search_url(scopus_author_id, start)
                resp = await client.get(url, headers=headers)

                if resp.status_code == 401:
                    return {
                        "status": "failed",
                        "error": "Invalid Scopus API key",
                        "items": items,
                    }
                if resp.status_code == 403:
                    return {
                        "status": "failed",
                        "error": "Scopus API access forbidden",
                        "items": items,
                    }
                if resp.status_code == 429:
                    return {
                        "status": "failed",
                        "error": "Scopus rate limit exceeded",
                        "items": items,
                    }
                if resp.status_code == 400:
                    els = resp.headers.get("X-ELS-Status", "")
                    return {
                        "status": "failed",
                        "error": f"Scopus 400: {els or resp.text[:200]}",
                        "items": items,
                    }
                resp.raise_for_status()
                data = resp.json()

                search_results = data.get("search-results", {}) or {}
                entries = search_results.get("entry", []) or []

                # Scopus returns [{"error": "..."}] when there are no matches.
                if entries and isinstance(entries[0], dict) and "error" in entries[0]:
                    break

                if start == 0:
                    total_results = safe_int(
                        search_results.get("opensearch:totalResults")
                    )
                    if total_results == 0:
                        return {
                            "status": "partial",
                            "error": "Author has no publications in Scopus",
                            "items": [],
                        }

                if not entries:
                    break

                for entry in entries:
                    parsed = _parse_entry(entry)
                    if parsed:
                        items.append(parsed)

                start += MAX_RESULTS_PER_PAGE
                if start >= total_results or start >= MAX_TOTAL_RESULTS:
                    break

    except httpx.HTTPError as e:
        logger.warning(f"[Scopus] HTTP error for {scopus_author_id}: {e}")
        return {
            "status": "failed",
            "error": f"HTTP error: {e}",
            "items": items,
        }
    except Exception as e:
        logger.exception(f"[Scopus] Unexpected error for {scopus_author_id}")
        return {
            "status": "failed",
            "error": f"Unexpected error: {e}",
            "items": items,
        }

    logger.info(f"[Scopus] {scopus_author_id} → {len(items)} papers parsed")

    return {
        "status": "success" if items else "partial",
        "error": None if items else "No papers parsed",
        "items": items,
    }