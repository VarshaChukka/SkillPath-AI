"""Environment-backed application configuration."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str
    secret_key: str
    cors_origins: tuple[str, ...]
    upload_dir: str
    max_upload_bytes: int

    @classmethod
    def from_environment(cls) -> "Settings":
        origins = tuple(
            origin.strip()
            for origin in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:5173,http://127.0.0.1:5173",
            ).split(",")
            if origin.strip()
        )
        app_env = os.getenv("APP_ENV", "development")
        secret = os.getenv("APP_SECRET_KEY", "development-only-change-me-not-for-production")
        if app_env == "production" and (len(secret.encode()) < 32 or secret.startswith(("development-only", "replace-with"))):
            raise ValueError("Production requires a random APP_SECRET_KEY of at least 32 bytes")
        database_url = os.getenv("DATABASE_URL", "sqlite:///./skillpath.db")
        if database_url.startswith(("postgres://", "postgresql://")):
            database_url = "postgresql+psycopg://" + database_url.split("://", 1)[1]
        if app_env == "production" and not database_url.startswith("postgresql+psycopg://"):
            raise ValueError("Production requires PostgreSQL")
        return cls(
            app_env=app_env,
            database_url=database_url,
            secret_key=secret,
            cors_origins=origins,
            upload_dir=os.getenv("UPLOAD_DIR", "/tmp/skillpath-resumes"),
            max_upload_bytes=int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024))),
        )


settings = Settings.from_environment()
