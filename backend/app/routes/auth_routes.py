"""
Auth routes:
    POST /auth/register         — faculty self-registration (creates a PENDING registration)
    POST /auth/login            — login (only works for approved users)
    GET  /auth/me               — current user
    POST /auth/change-password  — self-service password change
"""
import asyncio
import jwt

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.database import get_collection
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
)
from app.schemas.auth_schema import (
    RegisterRequest,
    RegisterResponse,
    LoginRequest,
    TokenResponse,
    MeResponse,
    ChangePasswordRequest,
)
from app.models.user import UserPublic, UserRole
from app.routes.deps import get_current_user, get_current_user_optional
from app.utils.helpers import utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["Auth"])


# ----------------------------------------------------------------------
# Domain helpers
# ----------------------------------------------------------------------
def _is_email_allowed(email: str) -> bool:
    if not settings.ALLOWED_EMAIL_DOMAIN:
        return True
    domain = settings.ALLOWED_EMAIL_DOMAIN.strip().lower().lstrip("@")
    return email.strip().lower().endswith(f"@{domain}")


def _domain_error() -> HTTPException:
    domain = settings.ALLOWED_EMAIL_DOMAIN
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Only email addresses ending in @{domain} are allowed.",
    )


def _to_public(user: dict) -> UserPublic:
    return UserPublic(
        id=str(user["_id"]),
        name=user["name"],
        email=user["email"],
        role=user["role"],
        is_active=user.get("is_active", True),
        must_change_password=user.get("must_change_password", False),
        is_service_account=user.get("is_service_account", False),
        salutation=user.get("salutation"),
        first_name=user.get("first_name"),
        last_name=user.get("last_name"),
        gender=user.get("gender"),
        atlas_id=user.get("atlas_id"),
        faculty_id=user.get("faculty_id"),
        profile_completed=user.get("profile_completed", False),
        linkedin_url=user.get("linkedin_url"),
    )


def _build_full_name(salutation: str | None, first: str, last: str) -> str:
    """Compose 'Dr. Mangala Madankar' style name."""
    parts = []
    if salutation:
        parts.append(salutation.strip())
    parts.append(first.strip())
    parts.append(last.strip())
    return " ".join(p for p in parts if p)


# ----------------------------------------------------------------------
# Register — creates a PENDING registration
# ----------------------------------------------------------------------
@router.post("/register", response_model=RegisterResponse, status_code=201)
async def register(payload: RegisterRequest):
    """
    Faculty self-registration.

    Rules:
        - Email must match ALLOWED_EMAIL_DOMAIN.
        - Email must not already exist in `users` (already approved).
        - Email must not already exist in `pending_registrations` (already pending).
        - Stores a PENDING registration; no user account yet.
        - Admin must approve before the faculty can log in.
    """
    users = get_collection("users")
    pending = get_collection("pending_registrations")

    # ---- Domain check ----
    if not _is_email_allowed(payload.email):
        raise _domain_error()

    email = payload.email.lower().strip()

    # ---- Check for existing user ----
    if await users.find_one({"email": email}):
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists. Please log in.",
        )

    # ---- Check for existing pending registration ----
    # Only block if there's an ACTIVE pending one.
    # Old approved/rejected docs are historical and don't block re-registration.
    if await pending.find_one({"email": email, "status": "pending"}):
        raise HTTPException(
            status_code=409,
            detail="A registration with this email is already pending approval.",
        )

    # ---- Compose name ----
    full_name = _build_full_name(
        payload.salutation, payload.first_name, payload.last_name
    )

    # ---- Hash password off the event loop ----
    password_hash = await asyncio.to_thread(hash_password, payload.password)

    now = utc_now()
    doc = {
        "salutation": payload.salutation,
        "first_name": payload.first_name.strip(),
        "last_name": payload.last_name.strip(),
        "name": full_name,
        "gender": payload.gender,
        "email": email,
        "password_hash": password_hash,
        "status": "pending",
        "matched_faculty_id": None,
        "rejection_reason": None,
        "created_at": now,
        "reviewed_at": None,
        "reviewed_by": None,
    }

    await pending.insert_one(doc)

    logger.info(f"[Auth] Pending registration created: {email} ({full_name})")

    return RegisterResponse(
        message="Registration submitted. Awaiting admin approval.",
        email=email,
        status="pending",
    )


# ----------------------------------------------------------------------
# Login
# ----------------------------------------------------------------------
@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest):
    if not _is_email_allowed(payload.email):
        raise _domain_error()

    users = get_collection("users")
    user = await users.find_one({"email": payload.email.lower()})

    # ---- bcrypt off the event loop (this is the CPU-heavy part) ----
    if user:
        ok = await asyncio.to_thread(
            verify_password, payload.password, user["password_hash"]
        )
    else:
        # Still do a dummy hash so that unknown-email logins take similar
        # time to known-email logins (avoids user enumeration via timing).
        await asyncio.to_thread(verify_password, payload.password, "$2b$12$" + "x" * 53)
        ok = False

    if not user or not ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is inactive",
        )

    token = create_access_token(
        subject=str(user["_id"]),
        role=user["role"],
    )

    logger.info(f"[Auth] Login OK — {user['email']} ({user['role']})")

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=_to_public(user),
    )


# ----------------------------------------------------------------------
# Me
# ----------------------------------------------------------------------
@router.get("/me", response_model=MeResponse)
async def me(user: dict = Depends(get_current_user)):
    return MeResponse(user=_to_public(user))


# ----------------------------------------------------------------------
# Change password (self-service)
# ----------------------------------------------------------------------
@router.post("/change-password")
async def change_password(
    payload: ChangePasswordRequest,
    current_user: dict = Depends(get_current_user),
):
    users = get_collection("users")

    # ---- bcrypt verify off the event loop ----
    ok = await asyncio.to_thread(
        verify_password, payload.current_password, current_user["password_hash"]
    )
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect",
        )

    if payload.current_password == payload.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from current password",
        )

    # ---- bcrypt hash off the event loop ----
    new_hash = await asyncio.to_thread(hash_password, payload.new_password)

    now = utc_now()
    await users.update_one(
        {"_id": ObjectId(current_user["_id"])},
        {
            "$set": {
                "password_hash": new_hash,
                "must_change_password": False,
                "updated_at": now,
            }
        },
    )

    logger.info(f"[Auth] Password changed — {current_user['email']}")
    return {"message": "Password updated successfully"}