"""Shared fixtures for HireFlow E2E tests.

Provides a fresh in-memory SQLite database per test, an authenticated
TestClient, and helper functions to build full entity chains through the API.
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
from src.models.user import User


@pytest.fixture()
def db_engine():
    """In-memory SQLite engine with all tables created."""
    import src.models  # noqa: F401

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture()
def db_session(db_engine) -> Session:
    TestSession = sessionmaker(bind=db_engine)
    session = TestSession()
    yield session
    session.close()


@pytest.fixture()
def test_user(db_session) -> User:
    user = User(
        id=uuid.uuid4(),
        email="e2e@hireflow.dev",
        hashed_password=hash_password("e2epassword123"),
        full_name="E2E Tester",
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def auth_token(test_user) -> str:
    return create_access_token(test_user.id)


@pytest.fixture()
def client(db_engine, test_user, auth_token):
    """Authenticated TestClient — all requests bypass auth via dependency override."""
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
    """TestClient without auth override — for testing real auth flow."""
    TestSession = sessionmaker(bind=db_engine)

    def override_get_db():
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides.pop(get_current_user, None)

    test_client = TestClient(app)
    yield test_client

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# API helpers — create entities via HTTP for true end-to-end validation
# ---------------------------------------------------------------------------

def api_create_job(client: TestClient, **overrides) -> dict:
    """POST /api/jobs and return the response JSON."""
    payload = {
        "title": overrides.get("title", "Test Engineer"),
        "description": overrides.get("description", "A testing role"),
        "requirements": overrides.get("requirements", "pytest experience"),
        "status": overrides.get("status", "open"),
    }
    payload.update(overrides)
    resp = client.post("/api/jobs", json=payload)
    assert resp.status_code == 201, f"Job creation failed: {resp.text}"
    return resp.json()


def api_create_candidate(client: TestClient, **overrides) -> dict:
    """POST /api/candidates and return the response JSON."""
    payload = {
        "name": overrides.get("name", "Jane Doe"),
        "email": overrides.get("email", f"jane-{uuid.uuid4().hex[:6]}@test.com"),
        "phone": overrides.get("phone", "+1-555-0000"),
    }
    payload.update(overrides)
    resp = client.post("/api/candidates", json=payload)
    assert resp.status_code == 201, f"Candidate creation failed: {resp.text}"
    return resp.json()


def api_seed(client: TestClient) -> dict:
    """POST /api/seed to populate the database with sample data."""
    resp = client.post("/api/seed")
    assert resp.status_code == 200, f"Seed failed: {resp.text}"
    return resp.json()
