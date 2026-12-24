"""
R&D1 Report Excel builder.

One flat sheet, one row per paper, with these 16 columns:
    Sr No | Publication Type | Domain | Affiliation | Author Emails |
    Author 1 | Author 2 | Author 3 | Dept 1 | Dept 2 | Dept 3 |
    Authors | Title | Publication Details | Year | Month

Blank-by-design columns: Affiliation, Dept 1, Dept 2, Dept 3.
Author Emails = owning faculty's registered email (blank if not registered).
"""

from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.utils.domain_classifier import guess_domain
from app.utils.logger import get_logger

logger = get_logger(__name__)

HEADERS = [
    "Sr No",
    "Publication Type",
    "Domain",
    "Affiliation",
    "Author Emails",
    "Author 1",
    "Author 2",
    "Author 3",
    "Dept 1",
    "Dept 2",
    "Dept 3",
    "Authors",
    "Title",
    "Publication Details",
    "Year",
    "Month",
]

COLUMN_WIDTHS = [6, 22, 28, 14, 30, 22, 22, 22, 8, 8, 8, 40, 55, 60, 8, 10]

MONTHS = [
    "", "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]

HEADER_FILL = PatternFill("solid", fgColor="FFE699")  # your yellow
HEADER_FONT = Font(bold=True, size=11)
THIN = Side(style="thin", color="808080")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


# ----------------------------------------------------------------------
# Normalizers
# ----------------------------------------------------------------------
_WORK_TYPE_MAP = {
    "conference paper": "Conference Paper",
    "conference-paper": "Conference Paper",
    "proceedings paper": "Conference Paper",
    "journal-article": "Journal Article",
    "journal article": "Journal Article",
    "article": "Journal Article",
    "review": "Journal Article",
    "book chapter": "Book Chapter",
    "book-chapter": "Book Chapter",
    "book": "Book",
    "edited-book": "Book",
    "preprint": "Preprint",
    "editorial": "Editorial",
    "erratum": "Erratum",
    "retracted": "Retracted",
    "patent": "Patent",
    "other": "Other",
}


def _normalize_work_type(wt: str | None) -> str:
    if not wt:
        return "Other"
    return _WORK_TYPE_MAP.get(wt.strip().lower(), wt.strip().title())


def _build_publication_details(paper: dict) -> str:
    parts = []
    journal = (paper.get("journal") or "").strip()
    if journal:
        parts.append(journal)
    url = (paper.get("source_url") or "").strip()
    if url:
        parts.append(url)
    doi = (paper.get("doi") or "").strip()
    if doi:
        parts.append(f"DOI: {doi}")
    return " | ".join(parts)


def _month_from_date(date_val) -> str:
    """
    Try to pull a month name out of `paper['date']`.
    Handles:
        "2025-08-15" → "August"
        "2025-08"    → "August"
        "2025-08-15T00:00:00Z" → "August"
        "" or unparseable → ""
    """
    if not date_val:
        return ""
    s = str(date_val).strip()
    if not s:
        return ""
    # First two attempts: "YYYY-MM..." anywhere in the string
    import re
    m = re.match(r"^(\d{4})-(\d{1,2})", s)
    if m:
        try:
            mo = int(m.group(2))
            if 1 <= mo <= 12:
                return MONTHS[mo]
        except Exception:
            pass
    # Try Python's parser as a last resort
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if 1 <= dt.month <= 12:
            return MONTHS[dt.month]
    except Exception:
        pass
    return ""


# ----------------------------------------------------------------------
# Row builder
# ----------------------------------------------------------------------
def _build_row(
    sr: int,
    paper: dict,
    email_by_faculty_id: dict[str, str],
) -> list:
    authors = paper.get("authors") or []
    a1 = authors[0] if len(authors) > 0 else ""
    a2 = authors[1] if len(authors) > 1 else ""
    a3 = authors[2] if len(authors) > 2 else ""

    email = email_by_faculty_id.get(paper.get("faculty_id") or "", "")

    return [
        sr,
        _normalize_work_type(paper.get("work_type")),
        guess_domain(paper.get("title")),
        "",                       # Affiliation — blank per spec
        email,                    # owning faculty's email only
        a1,
        a2,
        a3,
        "", "", "",               # Dept 1/2/3 — blank per spec
        ", ".join(authors),
        (paper.get("title") or "").strip(),
        _build_publication_details(paper),
        paper.get("year") or "",
        _month_from_date(paper.get("date")),
    ]


# ----------------------------------------------------------------------
# Public API
# ----------------------------------------------------------------------
def build_rd1_excel(
    papers: list[dict],
    email_by_faculty_id: dict[str, str],
    exported_by: str | None = None,
) -> BytesIO:
    """
    Build the R&D1 report.

    Args:
        papers: already-sorted list of paper dicts (faculty then year desc)
        email_by_faculty_id: { str(faculty_id): email }
        exported_by: email of the admin who triggered the export (metadata)

    Returns:
        BytesIO with .xlsx content, seeked to 0.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "R&D1 Report"

    # Header row
    for col_idx, header in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=header)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.border = BORDER
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    # Column widths
    for idx, width in enumerate(COLUMN_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = width

    # Freeze header
    ws.freeze_panes = "A2"

    # Data rows
    for sr, paper in enumerate(papers, start=1):
        row = _build_row(sr, paper, email_by_faculty_id)
        for col_idx, value in enumerate(row, start=1):
            cell = ws.cell(row=sr + 1, column=col_idx, value=value)
            cell.border = BORDER
            cell.alignment = Alignment(
                vertical="top",
                wrap_text=col_idx in (3, 12, 13, 14),
            )

    logger.info(
        f"[R&D1] Built report — {len(papers)} papers, exported_by={exported_by}"
    )

    output = BytesIO()
    wb.save(output)
    output.seek(0)
    return output