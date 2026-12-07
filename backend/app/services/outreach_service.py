"""Outreach CRM pipeline, duplicate prevention, notes, follow-ups, and activity timeline."""

import uuid
from datetime import date
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.base import utc_now
from app.models.outreach import Activity, EmailDraft, Outreach, OutreachStatus
from app.models.startup import Founder, Startup
from app.models.user import User
from app.schemas.email import EmailDraftOut
from app.schemas.outreach import (
    ActivityOut,
    CreateOutreachRequest,
    OutreachDetailResponse,
    OutreachListResponse,
    OutreachSummaryOut,
    UpdateOutreachRequest,
)


def _serialize_outreach(
    outreach: Outreach,
    founder: Founder,
    startup: Startup,
    latest_draft: Optional[EmailDraft],
) -> OutreachSummaryOut:
    return OutreachSummaryOut(
        id=outreach.id,
        founder_id=founder.id,
        founder_name=founder.name,
        founder_designation=founder.designation,
        founder_email=founder.public_email,
        email_verification_status=founder.email_verification_status,
        startup_id=startup.id,
        startup_name=startup.name,
        startup_industry=startup.industry,
        startup_location=startup.location,
        latest_draft_id=outreach.latest_draft_id,
        latest_draft_subject=latest_draft.subject if latest_draft else None,
        status=outreach.status,
        notes=outreach.notes,
        follow_up_date=outreach.follow_up_date,
        last_action_at=outreach.last_action_at,
        created_at=outreach.created_at,
        updated_at=outreach.updated_at,
    )


