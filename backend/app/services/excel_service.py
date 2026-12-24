"""
Excel export service — builds the exact format from the citation report.
"""

from io import BytesIO
from typing import Iterable

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.utils.logger import get_logger

logger = get_logger(__name__)

COLUMNS = [
    "Sr. No",
    "Faculty Name",
    "Paper in Web of Science",
    "Citations in WoS",
    "h-Index (WoS)",
    "Paper in Scopus",
    "Citations in Scopus",
    "h-Index (Scopus)",
    "Paper in Google Scholar",
    "Citations in Google Scholar",
    "h-Index",
    "i-Index",
]


def _row_from_metrics(idx: int, m: dict) -> dict:
    wos = m.get("wos") or {}
    sc = m.get("scopus") or {}
    gs = m.get("google_scholar") or {}

    return {
        "Sr. No": idx,
        "Faculty Name": m.get("faculty_name", ""),
        "Paper in Web of Science": wos.get("paper_count", 0),
        "Citations in WoS": wos.get("citation_count", 0),
        "h-Index (WoS)": wos.get("h_index", 0),
        "Paper in Scopus": sc.get("paper_count", 0),
        "Citations in Scopus": sc.get("citation_count", 0),
        "h-Index (Scopus)": sc.get("h_index", 0),
        "Paper in Google Scholar": gs.get("paper_count", 0),
        "Citations in Google Scholar": gs.get("citation_count", 0),
        "h-Index": gs.get("h_index", 0),
        "i-Index": gs.get("i_index", 0) or 0,
    }


def _style_sheet(writer: pd.ExcelWriter) -> None:
    ws = writer.sheets["Citation Report"]

    header_fill = PatternFill("solid", fgColor="FFD966")
    header_font = Font(bold=True, color="000000")
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(style="thin", color="999999")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx, col_name in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = center
        cell.border = border

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=len(COLUMNS)):
        for cell in row:
            cell.alignment = center
            cell.border = border

    widths = [6, 32, 14, 12, 12, 14, 12, 12, 16, 16, 10, 10]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w

    ws.freeze_panes = "A2"
    ws.row_dimensions[1].height = 34


def build_excel(metrics_list: Iterable[dict]) -> BytesIO:
    rows = [_row_from_metrics(i, m) for i, m in enumerate(metrics_list, start=1)]

    if not rows:
        df = pd.DataFrame(columns=COLUMNS)
    else:
        df = pd.DataFrame(rows, columns=COLUMNS)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Citation Report")
        _style_sheet(writer)

    output.seek(0)
    logger.info(f"[Excel] Generated report with {len(rows)} rows")
    return output