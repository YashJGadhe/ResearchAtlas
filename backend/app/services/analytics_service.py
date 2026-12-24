"""
Year-wise analytics service.

Builds two types of year-wise data:

    1. GS citation graph   — {year: citations} (real data from SerpAPI)
    2. Papers per year     — {year: paper_count} (grouped from `publications`)

For Scopus, WoS, and ORCID only the paper-count breakdown is available
(via the stored `publications` collection). Real year-wise citation data
is only exposed by Google Scholar.
"""

from collections import defaultdict
from datetime import datetime

from app.core.database import get_collection
from app.utils.logger import get_logger
from app.utils.helpers import safe_int

logger = get_logger(__name__)


# ----------------------------------------------------------------------
# Year range
# ----------------------------------------------------------------------
def _build_year_range(rows: list[dict]) -> list[int]:
    """
    Compute the year range across all faculty analytics rows.
    Starts at the earliest year with data, ends at current year.
    """
    years: set[int] = set()
    current_year = datetime.now().year

    for r in rows:
        for key in ("gs_citations", "gs_papers", "scopus_papers",
                    "wos_papers", "orcid_papers"):
            for y_str in (r.get(key) or {}).keys():
                try:
                    years.add(int(y_str))
                except (ValueError, TypeError):
                    pass

    if not years:
        return list(range(current_year - 5, current_year + 1))

    start = min(years)
    end = max(current_year, max(years))
    return list(range(start, end + 1))


# ----------------------------------------------------------------------
# Build one faculty's analytics row
# ----------------------------------------------------------------------
async def build_faculty_analytics(faculty_doc: dict) -> dict:
    """
    Return year-wise analytics for one faculty:
        {
            "faculty_id": str,
            "faculty_name": str,
            "gs_citations": {year: int},        # true per-year citations
            "gs_papers": {year: int},
            "scopus_papers": {year: int},
            "wos_papers": {year: int},
            "orcid_papers": {year: int},
            "gs_citation_total": int,
            "gs_paper_total": int,
            "scopus_paper_total": int,
            "wos_paper_total": int,
            "orcid_paper_total": int,
        }
    """
    fid = str(faculty_doc["_id"])
    fname = faculty_doc.get("name", "Unknown")

    papers_col = get_collection("publications")
    metrics_col = get_collection("faculty_metrics")

    # ---- GS citation graph (from stored metrics) ----
    metrics = await metrics_col.find_one({"faculty_id": fid}) or {}
    gs = metrics.get("google_scholar") or {}
    graph = gs.get("citation_graph") or []

    gs_citations: dict[int, int] = {}
    for entry in graph:
        try:
            y = int(entry.get("year"))
            c = int(entry.get("citations") or 0)
            if y:
                gs_citations[y] = gs_citations.get(y, 0) + c
        except (ValueError, TypeError):
            continue

    # ---- Papers per year, per source ----
    gs_papers: dict[int, int] = defaultdict(int)
    scopus_papers: dict[int, int] = defaultdict(int)
    wos_papers: dict[int, int] = defaultdict(int)
    orcid_papers: dict[int, int] = defaultdict(int)

    async for p in papers_col.find(
        {"faculty_id": fid}, {"year": 1, "sources": 1}
    ):
        y = p.get("year")
        if not y:
            continue
        try:
            y = int(y)
        except (ValueError, TypeError):
            continue

        sources = p.get("sources") or []
        if "google_scholar" in sources:
            gs_papers[y] += 1
        if "scopus" in sources:
            scopus_papers[y] += 1
        if "wos" in sources:
            wos_papers[y] += 1
        if "orcid" in sources:
            orcid_papers[y] += 1

    # ---- GS paper count fallback ----
    # If the papers collection has no GS-sourced papers (because we last
    # fetched without GS), we still know the authoritative GS paper count
    # from the metrics doc. Use it as the total.
    gs_paper_total = sum(gs_papers.values())
    if gs_paper_total == 0:
        gs_paper_total = safe_int(gs.get("paper_count"))
        logger.debug(
            f"[Analytics] {fname}: no GS papers in publications, "
            f"using metrics paper_count={gs_paper_total}"
        )

    return {
        "faculty_id": fid,
        "faculty_name": fname,
        "gs_citations": dict(gs_citations),
        "gs_papers": dict(gs_papers),
        "scopus_papers": dict(scopus_papers),
        "wos_papers": dict(wos_papers),
        "orcid_papers": dict(orcid_papers),
        "gs_citation_total": sum(gs_citations.values()),
        "gs_paper_total": gs_paper_total,
        "scopus_paper_total": sum(scopus_papers.values()),
        "wos_paper_total": sum(wos_papers.values()),
        "orcid_paper_total": sum(orcid_papers.values()),
    }


# ----------------------------------------------------------------------
# Build for ALL faculty
# ----------------------------------------------------------------------
async def build_all_analytics() -> dict:
    """
    Return:
        {
            "years": [2010, 2011, ...],           # union of all years
            "rows": [ {faculty_id, faculty_name, gs_citations, ...}, ... ],
        }
    """
    faculty_col = get_collection("faculty")

    rows: list[dict] = []
    async for f in faculty_col.find({"deleted_at": None}).sort("name", 1):
        row = await build_faculty_analytics(f)
        rows.append(row)

    years_set: set[int] = set()
    for r in rows:
        for k in (
            r["gs_citations"].keys(),
            r["gs_papers"].keys(),
            r["scopus_papers"].keys(),
            r["wos_papers"].keys(),
            r["orcid_papers"].keys(),         # ← NEW
        ):
            years_set.update(int(y) for y in k)

    current_year = datetime.now().year
    years_set.add(current_year)

    if not years_set:
        years_set = set(range(current_year - 5, current_year + 1))

    years = sorted(years_set)
    logger.info(
        f"[Analytics] Built year-wise data for {len(rows)} faculty, "
        f"{len(years)} years"
    )

    return {"years": years, "rows": rows}