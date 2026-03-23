"""Tests for Candidates List & Candidate Detail functionality."""

import uuid
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock
from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.core.database import Base, get_db
from src.api import app
from src.models.candidate import Candidate
from src.models.job import Job
from src.models.application import Application
from src.models.interview import Interview
from src.models.scorecard import Scorecard, ScoreItem
from src.models.resume import Resume

# Use in-memory SQLite for tests
TEST_DATABASE_URL = "sqlite:///./test_candidates.db"
test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSession = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


def override_get_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    """Create tables before each test, drop after."""
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def db_session():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def sample_candidate(db_session):
    """Create a single candidate."""
    c = Candidate(name="Jane Doe", email="jane@example.com", phone="+1234567890")
    db_session.add(c)
    db_session.commit()
    db_session.refresh(c)
    return c


@pytest.fixture
def sample_job(db_session):
    """Create a sample job."""
    j = Job(title="Senior Engineer", description="Build things", status="open")
    db_session.add(j)
    db_session.commit()
    db_session.refresh(j)
    return j


@pytest.fixture
def sample_application(db_session, sample_candidate, sample_job):
    """Create an application linking candidate to job."""
    a = Application(
        job_id=sample_job.id,
        candidate_id=sample_candidate.id,
        stage="screening",
    )
    db_session.add(a)
    db_session.commit()
    db_session.refresh(a)
    return a


@pytest.fixture
def sample_interview(db_session, sample_application):
    """Create an interview for the application."""
    iv = Interview(
        application_id=sample_application.id,
        scheduled_at=datetime.now(timezone.utc) + timedelta(days=1),
        duration_minutes=45,
        status="scheduled",
        location="Zoom",
    )
    db_session.add(iv)
    db_session.commit()
    db_session.refresh(iv)
    return iv


@pytest.fixture
def sample_scorecard(db_session, sample_interview):
    """Create a scorecard with score items."""
    sc = Scorecard(
        interview_id=sample_interview.id,
        overall_rating=4.5,
        recommendation="strong_yes",
        notes="Excellent candidate",
    )
    db_session.add(sc)
    db_session.commit()
    db_session.refresh(sc)

    item1 = ScoreItem(scorecard_id=sc.id, dimension="technical", rating=4.5, comments="Strong")
    item2 = ScoreItem(scorecard_id=sc.id, dimension="communication", rating=5.0, comments="Great")
    db_session.add_all([item1, item2])
    db_session.commit()
    db_session.refresh(sc)
    return sc


class TestCandidatesList:
    """Tests for GET /api/candidates."""

    def test_list_empty(self):
        resp = client.get("/api/candidates")
        assert resp.status_code == 200
        data = resp.json()
        assert data["candidates"] == []
        assert data["total"] == 0

    def test_list_returns_candidates(self, sample_candidate):
        resp = client.get("/api/candidates")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["candidates"][0]["name"] == "Jane Doe"
        assert data["candidates"][0]["email"] == "jane@example.com"

    def test_search_by_name(self, sample_candidate, db_session):
        c2 = Candidate(name="Bob Smith", email="bob@example.com")
        db_session.add(c2)
        db_session.commit()

        resp = client.get("/api/candidates", params={"search": "jane"})
        data = resp.json()
        assert data["total"] == 1
        assert data["candidates"][0]["name"] == "Jane Doe"

    def test_search_by_email(self, sample_candidate):
        resp = client.get("/api/candidates", params={"search": "jane@"})
        data = resp.json()
        assert data["total"] == 1

    def test_filter_by_stage(self, sample_candidate, sample_application):
        resp = client.get("/api/candidates", params={"stage": "screening"})
        data = resp.json()
        assert data["total"] == 1

        resp = client.get("/api/candidates", params={"stage": "offer"})
        data = resp.json()
        assert data["total"] == 0

    def test_pagination(self, db_session):
        for i in range(5):
            db_session.add(Candidate(name=f"Candidate {i}", email=f"c{i}@test.com"))
        db_session.commit()

        resp = client.get("/api/candidates", params={"skip": 0, "limit": 2})
        data = resp.json()
        assert len(data["candidates"]) == 2
        assert data["total"] == 5


