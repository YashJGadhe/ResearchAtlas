"""
Admin-only routes for the notification system.

    GET  /admin/notifications/quota              — real-time quota snapshot
    GET  /admin/notifications/scheduler/status   — next run times + last runs
    POST /admin/notifications/scan               — manual scan trigger
    POST /admin/notifications/quota/reset        — reset counters (dev only)
    GET  /admin/notifications/stats              — dashboard counters
"""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from datetime import datetime
from fastapi.responses import StreamingResponse
from app.services.notification_history_excel_service import build_history_excel

from app.core.config import settings
from app.core.database import get_collection
from app.core.scheduler import get_scheduler
from app.routes.deps import require_admin
from app.services import quota_service, scan_service
from app.services import quota_service, scan_service, notification_history_service
from app.utils.helpers import utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/admin/notifications", tags=["Admin: Notifications"])


# ----------------------------------------------------------------------
# Quota
# ----------------------------------------------------------------------
@router.get("/quota")
async def get_quota(_admin: dict = Depends(require_admin)):
    """
    Return real-time quota usage for every tracked source.
    """
    usage = await quota_service.all_usage()
    return {
        "sources": usage,
        "checked_at": utc_now().isoformat(),
    }


class ResetQuotaRequest(BaseModel):
    source: str | None = None   # None → reset all


@router.post("/quota/reset")
async def reset_quota(
    payload: ResetQuotaRequest,
    _admin: dict = Depends(require_admin),
):
    """
    Reset quota counters. Dev/testing utility.

    If `source` is given, only that source is reset; otherwise all.
    """
    col = get_collection("_internal_quota")
    if payload.source:
        r = await col.delete_many({"source": payload.source})
        return {"reset": r.deleted_count, "source": payload.source}
    r = await col.delete_many({})
    return {"reset": r.deleted_count, "source": "all"}


# ----------------------------------------------------------------------
# Scheduler status
# ----------------------------------------------------------------------
@router.get("/scheduler/status")
async def scheduler_status(_admin: dict = Depends(require_admin)):
    """
    Return scheduler enabled flag + next run times for both jobs.
    """
    sched = get_scheduler()
    if sched is None:
        return {
            "enabled": False,
            "reason": "Scheduler not running (SCAN_ENABLED=false or startup error)",
            "jobs": [],
        }

    jobs = []
    for job in sched.get_jobs():
        next_run = getattr(job, "next_run_time", None)
        jobs.append({
            "id": job.id,
            "name": job.name,
            "next_run_time": next_run.isoformat() if next_run else None,
            "trigger": str(job.trigger),
        })

    return {
        "enabled": settings.SCAN_ENABLED,
        "timezone": "UTC",
        "jobs": jobs,
    }


# ----------------------------------------------------------------------
# Manual scan trigger
# ----------------------------------------------------------------------
class ScanRequest(BaseModel):
    sources: list[str] = Field(
        default_factory=lambda: ["orcid", "scopus"],
        description="Any of: orcid, scopus, google_scholar, wos",
    )
    faculty_id: str | None = Field(
        default=None,
        description="If given, scan only this faculty. Otherwise scan all.",
    )


@router.post("/scan")
async def trigger_scan(
    payload: ScanRequest,
    admin: dict = Depends(require_admin),
):
    """
    Manually trigger a scan. Runs synchronously (response returns when done).

    ⚠️  Cost warning:
        - ORCID + Scopus: free tier, safe to run often
        - Google Scholar: ~65–70 SerpAPI calls per full scan (100/month free tier)
        - WoS: ~25 calls per full scan (50/day Starter limit)

    For a single faculty, typically 5–20 seconds.
    For ALL faculty with ORCID + Scopus, typically 2–5 minutes.
    """
    sources = [s.lower().strip() for s in payload.sources if s.strip()]
    valid = {"orcid", "scopus", "google_scholar", "wos"}
    sources = [s for s in sources if s in valid]
    if not sources:
        raise HTTPException(status_code=400, detail="No valid sources provided")

    logger.info(
        f"[Admin] Manual scan triggered by {admin.get('email')} "
        f"— sources={sources} faculty_id={payload.faculty_id}"
    )

    try:
        if payload.faculty_id:
            result = await scan_service.scan_faculty(
                payload.faculty_id, sources
            )
        else:
            result = await scan_service.scan_all(sources)
    except Exception as e:
        logger.exception("[Admin] Manual scan failed")
        raise HTTPException(status_code=500, detail=f"Scan failed: {e}")

    return {
        "ok": True,
        "sources": sources,
        "result": result,
        "finished_at": utc_now().isoformat(),
    }


