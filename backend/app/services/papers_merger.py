"""
Merge publications from multiple sources into unique rows.

Two publications are considered the same if:
    1. They share a DOI (case-insensitive, no https://doi.org/ prefix), OR
    2. They have identical normalized title + same year

Field priority when merging (first wins):
    scopus > wos > google_scholar > orcid

The output row has:
    - `sources`:           [ "orcid", "scopus" ]
    - `per_source`:        { "orcid": {..}, "scopus": {..} }
    - Best merged fields at the top level (title, authors, doi, ...)
"""

import re

from app.utils.logger import get_logger
from app.utils.helpers import safe_str

logger = get_logger(__name__)

# Higher index = higher priority (wins when values conflict)
# ORDER: Scopus > WoS > Google Scholar > ORCID
SOURCE_PRIORITY = ["orcid", "google_scholar", "wos", "scopus"]


# ----------------------------------------------------------------------
# Normalization
# ----------------------------------------------------------------------
def _normalize_doi(doi: str | None) -> str | None:
    if not doi:
        return None
    d = safe_str(doi).lower()
    d = re.sub(r"^https?://(dx\.)?doi\.org/", "", d)
    return d or None


def _normalize_title(title: str | None) -> str:
    if not title:
        return ""
    t = safe_str(title).lower()
    # Remove non-alphanumeric (spaces, punctuation, unicode)
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


def _merge_key(p: dict) -> str:
    """Return a stable merge identity for a publication."""
    doi = _normalize_doi(p.get("doi"))
    if doi:
        return f"doi:{doi}"
    title = _normalize_title(p.get("title"))
    year = p.get("year") or ""
    return f"title:{title}|{year}"


# ----------------------------------------------------------------------
# Merge
# ----------------------------------------------------------------------
def merge_papers(papers: list[dict]) -> list[dict]:
    """
    Merge papers from multiple sources. Input papers MUST have a `source`
    string field. Returns a list of merged papers.
    """
    buckets: dict[str, dict] = {}

    for p in papers:
        key = _merge_key(p)
        if not key or key == "title:|":
            continue

        src = (p.get("source") or "").strip().lower()
        if not src:
            continue

        if key not in buckets:
            buckets[key] = {
                "_sources": {},   # src -> raw paper payload
            }
        # Prefer the first occurrence per source (keeps data stable)
        if src not in buckets[key]["_sources"]:
            buckets[key]["_sources"][src] = p

    merged: list[dict] = []
    for key, bucket in buckets.items():
        row = _merge_bucket(bucket["_sources"])
        if row:
            merged.append(row)

    logger.info(
        f"[Merger] {len(papers)} input papers → {len(merged)} unique"
    )
    return merged


def _merge_bucket(sources_map: dict[str, dict]) -> dict:
    """
    Take all source-level papers for one unique publication and produce
    a single merged row.
    """
    # Order sources by priority (highest first)
    ordered = sorted(
        sources_map.items(),
        key=lambda kv: (
            -SOURCE_PRIORITY.index(kv[0]) if kv[0] in SOURCE_PRIORITY else 999
        ),
    )

    result: dict = {
        "sources": [],
        "per_source": {},
        "title": "",
        "authors": [],
        "year": None,
        "date": None,
        "journal": None,
        "work_type": None,
        "contributors": [],
        "doi": None,
        "issn": [],
        "isbn": [],
        "wos_uid": None,
        "scopus_eid": None,
        "pubmed_id": None,
        "source_url": None,
        "citations": 0,
        "author_affiliations": [],
    }

    # Merge scalar fields: first non-empty wins (respects priority order)
    scalar_fields = [
        "title", "year", "date", "journal", "work_type",
        "doi", "wos_uid", "scopus_eid", "pubmed_id", "source_url",
    ]
    list_fields = ["authors", "contributors", "issn", "isbn"]

    for src, p in ordered:
        result["sources"].append(src)
        result["per_source"][src] = {
            k: v
            for k, v in p.items()
            if k not in ("raw",)
        }

        for f in scalar_fields:
            if result[f] in (None, "", []):
                v = p.get(f)
                if v not in (None, "", []):
                    result[f] = v

        for f in list_fields:
            new_list = p.get(f) or []
            old_list = result[f] or []
            # Prefer the LONGER list — a paper's full author list is more
            # valuable than a single-author fallback from another source.
            if len(new_list) > len(old_list):
                result[f] = list(new_list)
        
        # Citations: take the MAX across sources
        c = p.get("citations")
        if c is not None:
            try:
                c_int = int(c)
                if c_int > result.get("citations", 0):
                    result["citations"] = c_int
            except (ValueError, TypeError):
                pass

        # author_affiliations: prefer non-empty list from any source
        new_affils = p.get("author_affiliations") or []
        old_affils = result["author_affiliations"] or []
        if not old_affils and new_affils:
            result["author_affiliations"] = list(new_affils)
        elif len(new_affils) > len(old_affils):
            result["author_affiliations"] = list(new_affils)

    # Ensure source_url points to the highest-priority source that has one
    if not result["source_url"]:
        for src, _ in ordered:
            u = sources_map[src].get("source_url")
            if u:
                result["source_url"] = u
                break

    return result