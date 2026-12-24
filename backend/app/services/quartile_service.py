"""
Quartile lookup service.

For each paper, determine its journal quartile (Q1..Q4) by matching
against the `sjr_journals` collection.

Matching strategy:
    1. Normalize the paper's journal name and ISSN list.
    2. Try exact match on `title_normalized`.
    3. Fall back to fuzzy match with SequenceMatcher ratio ≥ 0.92.
    4. Consider only SCImago years within the paper's 10-year window.
    5. Return the BEST (highest priority) quartile among matches.
       Priority: Q1 > Q2 > Q3 > Q4.
"""

from collections import defaultdict
from difflib import SequenceMatcher

from app.core.database import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Minimum similarity to accept a fuzzy title match
FUZZY_THRESHOLD = 0.85

# Q1 is best
QUARTILE_RANK = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}

# If we only have recent SCImago data, use the latest year for all papers.
# Set USE_LATEST_YEAR=True to force all lookups against the most recent year
# in the sjr_journals collection. Set to False to use a windowed approach.
USE_LATEST_YEAR = True
WINDOW_YEARS = 10


# ----------------------------------------------------------------------
# Normalization
# ----------------------------------------------------------------------
import re


def _normalize_title(title: str | None) -> str:
    """Aggressive normalization for cross-source matching."""
    if not title:
        return ""
    t = str(title).lower()

    # Decode HTML entities and common variants
    t = t.replace("&amp;", "and").replace("&", "and")

    # Strip leading articles
    t = re.sub(r"^(the|a|an)\s+", "", t)

    # Common suffix/prefix variations
    t = re.sub(r"\s*\(proceedings\)\s*$", "", t)
    t = re.sub(r"\s*\(conference proceedings\)\s*$", "", t)

    # Collapse non-alphanumeric to spaces
    t = re.sub(r"[^a-z0-9]+", " ", t)
    return t.strip()


def _normalize_issn_list(issns) -> list[str]:
    """Normalize ['18650929 18650937', '18650929'] → ['1865-0929', '1865-0937']"""
    out: list[str] = []
    for raw in (issns or []):
        s = str(raw).strip()
        digits = re.findall(r"\d{4}", s)
        for i in range(0, len(digits) - 1, 2):
            norm = f"{digits[i]}-{digits[i + 1]}"
            if norm not in out:
                out.append(norm)
    return out


def _pick_best_quartile(rows: list[dict]) -> str | None:
    """Return the highest-priority quartile across multiple SCImago rows."""
    if not rows:
        return None
    best = None
    best_rank = 999
    for r in rows:
        q = r.get("quartile")
        if q and QUARTILE_RANK.get(q, 999) < best_rank:
            best = q
            best_rank = QUARTILE_RANK[q]
    return best


# ----------------------------------------------------------------------
# Lookup
# ----------------------------------------------------------------------
async def lookup_quartile(
    journal_name: str | None,
    issn_list: list[str] | None,
    paper_year: int | None,
) -> str | None:
    """
    Return the best quartile for the given journal (or None).
    """
    col = get_collection("sjr_journals")

    # Determine which SCImago years to search
    if USE_LATEST_YEAR:
        # Use the latest SCImago year available for all papers
        latest = await col.find_one(
            {}, {"year": 1}, sort=[("year", -1)]
        )
        years = [latest["year"]] if latest else None
    elif paper_year:
        years = list(range(paper_year - WINDOW_YEARS + 1, paper_year + 1))
    else:
        years = None  # all years

    # ---- 1. Try ISSN match ----
    normalized_issns = _normalize_issn_list(issn_list)
    if normalized_issns:
        query: dict = {"issn": {"$in": normalized_issns}}
        if years:
            query["year"] = {"$in": years}
        cursor = col.find(query)
        rows = await cursor.to_list(length=50)
        if rows:
            return _pick_best_quartile(rows)

    # ---- 2. Try exact title match ----
    norm_title = _normalize_title(journal_name)
    if not norm_title:
        return None

    query = {"title_normalized": norm_title}
    if years:
        query["year"] = {"$in": years}
    cursor = col.find(query)
    rows = await cursor.to_list(length=50)
    if rows:
        return _pick_best_quartile(rows)

    # ---- 3. Fuzzy title match ----
    # Load candidates by first word to reduce search space
    first_word = norm_title.split(" ", 1)[0] if norm_title else ""
    if len(first_word) < 3:
        return None

    query = {"title_normalized": {"$regex": f"^{re.escape(first_word)}\\b"}}
    if years:
        query["year"] = {"$in": years}
    cursor = col.find(query, {"title_normalized": 1, "quartile": 1, "year": 1})
    candidates = await cursor.to_list(length=500)

    best_row = None
    best_ratio = 0.0
    for c in candidates:
        ratio = SequenceMatcher(None, norm_title, c["title_normalized"]).ratio()
        if ratio > best_ratio and ratio >= FUZZY_THRESHOLD:
            best_ratio = ratio
            best_row = c

    if best_row:
        # Re-fetch all years of this title to pick best quartile
        query = {"title_normalized": best_row["title_normalized"]}
        if years:
            query["year"] = {"$in": years}
        cursor = col.find(query)
        rows = await cursor.to_list(length=50)
        return _pick_best_quartile(rows)

    return None


# ----------------------------------------------------------------------
# Backfill
# ----------------------------------------------------------------------
async def backfill_all_papers() -> dict:
    """
    Recompute the quartile for every paper that has a journal name.
    Returns a summary.
    """
    papers = get_collection("publications")

    total = 0
    updated = 0
    matched = 0
    by_quartile: dict[str, int] = defaultdict(int)

    async for p in papers.find({}, {"journal": 1, "issn": 1, "year": 1, "quartile": 1}):
        total += 1
        q = await lookup_quartile(
            journal_name=p.get("journal"),
            issn_list=p.get("issn"),
            paper_year=p.get("year"),
        )
        if q:
            matched += 1
            by_quartile[q] += 1

        if q != p.get("quartile"):
            await papers.update_one({"_id": p["_id"]}, {"$set": {"quartile": q}})
            updated += 1

    logger.info(
        f"[Quartile] Backfill: {total} papers, {matched} matched, "
        f"{updated} updated. Distribution: {dict(by_quartile)}"
    )

    return {
        "total": total,
        "matched": matched,
        "updated": updated,
        "by_quartile": dict(by_quartile),
    }