"""
Pending faculty registration model.

When a faculty self-registers, we DON'T create a user immediately.
Instead we store a "pending registration" that requires admin approval.

The admin reviews the pending list, matches each one to an existing
faculty record (or creates a new one), and approves.

On approval:
    - A user account is created from the pending doc
    - Linked to the faculty record via faculty_id
    - The pending doc is marked as approved (kept for audit)

Fields mirror the user model so that conversion is straightforward.
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


from app.models.user import Salutation, Gender


PendingStatus = Literal["pending", "approved", "rejected"]


class PendingRegistrationBase(BaseModel):
    # ---- Personal info from the register form ----
    salutation: Salutation
    first_name: str = Field(..., min_length=1, max_length=80)
    last_name: str = Field(..., min_length=1, max_length=80)
    name: str = Field(..., min_length=2, max_length=150)     # computed full name
    gender: Gender
    email: EmailStr

    # ---- Admin review fields ----
    status: PendingStatus = "pending"
    matched_faculty_id: Optional[str] = None                # admin sets this on approval
    rejection_reason: Optional[str] = None


class PendingRegistrationCreate(PendingRegistrationBase):
    """Payload for a new registration (includes hashed password)."""
    password_hash: str


class PendingRegistrationInDB(PendingRegistrationBase):
    id: Optional[str] = Field(default=None, alias="_id")
    password_hash: str
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None                       # admin email

    model_config = {"populate_by_name": True}


class PendingRegistrationPublic(BaseModel):
    """Safe payload for API responses (no password)."""
    id: str
    salutation: Salutation
    first_name: str
    last_name: str
    name: str
    gender: Gender
    email: EmailStr
    status: PendingStatus
    matched_faculty_id: Optional[str] = None
    created_at: datetime
    reviewed_at: Optional[datetime] = None
    reviewed_by: Optional[str] = None
    rejection_reason: Optional[str] = None

    model_config = {"populate_by_name": True}


class PendingListResponse(BaseModel):
    total: int
    items: list[PendingRegistrationPublic]


class ApproveRequest(BaseModel):
    """Admin approves a pending registration."""
    matched_faculty_id: Optional[str] = None    # required if linking to existing
    create_new_faculty: bool = False            # true if it's a new hire


class RejectRequest(BaseModel):
    reason: Optional[str] = None


__all__ = [
    "PendingStatus",
    "PendingRegistrationBase",
    "PendingRegistrationCreate",
    "PendingRegistrationInDB",
    "PendingRegistrationPublic",
    "PendingListResponse",
    "ApproveRequest",
    "RejectRequest",
]