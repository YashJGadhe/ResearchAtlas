"""
User management routes (admin-only).

    GET    /users                          — list active users
    GET    /users/deleted                  — list soft-deleted users
    GET    /users/stats                    — counts for the dashboard
    GET    /users/{id}                     — get one user
    PATCH  /users/{id}                     — edit name / role / is_active
    DELETE /users/{id}                     — soft delete
    POST   /users/{id}/restore             — restore soft-deleted
    POST   /users/{id}/reset-password      — reset a user's password
    POST   /users/create-service-admin     — create the CSE service admin (idempotent)
"""

import asyncio
import secrets
import string

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.database import get_collection
from app.core.security import hash_password
from app.services import notification_hooks
from app.models.user import UserRole, UserUpdateRequest
from app.routes.deps import require_admin
from app.schemas.auth_schema import (
    UserListItem,
    UserListResponse,
    UserMessageResponse,
    ResetPasswordResponse,
    CreateServiceAdminResponse,
)
from app.utils.helpers import utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/users", tags=["Users"])


# ----------------------------------------------------------------------
# Constants — service admin
# ----------------------------------------------------------------------
SERVICE_ADMIN_EMAIL = "admin.cse@raisoni.net"
SERVICE_ADMIN_NAME = "CSE Admin (Service Account)"
SERVICE_ADMIN_DEFAULT_PASSWORD = "ChangeMe@2026"


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _parse_oid(user_id: str) -> ObjectId:
    try:
        return ObjectId(user_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid user id")


def _serialize(doc: dict) -> UserListItem:
    return UserListItem(
        id=str(doc["_id"]),
        name=doc["name"],
        email=doc["email"],
        role=doc["role"],
        is_active=doc.get("is_active", True),
        must_change_password=doc.get("must_change_password", False),
        is_service_account=doc.get("is_service_account", False),
        created_at=doc["created_at"],
        updated_at=doc["updated_at"],
        deleted_at=doc.get("deleted_at"),
    )


async def _count_active_admins() -> int:
    """Number of active (non-deleted, is_active=True) admins."""
    return await get_collection("users").count_documents(
        {
            "role": "admin",
            "is_active": True,
            "deleted_at": None,
        }
    )


def _generate_temp_password(length: int = 10) -> str:
    """Generate a random temporary password."""
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


# ======================================================================
# LIST
# ======================================================================
@router.get("", response_model=UserListResponse)
async def list_users(_admin: dict = Depends(require_admin)):
    cursor = (
        get_collection("users")
        .find({"deleted_at": None})
        .sort("created_at", 1)
    )
    items = [_serialize(d) async for d in cursor]
    return UserListResponse(total=len(items), items=items)


@router.get("/deleted", response_model=UserListResponse)
async def list_deleted_users(_admin: dict = Depends(require_admin)):
    cursor = (
        get_collection("users")
        .find({"deleted_at": {"$ne": None}})
        .sort("deleted_at", -1)
    )
    items = [_serialize(d) async for d in cursor]
    return UserListResponse(total=len(items), items=items)


# ======================================================================
# STATS — counts for the admin dashboard
# ======================================================================
@router.get("/stats")
async def user_stats(_admin: dict = Depends(require_admin)):
    """Return user counts by role and status. Used by the dashboard."""
    users = get_collection("users")
    base = {"deleted_at": None}

    total = await users.count_documents(base)
    admins = await users.count_documents({**base, "role": "admin"})
    faculty = await users.count_documents({**base, "role": "faculty"})
    active = await users.count_documents({**base, "is_active": True})
    inactive = await users.count_documents({**base, "is_active": False})
    deleted = await users.count_documents({"deleted_at": {"$ne": None}})

    return {
        "total": total,
        "admins": admins,
        "faculty": faculty,
        "active": active,
        "inactive": inactive,
        "deleted": deleted,
    }


# ======================================================================
# Create Service Admin (idempotent) — MUST be declared BEFORE /{user_id}
# ======================================================================
@router.post("/create-service-admin", response_model=CreateServiceAdminResponse)
async def create_service_admin(admin: dict = Depends(require_admin)):
    """
    Create the CSE service admin account (idempotent).

    Used for admin handover. Protected from deletion/deactivation/demotion.
    The initial password forces a change on first login.
    """
    users = get_collection("users")

    existing = await users.find_one({"email": SERVICE_ADMIN_EMAIL})
    if existing:
        return CreateServiceAdminResponse(
            message=f"Service admin already exists ({SERVICE_ADMIN_EMAIL})",
            created=False,
            email=SERVICE_ADMIN_EMAIL,
        )

    now = utc_now()
    doc = {
        "name": SERVICE_ADMIN_NAME,
        "email": SERVICE_ADMIN_EMAIL,
        "role": "admin",
        "password_hash": await asyncio.to_thread(
            hash_password, SERVICE_ADMIN_DEFAULT_PASSWORD
        ),
        "is_active": True,
        "must_change_password": True,
        "is_service_account": True,
        "created_at": now,
        "updated_at": now,
    }
    await users.insert_one(doc)

    logger.info(
        f"[Users] Service admin created: {SERVICE_ADMIN_EMAIL} "
        f"by {admin.get('email')}"
    )

    return CreateServiceAdminResponse(
        message=f"Service admin created ({SERVICE_ADMIN_EMAIL})",
        created=True,
        email=SERVICE_ADMIN_EMAIL,
        temporary_password=SERVICE_ADMIN_DEFAULT_PASSWORD,
        note="The password is shown only once. Change it on first login.",
    )


# ======================================================================
# GET one
# ======================================================================
@router.get("/{user_id}", response_model=UserListItem)
async def get_user(user_id: str, _admin: dict = Depends(require_admin)):
    oid = _parse_oid(user_id)
    doc = await get_collection("users").find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="User not found")
    return _serialize(doc)


