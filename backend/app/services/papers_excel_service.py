"""
Excel export for the Papers page.

Builds a multi-sheet workbook:
    Sheet 1 "Papers"   — one row per publication
    Sheet 2 "Summary"  — faculty info + counts by year & work type
    Sheet 3 "Metadata" — export timestamp, user, filters applied

The frontend decides which papers to send (respecting filters) and which
columns to include, then POSTs them here. We return a styled .xlsx blob.
"""

from datetime import datetime
from io import BytesIO
from typing import Iterable

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.utils.logger import get_logger

logger = get_logger(__name__)


# Allowed columns and their display widths (matches frontend keys)
COLUMN_DEFS: dict[str, dict] = {
    "sr":           {"label": "Sr",           "width": 6},
    "title":        {"label": "Title",        "width": 55},
    "year":         {"label": "Year",         "width": 8},
    "date":         {"label": "Date",         "width": 12},
    "authors":      {"label": "Authors",      "width": 40},
    "contributors": {"label": "Contributors", "width": 40},
    "source":       {"label": "Source",       "width": 20},
    "work_type":    {"label": "Work Type",    "width": 20},
    "journal":      {"label": "Journal",      "width": 40},
    "doi":          {"label": "DOI",          "width": 32},
    "issn":         {"label": "ISSN",         "width": 18},
    "isbn":         {"label": "ISBN",         "width": 22},
    "wos_uid":      {"label": "WOS UID",      "width": 20},
    "url":          {"label": "Link",         "width": 40},
}

DEFAULT_COLUMNS = [
    "sr", "title", "year", "authors", "work_type",
    "wos_uid", "doi", "url",
]


def _cell(p: dict, key: str, idx: int):
    """Return the value to render for a given column key."""
    if key == "sr":
        return idx
    if key == "authors":
        return ", ".join(p.get("authors") or [])
    if key == "contributors":
        return ", ".join(p.get("contributors") or [])
    if key == "issn":
        return ", ".join(p.get("issn") or [])
    if key == "isbn":
        return ", ".join(p.get("isbn") or [])
    if key == "source":
        # New shape: sources is a list
        srcs = p.get("sources")
        if isinstance(srcs, list):
            return ", ".join([str(s).replace("_", " ").title() for s in srcs])
        # Fallback for old rows
        fallback = p.get("source")
        return str(fallback).replace("_", " ").title() if fallback else ""
    if key == "url":
        return p.get("source_url") or ""
    return p.get(key) if p.get(key) is not None else ""


# ----------------------------------------------------------------------
def _style_header(ws, columns: list[str]) -> None:
    fill = PatternFill("solid", fgColor="FFD966")
    font = Font(bold=True, color="000000")
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="999999")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx, key in enumerate(columns, start=1):
        label = COLUMN_DEFS.get(key, {}).get("label", key.title())
        cell = ws.cell(row=1, column=col_idx, value=label)
        cell.fill = fill
        cell.font = font
        cell.alignment = center
        cell.border = border

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(columns)):
        for c in row:
            c.alignment = Alignment(vertical="top", wrap_text=False)
            c.border = border

    for i, key in enumerate(columns, start=1):
        ws.column_dimensions[get_column_letter(i)].width = (
            COLUMN_DEFS.get(key, {}).get("width", 20)
        )

    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 30


# ----------------------------------------------------------------------
def build_papers_excel(
    faculty: dict,
    papers: Iterable[dict],
    columns: list[str] | None = None,
    filters: dict | None = None,
    exported_by: str | None = None,
) -> BytesIO:
    """
    Build the Excel workbook and return an in-memory BytesIO.
    """
    columns = [c for c in (columns or DEFAULT_COLUMNS) if c in COLUMN_DEFS]
    if not columns:
        columns = DEFAULT_COLUMNS

    papers_list = list(papers)

    # ---------- Sheet 1: Papers ----------
    rows = []
    for idx, p in enumerate(papers_list, start=1):
        rows.append({COLUMN_DEFS[c]["label"]: _cell(p, c, idx) for c in columns})
    df = pd.DataFrame(rows, columns=[COLUMN_DEFS[c]["label"] for c in columns])

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Papers")
        _style_header(writer.sheets["Papers"], columns)

        # ---------- Sheet 2: Summary ----------
        summary_rows = _build_summary(faculty, papers_list, filters)
        summary_df = pd.DataFrame(summary_rows, columns=["Metric", "Value"])
        summary_df.to_excel(writer, index=False, sheet_name="Summary")
        _style_simple_sheet(writer.sheets["Summary"], widths=[36, 60])

        # ---------- Sheet 3: Metadata ----------
        meta_rows = _build_metadata(faculty, papers_list, filters, exported_by)
        meta_df = pd.DataFrame(meta_rows, columns=["Field", "Value"])
        meta_df.to_excel(writer, index=False, sheet_name="Metadata")
        _style_simple_sheet(writer.sheets["Metadata"], widths=[36, 60])

    output.seek(0)
    logger.info(
        f"[PapersExcel] Built workbook for '{faculty.get('name')}' — "
        f"{len(papers_list)} rows, {len(columns)} columns"
    )
    return output


# ----------------------------------------------------------------------
def _style_simple_sheet(ws, widths: list[int]) -> None:
    bold = Font(bold=True)
    for col_idx, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = w
    for cell in ws[1]:
        cell.font = bold


def _build_summary(faculty: dict, papers: list[dict], filters: dict | None) -> list[tuple]:
    by_year: dict = {}
    by_type: dict = {}
    by_source: dict = {}

    for p in papers:
        y = p.get("year")
        if y:
            by_year[y] = by_year.get(y, 0) + 1
        t = p.get("work_type") or "unknown"
        by_type[t] = by_type.get(t, 0) + 1
        s = p.get("source") or "unknown"
        by_source[s] = by_source.get(s, 0) + 1

    rows: list[tuple] = [
        ("Faculty name", faculty.get("name") or ""),
        ("Designation", faculty.get("designation") or "—"),
        ("Department", faculty.get("department") or "—"),
        ("ORCID", (faculty.get("identifiers") or {}).get("orcid_id") or "—"),
        ("Total papers exported", len(papers)),
        ("", ""),
    ]

    if filters:
        rows.append(("--- Filters applied ---", ""))
        for k, v in filters.items():
            if v not in (None, "", []):
                rows.append((k, str(v)))
        rows.append(("", ""))

    rows.append(("--- Papers by year ---", ""))
    for y in sorted(by_year.keys(), reverse=True):
        rows.append((str(y), by_year[y]))

    rows.append(("", ""))
    rows.append(("--- Papers by work type ---", ""))
    for t in sorted(by_type.keys()):
        rows.append((t, by_type[t]))

    rows.append(("", ""))
    rows.append(("--- Papers by source ---", ""))
    for s in sorted(by_source.keys()):
        rows.append((s, by_source[s]))

    return rows


def _build_metadata(
    faculty: dict, papers: list[dict], filters: dict | None, exported_by: str | None
) -> list[tuple]:
    return [
        ("Exported at", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")),
        ("Exported by", exported_by or "—"),
        ("Faculty", faculty.get("name") or ""),
        ("Faculty ID", faculty.get("id") or faculty.get("_id") or ""),
        ("Papers exported", len(papers)),
        ("Filters", ", ".join(f"{k}={v}" for k, v in (filters or {}).items() if v)
            or "None"),
    ]