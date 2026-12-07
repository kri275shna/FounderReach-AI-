"""AI Email Studio API routes."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.email import (
    EmailDraftListResponse,
    EmailDraftOut,
    GenerateEmailRequest,
    RegenerateEmailRequest,
    TestSendResponse,
    UpdateEmailDraftRequest,
)
from app.services import email_service

router = APIRouter(prefix="/emails", tags=["Email Studio"])


@router.post("/generate", response_model=EmailDraftOut, status_code=status.HTTP_201_CREATED)
def generate_email(
    payload: GenerateEmailRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailDraftOut:
    """Generate a personalized cold-email draft from approved profile and verified founder facts."""
    return email_service.generate_email_draft(
        db=db,
        user=current_user,
        founder_id=payload.founder_id,
        tone=payload.tone,
    )


@router.get("", response_model=EmailDraftListResponse)
def list_drafts(
    founder_id: Optional[uuid.UUID] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailDraftListResponse:
    """List email drafts owned by the current user."""
    return email_service.list_email_drafts(
        db=db,
        user=current_user,
        founder_id=founder_id,
        page=page,
        page_size=page_size,
    )


@router.get("/{draft_id}", response_model=EmailDraftOut)
def get_draft(
    draft_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailDraftOut:
    """Get a single owned email draft."""
    return email_service.get_email_draft(db=db, user=current_user, draft_id=draft_id)


@router.put("/{draft_id}", response_model=EmailDraftOut)
def update_draft(
    draft_id: uuid.UUID,
    payload: UpdateEmailDraftRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailDraftOut:
    """Edit an existing email draft's subject and body."""
    return email_service.update_email_draft(
        db=db,
        user=current_user,
        draft_id=draft_id,
        payload=payload,
    )


@router.post("/{draft_id}/regenerate", response_model=EmailDraftOut)
def regenerate_draft(
    draft_id: uuid.UUID,
    payload: RegenerateEmailRequest = RegenerateEmailRequest(),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailDraftOut:
    """Regenerate an existing draft while remaining strictly grounded in verified facts."""
    return email_service.regenerate_email_draft(
        db=db,
        user=current_user,
        draft_id=draft_id,
        tone=payload.tone,
    )


@router.post("/{draft_id}/approve", response_model=EmailDraftOut)
def approve_draft(
    draft_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EmailDraftOut:
    """Approve an email draft and sync outreach CRM status."""
    return email_service.approve_email_draft(db=db, user=current_user, draft_id=draft_id)


@router.post("/{draft_id}/test-send", response_model=TestSendResponse)
def test_send_draft(
    draft_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TestSendResponse:
    """Safely send a test email ONLY to the logged-in user's own address."""
    return email_service.send_test_email(db=db, user=current_user, draft_id=draft_id)
