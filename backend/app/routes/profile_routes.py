"""
Profile routes — faculty self-service.

    GET   /profile/me   — return own profile (combined user + faculty)
    PATCH /profile/me   — update LinkedIn + academic identifiers
"""

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException

from app.core.database import get_collection
from app.routes.deps import get_current_user_with_faculty, get_view_context
from app.schemas.profile_schema import (
    ProfileResponse,
    ProfileUpdateRequest,
    AcademicIdentifiers,
)
from app.utils.helpers import utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/profile", tags=["Profile"])


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _to_identifiers(raw: dict | None) -> AcademicIdentifiers:
    raw = raw or {}
    return AcademicIdentifiers(
        orcid_id=raw.get("orcid_id"),
        scopus_author_id=raw.get("scopus_author_id"),
        google_scholar_id=raw.get("google_scholar_id"),
        wos_author_id=raw.get("wos_author_id"),
        orcid_url=raw.get("orcid_url"),
        scopus_url=raw.get("scopus_url"),
        google_scholar_url=raw.get("google_scholar_url"),
        wos_url=raw.get("wos_url"),
    )


def _build_response(user: dict, faculty: dict | None) -> ProfileResponse:
    faculty = faculty or {}
    return ProfileResponse(
        user_id=str(user["_id"]),
        atlas_id=user.get("atlas_id"),
        salutation=user.get("salutation"),
        first_name=user.get("first_name"),
        last_name=user.get("last_name"),
        name=user.get("name", ""),
        email=user.get("email"),
        gender=user.get("gender"),
        linkedin_url=user.get("linkedin_url"),
        profile_completed=user.get("profile_completed", False),
        faculty_id=str(faculty.get("_id")) if faculty.get("_id") else user.get("faculty_id"),
        department=faculty.get("department"),
        designation=faculty.get("designation"),
        identifiers=_to_identifiers(faculty.get("identifiers")),
    )


# ----------------------------------------------------------------------
# GET /profile/me
# ----------------------------------------------------------------------
@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    view_mode: str = "auto",
    ctx: dict = Depends(get_view_context),
):
    """
    Return the logged-in faculty's profile.

    Admins with a faculty_id can access this in faculty view mode.
    """
    acting_role = ctx.get("acting_role", "faculty")
    if acting_role != "faculty":
        raise HTTPException(
            status_code=403,
            detail="Profile is only available to faculty accounts. "
                   "Switch to Faculty View first.",
        )
    return _build_response(ctx, ctx.get("faculty"))


# ----------------------------------------------------------------------
# PATCH /profile/me
# ----------------------------------------------------------------------
@router.patch("/me", response_model=ProfileResponse)
async def update_my_profile(
    payload: ProfileUpdateRequest,
    view_mode: str = "auto",
    ctx: dict = Depends(get_view_context),
):
    """
    Update the logged-in faculty's LinkedIn URL and/or academic identifiers.

    Admins with a faculty_id can update their own profile in faculty view mode.
    """
    acting_role = ctx.get("acting_role", "faculty")
    if acting_role != "faculty":
        raise HTTPException(
            status_code=403,
            detail="Profile is only available to faculty accounts. "
                   "Switch to Faculty View first.",
        )

    faculty_id = ctx.get("faculty_id")
    if not faculty_id:
        raise HTTPException(
            status_code=400,
            detail="No faculty record linked to this account. "
                   "Please contact the administrator.",
        )

    try:
        fac_oid = ObjectId(faculty_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid faculty link")

    users_col = get_collection("users")
    faculty_col = get_collection("faculty")

    now = utc_now()

    # ---- Update user doc (linkedin_url) ----
    user_update: dict = {"updated_at": now}
    if payload.linkedin_url is not None:
        user_update["linkedin_url"] = payload.linkedin_url.strip() or None

    # ---- Update faculty doc (identifiers) ----
    faculty_update: dict = {"updated_at": now}
    if payload.identifiers is not None:
        # Merge with existing — only overwrite provided fields
        existing = await faculty_col.find_one({"_id": fac_oid}) or {}
        existing_ids = existing.get("identifiers") or {}

        new_ids = dict(existing_ids)

        for field in (
            "orcid_id",
            "scopus_author_id",
            "google_scholar_id",
            "wos_author_id",
            "orcid_url",
            "scopus_url",
            "google_scholar_url",
            "wos_url",
        ):
            val = getattr(payload.identifiers, field, None)
            if val is not None:
                v = val.strip() if isinstance(val, str) else val
                new_ids[field] = v or None

        faculty_update["identifiers"] = new_ids

    # ---- Determine if profile is now "complete" ----
    # Check the MERGED identifiers (existing + new), not just the current payload.
    # This way a call that only updates linkedin_url doesn't wipe the completed flag.
    refreshed_faculty = await faculty_col.find_one({"_id": fac_oid}) or {}
    final_ids = (
        faculty_update.get("identifiers")
        or refreshed_faculty.get("identifiers")
        or {}
    )
    has_any_id = any(
        final_ids.get(k)
        for k in ("orcid_id", "scopus_author_id", "google_scholar_id", "wos_author_id")
    )
    user_update["profile_completed"] = bool(has_any_id)

    # ---- Persist ----
    await users_col.update_one(
        {"_id": ObjectId(ctx["_id"])}, {"$set": user_update}
    )
    await faculty_col.update_one({"_id": fac_oid}, {"$set": faculty_update})

    # ---- Return refreshed view ----
    refreshed_user = await users_col.find_one({"_id": ObjectId(ctx["_id"])})
    refreshed_faculty = await faculty_col.find_one({"_id": fac_oid})
    refreshed_faculty["_id"] = str(refreshed_faculty["_id"])

    logger.info(
        f"[Profile] Updated {ctx['email']}: "
        f"profile_completed={user_update['profile_completed']}"
    )

    return _build_response(refreshed_user, refreshed_faculty)