"""Tests for interview calendar and scorecard components."""

import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from src.api.schemas import (
    InterviewCreate,
    InterviewResponse,
    InterviewUpdate,
    ScorecardCreate,
    ScorecardResponse,
    ScoreItemCreate,
    ScoreItemResponse,
    WeeklyCalendarResponse,
)
from src.main import cli


# --- Schema Validation Tests ---

class TestInterviewSchemas:
    def test_interview_create_defaults(self) -> None:
        payload = InterviewCreate(
            application_id=uuid.uuid4(),
            scheduled_at=datetime.now(timezone.utc),
        )
        assert payload.duration_minutes == 60
        assert payload.status == "scheduled"
        assert payload.location is None
        assert payload.interview_type is None

    def test_interview_create_with_type(self) -> None:
        payload = InterviewCreate(
            application_id=uuid.uuid4(),
            scheduled_at=datetime.now(timezone.utc),
            interview_type="technical",
            duration_minutes=90,
        )
        assert payload.interview_type == "technical"
        assert payload.duration_minutes == 90

    def test_interview_create_duration_bounds(self) -> None:
        with pytest.raises(Exception):
            InterviewCreate(
                application_id=uuid.uuid4(),
                scheduled_at=datetime.now(timezone.utc),
                duration_minutes=5,  # Below minimum of 15
            )

    def test_interview_update_partial(self) -> None:
        payload = InterviewUpdate(status="completed")
        assert payload.status == "completed"
        assert payload.scheduled_at is None
        assert payload.duration_minutes is None

    def test_interview_response_from_attributes(self) -> None:
        mock = MagicMock(spec=[])
        mock.id = uuid.uuid4()
        mock.application_id = uuid.uuid4()
        mock.scheduled_at = datetime.now(timezone.utc)
        mock.duration_minutes = 60
        mock.interviewer_id = None
        mock.status = "scheduled"
        mock.location = "Video Call"
        mock.candidate_name = None
        mock.job_title = None
        resp = InterviewResponse.model_validate(mock)
        assert resp.status == "scheduled"
        assert resp.location == "Video Call"

    def test_weekly_calendar_response(self) -> None:
        now = datetime.now(timezone.utc)
        resp = WeeklyCalendarResponse(
            week_start=now,
            week_end=now + timedelta(days=7),
            interviews=[],
            total_count=0,
        )
        assert resp.total_count == 0
        assert resp.interviews == []


class TestScorecardSchemas:
    def test_scorecard_create_with_items(self) -> None:
        payload = ScorecardCreate(
            overall_rating=Decimal("4.50"),
            recommendation="strong_yes",
            notes="Excellent candidate",
            items=[
                ScoreItemCreate(dimension="technical", rating=Decimal("5.00"), comments="Strong"),
                ScoreItemCreate(dimension="communication", rating=Decimal("4.00")),
                ScoreItemCreate(dimension="culture", rating=Decimal("4.50"), comments="Good fit"),
            ],
        )
        assert len(payload.items) == 3
        assert payload.items[0].dimension == "technical"
        assert payload.overall_rating == Decimal("4.50")

    def test_scorecard_create_minimal(self) -> None:
        payload = ScorecardCreate()
        assert payload.overall_rating is None
        assert payload.recommendation is None
        assert payload.items == []

    def test_score_item_rating_bounds(self) -> None:
        with pytest.raises(Exception):
            ScoreItemCreate(dimension="technical", rating=Decimal("6.00"))

    def test_score_item_rating_lower_bound(self) -> None:
        with pytest.raises(Exception):
            ScoreItemCreate(dimension="technical", rating=Decimal("0.50"))

    def test_scorecard_response_model(self) -> None:
        mock = MagicMock()
        mock.id = uuid.uuid4()
        mock.interview_id = uuid.uuid4()
        mock.interviewer_id = None
        mock.overall_rating = Decimal("4.00")
        mock.recommendation = "yes"
        mock.notes = "Good"
        mock.created_at = datetime.now(timezone.utc)
        mock.items = []
        resp = ScorecardResponse.model_validate(mock)
        assert resp.recommendation == "yes"


# --- Service Tests (unit-test with mocked DB) ---

