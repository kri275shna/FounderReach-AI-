"""Startup catalog discovery API routes."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.discovery import StartupListResponse, StartupOut
from app.services import discovery_service

router = APIRouter(prefix="/startups", tags=["Startups"])


@router.get("", response_model=StartupListResponse)
def list_startups(
    q: Optional[str] = Query(default=None, max_length=120),
    industry: Optional[str] = Query(default=None, max_length=80),
    location: Optional[str] = Query(default=None, max_length=80),
    stage: Optional[str] = Query(default=None, max_length=60),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StartupListResponse:
    """List curated Indian startups with search, filters, facets, and match scores."""
    return discovery_service.list_startups(
        db=db,
        user=current_user,
        q=q,
        industry=industry,
        location=location,
        stage=stage,
        page=page,
        page_size=page_size,
    )


@router.get("/{startup_id}", response_model=StartupOut)
def get_startup(
    startup_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StartupOut:
    """Return full startup details, founders, and provenance."""
    return discovery_service.get_startup_detail(db=db, user=current_user, startup_id=startup_id)
