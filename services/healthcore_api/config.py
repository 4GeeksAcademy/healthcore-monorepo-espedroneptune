"""Validated environment-backed configuration for the API."""

from functools import lru_cache

from pydantic import Field, model_validator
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
    password_reset_secret_key: str | None = Field(
        default=None, validation_alias="PASSWORD_RESET_SECRET_KEY"
    )
    access_token_expire_minutes: int = Field(
        default=30, gt=0, validation_alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )
    password_reset_expire_minutes: int = Field(
        default=30, ge=15, le=60, validation_alias="PASSWORD_RESET_EXPIRE_MINUTES"
    )
    frontend_base_url: str = Field(
        default="http://localhost:5173", validation_alias="FRONTEND_BASE_URL"
    )
    resend_api_key: str | None = Field(default=None, validation_alias="RESEND_API_KEY")
    email_from: str | None = Field(default=None, validation_alias="EMAIL_FROM")
    jwt_algorithm: str = "HS256"

    @model_validator(mode="after")
    def reset_secret_must_be_separate(self) -> "Settings":
        if (
            self.password_reset_secret_key
            and self.secret_key
            and self.password_reset_secret_key == self.secret_key
        ):
            raise ValueError("PASSWORD_RESET_SECRET_KEY must differ from SECRET_KEY")
        return self

    model_config = SettingsConfigDict(
        env_prefix="HEALTHCORE_",
        env_file=".env",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Cache validated settings so configuration stays consistent per process."""
    return Settings()