class TestInterviewService:
    @patch("src.services.interview_service.get_logger")
    def test_enrich_interview_response(self, mock_log: MagicMock) -> None:
        from src.services.interview_service import enrich_interview_response

        mock_interview = MagicMock()
        mock_interview.id = uuid.uuid4()
        mock_interview.application_id = uuid.uuid4()
        mock_interview.scheduled_at = datetime.now(timezone.utc)
        mock_interview.duration_minutes = 45
        mock_interview.interviewer_id = None
        mock_interview.status = "scheduled"
        mock_interview.location = "Room 3A"
        mock_interview.application.candidate.name = "Alice Smith"
        mock_interview.application.job.title = "Backend Engineer"

        result = enrich_interview_response(mock_interview)
        assert result["candidate_name"] == "Alice Smith"
        assert result["job_title"] == "Backend Engineer"
        assert result["duration_minutes"] == 45
        assert result["location"] == "Room 3A"

    @patch("src.services.interview_service.get_logger")
    def test_enrich_response_no_application(self, mock_log: MagicMock) -> None:
        from src.services.interview_service import enrich_interview_response

        mock_interview = MagicMock()
        mock_interview.id = uuid.uuid4()
        mock_interview.application_id = uuid.uuid4()
        mock_interview.scheduled_at = datetime.now(timezone.utc)
        mock_interview.duration_minutes = 60
        mock_interview.interviewer_id = None
        mock_interview.status = "scheduled"
        mock_interview.location = None
        mock_interview.application = None

        result = enrich_interview_response(mock_interview)
        assert result["candidate_name"] is None
        assert result["job_title"] is None


class TestScorecardService:
    def test_valid_recommendations(self) -> None:
        from src.services.scorecard_service import VALID_RECOMMENDATIONS
        assert "strong_yes" in VALID_RECOMMENDATIONS
        assert "yes" in VALID_RECOMMENDATIONS
        assert "neutral" in VALID_RECOMMENDATIONS
        assert "no" in VALID_RECOMMENDATIONS
        assert "strong_no" in VALID_RECOMMENDATIONS

    def test_valid_dimensions(self) -> None:
        from src.services.scorecard_service import VALID_DIMENSIONS
        assert "technical" in VALID_DIMENSIONS
        assert "communication" in VALID_DIMENSIONS
        assert "culture" in VALID_DIMENSIONS


# --- CLI Task Registration ---

class TestCLITaskRegistration:
    def test_run_lists_interview_calendar_task(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["run"])
        assert result.exit_code == 0
        assert "interview-calendar" in result.output

    def test_run_unknown_task(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["run", "nonexistent"])
        assert result.exit_code == 0
        assert "not registered" in result.output


# --- API Route Tests (using FastAPI TestClient) ---

