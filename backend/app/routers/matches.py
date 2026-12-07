"""Explainable matching engine API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.matching import MatchListResponse, RecomputeMatchesResponse
from app.services import matching_service

router = APIRouter(prefix="/matches", tags=["Matching"])


@router.post("/recompute", response_model=RecomputeMatchesResponse)
def recompute_matches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecomputeMatchesResponse:
    """Compute and persist weighted, explainable startup/founder matches."""
    return matching_service.recompute_matches_for_user(db, current_user)


@router.get("", response_model=MatchListResponse)
def list_matches(
    q: Optional[str] = Query(default=None, max_length=120),
    industry: Optional[str] = Query(default=None, max_length=80),
    location: Optional[str] = Query(default=None, max_length=80),
    stage: Optional[str] = Query(default=None, max_length=60),
    min_score: Optional[float] = Query(default=None, ge=0, le=100),
    saved_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MatchListResponse:
    """List ranked startup/founder matches with search, filters, and pagination."""
    return matching_service.list_user_matches(
        db=db,
        user=current_user,
        q=q,
        industry=industry,
        location=location,
        stage=stage,
        min_score=min_score,
        saved_only=saved_only,
        page=page,
        page_size=page_size,
    )
