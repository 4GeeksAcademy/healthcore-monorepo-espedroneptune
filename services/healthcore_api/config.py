"""Validated environment-backed configuration for the API."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings; deployment-specific values stay in the environment."""

    app_name: str = "HealthCore API"
    app_version: str = "1.0.0"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ]
    secret_key: str | None = Field(default=None, validation_alias="SECRET_KEY")
    access_token_expire_minutes: int = Field(
        default=30, gt=0, validation_alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    jwt_algorithm: str = "HS256"

    model_config = SettingsConfigDict(
        env_prefix="HEALTHCORE_",
        env_file=".env",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cache validated settings so configuration stays consistent per process."""
    return Settings()
