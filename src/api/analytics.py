"""Analytics API routes for HireFlow.

Provides endpoints for:
- GET /api/analytics/time-to-hire  — average days to hire per job
- GET /api/analytics/pipeline      — funnel conversion rates
- GET /api/analytics/sources       — candidate source distribution
- GET /api/analytics/summary       — all analytics in one call
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.core.auth import get_current_user
from src.core.database import get_db
from src.models.user import User
from src.services.analytics import (
    get_analytics_summary,
    get_candidate_sources,
    get_pipeline_funnel,
    get_time_to_hire,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/time-to-hire")
def time_to_hire(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return average time-to-hire metrics per job for bar chart display."""
    return {"data": get_time_to_hire(db)}


@router.get("/pipeline")
def pipeline(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return pipeline conversion funnel data for funnel chart display."""
    return {"data": get_pipeline_funnel(db)}


@router.get("/sources")
def sources(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return candidate source distribution for pie chart display."""
    return {"data": get_candidate_sources(db)}


@router.get("/summary")
def summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return all analytics data in a single response."""
    return get_analytics_summary(db)
