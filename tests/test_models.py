"""Tests for HireFlow SQLAlchemy models."""

import uuid
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.core.database import Base
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application
from src.models.interview import Interview
from src.models.scorecard import Scorecard, ScoreItem
from src.models.resume import Resume
from src.models.user import User


@pytest.fixture()
def db():
    """In-memory SQLite session with all tables created."""
    import src.models  # noqa: F401
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


class TestJobModel:
    def test_create_job(self, db):
        job = Job(title="Engineer", description="Build stuff", status="open")
        db.add(job)
        db.commit()
        db.refresh(job)
        assert job.id is not None
        assert job.title == "Engineer"
        assert job.status == "open"
        assert job.created_at is not None

    def test_job_defaults(self, db):
        job = Job(title="Test Job")
        db.add(job)
        db.commit()
        db.refresh(job)
        assert job.status == "draft"
        assert job.description is None
        assert job.requirements is None

    def test_job_repr(self):
        job = Job(title="Dev", status="open")
        assert "Dev" in repr(job)
        assert "open" in repr(job)

    def test_job_cascade_delete_applications(self, db):
        job = Job(title="Test", status="open")
        db.add(job)
        db.flush()
        candidate = Candidate(name="Test", email="test@test.com")
        db.add(candidate)
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id, stage="applied")
        db.add(app)
        db.commit()

        db.delete(job)
        db.commit()
        assert db.query(Application).count() == 0


class TestCandidateModel:
    def test_create_candidate(self, db):
        c = Candidate(name="Alice", email="alice@test.com", phone="+1234")
        db.add(c)
        db.commit()
        db.refresh(c)
        assert c.id is not None
        assert c.name == "Alice"
        assert c.email == "alice@test.com"
        assert c.phone == "+1234"

    def test_candidate_email_unique(self, db):
        c1 = Candidate(name="A", email="same@test.com")
        c2 = Candidate(name="B", email="same@test.com")
        db.add(c1)
        db.commit()
        db.add(c2)
        with pytest.raises(Exception):
            db.commit()
        db.rollback()

    def test_candidate_repr(self):
        c = Candidate(name="Bob", email="bob@test.com")
        assert "Bob" in repr(c)
        assert "bob@test.com" in repr(c)


class TestApplicationModel:
    def test_create_application(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="c@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id, stage="applied")
        db.add(app)
        db.commit()
        db.refresh(app)
        assert app.id is not None
        assert app.stage == "applied"
        assert app.job_id == job.id
        assert app.candidate_id == candidate.id

    def test_application_default_stage(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="c2@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id)
        db.add(app)
        db.commit()
        db.refresh(app)
        assert app.stage == "applied"

    def test_application_relationships(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="c3@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id, stage="screening")
        db.add(app)
        db.commit()
        db.refresh(app)
        assert app.job.title == "Dev"
        assert app.candidate.name == "C"


class TestInterviewModel:
    def test_create_interview(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="iv@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id)
        db.add(app)
        db.flush()
        now = datetime.now(timezone.utc)
        iv = Interview(
            application_id=app.id,
            scheduled_at=now + timedelta(days=1),
            duration_minutes=45,
            status="scheduled",
        )
        db.add(iv)
        db.commit()
        db.refresh(iv)
        assert iv.id is not None
        assert iv.duration_minutes == 45
        assert iv.status == "scheduled"

    def test_interview_defaults(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="ivd@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id)
        db.add(app)
        db.flush()
        iv = Interview(
            application_id=app.id,
            scheduled_at=datetime.now(timezone.utc),
        )
        db.add(iv)
        db.commit()
        db.refresh(iv)
        assert iv.duration_minutes == 60
        assert iv.status == "scheduled"


class TestScorecardModel:
    def test_create_scorecard_with_items(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="sc@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id)
        db.add(app)
        db.flush()
        iv = Interview(application_id=app.id, scheduled_at=datetime.now(timezone.utc))
        db.add(iv)
        db.flush()

        sc = Scorecard(
            interview_id=iv.id,
            overall_rating=4.5,
            recommendation="strong_yes",
            notes="Great",
        )
        db.add(sc)
        db.flush()

        item = ScoreItem(scorecard_id=sc.id, dimension="technical", rating=5.0, comments="Excellent")
        db.add(item)
        db.commit()
        db.refresh(sc)

        assert sc.id is not None
        assert float(sc.overall_rating) == 4.5
        assert sc.recommendation == "strong_yes"
        assert len(sc.score_items) == 1
        assert sc.score_items[0].dimension == "technical"

    def test_scorecard_cascade_delete(self, db):
        job = Job(title="Dev", status="open")
        candidate = Candidate(name="C", email="scd@test.com")
        db.add_all([job, candidate])
        db.flush()
        app = Application(job_id=job.id, candidate_id=candidate.id)
        db.add(app)
        db.flush()
        iv = Interview(application_id=app.id, scheduled_at=datetime.now(timezone.utc))
        db.add(iv)
        db.flush()
        sc = Scorecard(interview_id=iv.id, overall_rating=3.0)
        db.add(sc)
        db.flush()
        item = ScoreItem(scorecard_id=sc.id, dimension="culture", rating=3.0)
        db.add(item)
        db.commit()

        db.delete(sc)
        db.commit()
        assert db.query(ScoreItem).count() == 0


class TestResumeModel:
    def test_create_resume(self, db):
        candidate = Candidate(name="C", email="res@test.com")
        db.add(candidate)
        db.flush()
        resume = Resume(
            candidate_id=candidate.id,
            filename="resume.pdf",
            file_path="/uploads/resume.pdf",
            file_size=1024,
            mime_type="application/pdf",
        )
        db.add(resume)
        db.commit()
        db.refresh(resume)
        assert resume.id is not None
        assert resume.filename == "resume.pdf"
        assert resume.file_size == 1024

    def test_resume_repr(self):
        r = Resume(filename="cv.pdf", file_path="/x")
        assert "cv.pdf" in repr(r)


class TestUserModel:
    def test_create_user(self, db):
        user = User(
            email="user@test.com",
            hashed_password="hashed123",
            full_name="Test User",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        assert user.id is not None
        assert user.email == "user@test.com"
        assert user.full_name == "Test User"

    def test_user_email_unique(self, db):
        u1 = User(email="dup@test.com", hashed_password="h1", full_name="U1")
        u2 = User(email="dup@test.com", hashed_password="h2", full_name="U2")
        db.add(u1)
        db.commit()
        db.add(u2)
        with pytest.raises(Exception):
            db.commit()
        db.rollback()
