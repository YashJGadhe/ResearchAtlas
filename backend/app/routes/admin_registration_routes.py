"""
Admin routes for managing pending faculty registrations.

    GET    /admin/registrations              — list pending (default)
    GET    /admin/registrations?status=all   — list all (pending + approved + rejected)
    GET    /admin/registrations/count        — count of pending
    GET    /admin/registrations/{id}         — get one
    GET    /admin/registrations/{id}/suggest — suggest matching faculty records
    POST   /admin/registrations/{id}/approve — approve + create user
    POST   /admin/registrations/{id}/reject  — reject
"""

import asyncio
from difflib import SequenceMatcher

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.database import get_collection
from app.core.security import hash_password
from app.models.pending_registration import (
    PendingRegistrationPublic,
    PendingListResponse,
    ApproveRequest,
    RejectRequest,
)
from app.routes.deps import require_admin
from app.services.atlas_id_service import generate_atlas_id
from app.services import notification_hooks
from app.utils.helpers import utc_now
from app.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/admin/registrations", tags=["Admin: Registrations"])


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------
def _parse_oid(id_str: str) -> ObjectId:
    try:
        return ObjectId(id_str)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid id")


def _serialize(doc: dict) -> PendingRegistrationPublic:
    return PendingRegistrationPublic(
        id=str(doc["_id"]),
        salutation=doc["salutation"],
        first_name=doc["first_name"],
        last_name=doc["last_name"],
        name=doc["name"],
        gender=doc["gender"],
        email=doc["email"],
        status=doc.get("status", "pending"),
        matched_faculty_id=doc.get("matched_faculty_id"),
        created_at=doc["created_at"],
        reviewed_at=doc.get("reviewed_at"),
        reviewed_by=doc.get("reviewed_by"),
        rejection_reason=doc.get("rejection_reason"),
    )


def _name_similarity(a: str, b: str) -> float:
    """0..1 similarity between two names (case-insensitive)."""
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


# ----------------------------------------------------------------------
# LIST
# ----------------------------------------------------------------------
@router.get("", response_model=PendingListResponse)
async def list_registrations(
    status: str = "pending",
    _admin: dict = Depends(require_admin),
):
    """
    List registrations.

    Query param `status`:
        - "pending"  → only pending (default)
        - "all"      → all statuses
        - "approved" → only approved
        - "rejected" → only rejected
    """
    col = get_collection("pending_registrations")

    query: dict = {}
    if status != "all":
        query["status"] = status

    cursor = col.find(query).sort("created_at", -1)
    items = [_serialize(d) async for d in cursor]
    return PendingListResponse(total=len(items), items=items)


@router.get("/count")
async def count_pending(_admin: dict = Depends(require_admin)):
    col = get_collection("pending_registrations")
    n = await col.count_documents({"status": "pending"})
    return {"pending": n}


# ----------------------------------------------------------------------
# GET one
# ----------------------------------------------------------------------
@router.get("/{reg_id}", response_model=PendingRegistrationPublic)
async def get_registration(reg_id: str, _admin: dict = Depends(require_admin)):
    oid = _parse_oid(reg_id)
    doc = await get_collection("pending_registrations").find_one({"_id": oid})
    if not doc:
        raise HTTPException(status_code=404, detail="Registration not found")
    return _serialize(doc)


# ----------------------------------------------------------------------
# Suggest matching faculty
# ----------------------------------------------------------------------
class FacultySuggestion(BaseModel):
    faculty_id: str
    name: str
    department: str | None = None
    designation: str | None = None
    similarity: float


@router.get("/{reg_id}/suggest", response_model=list[FacultySuggestion])
async def suggest_matches(reg_id: str, _admin: dict = Depends(require_admin)):
    """
    Given a pending registration, return the top-5 matching faculty
    records (by name similarity). Useful for admin to pick the right link.
    """
    oid = _parse_oid(reg_id)
    pending = await get_collection("pending_registrations").find_one({"_id": oid})
    if not pending:
        raise HTTPException(status_code=404, detail="Registration not found")

    target = pending["name"]
    faculty_col = get_collection("faculty")

    # Get all active faculty
    candidates: list[dict] = []
    async for f in faculty_col.find({"deleted_at": None}):
        sim = _name_similarity(target, f.get("name", ""))
        candidates.append({
            "faculty_id": str(f["_id"]),
            "name": f.get("name", ""),
            "department": f.get("department"),
            "designation": f.get("designation"),
            "similarity": round(sim, 3),
        })

    candidates.sort(key=lambda x: x["similarity"], reverse=True)
    return candidates[:5]


