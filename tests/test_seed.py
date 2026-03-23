"""Tests for seed data functionality."""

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
from src.api.seed import _seed_database


@pytest.fixture()
def db():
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


class TestSeedDatabase:
    def test_seed_creates_data(self, db):
        result = _seed_database(db)
        assert result["seeded"] is True
        assert result["jobs"] == 3
        assert result["candidates"] == 15
        assert result["applications"] == 15
        assert result["interviews"] > 0

    def test_seed_creates_jobs(self, db):
        _seed_database(db)
        jobs = db.query(Job).all()
        assert len(jobs) == 3
        titles = {j.title for j in jobs}
        assert "Senior Frontend Engineer" in titles
        assert "Backend Python Developer" in titles
        assert "Product Designer" in titles

    def test_seed_creates_candidates(self, db):
        _seed_database(db)
        candidates = db.query(Candidate).all()
        assert len(candidates) == 15

    def test_seed_creates_applications(self, db):
        _seed_database(db)
        apps = db.query(Application).all()
        assert len(apps) == 15
        stages = {a.stage for a in apps}
        assert "applied" in stages
        assert "hired" in stages

    def test_seed_creates_interviews(self, db):
        _seed_database(db)
        interviews = db.query(Interview).all()
        assert len(interviews) > 0

    def test_seed_creates_scorecards(self, db):
        _seed_database(db)
        scorecards = db.query(Scorecard).all()
        assert len(scorecards) > 0
        items = db.query(ScoreItem).all()
        assert len(items) > 0
