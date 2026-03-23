"""Seed data endpoint for development."""

from datetime import datetime, timezone, timedelta
import random

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.core.database import get_db
from src.models.job import Job
from src.models.candidate import Candidate
from src.models.application import Application
from src.models.interview import Interview
from src.models.scorecard import Scorecard, ScoreItem

router = APIRouter(tags=["seed"])


def _seed_database(db: Session) -> dict:
    """Populate database with sample data."""
    now = datetime.now(timezone.utc)

    # --- 3 Sample Jobs ---
    jobs_data = [
        {
            "title": "Senior Frontend Engineer",
            "description": "Build and maintain our React-based SaaS platform with TypeScript, Tailwind CSS, and modern tooling.",
            "requirements": "5+ years React experience. TypeScript proficiency. Experience with design systems.",
            "status": "open",
        },
        {
            "title": "Backend Python Developer",
            "description": "Design and implement RESTful APIs using FastAPI and SQLAlchemy with PostgreSQL.",
            "requirements": "3+ years Python. FastAPI or Django experience. SQL proficiency.",
            "status": "open",
        },
        {
            "title": "Product Designer",
            "description": "Own the end-to-end design process for our hiring platform, from research to high-fidelity prototypes.",
            "requirements": "Portfolio required. Figma expertise. Experience with B2B SaaS products.",
            "status": "open",
        },
    ]

    jobs = []
    for i, jd in enumerate(jobs_data):
        job = Job(
            title=jd["title"],
            description=jd["description"],
            requirements=jd["requirements"],
            status=jd["status"],
            created_at=now - timedelta(days=30 - i * 5),
        )
        db.add(job)
        jobs.append(job)
    db.flush()

    # --- 15 Sample Candidates ---
    candidates_data = [
        ("Alice Chen", "alice.chen@example.com", "+1-555-0101"),
        ("Bob Martinez", "bob.martinez@example.com", "+1-555-0102"),
        ("Carol Johnson", "carol.johnson@example.com", "+1-555-0103"),
        ("David Kim", "david.kim@example.com", "+1-555-0104"),
        ("Eva Petrova", "eva.petrova@example.com", "+1-555-0105"),
        ("Frank Okonkwo", "frank.okonkwo@example.com", "+1-555-0106"),
        ("Grace Liu", "grace.liu@example.com", "+1-555-0107"),
        ("Hiro Tanaka", "hiro.tanaka@example.com", "+1-555-0108"),
        ("Isla Morrison", "isla.morrison@example.com", "+1-555-0109"),
        ("Jake Thompson", "jake.thompson@example.com", "+1-555-0110"),
        ("Kim Nguyen", "kim.nguyen@example.com", "+1-555-0111"),
        ("Liam O'Brien", "liam.obrien@example.com", "+1-555-0112"),
        ("Maya Patel", "maya.patel@example.com", "+1-555-0113"),
        ("Noah Williams", "noah.williams@example.com", "+1-555-0114"),
        ("Olivia Garcia", "olivia.garcia@example.com", "+1-555-0115"),
    ]

    candidates = []
    for i, (name, email, phone) in enumerate(candidates_data):
        c = Candidate(
            name=name,
            email=email,
            phone=phone,
            created_at=now - timedelta(days=25 - i),
        )
        db.add(c)
        candidates.append(c)
    db.flush()

    # --- Applications across stages ---
    stages = ["applied", "screening", "phone_screen", "interview", "technical", "offer", "hired", "rejected"]
    stage_assignments = [
        (0, 0, "interview"),    # Alice -> Frontend -> interview
        (1, 0, "technical"),    # Bob -> Frontend -> technical
        (2, 0, "offer"),        # Carol -> Frontend -> offer
        (3, 0, "applied"),      # David -> Frontend -> applied
        (4, 0, "screening"),    # Eva -> Frontend -> screening
        (5, 1, "phone_screen"), # Frank -> Backend -> phone_screen
        (6, 1, "interview"),    # Grace -> Backend -> interview
        (7, 1, "hired"),        # Hiro -> Backend -> hired
        (8, 1, "applied"),      # Isla -> Backend -> applied
        (9, 1, "screening"),    # Jake -> Backend -> screening
        (10, 2, "applied"),     # Kim -> Designer -> applied
        (11, 2, "screening"),   # Liam -> Designer -> screening
        (12, 2, "phone_screen"),# Maya -> Designer -> phone_screen
        (13, 2, "rejected"),    # Noah -> Designer -> rejected
        (14, 2, "applied"),     # Olivia -> Designer -> applied
    ]

    applications = []
    for cand_idx, job_idx, stage in stage_assignments:
        app = Application(
            job_id=jobs[job_idx].id,
            candidate_id=candidates[cand_idx].id,
            stage=stage,
            applied_at=now - timedelta(days=random.randint(1, 20)),
            updated_at=now - timedelta(hours=random.randint(1, 48)),
        )
        db.add(app)
        applications.append(app)
    db.flush()

    # --- Interviews for candidates in interview+ stages ---
    interviews_created = 0
    for app in applications:
        if app.stage in ("interview", "technical", "offer", "hired"):
            interview = Interview(
                application_id=app.id,
                scheduled_at=now + timedelta(hours=random.randint(-48, 72)),
                duration_minutes=random.choice([30, 45, 60]),
                status="completed" if app.stage in ("technical", "offer", "hired") else "scheduled",
                location=random.choice(["Zoom", "Google Meet", "On-site Room A", "On-site Room B"]),
            )
            db.add(interview)
            db.flush()
            interviews_created += 1

            # Add scorecards for completed interviews
            if interview.status == "completed":
                scorecard = Scorecard(
                    interview_id=interview.id,
                    overall_rating=round(random.uniform(2.5, 5.0), 2),
                    recommendation=random.choice(["strong_yes", "yes", "neutral", "no"]),
                    notes=f"Good {random.choice(['technical skills', 'communication', 'problem-solving', 'culture fit'])} demonstrated.",
                )
                db.add(scorecard)
                db.flush()

                for dimension in ["Technical Skills", "Communication", "Culture Fit"]:
                    item = ScoreItem(
                        scorecard_id=scorecard.id,
                        dimension=dimension,
                        rating=round(random.uniform(2.0, 5.0), 2),
                        comments=f"Evaluated {dimension.lower()}.",
                    )
                    db.add(item)

    db.commit()

    return {
        "seeded": True,
        "jobs": len(jobs),
        "candidates": len(candidates),
        "applications": len(applications),
        "interviews": interviews_created,
    }


@router.post("/seed")
def seed_data(db: Session = Depends(get_db)):
    """Populate database with sample data for development. Idempotent — clears existing data first."""
    # Clear existing data in dependency order
    db.query(ScoreItem).delete()
    db.query(Scorecard).delete()
    db.query(Interview).delete()
    db.query(Application).delete()
    db.query(Candidate).delete()
    db.query(Job).delete()
    db.commit()

    return _seed_database(db)
