"""Foundation tests for HireFlow."""

from click.testing import CliRunner

from src.config import Settings
from src.main import cli
from src.utils.rate_limiter import RateLimiter
from src.utils.retry import retry


class TestCLI:
    def test_help_shows_usage(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "HireFlow" in result.output

    def test_version_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert "0.1.0" in result.output

    def test_info_command(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["info"])
        assert result.exit_code == 0
        assert "HireFlow" in result.output

    def test_run_no_task(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["run"])
        assert result.exit_code == 0
        assert "Available tasks" in result.output

    def test_verbose_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--verbose", "info"])
        assert result.exit_code == 0


class TestConfig:
    def test_defaults(self) -> None:
        s = Settings()
        assert s.APP_NAME == "HireFlow"
        assert s.APP_ENV == "development"
        assert s.is_development is True
        assert s.is_production is False

    def test_cors_origins_parsed(self) -> None:
        s = Settings()
        assert isinstance(s.CORS_ORIGINS, list)
        assert len(s.CORS_ORIGINS) >= 1


class TestRetry:
    def test_succeeds_first_try(self) -> None:
        call_count = 0

        @retry(max_attempts=3, base_delay=0.01)
        def succeed() -> str:
            nonlocal call_count
            call_count += 1
            return "ok"

        assert succeed() == "ok"
        assert call_count == 1

    def test_retries_on_failure(self) -> None:
        call_count = 0

        @retry(max_attempts=3, base_delay=0.01, exceptions=(ValueError,))
        def fail_then_succeed() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ValueError("not yet")
            return "ok"

        assert fail_then_succeed() == "ok"
        assert call_count == 3


class TestRateLimiter:
    def test_acquire_tokens(self) -> None:
        rl = RateLimiter(rate=100, capacity=10)
        assert rl.acquire(1.0, blocking=False) is True

    def test_exhaustion_non_blocking(self) -> None:
        rl = RateLimiter(rate=1, capacity=1)
        assert rl.acquire(1.0, blocking=False) is True
        assert rl.acquire(1.0, blocking=False) is False
