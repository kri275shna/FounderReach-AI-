"""Deterministic weighted matching and explanation service."""

from typing import Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.outreach import Match
from app.models.startup import Founder, Startup
from app.models.user import DEFAULT_MATCHING_WEIGHTS, User, UserProfile
from app.schemas.matching import MatchItemResponse, MatchListResponse, RecomputeMatchesResponse
from app.services.profile_service import normalize_skill_name

NEUTRAL_PREFERENCE_SCORE = 50.0


def _tokenize(text: str) -> set[str]:
    return {tok for tok in "".join(ch.lower() if ch.isalnum() else " " for ch in text).split() if len(tok) > 2}


def _score_skills(
    user_skill_norms: set[str],
    user_project_stacks: set[str],
    startup_tags: List[str],
) -> Tuple[float, List[str], List[str]]:
    if not startup_tags:
        return NEUTRAL_PREFERENCE_SCORE, [], []

    candidate_skills = user_skill_norms | user_project_stacks
    matching: List[str] = []
    missing: List[str] = []

    for tag in startup_tags:
        norm_tag = normalize_skill_name(tag)
        if norm_tag in candidate_skills:
            matching.append(tag)
        else:
            missing.append(tag)

    if not candidate_skills:
        return 0.0, [], missing

    ratio = len(matching) / len(startup_tags)
    # Scale cleanly while rewarding strong core stack coverage (3+ overlapping tags reaches 100)
    coverage_bonus = min(1.0, len(matching) / min(3, len(startup_tags)))
    score = round(((ratio * 0.6) + (coverage_bonus * 0.4)) * 100.0, 2)
    return min(100.0, score), matching, missing


def _score_role(preferred_roles: List[str], target_roles: List[str]) -> Tuple[float, Optional[str]]:
    default_role = target_roles[0] if target_roles else None
    if not preferred_roles:
        return NEUTRAL_PREFERENCE_SCORE, default_role
    if not target_roles:
        return NEUTRAL_PREFERENCE_SCORE, preferred_roles[0]

    best_score = 0.0
    best_role = default_role
    for pref in preferred_roles:
        pref_tokens = _tokenize(pref)
        for target in target_roles:
            target_tokens = _tokenize(target)
            if pref.strip().lower() == target.strip().lower():
                return 100.0, target
            overlap = pref_tokens & target_tokens
            if overlap:
                union = pref_tokens | target_tokens
                sim = (len(overlap) / len(union)) * 100.0
                if sim > best_score:
                    best_score = max(sim, 75.0 if "engineer" in overlap or "developer" in overlap else sim)
                    best_role = target
    return round(best_score, 2), best_role


def _score_industry(preferred_industries: List[str], startup_industry: str) -> Tuple[float, str]:
    if not preferred_industries:
        return NEUTRAL_PREFERENCE_SCORE, f"Neutral ({startup_industry}; no industry preference set)"

    startup_norm = startup_industry.strip().lower()
    for pref in preferred_industries:
        pref_norm = pref.strip().lower()
        if pref_norm == startup_norm:
            return 100.0, f"Direct match ({startup_industry})"
        if pref_norm in startup_norm or startup_norm in pref_norm:
            return 85.0, f"Related match ({startup_industry})"

    # Soft adjacent domain affinity (e.g., AI <-> DevTools <-> SaaS)
    tech_adjacent = {"ai", "devtools", "saas", "fintech"}
    if startup_norm in tech_adjacent and any(p.strip().lower() in tech_adjacent for p in preferred_industries):
        return 45.0, f"Adjacent domain ({startup_industry})"

    return 15.0, f"Outside preferred industries ({startup_industry})"


def _score_location(preferred_locations: List[str], startup_location: str) -> float:
    if not preferred_locations:
        return NEUTRAL_PREFERENCE_SCORE

    loc_norm = startup_location.strip().lower()
    prefs_norm = [p.strip().lower() for p in preferred_locations]
    if loc_norm in prefs_norm:
        return 100.0
    if "remote" in prefs_norm or "india" in prefs_norm:
        return 75.0
    if any(p in loc_norm or loc_norm in p for p in prefs_norm):
        return 85.0
    return 20.0