# ======================================================================
# EDIT (name / role / is_active)
# ======================================================================
@router.patch("/{user_id}", response_model=UserListItem)
async def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    admin: dict = Depends(require_admin),
):
    oid = _parse_oid(user_id)
    col = get_collection("users")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    is_self = str(existing["_id"]) == admin["_id"]
    is_service = existing.get("is_service_account", False)

    update: dict = {"updated_at": utc_now()}

    # ---- Name ----
    if payload.name is not None:
        name = payload.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Name cannot be empty")
        update["name"] = name

    # ---- Role ----
    if payload.role is not None and payload.role != existing["role"]:
        # Service account protection
        if is_service:
            raise HTTPException(
                status_code=400,
                detail="Cannot change the service admin's role.",
            )
        # Prevent self-demotion
        if is_self:
            raise HTTPException(
                status_code=400,
                detail="You cannot change your own role.",
            )
        # Prevent removing the last admin
        if existing["role"] == "admin" and payload.role != "admin":
            if (await _count_active_admins()) <= 1:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot demote the last remaining admin.",
                )
        update["role"] = payload.role

    # ---- is_active ----
    if payload.is_active is not None and payload.is_active != existing.get(
        "is_active", True
    ):
        # Service account protection
        if is_service and payload.is_active is False:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate the service admin account.",
            )
        if is_self and not payload.is_active:
            raise HTTPException(
                status_code=400,
                detail="You cannot deactivate your own account.",
            )
        update["is_active"] = payload.is_active

    await col.update_one({"_id": oid}, {"$set": update})

    refreshed = await col.find_one({"_id": oid})

    # ---- Fire notifications on meaningful changes (fire-and-forget) ----
    if "role" in update and update["role"] != existing["role"]:
        try:
            await notification_hooks.notify_role_changed(
                user_id=user_id,
                user_name=existing.get("name", "there"),
                old_role=existing["role"],
                new_role=update["role"],
            )
        except Exception as e:
            logger.warning(f"[Users] Role-change notification failed: {e}")

    if "is_active" in update and update["is_active"] is False:
        try:
            await notification_hooks.notify_account_deactivated(
                user_id=user_id,
                user_name=existing.get("name", "there"),
            )
        except Exception as e:
            logger.warning(f"[Users] Deactivation notification failed: {e}")

    logger.info(f"[Users] Updated {user_id}: {list(update.keys())}")
    return _serialize(refreshed)


