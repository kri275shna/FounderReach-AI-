"""Fact-grounded cold-email generation, validation, editing, and safe self-only test-sending."""

import re
import smtplib
import uuid
from email.message import EmailMessage
from typing import Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.db.base import utc_now
from app.models.outreach import Activity, EmailDraft, Match, Outreach, OutreachStatus
from app.models.startup import Founder, Startup
from app.models.user import User, UserProfile
from app.schemas.email import (
    EmailDraftListResponse,
    EmailDraftOut,
    TestSendResponse,
    UpdateEmailDraftRequest,
)
from app.services.ai_client import generate_json_with_ollama
from app.services.matching_service import score_founder_for_profile


def _serialize_draft(draft: EmailDraft, founder: Founder, startup: Startup) -> EmailDraftOut:
    return EmailDraftOut(
        id=draft.id,
        user_id=draft.user_id,
        founder_id=draft.founder_id,
        founder_name=founder.name,
        founder_designation=founder.designation,
        startup_id=startup.id,
        startup_name=startup.name,
        match_id=draft.match_id,
        subject=draft.subject,
        body=draft.body,
        personalization_explanation=draft.personalization_explanation,
        generation_mode=draft.generation_mode,
        status=draft.status,
        test_sent_at=draft.test_sent_at,
        created_at=draft.created_at,
        updated_at=draft.updated_at,
    )


def _upsert_outreach_and_log(
    db: Session,
    user: User,
    founder_id: uuid.UUID,
    draft_id: uuid.UUID,
    target_status: OutreachStatus,
    action_type: str,
    summary: str,
) -> None:
    """Create or update the canonical outreach record for (user, founder) and append activity."""
    outreach = db.scalar(
        select(Outreach).where((Outreach.user_id == user.id) & (Outreach.founder_id == founder_id))
    )
    now = utc_now()
    if outreach is None:
        outreach = Outreach(
            user_id=user.id,
            founder_id=founder_id,
            latest_draft_id=draft_id,
            status=target_status,
            last_action_at=now,
        )
        db.add(outreach)
        db.flush()
    else:
        outreach.latest_draft_id = draft_id
        # Do not regress post-send CRM stages (Replied / Follow-up / Closed) back to Draft
        if outreach.status in (OutreachStatus.DRAFT, OutreachStatus.APPROVED, OutreachStatus.TEST_SENT):
            outreach.status = target_status
        outreach.last_action_at = now

    db.add(
        Activity(
            user_id=user.id,
            outreach_id=outreach.id,
            founder_id=founder_id,
            action_type=action_type,
            summary=summary,
            metadata_json={"draft_id": str(draft_id), "status": target_status.value},
        )
    )


def _validate_generated_email(subject: str, body: str) -> bool:
    if not subject.strip() or not body.strip():
        return False
    if len(subject.strip()) > 300 or len(body.strip()) < 30 or len(body.strip()) > 2500:
        return False
    # Reject unreplaced template placeholders
    if re.search(r"\[[A-Za-z0-9 _-]{2,}\]|\{\{[A-Za-z0-9 _-]{2,}\}\}", f"{subject}\n{body}"):
        return False
    return True


