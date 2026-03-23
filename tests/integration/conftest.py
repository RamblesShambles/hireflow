"""Shared fixtures for HireFlow integration tests.

Provides an in-memory SQLite database, FastAPI TestClient, and helper
functions to create test entities across the full data model.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from src.api import app
from src.core.auth import create_access_token, get_current_user, hash_password
from src.core.database import Base, get_db
from src.models.application import Application
from src.models.candidate import Candidate
from src.models.interview import Interview
from src.models.job import Job
from src.models.scorecard import Scorecard, ScoreItem
from src.models.resume import Resume
from src.models.user import User


@pytest.fixture()
def db_engine():
    """Create an in-memory SQLite engine with all tables."""
    import src.models  # noqa: F401 — register models

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    # Enable foreign key enforcement for SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture()
def db_session(db_engine) -> Session:
    """Yield a database session bound to the in-memory engine."""
    TestSession = sessionmaker(bind=db_engine)
    session = TestSession()
    yield session
    session.close()


@pytest.fixture()
def test_user(db_session) -> User:
    """Create and return a test user in the database."""
    user = User(
        id=uuid.uuid4(),
        email="integrationtest@hireflow.dev",
        hashed_password=hash_password("testpassword123"),
        full_name="Integration Tester",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def auth_token(test_user) -> str:
    """Generate a valid JWT for the test user."""
    return create_access_token(test_user.id)


@pytest.fixture()
def client(db_engine, test_user, auth_token):
    """TestClient with database and auth overrides.

    All requests include a valid Bearer token so authenticated
    endpoints work without extra setup.
    """
    TestSession = sessionmaker(bind=db_engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    def override_auth():
        return test_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_auth

    test_client = TestClient(app)
    yield test_client

    app.dependency_overrides.clear()


@pytest.fixture()
def unauth_client(db_engine):
    """TestClient WITHOUT auth overrides (for testing auth flow)."""
    TestSession = sessionmaker(bind=db_engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    # Do NOT override get_current_user — auth is real
    app.dependency_overrides.pop(get_current_user, None)

    test_client = TestClient(app)
    yield test_client

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Helper factories for building entity chains
# ---------------------------------------------------------------------------

def make_job(db: Session, **kwargs) -> Job:
    defaults = {"title": "Test Engineer", "status": "open"}
    defaults.update(kwargs)
    job = Job(**defaults)
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def make_candidate(db: Session, **kwargs) -> Candidate:
    defaults = {
        "name": "Test Candidate",
        "email": f"candidate-{uuid.uuid4().hex[:8]}@test.com",
    }
    defaults.update(kwargs)
    c = Candidate(**defaults)
    db.add(c)
    db.commit()
    db.refresh(c)
    return c


def make_application(db: Session, job: Job, candidate: Candidate, **kwargs) -> Application:
    defaults = {"job_id": job.id, "candidate_id": candidate.id, "stage": "applied"}
    defaults.update(kwargs)
    a = Application(**defaults)
    db.add(a)
    db.commit()
    db.refresh(a)
    return a


def make_interview(db: Session, application: Application, **kwargs) -> Interview:
    defaults = {
        "application_id": application.id,
        "scheduled_at": datetime.now(timezone.utc) + timedelta(hours=24),
        "duration_minutes": 60,
        "status": "scheduled",
    }
    defaults.update(kwargs)
    iv = Interview(**defaults)
    db.add(iv)
    db.commit()
    db.refresh(iv)
    return iv
