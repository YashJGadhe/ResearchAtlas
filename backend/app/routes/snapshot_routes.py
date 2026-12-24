"""
Snapshot + Monthly R&D routes:
    POST /snapshot/take              — admin: take a snapshot for the given (or current) month
    GET  /snapshot/list              — admin: list snapshots
    GET  /export/monthly-rd          — admin: download the multi-sheet Monthly R&D report
"""

import asyncio
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.semaphores import EXPORT_SEMAPHORE
from app.routes.deps import require_admin
from app.services.monthly_snapshot_service import take_snapshot, list_snapshots
from app.services.monthly_rd_excel_service import build_monthly_rd_excel
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(tags=["Snapshot"])

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class TakeSnapshotRequest(BaseModel):
    year: Optional[int] = None
    month: Optional[int] = None


# ----------------------------------------------------------------------
# Take snapshot
# ----------------------------------------------------------------------
@router.post("/snapshot/take")
async def snapshot_take(
    payload: TakeSnapshotRequest,
    admin: dict = Depends(require_admin),
):
    """
    Take (or overwrite) a snapshot for the given year+month.
    Defaults to the current month in UTC.
    """
    now = datetime.now(timezone.utc)
    year = payload.year or now.year
    month = payload.month or now.month

    if not (1 <= month <= 12):
        raise HTTPException(status_code=400, detail="Month must be 1-12")

    result = await take_snapshot(year, month, taken_by=admin.get("email"))

    return {
        "message": f"Snapshot saved for {year}-{month:02d}",
        "year": year,
        "month": month,
        "taken_at": result.get("taken_at"),
        "taken_by": result.get("taken_by"),
    }


# ----------------------------------------------------------------------
# List snapshots
# ----------------------------------------------------------------------
@router.get("/snapshot/list")
async def snapshot_list(_admin: dict = Depends(require_admin)):
    items = await list_snapshots()
    return {"total": len(items), "items": items}


# ----------------------------------------------------------------------
# Download Monthly R&D report
# ----------------------------------------------------------------------
@router.get("/export/monthly-rd")
async def export_monthly_rd(admin: dict = Depends(require_admin)):
    snapshots = await list_snapshots()

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_monthly_rd_excel,
            snapshots,
            exported_by=admin.get("email"),
        )

    filename = f"monthly_rd_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )