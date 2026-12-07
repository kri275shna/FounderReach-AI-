"""Pydantic schemas for user profiles, skills, projects, and matching weights."""

import uuid
from datetime import datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EducationItem(BaseModel):
    """Structured education entry."""

    institution: str = Field(..., min_length=1, max_length=200)
    degree: str = Field(default="", max_length=150)
    year: str = Field(default="", max_length=40)


class ExperienceItem(BaseModel):
    """Structured work or internship experience entry."""

    company: str = Field(..., min_length=1, max_length=200)
    role: str = Field(..., min_length=1, max_length=150)
    duration: str = Field(default="", max_length=80)
    highlights: List[str] = Field(default_factory=list)


class ProfileSkillInput(BaseModel):
    """Input schema for adding or updating a user skill."""

    name: str = Field(..., min_length=1, max_length=100)
    proficiency: Optional[str] = Field(default=None, max_length=50)


class ProfileSkillOut(BaseModel):
    """Serialized skill record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    normalized_name: str
    proficiency: Optional[str] = None


class ProfileProjectInput(BaseModel):
    """Input schema for a user project."""

    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    tech_stack: List[str] = Field(default_factory=list)
    url: Optional[str] = Field(default=None, max_length=500)


class ProfileProjectOut(BaseModel):
    """Serialized project record."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    description: str
    tech_stack: List[str]
    url: Optional[str] = None


class ProfileUpdateRequest(BaseModel):
    """Full profile save/approval payload."""

    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    headline: Optional[str] = Field(default=None, max_length=255)
    summary: Optional[str] = Field(default=None, max_length=4000)
    education: List[EducationItem] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    interests: List[str] = Field(default_factory=list)
    preferred_roles: List[str] = Field(default_factory=list)
    preferred_industries: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    skills: List[ProfileSkillInput] = Field(default_factory=list)
    projects: List[ProfileProjectInput] = Field(default_factory=list)
    approve: bool = True


class MatchingWeightsUpdateRequest(BaseModel):
    """Configurable matching weights that must total exactly 100."""

    skills: int = Field(..., ge=0, le=100)
    role: int = Field(..., ge=0, le=100)
    industry: int = Field(..., ge=0, le=100)
    location: int = Field(..., ge=0, le=100)
    company: int = Field(..., ge=0, le=100)
    interests: int = Field(..., ge=0, le=100)

    @model_validator(mode="after")
    def validate_sum(self) -> "MatchingWeightsUpdateRequest":
        total = self.skills + self.role + self.industry + self.location + self.company + self.interests
        if total != 100:
            raise ValueError(f"Matching weights must sum to 100 (got {total}).")
        return self


class ProfileResponse(BaseModel):
    """Full user profile representation including skills and projects."""

    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    headline: Optional[str] = None
    summary: Optional[str] = None
    education: List[EducationItem] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    interests: List[str] = Field(default_factory=list)
    preferred_roles: List[str] = Field(default_factory=list)
    preferred_industries: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    matching_weights: Dict[str, int]
    is_approved: bool
    approved_at: Optional[datetime] = None
    skills: List[ProfileSkillOut] = Field(default_factory=list)
    projects: List[ProfileProjectOut] = Field(default_factory=list)
