"""Tests for Pydantic schemas validation."""

import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from src.api.schemas import (
    CandidateCreate,
    CandidateUpdate,
    InterviewCreate,
    InterviewUpdate,
    JobCreate,
    JobDetailResponse,
    JobResponse,
    JobUpdate,
    LoginRequest,
    RegisterRequest,
    ScorecardCreate,
    ScoreItemCreate,
)
from src.api.candidate_schemas import (
    CandidateListResponse,
    CandidateResponse,
    StageUpdate,
)


class TestJobSchemas:
    def test_job_create_minimal(self):
        j = JobCreate(title="Dev")
        assert j.title == "Dev"
        assert j.status == "draft"
        assert j.description is None

    def test_job_create_full(self):
        j = JobCreate(
            title="Engineer",
            description="Build APIs",
            requirements="5+ years",
            status="open",
            department="Engineering",
            salary_min=100000,
            salary_max=150000,
        )
        assert j.salary_min == 100000
        assert j.department == "Engineering"

    def test_job_create_empty_title(self):
        with pytest.raises(Exception):
            JobCreate(title="")

    def test_job_update_partial(self):
        j = JobUpdate(title="Updated")
        assert j.title == "Updated"
        assert j.status is None

    def test_job_response_from_dict(self):
        data = {
            "id": uuid.uuid4(),
            "title": "Dev",
            "description": None,
            "requirements": None,
            "status": "open",
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
            "application_count": 5,
        }
        resp = JobResponse(**data)
        assert resp.application_count == 5


class TestCandidateSchemas:
    def test_candidate_create(self):
        c = CandidateCreate(name="Alice", email="alice@test.com")
        assert c.name == "Alice"
        assert c.phone is None

    def test_candidate_update_partial(self):
        c = CandidateUpdate(name="Updated")
        assert c.name == "Updated"
        assert c.email is None

    def test_candidate_list_response(self):
        resp = CandidateListResponse(candidates=[], total=0, skip=0, limit=50)
        assert resp.total == 0

    def test_stage_update_valid(self):
        s = StageUpdate(stage="interview")
        assert s.stage == "interview"
        assert s.application_id is None


class TestAuthSchemas:
    def test_register_request(self):
        r = RegisterRequest(email="a@b.com", password="secret123", full_name="User")
        assert r.email == "a@b.com"

    def test_register_short_password(self):
        with pytest.raises(Exception):
            RegisterRequest(email="a@b.com", password="short", full_name="User")

    def test_login_request(self):
        l = LoginRequest(email="a@b.com", password="pass123")
        assert l.password == "pass123"


class TestScoreItemSchemas:
    def test_valid_item(self):
        item = ScoreItemCreate(dimension="technical", rating=Decimal("4.50"))
        assert item.dimension == "technical"

    def test_rating_too_high(self):
        with pytest.raises(Exception):
            ScoreItemCreate(dimension="technical", rating=Decimal("6.00"))

    def test_rating_too_low(self):
        with pytest.raises(Exception):
            ScoreItemCreate(dimension="technical", rating=Decimal("0.50"))

    def test_with_comments(self):
        item = ScoreItemCreate(dimension="culture", rating=Decimal("3.00"), comments="OK fit")
        assert item.comments == "OK fit"


class TestScorecardSchemas:
    def test_create_empty(self):
        sc = ScorecardCreate()
        assert sc.overall_rating is None
        assert sc.items == []

    def test_create_full(self):
        sc = ScorecardCreate(
            overall_rating=Decimal("4.00"),
            recommendation="yes",
            notes="Good",
            items=[
                ScoreItemCreate(dimension="technical", rating=Decimal("4.00")),
            ],
        )
        assert len(sc.items) == 1
        assert sc.recommendation == "yes"
