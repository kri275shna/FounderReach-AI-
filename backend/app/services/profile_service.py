"""User profile, skills, projects, and configurable matching weights service."""

from typing import Dict, List

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import utc_now
from app.models.user import (
    DEFAULT_MATCHING_WEIGHTS,
    ProfileProject,
    ProfileSkill,
    User,
    UserProfile,
)
from app.schemas.profile import (
    MatchingWeightsUpdateRequest,
    ProfileProjectOut,
    ProfileResponse,
    ProfileSkillOut,
    ProfileUpdateRequest,
)

SKILL_ALIASES: Dict[str, str] = {
    "postgres": "postgresql",
    "reactjs": "react",
    "react.js": "react",
    "nextjs": "next.js",
    "nodejs": "node.js",
    "node": "node.js",
    "ts": "typescript",
    "js": "javascript",
    "py": "python",
    "k8s": "kubernetes",
    "cpp": "c++",
    "tailwind": "tailwind css",
    "tailwindcss": "tailwind css",
}


def normalize_skill_name(name: str) -> str:
    """Normalize a skill string for deduplication and matching."""
    cleaned = " ".join(name.strip().lower().split())
    return SKILL_ALIASES.get(cleaned, cleaned)


def _clean_string_list(items: List[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for item in items:
        trimmed = " ".join(item.strip().split())
        key = trimmed.lower()
        if trimmed and key not in seen:
            seen.add(key)
            result.append(trimmed)
    return result


def get_or_create_profile(db: Session, user: User) -> UserProfile:
    """Retrieve the user's profile or create an empty unapproved one."""
    profile = db.scalar(select(UserProfile).where(UserProfile.user_id == user.id))
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return profile


def serialize_profile(user: User, profile: UserProfile) -> ProfileResponse:
    """Convert ORM User + UserProfile into a ProfileResponse schema."""
    weights = profile.matching_weights or dict(DEFAULT_MATCHING_WEIGHTS)
    return ProfileResponse(
        id=profile.id,
        user_id=user.id,
        full_name=user.full_name,
        email=user.email,
        headline=profile.headline,
        summary=profile.summary,
        education=profile.education or [],
        experience=profile.experience or [],
        interests=profile.interests or [],
        preferred_roles=profile.preferred_roles or [],
        preferred_industries=profile.preferred_industries or [],
        preferred_locations=profile.preferred_locations or [],
        matching_weights=weights,
        is_approved=profile.is_approved,
        approved_at=profile.approved_at,
        skills=[ProfileSkillOut.model_validate(s) for s in profile.skills],
        projects=[ProfileProjectOut.model_validate(p) for p in profile.projects],
    )


def update_profile(db: Session, user: User, payload: ProfileUpdateRequest) -> ProfileResponse:
    """Save reviewed user profile fields, deduplicated skills, and projects."""
    profile = get_or_create_profile(db, user)

    if payload.full_name:
        user.full_name = payload.full_name.strip()

    profile.headline = payload.headline.strip() if payload.headline else None
    profile.summary = payload.summary.strip() if payload.summary else None
    profile.education = [item.model_dump() for item in payload.education]
    profile.experience = [item.model_dump() for item in payload.experience]
    profile.interests = _clean_string_list(payload.interests)
    profile.preferred_roles = _clean_string_list(payload.preferred_roles)
    profile.preferred_industries = _clean_string_list(payload.preferred_industries)
    profile.preferred_locations = _clean_string_list(payload.preferred_locations)

    if payload.approve:
        profile.is_approved = True
        profile.approved_at = utc_now()

    # Clear existing skills and projects before inserting deduplicated replacements
    profile.skills.clear()
    profile.projects.clear()
    db.flush()

    seen_skills = set()
    for skill_in in payload.skills:
        display_name = " ".join(skill_in.name.strip().split())
        if not display_name:
            continue
        norm_name = normalize_skill_name(display_name)
        if norm_name in seen_skills:
            continue
        seen_skills.add(norm_name)
        profile.skills.append(
            ProfileSkill(
                name=display_name,
                normalized_name=norm_name,
                proficiency=skill_in.proficiency.strip() if skill_in.proficiency else None,
            )
        )

    for proj_in in payload.projects:
        title = proj_in.title.strip()
        if not title:
            continue
        profile.projects.append(
            ProfileProject(
                title=title,
                description=proj_in.description.strip(),
                tech_stack=_clean_string_list(proj_in.tech_stack),
                url=proj_in.url.strip() if proj_in.url else None,
            )
        )

    db.commit()
    db.refresh(user)
    db.refresh(profile)
    return serialize_profile(user, profile)


def update_matching_weights(
    db: Session,
    user: User,
    payload: MatchingWeightsUpdateRequest,
) -> ProfileResponse:
    """Persist user-configured matching weights totaling 100."""
    profile = get_or_create_profile(db, user)
    profile.matching_weights = payload.model_dump()
    db.commit()
    db.refresh(profile)
    return serialize_profile(user, profile)
