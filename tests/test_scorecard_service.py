"""Tests for scorecard service CRUD operations."""

import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.core.database import Base
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application
from src.models.interview import Interview
from src.models.scorecard import Scorecard, ScoreItem
from src.services.scorecard_service import (
    create_scorecard,
    get_scorecard,
    get_scorecard_by_interview,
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
def sample_interview(db):
    job = Job(title="Dev", status="open")
    candidate = Candidate(name="C", email="c@test.com")
    db.add_all([job, candidate])
    db.flush()
    app = Application(job_id=job.id, candidate_id=candidate.id)
    db.add(app)
    db.flush()
    iv = Interview(application_id=app.id, scheduled_at=datetime.now(timezone.utc))
    db.add(iv)
    db.commit()
    db.refresh(iv)
    return iv


class TestCreateScorecard:
    def test_create_minimal(self, db, sample_interview):
        sc = create_scorecard(db, interview_id=sample_interview.id)
        assert sc.id is not None
        assert sc.interview_id == sample_interview.id
        assert sc.overall_rating is None

    def test_create_with_rating(self, db, sample_interview):
        sc = create_scorecard(
            db,
            interview_id=sample_interview.id,
            overall_rating=4.5,
            recommendation="strong_yes",
            notes="Excellent",
        )
        assert float(sc.overall_rating) == 4.5
        assert sc.recommendation == "strong_yes"
        assert sc.notes == "Excellent"

    def test_create_with_items(self, db, sample_interview):
        items = [
            {"dimension": "technical", "rating": 5.0, "comments": "Strong"},
            {"dimension": "communication", "rating": 4.0},
            {"dimension": "culture", "rating": 4.5, "comments": "Good fit"},
        ]
        sc = create_scorecard(
            db,
            interview_id=sample_interview.id,
            overall_rating=4.5,
            items=items,
        )
        assert sc.id is not None
        # Reload to get items
        loaded = get_scorecard(db, sc.id)
        assert loaded is not None
        assert len(loaded.items) == 3

    def test_create_with_no_items(self, db, sample_interview):
        sc = create_scorecard(db, interview_id=sample_interview.id, items=[])
        loaded = get_scorecard(db, sc.id)
        assert len(loaded.items) == 0


class TestGetScorecard:
    def test_get_by_id(self, db, sample_interview):
        sc = create_scorecard(db, interview_id=sample_interview.id, notes="Test")
        loaded = get_scorecard(db, sc.id)
        assert loaded is not None
        assert loaded.notes == "Test"

    def test_get_nonexistent(self, db):
        assert get_scorecard(db, uuid.uuid4()) is None


class TestGetScorecardByInterview:
    def test_get_existing(self, db, sample_interview):
        create_scorecard(db, interview_id=sample_interview.id, recommendation="yes")
        loaded = get_scorecard_by_interview(db, sample_interview.id)
        assert loaded is not None
        assert loaded.recommendation == "yes"

    def test_get_nonexistent(self, db):
        assert get_scorecard_by_interview(db, uuid.uuid4()) is None
