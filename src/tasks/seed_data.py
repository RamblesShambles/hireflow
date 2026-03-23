"""Seed data task — populates the database with sample HireFlow data."""

from src.core.database import Base, engine, SessionLocal
from src.utils.logger import get_logger

logger = get_logger(__name__)


def run() -> None:
    """Execute the seed-data task."""
    import src.models  # noqa: F401
    from src.api.seed import _seed_database
    from src.models.scorecard import ScoreItem, Scorecard
    from src.models.interview import Interview
    from src.models.application import Application
    from src.models.candidate import Candidate
    from src.models.job import Job

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        db.query(ScoreItem).delete()
        db.query(Scorecard).delete()
        db.query(Interview).delete()
        db.query(Application).delete()
        db.query(Candidate).delete()
        db.query(Job).delete()
        db.commit()

        result = _seed_database(db)
        logger.info(
            "Seeded: %d jobs, %d candidates, %d applications, %d interviews",
            result["jobs"],
            result["candidates"],
            result["applications"],
            result["interviews"],
        )
    finally:
        db.close()
