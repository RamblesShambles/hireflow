"""Tests for interview service CRUD and calendar operations."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.core.database import Base
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application
from src.models.interview import Interview
from src.services.interview_service import (
    VALID_STATUSES,
    create_interview,
    get_interview,
    get_weekly_interviews,
    list_interviews,
    update_interview,
)


@pytest.fixture()
def db():
    import src.models  # noqa: F401
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture()
def sample_application(db):
    job = Job(title="Dev", status="open")
    candidate = Candidate(name="C", email="c@test.com")
    db.add_all([job, candidate])
    db.flush()
    app = Application(job_id=job.id, candidate_id=candidate.id)
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


@pytest.fixture()
def sample_interview(db, sample_application):
    now = datetime.now(timezone.utc)
    iv = create_interview(db, data={
        "application_id": sample_application.id,
        "scheduled_at": now + timedelta(days=1),
        "duration_minutes": 60,
        "status": "scheduled",
        "location": "Zoom",
    })
    return iv


class TestConstants:
    def test_valid_statuses(self):
        assert "scheduled" in VALID_STATUSES
        assert "completed" in VALID_STATUSES
        assert "cancelled" in VALID_STATUSES


class TestCreateInterview:
    def test_create_basic(self, db, sample_application):
        now = datetime.now(timezone.utc)
        iv = create_interview(db, data={
            "application_id": sample_application.id,
            "scheduled_at": now + timedelta(hours=2),
        })
        assert iv.id is not None
        assert iv.duration_minutes == 60
        assert iv.status == "scheduled"

    def test_create_with_all_fields(self, db, sample_application):
        now = datetime.now(timezone.utc)
        iv = create_interview(db, data={
            "application_id": sample_application.id,
            "scheduled_at": now + timedelta(days=3),
            "duration_minutes": 90,
            "status": "scheduled",
            "location": "Office Room B",
        })
        assert iv.duration_minutes == 90
        assert iv.location == "Office Room B"


class TestGetInterview:
    def test_get_existing(self, db, sample_interview):
        iv = get_interview(db, sample_interview.id)
        assert iv is not None
        assert iv.location == "Zoom"

    def test_get_nonexistent(self, db):
        assert get_interview(db, uuid.uuid4()) is None


class TestListInterviews:
    def test_list_empty(self, db):
        result = list_interviews(db)
        assert result == []

    def test_list_all(self, db, sample_interview):
        result = list_interviews(db)
        assert len(result) == 1

    def test_list_filter_status(self, db, sample_interview):
        result = list_interviews(db, status="scheduled")
        assert len(result) == 1
        result = list_interviews(db, status="completed")
        assert len(result) == 0


class TestUpdateInterview:
    def test_update_status(self, db, sample_interview):
        updated = update_interview(db, sample_interview.id, data={"status": "completed"})
        assert updated is not None
        assert updated.status == "completed"

    def test_update_nonexistent(self, db):
        result = update_interview(db, uuid.uuid4(), data={"status": "cancelled"})
        assert result is None


class TestWeeklyInterviews:
    def test_current_week(self, db, sample_application):
        now = datetime.now(timezone.utc)
        # Create interview for today
        create_interview(db, data={
            "application_id": sample_application.id,
            "scheduled_at": now,
        })
        result = get_weekly_interviews(db)
        assert "week_start" in result
        assert "week_end" in result
        assert result["total_count"] >= 1

    def test_empty_week(self, db):
        far_future = datetime.now(timezone.utc) + timedelta(days=365)
        monday = far_future - timedelta(days=far_future.weekday())
        monday = monday.replace(hour=0, minute=0, second=0, microsecond=0)
        result = get_weekly_interviews(db, week_start=monday)
        assert result["total_count"] == 0
        assert result["interviews"] == []
