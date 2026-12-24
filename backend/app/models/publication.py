"""
Publication model — tracks individual papers with per-author affiliations.

Author affiliations are enriched from 4 sources: crossref, openalex,
scopus, wos. Each field keeps the primary value + per_source raw strings.
"""

from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


PublicationSource = Literal["scopus", "wos", "google_scholar", "orcid"]
AffiliationSource = Literal["crossref", "openalex", "scopus", "wos"]
PaperCategory = Literal["internal", "external", "general"]


class AuthorAffiliation(BaseModel):
    """One affiliation record for one author."""
    name: str                                   # primary (highest-priority source)
    department: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None               # ISO 3166-1 alpha-2
    ror: Optional[str] = None                   # OpenAlex ROR URL
    sources: list[AffiliationSource] = Field(default_factory=list)
    per_source: dict[str, str] = Field(default_factory=dict)


class AuthorWithAffiliation(BaseModel):
    """One author + all their affiliations + internal-faculty match."""
    name: str
    affiliations: list[AuthorAffiliation] = Field(default_factory=list)
    is_internal: bool = False                    # matched a GHRCE author
    matched_faculty_id: Optional[str] = None
    match_confidence: Optional[float] = None


class PublicationInDB(BaseModel):
    id: Optional[str] = Field(default=None, alias="_id")
    faculty_id: str
    faculty_name: str

    sources: list[PublicationSource] = Field(default_factory=list)
    per_source: dict[str, Any] = Field(default_factory=dict)

    title: str
    authors: list[str] = Field(default_factory=list)
    year: Optional[int] = None
    date: Optional[str] = None
    journal: Optional[str] = None
    work_type: Optional[str] = None
    contributors: list[str] = Field(default_factory=list)
    doi: Optional[str] = None
    issn: list[str] = Field(default_factory=list)
    isbn: list[str] = Field(default_factory=list)
    wos_uid: Optional[str] = None
    scopus_eid: Optional[str] = None
    pubmed_id: Optional[str] = None
    source_url: Optional[str] = None

    # --- New: per-author affiliations + category ---
    authors_with_affiliations: list[AuthorWithAffiliation] = Field(default_factory=list)
    category: Optional[PaperCategory] = None
    is_joint: bool = False                       # 2+ authors

    affiliations_fetched_at: Optional[datetime] = None
    affiliations_fetched_sources: dict[str, bool] = Field(default_factory=dict)

    fetched_at: datetime

    model_config = {"populate_by_name": True}