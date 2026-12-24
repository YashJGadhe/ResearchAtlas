"""
Excel export for the Monthly R&D Report.

Layout — one sheet per snapshot:
    Sheet name: "Aug 2026", "Jul 2026", ...
    Columns:    Sr.No | Parameters | CSE | IT | MECH | ... | DIC | Total
    Rows 1-17:  Same parameters as the college template

Plus a Metadata sheet at the end.
"""

from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.services.monthly_snapshot_service import FIXED_DEPARTMENTS
from app.utils.logger import get_logger

logger = get_logger(__name__)

# ---------- Colors ----------
SECTION_FILL = PatternFill("solid", fgColor="FFC000")
HEADER_FILL = PatternFill("solid", fgColor="FFF2CC")
MANUAL_FILL = PatternFill("solid", fgColor="F3F4F6")
TOTAL_FILL = PatternFill("solid", fgColor="FCE4D6")
DELTA_FILL = PatternFill("solid", fgColor="E0F2FE")
HEADER_FONT = Font(bold=True, color="000000")
SECTION_FONT = Font(bold=True, color="000000")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=False)
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


# ---------- Row definitions ----------
# (sr_no, label, matrix_key, manual, source_kind)
# source_kind:
#   "current"  → pull from matrix[key]
#   "delta"    → pull from deltas[key] (row 12 — increase in citations)
#   "manual"   → always "—"
ROWS = [
    (1,  "WOS (IJ)",                            "wos_journal",        False, "current"),
    (2,  "Scopus (IJ)",                         "scopus_journal",     False, "current"),
    (3,  "UGC approved (IJ)",                   None,                 True,  "manual"),
    (4,  "Any other (IJ)",                      "other_journal",      False, "current"),
    (5,  "International Conferences (any other)", "any_conference",    False, "current"),
    (6,  "WOS (IC)",                            "wos_conference",     False, "current"),
    (7,  "Scopus (IC)",                         "scopus_conference",  False, "current"),
    (8,  "No of books",                         "books",              False, "current"),
    (9,  "No of book Chapter",                  "book_chapter",       False, "current"),
    (10, "Monogram/Copyright",                  None,                 True,  "manual"),
    (11, "Paper with More than 10 citations",   "has_10_citations",   False, "current"),
    (12, "Increase in citations count of papers", "has_10_citations",  False, "delta"),
    (13, "Number of joint Publications (any)",  "joint_publications", False, "current"),
    (14, "Joint with Raisoni faculty (internal)", "internal_joint",   False, "current"),
    (15, "Joint with other institutions (external)", "external_joint", False, "current"),
    (16, "Research Grant Received (number or count)", None,           True,  "manual"),
    (17, "Research Grant Received (Amount)",    None,                 True,  "manual"),
    (18, "Consultancy (number or count)",       None,                 True,  "manual"),
    (19, "Consultancy (Amount)",                None,                 True,  "manual"),
    (20, "Q1 Publications",                     "q1_papers",          False, "current"),
    (21, "Q2 Publications",                     "q2_papers",          False, "current"),
    (22, "Q3 Publications",                     "q3_papers",          False, "current"),
    (23, "Q4 Publications",                     "q4_papers",          False, "current"),
]

