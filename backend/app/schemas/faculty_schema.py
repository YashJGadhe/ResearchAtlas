"""
Pydantic schemas for faculty + metrics endpoints.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

from app.models.faculty import FacultyCreate, FacultyUpdate, FacultyPublic
from app.models.metrics import SourceMetrics


# ---------------- Faculty ----------------
class FacultyCreateRequest(FacultyCreate):
    """Admin-only: add a new faculty member."""
    pass


class FacultyUpdateRequest(FacultyUpdate):
    pass


class FacultyListResponse(BaseModel):
    total: int
    items: list[FacultyPublic]


# ---------------- Fetch ----------------
class FetchRequest(BaseModel):
    """Trigger data fetch for one faculty (or all if faculty_id omitted)."""
    faculty_id: Optional[str] = None
    force: bool = False     # if True, re-fetch even if recently fetched


class FetchResultItem(BaseModel):
    faculty_id: str
    faculty_name: str
    wos: SourceMetrics
    scopus: SourceMetrics
    google_scholar: SourceMetrics
    last_fetched: datetime


class FetchResponse(BaseModel):
    message: str
    results: list[FetchResultItem]


# ---------------- Metrics ----------------
class FacultyMetricsResponse(BaseModel):
    faculty_id: str
    faculty_name: str
    wos: SourceMetrics
    scopus: SourceMetrics
    google_scholar: SourceMetrics
    last_fetched: Optional[datetime] = None
    
# ---------------- Delete / Restore ----------------
class DeleteResponse(BaseModel):
    message: str
    faculty_id: str
    deleted_at: datetime | None = None


class RestoreResponse(BaseModel):
    message: str
    faculty_id: str