# ----------------------------------------------------------------------
# APPROVE — create the user account
# ----------------------------------------------------------------------
@router.post("/{reg_id}/approve", response_model=dict)
async def approve_registration(
    reg_id: str,
    payload: ApproveRequest,
    admin: dict = Depends(require_admin),
):
    """
    Approve a pending registration.

    If `create_new_faculty` is True → creates a new faculty record.
    Otherwise → requires `matched_faculty_id` to link to an existing one.

    Creates the user account with:
        - Atlas ID (ATL-YYYY-NNNN)
        - faculty_id linked
        - profile_completed = false
    """
    oid = _parse_oid(reg_id)
    pending_col = get_collection("pending_registrations")
    users_col = get_collection("users")
    faculty_col = get_collection("faculty")

    pending = await pending_col.find_one({"_id": oid})
    if not pending:
        raise HTTPException(status_code=404, detail="Registration not found")

    if pending.get("status") != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Registration already {pending.get('status')}",
        )

    # ---- Resolve faculty_id ----
    faculty_id: str | None = None

    if payload.create_new_faculty:
        # Create a fresh faculty record
        new_fac = {
            "name": pending["name"],
            "department": None,
            "designation": None,
            "email": pending["email"],
            "identifiers": {
                "orcid_id": None,
                "scopus_author_id": None,
                "google_scholar_id": None,
                "wos_author_id": None,
            },
            "created_at": utc_now(),
            "updated_at": utc_now(),
            "deleted_at": None,
        }
        result = await faculty_col.insert_one(new_fac)
        faculty_id = str(result.inserted_id)
        logger.info(f"[Admin] Created new faculty record: {pending['name']}")
    else:
        if not payload.matched_faculty_id:
            raise HTTPException(
                status_code=400,
                detail="Either matched_faculty_id or create_new_faculty is required.",
            )
        try:
            fac_oid = ObjectId(payload.matched_faculty_id)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid faculty id")

        target_faculty = await faculty_col.find_one({"_id": fac_oid})
        if not target_faculty:
            raise HTTPException(status_code=404, detail="Faculty not found")
        faculty_id = str(fac_oid)

    # ---- Generate Atlas ID ----
    atlas_id = await generate_atlas_id()

    # ---- Create the user ----
    now = utc_now()
    user_doc = {
        "name": pending["name"],
        "email": pending["email"],
        "role": "faculty",
        "password_hash": pending["password_hash"],
        "is_active": True,
        "must_change_password": False,
        "is_service_account": False,
        # Extended fields
        "salutation": pending["salutation"],
        "first_name": pending["first_name"],
        "last_name": pending["last_name"],
        "gender": pending["gender"],
        "atlas_id": atlas_id,
        "faculty_id": faculty_id,
        "profile_completed": False,
        "linkedin_url": None,
        "created_at": now,
        "updated_at": now,
        "deleted_at": None,
    }
    result = await users_col.insert_one(user_doc)
    user_id = str(result.inserted_id)

    # ---- Update pending doc ----
    await pending_col.update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "approved",
                "matched_faculty_id": faculty_id,
                "reviewed_at": now,
                "reviewed_by": admin.get("email"),
            }
        },
    )

    # ---- Back-link faculty.linked_user_id ----
    await faculty_col.update_one(
        {"_id": ObjectId(faculty_id)},
        {"$set": {"linked_user_id": user_id, "updated_at": now}},
    )

    # ---- Notify the approved user (fire-and-forget) ----
    try:
        await notification_hooks.notify_registration_approved(
            user_id=user_id,
            faculty_name=pending["name"],
            atlas_id=atlas_id,
            email=pending["email"],
        )
    except Exception as e:
        logger.warning(f"[Admin] Approval notification failed: {e}")

    logger.info(
        f"[Admin] Approved registration {pending['email']} → "
        f"Atlas ID {atlas_id}, faculty_id {faculty_id}"
    )

    return {
        "message": f"Approved. User created with Atlas ID {atlas_id}.",
        "user_id": user_id,
        "atlas_id": atlas_id,
        "faculty_id": faculty_id,
        "email": pending["email"],
    }


# ----------------------------------------------------------------------
# REJECT
# ----------------------------------------------------------------------
@router.post("/{reg_id}/reject", response_model=dict)
async def reject_registration(
    reg_id: str,
    payload: RejectRequest,
    admin: dict = Depends(require_admin),
):
    oid = _parse_oid(reg_id)
    pending_col = get_collection("pending_registrations")
    users_col = get_collection("users")           # ← FIXED: was undefined before

    pending = await pending_col.find_one({"_id": oid})
    if not pending:
        raise HTTPException(status_code=404, detail="Registration not found")

    if pending.get("status") != "pending":
        raise HTTPException(
            status_code=400,
            detail=f"Registration already {pending.get('status')}",
        )

    now = utc_now()
    await pending_col.update_one(
        {"_id": oid},
        {
            "$set": {
                "status": "rejected",
                "rejection_reason": payload.reason,
                "reviewed_at": now,
                "reviewed_by": admin.get("email"),
            }
        },
    )

    logger.info(
        f"[Admin] Rejected registration {pending['email']} "
        f"by {admin.get('email')}"
    )

    # ---- Notify the rejected user (if they have a linked user account) ----
    # Rejected applicants haven't been approved, so most have no user_id.
    # We only notify if a user with this email already exists
    # (e.g., re-registration after a prior approval).
    existing_user = await users_col.find_one(
        {"email": pending["email"], "deleted_at": None},
        {"_id": 1, "name": 1},
    )
    if existing_user:
        try:
            await notification_hooks.notify_registration_rejected(
                user_id=str(existing_user["_id"]),
                faculty_name=existing_user.get("name") or pending.get("name"),
                reason=payload.reason,
            )
        except Exception as e:
            logger.warning(f"[Admin] Reject notification failed: {e}")

    return {
        "message": f"Registration for {pending['email']} rejected.",
        "email": pending["email"],
    }