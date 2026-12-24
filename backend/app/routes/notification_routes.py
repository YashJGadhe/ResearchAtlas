"""
Notification routes — /notifications/*

All routes require an authenticated user and only return/act on
notifications belonging to that user.
"""

from fastapi import APIRouter, Depends, HTTPException, Query

from app.routes.deps import get_current_user
from app.services import notification_service
from app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("")
async def list_notifications(
    unread_only: bool = Query(False),
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    type_filter: str | None = Query(None, alias="type"),
    user: dict = Depends(get_current_user),
):
    return await notification_service.list_for_user(
        user_id=user["_id"],
        unread_only=unread_only,
        limit=limit,
        offset=offset,
        type_filter=type_filter,
    )


@router.get("/unread-count")
async def get_unread_count(user: dict = Depends(get_current_user)):
    count = await notification_service.unread_count(user["_id"])
    return {"count": count}


@router.patch("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    user: dict = Depends(get_current_user),
):
    ok = await notification_service.mark_read(user["_id"], notification_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"ok": True}


@router.post("/read-all")
async def mark_all_read(user: dict = Depends(get_current_user)):
    n = await notification_service.mark_all_read(user["_id"])
    return {"updated": n}


@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: str,
    user: dict = Depends(get_current_user),
):
    ok = await notification_service.delete_one(user["_id"], notification_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"ok": True}


@router.delete("")
async def clear_all(user: dict = Depends(get_current_user)):
    n = await notification_service.clear_all(user["_id"])
    return {"deleted": n}