# ======================================================================
# DELETE (soft)
# ======================================================================
@router.delete("/{user_id}", response_model=UserMessageResponse)
async def delete_user(user_id: str, admin: dict = Depends(require_admin)):
    oid = _parse_oid(user_id)
    col = get_collection("users")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    # Service account protection
    if existing.get("is_service_account"):
        raise HTTPException(
            status_code=400,
            detail="Cannot delete the service admin account. "
                   "It is used for admin handover.",
        )

    if existing.get("deleted_at") is not None:
        raise HTTPException(status_code=400, detail="User already deleted")

    # Prevent self-delete
    if str(existing["_id"]) == admin["_id"]:
        raise HTTPException(
            status_code=400, detail="You cannot delete your own account."
        )

    # Prevent removing the last admin
    if existing["role"] == "admin" and (await _count_active_admins()) <= 1:
        raise HTTPException(
            status_code=400, detail="Cannot delete the last remaining admin."
        )

    now = utc_now()
    await col.update_one(
        {"_id": oid},
        {"$set": {"deleted_at": now, "updated_at": now}},
    )

    logger.info(f"[Users] Soft-deleted {user_id}")
    return UserMessageResponse(
        message=f"User '{existing.get('email')}' moved to deleted",
        user_id=user_id,
    )


# ======================================================================
# RESTORE
# ======================================================================
@router.post("/{user_id}/restore", response_model=UserMessageResponse)
async def restore_user(user_id: str, _admin: dict = Depends(require_admin)):
    oid = _parse_oid(user_id)
    col = get_collection("users")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    if existing.get("deleted_at") is None:
        raise HTTPException(status_code=400, detail="User is not deleted")

    now = utc_now()
    await col.update_one(
        {"_id": oid},
        {"$set": {"deleted_at": None, "updated_at": now}},
    )

    logger.info(f"[Users] Restored {user_id}")
    return UserMessageResponse(
        message=f"User '{existing.get('email')}' restored",
        user_id=user_id,
    )


# ======================================================================
# Reset password (admin only)
# ======================================================================
@router.post("/{user_id}/reset-password", response_model=ResetPasswordResponse)
async def reset_password(
    user_id: str,
    admin: dict = Depends(require_admin),
):
    """
    Admin resets a user's password to a randomly generated temporary one.
    The returned password must be shared with the user manually.
    The user is forced to change it on next login.
    """
    oid = _parse_oid(user_id)
    col = get_collection("users")

    existing = await col.find_one({"_id": oid})
    if not existing:
        raise HTTPException(status_code=404, detail="User not found")

    if existing.get("deleted_at") is not None:
        raise HTTPException(
            status_code=400,
            detail="Cannot reset deleted user's password",
        )

    temp_password = _generate_temp_password(10)
    now = utc_now()

    new_hash = await asyncio.to_thread(hash_password, temp_password)

    await col.update_one(
        {"_id": oid},
        {
            "$set": {
                "password_hash": new_hash,
                "must_change_password": True,
                "updated_at": now,
            }
        },
    )

    # ---- Fire notification to the user (fire-and-forget) ----
    try:
        await notification_hooks.notify_password_reset(
            user_id=user_id,
            user_name=existing.get("name") or existing.get("email", "there"),
            temp_password=temp_password,
        )
    except Exception as e:
        logger.warning(f"[Users] Password-reset notification failed: {e}")

    logger.info(
        f"[Users] Password reset for {existing['email']} by {admin.get('email')}"
    )

    return ResetPasswordResponse(
        message=f"Password reset for {existing['email']}",
        user_id=user_id,
        email=existing["email"],
        temporary_password=temp_password,
    )