# ----------------------------------------------------------------------
# Dashboard counters
# ----------------------------------------------------------------------
@router.get("/stats")
async def notification_stats(_admin: dict = Depends(require_admin)):
    """
    Summary counters for the admin dashboard.
    """
    col = get_collection("notifications")
    now = utc_now()

    total = await col.count_documents({})
    unread = await col.count_documents({"read": False})

    # Last 24h
    from datetime import timedelta
    since_24h = now - timedelta(hours=24)
    last_24h = await col.count_documents({"created_at": {"$gte": since_24h}})

    # Email success rate
    emails_sent = await col.count_documents({"email_sent": True})

    # Breakdown by type (top 5)
    pipeline = [
        {"$group": {"_id": "$type", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 5},
    ]
    by_type = [
        {"type": doc["_id"], "count": doc["count"]}
        async for doc in col.aggregate(pipeline)
    ]

    return {
        "total": total,
        "unread": unread,
        "last_24h": last_24h,
        "emails_sent": emails_sent,
        "by_type": by_type,
    }
    
# ----------------------------------------------------------------------
# Notification History
# ----------------------------------------------------------------------
@router.get("/history")
async def get_history(
    type: str | None = None,
    user_id: str | None = None,
    email_status: str | None = None,
    read: bool | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
    _admin: dict = Depends(require_admin),
):
    """Paginated notification history with filters."""
    return await notification_history_service.list_history(
        type_filter=type,
        user_id=user_id,
        email_status=email_status,
        read=read,
        date_from=date_from,
        date_to=date_to,
        search=search,
        limit=min(max(limit, 1), 200),
        offset=max(offset, 0),
    )


@router.get("/history/stats")
async def get_history_stats(
    days: int = 30,
    _admin: dict = Depends(require_admin),
):
    """Aggregate delivery stats."""
    return await notification_history_service.get_stats(days=days)


@router.get("/history/recipient/{user_id}")
async def get_recipient_history(
    user_id: str,
    limit: int = 30,
    _admin: dict = Depends(require_admin),
):
    """All notifications for one user + summary."""
    return await notification_history_service.recipient_history(
        user_id=user_id, limit=limit
    )


class ResendRequest(BaseModel):
    notification_ids: list[str]


@router.post("/history/resend")
async def resend_notifications(
    payload: ResendRequest,
    admin: dict = Depends(require_admin),
):
    """
    Bulk re-send emails. Creates new notifications with type
    suffix `_resend`, preserving the original record.
    """
    if not payload.notification_ids:
        raise HTTPException(status_code=400, detail="No notification IDs provided")

    logger.info(
        f"[Admin] Resend requested by {admin.get('email')} — "
        f"{len(payload.notification_ids)} notification(s)"
    )
    return await notification_history_service.resend_notifications(
        payload.notification_ids
    )
    
# ----------------------------------------------------------------------
# Excel export
# ----------------------------------------------------------------------
XLSX_MIME = (
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)


@router.get("/history/export")
async def export_history(
    type: str | None = None,
    user_id: str | None = None,
    email_status: str | None = None,
    read: bool | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
    admin: dict = Depends(require_admin),
):
    """
    Export the filtered notification history as a multi-sheet Excel.
    Applies the same filters as /history.
    """
    # Fetch rows
    items = await notification_history_service.list_for_export(
        type_filter=type,
        user_id=user_id,
        email_status=email_status,
        read=read,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )

    # Fetch stats for the Summary sheet
    stats = await notification_history_service.get_stats(days=30)

    output = build_history_excel(
        items=items,
        stats=stats,
        exported_by=admin.get("email"),
    )
    filename = f"notification_history_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"

    logger.info(
        f"[Admin] History export by {admin.get('email')} — "
        f"{len(items)} rows"
    )

    return StreamingResponse(
        output,
        media_type=XLSX_MIME,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )