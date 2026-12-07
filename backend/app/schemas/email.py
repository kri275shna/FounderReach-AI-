"""Pydantic schemas for AI Email Studio drafts, edits, approval, and safe test-sending."""

import uuid
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class GenerateEmailRequest(BaseModel):
    """Request to generate a personalized cold-email draft for a founder."""

    founder_id: uuid.UUID
    tone: Literal["concise", "technical"] = "concise"


class RegenerateEmailRequest(BaseModel):
    """Request to regenerate an existing email draft with an optional tone."""

    tone: Optional[Literal["concise", "technical"]] = None


class UpdateEmailDraftRequest(BaseModel):
    """Request to manually edit a draft's subject and body."""

    subject: str = Field(..., min_length=3, max_length=300)
    body: str = Field(..., min_length=15, max_length=5000)


class EmailDraftOut(BaseModel):
    """Serialized cold-email draft."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    founder_id: uuid.UUID
    founder_name: str = ""
    founder_designation: str = ""
    startup_id: Optional[uuid.UUID] = None
    startup_name: str = ""
    match_id: Optional[uuid.UUID] = None
    subject: str
    body: str
    personalization_explanation: str
    generation_mode: str
    status: str
    test_sent_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class EmailDraftListResponse(BaseModel):
    """Paginated list of email drafts."""

    items: List[EmailDraftOut]
    total: int
    page: int
    page_size: int


class TestSendResponse(BaseModel):
    """Result of safe self-only test-send operation."""

    draft: EmailDraftOut
    delivered_to: str
    delivery_mode: Literal["smtp", "dry_run_preview"]
    message: str
