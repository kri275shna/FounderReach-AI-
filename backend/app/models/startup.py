"""Curated Indian startups, founders, and evidence source ORM models."""

import enum
import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

JSONBType = JSON().with_variant(JSONB(), "postgresql")


class EmailVerificationStatus(str, enum.Enum):
    """Explicit 4-tier contact verification classification."""

    PUBLICLY_LISTED = "publicly_listed"
    INDEPENDENTLY_VERIFIED = "independently_verified"
    UNVERIFIED_CANDIDATE = "unverified_candidate"
    UNAVAILABLE = "unavailable"


class Startup(TimestampMixin, Base):
    """Curated Indian startup record with verification provenance."""

    __tablename__ = "startups"
    __table_args__ = (
        Index("ix_startups_industry", "industry"),
        Index("ix_startups_location", "location"),
        Index("ix_startups_stage", "stage"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    website: Mapped[str] = mapped_column(String(500), nullable=False)
    website_domain: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    industry: Mapped[str] = mapped_column(String(120), nullable=False)
    location: Mapped[str] = mapped_column(String(120), nullable=False)
    product_info: Mapped[str] = mapped_column(Text, default="", nullable=False)
    stage: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    tech_tags: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    target_roles: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    founders: Mapped[List["Founder"]] = relationship(
        back_populates="startup",
        cascade="all, delete-orphan",
    )


class Founder(TimestampMixin, Base):
    """Founder belonging to a curated Indian startup."""

    __tablename__ = "founders"
    __table_args__ = (
        UniqueConstraint("startup_id", "normalized_name", name="uq_founder_per_startup"),
        Index("ix_founders_startup_id", "startup_id"),
        Index("ix_founders_email_status", "email_verification_status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    startup_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("startups.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(200), nullable=False)
    designation: Mapped[str] = mapped_column(String(150), nullable=False)
    bio: Mapped[str] = mapped_column(Text, default="", nullable=False)
    public_profile_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    public_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_source: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    email_verification_status: Mapped[EmailVerificationStatus] = mapped_column(
        Enum(
            EmailVerificationStatus,
            name="email_verification_status_enum",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        default=EmailVerificationStatus.UNAVAILABLE,
        nullable=False,
    )
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    startup: Mapped["Startup"] = relationship(back_populates="founders")
    sources: Mapped[List["FounderSource"]] = relationship(
        back_populates="founder",
        cascade="all, delete-orphan",
    )


class FounderSource(TimestampMixin, Base):
    """Verifiable public evidence source for a founder's role and contact info."""

    __tablename__ = "founder_sources"
    __table_args__ = (
        UniqueConstraint("founder_id", "source_url", name="uq_founder_source_url"),
        Index("ix_founder_sources_founder_id", "founder_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    founder_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("founders.id", ondelete="CASCADE"),
        nullable=False,
    )
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), nullable=False)
    evidence_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    founder: Mapped["Founder"] = relationship(back_populates="sources")
