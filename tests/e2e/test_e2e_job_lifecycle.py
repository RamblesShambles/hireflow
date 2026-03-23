"""E2E: Job posting lifecycle — create, list, update, detail, delete."""

import pytest
from tests.e2e.conftest import api_create_job


class TestJobLifecycle:
    """Full CRUD workflow for job postings."""

    def test_create_and_list_jobs(self, client):
        """Create multiple jobs, verify they appear in the list."""
        job1 = api_create_job(client, title="Frontend Engineer", status="open")
        job2 = api_create_job(client, title="Backend Engineer", status="draft")

        resp = client.get("/api/jobs")
        assert resp.status_code == 200
        jobs = resp.json()
        titles = [j["title"] for j in jobs]
        assert "Frontend Engineer" in titles
        assert "Backend Engineer" in titles

    def test_create_update_and_get_detail(self, client):
        """Create a job as draft, update to open, verify detail endpoint."""
        job = api_create_job(client, title="DevOps Lead", status="draft")
        job_id = job["id"]

        # Update status to open
        update_resp = client.put(f"/api/jobs/{job_id}", json={
            "status": "open",
            "description": "Lead our infrastructure team",
        })
        assert update_resp.status_code == 200
        updated = update_resp.json()
        assert updated["status"] == "open"
        assert updated["description"] == "Lead our infrastructure team"

        # Get detail
        detail = client.get(f"/api/jobs/{job_id}")
        assert detail.status_code == 200
        assert detail.json()["title"] == "DevOps Lead"

    def test_delete_job(self, client):
        """Create then delete a job; verify 404 on subsequent fetch."""
        job = api_create_job(client, title="Temp Role")
        job_id = job["id"]

        del_resp = client.delete(f"/api/jobs/{job_id}")
        assert del_resp.status_code == 204

        get_resp = client.get(f"/api/jobs/{job_id}")
        assert get_resp.status_code == 404

    def test_filter_jobs_by_status(self, client):
        """Filter the jobs list by status query param."""
        api_create_job(client, title="Open Job", status="open")
        api_create_job(client, title="Draft Job", status="draft")

        open_resp = client.get("/api/jobs", params={"status": "open"})
        assert open_resp.status_code == 200
        open_jobs = open_resp.json()
        assert all(j["status"] == "open" for j in open_jobs)

    def test_get_nonexistent_job_returns_404(self, client):
        """Fetching a UUID that doesn't exist returns 404."""
        import uuid
        resp = client.get(f"/api/jobs/{uuid.uuid4()}")
        assert resp.status_code == 404
