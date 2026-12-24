"""
Profile schemas — faculty self-service profile updates.

Faculty can update:
    - LinkedIn URL
    - Academic identifiers (ORCID, Scopus, Google Scholar, WoS)
    - Optional direct URLs for each identifier

Read-only fields:
    - Atlas ID, name, salutation, first/last name, gender, email
    (those come from registration and cannot be changed by the user)
"""

from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class AcademicIdentifiers(BaseModel):
    orcid_id: Optional[str] = None
    scopus_author_id: Optional[str] = None
    google_scholar_id: Optional[str] = None
    wos_author_id: Optional[str] = None

    # Optional direct links
    orcid_url: Optional[str] = None
    scopus_url: Optional[str] = None
    google_scholar_url: Optional[str] = None
    wos_url: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    """
    Fields a faculty can edit on their own profile.

    All fields are optional — only provided fields are updated.
    """
    linkedin_url: Optional[str] = Field(default=None, max_length=300)
    identifiers: Optional[AcademicIdentifiers] = None


class ProfileResponse(BaseModel):
    """
    Full profile payload returned to the logged-in faculty.

    Combines info from:
        - user doc (name, atlas_id, email, salutation, gender, linkedin_url)
        - faculty doc (department, designation, identifiers)
    """
    # From user doc
    user_id: str
    atlas_id: Optional[str] = None
    salutation: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    name: str
    email: EmailStr
    gender: Optional[str] = None
    linkedin_url: Optional[str] = None
    profile_completed: bool = False

    # From faculty doc
    faculty_id: Optional[str] = None
    department: Optional[str] = None
    designation: Optional[str] = None
    identifiers: AcademicIdentifiers = Field(default_factory=AcademicIdentifiers)


__all__ = [
    "AcademicIdentifiers",
    "ProfileUpdateRequest",
    "ProfileResponse",
]