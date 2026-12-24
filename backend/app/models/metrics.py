"""
Aggregated metrics model — matches the columns in the final Excel report.
One document per faculty member. Populated by the aggregator service.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class CitationYear(BaseModel):
    year: int
    citations: int


class SourceMetrics(BaseModel):
    """Metrics from a single source (WoS / Scopus / Google Scholar)."""
    paper_count: int = 0
    citation_count: int = 0
    h_index: int = 0
    i_index: Optional[int] = None       # Google Scholar only
    profile_link: Optional[str] = None
    citation_graph: Optional[list[CitationYear]] = None   # GS only
    status: str = "success"             # success | failed | partial
    error: Optional[str] = None


class FacultyMetricsBase(BaseModel):
    faculty_id: str
    faculty_name: str

    wos: SourceMetrics = Field(default_factory=SourceMetrics)
    scopus: SourceMetrics = Field(default_factory=SourceMetrics)
    google_scholar: SourceMetrics = Field(default_factory=SourceMetrics)

    last_fetched: Optional[datetime] = None


class FacultyMetricsInDB(FacultyMetricsBase):
    id: Optional[str] = Field(default=None, alias="_id")

    model_config = {"populate_by_name": True}


class FacultyMetricsPublic(FacultyMetricsBase):
    id: str

    model_config = {"populate_by_name": True}