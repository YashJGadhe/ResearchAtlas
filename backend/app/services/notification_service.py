"""
Notification service — CRUD + dedup + optional email dispatch.
"""

import hashlib
from datetime import timedelta

from bson import ObjectId

from app.core.config import settings
from app.core.database import get_collection
from app.services import email_service
from app.utils.helpers import safe_str, utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)


# Types that trigger an email when `send_email=True`
EMAIL_ELIGIBLE_TYPES = {
    "publication_new",
    "registration_approved",
    "registration_rejected",
    "password_reset",
    "role_changed",
    "account_deactivated",
}


def make_dedup_key(*parts: str | None) -> str:
    """Stable hash for dedup checks."""
    joined = "|".join((p or "").strip().lower() for p in parts)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()


async def _check_email_rate_limit(user_id: str) -> bool:
    """True if the user is under the hourly email cap."""
    cap = settings.EMAIL_RATE_LIMIT_PER_HOUR
    if cap <= 0:
        return True

    since = utc_now() - timedelta(hours=1)
    count = await get_collection("notifications").count_documents({
        "user_id": user_id,
        "email_sent": True,
        "email_sent_at": {"$gte": since},
    })
    return count < cap


async def create_notification(
    user_id: str,
    type: str,
    title: str,
    body: str,
    priority: str = "info",
    link: str | None = None,
    meta: dict | None = None,
    send_email: bool = False,
    email_context: dict | None = None,
    dedup_key: str | None = None,
) -> dict | None:
    """
    Create a notification. Returns the inserted doc, or None if deduped.

    If `send_email=True` AND the type is email-eligible AND the recipient
    is under the hourly cap, an email is dispatched (fire-and-forget).
    """
    col = get_collection("notifications")
    now = utc_now()

    # ---- Snapshot recipient info for audit trail ----
    # Grab the user doc once so we can store email/name as it was at
    # notification time. Historical record stays accurate even if the
    # user's email or name changes later.
    recipient_user = await get_collection("users").find_one(
        {"_id": ObjectId(user_id)},
        {"email": 1, "name": 1},
    )
    recipient_email = safe_str((recipient_user or {}).get("email")) or None
    recipient_name = safe_str((recipient_user or {}).get("name")) or None
    
    # ---- Dedup: same (user, key) within the last 90 days ----
    if dedup_key:
        ninety_days_ago = now - timedelta(days=90)
        existing = await col.find_one({
            "user_id": user_id,
            "dedup_key": dedup_key,
            "created_at": {"$gte": ninety_days_ago},
        })
        if existing:
            logger.info(
                f"[Notif] Deduped — user={user_id} key={dedup_key[:8]}"
            )
            return None

    expires_at = now + timedelta(days=settings.NOTIFICATION_TTL_DAYS)

    doc = {
        "user_id": user_id,
        "type": type,
        "priority": priority,
        "title": title,
        "body": body,
        "link": link,
        "meta": meta or {},
        "dedup_key": dedup_key,
        "read": False,
        "read_at": None,
        "email_sent": False,
        "email_sent_at": None,
        # ---- New audit fields ----
        "recipient_email": recipient_email,
        "recipient_name": recipient_name,
        "email_status": "pending" if send_email else "skipped",
        "email_error": None,
        # ---- Timestamps ----
        "created_at": now,
        "expires_at": expires_at,
    }

    result = await col.insert_one(doc)
    doc["_id"] = str(result.inserted_id)

    logger.info(f"[Notif] Created {type} for user={user_id}")

    # ---- Email dispatch ----
    should_email = (
        send_email
        and type in EMAIL_ELIGIBLE_TYPES
        and await _check_email_rate_limit(user_id)
    )

    if should_email and email_context is not None:
        # Use the snapshot we stored above
        if recipient_email:
            sent = await email_service.send_template(
                to=recipient_email,
                template_key=type,
                context=email_context,
            )
            if sent:
                await col.update_one(
                    {"_id": result.inserted_id},
                    {"$set": {
                        "email_sent": True,
                        "email_sent_at": utc_now(),
                        "email_status": "sent",
                    }},
                )
                doc["email_sent"] = True
                doc["email_status"] = "sent"
            else:
                await col.update_one(
                    {"_id": result.inserted_id},
                    {"$set": {
                        "email_status": "failed",
                        "email_error": "SMTP send failed (see server log)",
                    }},
                )
                doc["email_status"] = "failed"
        else:
            logger.warning(f"[Notif] No email on user {user_id} — skipping email")
            await col.update_one(
                {"_id": result.inserted_id},
                {"$set": {"email_status": "skipped", "email_error": "No email on user"}},
            )
            doc["email_status"] = "skipped"

    return doc


# ----------------------------------------------------------------------
# Read API
# ----------------------------------------------------------------------
async def list_for_user(
    user_id: str,
    unread_only: bool = False,
    limit: int = 30,
    offset: int = 0,
    type_filter: str | None = None,
) -> dict:
    col = get_collection("notifications")
    query: dict = {"user_id": user_id}
    if unread_only:
        query["read"] = False
    if type_filter:
        query["type"] = type_filter

    cursor = (
        col.find(query)
        .sort("created_at", -1)
        .skip(offset)
        .limit(limit)
    )
    items = []
    async for d in cursor:
        d["_id"] = str(d["_id"])
        items.append(d)

    total = await col.count_documents(query)
    unread = await col.count_documents({"user_id": user_id, "read": False})

    return {"items": items, "total": total, "unread_count": unread}


async def unread_count(user_id: str) -> int:
    return await get_collection("notifications").count_documents(
        {"user_id": user_id, "read": False}
    )


async def mark_read(user_id: str, notification_id: str) -> bool:
    r = await get_collection("notifications").update_one(
        {"_id": _to_oid(notification_id), "user_id": user_id},
        {"$set": {"read": True, "read_at": utc_now()}},
    )
    return r.modified_count > 0


async def mark_all_read(user_id: str) -> int:
    r = await get_collection("notifications").update_many(
        {"user_id": user_id, "read": False},
        {"$set": {"read": True, "read_at": utc_now()}},
    )
    return r.modified_count


async def delete_one(user_id: str, notification_id: str) -> bool:
    r = await get_collection("notifications").delete_one({
        "_id": _to_oid(notification_id),
        "user_id": user_id,
    })
    return r.deleted_count > 0


async def clear_all(user_id: str) -> int:
    r = await get_collection("notifications").delete_many({"user_id": user_id})
    return r.deleted_count


def _to_oid(x: str | ObjectId) -> ObjectId:
    if isinstance(x, ObjectId):
        return x
    return ObjectId(x)