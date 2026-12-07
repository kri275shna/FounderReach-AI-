"""Pydantic schemas for startup discovery, founder profiles, sources, and saving."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.startup import EmailVerificationStatus


class FounderSourceOut(BaseModel):
    """Evidence citation for a founder's identity or contact information."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_type: str
    source_url: str
    evidence_note: str
    verified_at: datetime


class FounderSummaryOut(BaseModel):
    """Compact founder representation embedded in startup lists and founder directories."""

    id: uuid.UUID
    startup_id: uuid.UUID
    startup_name: str
    startup_industry: str
    startup_location: str
    startup_stage: Optional[str] = None
    name: str
    designation: str
    bio: str
    public_profile_url: Optional[str] = None
    public_email: Optional[str] = None
    email_verification_status: EmailVerificationStatus
    last_verified_at: datetime
    match_score: Optional[float] = None
    is_saved: bool = False


class StartupOut(BaseModel):
    """Startup catalog item with founder summaries."""

    id: uuid.UUID
    name: str
    website: str
    website_domain: str
    description: str
    industry: str
    location: str
    product_info: str
    stage: Optional[str] = None
    tech_tags: List[str] = Field(default_factory=list)
    target_roles: List[str] = Field(default_factory=list)
    source_url: str
    verified_at: datetime
    founders: List[FounderSummaryOut] = Field(default_factory=list)


class StartupListResponse(BaseModel):
    """Paginated startup discovery response with dynamic filter facets."""

    items: List[StartupOut]
    total: int
    page: int
    page_size: int
    available_industries: List[str] = Field(default_factory=list)
    available_locations: List[str] = Field(default_factory=list)
    available_stages: List[str] = Field(default_factory=list)


class FounderListResponse(BaseModel):
    """Paginated founder list response."""

    items: List[FounderSummaryOut]
    total: int
    page: int
    page_size: int


class FounderMatchSnapshot(BaseModel):
    """Match score and explanation attached to a founder profile."""

    overall_score: float
    component_scores: Dict[str, float]
    matching_skills: List[str] = Field(default_factory=list)
    matching_projects: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    matching_role: Optional[str] = None
    explanation: str


class FounderDetailResponse(BaseModel):
    """Complete founder profile including company info, verification, sources, and match."""

    id: uuid.UUID
    name: str
    designation: str
    bio: str
    public_profile_url: Optional[str] = None
    public_email: Optional[str] = None
    email_source: Optional[str] = None
    email_verification_status: EmailVerificationStatus
    last_verified_at: datetime
    sources: List[FounderSourceOut] = Field(default_factory=list)
    startup: StartupOut
    match: Optional[FounderMatchSnapshot] = None
    is_saved: bool = False
    outreach_id: Optional[uuid.UUID] = None
    outreach_status: Optional[str] = None


class SaveFounderRequest(BaseModel):
    """Request body to save or unsave a founder."""

    is_saved: bool = True


class SaveFounderResponse(BaseModel):
    """Response confirming founder save state."""

    founder_id: uuid.UUID
    is_saved: bool
    saved_at: Optional[datetime] = None
