"""Job service: CRUD operations for job postings."""

import uuid

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from src.models.application import Application
from src.models.candidate import Candidate
from src.models.job import Job
from src.utils.logger import get_logger

logger = get_logger(__name__)

VALID_STATUSES = {"draft", "open", "closed", "on_hold"}

PIPELINE_STAGES = [
    "applied", "screening", "phone_screen", "interview",
    "technical", "offer", "hired", "rejected",
]


def list_jobs(
    db: Session,
    *,
    status: str | None = None,
    department: str | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[list[dict], int]:
    """List jobs with optional filters. Returns (jobs_with_counts, total)."""
    query = db.query(Job)
    if status:
        query = query.filter(Job.status == status)
    if search:
        pattern = f"%{search}%"
        query = query.filter(Job.title.ilike(pattern))
    total = query.count()
    jobs = query.order_by(Job.created_at.desc()).offset(skip).limit(limit).all()

    results = []
    for job in jobs:
        app_count = (
            db.query(func.count(Application.id))
            .filter(Application.job_id == job.id)
            .scalar()
            or 0
        )
        results.append({
            "id": job.id,
            "title": job.title,
            "description": job.description,
            "requirements": job.requirements,
            "status": job.status,
            "created_at": job.created_at,
            "updated_at": job.updated_at,
            "application_count": app_count,
        })
    return results, total


def get_job(db: Session, job_id: uuid.UUID) -> Job | None:
    """Get a single job by ID."""
    return db.query(Job).filter(Job.id == job_id).first()


def get_job_with_pipeline(db: Session, job_id: uuid.UUID) -> dict | None:
    """Get a job with its application pipeline grouped by stage.

    Returns candidate card data for each stage, suitable for Kanban board display.
    """
    job = (
        db.query(Job)
        .options(joinedload(Job.applications).joinedload(Application.candidate))
        .filter(Job.id == job_id)
        .first()
    )
    if not job:
        return None

    # Initialize all stages for consistent Kanban columns
    pipeline: dict[str, list] = {stage: [] for stage in PIPELINE_STAGES}

    for app in job.applications:
        candidate = app.candidate
        card = {
            "id": str(app.id),
            "candidate_id": str(candidate.id),
            "name": candidate.name,
            "email": candidate.email,
            "stage": app.stage,
            "applied_at": app.applied_at.isoformat() if app.applied_at else None,
            "application_id": str(app.id),
        }
        if app.stage in pipeline:
            pipeline[app.stage].append(card)

    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "status": job.status,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "application_count": len(job.applications),
        "pipeline": pipeline,
    }


def move_application_stage(
    db: Session,
    application_id: uuid.UUID,
    new_stage: str,
) -> Application | None:
    """Move an application to a new pipeline stage (Kanban drag-and-drop)."""
    if new_stage not in PIPELINE_STAGES:
        raise ValueError(f"Invalid stage: {new_stage}. Must be one of {PIPELINE_STAGES}")

    application = db.query(Application).filter(Application.id == application_id).first()
    if not application:
        return None

    old_stage = application.stage
    application.stage = new_stage
    db.commit()
    db.refresh(application)
    logger.info("Moved application %s: %s -> %s", application.id, old_stage, new_stage)
    return application


def create_job(db: Session, *, data: dict) -> Job:
    """Create a new job posting."""
    job = Job(**data)
    db.add(job)
    db.commit()
    db.refresh(job)
    logger.info("Created job %s: %s", job.id, job.title)
    return job


def update_job(db: Session, job_id: uuid.UUID, *, data: dict) -> Job | None:
    """Update an existing job posting."""
    job = get_job(db, job_id)
    if not job:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(job, key, value)
    db.commit()
    db.refresh(job)
    logger.info("Updated job %s", job_id)
    return job


def delete_job(db: Session, job_id: uuid.UUID) -> bool:
    """Delete a job posting. Returns True if deleted, False if not found."""
    job = get_job(db, job_id)
    if not job:
        return False
    db.delete(job)
    db.commit()
    logger.info("Deleted job %s", job_id)
    return True
