"""Interview API routes."""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.api.schemas import (
    InterviewCreate,
    InterviewResponse,
    InterviewUpdate,
    ScorecardCreate,
    ScorecardResponse,
    WeeklyCalendarResponse,
)
from src.core.database import get_db
from src.services.interview_service import (
    create_interview,
    enrich_interview_response,
    get_interview,
    get_weekly_interviews,
    list_interviews,
    update_interview,
)
from src.services.scorecard_service import (
    create_scorecard,
    get_scorecard_by_interview,
)

router = APIRouter(prefix="/api/interviews", tags=["interviews"])


@router.get("", response_model=list[InterviewResponse])
def list_interviews_route(
    status: str | None = Query(None, description="Filter by status"),
    application_id: uuid.UUID | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[dict]:
    """List interviews with optional filters."""
    interviews = list_interviews(
        db, status=status, application_id=application_id, skip=skip, limit=limit
    )
    return [enrich_interview_response(i) for i in interviews]


@router.post("", response_model=InterviewResponse, status_code=201)
def create_interview_route(
    payload: InterviewCreate,
    db: Session = Depends(get_db),
) -> dict:
    """Schedule a new interview."""
    data = payload.model_dump(exclude={"interview_type"})
    # Store interview_type in location if provided and location is empty
    if payload.interview_type and not payload.location:
        data["location"] = payload.interview_type
    interview = create_interview(db, data=data)
    return enrich_interview_response(interview)


@router.get("/weekly", response_model=WeeklyCalendarResponse)
def get_weekly_calendar(
    week_start: datetime | None = Query(
        None, description="ISO datetime for Monday of the target week"
    ),
    db: Session = Depends(get_db),
) -> dict:
    """Get weekly calendar view of all scheduled interviews."""
    result = get_weekly_interviews(db, week_start=week_start)
    result["interviews"] = [enrich_interview_response(i) for i in result["interviews"]]
    return result


@router.get("/{interview_id}", response_model=InterviewResponse)
def get_interview_route(
    interview_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> dict:
    """Get a single interview by ID."""
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return enrich_interview_response(interview)


@router.put("/{interview_id}", response_model=InterviewResponse)
def update_interview_route(
    interview_id: uuid.UUID,
    payload: InterviewUpdate,
    db: Session = Depends(get_db),
) -> dict:
    """Update an interview."""
    data = payload.model_dump(exclude_unset=True)
    interview = update_interview(db, interview_id, data=data)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return enrich_interview_response(interview)


@router.post("/{interview_id}/scorecard", response_model=ScorecardResponse, status_code=201)
def submit_scorecard(
    interview_id: uuid.UUID,
    payload: ScorecardCreate,
    db: Session = Depends(get_db),
) -> ScorecardResponse:
    """Submit a scorecard for an interview."""
    interview = get_interview(db, interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    existing = get_scorecard_by_interview(db, interview_id)
    if existing:
        raise HTTPException(status_code=409, detail="Scorecard already exists for this interview")

    items_data = [item.model_dump() for item in payload.items] if payload.items else []
    scorecard = create_scorecard(
        db,
        interview_id=interview_id,
        interviewer_id=payload.interviewer_id,
        overall_rating=float(payload.overall_rating) if payload.overall_rating else None,
        recommendation=payload.recommendation,
        notes=payload.notes,
        items=items_data,
    )
    return ScorecardResponse.model_validate(scorecard)


@router.get("/{interview_id}/scorecard", response_model=ScorecardResponse)
def get_scorecard_route(
    interview_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> ScorecardResponse:
    """Get the scorecard for an interview."""
    scorecard = get_scorecard_by_interview(db, interview_id)
    if not scorecard:
        raise HTTPException(status_code=404, detail="Scorecard not found for this interview")
    return ScorecardResponse.model_validate(scorecard)
