"""Seed the database with sample data for analytics testing.

Creates 3 jobs, 15 candidates across various stages, and a few scorecards
to provide meaningful analytics chart data.

Usage:
    python -m scripts.seed_analytics
"""

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from src.models.database import SessionLocal, engine
from src.models.models import (
    Application,
    Base,
    Candidate,
    Interview,
    Job,
    Scorecard,
    ScoreItem,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def seed() -> None:
    """Populate database with sample analytics data."""
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()

    try:
        # Check if data already exists
        if db.query(Job).count() > 0:
            print("Database already seeded. Skipping.")
            return

        now = _utcnow()

        # --- Jobs ---
        jobs = [
            Job(
                id=uuid.uuid4(),
                title="Senior Backend Engineer",
                description="Build scalable Python microservices.",
                requirements="5+ years Python, FastAPI, PostgreSQL",
                status="open",
                created_at=now - timedelta(days=45),
                updated_at=now,
            ),
            Job(
                id=uuid.uuid4(),
                title="Frontend Developer",
                description="Create responsive React applications.",
                requirements="3+ years React, TypeScript, Tailwind",
                status="open",
                created_at=now - timedelta(days=30),
                updated_at=now,
            ),
            Job(
                id=uuid.uuid4(),
                title="Product Designer",
                description="Design user experiences for our SaaS platform.",
                requirements="Portfolio, Figma, user research experience",
                status="closed",
                created_at=now - timedelta(days=60),
                updated_at=now - timedelta(days=5),
            ),
        ]
        db.add_all(jobs)
        db.flush()

        # --- Candidates (15) ---
        candidate_data = [
            ("Alice Johnson", "alice@example.com", "555-0101"),
            ("Bob Smith", "bob@example.com", "555-0102"),
            ("Carol Davis", "carol@example.com", "555-0103"),
            ("Dan Wilson", "dan@example.com", "555-0104"),
            ("Eve Martinez", "eve@example.com", "555-0105"),
            ("Frank Lee", "frank@example.com", "555-0106"),
            ("Grace Kim", "grace@example.com", "555-0107"),
            ("Hank Brown", "hank@example.com", "555-0108"),
            ("Iris Chen", "iris@example.com", "555-0109"),
            ("Jack Taylor", "jack@example.com", "555-0110"),
            ("Karen White", "karen@example.com", "555-0111"),
            ("Liam Harris", "liam@example.com", "555-0112"),
            ("Maya Clark", "maya@example.com", "555-0113"),
            ("Noah Lewis", "noah@example.com", "555-0114"),
            ("Olivia Walker", "olivia@example.com", "555-0115"),
        ]
        candidates = []
        for name, email, phone in candidate_data:
            c = Candidate(id=uuid.uuid4(), name=name, email=email, phone=phone)
            candidates.append(c)
        db.add_all(candidates)
        db.flush()

        # --- Applications across various stages ---
        # Job 0: Senior Backend Engineer (6 applicants, 1 hired)
        stage_assignments_job0 = [
            ("applied", 40),
            ("screening", 35),
            ("interview", 25),
            ("technical", 18),
            ("offer", 10),
            ("hired", 8),
        ]
        # Job 1: Frontend Developer (5 applicants)
        stage_assignments_job1 = [
            ("applied", 28),
            ("phone_screen", 22),
            ("interview", 15),
            ("rejected", 14),
            ("offer", 5),
        ]
        # Job 2: Product Designer (4 applicants, 1 hired)
        stage_assignments_job2 = [
            ("applied", 55),
            ("screening", 45),
            ("interview", 30),
            ("hired", 20),
        ]

        applications = []
        app_idx = 0

        for job_idx, assignments in enumerate(
            [stage_assignments_job0, stage_assignments_job1, stage_assignments_job2]
        ):
            for stage, days_ago in assignments:
                if app_idx >= len(candidates):
                    break
                applied_at = now - timedelta(days=days_ago)
                updated_at = now - timedelta(days=max(0, days_ago - 5))
                app = Application(
                    id=uuid.uuid4(),
                    job_id=jobs[job_idx].id,
                    candidate_id=candidates[app_idx].id,
                    stage=stage,
                    applied_at=applied_at,
                    updated_at=updated_at,
                )
                applications.append(app)
                app_idx += 1

        db.add_all(applications)
        db.flush()

        # --- Interviews for candidates past screening ---
        interviews = []
        interview_stages = {"interview", "technical", "offer", "hired"}
        for app in applications:
            if app.stage in interview_stages:
                interview = Interview(
                    id=uuid.uuid4(),
                    application_id=app.id,
                    scheduled_at=app.updated_at - timedelta(days=2),
                    duration_minutes=45,
                    status="completed",
                    location="Video Call",
                )
                interviews.append(interview)
        db.add_all(interviews)
        db.flush()

        # --- Scorecards for completed interviews ---
        for interview in interviews[:5]:
            sc = Scorecard(
                id=uuid.uuid4(),
                interview_id=interview.id,
                overall_rating=4.2,
                recommendation="yes",
                notes="Strong candidate with good technical skills.",
                created_at=interview.scheduled_at + timedelta(hours=1),
            )
            db.add(sc)
            db.flush()

            for dim, rating in [
                ("Technical Skills", 4.5),
                ("Communication", 4.0),
                ("Culture Fit", 4.0),
            ]:
                item = ScoreItem(
                    id=uuid.uuid4(),
                    scorecard_id=sc.id,
                    dimension=dim,
                    rating=rating,
                    comments=f"Good {dim.lower()}.",
                )
                db.add(item)

        db.commit()
        print(f"Seeded: {len(jobs)} jobs, {len(candidates)} candidates, "
              f"{len(applications)} applications, {len(interviews)} interviews")

    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()
