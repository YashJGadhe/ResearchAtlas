"""
Bulk Excel export — all papers across all faculty.

Different from the per-faculty Excel:
    - Single "All Papers" sheet with a Faculty column
    - Extra "Summary" sheet with per-faculty counts
    - A "Filters" sheet with the applied filters
"""

from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.utils.logger import get_logger

logger = get_logger(__name__)

HEADER_FILL = PatternFill("solid", fgColor="FFD966")
HEADER_FONT = Font(bold=True, color="000000")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


COLUMNS = [
    ("Sr", 6, "sr"),
    ("Faculty", 22, "faculty"),
    ("Title", 55, "title"),
    ("Year", 8, "year"),
    ("Date", 12, "date"),
    ("Authors", 40, "authors"),
    ("Contributors", 40, "contributors"),
    ("Source", 20, "source"),
    ("Work Type", 20, "work_type"),
    ("Journal", 40, "journal"),
    ("Quartile", 10, "quartile"),
    ("Joint", 12, "joint"),
    ("DOI", 32, "doi"),
    ("ISSN", 20, "issn"),
    ("ISBN", 22, "isbn"),
    ("WOS UID", 20, "wos_uid"),
    ("Link", 40, "source_url"),
]


def _cell_value(p: dict, key: str, idx: int):
    if key == "sr":
        return idx
    if key == "faculty":
        # Frontend sends `faculty_name`; some callers may send `faculty`
        return p.get("faculty_name") or p.get("faculty") or ""
    if key == "authors":
        return ", ".join(p.get("authors") or [])
    if key == "contributors":
        return ", ".join(p.get("contributors") or [])
    if key == "source":
        # Get the list of sources
        srcs = p.get("sources") or []
        # Format as "Scopus, Google Scholar"
        if srcs:
            return ", ".join([str(s).replace("_", " ").title() for s in srcs])
        # Fallback for older data
        single = p.get("source")
        if single:
            return str(single).replace("_", " ").title()
        return ""
    if key == "issn":
        return ", ".join(p.get("issn") or [])
    if key == "isbn":
        return ", ".join(p.get("isbn") or [])
    if key == "joint":
        if p.get("is_external_joint"):
            return "External"
        if p.get("is_internal_joint"):
            return "Internal"
        if p.get("is_any_joint"):
            return "Joint"
        return ""
    if key == "quartile":
        return p.get("quartile") or ""
    return p.get(key) or ""


def _build_all_papers_sheet(df: pd.DataFrame, writer) -> None:
    df.to_excel(writer, index=False, sheet_name="All Papers")
    ws = writer.sheets["All Papers"]

    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = BORDER

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(COLUMNS)):
        for c in row:
            c.alignment = LEFT
            c.border = BORDER

    for i, (label, width, _) in enumerate(COLUMNS, start=1):
        ws.column_dimensions[get_column_letter(i)].width = width

    ws.freeze_panes = "C2"
    ws.row_dimensions[1].height = 28


def _build_summary_sheet(papers: list[dict], writer) -> None:
    """Per-faculty counts."""
    counts = {}
    for p in papers:
        name = p.get("faculty_name") or "Unknown"
        counts.setdefault(name, {
            "Faculty": name,
            "Total Papers": 0,
            "Q1": 0, "Q2": 0, "Q3": 0, "Q4": 0,
            "Joint (any)": 0,
            "Internal": 0,
            "External": 0,
        })
        row = counts[name]
        row["Total Papers"] += 1
        if p.get("quartile") in ("Q1", "Q2", "Q3", "Q4"):
            row[p["quartile"]] += 1
        if p.get("is_any_joint"):
            row["Joint (any)"] += 1
        if p.get("is_internal_joint"):
            row["Internal"] += 1
        if p.get("is_external_joint"):
            row["External"] += 1

    rows = sorted(counts.values(), key=lambda r: r["Faculty"])
    df = pd.DataFrame(rows)
    df.to_excel(writer, index=False, sheet_name="Summary")

    ws = writer.sheets["Summary"]
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = BORDER
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(df.columns)):
        for c in row:
            c.alignment = CENTER
            c.border = BORDER
    ws.column_dimensions["A"].width = 32
    for i in range(2, len(df.columns) + 1):
        ws.column_dimensions[get_column_letter(i)].width = 14


def _build_metadata_sheet(filters: dict | None, count: int, exported_by: str | None, writer) -> None:
    rows = [
        ("Exported at", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")),
        ("Exported by", exported_by or "—"),
        ("Total papers", count),
        ("", ""),
        ("Filters applied:", ""),
    ]
    for k, v in (filters or {}).items():
        rows.append((f"  {k}", str(v)))
    if not filters:
        rows.append(("  (none)", ""))

    df = pd.DataFrame(rows, columns=["Field", "Value"])
    df.to_excel(writer, index=False, sheet_name="Metadata")

    ws = writer.sheets["Metadata"]
    for cell in ws[1]:
        cell.font = HEADER_FONT
        cell.border = BORDER
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 60


def build_bulk_papers_excel(
    papers: list[dict],
    filters: dict | None = None,
    exported_by: str | None = None,
    columns: list[str] | None = None,
) -> BytesIO:
    """
    Build the multi-sheet bulk workbook.

    - Sheet "All Papers": one row per paper, columns in `columns` order
      (uses COLUMNS metadata to decide widths)
    - Sheet "Summary": per-faculty counts
    - Sheet "Metadata": export timestamp, filters
    """
    # Resolve columns — accept a custom list, default to all
    if columns:
        active_cols = [c for c in COLUMNS if c[2] in columns or c[2] == "sr"]
        # Force "source" to be included even if React forgot to send it
        if not any(c[2] == "source" for c in active_cols):
            active_cols.append(next(c for c in COLUMNS if c[2] == "source"))
    else:
        active_cols = COLUMNS

    # Ensure Sr and Faculty are always included
    if not any(c[2] == "sr" for c in active_cols):
        active_cols.insert(0, next(c for c in COLUMNS if c[2] == "sr"))
    if not any(c[2] == "faculty" for c in active_cols):
        idx = 1 if active_cols and active_cols[0][2] == "sr" else 0
        active_cols.insert(idx, next(c for c in COLUMNS if c[2] == "faculty"))

    rows = []
    for i, p in enumerate(papers, start=1):
        row = {label: _cell_value(p, key, i) for label, _, key in active_cols}
        rows.append(row)

    labels = [c[0] for c in active_cols]
    df = pd.DataFrame(rows, columns=labels)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        _build_all_papers_sheet(df, writer)
        _build_summary_sheet(papers, writer)
        _build_metadata_sheet(filters, len(papers), exported_by, writer)

    output.seek(0)
    logger.info(
        f"[Bulk Excel] Built workbook with {len(papers)} papers, "
        f"{len(active_cols)} columns"
    )
    return output