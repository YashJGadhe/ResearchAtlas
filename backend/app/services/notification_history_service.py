"""
Notification history service — audit-oriented query layer.

Used by /admin/notifications/history/* endpoints.
"""

from datetime import datetime, timedelta

from bson import ObjectId

from app.core.database import get_collection
from app.utils.helpers import safe_str, utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)


# ----------------------------------------------------------------------
# Query
# ----------------------------------------------------------------------
async def list_history(
    type_filter: str | None = None,
    user_id: str | None = None,
    email_status: str | None = None,
    read: bool | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict:
    """
    List notifications with filters, joined with current user data as
    fallback when snapshot fields are missing (legacy records).
    """
    col = get_collection("notifications")
    query: dict = {}

    if type_filter:
        query["type"] = type_filter
    if user_id:
        query["user_id"] = user_id
    if email_status:
        query["email_status"] = email_status
    if read is not None:
        query["read"] = read

    # Date range
    created: dict = {}
    if date_from:
        try:
            created["$gte"] = datetime.fromisoformat(date_from)
        except ValueError:
            pass
    if date_to:
        try:
            # Include the entire end day
            end = datetime.fromisoformat(date_to) + timedelta(days=1)
            created["$lt"] = end
        except ValueError:
            pass
    if created:
        query["created_at"] = created

    # Free-text search
    if search:
        import re
        rx = {"$regex": re.escape(search), "$options": "i"}
        query["$or"] = [
            {"title": rx},
            {"body": rx},
            {"recipient_email": rx},
            {"recipient_name": rx},
        ]

    # ---- Fetch page ----
    cursor = (
        col.find(query)
        .sort("created_at", -1)
        .skip(offset)
        .limit(limit)
    )
    items = []
    async for d in cursor:
        d["_id"] = str(d["_id"])

        # Legacy fallback: if snapshot is missing, join live user data
        if not d.get("recipient_email") or not d.get("recipient_name"):
            u = await get_collection("users").find_one(
                {"_id": ObjectId(d["user_id"])},
                {"email": 1, "name": 1},
            )
            if u:
                d.setdefault("recipient_email", u.get("email"))
                d.setdefault("recipient_name", u.get("name"))

        items.append(d)

    total = await col.count_documents(query)

    return {"items": items, "total": total}


# ----------------------------------------------------------------------
# Stats
# ----------------------------------------------------------------------
async def get_stats(days: int = 30) -> dict:
    """Return aggregate delivery stats for the past N days."""
    col = get_collection("notifications")
    since = utc_now() - timedelta(days=days)

    base = {"created_at": {"$gte": since}}

    total = await col.count_documents(base)
    sent = await col.count_documents({**base, "email_status": "sent"})
    failed = await col.count_documents({**base, "email_status": "failed"})
    skipped = await col.count_documents({**base, "email_status": "skipped"})
    pending = await col.count_documents({**base, "email_status": "pending"})
    read_count = await col.count_documents({**base, "read": True})

    # Legacy records without email_status — treat as "legacy"
    legacy = await col.count_documents({
        **base,
        "email_status": {"$exists": False},
    })

    # Delivery success rate (sent / (sent + failed))
    attempts = sent + failed
    success_rate = round((sent / attempts) * 100, 1) if attempts else 0.0
    read_rate = round((read_count / sent) * 100, 1) if sent else 0.0

    return {
        "days": days,
        "total": total,
        "sent": sent,
        "failed": failed,
        "skipped": skipped,
        "pending": pending,
        "legacy": legacy,
        "read": read_count,
        "success_rate": success_rate,
        "read_rate": read_rate,
    }


# ----------------------------------------------------------------------
# Per-recipient history
# ----------------------------------------------------------------------
async def recipient_history(user_id: str, limit: int = 30) -> dict:
    """Return all notifications for one user + a summary."""
    col = get_collection("notifications")

    try:
        oid = ObjectId(user_id)
    except Exception:
        return {"error": "Invalid user id"}

    user = await get_collection("users").find_one(
        {"_id": oid},
        {"name": 1, "email": 1, "role": 1},
    )
    if not user:
        return {"error": "User not found"}

    total = await col.count_documents({"user_id": user_id})
    unread = await col.count_documents({"user_id": user_id, "read": False})
    email_sent = await col.count_documents({"user_id": user_id, "email_sent": True})
    email_failed = await col.count_documents({
        "user_id": user_id,
        "email_status": "failed",
    })

    items = []
    async for d in col.find({"user_id": user_id}).sort("created_at", -1).limit(limit):
        d["_id"] = str(d["_id"])
        items.append(d)

    return {
        "user": {
            "id": str(user["_id"]),
            "name": user.get("name"),
            "email": user.get("email"),
            "role": user.get("role"),
        },
        "summary": {
            "total": total,
            "unread": unread,
            "email_sent": email_sent,
            "email_failed": email_failed,
        },
        "items": items,
    }
    
# ----------------------------------------------------------------------
# Export helpers
# ----------------------------------------------------------------------
async def list_for_export(
    type_filter: str | None = None,
    user_id: str | None = None,
    email_status: str | None = None,
    read: bool | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    search: str | None = None,
    max_rows: int = 5000,
) -> list[dict]:
    """
    Fetch notifications for export. Reuses list_history's filter logic
    but returns only the items array (no pagination metadata).
    """
    result = await list_history(
        type_filter=type_filter,
        user_id=user_id,
        email_status=email_status,
        read=read,
        date_from=date_from,
        date_to=date_to,
        search=search,
        limit=max_rows,
        offset=0,
    )
    return result.get("items", [])


# ----------------------------------------------------------------------
# Bulk re-send
# ----------------------------------------------------------------------
async def resend_notifications(notification_ids: list[str]) -> dict:
    """
    Re-send emails for the given notifications.

    Creates a NEW notification for each with type suffix "_resend" so
    the original audit record stays unchanged.
    """
    from app.services import notification_service, email_service

    col = get_collection("notifications")
    results = {"requested": len(notification_ids), "resent": 0, "failed": 0, "errors": []}

    for nid in notification_ids:
        try:
            orig = await col.find_one({"_id": ObjectId(nid)})
        except Exception:
            results["errors"].append(f"Invalid id: {nid}")
            results["failed"] += 1
            continue

        if not orig:
            results["errors"].append(f"Not found: {nid}")
            results["failed"] += 1
            continue

        user_id = orig.get("user_id")
        email = orig.get("recipient_email")
        if not user_id or not email:
            results["errors"].append(f"Missing user_id or email: {nid}")
            results["failed"] += 1
            continue

        # Build the re-send notification
        try:
            await notification_service.create_notification(
                user_id=user_id,
                type=f"{orig.get('type')}_resend",
                title=f"[Resent] {orig.get('title')}",
                body=orig.get("body") or "",
                priority=orig.get("priority") or "info",
                link=orig.get("link"),
                meta={
                    **(orig.get("meta") or {}),
                    "resend_of": nid,
                },
                dedup_key=None,   # always create
                send_email=True,
                email_context={
                    "recipient_name": orig.get("recipient_name") or "there",
                    "paper_title": (orig.get("meta") or {}).get("title") or orig.get("title"),
                    "paper_meta": "",
                    "source_label": (orig.get("meta") or {}).get("source") or "—",
                    "paper_url": orig.get("link") or "",
                },
            )
            results["resent"] += 1
        except Exception as e:
            logger.exception(f"[History] Resend failed for {nid}")
            results["errors"].append(f"Resend failed for {nid}: {e}")
            results["failed"] += 1

    logger.info(
        f"[History] Resent {results['resent']}/{results['requested']}, "
        f"{results['failed']} failed"
    )
    return results