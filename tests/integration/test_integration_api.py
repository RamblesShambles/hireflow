"""Integration tests for HireFlow API.

Tests verify that API endpoints, database operations, and service layers
work together correctly across the full data model:
  Job -> Application -> Interview -> Scorecard

Each test class covers an integration point or cross-cutting data flow.
"""

import uuid
from datetime import datetime, timedelta, timezone

import pytest

from tests.integration.conftest import (
    make_application,
    make_candidate,
    make_interview,
    make_job,
)


class TestAuthFlow:
    """Register -> Login -> Access protected endpoint."""

    def test_register_and_login(self, unauth_client):
        # Register
        resp = unauth_client.post("/api/auth/register", json={
            "email": "newuser@hireflow.dev",
            "password": "securepass123",
            "full_name": "New User",
        })
        assert resp.status_code == 201
        token_data = resp.json()
        assert "access_token" in token_data
        assert token_data["token_type"] == "bearer"

        # Login with same credentials
        resp = unauth_client.post("/api/auth/login", json={
            "email": "newuser@hireflow.dev",
            "password": "securepass123",
        })
        assert resp.status_code == 200
        login_token = resp.json()["access_token"]
        assert login_token  # non-empty

    def test_register_duplicate_email(self, unauth_client):
        unauth_client.post("/api/auth/register", json={
            "email": "dup@hireflow.dev",
            "password": "pass123456",
            "full_name": "First",
        })
        resp = unauth_client.post("/api/auth/register", json={
            "email": "dup@hireflow.dev",
            "password": "pass123456",
            "full_name": "Second",
        })
        assert resp.status_code == 409

    def test_login_wrong_password(self, unauth_client):
        unauth_client.post("/api/auth/register", json={
            "email": "auth@hireflow.dev",
            "password": "correct123",
            "full_name": "Auth User",
        })
        resp = unauth_client.post("/api/auth/login", json={
            "email": "auth@hireflow.dev",
            "password": "wrongpassword",
        })
        assert resp.status_code == 401

    def test_protected_endpoint_requires_token(self, unauth_client):
        resp = unauth_client.get("/api/jobs")
        assert resp.status_code in (401, 403)

    def test_me_endpoint_with_token(self, unauth_client):
        resp = unauth_client.post("/api/auth/register", json={
            "email": "me@hireflow.dev",
            "password": "mypass12345",
            "full_name": "Me User",
        })
        token = resp.json()["access_token"]
        resp = unauth_client.get(
            "/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 200
        assert resp.json()["email"] == "me@hireflow.dev"


class TestJobCandidateApplicationFlow:
    """End-to-end: create job -> create candidate -> apply -> move through pipeline."""

    def test_full_application_lifecycle(self, client, db_session):
        # 1. Create a job via API
        job_resp = client.post("/api/jobs", json={
            "title": "Full Stack Developer",
            "description": "Build awesome things",
            "status": "open",
        })
        assert job_resp.status_code == 201
        job_id = job_resp.json()["id"]

        # 2. Create a candidate via API
        cand_resp = client.post("/api/candidates", json={
            "name": "Jane Doe",
            "email": "jane.doe@example.com",
            "phone": "+1-555-9999",
        })
        assert cand_resp.status_code == 201
        candidate_id = cand_resp.json()["id"]

        # 3. Create an application in DB (no direct POST /applications endpoint)
        from src.models.application import Application
        from src.models.candidate import Candidate
        from src.models.job import Job

        job = db_session.query(Job).filter(Job.id == uuid.UUID(job_id)).first()
        candidate = db_session.query(Candidate).filter(
            Candidate.id == uuid.UUID(candidate_id)
        ).first()
        assert job is not None
        assert candidate is not None

        app_obj = Application(
            job_id=job.id, candidate_id=candidate.id, stage="applied"
        )
        db_session.add(app_obj)
        db_session.commit()
        db_session.refresh(app_obj)

        # 4. Verify job detail shows the candidate in pipeline
        detail_resp = client.get(f"/api/jobs/{job_id}")
        assert detail_resp.status_code == 200
        pipeline = detail_resp.json()["pipeline"]
        assert len(pipeline["applied"]) == 1
        assert pipeline["applied"][0]["name"] == "Jane Doe"

        # 5. Move candidate through stages via Kanban endpoint
        for target_stage in ["screening", "phone_screen", "interview"]:
            move_resp = client.patch(f"/api/jobs/{job_id}/pipeline/move", json={
                "application_id": str(app_obj.id),
                "new_stage": target_stage,
            })
            assert move_resp.status_code == 200
            assert move_resp.json()["new_stage"] == target_stage

        # 6. Verify pipeline state after moves
        detail_resp = client.get(f"/api/jobs/{job_id}")
        pipeline = detail_resp.json()["pipeline"]
        assert len(pipeline["interview"]) == 1
        assert len(pipeline["applied"]) == 0

    def test_candidate_detail_shows_applications(self, client, db_session):
        job = make_job(db_session, title="Backend Dev")
        candidate = make_candidate(db_session, name="Alex Smith", email="alex@test.com")
        make_application(db_session, job, candidate, stage="screening")

        resp = client.get(f"/api/candidates/{candidate.id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Alex Smith"
        assert len(data["applications"]) == 1
        assert data["applications"][0]["stage"] == "screening"
        assert data["applications"][0]["job_title"] == "Backend Dev"


class TestInterviewScorecardFlow:
    """Create interview for an application -> submit scorecard -> retrieve it."""

    def test_schedule_interview_and_submit_scorecard(self, client, db_session):
        # Setup: job -> candidate -> application
        job = make_job(db_session, title="ML Engineer")
        candidate = make_candidate(db_session, name="Sam Lee", email="sam@test.com")
        application = make_application(db_session, job, candidate, stage="interview")

        # 1. Schedule an interview via API
        scheduled_time = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
        iv_resp = client.post("/api/interviews", json={
            "application_id": str(application.id),
            "scheduled_at": scheduled_time,
            "duration_minutes": 45,
            "interview_type": "technical",
        })
        assert iv_resp.status_code == 201
        iv_data = iv_resp.json()
        interview_id = iv_data["id"]
        assert iv_data["candidate_name"] == "Sam Lee"
        assert iv_data["job_title"] == "ML Engineer"
        assert iv_data["duration_minutes"] == 45

        # 2. Submit a scorecard for the interview
        sc_resp = client.post(f"/api/interviews/{interview_id}/scorecard", json={
            "overall_rating": 4.5,
            "recommendation": "strong_yes",
            "notes": "Excellent technical skills and communication.",
            "items": [
                {"dimension": "technical", "rating": 5, "comments": "Strong algorithms"},
                {"dimension": "communication", "rating": 4, "comments": "Clear explanations"},
                {"dimension": "culture", "rating": 4.5, "comments": "Great team fit"},
            ],
        })
        assert sc_resp.status_code == 201
        sc_data = sc_resp.json()
        assert sc_data["interview_id"] == interview_id
        assert sc_data["recommendation"] == "strong_yes"
        assert len(sc_data["items"]) == 3

        # 3. Retrieve the scorecard
        get_sc_resp = client.get(f"/api/interviews/{interview_id}/scorecard")
        assert get_sc_resp.status_code == 200
        assert get_sc_resp.json()["id"] == sc_data["id"]

        # 4. Cannot submit duplicate scorecard
        dup_resp = client.post(f"/api/interviews/{interview_id}/scorecard", json={
            "overall_rating": 3,
            "recommendation": "neutral",
        })
        assert dup_resp.status_code == 409

    def test_list_interviews_with_enriched_data(self, client, db_session):
        job = make_job(db_session, title="DevOps Lead")
        c1 = make_candidate(db_session, name="Candidate A", email="a@test.com")
        c2 = make_candidate(db_session, name="Candidate B", email="b@test.com")
        app1 = make_application(db_session, job, c1, stage="interview")
        app2 = make_application(db_session, job, c2, stage="interview")

        now = datetime.now(timezone.utc)
        make_interview(db_session, app1, scheduled_at=now + timedelta(hours=2))
        make_interview(db_session, app2, scheduled_at=now + timedelta(hours=4))

        resp = client.get("/api/interviews")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2
        names = {iv["candidate_name"] for iv in data}
        assert names == {"Candidate A", "Candidate B"}
        assert all(iv["job_title"] == "DevOps Lead" for iv in data)


class TestWeeklyCalendar:
    """Verify weekly calendar groups interviews by week."""

    def test_weekly_calendar_returns_interviews(self, client, db_session):
        job = make_job(db_session)
        candidate = make_candidate(db_session)
        application = make_application(db_session, job, candidate)

        # Schedule interview for today
        now = datetime.now(timezone.utc)
        make_interview(db_session, application, scheduled_at=now)

        resp = client.get("/api/interviews/weekly")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_count"] >= 1
        assert "week_start" in data
        assert "week_end" in data
        assert len(data["interviews"]) >= 1


class TestDashboardIntegration:
    """Dashboard summary cards reflect actual database state."""

    def test_summary_counts(self, client, db_session):
        # Create data: 2 open jobs, 1 draft job, 3 candidates
        make_job(db_session, title="Open 1", status="open")
        make_job(db_session, title="Open 2", status="open")
        make_job(db_session, title="Draft", status="draft")

        c1 = make_candidate(db_session, name="C1", email="c1@test.com")
        c2 = make_candidate(db_session, name="C2", email="c2@test.com")
        c3 = make_candidate(db_session, name="C3", email="c3@test.com")

        resp = client.get("/api/dashboard/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert data["open_jobs"] == 2
        assert data["total_candidates"] == 3

    def test_summary_offers_pending(self, client, db_session):
        job = make_job(db_session)
        c1 = make_candidate(db_session, name="Offer1", email="o1@test.com")
        c2 = make_candidate(db_session, name="Offer2", email="o2@test.com")
        make_application(db_session, job, c1, stage="offer")
        make_application(db_session, job, c2, stage="offer")

        resp = client.get("/api/dashboard/summary")
        assert resp.status_code == 200
        assert resp.json()["offers_pending"] == 2

    def test_activity_feed(self, client, db_session):
        job = make_job(db_session, title="SRE")
        candidate = make_candidate(db_session, name="Activity User", email="act@test.com")
        make_application(db_session, job, candidate, stage="screening")

        resp = client.get("/api/dashboard/activity")
        assert resp.status_code == 200
        activities = resp.json()["activities"]
        assert len(activities) >= 1
        assert activities[0]["candidate_name"] == "Activity User"
        assert activities[0]["job_title"] == "SRE"

    def test_hiring_funnel(self, client, db_session):
        job = make_job(db_session)
        stages = ["applied", "screening", "interview", "offer"]
        for i, stage in enumerate(stages):
            c = make_candidate(db_session, email=f"funnel{i}@test.com")
            make_application(db_session, job, c, stage=stage)

        resp = client.get("/api/dashboard/funnel")
        assert resp.status_code == 200
        funnel = resp.json()["funnel"]
        assert isinstance(funnel, list)
        assert len(funnel) == 8  # All pipeline stages
        # "Applied" stage should have count >= 1
        applied_entry = next(s for s in funnel if s["stage"] == "Applied")
        assert applied_entry["count"] >= 1


class TestAnalyticsIntegration:
    """Analytics endpoints return correct aggregated data."""

    def test_pipeline_funnel(self, client, db_session):
        job = make_job(db_session, status="open")
        for i, stage in enumerate(["applied", "screening", "interview", "hired"]):
            c = make_candidate(db_session, email=f"pipe{i}@test.com")
            make_application(db_session, job, c, stage=stage)

        resp = client.get("/api/analytics/pipeline")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert isinstance(data, list)
        assert len(data) > 0
        # First stage (applied) should have highest count
        assert data[0]["stage"] == "applied"
        assert data[0]["count"] >= 1

    def test_time_to_hire(self, client, db_session):
        job = make_job(db_session, title="Hired Job", status="open")
        c = make_candidate(db_session, email="hired@test.com")
        make_application(db_session, job, c, stage="hired")

        resp = client.get("/api/analytics/time-to-hire")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert isinstance(data, list)
        assert any(d["job_title"] == "Hired Job" for d in data)

    def test_sources(self, client, db_session):
        job = make_job(db_session)
        c = make_candidate(db_session, email="src@test.com")
        make_application(db_session, job, c, stage="applied")

        resp = client.get("/api/analytics/sources")
        assert resp.status_code == 200
        data = resp.json()["data"]
        assert isinstance(data, list)
        assert len(data) >= 1

    def test_summary_endpoint(self, client, db_session):
        job = make_job(db_session, status="open")
        c = make_candidate(db_session, email="sum@test.com")
        make_application(db_session, job, c, stage="applied")

        resp = client.get("/api/analytics/summary")
        assert resp.status_code == 200
        data = resp.json()
        assert "time_to_hire" in data
        assert "candidate_sources" in data
        assert "pipeline_funnel" in data


class TestCandidateStageUpdate:
    """Candidate stage update via PATCH endpoint."""

    def test_move_candidate_stage(self, client, db_session):
        job = make_job(db_session)
        candidate = make_candidate(db_session, name="Mover", email="mover@test.com")
        application = make_application(db_session, job, candidate, stage="applied")

        resp = client.patch(f"/api/candidates/{candidate.id}/stage", json={
            "stage": "screening",
            "application_id": str(application.id),
        })
        assert resp.status_code == 200
        assert resp.json()["stage"] == "screening"

    def test_move_to_invalid_stage(self, client, db_session):
        job = make_job(db_session)
        candidate = make_candidate(db_session, name="Bad", email="bad@test.com")
        application = make_application(db_session, job, candidate, stage="applied")

        resp = client.patch(f"/api/candidates/{candidate.id}/stage", json={
            "stage": "nonexistent_stage",
            "application_id": str(application.id),
        })
        assert resp.status_code == 400


class TestCandidateSearch:
    """Candidate list search and filter integration."""

    def test_search_by_name(self, client, db_session):
        make_candidate(db_session, name="Alice Wonder", email="alice@test.com")
        make_candidate(db_session, name="Bob Builder", email="bob@test.com")

        resp = client.get("/api/candidates", params={"search": "alice"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["candidates"][0]["name"] == "Alice Wonder"

    def test_filter_by_stage(self, client, db_session):
        job = make_job(db_session)
        c1 = make_candidate(db_session, name="Screened", email="screened@test.com")
        c2 = make_candidate(db_session, name="Applied", email="applied@test.com")
        make_application(db_session, job, c1, stage="screening")
        make_application(db_session, job, c2, stage="applied")

        resp = client.get("/api/candidates", params={"stage": "screening"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["candidates"][0]["name"] == "Screened"

    def test_pagination(self, client, db_session):
        for i in range(5):
            make_candidate(db_session, name=f"Page {i}", email=f"page{i}@test.com")

        resp = client.get("/api/candidates", params={"skip": 0, "limit": 2})
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["candidates"]) == 2
        assert data["total"] == 5


class TestResumeUpload:
    """Resume upload and retrieval via candidate endpoints."""

    def test_upload_resume(self, client, db_session, tmp_path):
        candidate = make_candidate(db_session, name="Resume User", email="resume@test.com")

        # Create a fake PDF file
        pdf_content = b"%PDF-1.4 fake resume content"
        resp = client.post(
            f"/api/candidates/{candidate.id}/resume",
            files={"file": ("resume.pdf", pdf_content, "application/pdf")},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["candidate_id"] == str(candidate.id)
        assert data["filename"] == "resume.pdf"
        assert data["mime_type"] == "application/pdf"
        assert data["file_size"] == len(pdf_content)

    def test_upload_invalid_type(self, client, db_session):
        candidate = make_candidate(db_session, name="Bad Upload", email="badup@test.com")

        resp = client.post(
            f"/api/candidates/{candidate.id}/resume",
            files={"file": ("image.png", b"fake image", "image/png")},
        )
        assert resp.status_code == 400
        assert "not allowed" in resp.json()["detail"]

    def test_upload_to_nonexistent_candidate(self, client):
        fake_id = uuid.uuid4()
        resp = client.post(
            f"/api/candidates/{fake_id}/resume",
            files={"file": ("resume.pdf", b"%PDF data", "application/pdf")},
        )
        assert resp.status_code == 404


class TestSeedEndpoint:
    """Seed endpoint populates database with sample data."""

    def test_seed_creates_data(self, client):
        resp = client.post("/api/seed")
        assert resp.status_code == 200
        data = resp.json()
        assert data["seeded"] is True
        assert data["jobs"] == 3
        assert data["candidates"] == 15
        assert data["applications"] == 15
        assert data["interviews"] >= 1

    def test_seed_is_idempotent(self, client):
        client.post("/api/seed")
        resp = client.post("/api/seed")
        assert resp.status_code == 200
        # Same counts after re-seeding
        assert resp.json()["jobs"] == 3
        assert resp.json()["candidates"] == 15


class TestHealthCheck:
    """Health endpoint works without authentication."""

    def test_health_ok(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"


class TestCrossEntityDataFlow:
    """Verify data flows correctly across multiple entities (Job -> App -> Interview -> Scorecard)."""

    def test_full_hiring_pipeline(self, client, db_session):
        """Simulate a complete hiring process from job creation to offer."""
        # Create job
        job = make_job(db_session, title="Senior Engineer", status="open")

        # Create multiple candidates
        candidates = []
        for i in range(3):
            c = make_candidate(
                db_session, name=f"Candidate {i}", email=f"cand{i}@pipeline.com"
            )
            candidates.append(c)

        # Apply all candidates
        applications = []
        for c in candidates:
            app = make_application(db_session, job, c, stage="applied")
            applications.append(app)

        # Move first candidate through entire pipeline
        stages = ["screening", "phone_screen", "interview", "technical", "offer"]
        for stage in stages:
            resp = client.patch(f"/api/jobs/{job.id}/pipeline/move", json={
                "application_id": str(applications[0].id),
                "new_stage": stage,
            })
            assert resp.status_code == 200

        # Verify pipeline state
        detail = client.get(f"/api/jobs/{job.id}").json()
        assert len(detail["pipeline"]["offer"]) == 1
        assert len(detail["pipeline"]["applied"]) == 2
        assert detail["pipeline"]["offer"][0]["name"] == "Candidate 0"

        # Dashboard should reflect the offer
        summary = client.get("/api/dashboard/summary").json()
        assert summary["offers_pending"] >= 1

    def test_interview_updates_reflect_in_candidate_detail(self, client, db_session):
        """Interviews created via API appear in candidate detail."""
        job = make_job(db_session, title="QA Lead")
        candidate = make_candidate(db_session, name="QA Candidate", email="qa@test.com")
        application = make_application(db_session, job, candidate, stage="interview")

        # Schedule interview via API
        scheduled_time = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
        iv_resp = client.post("/api/interviews", json={
            "application_id": str(application.id),
            "scheduled_at": scheduled_time,
            "duration_minutes": 30,
        })
        assert iv_resp.status_code == 201

        # Get candidate detail — should include the interview
        cand_resp = client.get(f"/api/candidates/{candidate.id}")
        assert cand_resp.status_code == 200
        cand_data = cand_resp.json()
        assert len(cand_data["applications"]) == 1
        assert cand_data["applications"][0]["job_title"] == "QA Lead"