def _score_company_compatibility(
    profile: UserProfile,
    startup: Startup,
    user_skill_norms: set[str],
) -> Tuple[float, List[str]]:
    startup_context_tokens = _tokenize(
        f"{startup.description} {startup.product_info} {startup.industry} {' '.join(startup.tech_tags or [])}"
    )
    matching_projects: List[str] = []

    for proj in profile.projects:
        proj_stacks = {normalize_skill_name(t) for t in (proj.tech_stack or [])}
        startup_tag_norms = {normalize_skill_name(t) for t in (startup.tech_tags or [])}
        proj_tokens = _tokenize(f"{proj.title} {proj.description}")
        if (proj_stacks & startup_tag_norms) or len(proj_tokens & startup_context_tokens) >= 2:
            matching_projects.append(proj.title)

    score = 40.0
    if matching_projects:
        score += min(45.0, len(matching_projects) * 25.0)
    if profile.experience:
        score += 15.0
    elif user_skill_norms:
        score += 10.0

    # Early-stage/mid-stage builder fit when projects match
    if startup.stage in ("Seed", "Series A", "Bootstrapped") and matching_projects:
        score += 10.0

    return min(100.0, round(score, 2)), matching_projects


def _score_interests(interests: List[str], startup: Startup, founder: Founder) -> float:
    if not interests:
        return NEUTRAL_PREFERENCE_SCORE

    haystack = f"{startup.industry} {startup.description} {startup.product_info} {founder.bio}".lower()
    haystack_tokens = _tokenize(haystack)
    hits = 0
    for interest in interests:
        low = interest.strip().lower()
        if not low:
            continue
        if low in haystack or (_tokenize(low) & haystack_tokens):
            hits += 1
    if hits == 0:
        return 20.0
    return min(100.0, round((hits / len(interests)) * 100.0, 2))


def _build_explanation(
    startup: Startup,
    matching_skills: List[str],
    matching_projects: List[str],
    missing_skills: List[str],
    matching_role: Optional[str],
    industry_compat: str,
    profile: UserProfile,
) -> str:
    parts: List[str] = []
    if matching_skills:
        parts.append(
            f"{startup.name}'s stack aligns with your {', '.join(matching_skills[:4])} experience"
        )
    else:
        parts.append(f"{startup.name} operates in {startup.industry} ({startup.location})")

    if matching_projects:
        parts.append(f"with relevant project overlap from {', '.join(matching_projects[:2])}")

    if matching_role:
        parts.append(f"for {matching_role} opportunities")

    sentence = " ".join(parts).strip() + "."

    notes: List[str] = []
    if industry_compat.startswith("Direct match"):
        notes.append(f"Industry matches your {startup.industry} preference.")
    elif not profile.preferred_industries or not profile.preferred_roles or not profile.preferred_locations:
        notes.append("Unspecified preferences were scored neutrally (50/100).")

    if missing_skills:
        notes.append(f"Skills to highlight/bridge: {', '.join(missing_skills[:3])}.")

    return f"{sentence} {' '.join(notes)}".strip()


def score_founder_for_profile(
    profile: UserProfile,
    startup: Startup,
    founder: Founder,
    weights: Dict[str, int],
) -> dict:
    """Compute a deterministic weighted match score and full explanation payload."""
    user_skill_norms = {s.normalized_name for s in profile.skills}
    user_project_stacks = {
        normalize_skill_name(tag)
        for proj in profile.projects
        for tag in (proj.tech_stack or [])
    }

    skills_score, matching_skills, missing_skills = _score_skills(
        user_skill_norms, user_project_stacks, startup.tech_tags or []
    )
    role_score, matching_role = _score_role(profile.preferred_roles or [], startup.target_roles or [])
    industry_score, industry_compat = _score_industry(profile.preferred_industries or [], startup.industry)
    location_score = _score_location(profile.preferred_locations or [], startup.location)
    company_score, matching_projects = _score_company_compatibility(profile, startup, user_skill_norms)
    interests_score = _score_interests(profile.interests or [], startup, founder)

    component_scores = {
        "skills": skills_score,
        "role": role_score,
        "industry": industry_score,
        "location": location_score,
        "company": company_score,
        "interests": interests_score,
    }

    overall = (
        skills_score * (weights["skills"] / 100.0)
        + role_score * (weights["role"] / 100.0)
        + industry_score * (weights["industry"] / 100.0)
        + location_score * (weights["location"] / 100.0)
        + company_score * (weights["company"] / 100.0)
        + interests_score * (weights["interests"] / 100.0)
    )

    explanation = _build_explanation(
        startup=startup,
        matching_skills=matching_skills,
        matching_projects=matching_projects,
        missing_skills=missing_skills,
        matching_role=matching_role,
        industry_compat=industry_compat,
        profile=profile,
    )

    return {
        "overall_score": round(max(0.0, min(100.0, overall)), 2),
        "component_scores": component_scores,
        "matching_skills": matching_skills,
        "matching_projects": matching_projects,
        "missing_skills": missing_skills,
        "matching_role": matching_role,
        "industry_compatibility": industry_compat,
        "explanation": explanation,
    }


