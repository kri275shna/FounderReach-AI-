"""Live SQL-backed analytics service for the FounderReach AI Dashboard."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.outreach import Activity, EmailDraft, Match, Outreach, OutreachStatus
from app.models.startup import Founder, Startup
from app.models.user import User, UserProfile
from app.schemas.outreach import (
    DashboardSummaryResponse,
    RecentActivityItem,
    UpcomingFollowUpItem,
)


def get_dashboard_summary(db: Session, user: User) -> DashboardSummaryResponse:
    """Compute all dashboard metrics directly from real PostgreSQL records."""
    total_startups = db.scalar(select(func.count(Startup.id))) or 0
    total_founders = db.scalar(select(func.count(Founder.id))) or 0

    total_matches = (
        db.scalar(select(func.count(Match.id)).where(Match.user_id == user.id)) or 0
    )
    recommended_matches = (
        db.scalar(
            select(func.count(Match.id)).where(
                (Match.user_id == user.id) & (Match.overall_score >= 60.0)
            )
        )
        or 0
    )
    saved_founders = (
        db.scalar(
            select(func.count(Match.id)).where(
                (Match.user_id == user.id) & (Match.is_saved.is_(True))
            )
        )
        or 0
    )

    email_drafts = (
        db.scalar(select(func.count(EmailDraft.id)).where(EmailDraft.user_id == user.id)) or 0
    )
    approved_emails = (
        db.scalar(
            select(func.count(EmailDraft.id)).where(
                (EmailDraft.user_id == user.id) & (EmailDraft.status == "approved")
            )
        )
        or 0
    )
    test_emails = (
        db.scalar(
            select(func.count(EmailDraft.id)).where(
                (EmailDraft.user_id == user.id) & (EmailDraft.status == "test_sent")
            )
        )
        or 0
    )
    replies_recorded = (
        db.scalar(
            select(func.count(Outreach.id)).where(
                (Outreach.user_id == user.id) & (Outreach.status == OutreachStatus.REPLIED)
            )
        )
        or 0
    )

    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))

    follow_up_rows = db.execute(
        select(Outreach, Founder, Startup)
        .join(Founder, Outreach.founder_id == Founder.id)
        .join(Startup, Founder.startup_id == Startup.id)
        .where(
            (Outreach.user_id == user.id)
            & (Outreach.follow_up_date.is_not(None))
            & (Outreach.status != OutreachStatus.CLOSED)
        )
        .order_by(Outreach.follow_up_date.asc())
        .limit(10)
    ).all()

    upcoming_follow_ups = [
        UpcomingFollowUpItem(
            outreach_id=outreach.id,
            founder_id=founder.id,
            founder_name=founder.name,
            startup_name=startup.name,
            status=outreach.status,
            follow_up_date=outreach.follow_up_date,
        )
        for outreach, founder, startup in follow_up_rows
        if outreach.follow_up_date is not None
    ]

    activity_rows = db.execute(
        select(Activity, Founder, Startup)
        .join(Founder, Activity.founder_id == Founder.id)
        .join(Startup, Founder.startup_id == Startup.id)
        .where(Activity.user_id == user.id)
        .order_by(Activity.created_at.desc())
        .limit(10)
    ).all()

    recent_activities = [
        RecentActivityItem(
            id=act.id,
            outreach_id=act.outreach_id,
            founder_id=founder.id,
            founder_name=founder.name,
            startup_name=startup.name,
            action_type=act.action_type,
            summary=act.summary,
            created_at=act.created_at,
        )
        for act, founder, startup in activity_rows
    ]

    return DashboardSummaryResponse(
        total_startups=total_startups,
        total_founders=total_founders,
        total_matches=total_matches,
        recommended_matches=recommended_matches,
        saved_founders=saved_founders,
        email_drafts=email_drafts,
        approved_emails=approved_emails,
        test_emails=test_emails,
        replies_recorded=replies_recorded,
        has_approved_profile=bool(profile and profile.is_approved),
        upcoming_follow_ups=upcoming_follow_ups,
        recent_activities=recent_activities,
    )
