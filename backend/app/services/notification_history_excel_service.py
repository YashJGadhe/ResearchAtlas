"""
Excel export for notification history.

Sheets:
    1. Summary  — 30-day delivery stats
    2. Details  — the filtered notification list
    3. Failures — only failed emails (skipped if none)
"""

from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.utils.logger import get_logger

logger = get_logger(__name__)


HEADER_FILL = PatternFill("solid", fgColor="FFD966")
FAIL_FILL = PatternFill("solid", fgColor="FECACA")
HEADER_FONT = Font(bold=True, color="000000")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _style_header(ws, fill=None) -> None:
    for cell in ws[1]:
        cell.fill = fill or HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CENTER
        cell.border = BORDER
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for c in row:
            c.alignment = LEFT
            c.border = BORDER


def _set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def _fmt_dt(v) -> str:
    if not v:
        return ""
    try:
        if isinstance(v, str):
            return v
        return v.strftime("%Y-%m-%d %H:%M:%S")
    except Exception:
        return str(v)


def _safe(v) -> str:
    return "" if v is None else str(v)


# ----------------------------------------------------------------------
# Sheet builders
# ----------------------------------------------------------------------
def _sheet_summary(writer, stats: dict, exported_by: str | None) -> None:
    rows = [
        ("Exported at", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")),
        ("Exported by", exported_by or "—"),
        ("Window", f"Last {stats.get('days', 30)} days"),
        ("", ""),
        ("Total notifications", stats.get("total", 0)),
        ("Emails sent", stats.get("sent", 0)),
        ("Emails failed", stats.get("failed", 0)),
        ("Emails skipped", stats.get("skipped", 0)),
        ("Emails pending", stats.get("pending", 0)),
        ("Legacy records", stats.get("legacy", 0)),
        ("", ""),
        ("Delivery success rate", f"{stats.get('success_rate', 0)}%"),
        ("Read count", stats.get("read", 0)),
        ("Read rate (of sent)", f"{stats.get('read_rate', 0)}%"),
    ]
    df = pd.DataFrame(rows, columns=["Metric", "Value"])
    df.to_excel(writer, index=False, sheet_name="Summary")
    ws = writer.sheets["Summary"]
    _style_header(ws)
    _set_widths(ws, [28, 40])


def _sheet_details(writer, items: list[dict]) -> None:
    data = []
    for n in items:
        data.append({
            "When (UTC)": _fmt_dt(n.get("created_at")),
            "Recipient Name": _safe(n.get("recipient_name")),
            "Recipient Email": _safe(n.get("recipient_email")),
            "Type": _safe(n.get("type")),
            "Priority": _safe(n.get("priority")),
            "Title": _safe(n.get("title")),
            "Body": _safe(n.get("body")),
            "Email Status": _safe(n.get("email_status") or "legacy"),
            "Email Sent At": _fmt_dt(n.get("email_sent_at")),
            "Email Error": _safe(n.get("email_error")),
            "Read": "Yes" if n.get("read") else "No",
            "Read At": _fmt_dt(n.get("read_at")),
            "Link": _safe(n.get("link")),
        })
    df = pd.DataFrame(data)
    df.to_excel(writer, index=False, sheet_name="Details")
    ws = writer.sheets["Details"]
    _style_header(ws)
    _set_widths(ws, [18, 22, 30, 22, 10, 40, 50, 12, 18, 30, 8, 18, 30])
    ws.freeze_panes = "A2"


def _sheet_failures(writer, items: list[dict]) -> None:
    fails = [n for n in items if n.get("email_status") == "failed"]
    if not fails:
        return

    data = []
    for n in fails:
        data.append({
            "When (UTC)": _fmt_dt(n.get("created_at")),
            "Recipient": _safe(n.get("recipient_email")),
            "Name": _safe(n.get("recipient_name")),
            "Type": _safe(n.get("type")),
            "Title": _safe(n.get("title")),
            "Error": _safe(n.get("email_error")),
        })
    df = pd.DataFrame(data)
    df.to_excel(writer, index=False, sheet_name="Failures")
    ws = writer.sheets["Failures"]
    _style_header(ws, fill=FAIL_FILL)
    _set_widths(ws, [18, 30, 22, 22, 45, 40])
    ws.freeze_panes = "A2"


# ----------------------------------------------------------------------
# Public
# ----------------------------------------------------------------------
def build_history_excel(
    items: list[dict],
    stats: dict,
    exported_by: str | None = None,
) -> BytesIO:
    """Build the multi-sheet history workbook."""
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        _sheet_summary(writer, stats, exported_by)
        _sheet_details(writer, items)
        _sheet_failures(writer, items)

    output.seek(0)
    logger.info(f"[History Excel] Built workbook — {len(items)} rows")
    return output