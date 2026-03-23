"""Structured logging with file rotation for HireFlow."""

import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path


def get_logger(name: str, level: str | None = None, log_file: str | None = None) -> logging.Logger:
    """Get a configured logger instance.

    Args:
        name: Logger name (typically __name__).
        level: Override log level (defaults to LOG_LEVEL env var or INFO).
        log_file: Override log file path (defaults to LOG_FILE env var).

    Returns:
        Configured logging.Logger instance.
    """
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    resolved_level = level or os.getenv("LOG_LEVEL", "INFO")
    logger.setLevel(getattr(logging, resolved_level.upper(), logging.INFO))

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Console handler
    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    logger.addHandler(console)

    # File handler with rotation
    resolved_file = log_file or os.getenv("LOG_FILE", "logs/hireflow.log")
    try:
        log_dir = Path(resolved_file).parent
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            resolved_file,
            maxBytes=10 * 1024 * 1024,  # 10 MB
            backupCount=5,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except OSError:
        logger.warning("Could not create log file at %s, logging to console only", resolved_file)

    return logger
