"""User, profile, skills, and projects ORM models."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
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

DEFAULT_MATCHING_WEIGHTS: Dict[str, int] = {
    "skills": 35,
    "role": 25,
    "industry": 15,
    "location": 10,
    "company": 10,
    "interests": 5,
}


class User(TimestampMixin, Base):
    """Registered platform user account."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    profile: Mapped[Optional["UserProfile"]] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )


class UserProfile(TimestampMixin, Base):
    """User's reviewed professional background, preferences, and scoring weights."""

    __tablename__ = "user_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    headline: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    education: Mapped[List[Dict[str, Any]]] = mapped_column(JSONBType, default=list, nullable=False)
    experience: Mapped[List[Dict[str, Any]]] = mapped_column(JSONBType, default=list, nullable=False)
    interests: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    preferred_roles: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    preferred_industries: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    preferred_locations: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    matching_weights: Mapped[Dict[str, int]] = mapped_column(
        JSONBType,
        default=lambda: dict(DEFAULT_MATCHING_WEIGHTS),
        nullable=False,
    )
    is_approved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    approved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="profile")
    skills: Mapped[List["ProfileSkill"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileSkill.name",
    )
    projects: Mapped[List["ProfileProject"]] = relationship(
        back_populates="profile",
        cascade="all, delete-orphan",
        order_by="ProfileProject.created_at",
    )


class ProfileSkill(TimestampMixin, Base):
    """Deduplicated skill belonging to a user profile."""

    __tablename__ = "profile_skills"
    __table_args__ = (
        UniqueConstraint("profile_id", "normalized_name", name="uq_profile_skill"),
        Index("ix_profile_skills_profile_id", "profile_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(100), nullable=False)
    proficiency: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    profile: Mapped["UserProfile"] = relationship(back_populates="skills")


class ProfileProject(TimestampMixin, Base):
    """Project built by the user, used for explainable matching and email grounding."""

    __tablename__ = "profile_projects"
    __table_args__ = (Index("ix_profile_projects_profile_id", "profile_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("user_profiles.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    tech_stack: Mapped[List[str]] = mapped_column(JSONBType, default=list, nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    profile: Mapped["UserProfile"] = relationship(back_populates="projects")