def _build_grounded_template(
    user: User,
    profile: UserProfile,
    founder: Founder,
    startup: Startup,
    match_data: dict,
    tone: str,
) -> Tuple[str, str, str]:
    first_name = founder.name.split()[0]
    sender_name = user.full_name.strip() or "Candidate"
    role_phrase = match_data.get("matching_role") or (
        profile.preferred_roles[0] if profile.preferred_roles else "software engineering"
    )
    matching_skills = match_data.get("matching_skills") or [s.name for s in profile.skills[:3]]
    matching_projects = match_data.get("matching_projects") or [p.title for p in profile.projects[:2]]

    edu_line = ""
    if profile.education:
        top_edu = profile.education[0]
        degree = top_edu.get("degree", "").strip()
        inst = top_edu.get("institution", "").strip()
        if degree and inst:
            edu_line = f" with an academic background in {degree} from {inst}"
        elif inst:
            edu_line = f" from {inst}"

    skill_phrase = ", ".join(matching_skills[:4]) if matching_skills else "software development"
    startup_detail = startup.product_info.strip() or startup.description.strip()
    startup_detail_short = startup_detail.rstrip(".")
    if len(startup_detail_short) > 160:
        startup_detail_short = startup_detail_short[:157].rsplit(" ", 1)[0] + "..."

    project_sentence = ""
    if matching_projects:
        project_sentence = (
            f"I've built projects including {' and '.join(matching_projects[:2])}, "
            f"focusing on practical implementation with {skill_phrase}."
        )
    elif profile.experience:
        exp = profile.experience[0]
        project_sentence = (
            f"Previously, I worked as {exp.get('role', 'an engineer')} at {exp.get('company', 'my prior team')}, "
            f"working hands-on with {skill_phrase}."
        )
    else:
        project_sentence = f"I've been building hands-on applications using {skill_phrase}."

    if tone == "technical":
        subject = f"{role_phrase} — {skill_phrase.split(',')[0].strip()} builder interested in {startup.name}"
        body = (
            f"Hi {first_name},\n\n"
            f"I've been following {startup.name}'s work on {startup_detail_short}.\n\n"
            f"I'm a builder{edu_line} working primarily with {skill_phrase}. "
            f"{project_sentence}\n\n"
            f"I'd value the chance to contribute as a {role_phrase} and help your team ship reliable systems. "
            f"Would you be open to a brief 15-minute chat?\n\n"
            f"Best regards,\n{sender_name}"
        )
    else:
        subject = f"Exploring {role_phrase} opportunities at {startup.name}"
        body = (
            f"Hi {first_name},\n\n"
            f"I came across {startup.name} and found your work on {startup_detail_short} compelling.\n\n"
            f"I'm {sender_name}{edu_line}, with hands-on experience in {skill_phrase}. "
            f"{project_sentence}\n\n"
            f"I'd love to explore whether there could be an opportunity to contribute to your team at {startup.name}. "
            f"Would you be open to a brief conversation?\n\n"
            f"Best regards,\n{sender_name}"
        )

    explanation = (
        f"Grounded in {startup.name}'s verified product focus ({startup.industry}, {startup.location}), "
        f"matched skills ({skill_phrase})"
        + (f", and project overlap ({', '.join(matching_projects[:2])})." if matching_projects else ".")
    )
    return subject[:300], body, explanation


def _generate_with_ollama(
    user: User,
    profile: UserProfile,
    founder: Founder,
    startup: Startup,
    match_data: dict,
    tone: str,
) -> Optional[Tuple[str, str, str]]:
    context = {
        "candidate_name": user.full_name,
        "headline": profile.headline or "",
        "education": profile.education[:2],
        "experience": profile.experience[:2],
        "skills": [s.name for s in profile.skills[:8]],
        "projects": [{"title": p.title, "description": p.description, "tech_stack": p.tech_stack} for p in profile.projects[:3]],
        "founder_name": founder.name,
        "founder_designation": founder.designation,
        "startup_name": startup.name,
        "startup_industry": startup.industry,
        "startup_location": startup.location,
        "startup_verified_product": startup.product_info or startup.description,
        "matching_skills": match_data.get("matching_skills", []),
        "matching_projects": match_data.get("matching_projects", []),
        "matching_role": match_data.get("matching_role") or "Software Engineer",
        "tone": tone,
    }
    system_prompt = (
        "You write concise, natural, human-sounding cold emails for an Indian startup candidate. "
        "STRICT RULES: Use ONLY facts present in the provided JSON context. "
        "Never invent achievements, personal relationships, metrics, or open roles. "
        "Keep body under 150 words. Do not include bracket placeholders like [Company]. "
        "Return strict JSON with keys: subject, body, personalization_explanation."
    )
    raw = generate_json_with_ollama(
        prompt=f"Write a personalized cold email using ONLY these verified facts:\n{context}",
        system_prompt=system_prompt,
    )
    if not raw:
        return None
    subject = str(raw.get("subject", "")).strip()
    body = str(raw.get("body", "")).strip()
    explanation = str(raw.get("personalization_explanation", "")).strip()
    if not _validate_generated_email(subject, body):
        return None
    return subject[:300], body, explanation or "Personalized with local Ollama using verified profile and startup facts."


