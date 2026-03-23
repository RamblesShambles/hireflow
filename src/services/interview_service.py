"""Interview service: CRUD operations and weekly calendar queries."""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_
from sqlalchemy.orm import Session, joinedload

from src.models.application import Application
from src.models.candidate import Candidate
from src.models.interview import Interview
from src.models.job import Job
from src.utils.logger import get_logger

logger = get_logger(__name__)

VALID_STATUSES = {"scheduled", "completed", "cancelled"}


def create_interview(db: Session, *, data: dict) -> Interview:
    """Create a new interview."""
    interview = Interview(**data)
    db.add(interview)
    db.commit()
    db.refresh(interview)
    logger.info("Created interview %s for application %s", interview.id, interview.application_id)
    return interview


def get_interview(db: Session, interview_id: uuid.UUID) -> Interview | None:
    """Get a single interview by ID."""
    return db.query(Interview).filter(Interview.id == interview_id).first()


def list_interviews(
    db: Session,
    *,
    status: str | None = None,
    application_id: uuid.UUID | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Interview]:
    """List interviews with optional filters."""
    query = db.query(Interview).options(
        joinedload(Interview.application).joinedload(Application.candidate),
        joinedload(Interview.application).joinedload(Application.job),
    )
    if status:
        query = query.filter(Interview.status == status)
    if application_id:
        query = query.filter(Interview.application_id == application_id)
    return query.order_by(Interview.scheduled_at.desc()).offset(skip).limit(limit).all()


def get_weekly_interviews(
    db: Session,
    *,
    week_start: datetime | None = None,
) -> dict:
    """Get all interviews for a given week (Mon-Sun).

    If week_start is not provided, defaults to the current week.
    Returns a dict with week_start, week_end, interviews list, and total_count.
    """
    if week_start is None:
        now = datetime.now(timezone.utc)
        # Monday of current week
        week_start = now - timedelta(days=now.weekday())
        week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)

    week_end = week_start + timedelta(days=7)

    interviews = (
        db.query(Interview)
        .options(
            joinedload(Interview.application).joinedload(Application.candidate),
            joinedload(Interview.application).joinedload(Application.job),
        )
        .filter(
            and_(
                Interview.scheduled_at >= week_start,
                Interview.scheduled_at < week_end,
            )
        )
        .order_by(Interview.scheduled_at.asc())
        .all()
    )

    return {
        "week_start": week_start,
        "week_end": week_end,
        "interviews": interviews,
        "total_count": len(interviews),
    }


def update_interview(db: Session, interview_id: uuid.UUID, *, data: dict) -> Interview | None:
    """Update an existing interview."""
    interview = get_interview(db, interview_id)
    if not interview:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(interview, key, value)
    db.commit()
    db.refresh(interview)
    logger.info("Updated interview %s", interview_id)
    return interview


def enrich_interview_response(interview: Interview) -> dict:
    """Build a response dict enriched with candidate name and job title from joined relations."""
    data = {
        "id": interview.id,
        "application_id": interview.application_id,
        "scheduled_at": interview.scheduled_at,
        "duration_minutes": interview.duration_minutes,
        "interviewer_id": interview.interviewer_id,
        "status": interview.status,
        "location": interview.location,
        "candidate_name": None,
        "job_title": None,
    }
    if interview.application:
        if interview.application.candidate:
            data["candidate_name"] = interview.application.candidate.name
        if interview.application.job:
            data["job_title"] = interview.application.job.title
    return data
