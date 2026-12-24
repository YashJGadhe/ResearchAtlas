"""
Department R&D service.

Builds the data for the "Monthly R&D data collection" report used by the
college's perspective plan.

Categories each publication by:
    - Which source indexed it (WOS, Scopus, ORCID-only)
    - Work type (journal-article, conference-paper, book-chapter)

Produces a per-department matrix of counts.
"""

from collections import defaultdict

from app.core.database import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ----------------------------------------------------------------------
# Work-type classification
# ----------------------------------------------------------------------
JOURNAL_TYPES = {
    "journal-article", "journal", "article", "review", "review-article",
    "journal article", "review article",
}

CONFERENCE_TYPES = {
    "conference-paper", "conference", "proceedings",
    "proceedings-paper", "meeting", "conference paper",
    "proceedings paper",
}

BOOK_CHAPTER_TYPES = {
    "book-chapter", "chapter", "book chapter",
}

BOOK_TYPES = {
    "book", "edited-book", "monograph", "edited book",
}


def _classify_work_type(work_type: str | None) -> str:
    """
    Normalize the work_type string (case, spacing, hyphens) and
    classify into one of:
        'journal' | 'conference' | 'book-chapter' | 'book' | 'other'
    """
    if not work_type:
        return "other"

    # Normalize: lowercase, strip, collapse whitespace → single space
    normalized = " ".join(work_type.strip().lower().split())

    # Also build a hyphenated variant so both forms are checked
    hyphenated = normalized.replace(" ", "-")
    spaced = normalized.replace("-", " ")

    for variant in (normalized, hyphenated, spaced):
        if variant in JOURNAL_TYPES:
            return "journal"
        if variant in CONFERENCE_TYPES:
            return "conference"
        if variant in BOOK_CHAPTER_TYPES:
            return "book-chapter"
        if variant in BOOK_TYPES:
            return "book"

    return "other"


# ----------------------------------------------------------------------
# Paper categorization
# ----------------------------------------------------------------------
def _categorize_paper(p: dict) -> dict:
    """
    Given a paper doc, determine which RD buckets it belongs to.

    Returns a dict with booleans:
        { "wos_journal": bool, "scopus_journal": bool, "other_journal": bool,
          "wos_conference": bool, "scopus_conference": bool,
          "any_conference": bool, "book_chapter": bool,
          "has_10_citations": bool }
    """
    sources = p.get("sources") or []
    wt = _classify_work_type(p.get("work_type"))

    has_wos = "wos" in sources or bool(p.get("wos_uid"))
    has_scopus = "scopus" in sources or bool(p.get("scopus_eid"))
    has_gs = "google_scholar" in sources
    has_orcid = "orcid" in sources

    # Any other (IJ) = journal paper NOT in WoS, NOT in Scopus,
    # but appearing on ORCID (or GS)
    other_journal = wt == "journal" and not has_wos and not has_scopus and (has_orcid or has_gs)

    # 10 citations — needs citation count. We can use the paper's `citations`
    # field if GS returned it (only GS provides per-paper citations).
    citations = p.get("citations")
    try:
        has_10 = int(citations or 0) >= 10
    except (ValueError, TypeError):
        has_10 = False

    return {
        "wos_journal": has_wos and wt == "journal",
        "scopus_journal": has_scopus and wt == "journal",
        "other_journal": other_journal,
        "wos_conference": has_wos and wt == "conference",
        "scopus_conference": has_scopus and wt == "conference",
        "any_conference": wt == "conference",
        "book_chapter": wt == "book-chapter",
        "has_10_citations": has_10,
    }


# ----------------------------------------------------------------------
# Main builder
# ----------------------------------------------------------------------
async def build_department_rd() -> dict:
    """
    Return the R&D data matrix.

    Output:
        {
            "departments": ["CSE", "ECE", ...],      # sorted
            "parameters": [ {...}, ... ],            # 17 rows
        }

    Each parameter dict:
        {
            "sr_no": 1,
            "label": "WOS (IJ)",
            "values": {"CSE": 5, "ECE": 3, ..., "__total__": 11},
            "manual": False,                     # True = no auto data
        }
    """
    faculty_col = get_collection("faculty")
    papers_col = get_collection("publications")

    # ---- 1. Build faculty → department map ----
    faculty_dept: dict[str, str] = {}
    departments: set[str] = set()

    async for f in faculty_col.find({"deleted_at": None}, {"department": 1}):
        fid = str(f["_id"])
        dept = (f.get("department") or "Unassigned").strip()
        faculty_dept[fid] = dept
        departments.add(dept)

    departments = sorted(departments)
    if not departments:
        departments = ["Unassigned"]

    # ---- 2. Initialize counters ----
    # params[category][dept] = count
    params: dict[str, dict[str, int]] = {
        "wos_journal": defaultdict(int),
        "scopus_journal": defaultdict(int),
        "other_journal": defaultdict(int),
        "any_conference": defaultdict(int),
        "wos_conference": defaultdict(int),
        "scopus_conference": defaultdict(int),
        "book_chapter": defaultdict(int),
        "has_10_citations": defaultdict(int),
        "count_papers": defaultdict(int),
        "publications": defaultdict(int),
    }

    # ---- 3. Iterate all papers ----
    async for p in papers_col.find({}):
        fid = p.get("faculty_id")
        dept = faculty_dept.get(fid)
        if not dept:
            continue

        cats = _categorize_paper(p)
        for key in (
            "wos_journal", "scopus_journal", "other_journal",
            "wos_conference", "scopus_conference",
            "any_conference", "book_chapter", "has_10_citations",
        ):
            if cats.get(key):
                params[key][dept] += 1

        # Every paper counts for "count of papers" and "Publications"
        params["count_papers"][dept] += 1
        params["publications"][dept] += 1

    # ---- 4. Build the parameter list ----
    def _row(sr_no: int, label: str, key: str | None, manual: bool = False) -> dict:
        values: dict[str, int | str] = {}
        total = 0
        for d in departments:
            if manual or key is None:
                values[d] = "—"
            else:
                v = params[key].get(d, 0)
                values[d] = v
                total += v
        values["__total__"] = "—" if manual else total
        return {
            "sr_no": sr_no,
            "label": label,
            "values": values,
            "manual": manual,
        }

    parameters = [
        _row(1, "WOS (IJ)", "wos_journal"),
        _row(2, "Scopus (IJ)", "scopus_journal"),
        _row(3, "UGC approved (IJ)", None, manual=True),
        _row(4, "Any other (IJ)", "other_journal"),
        _row(5, "Conferences (any)", "any_conference"),
        _row(6, "WOS (IC)", "wos_conference"),
        _row(7, "Scopus (IC)", "scopus_conference"),
        _row(8, "No of books", None, manual=True),
        _row(9, "No of book Chapter", "book_chapter"),
        _row(10, "Monogram/Copyright", None, manual=True),
        _row(11, "10 citations", "has_10_citations"),
        _row(12, "count of papers", "count_papers"),
        _row(13, "Publications", "publications"),
        _row(14, "Received (number)", None, manual=True),
        _row(15, "Received (Amount)", None, manual=True),
        _row(16, "or count)", None, manual=True),
        _row(17, "Consultancy (Amount)", None, manual=True),
    ]

    logger.info(
        f"[Dept RD] Built report: {len(departments)} departments, "
        f"{len(parameters)} parameters"
    )

    return {
        "departments": departments,
        "parameters": parameters,
    }