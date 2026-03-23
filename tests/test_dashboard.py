"""Tests for the dashboard API endpoints."""

import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create a test client with mocked database."""
    with patch("src.core.database.engine"):
        from src.api import app
        return TestClient(app)


class TestDashboardSummary:
    def test_summary_endpoint_returns_four_metrics(self, client):
        with patch("src.api.dashboard.get_db") as mock_get_db:
            mock_db = MagicMock()
            mock_db.query.return_value.filter.return_value.scalar.return_value = 3
            mock_db.query.return_value.scalar.return_value = 15
            mock_get_db.return_value = iter([mock_db])

            response = client.get("/api/dashboard/summary")
            assert response.status_code == 200
            data = response.json()
            assert "open_jobs" in data
            assert "total_candidates" in data
            assert "interviews_today" in data
            assert "offers_pending" in data

    def test_summary_values_are_integers(self, client):
        with patch("src.api.dashboard.get_db") as mock_get_db:
            mock_db = MagicMock()
            mock_db.query.return_value.filter.return_value.scalar.return_value = 0
            mock_db.query.return_value.scalar.return_value = 0
            mock_get_db.return_value = iter([mock_db])

            response = client.get("/api/dashboard/summary")
            data = response.json()
            for key in ("open_jobs", "total_candidates", "interviews_today", "offers_pending"):
                assert isinstance(data[key], int)


class TestDashboardFunnel:
    def test_funnel_returns_all_stages(self, client):
        with patch("src.api.dashboard.get_db") as mock_get_db:
            mock_db = MagicMock()
            mock_db.query.return_value.group_by.return_value.all.return_value = [
                ("applied", 5),
                ("screening", 3),
                ("interview", 2),
            ]
            mock_get_db.return_value = iter([mock_db])

            response = client.get("/api/dashboard/funnel")
            assert response.status_code == 200
            data = response.json()
            assert "funnel" in data
            stages = [s["stage"] for s in data["funnel"]]
            assert "Applied" in stages
            assert "Screening" in stages
            assert "Hired" in stages


class TestDashboardActivity:
    def test_activity_endpoint_returns_list(self, client):
        with patch("src.api.dashboard.get_db") as mock_get_db:
            mock_db = MagicMock()
            mock_db.query.return_value.join.return_value.join.return_value.order_by.return_value.limit.return_value.all.return_value = []
            mock_get_db.return_value = iter([mock_db])

            response = client.get("/api/dashboard/activity")
            assert response.status_code == 200
            data = response.json()
            assert "activities" in data
            assert isinstance(data["activities"], list)


class TestHealthCheck:
    def test_health_returns_ok(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
