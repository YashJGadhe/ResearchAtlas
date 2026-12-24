"""
Monthly R&D snapshot service.

Handles:
    - Taking a snapshot for a given year+month
    - Listing snapshots (with computed deltas vs previous month)
    - Computing the R&D matrix for a given time window

The R&D matrix mirrors the college's perspective-plan template:
    13 fixed departments (CSE, IT, MECH, ...)
    17 parameters (WOS IJ, Scopus IJ, ..., Consultancy Amount)

Auto-filled rows: 1, 2, 4, 5, 6, 7, 9, 11, 12, 13
Manual rows:       3, 8, 10, 14, 15, 16, 17

Date semantics:
    "Papers published in August 2026" → matches `date` field starting with
    "2026-08" (or `year` == 2026 when `date` is only YYYY).
"""

from datetime import datetime, timezone
from typing import Any

from app.core.database import get_collection
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ----------------------------------------------------------------------
# Fixed department list — matches the college template exactly
# ----------------------------------------------------------------------
FIXED_DEPARTMENTS: list[str] = [
    "CSE", "IT", "MECH", "ETRX", "ETC", "CIVIL", "EE", "FY",
    "AI", "MBA", "DIC",
]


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
# Matrix computation
# ----------------------------------------------------------------------
async def compute_rd_matrix(
    year: int | None = None,
    month: int | None = None,
) -> dict[str, dict[str, int]]:
    """
    Compute the R&D matrix for papers PUBLISHED in the given month.

    Filter logic:
        - If `year` is provided and `month` is provided:
              match `date` starting with "YYYY-MM" OR (`year` == YYYY
              and `date` has no month info)
        - If only `year` is provided:
              match papers whose `year` == YYYY
        - If neither is provided:
              all-time

    Returns:
        {
            "wos_journal": {"CSE": 5, "IT": 0, ...},
            "scopus_journal": {...},
            ...
        }
    """
    faculty_col = get_collection("faculty")
    papers_col = get_collection("publications")

    # ---- Faculty → department map ----
    faculty_dept: dict[str, str] = {}
    async for f in faculty_col.find({"deleted_at": None}, {"department": 1}):
        fid = str(f["_id"])
        dept = (f.get("department") or "CSE").strip().upper()
        if dept not in FIXED_DEPARTMENTS:
            dept = "CSE"
        faculty_dept[fid] = dept

    # ---- Initialize matrix ----
    keys = [
        "wos_journal", "scopus_journal", "other_journal",
        "any_conference", "wos_conference", "scopus_conference",
        "book_chapter", "has_10_citations", "joint_publications",
        "count_papers",
        "q1_papers", "q2_papers", "q3_papers", "q4_papers",
        "books",
        "internal_joint",       # NEW
        "external_joint",       # NEW
    ]
    matrix: dict[str, dict[str, int]] = {
        k: {d: 0 for d in FIXED_DEPARTMENTS} for k in keys
    }

    # ---- Build query ----
    query: dict[str, Any] = {}
    if year is not None and month is not None:
        ymd_prefix = f"{year:04d}-{month:02d}"
        # Papers whose `date` starts with "YYYY-MM", OR have only year set
        query["$or"] = [
            {"date": {"$regex": f"^{ymd_prefix}"}},
            {"year": year, "date": {"$in": [None, ""]}},
        ]
    elif year is not None:
        query["year"] = year

    # ---- Iterate papers ----
    async for p in papers_col.find(query):
        fid = p.get("faculty_id")
        dept = faculty_dept.get(fid)
        if not dept:
            continue

        sources = p.get("sources") or []
        wt = _classify_work_type(p.get("work_type"))

        has_wos = "wos" in sources or bool(p.get("wos_uid"))
        has_scopus = "scopus" in sources or bool(p.get("scopus_eid"))
        has_orcid = "orcid" in sources
        has_gs = "google_scholar" in sources

        if has_wos and wt == "journal":
            matrix["wos_journal"][dept] += 1

        if has_scopus and wt == "journal":
            matrix["scopus_journal"][dept] += 1

        if wt == "journal" and not has_wos and not has_scopus and (has_orcid or has_gs):
            matrix["other_journal"][dept] += 1

        if wt == "conference":
            matrix["any_conference"][dept] += 1

        if has_wos and wt == "conference":
            matrix["wos_conference"][dept] += 1

        if has_scopus and wt == "conference":
            matrix["scopus_conference"][dept] += 1

        if wt == "book-chapter":
            matrix["book_chapter"][dept] += 1

        try:
            if int(p.get("citations") or 0) >= 10:
                matrix["has_10_citations"][dept] += 1
        except (ValueError, TypeError):
            pass

        authors = p.get("authors") or []
        if len(authors) >= 2:
            matrix["joint_publications"][dept] += 1

        if p.get("is_internal_joint"):
            matrix["internal_joint"][dept] += 1
        if p.get("is_external_joint"):
            matrix["external_joint"][dept] += 1

        # Quartile buckets
        q = p.get("quartile")
        if q == "Q1":
            matrix["q1_papers"][dept] += 1
        elif q == "Q2":
            matrix["q2_papers"][dept] += 1
        elif q == "Q3":
            matrix["q3_papers"][dept] += 1
        elif q == "Q4":
            matrix["q4_papers"][dept] += 1

        matrix["count_papers"][dept] += 1

    return matrix


# ----------------------------------------------------------------------
# Take snapshot
# ----------------------------------------------------------------------
async def take_snapshot(year: int, month: int, taken_by: str | None) -> dict:
    """
    Compute the R&D matrix for the given calendar month (by publication
    date) and store it.
    """
    matrix = await compute_rd_matrix(year=year, month=month)

    snapshots = get_collection("rd_monthly_snapshots")
    now = datetime.now(timezone.utc)

    doc = {
        "year": year,
        "month": month,
        "matrix": matrix,
        "taken_at": now,
        "taken_by": taken_by,
    }

    await snapshots.update_one(
        {"year": year, "month": month},
        {"$set": doc},
        upsert=True,
    )

    logger.info(f"[Snapshot] Saved R&D snapshot for {year}-{month:02d}")
    return doc


# ----------------------------------------------------------------------
# List snapshots (with deltas)
# ----------------------------------------------------------------------
async def list_snapshots() -> list[dict]:
    snapshots_col = get_collection("rd_monthly_snapshots")
    cursor = snapshots_col.find({}).sort([("year", 1), ("month", 1)])
    docs = await cursor.to_list(length=None)

    result: list[dict] = []
    previous_matrix: dict | None = None

    for d in docs:
        matrix = d.get("matrix") or {}
        deltas = _compute_deltas(matrix, previous_matrix) if previous_matrix else None

        result.append({
            "year": d["year"],
            "month": d["month"],
            "matrix": matrix,
            "deltas": deltas,
            "taken_at": d.get("taken_at"),
            "taken_by": d.get("taken_by"),
        })

        previous_matrix = matrix

    return result


def _compute_deltas(current: dict, previous: dict) -> dict:
    out: dict[str, dict[str, int]] = {}
    for key, curr_dept_map in current.items():
        prev_dept_map = previous.get(key) or {}
        out[key] = {}
        for dept in FIXED_DEPARTMENTS:
            out[key][dept] = int(curr_dept_map.get(dept, 0)) - int(prev_dept_map.get(dept, 0))
    return out