class TestCreateCandidate:
    """Tests for POST /api/candidates."""

    def test_create_success(self):
        resp = client.post("/api/candidates", json={
            "name": "Alice Wonder",
            "email": "alice@example.com",
            "phone": "+9876543210",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["name"] == "Alice Wonder"
        assert data["email"] == "alice@example.com"
        assert "id" in data

    def test_create_minimal(self):
        resp = client.post("/api/candidates", json={
            "name": "Bob",
            "email": "bob@example.com",
        })
        assert resp.status_code == 201
        assert resp.json()["phone"] is None

    def test_create_invalid_email(self):
        resp = client.post("/api/candidates", json={
            "name": "Bad",
            "email": "not-an-email",
        })
        assert resp.status_code == 422


class TestCandidateDetail:
    """Tests for GET /api/candidates/{id}."""

    def test_get_detail(self, sample_candidate):
        resp = client.get(f"/api/candidates/{sample_candidate.id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Jane Doe"
        assert data["email"] == "jane@example.com"
        assert "applications" in data
        assert "resumes" in data
        assert "interviews" in data
        assert "scorecards" in data

    def test_get_detail_with_application(self, sample_candidate, sample_application, sample_job):
        resp = client.get(f"/api/candidates/{sample_candidate.id}")
        data = resp.json()
        assert len(data["applications"]) == 1
        assert data["applications"][0]["stage"] == "screening"
        assert data["applications"][0]["job_title"] == "Senior Engineer"

    def test_get_detail_with_interviews_and_scorecards(
        self, sample_candidate, sample_application, sample_interview, sample_scorecard
    ):
        resp = client.get(f"/api/candidates/{sample_candidate.id}")
        data = resp.json()
        assert len(data["interviews"]) == 1
        assert data["interviews"][0]["status"] == "scheduled"
        assert len(data["interviews"][0]["scorecards"]) == 1
        assert len(data["scorecards"]) == 1
        sc = data["scorecards"][0]
        assert sc["recommendation"] == "strong_yes"
        assert len(sc["items"]) == 2

    def test_get_nonexistent(self):
        fake_id = uuid.uuid4()
        resp = client.get(f"/api/candidates/{fake_id}")
        assert resp.status_code == 404


class TestUpdateCandidate:
    """Tests for PUT /api/candidates/{id}."""

    def test_update_name(self, sample_candidate):
        resp = client.put(f"/api/candidates/{sample_candidate.id}", json={
            "name": "Jane Smith",
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "Jane Smith"

    def test_update_nonexistent(self):
        fake_id = uuid.uuid4()
        resp = client.put(f"/api/candidates/{fake_id}", json={"name": "Nobody"})
        assert resp.status_code == 404


class TestStageUpdate:
    """Tests for PATCH /api/candidates/{id}/stage."""

    def test_update_stage(self, sample_candidate, sample_application):
        resp = client.patch(f"/api/candidates/{sample_candidate.id}/stage", json={
            "stage": "interview",
        })
        assert resp.status_code == 200
        assert resp.json()["stage"] == "interview"

    def test_invalid_stage(self, sample_candidate, sample_application):
        resp = client.patch(f"/api/candidates/{sample_candidate.id}/stage", json={
            "stage": "invalid_stage",
        })
        assert resp.status_code == 400

    def test_no_application(self, sample_candidate):
        resp = client.patch(f"/api/candidates/{sample_candidate.id}/stage", json={
            "stage": "interview",
        })
        assert resp.status_code == 404


class TestResumeUploadDownload:
    """Tests for POST/GET /api/candidates/{id}/resume."""

    def test_upload_resume(self, sample_candidate, tmp_path):
        with patch("src.services.candidate_service.settings") as mock_settings:
            mock_settings.UPLOAD_DIR = str(tmp_path)
            mock_settings.MAX_UPLOAD_SIZE_MB = 10

            resp = client.post(
                f"/api/candidates/{sample_candidate.id}/resume",
                files={"file": ("resume.pdf", b"fake pdf content", "application/pdf")},
            )
            assert resp.status_code == 201
            data = resp.json()
            assert data["filename"] == "resume.pdf"
            assert data["mime_type"] == "application/pdf"

    def test_upload_invalid_type(self, sample_candidate):
        resp = client.post(
            f"/api/candidates/{sample_candidate.id}/resume",
            files={"file": ("photo.jpg", b"not a resume", "image/jpeg")},
        )
        assert resp.status_code == 400

    def test_download_no_resume(self, sample_candidate):
        resp = client.get(f"/api/candidates/{sample_candidate.id}/resume")
        assert resp.status_code == 404
