"""
Shared FastAPI dependencies — auth guards used by routes.

Exports:
    bearer_scheme                : HTTPBearer scheme (auto_error=False)
    get_current_user             : raises 401 if token missing/invalid
    get_current_user_optional    : returns None if token missing/invalid
    require_admin                : raises 403 unless user.role == 'admin'
"""

from typing import Any

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from bson import ObjectId

from app.core.database import get_collection
from app.core.security import decode_access_token, JWTError


# Bearer token scheme — auto_error=False so we control the error response
bearer_scheme = HTTPBearer(auto_error=False)


# ----------------------------------------------------------------------
# Required auth
# ----------------------------------------------------------------------
async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any]:
    """
    Decode the JWT from the Authorization header, look up the user,
    and return the user document.

    Raises:
        401 — missing, malformed, expired, or invalid token
        401 — user no longer exists
        403 — user is deactivated
    """
    if creds is None or not creds.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )

    try:
        payload = decode_access_token(creds.credentials)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token",
        )

    try:
        oid = ObjectId(user_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed user id",
        )

    user = await get_collection("users").find_one({"_id": oid})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists",
        )

    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is inactive",
        )

    user["_id"] = str(user["_id"])
    return user


# ----------------------------------------------------------------------
# Admin guard
# ----------------------------------------------------------------------
async def require_admin(
    user: dict = Depends(get_current_user),
) -> dict[str, Any]:
    """Guard — only users with role='admin' may proceed."""
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


# ----------------------------------------------------------------------
# Optional auth
# ----------------------------------------------------------------------
async def get_current_user_optional(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, Any] | None:
    """
    Like `get_current_user`, but returns None instead of raising when
    the token is missing or invalid.

    Used by `/auth/register` so the first-ever bootstrap registration
    works without a token, while subsequent registrations require a
    valid authenticated admin.
    """
    if creds is None or not creds.credentials:
        return None

    try:
        payload = decode_access_token(creds.credentials)
    except JWTError:
        return None

    user_id = payload.get("sub")
    if not user_id:
        return None

    try:
        oid = ObjectId(user_id)
    except Exception:
        return None

    user = await get_collection("users").find_one({"_id": oid})
    if not user:
        return None

    user["_id"] = str(user["_id"])
    return user

# ----------------------------------------------------------------------
# Faculty-scoped helper — attaches the linked faculty doc to the user
# ----------------------------------------------------------------------
async def get_current_user_with_faculty(
    user: dict = Depends(get_current_user),
) -> dict:
    """
    Returns the user document with a `faculty` sub-document attached
    (or None) so routes can access the faculty record easily.

    Usage:
        @router.get("/something")
        async def handler(ctx = Depends(get_current_user_with_faculty)):
            user = ctx
            faculty = ctx.get("faculty")   # may be None
    """
    faculty_id = user.get("faculty_id")
    if not faculty_id:
        user["faculty"] = None
        return user

    try:
        oid = ObjectId(faculty_id)
    except Exception:
        user["faculty"] = None
        return user

    faculty = await get_collection("faculty").find_one({"_id": oid})
    if faculty:
        faculty["_id"] = str(faculty["_id"])
    user["faculty"] = faculty
    return user

# ----------------------------------------------------------------------
# View-mode helper — allows an admin with a faculty_id to act as faculty
# ----------------------------------------------------------------------
async def get_view_context(
    view_mode: str = "auto",
    user: dict = Depends(get_current_user_with_faculty),
) -> dict:
    """
    Resolve the effective 'acting role' for the current request.

    Query param `view_mode`:
        - "auto"     → use user's real role (default)
        - "admin"    → force admin view (only if user.role == admin)
        - "faculty"  → force faculty view (only if user has faculty_id)

    Returns the user dict with two extra keys:
        - "acting_role": "admin" | "faculty"
        - "faculty_id": the faculty record to filter by (or None for all)
    """
    real_role = user.get("role", "faculty")
    faculty_id = user.get("faculty_id")

    # Normalize
    view_mode = (view_mode or "auto").lower().strip()

    # Admin-only users cannot enter faculty mode unless they have a faculty_id
    if view_mode == "faculty":
        if not faculty_id:
            raise HTTPException(
                status_code=400,
                detail="No faculty record linked to this admin account.",
            )
        user["acting_role"] = "faculty"
        return user

    # Faculty users cannot enter admin mode
    if view_mode == "admin":
        if real_role != "admin":
            raise HTTPException(
                status_code=403,
                detail="Admin access required for admin view.",
            )
        user["acting_role"] = "admin"
        return user

    # Default: use real role
    user["acting_role"] = real_role
    return user