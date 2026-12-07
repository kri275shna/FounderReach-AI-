"""User profile, skills, projects, and matching weights API routes."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.profile import (
    MatchingWeightsUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
)
from app.services import profile_service

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("", response_model=ProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Get the authenticated user's profile, skills, projects, and preferences."""
    profile = profile_service.get_or_create_profile(db, current_user)
    return profile_service.serialize_profile(current_user, profile)


@router.put("", response_model=ProfileResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Update and optionally approve the user's reviewed background profile."""
    return profile_service.update_profile(db, current_user, payload)


@router.patch("/weights", response_model=ProfileResponse)
def update_weights(
    payload: MatchingWeightsUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileResponse:
    """Update configurable matching weights (must total 100)."""
    return profile_service.update_matching_weights(db, current_user, payload)
