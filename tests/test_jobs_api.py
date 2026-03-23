"""Tests for the Jobs API endpoints."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.api import app
from src.core.auth import get_current_user
from src.core.database import Base, get_db
from src.models.user import User
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application


@pytest.fixture()
def db_engine():
    import src.models  # noqa: F401
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture()
def db_session(db_engine):
    Session = sessionmaker(bind=db_engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture()
def client(db_engine):
    Session = sessionmaker(bind=db_engine)
    mock_user = User(
        id=uuid.uuid4(),
        email="test@example.com",
        hashed_password="hashed",
        full_name="Test User",
    )

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    def override_auth():
        return mock_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_auth
    yield TestClient(app)
    app.dependency_overrides.clear()


class TestListJobs:
    def test_list_empty(self, client):
        resp = client.get("/api/jobs")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_returns_jobs(self, client, db_session):
        db_session.add(Job(title="Engineer", status="open"))
        db_session.commit()
        resp = client.get("/api/jobs")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["title"] == "Engineer"

    def test_list_filter_by_status(self, client, db_session):
        db_session.add(Job(title="Open Job", status="open"))
        db_session.add(Job(title="Draft Job", status="draft"))
        db_session.commit()
        resp = client.get("/api/jobs", params={"status": "open"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["title"] == "Open Job"

    def test_list_search(self, client, db_session):
        db_session.add(Job(title="Backend Dev", status="open"))
        db_session.add(Job(title="Frontend Dev", status="open"))
        db_session.commit()
        resp = client.get("/api/jobs", params={"search": "backend"})
        data = resp.json()
        assert len(data) == 1
        assert data[0]["title"] == "Backend Dev"


class TestCreateJob:
    def test_create_success(self, client):
        resp = client.post("/api/jobs", json={
            "title": "New Role",
            "description": "Great opportunity",
            "status": "open",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert data["title"] == "New Role"
        assert data["status"] == "open"
        assert "id" in data

    def test_create_minimal(self, client):
        resp = client.post("/api/jobs", json={"title": "Minimal Job"})
        assert resp.status_code == 201
        assert resp.json()["status"] == "draft"

    def test_create_missing_title(self, client):
        resp = client.post("/api/jobs", json={"description": "No title"})
        assert resp.status_code == 422


class TestGetJob:
    def test_get_existing(self, client, db_session):
        job = Job(title="Test Job", status="open")
        db_session.add(job)
        db_session.commit()
        db_session.refresh(job)
        resp = client.get(f"/api/jobs/{job.id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Test Job"
        assert "pipeline" in data

    def test_get_nonexistent(self, client):
        resp = client.get(f"/api/jobs/{uuid.uuid4()}")
        assert resp.status_code == 404


class TestUpdateJob:
    def test_update_success(self, client, db_session):
        job = Job(title="Old Title", status="draft")
        db_session.add(job)
        db_session.commit()
        db_session.refresh(job)
        resp = client.put(f"/api/jobs/{job.id}", json={
            "title": "New Title",
            "status": "open",
        })
        assert resp.status_code == 200
        assert resp.json()["title"] == "New Title"
        assert resp.json()["status"] == "open"

    def test_update_nonexistent(self, client):
        resp = client.put(f"/api/jobs/{uuid.uuid4()}", json={"title": "X"})
        assert resp.status_code == 404


class TestDeleteJob:
    def test_delete_success(self, client, db_session):
        job = Job(title="To Delete", status="draft")
        db_session.add(job)
        db_session.commit()
        db_session.refresh(job)
        resp = client.delete(f"/api/jobs/{job.id}")
        assert resp.status_code == 204

    def test_delete_nonexistent(self, client):
        resp = client.delete(f"/api/jobs/{uuid.uuid4()}")
        assert resp.status_code == 404


class TestPipelineMove:
    def test_move_stage(self, client, db_session):
        job = Job(title="Dev", status="open")
        db_session.add(job)
        db_session.flush()
        candidate = Candidate(name="Alice", email="alice@test.com")
        db_session.add(candidate)
        db_session.flush()
        app_obj = Application(job_id=job.id, candidate_id=candidate.id, stage="applied")
        db_session.add(app_obj)
        db_session.commit()
        db_session.refresh(app_obj)

        resp = client.patch(f"/api/jobs/{job.id}/pipeline/move", json={
            "application_id": str(app_obj.id),
            "new_stage": "screening",
        })
        assert resp.status_code == 200
        assert resp.json()["new_stage"] == "screening"

    def test_move_invalid_stage(self, client, db_session):
        job = Job(title="Dev", status="open")
        db_session.add(job)
        db_session.flush()
        candidate = Candidate(name="Bob", email="bob@test.com")
        db_session.add(candidate)
        db_session.flush()
        app_obj = Application(job_id=job.id, candidate_id=candidate.id, stage="applied")
        db_session.add(app_obj)
        db_session.commit()
        db_session.refresh(app_obj)

        resp = client.patch(f"/api/jobs/{job.id}/pipeline/move", json={
            "application_id": str(app_obj.id),
            "new_stage": "nonexistent",
        })
        assert resp.status_code == 400

    def test_move_wrong_job(self, client, db_session):
        job1 = Job(title="Job 1", status="open")
        job2 = Job(title="Job 2", status="open")
        db_session.add_all([job1, job2])
        db_session.flush()
        candidate = Candidate(name="C", email="c@test.com")
        db_session.add(candidate)
        db_session.flush()
        app_obj = Application(job_id=job1.id, candidate_id=candidate.id, stage="applied")
        db_session.add(app_obj)
        db_session.commit()
        db_session.refresh(app_obj)

        resp = client.patch(f"/api/jobs/{job2.id}/pipeline/move", json={
            "application_id": str(app_obj.id),
            "new_stage": "screening",
        })
        assert resp.status_code == 400
