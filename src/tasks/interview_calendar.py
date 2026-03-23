"""Interview calendar task: display weekly interview schedule from the CLI."""

from datetime import datetime, timedelta, timezone

from src.core.database import SessionLocal
from src.services.interview_service import get_weekly_interviews, enrich_interview_response
from src.utils.logger import get_logger

logger = get_logger(__name__)

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def run(week_offset: int = 0) -> None:
    """Print the weekly interview calendar to stdout.

    Args:
        week_offset: Number of weeks from the current week (0 = this week, 1 = next week, -1 = last week).
    """
    now = datetime.now(timezone.utc)
    week_start = now - timedelta(days=now.weekday()) + timedelta(weeks=week_offset)
    week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)

    db = SessionLocal()
    try:
        result = get_weekly_interviews(db, week_start=week_start)
    finally:
        db.close()

    interviews = result["interviews"]
    ws = result["week_start"]
    we = result["week_end"]

    print(f"\n{'=' * 60}")
    print(f"  Interview Calendar: {ws.strftime('%b %d')} - {we.strftime('%b %d, %Y')}")
    print(f"  Total interviews: {result['total_count']}")
    print(f"{'=' * 60}")

    if not interviews:
        print("\n  No interviews scheduled for this week.\n")
        return

    # Group interviews by day of week
    by_day: dict[int, list] = {i: [] for i in range(7)}
    for interview in interviews:
        enriched = enrich_interview_response(interview)
        day_idx = interview.scheduled_at.weekday()
        by_day[day_idx].append(enriched)

    for day_idx in range(7):
        day_interviews = by_day[day_idx]
        day_date = ws + timedelta(days=day_idx)
        header = f"\n  {DAYS[day_idx]} ({day_date.strftime('%b %d')})"

        if not day_interviews:
            print(f"{header} - No interviews")
            continue

        print(f"{header} - {len(day_interviews)} interview(s)")
        print(f"  {'-' * 40}")

        for item in day_interviews:
            time_str = item["scheduled_at"].strftime("%H:%M")
            duration = item["duration_minutes"]
            candidate = item.get("candidate_name") or "Unknown"
            job = item.get("job_title") or "Unknown"
            location = item.get("location") or "TBD"
            status = item["status"]

            print(f"    {time_str} ({duration}min) | {candidate}")
            print(f"           Job: {job} | Location: {location} | Status: {status}")

    print()