def list_outreach(
    db: Session,
    user: User,
    q: Optional[str] = None,
    status_filter: Optional[OutreachStatus] = None,
    due_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> OutreachListResponse:
    """List owned outreach records with search, status filtering, and follow-up due filtering."""
    rows = db.execute(
        select(Outreach, Founder, Startup, EmailDraft)
        .join(Founder, Outreach.founder_id == Founder.id)
        .join(Startup, Founder.startup_id == Startup.id)
        .outerjoin(EmailDraft, Outreach.latest_draft_id == EmailDraft.id)
        .where(Outreach.user_id == user.id)
        .order_by(Outreach.last_action_at.desc())
    ).all()

    q_norm = q.strip().lower() if q and q.strip() else None
    today = date.today()

    items: List[OutreachSummaryOut] = []
    for outreach, founder, startup, draft in rows:
        if status_filter and outreach.status != status_filter:
            continue
        if due_only:
            if outreach.follow_up_date is None or outreach.follow_up_date > today or outreach.status == OutreachStatus.CLOSED:
                continue
        if q_norm:
            haystack = " ".join(
                [
                    founder.name,
                    founder.designation,
                    startup.name,
                    startup.industry,
                    outreach.notes,
                    draft.subject if draft else "",
                ]
            ).lower()
            if q_norm not in haystack:
                continue
        items.append(_serialize_outreach(outreach, founder, startup, draft))

    total = len(items)
    start = (page - 1) * page_size
    return OutreachListResponse(
        items=items[start : start + page_size],
        total=total,
        page=page,
        page_size=page_size,
    )


def create_outreach(
    db: Session,
    user: User,
    payload: CreateOutreachRequest,
) -> OutreachSummaryOut:
    """Create a canonical outreach record for a founder, rejecting duplicates with 409."""
    founder = db.scalar(
        select(Founder).options(joinedload(Founder.startup)).where(Founder.id == payload.founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")

    existing = db.scalar(
        select(Outreach).where(
            (Outreach.user_id == user.id) & (Outreach.founder_id == payload.founder_id)
        )
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An outreach record already exists for this founder.",
        )

    now = utc_now()
    outreach = Outreach(
        user_id=user.id,
        founder_id=founder.id,
        status=OutreachStatus.DRAFT,
        notes=payload.notes.strip(),
        follow_up_date=payload.follow_up_date,
        last_action_at=now,
    )
    db.add(outreach)
    db.flush()

    db.add(
        Activity(
            user_id=user.id,
            outreach_id=outreach.id,
            founder_id=founder.id,
            action_type="outreach_created",
            summary=f"Started outreach tracking for {founder.name} ({founder.startup.name}).",
            metadata_json={"status": OutreachStatus.DRAFT.value},
        )
    )
    db.commit()
    db.refresh(outreach)
    return _serialize_outreach(outreach, founder, founder.startup, None)


def get_outreach_detail(
    db: Session,
    user: User,
    outreach_id: uuid.UUID,
) -> OutreachDetailResponse:
    """Return outreach record with full email draft history and activity timeline."""
    outreach = db.get(Outreach, outreach_id)
    if outreach is None or outreach.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outreach record not found.")

    founder = db.scalar(
        select(Founder).options(joinedload(Founder.startup)).where(Founder.id == outreach.founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")

    drafts = db.scalars(
        select(EmailDraft)
        .where((EmailDraft.user_id == user.id) & (EmailDraft.founder_id == founder.id))
        .order_by(EmailDraft.updated_at.desc())
    ).all()
    latest_draft = next((d for d in drafts if d.id == outreach.latest_draft_id), drafts[0] if drafts else None)

    activities = db.scalars(
        select(Activity)
        .where(Activity.outreach_id == outreach.id)
        .order_by(Activity.created_at.desc())
    ).all()

    return OutreachDetailResponse(
        outreach=_serialize_outreach(outreach, founder, founder.startup, latest_draft),
        drafts=[
            EmailDraftOut(
                id=d.id,
                user_id=d.user_id,
                founder_id=d.founder_id,
                founder_name=founder.name,
                founder_designation=founder.designation,
                startup_id=founder.startup.id,
                startup_name=founder.startup.name,
                match_id=d.match_id,
                subject=d.subject,
                body=d.body,
                personalization_explanation=d.personalization_explanation,
                generation_mode=d.generation_mode,
                status=d.status,
                test_sent_at=d.test_sent_at,
                created_at=d.created_at,
                updated_at=d.updated_at,
            )
            for d in drafts
        ],
        activities=[ActivityOut.model_validate(a) for a in activities],
    )


def update_outreach(
    db: Session,
    user: User,
    outreach_id: uuid.UUID,
    payload: UpdateOutreachRequest,
) -> OutreachSummaryOut:
    """Update outreach status, notes, or follow-up date and record granular activity items."""
    outreach = db.get(Outreach, outreach_id)
    if outreach is None or outreach.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outreach record not found.")

    founder = db.scalar(
        select(Founder).options(joinedload(Founder.startup)).where(Founder.id == outreach.founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")

    now = utc_now()
    changes: List[tuple[str, str, dict]] = []

    if payload.status is not None and payload.status != outreach.status:
        old_status = outreach.status.value
        outreach.status = payload.status
        changes.append(
            (
                "status_updated",
                f"Updated outreach status for {founder.name}: {old_status} -> {payload.status.value}.",
                {"from": old_status, "to": payload.status.value},
            )
        )

    if payload.notes is not None and payload.notes.strip() != outreach.notes:
        outreach.notes = payload.notes.strip()
        changes.append(("notes_updated", f"Updated contact notes for {founder.name}.", {}))

    if payload.clear_follow_up_date and outreach.follow_up_date is not None:
        outreach.follow_up_date = None
        changes.append(("follow_up_cleared", f"Cleared follow-up date for {founder.name}.", {}))
    elif payload.follow_up_date is not None and payload.follow_up_date != outreach.follow_up_date:
        outreach.follow_up_date = payload.follow_up_date
        changes.append(
            (
                "follow_up_scheduled",
                f"Scheduled follow-up for {founder.name} on {payload.follow_up_date.isoformat()}.",
                {"follow_up_date": payload.follow_up_date.isoformat()},
            )
        )

    if changes:
        outreach.last_action_at = now
        for action_type, summary, meta in changes:
            db.add(
                Activity(
                    user_id=user.id,
                    outreach_id=outreach.id,
                    founder_id=founder.id,
                    action_type=action_type,
                    summary=summary,
                    metadata_json=meta,
                )
            )

    db.commit()
    db.refresh(outreach)
    latest_draft = db.get(EmailDraft, outreach.latest_draft_id) if outreach.latest_draft_id else None
    return _serialize_outreach(outreach, founder, founder.startup, latest_draft)
