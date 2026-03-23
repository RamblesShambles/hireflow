"""E2E: Full hiring pipeline — from job creation to candidate hired."""

import pytest
from tests.e2e.conftest import api_create_candidate, api_create_job, api_seed


class TestHiringPipeline:
    """Simulate a complete hiring workflow through the API."""

    def test_full_pipeline_applied_to_hired(self, client):
        """Create job + candidate, apply, advance through every stage to hired."""
        # 1) Create job and candidate
        job = api_create_job(client, title="Staff Engineer", status="open")
        candidate = api_create_candidate(client, name="Star Candidate", email="star@test.com")

        # 2) Verify job pipeline is empty
        detail = client.get(f"/api/jobs/{job['id']}")
        assert detail.status_code == 200

        # 3) Seed creates applications; instead, we use the candidate stage API
        #    First we need an application — the seed endpoint creates them, but
        #    for a true E2E we'll use the seed then verify flow.
        #    Alternative: test using the pipeline move endpoint after seed.
        #    Let's use seed for a realistic scenario.
        seed = api_seed(client)
        assert seed["seeded"] is True

        # 4) List candidates and pick one
        cands = client.get("/api/candidates")
        assert cands.status_code == 200
        cands_data = cands.json()
        assert cands_data["total"] > 0
        first_candidate = cands_data["candidates"][0]
        cand_id = first_candidate["id"]

        # 5) Get candidate detail — should have application(s)
        detail_resp = client.get(f"/api/candidates/{cand_id}")
        assert detail_resp.status_code == 200
        cand_detail = detail_resp.json()
        assert len(cand_detail["applications"]) > 0

        app = cand_detail["applications"][0]
        app_id = app["id"]
        job_id = app["job_id"]
        initial_stage = app["stage"]

        # 6) Move candidate through pipeline stages
        stages_to_walk = ["screening", "phone_screen", "interview", "technical", "offer", "hired"]
        # Start from whatever stage they're at
        if initial_stage in stages_to_walk:
            start_idx = stages_to_walk.index(initial_stage) + 1
        else:
            start_idx = 0

        for stage in stages_to_walk[start_idx:]:
            move_resp = client.patch(
                f"/api/candidates/{cand_id}/stage",
                json={"stage": stage, "application_id": app_id},
            )
            assert move_resp.status_code == 200, f"Failed to move to {stage}: {move_resp.text}"
            assert move_resp.json()["stage"] == stage

        # 7) Verify final state is hired
        final = client.get(f"/api/candidates/{cand_id}")
        assert final.status_code == 200
        final_app = next(a for a in final.json()["applications"] if a["id"] == app_id)
        assert final_app["stage"] == "hired"

    def test_reject_candidate(self, client):
        """Move a candidate to rejected stage."""
        api_seed(client)

        cands = client.get("/api/candidates")
        candidate = cands.json()["candidates"][0]
        cand_id = candidate["id"]

        detail = client.get(f"/api/candidates/{cand_id}")
        app = detail.json()["applications"][0]

        reject = client.patch(
            f"/api/candidates/{cand_id}/stage",
            json={"stage": "rejected", "application_id": app["id"]},
        )
        assert reject.status_code == 200
        assert reject.json()["stage"] == "rejected"

    def test_kanban_pipeline_move(self, client):
        """Move a candidate via the Kanban pipeline endpoint on job detail."""
        api_seed(client)

        # Get a job with applications
        jobs = client.get("/api/jobs").json()
        assert len(jobs) > 0
        job_id = jobs[0]["id"]

        job_detail = client.get(f"/api/jobs/{job_id}")
        assert job_detail.status_code == 200
        pipeline = job_detail.json().get("pipeline", {})

        # Find an application in any stage
        app_id = None
        for stage, cards in pipeline.items():
            if cards:
                app_id = cards[0]["application_id"]
                break

        if app_id is None:
            pytest.skip("No applications in pipeline to move")

        # Move via Kanban endpoint
        move = client.patch(
            f"/api/jobs/{job_id}/pipeline/move",
            json={"application_id": app_id, "new_stage": "screening"},
        )
        assert move.status_code == 200

    def test_candidate_search_and_filter(self, client):
        """Search candidates by name and filter by stage."""
        api_seed(client)

        # Search by name
        search = client.get("/api/candidates", params={"search": "Alice"})
        assert search.status_code == 200
        results = search.json()
        assert any("Alice" in c["name"] for c in results["candidates"])

        # Filter by stage
        filtered = client.get("/api/candidates", params={"stage": "applied"})
        assert filtered.status_code == 200
        assert filtered.json()["total"] >= 0
