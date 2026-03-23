"""Re-export all models for backwards compatibility.

Prefer importing directly from src.models instead.
"""

from src.core.database import Base
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application
from src.models.interview import Interview
from src.models.scorecard import Scorecard, ScoreItem
from src.models.resume import Resume
from src.models.user import User

__all__ = [
    "Base",
    "Job",
    "Candidate",
    "Application",
    "Interview",
    "Scorecard",
    "ScoreItem",
    "Resume",
    "User",
]
