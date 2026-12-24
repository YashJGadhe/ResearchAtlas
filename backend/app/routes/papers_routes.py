"""
Papers routes:

    GET    /papers/faculty-list      — dropdown data (role-aware)
    GET    /papers/all               — all papers (admin) or own (faculty)
    GET    /papers?faculty_id=X      — papers for one faculty
    POST   /papers/fetch             — admin: fetch from one or more sources
    POST   /papers/fetch-all         — admin: bulk fetch for all faculty
    DELETE /papers?faculty_id=X      — admin: clear stored papers
    POST   /papers/export            — admin: download one faculty's papers
    POST   /papers/export-all        — admin: download all faculty papers
"""

import asyncio
from datetime import datetime, timezone
from typing import Literal, Optional

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.database import get_collection
from app.core.semaphores import EXPORT_SEMAPHORE
from app.routes.deps import (
    get_current_user,
    require_admin,
    get_view_context,
)
from app.services import papers_service
from app.services.papers_excel_service import build_papers_excel
from app.services.papers_bulk_excel_service import build_bulk_papers_excel
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/papers", tags=["Papers"])

XLSX_MIME = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


# ----------------------------------------------------------------------
# Schemas
# ----------------------------------------------------------------------
class FetchPapersRequest(BaseModel):
    faculty_id: str
    sources: Optional[list[str]] = None
    force: bool = False


class FetchAllPapersRequest(BaseModel):
    sources: Optional[list[str]] = None
    force: bool = False
    skip_recent_hours: int = 24


class ExportPapersRequest(BaseModel):
    faculty_id: str
    papers: list[dict]
    columns: Optional[list[str]] = None
    filters: Optional[dict] = None


class BulkExportRequest(BaseModel):
    papers: list[dict]
    columns: Optional[list[str]] = None
    filters: Optional[dict] = None


class DeleteBulkRequest(BaseModel):
    faculty_id: str | None = None
    filters: dict = {}
    confirm: str = ""   # must equal "DELETE"


# ======================================================================
# STATIC / LIST ROUTES
# (declared before any /{faculty_id} routes to avoid collisions)
# ======================================================================

@router.get("/faculty-list")
async def faculty_list(
    view_mode: str = "auto",
    ctx: dict = Depends(get_view_context),
):
    """
    Faculty shown in the Papers page dropdown.

    - Admin (admin view)     → all faculty
    - Faculty / admin (faculty view) → only their own record
    """
    acting_role = ctx.get("acting_role", "faculty")
    items = await papers_service.faculty_summary_list()

    if acting_role == "admin":
        return {"total": len(items), "items": items}

    faculty_id = ctx.get("faculty_id")
    filtered = [f for f in items if f["id"] == faculty_id]
    return {"total": len(filtered), "items": filtered}


@router.get("/all")
async def list_all_papers(
    view_mode: str = "auto",
    group_by: Literal["faculty", "publication"] = "faculty",
    ctx: dict = Depends(get_view_context),
):
    """
    List papers across all faculty.

    - Admin (admin view)     → all papers
    - Faculty / admin (faculty view) → only their own
    - group_by=publication  → collapse cross-faculty duplicates into 1 row
    """
    acting_role = ctx.get("acting_role", "faculty")

    if acting_role == "admin":
        if group_by == "publication":
            return await papers_service.list_all_papers_grouped()
        return await papers_service.list_all_papers()

    faculty_id = ctx.get("faculty_id")
    if not faculty_id:
        return {"total": 0, "items": []}
    # faculty view: grouping is a no-op, ignore group_by
    return await papers_service.list_for_faculty(faculty_id)


@router.get("")
async def list_papers(
    faculty_id: str,
    _user: dict = Depends(get_current_user),
):
    """Papers for one faculty."""
    return await papers_service.list_for_faculty(faculty_id)


# ======================================================================
# FETCH ROUTES (admin only)
# ======================================================================

@router.post("/fetch")
async def fetch_papers(
    payload: FetchPapersRequest,
    _admin: dict = Depends(require_admin),
):
    """Fetch and store papers for one faculty from the given sources."""
    result = await papers_service.fetch_and_store(
        payload.faculty_id,
        sources=payload.sources,
        force=payload.force,
    )
    if result["status"] == "failed":
        raise HTTPException(
            status_code=400,
            detail=result.get("error") or "Fetch failed",
        )
    return result


@router.post("/fetch-all")
async def fetch_all_papers(
    payload: FetchAllPapersRequest,
    _admin: dict = Depends(require_admin),
):
    """
    Fetch papers for all active faculty sequentially.
    Blocks until complete — may take 2–5 minutes.

    ⚠️ WoS has a 50 req/day limit. If WoS is in `sources`, one full
    run may consume 17–34 of those requests.
    """
    return await papers_service.fetch_for_all_faculty(
        sources=payload.sources,
        force=payload.force,
        skip_recent_hours=payload.skip_recent_hours,
    )


# ======================================================================
# CLEAR
# ======================================================================

@router.delete("")
async def clear_papers(
    faculty_id: str,
    _admin: dict = Depends(require_admin),
):
    """Delete all stored papers for one faculty."""
    n = await papers_service.clear_for_faculty(faculty_id)
    return {"message": f"Cleared {n} papers", "deleted": n}


# ======================================================================
# EXPORT (single faculty)
# ======================================================================

@router.post("/export")
async def export_papers_excel(
    payload: ExportPapersRequest,
    admin: dict = Depends(require_admin),
):
    """
    Download filtered papers for one faculty as a multi-sheet Excel.
    The frontend sends exactly what's on screen.
    """
    try:
        oid = ObjectId(payload.faculty_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid faculty id")

    faculty = await get_collection("faculty").find_one({"_id": oid})
    if not faculty:
        raise HTTPException(status_code=404, detail="Faculty not found")

    faculty_view = {
        "id": str(faculty["_id"]),
        "name": faculty.get("name"),
        "designation": faculty.get("designation"),
        "department": faculty.get("department"),
        "identifiers": faculty.get("identifiers") or {},
    }

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_papers_excel,
            faculty=faculty_view,
            papers=payload.papers,
            columns=payload.columns,
            filters=payload.filters,
            exported_by=admin.get("email"),
        )

    safe_name = (
        (faculty.get("name") or "faculty")
        .replace(" ", "_")
        .replace(".", "")
        .replace("/", "-")
    )
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    filename = f"papers_{safe_name}_{ts}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ======================================================================
# EXPORT (all faculty)
# ======================================================================

@router.post("/export-all")
async def export_all_papers(
    payload: BulkExportRequest,
    admin: dict = Depends(require_admin),
):
    """
    Download every paper across all faculty as a multi-sheet Excel.
    The frontend sends the currently filtered rows + visible columns,
    guaranteeing the file matches what's on screen.
    """
    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_bulk_papers_excel,
            papers=payload.papers,
            filters=payload.filters,
            columns=payload.columns,
            exported_by=admin.get("email"),
        )
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M")
    filename = f"all_papers_{ts}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/delete-bulk")
async def delete_bulk_papers(
    payload: DeleteBulkRequest,
    _admin: dict = Depends(require_admin),
):
    """
    Delete papers matching the given filters.
    Requires `confirm: "DELETE"` to prevent accidents.
    """
    if payload.confirm != "DELETE":
        raise HTTPException(
            status_code=400,
            detail="Confirmation token required (must be 'DELETE').",
        )

    result = await papers_service.delete_filtered(
        filters=payload.filters,
        faculty_id=payload.faculty_id,
    )
    return result