"""HireFlow configuration loaded from environment variables."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from project root
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)


class Settings:
    """Application settings sourced from environment variables."""

    def __init__(self) -> None:
        # Database
        self.DATABASE_URL: str = os.getenv(
            "DATABASE_URL", "postgresql://user:password@localhost:5432/hireflow"
        )

        # Security
        self.SECRET_KEY: str = os.getenv("SECRET_KEY", "change-me-to-a-random-secret-key")

        # CORS
        self.CORS_ORIGINS: list[str] = [
            o.strip()
            for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
            if o.strip()
        ]

        # Application
        self.APP_NAME: str = os.getenv("APP_NAME", "HireFlow")
        self.APP_ENV: str = os.getenv("APP_ENV", "development")
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
        self.LOG_FILE: str = os.getenv("LOG_FILE", "logs/hireflow.log")

        # File uploads
        self.UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads/resumes")
        self.MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        return self.APP_ENV == "development"


settings = Settings()