def recompute_matches_for_user(db: Session, user: User) -> RecomputeMatchesResponse:
    """Recompute and persist ranked explainable matches for a user's approved profile."""
    profile = db.scalar(
        select(UserProfile)
        .options(joinedload(UserProfile.skills), joinedload(UserProfile.projects))
        .where(UserProfile.user_id == user.id)
    )
    if profile is None or not profile.is_approved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please review and approve your profile before generating startup matches.",
        )

    weights = profile.matching_weights or dict(DEFAULT_MATCHING_WEIGHTS)
    founders = db.scalars(select(Founder).options(joinedload(Founder.startup))).all()
    existing_by_founder = {
        m.founder_id: m for m in db.scalars(select(Match).where(Match.user_id == user.id)).all()
    }

    for founder in founders:
        result = score_founder_for_profile(profile, founder.startup, founder, weights)
        match = existing_by_founder.get(founder.id)
        if match is None:
            match = Match(
                user_id=user.id,
                startup_id=founder.startup_id,
                founder_id=founder.id,
                overall_score=result["overall_score"],
                component_scores=result["component_scores"],
                matching_skills=result["matching_skills"],
                matching_projects=result["matching_projects"],
                missing_skills=result["missing_skills"],
                matching_role=result["matching_role"],
                explanation=result["explanation"],
            )
            db.add(match)
        else:
            match.overall_score = result["overall_score"]
            match.component_scores = result["component_scores"]
            match.matching_skills = result["matching_skills"]
            match.matching_projects = result["matching_projects"]
            match.missing_skills = result["missing_skills"]
            match.matching_role = result["matching_role"]
            match.explanation = result["explanation"]

    db.commit()
    return RecomputeMatchesResponse(computed_count=len(founders), weights_used=weights)


def list_user_matches(
    db: Session,
    user: User,
    q: Optional[str] = None,
    industry: Optional[str] = None,
    location: Optional[str] = None,
    stage: Optional[str] = None,
    min_score: Optional[float] = None,
    saved_only: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> MatchListResponse:
    """Query, filter, and paginate ranked matches belonging to the current user."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    preferred_industries = (profile.preferred_industries or []) if profile else []

    rows = db.execute(
        select(Match, Startup, Founder)
        .join(Startup, Match.startup_id == Startup.id)
        .join(Founder, Match.founder_id == Founder.id)
        .where(Match.user_id == user.id)
        .order_by(Match.overall_score.desc(), Startup.name.asc(), Founder.name.asc())
    ).all()

    q_norm = q.strip().lower() if q and q.strip() else None
    ind_norm = industry.strip().lower() if industry and industry.strip() else None
    loc_norm = location.strip().lower() if location and location.strip() else None
    stage_norm = stage.strip().lower() if stage and stage.strip() else None

    filtered: List[MatchItemResponse] = []
    for match, startup, founder in rows:
        if saved_only and not match.is_saved:
            continue
        if min_score is not None and float(match.overall_score) < min_score:
            continue
        if ind_norm and startup.industry.lower() != ind_norm:
            continue
        if loc_norm and startup.location.lower() != loc_norm:
            continue
        if stage_norm and (startup.stage or "").lower() != stage_norm:
            continue
        if q_norm:
            haystack = " ".join(
                [
                    startup.name,
                    startup.description,
                    startup.product_info,
                    startup.industry,
                    startup.location,
                    founder.name,
                    founder.designation,
                    " ".join(startup.tech_tags or []),
                ]
            ).lower()
            if q_norm not in haystack:
                continue

        _, industry_compat = _score_industry(preferred_industries, startup.industry)
        filtered.append(
            MatchItemResponse(
                id=match.id,
                startup_id=startup.id,
                startup_name=startup.name,
                startup_website=startup.website,
                startup_description=startup.description,
                startup_industry=startup.industry,
                startup_location=startup.location,
                startup_stage=startup.stage,
                startup_tech_tags=startup.tech_tags or [],
                founder_id=founder.id,
                founder_name=founder.name,
                founder_designation=founder.designation,
                founder_public_profile_url=founder.public_profile_url,
                email_verification_status=founder.email_verification_status,
                overall_score=float(match.overall_score),
                component_scores=match.component_scores or {},
                matching_skills=match.matching_skills or [],
                matching_projects=match.matching_projects or [],
                missing_skills=match.missing_skills or [],
                matching_role=match.matching_role,
                industry_compatibility=industry_compat,
                explanation=match.explanation,
                is_saved=match.is_saved,
                saved_at=match.saved_at,
            )
        )

    total = len(filtered)
    start = (page - 1) * page_size
    end = start + page_size
    return MatchListResponse(
        items=filtered[start:end],
        total=total,
        page=page,
        page_size=page_size,
    )
