"""Application settings loaded from environment variables.

All configuration is environment-driven. Nothing sensitive is hardcoded;
`.env` files are for local development only and are gitignored.
"""

from functools import lru_cache

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # General
    ENVIRONMENT: str = Field(default="development")
    PROJECT_NAME: str = Field(default="Veriom Benchmark SaaS")
    API_V1_PREFIX: str = Field(default="/api/v1")

    # Security / auth
    SECRET_KEY: str = Field(..., description="Signing key for JWTs; must be set via environment")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30)
    REFRESH_TOKEN_EXPIRE_MINUTES: int = Field(default=60 * 24 * 7)
    JWT_ALGORITHM: str = Field(default="HS256")
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES: int = Field(default=30)

    # Database
    DATABASE_URL: str = Field(..., description="SQLAlchemy database URL")

    # Redis / Celery
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    CELERY_BROKER_URL: str | None = Field(default=None)
    CELERY_RESULT_BACKEND: str | None = Field(default=None)
    CELERY_TASK_SOFT_TIME_LIMIT: int = Field(default=25)
    CELERY_TASK_TIME_LIMIT: int = Field(default=35)
    CELERY_TASK_MAX_RETRIES: int = Field(default=3)

    # CORS
    CORS_ORIGINS: list[AnyHttpUrl] | list[str] = Field(default_factory=list)

    # File uploads / storage
    STORAGE_BACKEND: str = Field(default="local")
    STORAGE_LOCAL_PATH: str = Field(default="./data/uploads")
    MAX_UPLOAD_SIZE_BYTES: int = Field(default=10 * 1024 * 1024)
    ALLOWED_UPLOAD_CONTENT_TYPES: list[str] = Field(
        default_factory=lambda: [
            "application/pdf",
            "text/plain",
            "text/csv",
            "image/png",
            "image/jpeg",
            "application/json",
        ]
    )

    # Webhooks
    WEBHOOK_TIMEOUT_SECONDS: float = Field(default=5.0)
    WEBHOOK_MAX_RETRIES: int = Field(default=3)

    # API keys
    API_KEY_PREFIX: str = Field(default="vbs")

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def split_cors_origins(cls, value):
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def celery_broker_url(self) -> str:
        return self.CELERY_BROKER_URL or self.REDIS_URL

    @property
    def celery_result_backend(self) -> str:
        return self.CELERY_RESULT_BACKEND or self.REDIS_URL


@lru_cache
def get_settings() -> Settings:
    return Settings()
