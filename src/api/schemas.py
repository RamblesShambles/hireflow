"""Pydantic schemas for HireFlow API endpoints."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


# --- Auth Schemas ---

class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str = Field(min_length=1)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Resume Schemas ---

class ResumeResponse(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    filename: str
    file_size: int
    mime_type: str
    uploaded_at: datetime

    model_config = {"from_attributes": True}


# --- Job Schemas ---

class JobCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    requirements: str | None = None
    status: str = Field(default="draft")
    department: str | None = Field(default=None, description="Department for filtering")
    location: str | None = Field(default=None, description="Job location")
    employment_type: str | None = Field(default=None, description="full_time, part_time, contract, internship")
    salary_min: int | None = None
    salary_max: int | None = None


class JobUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    requirements: str | None = None
    status: str | None = None
    department: str | None = None
    location: str | None = None
    employment_type: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None


class JobResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None
    requirements: str | None
    status: str
    created_at: datetime
    updated_at: datetime
    application_count: int = 0

    model_config = {"from_attributes": True}


class JobDetailResponse(JobResponse):
    """Extended response including pipeline data for the Kanban board."""
    pipeline: dict[str, list["CandidateCardResponse"]] = {}


# --- Candidate Schemas ---

class CandidateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: str = Field(..., max_length=255)
    phone: str | None = Field(default=None, max_length=50)


class CandidateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: str | None = Field(default=None, max_length=255)
    phone: str | None = None


class CandidateResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CandidateCardResponse(BaseModel):
    """Compact candidate card for Kanban board display."""
    id: uuid.UUID
    candidate_id: uuid.UUID
    name: str
    email: str
    stage: str
    applied_at: datetime
    application_id: uuid.UUID

    model_config = {"from_attributes": True}


class CandidateDetailResponse(CandidateResponse):
    """Full candidate details with application history and related data."""
    applications: list["ApplicationResponse"] = []
    has_resume: bool = False


class ApplicationResponse(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    candidate_id: uuid.UUID
    stage: str
    applied_at: datetime
    updated_at: datetime
    job_title: str | None = None

    model_config = {"from_attributes": True}


class StageUpdateRequest(BaseModel):
    stage: str = Field(..., description="New pipeline stage")
    application_id: uuid.UUID | None = Field(
        default=None,
        description="Specific application to update (required if candidate has multiple)",
    )


class PaginatedResponse(BaseModel):
    items: list = []
    total: int = 0
    skip: int = 0
    limit: int = 50


# --- Interview Schemas ---

class InterviewCreate(BaseModel):
    application_id: uuid.UUID
    scheduled_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=480)
    interviewer_id: uuid.UUID | None = None
    status: str = Field(default="scheduled")
    location: str | None = None
    interview_type: str | None = Field(
        default=None,
        description="Type of interview: phone, video, onsite, technical",
    )


class InterviewUpdate(BaseModel):
    scheduled_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=15, le=480)
    interviewer_id: uuid.UUID | None = None
    status: str | None = None
    location: str | None = None


class InterviewResponse(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    scheduled_at: datetime
    duration_minutes: int
    interviewer_id: uuid.UUID | None
    status: str
    location: str | None

    # Enriched fields from joins (optional)
    candidate_name: str | None = None
    job_title: str | None = None

    model_config = {"from_attributes": True}


class WeeklyCalendarResponse(BaseModel):
    week_start: datetime
    week_end: datetime
    interviews: list[InterviewResponse]
    total_count: int


# --- ScoreItem Schemas ---

class ScoreItemCreate(BaseModel):
    dimension: str = Field(..., min_length=1, max_length=100)
    rating: Decimal = Field(..., ge=1, le=5)
    comments: str | None = None


class ScoreItemResponse(BaseModel):
    id: uuid.UUID
    scorecard_id: uuid.UUID
    dimension: str
    rating: Decimal | None
    comments: str | None

    model_config = {"from_attributes": True}


# --- Scorecard Schemas ---

class ScorecardCreate(BaseModel):
    interviewer_id: uuid.UUID | None = None
    overall_rating: Decimal | None = Field(default=None, ge=1, le=5)
    recommendation: str | None = Field(
        default=None,
        description="One of: strong_yes, yes, neutral, no, strong_no",
    )
    notes: str | None = None
    items: list[ScoreItemCreate] = Field(
        default_factory=list,
        description="Score dimensions (technical, communication, culture, etc.)",
    )


class ScorecardResponse(BaseModel):
    id: uuid.UUID
    interview_id: uuid.UUID
    interviewer_id: uuid.UUID | None
    overall_rating: Decimal | None
    recommendation: str | None
    notes: str | None
    created_at: datetime
    items: list[ScoreItemResponse] = []

    model_config = {"from_attributes": True}


# Rebuild forward references
JobDetailResponse.model_rebuild()
CandidateDetailResponse.model_rebuild()
