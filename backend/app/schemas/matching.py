"""Pydantic schemas for explainable startup & founder matching."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from app.models.startup import EmailVerificationStatus


class MatchItemResponse(BaseModel):
    """Explainable ranked startup/founder recommendation item."""

    id: uuid.UUID
    startup_id: uuid.UUID
    startup_name: str
    startup_website: str
    startup_description: str
    startup_industry: str
    startup_location: str
    startup_stage: Optional[str] = None
    startup_tech_tags: List[str] = Field(default_factory=list)
    founder_id: uuid.UUID
    founder_name: str
    founder_designation: str
    founder_public_profile_url: Optional[str] = None
    email_verification_status: EmailVerificationStatus
    overall_score: float
    component_scores: Dict[str, float]
    matching_skills: List[str] = Field(default_factory=list)
    matching_projects: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    matching_role: Optional[str] = None
    industry_compatibility: str
    explanation: str
    is_saved: bool
    saved_at: Optional[datetime] = None


class MatchListResponse(BaseModel):
    """Paginated ranked matches response."""

    items: List[MatchItemResponse]
    total: int
    page: int
    page_size: int


class RecomputeMatchesResponse(BaseModel):
    """Summary returned after recomputing matches for a user."""

    computed_count: int
    weights_used: Dict[str, int]
