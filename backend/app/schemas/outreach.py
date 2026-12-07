"""Pydantic schemas for Outreach CRM, Activity timeline, and Dashboard analytics."""

import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.outreach import OutreachStatus
from app.models.startup import EmailVerificationStatus
from app.schemas.email import EmailDraftOut


class ActivityOut(BaseModel):
    """Chronological outreach activity log entry."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    outreach_id: uuid.UUID
    founder_id: uuid.UUID
    action_type: str
    summary: str
    metadata_json: Dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class OutreachSummaryOut(BaseModel):
    """Outreach record returned in CRM pipeline list."""

    id: uuid.UUID
    founder_id: uuid.UUID
    founder_name: str
    founder_designation: str
    founder_email: Optional[str] = None
    email_verification_status: EmailVerificationStatus
    startup_id: uuid.UUID
    startup_name: str
    startup_industry: str
    startup_location: str
    latest_draft_id: Optional[uuid.UUID] = None
    latest_draft_subject: Optional[str] = None
    status: OutreachStatus
    notes: str
    follow_up_date: Optional[date] = None
    last_action_at: datetime
    created_at: datetime
    updated_at: datetime


class OutreachListResponse(BaseModel):
    """Paginated Outreach CRM records."""

    items: List[OutreachSummaryOut]
    total: int
    page: int
    page_size: int


class OutreachDetailResponse(BaseModel):
    """Complete CRM detail view with founder context, drafts history, and activity timeline."""

    outreach: OutreachSummaryOut
    drafts: List[EmailDraftOut] = Field(default_factory=list)
    activities: List[ActivityOut] = Field(default_factory=list)


class CreateOutreachRequest(BaseModel):
    """Create a new outreach record for a founder."""

    founder_id: uuid.UUID
    notes: str = Field(default="", max_length=4000)
    follow_up_date: Optional[date] = None


class UpdateOutreachRequest(BaseModel):
    """Update status, notes, or follow-up date on an outreach record."""

    status: Optional[OutreachStatus] = None
    notes: Optional[str] = Field(default=None, max_length=4000)
    follow_up_date: Optional[date] = None
    clear_follow_up_date: bool = False


class UpcomingFollowUpItem(BaseModel):
    """Upcoming follow-up reminder shown on Dashboard."""

    outreach_id: uuid.UUID
    founder_id: uuid.UUID
    founder_name: str
    startup_name: str
    status: OutreachStatus
    follow_up_date: date


class RecentActivityItem(BaseModel):
    """Recent activity item shown on Dashboard."""

    id: uuid.UUID
    outreach_id: uuid.UUID
    founder_id: uuid.UUID
    founder_name: str
    startup_name: str
    action_type: str
    summary: str
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    """Live SQL-computed metrics for the FounderReach AI Dashboard."""

    total_startups: int
    total_founders: int
    total_matches: int
    recommended_matches: int
    saved_founders: int
    email_drafts: int
    approved_emails: int
    test_emails: int
    replies_recorded: int
    has_approved_profile: bool
    upcoming_follow_ups: List[UpcomingFollowUpItem] = Field(default_factory=list)
    recent_activities: List[RecentActivityItem] = Field(default_factory=list)
