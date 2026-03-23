"""Candidate API routes for HireFlow.

Endpoints:
    GET    /api/candidates            - List candidates with search & filters
    POST   /api/candidates            - Create candidate
    GET    /api/candidates/{id}       - Get candidate detail
    PUT    /api/candidates/{id}       - Update candidate
    PATCH  /api/candidates/{id}/stage - Move candidate to new stage
    POST   /api/candidates/{id}/resume - Upload resume
    GET    /api/candidates/{id}/resume - Download resume
"""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from src.config import settings
from src.core.database import get_db
from src.services.candidate_service import (
    create_candidate,
    get_candidate,
    get_candidate_interviews,
    get_candidate_scorecards,
    get_resume,
    list_candidates,
    update_candidate,
    update_candidate_stage,
    upload_resume,
    VALID_STAGES,
)
from src.api.candidate_schemas import (
    ApplicationResponse,
    CandidateCreate,
    CandidateDetailResponse,
    CandidateListResponse,
    CandidateResponse,
    CandidateUpdate,
    InterviewSummary,
    ResumeResponse,
    ScorecardSummary,
    ScoreItemSummary,
    StageUpdate,
)

router = APIRouter(prefix="/api/candidates", tags=["candidates"])

ALLOWED_RESUME_TYPES = {
    "application/pdf",
    "application/msword",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}


@router.get("", response_model=CandidateListResponse)
def api_list_candidates(
    search: str | None = Query(default=None, description="Search by name, email, or phone"),
    stage: str | None = Query(default=None, description="Filter by application stage"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> CandidateListResponse:
    """List candidates with optional search and filters."""
    candidates, total = list_candidates(db, search=search, stage=stage, skip=skip, limit=limit)
    return CandidateListResponse(
        candidates=[CandidateResponse.model_validate(c) for c in candidates],
        total=total,
        skip=skip,
        limit=limit,
    )


@router.post("", response_model=CandidateResponse, status_code=201)
def api_create_candidate(
    data: CandidateCreate,
    db: Session = Depends(get_db),
) -> CandidateResponse:
    """Create a new candidate."""
    candidate = create_candidate(db, name=data.name, email=data.email, phone=data.phone)
    return CandidateResponse.model_validate(candidate)


@router.get("/{candidate_id}", response_model=CandidateDetailResponse)
def api_get_candidate(
    candidate_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> CandidateDetailResponse:
    """Get full candidate detail including applications, interviews, scorecards, and resumes."""
    candidate = get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    interviews = get_candidate_interviews(db, candidate_id)
    scorecards = get_candidate_scorecards(db, candidate_id)

    # Build application responses with job title
    app_responses = []
    for app in candidate.applications:
        app_resp = ApplicationResponse(
            id=app.id,
            job_id=app.job_id,
            candidate_id=app.candidate_id,
            stage=app.stage,
            applied_at=app.applied_at,
            updated_at=app.updated_at,
            job_title=app.job.title if app.job else None,
        )
        app_responses.append(app_resp)

    # Build interview summaries with nested scorecards
    interview_responses = []
    for iv in interviews:
        sc_summaries = []
        for sc in iv.scorecards:
            sc_summaries.append(ScorecardSummary(
                id=sc.id,
                interviewer_id=sc.interviewer_id,
                overall_rating=sc.overall_rating,
                recommendation=sc.recommendation,
                notes=sc.notes,
                created_at=sc.created_at,
                items=[
                    ScoreItemSummary(
                        dimension=item.dimension,
                        rating=item.rating,
                        comments=item.comments,
                    )
                    for item in sc.score_items
                ],
            ))
        interview_responses.append(InterviewSummary(
            id=iv.id,
            application_id=iv.application_id,
            scheduled_at=iv.scheduled_at,
            duration_minutes=iv.duration_minutes,
            status=iv.status,
            location=iv.location,
            job_title=iv.application.job.title if iv.application and iv.application.job else None,
            scorecards=sc_summaries,
        ))

    # Build standalone scorecard summaries
    scorecard_responses = [
        ScorecardSummary(
            id=sc.id,
            interviewer_id=sc.interviewer_id,
            overall_rating=sc.overall_rating,
            recommendation=sc.recommendation,
            notes=sc.notes,
            created_at=sc.created_at,
            items=[
                ScoreItemSummary(
                    dimension=item.dimension,
                    rating=item.rating,
                    comments=item.comments,
                )
                for item in sc.score_items
            ],
        )
        for sc in scorecards
    ]

    return CandidateDetailResponse(
        id=candidate.id,
        name=candidate.name,
        email=candidate.email,
        phone=candidate.phone,
        created_at=candidate.created_at,
        applications=app_responses,
        resumes=[ResumeResponse.model_validate(r) for r in candidate.resumes],
        interviews=interview_responses,
        scorecards=scorecard_responses,
    )


@router.put("/{candidate_id}", response_model=CandidateResponse)
def api_update_candidate(
    candidate_id: uuid.UUID,
    data: CandidateUpdate,
    db: Session = Depends(get_db),
) -> CandidateResponse:
    """Update candidate profile fields."""
    candidate = update_candidate(
        db, candidate_id, name=data.name, email=data.email, phone=data.phone
    )
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return CandidateResponse.model_validate(candidate)


@router.patch("/{candidate_id}/stage", response_model=ApplicationResponse)
def api_update_stage(
    candidate_id: uuid.UUID,
    data: StageUpdate,
    db: Session = Depends(get_db),
) -> ApplicationResponse:
    """Move a candidate's application to a new pipeline stage."""
    try:
        application = update_candidate_stage(
            db, candidate_id, stage=data.stage, application_id=data.application_id
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not application:
        raise HTTPException(status_code=404, detail="Application not found for this candidate")

    return ApplicationResponse(
        id=application.id,
        job_id=application.job_id,
        candidate_id=application.candidate_id,
        stage=application.stage,
        applied_at=application.applied_at,
        updated_at=application.updated_at,
        job_title=application.job.title if application.job else None,
    )


@router.post("/{candidate_id}/resume", response_model=ResumeResponse, status_code=201)
async def api_upload_resume(
    candidate_id: uuid.UUID,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ResumeResponse:
    """Upload a resume file for a candidate."""
    if file.content_type not in ALLOWED_RESUME_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"File type '{file.content_type}' not allowed. Accepted: PDF, DOC, DOCX",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=400,
            detail=f"File too large. Maximum size: {settings.MAX_UPLOAD_SIZE_MB}MB",
        )

    try:
        resume = upload_resume(
            db,
            candidate_id=candidate_id,
            filename=file.filename or "resume",
            file_content=content,
            mime_type=file.content_type or "application/octet-stream",
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    return ResumeResponse.model_validate(resume)


@router.get("/{candidate_id}/resume")
def api_download_resume(
    candidate_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> FileResponse:
    """Download the most recent resume for a candidate."""
    resume = get_resume(db, candidate_id)
    if not resume:
        raise HTTPException(status_code=404, detail="No resume found for this candidate")

    file_path = Path(resume.file_path)
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Resume file not found on disk")

    return FileResponse(
        path=str(file_path),
        filename=resume.filename,
        media_type=resume.mime_type,
    )