def _generate_content(
    db: Session,
    user: User,
    profile: UserProfile,
    founder: Founder,
    tone: str,
) -> Tuple[str, str, str, str, Optional[uuid.UUID]]:
    startup = founder.startup
    match = db.scalar(
        select(Match).where((Match.user_id == user.id) & (Match.founder_id == founder.id))
    )
    if match is not None:
        match_data = {
            "matching_skills": match.matching_skills or [],
            "matching_projects": match.matching_projects or [],
            "matching_role": match.matching_role,
            "explanation": match.explanation,
        }
        match_id = match.id
    else:
        match_data = score_founder_for_profile(
            profile, startup, founder, profile.matching_weights or {}
        )
        match_id = None

    ollama_result = _generate_with_ollama(user, profile, founder, startup, match_data, tone)
    if ollama_result is not None:
        subject, body, explanation = ollama_result
        return subject, body, explanation, "ollama", match_id

    subject, body, explanation = _build_grounded_template(user, profile, founder, startup, match_data, tone)
    return subject, body, explanation, "template_fallback", match_id


def _require_approved_profile(db: Session, user: User) -> UserProfile:
    profile = db.scalar(
        select(UserProfile)
        .options(joinedload(UserProfile.skills), joinedload(UserProfile.projects))
        .where(UserProfile.user_id == user.id)
    )
    if profile is None or not profile.is_approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please review and approve your profile before generating personalized emails.",
        )
    return profile


