"""Startup discovery, founder profile inspection, source display, and bookmarking service."""

import uuid
from typing import Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db.base import utc_now
from app.models.outreach import Match, Outreach
from app.models.startup import EmailVerificationStatus, Founder, Startup
from app.models.user import DEFAULT_MATCHING_WEIGHTS, User, UserProfile
from app.schemas.discovery import (
    FounderDetailResponse,
    FounderListResponse,
    FounderMatchSnapshot,
    FounderSourceOut,
    FounderSummaryOut,
    SaveFounderResponse,
    StartupListResponse,
    StartupOut,
)
from app.services.matching_service import score_founder_for_profile


def _serialize_founder_summary(
    founder: Founder,
    startup: Startup,
    match: Optional[Match],
) -> FounderSummaryOut:
    return FounderSummaryOut(
        id=founder.id,
        startup_id=startup.id,
        startup_name=startup.name,
        startup_industry=startup.industry,
        startup_location=startup.location,
        startup_stage=startup.stage,
        name=founder.name,
        designation=founder.designation,
        bio=founder.bio,
        public_profile_url=founder.public_profile_url,
        public_email=founder.public_email,
        email_verification_status=founder.email_verification_status,
        last_verified_at=founder.last_verified_at,
        match_score=float(match.overall_score) if match else None,
        is_saved=bool(match and match.is_saved),
    )


def _serialize_startup(
    startup: Startup,
    matches_by_founder: Dict[uuid.UUID, Match],
) -> StartupOut:
    return StartupOut(
        id=startup.id,
        name=startup.name,
        website=startup.website,
        website_domain=startup.website_domain,
        description=startup.description,
        industry=startup.industry,
        location=startup.location,
        product_info=startup.product_info,
        stage=startup.stage,
        tech_tags=startup.tech_tags or [],
        target_roles=startup.target_roles or [],
        source_url=startup.source_url,
        verified_at=startup.verified_at,
        founders=[
            _serialize_founder_summary(f, startup, matches_by_founder.get(f.id))
            for f in startup.founders
        ],
    )


def list_startups(
    db: Session,
    user: User,
    q: Optional[str] = None,
    industry: Optional[str] = None,
    location: Optional[str] = None,
    stage: Optional[str] = None,
    page: int = 1,
    page_size: int = 20,
) -> StartupListResponse:
    """List curated Indian startups with search, filtering, facets, and user match scores."""
    all_startups = db.scalars(
        select(Startup).options(joinedload(Startup.founders)).order_by(Startup.name.asc())
    ).unique().all()

    matches_by_founder = {
        m.founder_id: m for m in db.scalars(select(Match).where(Match.user_id == user.id)).all()
    }

    industries = sorted({s.industry for s in all_startups if s.industry})
    locations = sorted({s.location for s in all_startups if s.location})
    stages = sorted({s.stage for s in all_startups if s.stage})

    q_norm = q.strip().lower() if q and q.strip() else None
    ind_norm = industry.strip().lower() if industry and industry.strip() else None
    loc_norm = location.strip().lower() if location and location.strip() else None
    stage_norm = stage.strip().lower() if stage and stage.strip() else None

    filtered: List[StartupOut] = []
    for startup in all_startups:
        if ind_norm and startup.industry.lower() != ind_norm:
            continue
        if loc_norm and startup.location.lower() != loc_norm:
            continue
        if stage_norm and (startup.stage or "").lower() != stage_norm:
            continue
        if q_norm:
            founder_text = " ".join(f"{f.name} {f.designation}" for f in startup.founders)
            haystack = " ".join(
                [
                    startup.name,
                    startup.description,
                    startup.product_info,
                    startup.industry,
                    startup.location,
                    " ".join(startup.tech_tags or []),
                    founder_text,
                ]
            ).lower()
            if q_norm not in haystack:
                continue
        filtered.append(_serialize_startup(startup, matches_by_founder))

    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size
    return StartupListResponse(
        items=filtered[start:end],
        total=total,
        page=page,
        page_size=page_size,
        available_industries=industries,
        available_locations=locations,
        available_stages=stages,
    )


def get_startup_detail(db: Session, user: User, startup_id: uuid.UUID) -> StartupOut:
    """Retrieve a single startup with founders and verification provenance."""
    startup = db.scalar(
        select(Startup).options(joinedload(Startup.founders)).where(Startup.id == startup_id)
    )
    if startup is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Startup not found.")

    matches_by_founder = {
        m.founder_id: m
        for m in db.scalars(
            select(Match).where((Match.user_id == user.id) & (Match.startup_id == startup.id))
        ).all()
    }
    return _serialize_startup(startup, matches_by_founder)


