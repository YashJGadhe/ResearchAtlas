"""
Excel export for the year-wise analytics report.

Sheets:
    1. Summary              — faculty + totals
    2. GS Citations by Year — true per-year citation counts (from GS)
    3. GS Papers by Year    — count of GS papers published per year
    4. Scopus Papers by Year
    5. WoS Papers by Year
    6. ORCID Papers by Year
"""

from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.utils.logger import get_logger

logger = get_logger(__name__)

HEADER_FILL = PatternFill("solid", fgColor="FFD966")
TOTAL_FILL = PatternFill("solid", fgColor="FCE4D6")
GROUP_FILL = {
    "gs": PatternFill("solid", fgColor="EFF6FF"),
    "scopus": PatternFill("solid", fgColor="ECFDF5"),
    "wos": PatternFill("solid", fgColor="FEF3C7"),
    "orcid": PatternFill("solid", fgColor="F3E8FF"),  # ← NEW — light purple
}
HEADER_FONT = Font(bold=True, color="000000")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _style_sheet(ws, n_cols: int, freeze: str = "B2") -> None:
    """Apply header styling and borders to a sheet."""
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = BORDER
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=n_cols):
        for c in row:
            c.alignment = CENTER
            c.border = BORDER
    ws.freeze_panes = freeze


def _set_widths(ws, widths: list[int]) -> None:
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


# ----------------------------------------------------------------------
# Sheet builders
# ----------------------------------------------------------------------
def _sheet_summary(writer, rows: list[dict]) -> None:
    data = []
    for r in rows:
        data.append(
            {
                "Faculty Name": r["faculty_name"],
                "GS Citations (total)": r["gs_citation_total"],
                "GS Papers": r["gs_paper_total"],
                "Scopus Papers": r["scopus_paper_total"],
                "WoS Papers": r["wos_paper_total"],
                "ORCID Papers": r.get("orcid_paper_total", 0),  # ← NEW
            }
        )
    df = pd.DataFrame(data)
    df.to_excel(writer, index=False, sheet_name="Summary")
    ws = writer.sheets["Summary"]
    _style_sheet(ws, len(df.columns), freeze="A2")
    _set_widths(ws, [32, 22, 14, 16, 14, 16])


def _sheet_year_wise(
    writer,
    sheet_name: str,
    rows: list[dict],
    years: list[int],
    data_key: str,
    total_label: str,
    fill=None,
) -> None:
    """Build one year-wise table for a given data key."""
    header = ["Faculty Name"] + [str(y) for y in years] + ["Total"]
    data = []
    for r in rows:
        year_map = r.get(data_key) or {}
        row = {"Faculty Name": r["faculty_name"]}
        row_sum = 0
        for y in years:
            val = year_map.get(y, 0)
            row[str(y)] = val
            row_sum += val
        row["Total"] = row_sum
        data.append(row)

    # Grand total row
    grand = {"Faculty Name": "Total"}
    for i, y in enumerate(years):
        grand[str(y)] = sum(d.get(str(y), 0) for d in data)
    grand["Total"] = sum(d.get("Total", 0) for d in data)
    data.append(grand)

    df = pd.DataFrame(data, columns=header)
    df.to_excel(writer, index=False, sheet_name=sheet_name)
    ws = writer.sheets[sheet_name]

    # Apply styling
    _style_sheet(ws, len(header), freeze="B2")
    n_cols = len(header)
    for cell in ws[1]:
        cell.fill = fill or HEADER_FILL
    # Highlight the total column and last row
    total_col = n_cols
    for row_idx in range(1, ws.max_row + 1):
        ws.cell(row=row_idx, column=total_col).fill = TOTAL_FILL
    for cell in ws[ws.max_row]:
        cell.fill = TOTAL_FILL
        cell.font = Font(bold=True)

    # Widths: name=32, years=8, total=12
    widths = [32] + [8] * len(years) + [12]
    _set_widths(ws, widths)


# ----------------------------------------------------------------------
# Public
# ----------------------------------------------------------------------
def build_analytics_excel(analytics: dict, exported_by: str | None = None) -> BytesIO:
    """
    Build the multi-sheet analytics workbook from the analytics dict
    returned by `analytics_service.build_all_analytics()`.
    """
    years = analytics["years"]
    rows = analytics["rows"]

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        _sheet_summary(writer, rows)
        _sheet_year_wise(
            writer,
            "GS Citations by Year",
            rows,
            years,
            data_key="gs_citations",
            total_label="Total Citations",
            fill=GROUP_FILL["gs"],
        )
        _sheet_year_wise(
            writer,
            "GS Papers by Year",
            rows,
            years,
            data_key="gs_papers",
            total_label="Total Papers",
            fill=GROUP_FILL["gs"],
        )
        _sheet_year_wise(
            writer,
            "Scopus Papers by Year",
            rows,
            years,
            data_key="scopus_papers",
            total_label="Total Papers",
            fill=GROUP_FILL["scopus"],
        )
        _sheet_year_wise(
            writer,
            "WoS Papers by Year",
            rows,
            years,
            data_key="wos_papers",
            total_label="Total Papers",
            fill=GROUP_FILL["wos"],
        )
        _sheet_year_wise(
            writer,
            "ORCID Papers by Year",
            rows,
            years,
            data_key="orcid_papers",
            total_label="Total Papers",
            fill=GROUP_FILL["orcid"],
        )

        # Metadata sheet
        meta_rows = [
            ("Exported at", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")),
            ("Exported by", exported_by or "—"),
            ("Total faculty", len(rows)),
            ("Year range", f"{years[0]} — {years[-1]}"),
        ]
        meta_df = pd.DataFrame(meta_rows, columns=["Field", "Value"])
        meta_df.to_excel(writer, index=False, sheet_name="Metadata")
        ws = writer.sheets["Metadata"]
        for cell in ws[1]:
            cell.font = HEADER_FONT
        _set_widths(ws, [24, 48])

    output.seek(0)
    logger.info(
        f"[Analytics Excel] Built {len(rows)} faculty × {len(years)} years, "
        f"6 sheets"
    )
    return output
