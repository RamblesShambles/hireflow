"""Tests for HireFlow authentication: password hashing, JWT, and auth API."""

import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.core.database import Base, get_db
from src.api import app
from src.models.user import User


# --- Auth utility tests ---


class TestPasswordHashing:
    def test_hash_and_verify(self):
        from src.core.auth import hash_password, verify_password

        hashed = hash_password("mysecret")
        assert hashed != "mysecret"
        assert verify_password("mysecret", hashed) is True
        assert verify_password("wrong", hashed) is False

    def test_hash_is_unique(self):
        from src.core.auth import hash_password

        h1 = hash_password("same")
        h2 = hash_password("same")
        assert h1 != h2  # bcrypt uses random salt


class TestJWT:
    def test_create_and_decode_token(self):
        from src.core.auth import create_access_token, decode_token

        user_id = uuid.uuid4()
        token = create_access_token(user_id)
        payload = decode_token(token)
        assert payload["sub"] == str(user_id)
        assert "exp" in payload

    def test_decode_invalid_token(self):
        from src.core.auth import decode_token
        from fastapi import HTTPException

        with pytest.raises(HTTPException) as exc_info:
            decode_token("not.a.valid.token")
        assert exc_info.value.status_code == 401

    def test_decode_expired_token(self):
        import jwt as pyjwt
        from src.core.auth import decode_token, ALGORITHM
        from src.config import settings
        from fastapi import HTTPException
        from datetime import timedelta

        payload = {
            "sub": str(uuid.uuid4()),
            "exp": datetime.now(timezone.utc) - timedelta(hours=1),
        }
        token = pyjwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)
        with pytest.raises(HTTPException) as exc_info:
            decode_token(token)
        assert exc_info.value.status_code == 401


# --- Auth API tests ---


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
def client(db_engine):
    Session = sessionmaker(bind=db_engine)

    def override_get_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


class TestRegisterAPI:
    def test_register_success(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "new@example.com",
            "password": "secret123",
            "full_name": "New User",
        })
        assert resp.status_code == 201
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_register_duplicate_email(self, client):
        payload = {
            "email": "dup@example.com",
            "password": "secret123",
            "full_name": "User",
        }
        client.post("/api/auth/register", json=payload)
        resp = client.post("/api/auth/register", json=payload)
        assert resp.status_code == 409

    def test_register_short_password(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "x@example.com",
            "password": "short",
            "full_name": "User",
        })
        assert resp.status_code == 422

    def test_register_invalid_email(self, client):
        resp = client.post("/api/auth/register", json={
            "email": "not-email",
            "password": "secret123",
            "full_name": "User",
        })
        assert resp.status_code == 422


class TestLoginAPI:
    def test_login_success(self, client):
        # Register first
        client.post("/api/auth/register", json={
            "email": "login@example.com",
            "password": "secret123",
            "full_name": "Login User",
        })
        resp = client.post("/api/auth/login", json={
            "email": "login@example.com",
            "password": "secret123",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data

    def test_login_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "email": "wrong@example.com",
            "password": "secret123",
            "full_name": "User",
        })
        resp = client.post("/api/auth/login", json={
            "email": "wrong@example.com",
            "password": "badpassword",
        })
        assert resp.status_code == 401

    def test_login_nonexistent_user(self, client):
        resp = client.post("/api/auth/login", json={
            "email": "nobody@example.com",
            "password": "secret123",
        })
        assert resp.status_code == 401


class TestAuthenticatedEndpoints:
    def test_get_me(self, client):
        # Register and get token
        reg_resp = client.post("/api/auth/register", json={
            "email": "me@example.com",
            "password": "secret123",
            "full_name": "Me User",
        })
        token = reg_resp.json()["access_token"]

        resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "me@example.com"
        assert data["full_name"] == "Me User"

    def test_get_me_no_token(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 403

    def test_logout(self, client):
        reg_resp = client.post("/api/auth/register", json={
            "email": "logout@example.com",
            "password": "secret123",
            "full_name": "Logout User",
        })
        token = reg_resp.json()["access_token"]
        resp = client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
        assert resp.status_code == 200
