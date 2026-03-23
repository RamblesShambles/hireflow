"""Dashboard API endpoints — summary cards, activity feed, funnel data."""

from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, case
from sqlalchemy.orm import Session

from src.core.auth import get_current_user
from src.core.database import get_db
from src.models.user import User
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application
from src.models.interview import Interview

router = APIRouter(tags=["dashboard"])

PIPELINE_STAGES = [
    "applied",
    "screening",
    "phone_screen",
    "interview",
    "technical",
    "offer",
    "hired",
    "rejected",
]


@router.get("/dashboard/summary")
def get_dashboard_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return four summary card values."""
    open_jobs = db.query(func.count(Job.id)).filter(Job.status == "open").scalar() or 0
    total_candidates = db.query(func.count(Candidate.id)).scalar() or 0

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    interviews_today = (
        db.query(func.count(Interview.id))
        .filter(
            Interview.scheduled_at >= today_start,
            Interview.scheduled_at < today_end,
            Interview.status == "scheduled",
        )
        .scalar()
        or 0
    )

    offers_pending = (
        db.query(func.count(Application.id))
        .filter(Application.stage == "offer")
        .scalar()
        or 0
    )

    return {
        "open_jobs": open_jobs,
        "total_candidates": total_candidates,
        "interviews_today": interviews_today,
        "offers_pending": offers_pending,
    }


@router.get("/dashboard/activity")
def get_recent_activity(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return recent application/candidate activity in chronological order."""
    recent_apps = (
        db.query(Application)
        .join(Candidate, Application.candidate_id == Candidate.id)
        .join(Job, Application.job_id == Job.id)
        .order_by(Application.updated_at.desc())
        .limit(20)
        .all()
    )

    activities = []
    for app in recent_apps:
        candidate = app.candidate
        job = app.job
        activities.append({
            "id": str(app.id),
            "type": "stage_change" if app.stage != "applied" else "new_application",
            "candidate_name": candidate.name,
            "candidate_id": str(candidate.id),
            "job_title": job.title,
            "job_id": str(job.id),
            "stage": app.stage,
            "timestamp": app.updated_at.isoformat(),
        })

    return {"activities": activities}


@router.get("/dashboard/funnel")
def get_hiring_funnel(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Return candidate counts per pipeline stage for funnel chart."""
    stage_counts = (
        db.query(Application.stage, func.count(Application.id))
        .group_by(Application.stage)
        .all()
    )

    count_map = {stage: count for stage, count in stage_counts}

    funnel = []
    for stage in PIPELINE_STAGES:
        funnel.append({
            "stage": stage.replace("_", " ").title(),
            "count": count_map.get(stage, 0),
        })

    return {"funnel": funnel}
