"""E2E: User registration, login, profile access, and logout."""

import pytest


class TestAuthFlow:
    """Complete authentication lifecycle through the API."""

    def test_register_then_login_then_profile(self, unauth_client):
        """Register a new user, login with those credentials, fetch profile."""
        # 1) Register
        reg = unauth_client.post("/api/auth/register", json={
            "email": "newuser@hireflow.dev",
            "password": "securepass123",
            "full_name": "New User",
        })
        assert reg.status_code == 201
        token_data = reg.json()
        assert "access_token" in token_data
        assert token_data["token_type"] == "bearer"

        # 2) Login with same credentials
        login = unauth_client.post("/api/auth/login", json={
            "email": "newuser@hireflow.dev",
            "password": "securepass123",
        })
        assert login.status_code == 200
        login_token = login.json()["access_token"]
        assert login_token  # non-empty

        # 3) Access profile with token
        headers = {"Authorization": f"Bearer {login_token}"}
        me = unauth_client.get("/api/auth/me", headers=headers)
        assert me.status_code == 200
        profile = me.json()
        assert profile["email"] == "newuser@hireflow.dev"
        assert profile["full_name"] == "New User"

        # 4) Logout
        logout = unauth_client.post("/api/auth/logout", headers=headers)
        assert logout.status_code == 200

    def test_register_duplicate_email(self, unauth_client):
        """Registering with the same email twice returns 409."""
        payload = {
            "email": "dup@hireflow.dev",
            "password": "password123",
            "full_name": "First User",
        }
        r1 = unauth_client.post("/api/auth/register", json=payload)
        assert r1.status_code == 201

        r2 = unauth_client.post("/api/auth/register", json=payload)
        assert r2.status_code == 409

    def test_login_wrong_password(self, unauth_client):
        """Login with wrong password returns 401."""
        unauth_client.post("/api/auth/register", json={
            "email": "wrongpw@hireflow.dev",
            "password": "correctpassword",
            "full_name": "PW Test",
        })
        login = unauth_client.post("/api/auth/login", json={
            "email": "wrongpw@hireflow.dev",
            "password": "wrongpassword",
        })
        assert login.status_code == 401

    def test_login_nonexistent_user(self, unauth_client):
        """Login for a user that doesn't exist returns 401."""
        login = unauth_client.post("/api/auth/login", json={
            "email": "ghost@hireflow.dev",
            "password": "doesntmatter",
        })
        assert login.status_code == 401

    def test_protected_endpoint_without_token(self, unauth_client):
        """Accessing a protected endpoint without auth returns 401/403."""
        resp = unauth_client.get("/api/auth/me")
        assert resp.status_code in (401, 403)
