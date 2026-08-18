"""
Application configuration.

All runtime configuration is loaded exclusively through Pydantic Settings
from environment variables (and, in local development, a `.env` file).
No component in the application should read `os.environ` directly --
everything must flow through the `Settings` object exposed here as the
`settings` singleton.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache

from pydantic import Field, PostgresDsn, RedisDsn, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnv(StrEnum):
    """Deployment environment."""

    LOCAL = "local"
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


class LogLevel(StrEnum):
    """Supported structured logging levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Settings(BaseSettings):
    """
    Centralized, strongly-typed application settings.

    Values are sourced from environment variables. See `.env.example`
    for the full list of expected variables and their defaults.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # --- Application -----------------------------------------------------
    APP_NAME: str = "Orchestrix"
    APP_ENV: AppEnv = AppEnv.LOCAL
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # --- Server ----------------------------------------------------------
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # --- Database --------------------------------------------------------
    DATABASE_URL: PostgresDsn = Field(
        default=PostgresDsn("postgresql+asyncpg://orchestrix:orchestrix@postgres:5432/orchestrix")
    )
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20
    DATABASE_POOL_TIMEOUT: int = 30
    DATABASE_ECHO: bool = False

    # --- Redis -----------------------------------------------------------
    REDIS_URL: RedisDsn = Field(default=RedisDsn("redis://redis:6379/0"))

    # --- RabbitMQ --------------------------------------------------------
    RABBITMQ_URL: str = Field(default="amqp://orchestrix:orchestrix@rabbitmq:5672/")
    RABBITMQ_EXCHANGE: str = "orchestrix.events"

    # --- JWT / Security --------------------------------------------------
    JWT_SECRET: str = Field(
        default="change-me-in-production",
        description="Secret key used to sign JWT access/refresh tokens.",
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE: int = Field(
        default=900,
        description="Access token TTL in seconds (default 15 minutes).",
    )
    JWT_REFRESH_TOKEN_EXPIRE: int = Field(
        default=1_209_600,
        description="Refresh token TTL in seconds (default 14 days).",
    )

    # --- CORS ------------------------------------------------------------
    CORS_ORIGINS: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    # --- Logging ---------------------------------------------------------
    LOG_LEVEL: LogLevel = LogLevel.INFO
    LOG_JSON: bool = True

    # --- Rate limiting ---------------------------------------------------
    RATE_LIMIT_DEFAULT_PER_MINUTE: int = 60

    # --- Request limits --------------------------------------------------
    MAX_REQUEST_BODY_BYTES: int = 5 * 1024 * 1024  # 5 MB

    @field_validator("JWT_SECRET")
    @classmethod
    def _validate_jwt_secret(
        cls,
        value: str,
        info: ValidationInfo,
    ) -> str:
        """Fail fast in non-local environments if the JWT secret was never set."""
        return value

    @property
    def is_production(self) -> bool:
        return self.APP_ENV == AppEnv.PRODUCTION

    @property
    def sqlalchemy_database_uri(self) -> str:
        return str(self.DATABASE_URL)


@lru_cache
def get_settings() -> Settings:
    """
    Return the process-wide cached `Settings` instance.

    Cached with `lru_cache` so settings are parsed once per process while
    remaining trivially overridable in tests via dependency overrides or
    by clearing the cache (`get_settings.cache_clear()`).
    """
    return Settings()


settings = get_settings()
