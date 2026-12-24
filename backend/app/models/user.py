"""
User models — auth accounts for admin and faculty.

Two roles:
    - admin:   full access
    - faculty: self-service profile + own data only

Extended fields (Batch 1 — faculty module):
    - salutation, first_name, last_name, gender
    - atlas_id  : system-generated unique ID (ATL-YYYY-NNNN)
    - faculty_id: link to the faculty record (metrics/papers)
    - profile_completed: whether the faculty has filled their profile
    - linkedin_url: optional
"""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


UserRole = Literal["admin", "faculty"]
Salutation = Literal["Prof.", "Dr.", "Mr.", "Ms.", "Mrs."]
Gender = Literal["male", "female", "other"]


class UserBase(BaseModel):
    # Existing core fields
    name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    role: UserRole = "faculty"

    # New extended fields (faculty module)
    salutation: Optional[Salutation] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[Gender] = None
    atlas_id: Optional[str] = None
    faculty_id: Optional[str] = None
    profile_completed: bool = False
    linkedin_url: Optional[str] = None


class UserCreate(UserBase):
    """Payload for registering a new user."""
    password: str = Field(..., min_length=6, max_length=128)


class UserInDB(UserBase):
    """Full document as stored in MongoDB."""
    id: Optional[str] = Field(default=None, alias="_id")
    password_hash: str
    is_active: bool = True
    must_change_password: bool = False
    is_service_account: bool = False
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class UserPublic(BaseModel):
    """Safe user data to return to client (no password)."""
    id: str
    name: str
    email: EmailStr
    role: UserRole
    is_active: bool
    must_change_password: bool = False
    is_service_account: bool = False

    # Extended fields
    salutation: Optional[Salutation] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    gender: Optional[Gender] = None
    atlas_id: Optional[str] = None
    faculty_id: Optional[str] = None
    profile_completed: bool = False
    linkedin_url: Optional[str] = None

    model_config = {"populate_by_name": True}


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdateRequest(BaseModel):
    """Admin-only fields that can be patched on a user."""
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[UserRole] = None
    is_active: Optional[bool] = None


__all__ = [
    "UserRole",
    "Salutation",
    "Gender",
    "UserBase",
    "UserCreate",
    "UserInDB",
    "UserPublic",
    "UserLogin",
    "UserUpdateRequest",
]