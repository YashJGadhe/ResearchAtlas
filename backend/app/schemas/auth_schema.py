"""
Pydantic schemas for auth + user + pending-registration endpoints.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserPublic, UserRole, Salutation, Gender
from app.models.pending_registration import (
    PendingRegistrationPublic,
    ApproveRequest,
    RejectRequest,
)


# ======================================================================
# Auth
# ======================================================================
class RegisterRequest(BaseModel):
    """Faculty self-registration — creates a PENDING registration."""
    salutation: Salutation
    first_name: str = Field(..., min_length=1, max_length=80)
    last_name: str = Field(..., min_length=1, max_length=80)
    gender: Gender
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class RegisterResponse(BaseModel):
    """Returned after a successful pending registration."""
    message: str
    email: EmailStr
    status: str = "pending"
    note: str = (
        "Your registration is awaiting admin approval. "
        "You will be able to log in once approved."
    )


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserPublic


class MeResponse(BaseModel):
    user: UserPublic


class MeResponseWithFlag(BaseModel):
    user: UserPublic
    must_change_password: bool = False


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


# ======================================================================
# Users — admin management
# ======================================================================
class UserListItem(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    must_change_password: bool = False
    is_service_account: bool = False
    atlas_id: Optional[str] = None
    faculty_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None

    model_config = {"populate_by_name": True}


class UserListResponse(BaseModel):
    total: int
    items: list[UserListItem]


class UserMessageResponse(BaseModel):
    message: str
    user_id: str


class ResetPasswordResponse(BaseModel):
    message: str
    user_id: str
    email: EmailStr
    temporary_password: str


class CreateServiceAdminResponse(BaseModel):
    message: str
    created: bool
    email: EmailStr
    temporary_password: Optional[str] = None
    note: Optional[str] = None


# ======================================================================
# Pending registrations — re-export for convenience
# ======================================================================
PendingRegistrationResponse = PendingRegistrationPublic
__all__ = [
    # Auth
    "RegisterRequest",
    "RegisterResponse",
    "LoginRequest",
    "TokenResponse",
    "MeResponse",
    "MeResponseWithFlag",
    "ChangePasswordRequest",
    # Users
    "UserListItem",
    "UserListResponse",
    "UserMessageResponse",
    "ResetPasswordResponse",
    "CreateServiceAdminResponse",
    # Pending
    "PendingRegistrationPublic",
    "ApproveRequest",
    "RejectRequest",
]