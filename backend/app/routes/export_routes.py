"""
Export routes:
    GET  /export/excel            — citation metrics report
    GET  /export/analytics        — year-wise analytics report
    GET  /export/department-rd    — department R&D report (NEW)
    POST /export/ieee-citations   — IEEE-format Word export
"""

import asyncio
from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.core.database import get_collection
from app.core.semaphores import EXPORT_SEMAPHORE
from app.routes.deps import get_current_user, require_admin
from app.services import aggregator
from app.services.analytics_excel_service import build_analytics_excel
from app.services.analytics_service import build_all_analytics
from app.services.department_rd_excel_service import build_department_rd_excel
from app.services.rd1_excel_service import build_rd1_excel
from app.services.department_rd_service import build_department_rd
from app.services.excel_service import build_excel
from app.services.ieee_export_service import build_ieee_docx
from app.services.papers_service import build_paper_filter_query
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/export", tags=["Export"])

XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DOCX_MIME = (
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
)


# ----------------------------------------------------------------------
# Metrics report
# ----------------------------------------------------------------------
@router.get("/excel")
async def export_excel(user: dict = Depends(get_current_user)):
    metrics = await aggregator.get_all_metrics()

    if user.get("role") != "admin":
        metrics = [m for m in metrics if m.get("faculty_name") == user.get("name")]

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(build_excel, metrics)

    filename = f"citation_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ----------------------------------------------------------------------
# Year-wise analytics report (admin only)
# ----------------------------------------------------------------------
@router.get("/analytics")
async def export_analytics(admin: dict = Depends(require_admin)):
    analytics = await build_all_analytics()

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_analytics_excel,
            analytics,
            admin.get("email"),
        )

    filename = f"analytics_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# ----------------------------------------------------------------------
# Department R&D report (admin only)
# ----------------------------------------------------------------------
@router.get("/department-rd")
async def export_department_rd(admin: dict = Depends(require_admin)):
    data = await build_department_rd()

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_department_rd_excel,
            data,
            admin.get("email"),
        )

    filename = f"department_rd_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

# ----------------------------------------------------------------------
# R&D1 Report (admin only)
# ----------------------------------------------------------------------
@router.get("/rd1")
async def export_rd1(admin: dict = Depends(require_admin)):
    """
    Download the R&D1 report — one flat sheet with all papers across
    all faculty, in faculty-then-year order.
    """
    papers_col = get_collection("publications")
    faculty_col = get_collection("faculty")
    users_col = get_collection("users")

    # Canonical faculty order
    from app.core.faculty_order import faculty_sort_key

    faculty_list = await faculty_col.find(
        {"deleted_at": None},
        {"_id": 1, "name": 1},
    ).to_list(None)
    faculty_list.sort(key=lambda f: faculty_sort_key(f.get("name")))
    faculty_order = {str(f["_id"]): idx for idx, f in enumerate(faculty_list)}

    # Emails of registered faculty (owning-faculty emails only)
    users = await users_col.find(
        {"faculty_id": {"$exists": True, "$ne": None}},
        {"faculty_id": 1, "email": 1},
    ).to_list(None)
    email_by_faculty_id = {
        u["faculty_id"]: u["email"] for u in users if u.get("faculty_id")
    }

    # Fetch all papers
    papers = await papers_col.find(
        {},
        {
            "_id": 0,
            "faculty_id": 1,
            "faculty_name": 1,
            "title": 1,
            "authors": 1,
            "year": 1,
            "date": 1,
            "journal": 1,
            "work_type": 1,
            "doi": 1,
            "source_url": 1,
        },
    ).to_list(None)

    # Sort: faculty order, then year desc within each faculty
    papers.sort(
        key=lambda p: (
            faculty_order.get(p.get("faculty_id") or "", 9999),
            -(p.get("year") or 0),
            (p.get("title") or "").lower(),
        )
    )

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_rd1_excel,
            papers,
            email_by_faculty_id,
            admin.get("email"),
        )

    filename = f"rd1_report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )

# ----------------------------------------------------------------------
# IEEE citation Word export
# ----------------------------------------------------------------------
class IeeeExportRequest(BaseModel):
    filters: dict = {}
    faculty_id: str | None = None
    include_alphabetical: bool = False


@router.post("/ieee-citations")
async def export_ieee_citations(
    payload: IeeeExportRequest,
    admin: dict = Depends(require_admin),
):
    """
    Download a Word file with IEEE-format citations.

    Honors the same filters as the Papers page. If `faculty_id` is null,
    includes all faculty. If `include_alphabetical` is true, appends an
    alphabetical index at the end.
    """
    papers_col = get_collection("publications")
    faculty_col = get_collection("faculty")

    query = build_paper_filter_query(
        payload.filters or {},
        faculty_id=payload.faculty_id,
    )

    # Fetch faculty (canonical order)
    from app.core.faculty_order import faculty_sort_key

    faculty_list = await faculty_col.find(
        {"deleted_at": None},
        {"_id": 1, "name": 1, "designation": 1, "department": 1},
    ).to_list(None)
    faculty_list.sort(key=lambda f: faculty_sort_key(f.get("name")))
    faculty_by_id = {str(f["_id"]): f for f in faculty_list}

    # Fetch matching papers
    papers = await papers_col.find(
        query,
        {
            "_id": 0,
            "title": 1, "authors": 1, "year": 1, "journal": 1,
            "work_type": 1, "doi": 1, "source_url": 1, "pages": 1,
            "faculty_id": 1, "faculty_name": 1, "sources": 1,
        },
    ).to_list(None)

    # Group by faculty
    by_faculty: dict[str, list[dict]] = {}
    for p in papers:
        fid = p.get("faculty_id") or "unknown"
        by_faculty.setdefault(fid, []).append(p)

    # Sort within each faculty by year desc
    for fid, plist in by_faculty.items():
        plist.sort(
            key=lambda x: (x.get("year") or 0),
            reverse=True,
        )

    # Years range
    years = sorted({p.get("year") for p in papers if p.get("year")})
    year_range = f"{years[0]}–{years[-1]}" if years else "—"

    meta = {
        "exported_by": admin.get("email"),
        "total_papers": len(papers),
        "faculty_count": len([fid for fid, plist in by_faculty.items() if plist]),
        "year_range": year_range,
        "filters": payload.filters or {},
    }

    # Order faculty sections by canonical order
    ordered_fids = [
        str(f["_id"]) for f in faculty_list if str(f["_id"]) in by_faculty
    ]
    ordered_papers_by_faculty = {fid: by_faculty[fid] for fid in ordered_fids}

    async with EXPORT_SEMAPHORE:
        output = await asyncio.to_thread(
            build_ieee_docx,
            papers_by_faculty=ordered_papers_by_faculty,
            faculty_by_id=faculty_by_id,
            meta=meta,
            include_alphabetical=payload.include_alphabetical,
        )

    filename = f"ieee_citations_{datetime.now().strftime('%Y%m%d_%H%M')}.docx"

    return StreamingResponse(
        output,
        media_type=DOCX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )