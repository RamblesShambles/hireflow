"""HireFlow CLI entry point.

Usage:
    python -m src.main --help
"""

import signal
import sys

import click

from src.config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# --- Graceful shutdown ---

_shutdown_requested = False


def _handle_signal(signum: int, _frame: object) -> None:
    global _shutdown_requested
    sig_name = signal.Signals(signum).name
    logger.info("Received %s, shutting down gracefully...", sig_name)
    _shutdown_requested = True


signal.signal(signal.SIGINT, _handle_signal)
signal.signal(signal.SIGTERM, _handle_signal)


def is_shutdown_requested() -> bool:
    """Check whether a shutdown signal has been received."""
    return _shutdown_requested


# --- CLI ---


@click.group(invoke_without_command=True)
@click.option("--verbose", "-v", is_flag=True, help="Enable verbose (DEBUG) logging.")
@click.option("--quiet", "-q", is_flag=True, help="Suppress all output except errors.")
@click.version_option(version="0.1.0", prog_name="HireFlow")
@click.pass_context
def cli(ctx: click.Context, verbose: bool, quiet: bool) -> None:
    """HireFlow - Hire Smarter, Faster.

    Applicant tracking system with Kanban pipeline, interview scheduling,
    and team scorecards.
    """
    ctx.ensure_object(dict)

    # Resolve log level from flags
    if verbose:
        level = "DEBUG"
    elif quiet:
        level = "ERROR"
    else:
        level = settings.LOG_LEVEL

    ctx.obj["log_level"] = level

    # Reconfigure root logger
    root = get_logger("src", level=level)
    root.setLevel(level)

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command()
@click.pass_context
def info(ctx: click.Context) -> None:
    """Show current configuration and environment."""
    click.echo(f"App:         {settings.APP_NAME}")
    click.echo(f"Environment: {settings.APP_ENV}")
    click.echo(f"Log level:   {ctx.obj['log_level']}")
    click.echo(f"Database:    {settings.DATABASE_URL[:40]}...")
    click.echo(f"Upload dir:  {settings.UPLOAD_DIR}")


TASK_REGISTRY: dict[str, str] = {
    "interview-calendar": "src.tasks.interview_calendar",
    "seed-data": "src.tasks.seed_data",
}


@cli.command()
@click.argument("task_name", required=False)
@click.pass_context
def run(ctx: click.Context, task_name: str | None) -> None:
    """Run an automation task by name.

    If no TASK_NAME is given, lists available tasks.
    """
    if task_name is None:
        click.echo("Available tasks:")
        for name in TASK_REGISTRY:
            click.echo(f"  {name}")
        return

    if task_name not in TASK_REGISTRY:
        click.echo(f"Task '{task_name}' is not registered. Add it to src/tasks/.")
        return

    import importlib
    module_path = TASK_REGISTRY[task_name]
    module = importlib.import_module(module_path)
    logger.info("Running task: %s", task_name)
    module.run()


@cli.command("init-db")
def init_db_cmd() -> None:
    """Create all database tables."""
    from src.core.database import init_db
    init_db()
    click.echo("Database tables created.")


@cli.command("seed")
def seed_cmd() -> None:
    """Seed the database with sample data."""
    from src.core.database import init_db, SessionLocal
    init_db()
    from src.api.seed import _seed_database
    db = SessionLocal()
    try:
        from src.models.scorecard import ScoreItem, Scorecard
        from src.models.interview import Interview
        from src.models.application import Application
        from src.models.candidate import Candidate
        from src.models.job import Job
        db.query(ScoreItem).delete()
        db.query(Scorecard).delete()
        db.query(Interview).delete()
        db.query(Application).delete()
        db.query(Candidate).delete()
        db.query(Job).delete()
        db.commit()
        result = _seed_database(db)
        click.echo(f"Seeded: {result['jobs']} jobs, {result['candidates']} candidates, "
                    f"{result['applications']} applications, {result['interviews']} interviews")
    finally:
        db.close()


@cli.command()
def serve() -> None:
    """Start the HireFlow API server (uvicorn)."""
    logger.info("Starting HireFlow API server...")
    try:
        import uvicorn  # noqa: F811

        uvicorn.run(
            "src.api:app",
            host="0.0.0.0",
            port=8000,
            reload=settings.is_development,
        )
    except ImportError:
        click.echo("uvicorn is not installed. Run: pip install uvicorn")
        sys.exit(1)


def main() -> None:
    """Entry point for python -m src.main."""
    cli()


if __name__ == "__main__":
    main()
