"""Founder discovery, profile detail, and bookmarking API routes."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.startup import EmailVerificationStatus
from app.models.user import User
from app.schemas.discovery import (
    FounderDetailResponse,
    FounderListResponse,
    SaveFounderRequest,
    SaveFounderResponse,
)
from app.services import discovery_service

router = APIRouter(prefix="/founders", tags=["Founders"])


@router.get("", response_model=FounderListResponse)
def list_founders(
    q: Optional[str] = Query(default=None, max_length=120),
    industry: Optional[str] = Query(default=None, max_length=80),
    location: Optional[str] = Query(default=None, max_length=80),
    email_status: Optional[EmailVerificationStatus] = Query(default=None),
    saved_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FounderListResponse:
    """List curated startup founders with filtering and pagination."""
    return discovery_service.list_founders(
        db=db,
        user=current_user,
        q=q,
        industry=industry,
        location=location,
        email_status=email_status,
        saved_only=saved_only,
        page=page,
        page_size=page_size,
    )


@router.get("/{founder_id}", response_model=FounderDetailResponse)
def get_founder_profile(
    founder_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FounderDetailResponse:
    """Return detailed founder profile with sources, verification status, and match rationale."""
    return discovery_service.get_founder_detail(db=db, user=current_user, founder_id=founder_id)


@router.post("/{founder_id}/save", response_model=SaveFounderResponse)
def save_founder(
    founder_id: uuid.UUID,
    payload: SaveFounderRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SaveFounderResponse:
    """Save or unsave a founder in the user's discovery list."""
    return discovery_service.set_founder_saved(
        db=db,
        user=current_user,
        founder_id=founder_id,
        is_saved=payload.is_saved,
    )
