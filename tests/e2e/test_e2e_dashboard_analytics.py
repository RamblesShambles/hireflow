"""E2E: Dashboard summary and analytics endpoints after seeding data."""

import pytest
from tests.e2e.conftest import api_seed


class TestDashboardAnalytics:
    """Verify dashboard cards and analytics data reflect seeded state."""

    def test_dashboard_summary_after_seed(self, client):
        """Dashboard summary cards return correct counts after seeding."""
        seed = api_seed(client)
        assert seed["seeded"] is True

        resp = client.get("/api/dashboard/summary")
        assert resp.status_code == 200
        summary = resp.json()

        assert "open_jobs" in summary
        assert "total_candidates" in summary
        assert "interviews_today" in summary
        assert "offers_pending" in summary

        # Seed creates 3 open jobs and 15 candidates
        assert summary["open_jobs"] == 3
        assert summary["total_candidates"] == 15
        assert summary["offers_pending"] >= 1  # Carol is at offer stage

    def test_activity_feed(self, client):
        """Activity feed returns recent application events."""
        api_seed(client)

        resp = client.get("/api/dashboard/activity")
        assert resp.status_code == 200
        data = resp.json()
        assert "activities" in data
        assert len(data["activities"]) > 0

        # Each activity has required fields
        activity = data["activities"][0]
        assert "candidate_name" in activity
        assert "job_title" in activity
        assert "stage" in activity
        assert "timestamp" in activity

    def test_hiring_funnel(self, client):
        """Funnel chart data includes all pipeline stages with counts."""
        api_seed(client)

        resp = client.get("/api/dashboard/funnel")
        assert resp.status_code == 200
        data = resp.json()
        assert "funnel" in data

        stages = [item["stage"] for item in data["funnel"]]
        assert "Applied" in stages
        assert "Screening" in stages
        assert "Interview" in stages
        assert "Hired" in stages
        assert "Rejected" in stages

        # Total should match seeded applications
        total = sum(item["count"] for item in data["funnel"])
        assert total == 15

    def test_analytics_pipeline(self, client):
        """Pipeline analytics returns funnel conversion data."""
        api_seed(client)

        resp = client.get("/api/analytics/pipeline")
        assert resp.status_code == 200
        assert "data" in resp.json()

    def test_analytics_time_to_hire(self, client):
        """Time-to-hire analytics returns data (may be empty if no hires)."""
        api_seed(client)

        resp = client.get("/api/analytics/time-to-hire")
        assert resp.status_code == 200
        assert "data" in resp.json()

    def test_analytics_sources(self, client):
        """Source distribution analytics endpoint returns data."""
        api_seed(client)

        resp = client.get("/api/analytics/sources")
        assert resp.status_code == 200
        assert "data" in resp.json()

    def test_analytics_summary_all_in_one(self, client):
        """Summary endpoint bundles all analytics into one response."""
        api_seed(client)

        resp = client.get("/api/analytics/summary")
        assert resp.status_code == 200
        data = resp.json()
        # Should contain combined analytics data
        assert isinstance(data, dict)

    def test_empty_dashboard_before_seed(self, client):
        """Dashboard returns zero counts when database is empty."""
        resp = client.get("/api/dashboard/summary")
        assert resp.status_code == 200
        summary = resp.json()
        assert summary["open_jobs"] == 0
        assert summary["total_candidates"] == 0
        assert summary["interviews_today"] == 0
        assert summary["offers_pending"] == 0

    def test_seed_is_idempotent(self, client):
        """Running seed twice produces the same result (clears + repopulates)."""
        seed1 = api_seed(client)
        seed2 = api_seed(client)

        assert seed1["jobs"] == seed2["jobs"]
        assert seed1["candidates"] == seed2["candidates"]
        assert seed1["applications"] == seed2["applications"]

        # Verify counts haven't doubled
        summary = client.get("/api/dashboard/summary").json()
        assert summary["total_candidates"] == 15
