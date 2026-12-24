"""
Excel export for the Department R&D report.

Matches the layout of the college's "Monthly R&D data collection" sheet:
    Sr.No | Parameters | <Dept 1> | <Dept 2> | ... | Total
"""

from datetime import datetime
from io import BytesIO

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from app.utils.logger import get_logger

logger = get_logger(__name__)

HEADER_FILL = PatternFill("solid", fgColor="FFD966")
MANUAL_FILL = PatternFill("solid", fgColor="F3F4F6")
TOTAL_FILL = PatternFill("solid", fgColor="FCE4D6")
HEADER_FONT = Font(bold=True, color="000000")
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=False)
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def build_department_rd_excel(data: dict, exported_by: str | None = None) -> BytesIO:
    """
    Build the Excel from the data returned by
    `department_rd_service.build_department_rd()`.
    """
    departments = data["departments"]
    parameters = data["parameters"]

    # Build rows
    header = ["Sr.No", "Parameters"] + departments + ["Total"]
    rows = []
    for p in parameters:
        row = [p["sr_no"], p["label"]]
        for d in departments:
            row.append(p["values"].get(d, "—"))
        row.append(p["values"].get("__total__", "—"))
        rows.append(row)

    df = pd.DataFrame(rows, columns=header)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Department R&D")
        ws = writer.sheets["Department R&D"]

        # ---- Header styling ----
        for cell in ws[1]:
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = CENTER
            cell.border = BORDER

        # ---- Body styling ----
        for row_idx in range(2, ws.max_row + 1):
            param = parameters[row_idx - 2]
            is_manual = param.get("manual", False)

            for col_idx in range(1, ws.max_column + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = BORDER

                if col_idx == 1:
                    cell.alignment = CENTER
                elif col_idx == 2:
                    cell.alignment = LEFT
                else:
                    cell.alignment = CENTER

                # Grey-out manual rows
                if is_manual and col_idx >= 3:
                    cell.fill = MANUAL_FILL

                # Highlight Total column
                if col_idx == ws.max_column:
                    cell.fill = TOTAL_FILL
                    cell.font = Font(bold=True)

        # ---- Column widths ----
        ws.column_dimensions["A"].width = 8     # Sr.No
        ws.column_dimensions["B"].width = 28    # Parameter
        for i in range(3, ws.max_column):       # departments
            ws.column_dimensions[get_column_letter(i)].width = 12
        ws.column_dimensions[get_column_letter(ws.max_column)].width = 14  # Total

        # ---- Freeze pane ----
        ws.freeze_panes = "C2"

        # ---- Metadata sheet ----
        meta_rows = [
            ("Exported at", datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")),
            ("Exported by", exported_by or "—"),
            ("Departments included", ", ".join(departments)),
            ("Note", "Rows marked with — require manual entry "
                     "(not available from automated sources)."),
        ]
        meta_df = pd.DataFrame(meta_rows, columns=["Field", "Value"])
        meta_df.to_excel(writer, index=False, sheet_name="Metadata")
        meta_ws = writer.sheets["Metadata"]
        for cell in meta_ws[1]:
            cell.font = HEADER_FONT
        meta_ws.column_dimensions["A"].width = 28
        meta_ws.column_dimensions["B"].width = 70

    output.seek(0)
    logger.info(
        f"[Dept RD Excel] Built {len(parameters)} rows × "
        f"{len(departments)} departments"
    )
    return output