"""
Notification hooks — thin wrappers that fire notifications for
common lifecycle events.

Called from:
    - admin_registration_routes (approve / reject / submit)
    - user_routes (password_reset / role_changed / account_deactivated)
"""

from app.core.config import settings
from app.core.database import get_collection
from app.services import notification_service
from app.utils.logger import get_logger

logger = get_logger(__name__)


async def notify_registration_approved(
    user_id: str,
    faculty_name: str,
    atlas_id: str,
    email: str,
) -> None:
    await notification_service.create_notification(
        user_id=user_id,
        type="registration_approved",
        title="Your account is approved",
        body=f"Welcome to Research Atlas! Your Atlas ID is {atlas_id}.",
        priority="success",
        link="/dashboard",
        meta={"atlas_id": atlas_id, "email": email},
        dedup_key=notification_service.make_dedup_key(user_id, "reg_approved"),
        send_email=True,
        email_context={
            "recipient_name": faculty_name,
            "atlas_id": atlas_id,
            "login_url": f"{settings.FRONTEND_URL}/login",
        },
    )


async def notify_registration_rejected(
    user_id: str,
    faculty_name: str,
    reason: str | None,
) -> None:
    # Render the reason as an HTML block (or nothing if no reason)
    if reason:
        reason_block = (
            '<div style="background:#FEF2F2;border-left:4px solid #EF4444;'
            'padding:14px 18px;border-radius:6px;margin-bottom:20px;">'
            '<div style="font-size:11px;font-weight:600;color:#B91C1C;'
            'text-transform:uppercase;letter-spacing:0.04em;margin-bottom:4px;">'
            "Reason</div>"
            f'<div style="font-size:13px;color:#991B1B;">{reason}</div>'
            "</div>"
        )
    else:
        reason_block = ""

    await notification_service.create_notification(
        user_id=user_id,
        type="registration_rejected",
        title="Registration update",
        body=reason or "Your registration was not approved at this time.",
        priority="warning",
        link=None,
        meta={"reason": reason},
        dedup_key=notification_service.make_dedup_key(user_id, "reg_rejected"),
        send_email=True,
        email_context={
            "recipient_name": faculty_name,
            "reason_block": reason_block,
        },
    )


async def notify_registration_submitted(
    pending_email: str,
    pending_name: str,
    pending_id: str,
) -> None:
    """
    Notify every active admin when a new registration comes in.
    In-app only — no emails (keeps admin inboxes clean).
    """
    admins_cursor = get_collection("users").find(
        {"role": "admin", "deleted_at": None, "is_active": True},
        {"_id": 1},
    )
    async for admin in admins_cursor:
        await notification_service.create_notification(
            user_id=str(admin["_id"]),
            type="registration_submitted",
            title="New registration submitted",
            body=f"{pending_name} ({pending_email}) is awaiting review.",
            priority="info",
            link="/admin/registrations",
            meta={"pending_id": pending_id, "email": pending_email},
            dedup_key=notification_service.make_dedup_key(
                str(admin["_id"]), "reg_submitted", pending_id
            ),
            send_email=False,
        )


async def notify_password_reset(
    user_id: str,
    user_name: str,
    temp_password: str,
) -> None:
    await notification_service.create_notification(
        user_id=user_id,
        type="password_reset",
        title="Your password was reset",
        body="An administrator reset your password. Check your email.",
        priority="warning",
        link="/login",
        meta={},
        dedup_key=notification_service.make_dedup_key(user_id, "pwd_reset"),
        send_email=True,
        email_context={
            "recipient_name": user_name,
            "temp_password": temp_password,
            "login_url": f"{settings.FRONTEND_URL}/login",
        },
    )


async def notify_role_changed(
    user_id: str,
    user_name: str,
    old_role: str,
    new_role: str,
) -> None:
    await notification_service.create_notification(
        user_id=user_id,
        type="role_changed",
        title="Your role was updated",
        body=f"Your role was changed from {old_role} to {new_role}.",
        priority="info",
        link="/dashboard",
        meta={"old_role": old_role, "new_role": new_role},
        dedup_key=notification_service.make_dedup_key(
            user_id, "role_changed", new_role
        ),
        send_email=False,
        email_context={
            "recipient_name": user_name,
            "old_role": old_role,
            "new_role": new_role,
        },
    )


async def notify_account_deactivated(
    user_id: str,
    user_name: str,
) -> None:
    await notification_service.create_notification(
        user_id=user_id,
        type="account_deactivated",
        title="Your account was deactivated",
        body="Contact your administrator to reactivate your account.",
        priority="warning",
        link=None,
        meta={},
        dedup_key=notification_service.make_dedup_key(
            user_id, "acct_deactivated"
        ),
        send_email=False,
    )