class TestInterviewAPI:
    @pytest.fixture(autouse=True)
    def setup_client(self) -> None:
        from fastapi.testclient import TestClient
        from src.api import app
        self.client = TestClient(app)

    def test_health_check(self) -> None:
        resp = self.client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"

    @patch("src.api.interviews.list_interviews")
    @patch("src.api.interviews.get_db")
    def test_list_interviews_empty(self, mock_db: MagicMock, mock_list: MagicMock) -> None:
        mock_db.return_value = MagicMock()
        mock_list.return_value = []
        resp = self.client.get("/api/interviews")
        assert resp.status_code == 200
        assert resp.json() == []

    @patch("src.api.interviews.get_weekly_interviews")
    @patch("src.api.interviews.get_db")
    def test_weekly_calendar_empty(self, mock_db: MagicMock, mock_weekly: MagicMock) -> None:
        now = datetime.now(timezone.utc)
        mock_db.return_value = MagicMock()
        mock_weekly.return_value = {
            "week_start": now,
            "week_end": now + timedelta(days=7),
            "interviews": [],
            "total_count": 0,
        }
        resp = self.client.get("/api/interviews/weekly")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_count"] == 0

    @patch("src.api.interviews.get_interview")
    @patch("src.api.interviews.get_db")
    def test_get_interview_not_found(self, mock_db: MagicMock, mock_get: MagicMock) -> None:
        mock_db.return_value = MagicMock()
        mock_get.return_value = None
        fake_id = uuid.uuid4()
        resp = self.client.get(f"/api/interviews/{fake_id}")
        assert resp.status_code == 404

    @patch("src.api.interviews.get_scorecard_by_interview")
    @patch("src.api.interviews.get_db")
    def test_get_scorecard_not_found(self, mock_db: MagicMock, mock_get: MagicMock) -> None:
        mock_db.return_value = MagicMock()
        mock_get.return_value = None
        fake_id = uuid.uuid4()
        resp = self.client.get(f"/api/interviews/{fake_id}/scorecard")
        assert resp.status_code == 404

    @patch("src.api.interviews.get_scorecard_by_interview")
    @patch("src.api.interviews.get_interview")
    @patch("src.api.interviews.get_db")
    def test_submit_scorecard_conflict(
        self, mock_db: MagicMock, mock_get: MagicMock, mock_sc: MagicMock
    ) -> None:
        mock_db.return_value = MagicMock()
        mock_get.return_value = MagicMock()  # interview exists
        mock_sc.return_value = MagicMock()   # scorecard already exists
        fake_id = uuid.uuid4()
        resp = self.client.post(
            f"/api/interviews/{fake_id}/scorecard",
            json={
                "overall_rating": 4.0,
                "recommendation": "yes",
                "notes": "Good",
                "items": [
                    {"dimension": "technical", "rating": 4.5},
                    {"dimension": "communication", "rating": 3.5},
                    {"dimension": "culture", "rating": 4.0},
                ],
            },
        )
        assert resp.status_code == 409

    @patch("src.api.interviews.create_interview")
    @patch("src.api.interviews.get_db")
    def test_create_interview(self, mock_db: MagicMock, mock_create: MagicMock) -> None:
        mock_db.return_value = MagicMock()
        mock_interview = MagicMock()
        mock_interview.id = uuid.uuid4()
        mock_interview.application_id = uuid.uuid4()
        mock_interview.scheduled_at = datetime.now(timezone.utc)
        mock_interview.duration_minutes = 60
        mock_interview.interviewer_id = None
        mock_interview.status = "scheduled"
        mock_interview.location = "video"
        mock_interview.application = None
        mock_create.return_value = mock_interview

        resp = self.client.post(
            "/api/interviews",
            json={
                "application_id": str(uuid.uuid4()),
                "scheduled_at": datetime.now(timezone.utc).isoformat(),
                "duration_minutes": 60,
                "interview_type": "video",
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["status"] == "scheduled"

    @patch("src.api.interviews.create_scorecard")
    @patch("src.api.interviews.get_scorecard_by_interview")
    @patch("src.api.interviews.get_interview")
    @patch("src.api.interviews.get_db")
    def test_submit_scorecard_success(
        self,
        mock_db: MagicMock,
        mock_get_interview: MagicMock,
        mock_get_sc: MagicMock,
        mock_create_sc: MagicMock,
    ) -> None:
        mock_db.return_value = MagicMock()
        mock_get_interview.return_value = MagicMock()
        mock_get_sc.return_value = None  # no existing scorecard

        sc_mock = MagicMock()
        sc_mock.id = uuid.uuid4()
        sc_mock.interview_id = uuid.uuid4()
        sc_mock.interviewer_id = None
        sc_mock.overall_rating = Decimal("4.50")
        sc_mock.recommendation = "strong_yes"
        sc_mock.notes = "Great candidate"
        sc_mock.created_at = datetime.now(timezone.utc)
        sc_mock.items = []
        mock_create_sc.return_value = sc_mock

        fake_id = uuid.uuid4()
        resp = self.client.post(
            f"/api/interviews/{fake_id}/scorecard",
            json={
                "overall_rating": 4.5,
                "recommendation": "strong_yes",
                "notes": "Great candidate",
                "items": [
                    {"dimension": "technical", "rating": 5.0, "comments": "Excellent"},
                    {"dimension": "communication", "rating": 4.0},
                    {"dimension": "culture", "rating": 4.5, "comments": "Good fit"},
                ],
            },
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["recommendation"] == "strong_yes"
