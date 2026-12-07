"""Matching, email drafts, outreach CRM, and activity timeline ORM models."""

import enum
import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, utc_now

JSONBType = JSON().with_variant(JSONB(), "postgresql")


class OutreachStatus(str, enum.Enum):
    """Allowed outreach CRM lifecycle states."""

    DRAFT = "Draft"
    APPROVED = "Approved"
    TEST_SENT = "Test Sent"
    REPLIED = "Replied"
    FOLLOW_UP = "Follow-up"
    CLOSED = "Closed"


class Match(TimestampMixin, Base):
    """Explainable relevance match between a user and a startup/founder."""

    __tablename__ = "matches"
    __table_args__ = (
        UniqueConstraint("user_id", "founder_id", name="uq_match_user_founder"),
        Index("ix_matches_user_score", "user_id", "overall_score"),
        Index("ix_matches_user_saved", "user_id", "is_saved"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    startup_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("startups.id", ondelete="CASCADE"),
        nullable=False,
    )
    founder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    overall_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    component_scores: Mapped[Dict[str, float]] = mapped_column(JSONBType, default=dict, nullable=False)
    matching_skills: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    matching_projects: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    missing_skills: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    matching_role: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    is_saved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    saved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class EmailDraft(TimestampMixin, Base):
    """Personalized cold-email draft authored by a user for a founder."""

    __tablename__ = "email_drafts"
    __table_args__ = (
        Index("ix_email_drafts_user_founder", "user_id", "founder_id"),
        Index("ix_email_drafts_status", "user_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    founder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    match_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("matches.id", ondelete="SET NULL"),
        nullable=True,
    )
    subject: Mapped[str] = mapped_column(String(300), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    personalization_explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    generation_mode: Mapped[str] = mapped_column(String(50), default="template_fallback", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="draft", nullable=False)
    test_sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Outreach(TimestampMixin, Base):
    """Canonical CRM outreach tracking record per (user, founder) pair."""

    __tablename__ = "outreach"
    __table_args__ = (
        UniqueConstraint("user_id", "founder_id", name="uq_outreach_user_founder"),
        Index("ix_outreach_user_status", "user_id", "status"),
        Index("ix_outreach_follow_up", "user_id", "follow_up_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    founder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    latest_draft_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("email_drafts.id", ondelete="SET NULL"),
        nullable=True,
    )
    status: Mapped[OutreachStatus] = mapped_column(
        Enum(
            OutreachStatus,
            name="outreach_status_enum",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=OutreachStatus.DRAFT,
        nullable=False,
    )
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    follow_up_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    last_action_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    activities: Mapped[List["Activity"]] = relationship(
        back_populates="outreach",
        cascade="all, delete-orphan",
        order_by="Activity.created_at.desc()",
    )


class Activity(TimestampMixin, Base):
    """Chronological CRM audit log item."""

    __tablename__ = "activities"
    __table_args__ = (
        Index("ix_activities_outreach_created", "outreach_id", "created_at"),
        Index("ix_activities_user_created", "user_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    outreach_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("outreach.id", ondelete="CASCADE"),
        nullable=False,
    )
    founder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)

    outreach: Mapped["Outreach"] = relationship(back_populates="activities")
