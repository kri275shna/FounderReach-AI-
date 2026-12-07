"""Dashboard analytics API route."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.outreach import DashboardSummaryResponse
from app.services import analytics_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardSummaryResponse:
    """Return live SQL-computed analytics and follow-up reminders for the user."""
    return analytics_service.get_dashboard_summary(db=db, user=current_user)