def list_founders(
    db: Session,
    user: User,
    q: Optional[str] = None,
    industry: Optional[str] = None,
    location: Optional[str] = None,
    email_status: Optional[EmailVerificationStatus] = None,
    saved_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> FounderListResponse:
    """List founders with filtering by company attributes, verification status, and saved state."""
    founders = db.scalars(
        select(Founder).options(joinedload(Founder.startup)).order_by(Founder.name.asc())
    ).all()
    matches_by_founder = {
        m.founder_id: m for m in db.scalars(select(Match).where(Match.user_id == user.id)).all()
    }

    q_norm = q.strip().lower() if q and q.strip() else None
    ind_norm = industry.strip().lower() if industry and industry.strip() else None
    loc_norm = location.strip().lower() if location and location.strip() else None

    items: List[FounderSummaryOut] = []
    for founder in founders:
        startup = founder.startup
        match = matches_by_founder.get(founder.id)
        if saved_only and not (match and match.is_saved):
            continue
        if email_status and founder.email_verification_status != email_status:
            continue
        if ind_norm and startup.industry.lower() != ind_norm:
            continue
        if loc_norm and startup.location.lower() != loc_norm:
            continue
        if q_norm:
            haystack = " ".join(
                [founder.name, founder.designation, founder.bio, startup.name, startup.industry, startup.location]
            ).lower()
            if q_norm not in haystack:
                continue
        items.append(_serialize_founder_summary(founder, startup, match))

    # Sort saved or higher-matched founders first when matches exist
    items.sort(key=lambda item: (item.match_score is not None, item.match_score or -1.0), reverse=True)

    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    return FounderListResponse(items=items[start:end], total=total, page=page, page_size=page_size)


def get_founder_detail(db: Session, user: User, founder_id: uuid.UUID) -> FounderDetailResponse:
    """Return full founder profile, company info, verified sources, match score, and outreach status."""
    founder = db.scalar(
        select(Founder)
        .options(
            joinedload(Founder.startup).joinedload(Startup.founders),
            joinedload(Founder.sources),
        )
        .where(Founder.id == founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")

    match = db.scalar(
        select(Match).where((Match.user_id == user.id) & (Match.founder_id == founder.id))
    )
    outreach = db.scalar(
        select(Outreach).where((Outreach.user_id == user.id) & (Outreach.founder_id == founder.id))
    )

    startup_out = _serialize_startup(founder.startup, {founder.id: match} if match else {})
    match_snapshot = None
    if match is not None:
        match_snapshot = FounderMatchSnapshot(
            overall_score=float(match.overall_score),
            component_scores=match.component_scores or {},
            matching_skills=match.matching_skills or [],
            matching_projects=match.matching_projects or [],
            missing_skills=match.missing_skills or [],
            matching_role=match.matching_role,
            explanation=match.explanation,
        )

    return FounderDetailResponse(
        id=founder.id,
        name=founder.name,
        designation=founder.designation,
        bio=founder.bio,
        public_profile_url=founder.public_profile_url,
        public_email=founder.public_email,
        email_source=founder.email_source,
        email_verification_status=founder.email_verification_status,
        last_verified_at=founder.last_verified_at,
        sources=[FounderSourceOut.model_validate(s) for s in founder.sources],
        startup=startup_out,
        match=match_snapshot,
        is_saved=bool(match and match.is_saved),
        outreach_id=outreach.id if outreach else None,
        outreach_status=outreach.status.value if outreach else None,
    )


def set_founder_saved(
    db: Session,
    user: User,
    founder_id: uuid.UUID,
    is_saved: bool,
) -> SaveFounderResponse:
    """Save or unsave a founder for the authenticated user (upserts match record if needed)."""
    founder = db.scalar(
        select(Founder).options(joinedload(Founder.startup)).where(Founder.id == founder_id)
    )
    if founder is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Founder not found.")

    match = db.scalar(
        select(Match).where((Match.user_id == user.id) & (Match.founder_id == founder.id))
    )
    now = utc_now() if is_saved else None

    if match is None:
        profile = db.scalar(
            select(UserProfile)
            .options(joinedload(UserProfile.skills), joinedload(UserProfile.projects))
            .where(UserProfile.user_id == user.id)
        )
        if profile is not None:
            weights = profile.matching_weights or dict(DEFAULT_MATCHING_WEIGHTS)
            scored = score_founder_for_profile(profile, founder.startup, founder, weights)
        else:
            scored = {
                "overall_score": 50.0,
                "component_scores": {},
                "matching_skills": [],
                "matching_projects": [],
                "missing_skills": founder.startup.tech_tags or [],
                "matching_role": None,
                "explanation": f"Saved {founder.name} at {founder.startup.name}.",
            }
        match = Match(
            user_id=user.id,
            startup_id=founder.startup_id,
            founder_id=founder.id,
            overall_score=scored["overall_score"],
            component_scores=scored["component_scores"],
            matching_skills=scored["matching_skills"],
            matching_projects=scored["matching_projects"],
            missing_skills=scored["missing_skills"],
            matching_role=scored["matching_role"],
            explanation=scored["explanation"],
            is_saved=is_saved,
            saved_at=now,
        )
        db.add(match)
    else:
        match.is_saved = is_saved
        match.saved_at = now

    db.commit()
    return SaveFounderResponse(founder_id=founder.id, is_saved=match.is_saved, saved_at=match.saved_at)
