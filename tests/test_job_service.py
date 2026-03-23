"""Tests for job service CRUD operations."""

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
from src.services.job_service import (
    PIPELINE_STAGES,
    VALID_STATUSES,
    create_job,
    delete_job,
    get_job,
    get_job_with_pipeline,
    list_jobs,
    move_application_stage,
    update_job,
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
def sample_job(db):
    job = create_job(db, data={"title": "Engineer", "status": "open", "description": "Build things"})
    return job


@pytest.fixture()
def sample_candidate(db):
    c = Candidate(name="Alice", email="alice@test.com")
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


@pytest.fixture()
def sample_application(db, sample_job, sample_candidate):
    app = Application(job_id=sample_job.id, candidate_id=sample_candidate.id, stage="applied")
    db.add(app)
    db.commit()
    db.refresh(app)
    return app


class TestConstants:
    def test_valid_statuses(self):
        assert "draft" in VALID_STATUSES
        assert "open" in VALID_STATUSES
        assert "closed" in VALID_STATUSES
        assert "on_hold" in VALID_STATUSES

    def test_pipeline_stages(self):
        assert "applied" in PIPELINE_STAGES
        assert "hired" in PIPELINE_STAGES
        assert "rejected" in PIPELINE_STAGES
        assert len(PIPELINE_STAGES) == 8


class TestCreateJob:
    def test_create_basic(self, db):
        job = create_job(db, data={"title": "Dev"})
        assert job.id is not None
        assert job.title == "Dev"
        assert job.status == "draft"

    def test_create_with_all_fields(self, db):
        job = create_job(db, data={
            "title": "Senior Dev",
            "description": "Build APIs",
            "requirements": "5+ years Python",
            "status": "open",
        })
        assert job.title == "Senior Dev"
        assert job.description == "Build APIs"
        assert job.status == "open"


class TestGetJob:
    def test_get_existing(self, db, sample_job):
        job = get_job(db, sample_job.id)
        assert job is not None
        assert job.title == "Engineer"

    def test_get_nonexistent(self, db):
        result = get_job(db, uuid.uuid4())
        assert result is None


class TestListJobs:
    def test_list_empty(self, db):
        jobs, total = list_jobs(db)
        assert jobs == []
        assert total == 0

    def test_list_all(self, db, sample_job):
        jobs, total = list_jobs(db)
        assert total == 1
        assert jobs[0]["title"] == "Engineer"
        assert "application_count" in jobs[0]

    def test_list_filter_status(self, db, sample_job):
        create_job(db, data={"title": "Draft Job", "status": "draft"})
        jobs, total = list_jobs(db, status="open")
        assert total == 1
        assert jobs[0]["title"] == "Engineer"

    def test_list_search(self, db, sample_job):
        create_job(db, data={"title": "Designer"})
        jobs, total = list_jobs(db, search="engi")
        assert total == 1
        assert jobs[0]["title"] == "Engineer"

    def test_list_pagination(self, db):
        for i in range(5):
            create_job(db, data={"title": f"Job {i}"})
        jobs, total = list_jobs(db, skip=0, limit=2)
        assert total == 5
        assert len(jobs) == 2

    def test_list_with_application_count(self, db, sample_job, sample_application):
        jobs, _ = list_jobs(db)
        assert jobs[0]["application_count"] == 1


class TestUpdateJob:
    def test_update_title(self, db, sample_job):
        updated = update_job(db, sample_job.id, data={"title": "Senior Engineer"})
        assert updated is not None
        assert updated.title == "Senior Engineer"

    def test_update_nonexistent(self, db):
        result = update_job(db, uuid.uuid4(), data={"title": "X"})
        assert result is None

    def test_update_ignores_none(self, db, sample_job):
        updated = update_job(db, sample_job.id, data={"title": None, "status": "closed"})
        assert updated.title == "Engineer"  # unchanged
        assert updated.status == "closed"


class TestDeleteJob:
    def test_delete_existing(self, db, sample_job):
        assert delete_job(db, sample_job.id) is True
        assert get_job(db, sample_job.id) is None

    def test_delete_nonexistent(self, db):
        assert delete_job(db, uuid.uuid4()) is False


class TestGetJobWithPipeline:
    def test_pipeline_has_all_stages(self, db, sample_job):
        result = get_job_with_pipeline(db, sample_job.id)
        assert result is not None
        assert "pipeline" in result
        for stage in PIPELINE_STAGES:
            assert stage in result["pipeline"]

    def test_pipeline_contains_candidates(self, db, sample_job, sample_application):
        result = get_job_with_pipeline(db, sample_job.id)
        assert result["application_count"] == 1
        assert len(result["pipeline"]["applied"]) == 1
        card = result["pipeline"]["applied"][0]
        assert card["name"] == "Alice"

    def test_pipeline_nonexistent_job(self, db):
        result = get_job_with_pipeline(db, uuid.uuid4())
        assert result is None


class TestMoveApplicationStage:
    def test_move_valid(self, db, sample_application):
        result = move_application_stage(db, sample_application.id, "screening")
        assert result is not None
        assert result.stage == "screening"

    def test_move_invalid_stage(self, db, sample_application):
        with pytest.raises(ValueError, match="Invalid stage"):
            move_application_stage(db, sample_application.id, "nonexistent")

    def test_move_nonexistent_application(self, db):
        result = move_application_stage(db, uuid.uuid4(), "screening")
        assert result is None
