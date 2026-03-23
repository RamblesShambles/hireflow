"""Pydantic schemas for Candidate API endpoints."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, EmailStr


# --- Candidate ---

class CandidateCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=50)


class CandidateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=50)


class CandidateResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class CandidateListResponse(BaseModel):
    candidates: list[CandidateResponse]
    total: int
    skip: int
    limit: int


# --- Stage Update ---

class StageUpdate(BaseModel):
    stage: str = Field(
        ...,
        description="One of: applied, screening, phone_screen, interview, technical, offer, hired, rejected",
    )
    application_id: uuid.UUID | None = Field(
        default=None,
        description="Specific application to update. If omitted, updates the most recent.",
    )


class ApplicationResponse(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    candidate_id: uuid.UUID
    stage: str
    applied_at: datetime
    updated_at: datetime
    job_title: str | None = None

    model_config = {"from_attributes": True}


# --- Resume ---

class ResumeResponse(BaseModel):
    id: uuid.UUID
    candidate_id: uuid.UUID
    filename: str
    file_size: int
    mime_type: str
    uploaded_at: datetime

    model_config = {"from_attributes": True}


# --- Interview (for candidate detail) ---

class InterviewSummary(BaseModel):
    id: uuid.UUID
    application_id: uuid.UUID
    scheduled_at: datetime
    duration_minutes: int
    status: str
    location: str | None
    job_title: str | None = None
    scorecards: list["ScorecardSummary"] = []

    model_config = {"from_attributes": True}


# --- Scorecard (for candidate detail) ---

class ScoreItemSummary(BaseModel):
    dimension: str
    rating: Decimal | None
    comments: str | None

    model_config = {"from_attributes": True}


class ScorecardSummary(BaseModel):
    id: uuid.UUID
    interviewer_id: uuid.UUID | None
    overall_rating: Decimal | None
    recommendation: str | None
    notes: str | None
    created_at: datetime
    items: list[ScoreItemSummary] = []

    model_config = {"from_attributes": True}


# --- Full candidate detail ---

class CandidateDetailResponse(BaseModel):
    id: uuid.UUID
    name: str
    email: str
    phone: str | None
    created_at: datetime
    applications: list[ApplicationResponse] = []
    resumes: list[ResumeResponse] = []
    interviews: list[InterviewSummary] = []
    scorecards: list[ScorecardSummary] = []

    model_config = {"from_attributes": True}