def _get_owned_draft(db: Session, user: User, draft_id: uuid.UUID) -> Tuple[EmailDraft, Founder]:
    draft = db.get(EmailDraft, draft_id)
    if draft is None or draft.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Email draft not found.")
    founder = db.scalar(
        select(Founder).options(joinedload(Founder.startup)).where(Founder.id == draft.founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")
    return draft, founder


def generate_email_draft(
    db: Session,
    user: User,
    founder_id: uuid.UUID,
    tone: str = "concise",
) -> EmailDraftOut:
    """Generate and persist a grounded email draft and ensure outreach tracking exists."""
    profile = _require_approved_profile(db, user)
    founder = db.scalar(
        select(Founder).options(joinedload(Founder.startup)).where(Founder.id == founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")

    subject, body, explanation, mode, match_id = _generate_content(db, user, profile, founder, tone)
    draft = EmailDraft(
        user_id=user.id,
        founder_id=founder.id,
        match_id=match_id,
        subject=subject,
        body=body,
        personalization_explanation=explanation,
        generation_mode=mode,
        status="draft",
    )
    db.add(draft)
    db.flush()

    _upsert_outreach_and_log(
        db=db,
        user=user,
        founder_id=founder.id,
        draft_id=draft.id,
        target_status=OutreachStatus.DRAFT,
        action_type="draft_generated",
        summary=f"Generated personalized draft ({mode}) for {founder.name} at {founder.startup.name}.",
    )
    db.commit()
    db.refresh(draft)
    return _serialize_draft(draft, founder, founder.startup)


def list_email_drafts(
    db: Session,
    user: User,
    founder_id: Optional[uuid.UUID] = None,
    page: int = 1,
    page_size: int = 20,
) -> EmailDraftListResponse:
    """List email drafts owned by the authenticated user."""
    query = (
        select(EmailDraft, Founder, Startup)
        .join(Founder, EmailDraft.founder_id == Founder.id)
        .join(Startup, Founder.startup_id == Startup.id)
        .where(EmailDraft.user_id == user.id)
        .order_by(EmailDraft.updated_at.desc())
    )
    if founder_id is not None:
        query = query.where(EmailDraft.founder_id == founder_id)

    rows = db.execute(query).all()
    total = len(rows)
    start = (page - 1) * page_size
    items = [_serialize_draft(d, f, s) for d, f, s in rows[start : start + page_size]]
    return EmailDraftListResponse(items=items, total=total, page=page, page_size=page_size)


def get_email_draft(db: Session, user: User, draft_id: uuid.UUID) -> EmailDraftOut:
    """Fetch a single owned draft."""
    draft, founder = _get_owned_draft(db, user, draft_id)
    return _serialize_draft(draft, founder, founder.startup)


def update_email_draft(
    db: Session,
    user: User,
    draft_id: uuid.UUID,
    payload: UpdateEmailDraftRequest,
) -> EmailDraftOut:
    """Manually edit a draft's subject and body."""
    draft, founder = _get_owned_draft(db, user, draft_id)
    draft.subject = payload.subject.strip()
    draft.body = payload.body.strip()
    _upsert_outreach_and_log(
        db=db,
        user=user,
        founder_id=founder.id,
        draft_id=draft.id,
        target_status=OutreachStatus.DRAFT,
        action_type="draft_edited",
        summary=f"Edited email draft for {founder.name}.",
    )
    db.commit()
    db.refresh(draft)
    return _serialize_draft(draft, founder, founder.startup)


def regenerate_email_draft(
    db: Session,
    user: User,
    draft_id: uuid.UUID,
    tone: Optional[str] = None,
) -> EmailDraftOut:
    """Regenerate an existing draft with a fresh grounded variation."""
    profile = _require_approved_profile(db, user)
    draft, founder = _get_owned_draft(db, user, draft_id)
    chosen_tone = tone or ("technical" if "opportunities at" in draft.subject else "concise")
    subject, body, explanation, mode, _ = _generate_content(db, user, profile, founder, chosen_tone)
    draft.subject = subject
    draft.body = body
    draft.personalization_explanation = explanation
    draft.generation_mode = mode
    draft.status = "draft"
    _upsert_outreach_and_log(
        db=db,
        user=user,
        founder_id=founder.id,
        draft_id=draft.id,
        target_status=OutreachStatus.DRAFT,
        action_type="draft_regenerated",
        summary=f"Regenerated draft ({chosen_tone}) for {founder.name}.",
    )
    db.commit()
    db.refresh(draft)
    return _serialize_draft(draft, founder, founder.startup)


def approve_email_draft(db: Session, user: User, draft_id: uuid.UUID) -> EmailDraftOut:
    """Mark an email draft as approved and update outreach tracking."""
    draft, founder = _get_owned_draft(db, user, draft_id)
    draft.status = "approved"
    _upsert_outreach_and_log(
        db=db,
        user=user,
        founder_id=founder.id,
        draft_id=draft.id,
        target_status=OutreachStatus.APPROVED,
        action_type="draft_approved",
        summary=f"Approved email draft for {founder.name} ({founder.startup.name}).",
    )
    db.commit()
    db.refresh(draft)
    return _serialize_draft(draft, founder, founder.startup)


def send_test_email(db: Session, user: User, draft_id: uuid.UUID) -> TestSendResponse:
    """Send a test email strictly to the authenticated user's own email address."""
    draft, founder = _get_owned_draft(db, user, draft_id)
    settings = get_settings()

    # Safety guardrail: test emails are strictly sent ONLY to current_user.email, never to founders.
    recipient = user.email
    delivery_mode = "dry_run_preview"
    message = (
        f"Test email recorded in safe dry-run mode for {recipient} (SMTP_ENABLED=false). "
        "No external email was sent to any founder."
    )

    if settings.SMTP_ENABLED:
        if not settings.SMTP_HOST:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="SMTP is enabled but SMTP_HOST is not configured.",
            )
        msg = EmailMessage()
        msg["Subject"] = f"[FounderReach Test] {draft.subject}"
        msg["From"] = settings.SMTP_FROM_EMAIL
        msg["To"] = recipient
        msg.set_content(
            f"[TEST PREVIEW ONLY — NOT SENT TO FOUNDER {founder.name}]\n\n{draft.body}"
        )
        try:
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
                if settings.SMTP_USE_TLS:
                    smtp.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                smtp.send_message(msg)
            delivery_mode = "smtp"
            message = f"Test email delivered via SMTP to your own address ({recipient})."
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to deliver SMTP test email: {type(exc).__name__}",
            ) from exc

    draft.status = "test_sent"
    draft.test_sent_at = utc_now()
    _upsert_outreach_and_log(
        db=db,
        user=user,
        founder_id=founder.id,
        draft_id=draft.id,
        target_status=OutreachStatus.TEST_SENT,
        action_type="test_email_sent",
        summary=f"Executed self-only test send ({delivery_mode}) to {recipient} for {founder.name}.",
    )
    db.commit()
    db.refresh(draft)

    return TestSendResponse(
        draft=_serialize_draft(draft, founder, founder.startup),
        delivered_to=recipient,
        delivery_mode=delivery_mode,
        message=message,
    )
