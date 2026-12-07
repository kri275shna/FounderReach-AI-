"""Pydantic schemas for structured resume extraction and review."""

from typing import List

from pydantic import BaseModel, Field

from app.schemas.profile import EducationItem, ExperienceItem, ProfileProjectInput


class ExtractedResumeData(BaseModel):
    """Structured resume facts returned for user review before profile saving."""

    full_name: str = ""
    headline: str = ""
    summary: str = ""
    education: List[EducationItem] = Field(default_factory=list)
    experience: List[ExperienceItem] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    projects: List[ProfileProjectInput] = Field(default_factory=list)
    interests: List[str] = Field(default_factory=list)


class ResumeExtractionResponse(BaseModel):
    """Response returned by resume extraction endpoint."""

    extraction_mode: str
    filename: str
    character_count: int
    warnings: List[str] = Field(default_factory=list)
    extracted: ExtractedResumeData
