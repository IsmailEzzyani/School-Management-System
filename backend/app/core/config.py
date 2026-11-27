"""Application settings, loaded from environment variables.

A single `.env` file at the repository root (or environment) configures the
backend. See `.env.example` for all available keys.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration for the backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- Application -----------------------------------------------------
    APP_NAME: str = "School Management System"
    ENVIRONMENT: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    # --- Database --------------------------------------------------------
    # PostgreSQL async driver in production, e.g.
    #   postgresql+asyncpg://user:pass@postgres:5432/school
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://school:school@localhost:5432/school",
        description="Async SQLAlchemy database URL.",
    )

    # --- JWT auth --------------------------------------------------------
    JWT_SECRET_KEY: str = "change-me-in-production-use-a-long-random-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # --- Passwords -------------------------------------------------------
    BCRYPT_ROUNDS: int = 12

    # --- Login rate limiting --------------------------------------------
    LOGIN_RATE_LIMIT_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 300

    # --- CORS ------------------------------------------------------------
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    # --- Seeding ---------------------------------------------------------
    ADMIN_EMAIL: str = "ismail.ezzyani.03@gmail.com"
    ADMIN_PASSWORD: str = "ismail2003"
    ADMIN_FULL_NAME: str = "School Admin"

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
