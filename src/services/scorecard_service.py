"""Scorecard service: create and retrieve scorecards with score items."""

import uuid

from sqlalchemy.orm import Session, joinedload

from src.models.scorecard import Scorecard, ScoreItem
from src.utils.logger import get_logger

logger = get_logger(__name__)

VALID_RECOMMENDATIONS = {"strong_yes", "yes", "neutral", "no", "strong_no"}
VALID_DIMENSIONS = {"technical", "communication", "culture"}


def create_scorecard(
    db: Session,
    *,
    interview_id: uuid.UUID,
    interviewer_id: uuid.UUID | None = None,
    overall_rating: float | None = None,
    recommendation: str | None = None,
    notes: str | None = None,
    items: list[dict] | None = None,
) -> Scorecard:
    """Create a scorecard with optional score items for an interview."""
    scorecard = Scorecard(
        interview_id=interview_id,
        interviewer_id=interviewer_id,
        overall_rating=overall_rating,
        recommendation=recommendation,
        notes=notes,
    )
    db.add(scorecard)
    db.flush()  # Get scorecard ID before adding items

    if items:
        for item_data in items:
            score_item = ScoreItem(
                scorecard_id=scorecard.id,
                dimension=item_data["dimension"],
                rating=item_data.get("rating"),
                comments=item_data.get("comments"),
            )
            db.add(score_item)

    db.commit()
    db.refresh(scorecard)
    logger.info(
        "Created scorecard %s for interview %s with %d items",
        scorecard.id,
        interview_id,
        len(items) if items else 0,
    )
    return scorecard


def get_scorecard_by_interview(db: Session, interview_id: uuid.UUID) -> Scorecard | None:
    """Get the scorecard (with items) for a given interview."""
    return (
        db.query(Scorecard)
        .options(joinedload(Scorecard.score_items))
        .filter(Scorecard.interview_id == interview_id)
        .first()
    )


def get_scorecard(db: Session, scorecard_id: uuid.UUID) -> Scorecard | None:
    """Get a scorecard by its own ID."""
    return (
        db.query(Scorecard)
        .options(joinedload(Scorecard.score_items))
        .filter(Scorecard.id == scorecard_id)
        .first()
    )
