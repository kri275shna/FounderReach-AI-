"""Outreach CRM API routes."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.outreach import OutreachStatus
from app.models.user import User
from app.schemas.outreach import (
    CreateOutreachRequest,
    OutreachDetailResponse,
    OutreachListResponse,
    OutreachSummaryOut,
    UpdateOutreachRequest,
)
from app.services import outreach_service

router = APIRouter(prefix="/outreach", tags=["Outreach CRM"])


@router.get("", response_model=OutreachListResponse)
def list_outreach(
    q: Optional[str] = Query(default=None, max_length=120),
    status_filter: Optional[OutreachStatus] = Query(default=None, alias="status"),
    due_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OutreachListResponse:
    """List outreach pipeline records with search, status filter, and due follow-ups filter."""
    return outreach_service.list_outreach(
        db=db,
        user=current_user,
        q=q,
        status_filter=status_filter,
        due_only=due_only,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=OutreachSummaryOut, status_code=status.HTTP_201_CREATED)
def create_outreach(
    payload: CreateOutreachRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OutreachSummaryOut:
    """Create a new outreach record for a founder (prevents duplicates per user-founder)."""
    return outreach_service.create_outreach(db=db, user=current_user, payload=payload)


@router.get("/{outreach_id}", response_model=OutreachDetailResponse)
def get_outreach_detail(
    outreach_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OutreachDetailResponse:
    """Get full outreach record, draft history, and chronological activity timeline."""
    return outreach_service.get_outreach_detail(db=db, user=current_user, outreach_id=outreach_id)


@router.patch("/{outreach_id}", response_model=OutreachSummaryOut)
def update_outreach(
    outreach_id: uuid.UUID,
    payload: UpdateOutreachRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> OutreachSummaryOut:
    """Update outreach status, notes, or follow-up date and append activity history."""
    return outreach_service.update_outreach(
        db=db,
        user=current_user,
        outreach_id=outreach_id,
        payload=payload,
    )
