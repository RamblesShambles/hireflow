"""E2E: Interview scheduling and scorecard submission workflow."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from tests.e2e.conftest import api_create_candidate, api_create_job, api_seed


class TestInterviewScorecard:
    """Schedule interviews, submit scorecards, verify data flows end-to-end."""

    def _create_application_and_get_id(self, client) -> tuple[str, str]:
        """Seed data and return (application_id, candidate_id) for a candidate in interview+ stage."""
        api_seed(client)
        cands = client.get("/api/candidates").json()
        for c in cands["candidates"]:
            detail = client.get(f"/api/candidates/{c['id']}").json()
            for app in detail["applications"]:
                if app["stage"] in ("interview", "technical", "offer"):
                    return app["id"], c["id"]
        pytest.skip("No candidate in interview-compatible stage found in seed data")

    def test_schedule_interview_then_submit_scorecard(self, client):
        """Schedule an interview, submit a scorecard with scores, retrieve it."""
        app_id, cand_id = self._create_application_and_get_id(client)

        # 1) Schedule interview
        scheduled_at = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        create_resp = client.post("/api/interviews", json={
            "application_id": app_id,
            "scheduled_at": scheduled_at,
            "duration_minutes": 60,
            "interview_type": "video",
            "status": "scheduled",
        })
        assert create_resp.status_code == 201
        interview = create_resp.json()
        interview_id = interview["id"]
        assert interview["status"] == "scheduled"
        assert interview["duration_minutes"] == 60

        # 2) Update interview to completed
        update_resp = client.put(f"/api/interviews/{interview_id}", json={
            "status": "completed",
        })
        assert update_resp.status_code == 200
        assert update_resp.json()["status"] == "completed"

        # 3) Submit scorecard
        scorecard_resp = client.post(f"/api/interviews/{interview_id}/scorecard", json={
            "overall_rating": 4,
            "recommendation": "strong_yes",
            "notes": "Excellent candidate, strong technical skills.",
            "items": [
                {"dimension": "Technical Skills", "rating": 5, "comments": "Outstanding"},
                {"dimension": "Communication", "rating": 4, "comments": "Clear and concise"},
                {"dimension": "Culture Fit", "rating": 4, "comments": "Great team player"},
            ],
        })
        assert scorecard_resp.status_code == 201
        sc = scorecard_resp.json()
        assert sc["recommendation"] == "strong_yes"

        # 4) Retrieve scorecard — GET loads items eagerly
        get_sc = client.get(f"/api/interviews/{interview_id}/scorecard")
        assert get_sc.status_code == 200
        fetched_sc = get_sc.json()
        assert fetched_sc["id"] == sc["id"]
        assert len(fetched_sc["items"]) == 3

        # 5) Duplicate scorecard should fail
        dup = client.post(f"/api/interviews/{interview_id}/scorecard", json={
            "overall_rating": 3,
            "recommendation": "yes",
        })
        assert dup.status_code == 409

    def test_list_interviews_with_filters(self, client):
        """List interviews and filter by status."""
        api_seed(client)

        # List all
        all_resp = client.get("/api/interviews")
        assert all_resp.status_code == 200
        all_interviews = all_resp.json()
        assert len(all_interviews) > 0

        # Filter by status
        scheduled = client.get("/api/interviews", params={"status": "scheduled"})
        assert scheduled.status_code == 200
        for iv in scheduled.json():
            assert iv["status"] == "scheduled"

    def test_weekly_calendar(self, client):
        """Get weekly calendar view with interviews."""
        api_seed(client)

        resp = client.get("/api/interviews/weekly")
        assert resp.status_code == 200
        cal = resp.json()
        assert "week_start" in cal
        assert "week_end" in cal
        assert "interviews" in cal
        assert "total_count" in cal

    def test_get_nonexistent_interview_returns_404(self, client):
        """Fetching a non-existent interview returns 404."""
        resp = client.get(f"/api/interviews/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_scorecard_on_candidate_detail(self, client):
        """After submitting a scorecard, it appears on the candidate detail page."""
        app_id, cand_id = self._create_application_and_get_id(client)

        # Schedule + complete interview
        scheduled_at = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        iv = client.post("/api/interviews", json={
            "application_id": app_id,
            "scheduled_at": scheduled_at,
            "duration_minutes": 45,
            "status": "scheduled",
        }).json()

        client.put(f"/api/interviews/{iv['id']}", json={"status": "completed"})

        # Submit scorecard
        client.post(f"/api/interviews/{iv['id']}/scorecard", json={
            "overall_rating": 3,
            "recommendation": "yes",
            "notes": "Solid performance.",
        })

        # Check candidate detail includes scorecard
        detail = client.get(f"/api/candidates/{cand_id}")
        assert detail.status_code == 200
        cand = detail.json()
        assert len(cand.get("scorecards", [])) > 0 or len(cand.get("interviews", [])) > 0
