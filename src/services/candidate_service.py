"""Candidate business logic for HireFlow."""

import uuid
from pathlib import Path

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from src.config import settings
from src.models import Application, Candidate, Interview, Resume, Scorecard
from src.models.scorecard import ScoreItem
from src.utils.logger import get_logger

logger = get_logger(__name__)

VALID_STAGES = [
    "applied", "screening", "phone_screen", "interview",
    "technical", "offer", "hired", "rejected",
]

VALID_SOURCES = ["direct", "referral", "linkedin", "indeed", "other"]


def list_candidates(
    db: Session,
    search: str | None = None,
    stage: str | None = None,
    source: str | None = None,
    skip: int = 0,
    limit: int = 50,
) -> tuple[list[Candidate], int]:
    """List candidates with optional search, stage filter, and source filter.

    Returns (candidates, total_count).
    """
    query = db.query(Candidate)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Candidate.name.ilike(pattern),
                Candidate.email.ilike(pattern),
                Candidate.phone.ilike(pattern),
            )
        )

    if stage:
        query = query.join(Candidate.applications).filter(Application.stage == stage)

    # Source filtering via notes field convention "source:<value>" or a dedicated join
    # Since the architecture spec doesn't have source on Candidate, we skip source filter
    # unless it's stored in a notes-like convention. For now, source is not in the model.

    total = query.count()
    candidates = (
        query.order_by(Candidate.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return candidates, total


def get_candidate(db: Session, candidate_id: uuid.UUID) -> Candidate | None:
    """Get a single candidate with all related data loaded."""
    return (
        db.query(Candidate)
        .options(
            joinedload(Candidate.applications)
            .joinedload(Application.job),
            joinedload(Candidate.applications)
            .joinedload(Application.interviews)
            .joinedload(Interview.scorecards)
            .joinedload(Scorecard.score_items),
            joinedload(Candidate.resumes),
        )
        .filter(Candidate.id == candidate_id)
        .first()
    )


def create_candidate(db: Session, name: str, email: str, phone: str | None = None) -> Candidate:
    """Create a new candidate."""
    candidate = Candidate(name=name, email=email, phone=phone)
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    logger.info("Created candidate %s (%s)", candidate.id, candidate.email)
    return candidate


def update_candidate(
    db: Session,
    candidate_id: uuid.UUID,
    name: str | None = None,
    email: str | None = None,
    phone: str | None = None,
) -> Candidate | None:
    """Update candidate fields."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        return None
    if name is not None:
        candidate.name = name
    if email is not None:
        candidate.email = email
    if phone is not None:
        candidate.phone = phone
    db.commit()
    db.refresh(candidate)
    logger.info("Updated candidate %s", candidate.id)
    return candidate


def update_candidate_stage(
    db: Session,
    candidate_id: uuid.UUID,
    stage: str,
    application_id: uuid.UUID | None = None,
) -> Application | None:
    """Move a candidate's application to a new stage."""
    if stage not in VALID_STAGES:
        raise ValueError(f"Invalid stage: {stage}. Must be one of {VALID_STAGES}")

    query = db.query(Application).filter(Application.candidate_id == candidate_id)
    if application_id:
        query = query.filter(Application.id == application_id)

    application = query.first()
    if not application:
        return None

    old_stage = application.stage
    application.stage = stage
    db.commit()
    db.refresh(application)
    logger.info(
        "Moved candidate %s application %s: %s -> %s",
        candidate_id, application.id, old_stage, stage,
    )
    return application


def upload_resume(
    db: Session,
    candidate_id: uuid.UUID,
    filename: str,
    file_content: bytes,
    mime_type: str,
) -> Resume:
    """Save a resume file and create a database record."""
    candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
    if not candidate:
        raise ValueError(f"Candidate {candidate_id} not found")

    upload_dir = Path(settings.UPLOAD_DIR) / str(candidate_id)
    upload_dir.mkdir(parents=True, exist_ok=True)

    safe_filename = f"{uuid.uuid4().hex}_{filename}"
    file_path = upload_dir / safe_filename

    file_path.write_bytes(file_content)

    resume = Resume(
        candidate_id=candidate_id,
        filename=filename,
        file_path=str(file_path),
        file_size=len(file_content),
        mime_type=mime_type,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    logger.info("Uploaded resume %s for candidate %s", resume.id, candidate_id)
    return resume


def get_resume(db: Session, candidate_id: uuid.UUID) -> Resume | None:
    """Get the most recent resume for a candidate."""
    return (
        db.query(Resume)
        .filter(Resume.candidate_id == candidate_id)
        .order_by(Resume.uploaded_at.desc())
        .first()
    )


def get_candidate_interviews(db: Session, candidate_id: uuid.UUID) -> list[Interview]:
    """Get all interviews for a candidate across all applications."""
    return (
        db.query(Interview)
        .join(Application)
        .filter(Application.candidate_id == candidate_id)
        .options(
            joinedload(Interview.scorecards).joinedload(Scorecard.score_items),
            joinedload(Interview.application).joinedload(Application.job),
        )
        .order_by(Interview.scheduled_at.desc())
        .all()
    )


def get_candidate_scorecards(db: Session, candidate_id: uuid.UUID) -> list[Scorecard]:
    """Get all scorecards for a candidate's interviews."""
    return (
        db.query(Scorecard)
        .join(Interview)
        .join(Application)
        .filter(Application.candidate_id == candidate_id)
        .options(joinedload(Scorecard.score_items))
        .order_by(Scorecard.created_at.desc())
        .all()
    )
