"""Application configuration loaded from environment variables."""

from functools import lru_cache
import os
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel, Field

load_dotenv()


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_int(value: str | None, default: int) -> int:
    if value is None or not value.strip():
        return default
    return int(value.strip())


def _parse_origins(frontend_url: str, allowed_origins_raw: str) -> List[str]:
    origins: List[str] = []
    for candidate in [frontend_url, *allowed_origins_raw.split(",")]:
        cleaned = candidate.strip().rstrip("/")
        if cleaned and cleaned != "*" and cleaned not in origins:
            origins.append(cleaned)
    return origins


def _sanitize_gemini_model(value: str | None, default: str = "gemini-3.5-flash-lite") -> str:
    cleaned = (value or "").strip()
    if not cleaned or "=" in cleaned or any(ch.isspace() for ch in cleaned):
        return default
    return cleaned


class Settings(BaseModel):
    """Runtime configuration for EcoSort AI backend."""

    database_url: str = Field(default_factory=lambda: os.getenv("DATABASE_URL", "").strip())
    direct_database_url: str = Field(
        default_factory=lambda: os.getenv("DIRECT_DATABASE_URL", "").strip()
    )
    gemini_api_key: str = Field(default_factory=lambda: os.getenv("GEMINI_API_KEY", "").strip())
    gemini_model: str = Field(
        default_factory=lambda: _sanitize_gemini_model(os.getenv("GEMINI_MODEL"))
    )
    jwt_secret_key: str = Field(default_factory=lambda: os.getenv("JWT_SECRET_KEY", "").strip())
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(
        default_factory=lambda: _parse_int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES"), 60)
    )
    frontend_url: str = Field(
        default_factory=lambda: os.getenv("FRONTEND_URL", "http://localhost:5500").strip()
    )
    allowed_origins_raw: str = Field(
        default_factory=lambda: os.getenv(
            "ALLOWED_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500"
        )
    )
    max_upload_size_mb: int = Field(
        default_factory=lambda: _parse_int(os.getenv("MAX_UPLOAD_SIZE_MB"), 8)
    )
    analyze_rate_limit_per_minute: int = Field(
        default_factory=lambda: _parse_int(os.getenv("ANALYZE_RATE_LIMIT_PER_MINUTE"), 10)
    )
    environment: str = Field(
        default_factory=lambda: os.getenv("ENVIRONMENT", "development").strip().lower()
    )
    cookie_secure: bool = Field(
        default_factory=lambda: _parse_bool(
            os.getenv("COOKIE_SECURE"),
            os.getenv("ENVIRONMENT", "development").strip().lower() == "production",
        )
    )
    cloudinary_cloud_name: str = Field(
        default_factory=lambda: os.getenv("CLOUDINARY_CLOUD_NAME", "").strip()
    )
    cloudinary_api_key: str = Field(
        default_factory=lambda: os.getenv("CLOUDINARY_API_KEY", "").strip()
    )
    cloudinary_api_secret: str = Field(
        default_factory=lambda: os.getenv("CLOUDINARY_API_SECRET", "").strip()
    )

    @property
    def allowed_origins(self) -> List[str]:
        """Return deduplicated non-wildcard CORS origins."""
        return _parse_origins(self.frontend_url, self.allowed_origins_raw)

    @property
    def max_upload_bytes(self) -> int:
        """Maximum allowed upload size in bytes."""
        return self.max_upload_size_mb * 1024 * 1024

    @property
    def effective_jwt_secret(self) -> str:
        """Return configured JWT secret or raise in production if missing."""
        if self.jwt_secret_key:
            return self.jwt_secret_key
        if self.environment == "production":
            raise RuntimeError("JWT_SECRET_KEY environment variable must be configured in production.")
        return "ecosort-dev-only-insecure-secret-change-me"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