MONTH_NAMES = [
    "", "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


# ----------------------------------------------------------------------
# Sheet builder
# ----------------------------------------------------------------------
def _build_sheet_data(snapshot: dict) -> list[list]:
    """Return the full 2D array of cells for one monthly sheet."""
    matrix = snapshot.get("matrix") or {}
    deltas = snapshot.get("deltas") or {}

    header_row1 = ["Sr.No", "Parameters"] + FIXED_DEPARTMENTS + ["Total"]

    rows: list[list] = [header_row1]

    # Section header row
    section_row = ["", "No.of Quality Publications in well known databases"] + [""] * (len(FIXED_DEPARTMENTS) + 1)
    rows.append(section_row)

    for sr_no, label, key, manual, kind in ROWS:
        row = [sr_no, label]
        total = 0

        for dept in FIXED_DEPARTMENTS:
            if manual:
                row.append("—")
            elif kind == "delta":
                # delta can be negative
                d = (deltas.get(key) or {}).get(dept, 0)
                row.append(d)
                total += d
            else:
                v = (matrix.get(key) or {}).get(dept, 0)
                row.append(v)
                total += v

        row.append("—" if manual else total)
        rows.append(row)

    return rows


# ----------------------------------------------------------------------
# Public
# ----------------------------------------------------------------------
def build_monthly_rd_excel(
    snapshots: list[dict],
    exported_by: str | None = None,
) -> BytesIO:
    """
    Build the workbook. `snapshots` is a list of dicts from
    `monthly_snapshot_service.list_snapshots()`, oldest first.
    """
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        if not snapshots:
            # Empty workbook with a message
            df = pd.DataFrame([["No snapshots taken yet"]])
            df.to_excel(writer, index=False, sheet_name="Info", header=False)
            ws = writer.sheets["Info"]
            ws.column_dimensions["A"].width = 50
        else:
            for snap in snapshots:
                year = snap["year"]
                month = snap["month"]
                sheet_name = f"{MONTH_NAMES[month]} {year}"

                rows = _build_sheet_data(snap)
                df = pd.DataFrame(rows)
                df.to_excel(writer, index=False, sheet_name=sheet_name, header=False)
                ws = writer.sheets[sheet_name]

                # ---- Header row styling ----
                for cell in ws[1]:
                    cell.fill = HEADER_FILL
                    cell.font = HEADER_FONT
                    cell.alignment = CENTER
                    cell.border = BORDER

                # ---- Section row styling ----
                for cell in ws[2]:
                    cell.fill = SECTION_FILL
                    cell.font = SECTION_FONT
                    cell.alignment = LEFT

                # ---- Body rows ----
                for row_idx in range(3, ws.max_row + 1):
                    sr_no = ws.cell(row=row_idx, column=1).value
                    # Find the row definition
                    row_def = next((r for r in ROWS if r[0] == sr_no), None)
                    is_manual = row_def[3] if row_def else False
                    is_delta = (row_def[4] == "delta") if row_def else False

                    for col_idx in range(1, ws.max_column + 1):
                        cell = ws.cell(row=row_idx, column=col_idx)
                        cell.border = BORDER
                        if col_idx <= 2:
                            cell.alignment = CENTER if col_idx == 1 else LEFT
                        else:
                            cell.alignment = CENTER

                        if is_manual and col_idx >= 3:
                            cell.fill = MANUAL_FILL
                        elif is_delta and col_idx >= 3:
                            cell.fill = DELTA_FILL

                        # Highlight total column
                        if col_idx == ws.max_column and not is_manual:
                            cell.fill = TOTAL_FILL
                            cell.font = Font(bold=True)

                # ---- Column widths ----
                ws.column_dimensions["A"].width = 7
                ws.column_dimensions["B"].width = 40
                for i in range(3, ws.max_column):
                    ws.column_dimensions[get_column_letter(i)].width = 9
                ws.column_dimensions[get_column_letter(ws.max_column)].width = 12

                # ---- Freeze panes ----
                ws.freeze_panes = "C3"

        # ---- Metadata sheet ----
        meta_rows = [
            ("Exported at", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")),
            ("Exported by", exported_by or "—"),
            ("Snapshots included", len(snapshots)),
            ("Note", "Rows marked with — require manual entry. "
                     "Row 12 (Increase in citations) is a delta vs the previous snapshot."),
            ("Joint Publication Note",
             "Joint-publication counts (rows 13–15) are detected from Scopus affiliations. "
             "Only first-author affiliations are available from the source API, so external "
             "collaborations may be undercounted."),
        ]
        meta_df = pd.DataFrame(meta_rows, columns=["Field", "Value"])
        meta_df.to_excel(writer, index=False, sheet_name="Metadata")
        meta_ws = writer.sheets["Metadata"]
        for cell in meta_ws[1]:
            cell.font = HEADER_FONT
        meta_ws.column_dimensions["A"].width = 28
        meta_ws.column_dimensions["B"].width = 72

    output.seek(0)
    logger.info(f"[Monthly R&D Excel] Built workbook with {len(snapshots)} snapshot(s)")
    return output