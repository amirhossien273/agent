from functools import lru_cache
from pathlib import Path
from typing import Literal

from cryptography.fernet import Fernet
from pydantic import Field, SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_ignore_empty=True, extra="ignore"
    )

    app_env: Literal["development", "production", "test"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    database_url: str
    jwt_secret: SecretStr
    encryption_key: SecretStr
    access_token_expire_minutes: int = Field(15, ge=1, le=60)
    refresh_token_expire_days: int = Field(14, ge=1, le=90)
    arvan_api_key: SecretStr | None = None
    arvan_base_url: str | None = None
    arvan_allowed_base_urls: list[str] = []
    arvan_default_model: str | None = None
    arvan_image_model: str | None = None
    arvan_image_usd_per_image: float | None = Field(None, ge=0)
    arvan_request_timeout: float = Field(60, ge=1, le=180)
    arvan_max_tokens: int = Field(6000, ge=256, le=32000)
    arvan_temperature: float | None = Field(None, ge=0, le=2)
    arvan_default_tool_calling: bool = False
    arvan_default_structured_output: bool = False
    arvan_input_usd_per_million: float | None = Field(None, ge=0)
    arvan_output_usd_per_million: float | None = Field(None, ge=0)
    workspace_daily_ai_budget_usd: float | None = Field(None, ge=0)
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    media_storage_path: Path = Path("storage/media")
    max_upload_size: int = Field(10 * 1024 * 1024, ge=1024, le=32 * 1024 * 1024)
    worker_concurrency: int = Field(2, ge=1, le=32)
    job_lease_seconds: int = Field(90, ge=15)
    job_timeout_seconds: int = Field(900, ge=30)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"

    @model_validator(mode="after")
    def validate_deployment(self) -> "Settings":
        try:
            database = make_url(self.database_url)
        except ArgumentError as error:
            raise ValueError("DATABASE_URL is invalid") from error
        if database.drivername == "sqlite+aiosqlite":
            if self.app_env == "production":
                raise ValueError("Production requires PostgreSQL")
            if (
                not database.database
                or ":memory:" in database.database
                or database.query.get("mode") == "memory"
            ):
                raise ValueError("SQLite requires a file shared by the API and worker")
        elif database.drivername != "postgresql+asyncpg":
            raise ValueError(
                "DATABASE_URL must use sqlite+aiosqlite or postgresql+asyncpg"
            )
        if len(self.jwt_secret.get_secret_value().encode()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 bytes")
        Fernet(self.encryption_key.get_secret_value().encode())
        if self.app_env == "production" and any(
            not origin.startswith("https://") for origin in self.cors_origins
        ):
            raise ValueError("Production CORS origins must use HTTPS")
        return self


@lru_cache
def settings() -> Settings:
    try:
        return Settings()
    except ValidationError as error:
        fields = sorted(
            {
                str(item["loc"][0]) if item["loc"] else "deployment"
                for item in error.errors(include_input=False, include_context=False)
            }
        )
        raise RuntimeError(
            f"Invalid application configuration: {', '.join(fields)}."
        ) from None
