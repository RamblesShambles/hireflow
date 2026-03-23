"""Tests for candidate service business logic."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.core.database import Base
from src.models.candidate import Candidate
from src.models.job import Job
from src.models.application import Application
from src.services.candidate_service import (
    VALID_STAGES,
    VALID_SOURCES,
    create_candidate,
    get_candidate,
    list_candidates,
    update_candidate,
    update_candidate_stage,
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
def sample_candidate(db):
    return create_candidate(db, name="Alice", email="alice@test.com", phone="+1234")


@pytest.fixture()
def sample_job(db):
    job = Job(title="Dev", status="open")
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


@pytest.fixture()
def sample_application(db, sample_candidate, sample_job):
    app = Application(
        job_id=sample_job.id,
        candidate_id=sample_candidate.id,
        stage="applied",
    )
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


class TestConstants:
    def test_valid_stages(self):
        assert len(VALID_STAGES) == 8
        assert "applied" in VALID_STAGES
        assert "hired" in VALID_STAGES

    def test_valid_sources(self):
        assert "direct" in VALID_SOURCES
        assert "linkedin" in VALID_SOURCES


class TestCreateCandidate:
    def test_create_with_phone(self, db):
        c = create_candidate(db, name="Bob", email="bob@test.com", phone="+5555")
        assert c.id is not None
        assert c.name == "Bob"
        assert c.phone == "+5555"

    def test_create_without_phone(self, db):
        c = create_candidate(db, name="Carol", email="carol@test.com")
        assert c.phone is None


class TestListCandidates:
    def test_list_empty(self, db):
        candidates, total = list_candidates(db)
        assert candidates == []
        assert total == 0

    def test_list_all(self, db, sample_candidate):
        candidates, total = list_candidates(db)
        assert total == 1
        assert candidates[0].name == "Alice"

    def test_search_name(self, db, sample_candidate):
        create_candidate(db, name="Bob", email="bob@test.com")
        candidates, total = list_candidates(db, search="alice")
        assert total == 1

    def test_search_email(self, db, sample_candidate):
        candidates, total = list_candidates(db, search="alice@")
        assert total == 1

    def test_filter_by_stage(self, db, sample_candidate, sample_application):
        candidates, total = list_candidates(db, stage="applied")
        assert total == 1

        candidates, total = list_candidates(db, stage="offer")
        assert total == 0

    def test_pagination(self, db):
        for i in range(5):
            create_candidate(db, name=f"C{i}", email=f"c{i}@test.com")
        candidates, total = list_candidates(db, skip=0, limit=2)
        assert total == 5
        assert len(candidates) == 2


class TestUpdateCandidate:
    def test_update_name(self, db, sample_candidate):
        updated = update_candidate(db, sample_candidate.id, name="Alice Smith")
        assert updated.name == "Alice Smith"

    def test_update_email(self, db, sample_candidate):
        updated = update_candidate(db, sample_candidate.id, email="new@test.com")
        assert updated.email == "new@test.com"

    def test_update_nonexistent(self, db):
        result = update_candidate(db, uuid.uuid4(), name="X")
        assert result is None

    def test_update_preserves_unchanged(self, db, sample_candidate):
        updated = update_candidate(db, sample_candidate.id, name="New Name")
        assert updated.email == "alice@test.com"
        assert updated.phone == "+1234"


class TestUpdateCandidateStage:
    def test_move_stage(self, db, sample_candidate, sample_application):
        result = update_candidate_stage(db, sample_candidate.id, "screening")
        assert result is not None
        assert result.stage == "screening"

    def test_invalid_stage(self, db, sample_candidate, sample_application):
        with pytest.raises(ValueError, match="Invalid stage"):
            update_candidate_stage(db, sample_candidate.id, "invalid")

    def test_no_application(self, db, sample_candidate):
        result = update_candidate_stage(db, sample_candidate.id, "screening")
        assert result is None

    def test_specific_application_id(self, db, sample_candidate, sample_job, sample_application):
        result = update_candidate_stage(
            db, sample_candidate.id, "interview", application_id=sample_application.id
        )
        assert result is not None
        assert result.stage == "interview"
