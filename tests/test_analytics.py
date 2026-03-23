"""Tests for HireFlow analytics service and API endpoints."""

import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src.api import app
from src.core.auth import get_current_user
from src.core.database import Base, get_db
from src.models import Application, Job
from src.models.user import User
from src.services.analytics import (
    PIPELINE_STAGES,
    get_candidate_sources,
    get_pipeline_funnel,
    get_time_to_hire,
)


# --- Fixtures ---


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _make_job(title: str = "Test Job", status: str = "open") -> Job:
    job = MagicMock(spec=Job)
    job.id = uuid.uuid4()
    job.title = title
    job.status = status
    return job


def _make_application(
    job_id: uuid.UUID,
    stage: str = "applied",
    days_ago: int = 10,
) -> Application:
    now = _utcnow()
    app = MagicMock(spec=Application)
    app.id = uuid.uuid4()
    app.job_id = job_id
    app.candidate_id = uuid.uuid4()
    app.stage = stage
    app.applied_at = now - timedelta(days=days_ago)
    app.updated_at = now - timedelta(days=max(0, days_ago - 5))
    return app


# --- Service unit tests using SQLite in-memory ---


@pytest.fixture()
def in_memory_db():
    """Create an in-memory SQLite database with all tables."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.pool import StaticPool

    # Import all models so they register with Base.metadata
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
def seeded_db(in_memory_db):
    """Seed the in-memory database with test data."""
    db = in_memory_db
    now = _utcnow()

    # Create jobs
    job1 = Job(
        id=uuid.uuid4(),
        title="Backend Engineer",
        status="open",
        created_at=now - timedelta(days=30),
        updated_at=now,
    )
    job2 = Job(
        id=uuid.uuid4(),
        title="Frontend Developer",
        status="open",
        created_at=now - timedelta(days=20),
        updated_at=now,
    )
    db.add_all([job1, job2])
    db.flush()

    # Create applications at various stages
    stages_job1 = ["applied", "screening", "interview", "hired", "applied"]
    for i, stage in enumerate(stages_job1):
        days = 30 - (i * 5)
        db.add(
            Application(
                id=uuid.uuid4(),
                job_id=job1.id,
                candidate_id=uuid.uuid4(),
                stage=stage,
                applied_at=now - timedelta(days=days),
                updated_at=now - timedelta(days=max(0, days - 5)),
            )
        )

    stages_job2 = ["applied", "phone_screen", "interview", "offer"]
    for i, stage in enumerate(stages_job2):
        days = 20 - (i * 4)
        db.add(
            Application(
                id=uuid.uuid4(),
                job_id=job2.id,
                candidate_id=uuid.uuid4(),
                stage=stage,
                applied_at=now - timedelta(days=days),
                updated_at=now - timedelta(days=max(0, days - 4)),
            )
        )

    db.commit()
    return db


class TestTimeToHire:
    def test_returns_list(self, seeded_db):
        result = get_time_to_hire(seeded_db)
        assert isinstance(result, list)
        assert len(result) == 2  # 2 open jobs

    def test_contains_required_keys(self, seeded_db):
        result = get_time_to_hire(seeded_db)
        for item in result:
            assert "job_id" in item
            assert "job_title" in item
            assert "avg_days" in item
            assert "hired_count" in item

    def test_hired_count_correct(self, seeded_db):
        result = get_time_to_hire(seeded_db)
        backend = next(r for r in result if r["job_title"] == "Backend Engineer")
        assert backend["hired_count"] == 1

    def test_empty_db_returns_empty(self, in_memory_db):
        result = get_time_to_hire(in_memory_db)
        assert result == []


class TestCandidateSources:
    def test_returns_list(self, seeded_db):
        result = get_candidate_sources(seeded_db)
        assert isinstance(result, list)
        assert len(result) > 0

    def test_percentages_sum_to_100(self, seeded_db):
        result = get_candidate_sources(seeded_db)
        total_pct = sum(item["percentage"] for item in result)
        assert abs(total_pct - 100.0) < 1.0  # Allow rounding error

    def test_contains_required_keys(self, seeded_db):
        result = get_candidate_sources(seeded_db)
        for item in result:
            assert "source" in item
            assert "count" in item
            assert "percentage" in item

    def test_empty_db_returns_empty(self, in_memory_db):
        result = get_candidate_sources(in_memory_db)
        assert result == []


class TestPipelineFunnel:
    def test_returns_all_stages(self, seeded_db):
        result = get_pipeline_funnel(seeded_db)
        assert isinstance(result, list)
        assert len(result) == len(PIPELINE_STAGES)

    def test_funnel_is_decreasing(self, seeded_db):
        result = get_pipeline_funnel(seeded_db)
        counts = [item["count"] for item in result]
        # Each stage should have <= the previous stage count
        for i in range(1, len(counts)):
            assert counts[i] <= counts[i - 1]

    def test_first_stage_is_100_percent(self, seeded_db):
        result = get_pipeline_funnel(seeded_db)
        assert result[0]["conversion_rate"] == 100.0

    def test_contains_required_keys(self, seeded_db):
        result = get_pipeline_funnel(seeded_db)
        for item in result:
            assert "stage" in item
            assert "count" in item
            assert "conversion_rate" in item

    def test_empty_db_returns_empty(self, in_memory_db):
        result = get_pipeline_funnel(in_memory_db)
        assert result == []


# --- API endpoint tests ---


@pytest.fixture()
def client(seeded_db):
    """FastAPI test client with seeded database and bypassed auth."""
    mock_user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_password="hashed",
        full_name="Test User",
    )

    def _override_get_db():
        yield seeded_db

    def _override_get_current_user():
        return mock_user

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_current_user
    yield TestClient(app)
    app.dependency_overrides.clear()


class TestAnalyticsAPI:
    def test_time_to_hire_endpoint(self, client):
        resp = client.get("/api/analytics/time-to-hire")
        assert resp.status_code == 200
        body = resp.json()
        assert "data" in body
        assert isinstance(body["data"], list)

    def test_pipeline_endpoint(self, client):
        resp = client.get("/api/analytics/pipeline")
        assert resp.status_code == 200
        body = resp.json()
        assert "data" in body
        assert len(body["data"]) == len(PIPELINE_STAGES)

    def test_sources_endpoint(self, client):
        resp = client.get("/api/analytics/sources")
        assert resp.status_code == 200
        body = resp.json()
        assert "data" in body
        assert isinstance(body["data"], list)

    def test_summary_endpoint(self, client):
        resp = client.get("/api/analytics/summary")
        assert resp.status_code == 200
        body = resp.json()
        assert "time_to_hire" in body
        assert "candidate_sources" in body
        assert "pipeline_funnel" in body

    def test_health_endpoint(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"
