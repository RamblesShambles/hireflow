"""Jobs API routes: full CRUD for job postings."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from pydantic import BaseModel, Field

from src.api.schemas import JobCreate, JobDetailResponse, JobResponse, JobUpdate
from src.core.auth import get_current_user
from src.core.database import get_db
from src.models.user import User
from src.services.job_service import (
    create_job,
    delete_job,
    get_job_with_pipeline,
    list_jobs,
    move_application_stage,
    update_job,
)


from src.utils.logger import get_logger


class MoveStageRequest(BaseModel):
    application_id: uuid.UUID
    new_stage: str = Field(..., description="Target pipeline stage")

logger = get_logger(__name__)
router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=list[JobResponse])
def list_jobs_route(
    status: str | None = Query(None, description="Filter by job status"),
    department: str | None = Query(None, description="Filter by department"),
    search: str | None = Query(None, description="Search jobs by title"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all job postings with optional filters."""
    jobs, total = list_jobs(db, status=status, department=department, search=search, skip=skip, limit=limit)
    return jobs


@router.post("", response_model=JobResponse, status_code=201)
def create_job_route(
    payload: JobCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new job posting."""
    data = payload.model_dump(exclude_unset=True)
    job = create_job(db, data=data)
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "status": job.status,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "application_count": 0,
    }


@router.get("/{job_id}", response_model=JobDetailResponse)
def get_job_route(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get job details including candidate pipeline."""
    result = get_job_with_pipeline(db, job_id)
    if not result:
        raise HTTPException(status_code=404, detail="Job not found")
    return result


@router.put("/{job_id}", response_model=JobResponse)
def update_job_route(
    job_id: uuid.UUID,
    payload: JobUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a job posting."""
    data = payload.model_dump(exclude_unset=True)
    job = update_job(db, job_id, data=data)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return {
        "id": job.id,
        "title": job.title,
        "description": job.description,
        "requirements": job.requirements,
        "status": job.status,
        "created_at": job.created_at,
        "updated_at": job.updated_at,
        "application_count": 0,
    }


@router.delete("/{job_id}", status_code=204)
def delete_job_route(
    job_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a job posting."""
    deleted = delete_job(db, job_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Job not found")


@router.patch("/{job_id}/pipeline/move")
def move_pipeline_stage(
    job_id: uuid.UUID,
    payload: MoveStageRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Move a candidate between pipeline stages (Kanban drag-and-drop).

    Used by the Job Detail Kanban board to update an application's stage.
    """
    try:
        application = move_application_stage(db, payload.application_id, payload.new_stage)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if not application:
        raise HTTPException(status_code=404, detail="Application not found")

    # Verify the application belongs to this job
    if application.job_id != job_id:
        raise HTTPException(status_code=400, detail="Application does not belong to this job")

    return {
        "application_id": str(application.id),
        "candidate_id": str(application.candidate_id),
        "old_stage": payload.new_stage,  # already updated
        "new_stage": application.stage,
        "updated_at": application.updated_at.isoformat() if application.updated_at else None,
    }
