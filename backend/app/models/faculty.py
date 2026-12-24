"""
Faculty profile model — separate from the auth `users` collection.
This stores research identifiers (Google Scholar, Scopus, WoS author IDs).
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, Field


class FacultyIdentifiers(BaseModel):
    """External platform author IDs used to fetch metrics."""
    google_scholar_id: Optional[str] = None
    scopus_author_id: Optional[str] = None
    wos_author_id: Optional[str] = None


class FacultyBase(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    identifiers: FacultyIdentifiers = Field(default_factory=FacultyIdentifiers)


class FacultyCreate(FacultyBase):
    """Payload for creating/adding a faculty member."""
    pass


class FacultyUpdate(BaseModel):
    """Partial update payload."""
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    identifiers: Optional[FacultyIdentifiers] = None


class FacultyInDB(FacultyBase):
    id: Optional[str] = Field(default=None, alias="_id")
    created_at: datetime
    updated_at: datetime
    deleted_at: Optional[datetime] = None

    model_config = {"populate_by_name": True}


class FacultyPublic(FacultyBase):
    """Safe faculty payload for API responses."""
    id: str
    created_at: datetime
    updated_at: datetime

    model_config = {"populate_by_name": True}