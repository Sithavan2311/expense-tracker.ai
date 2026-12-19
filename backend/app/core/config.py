from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_ENV_FILE = Path(__file__).resolve().parents[3] / '.env'


class Settings(BaseSettings):
    """Application settings loaded from root .env file or OS environment variables."""

    model_config = SettingsConfigDict(
        env_file=(str(ROOT_ENV_FILE), '.env'),
        env_file_encoding='utf-8',
        case_sensitive=False,
        extra='ignore',
    )

    APP_NAME: str = 'Expense Tracker API'
    APP_ENV: str = 'development'
    DEBUG: bool = False

    POSTGRES_DB: str = 'expense_tracker'
    POSTGRES_USER: str = 'postgres'
    POSTGRES_PASSWORD: str = ''
    DATABASE_URL: str = Field(
        default='postgresql+psycopg://postgres:postgres@localhost:5432/expense_tracker'
    )
    DB_POOL_SIZE: int = Field(default=10, ge=1, le=100)
    DB_MAX_OVERFLOW: int = Field(default=20, ge=0, le=200)
    DB_POOL_TIMEOUT: int = Field(default=30, ge=1, le=120)
    DB_POOL_RECYCLE: int = Field(default=1800, ge=60)

    JWT_SECRET_KEY: str = Field(
        default='dev-only-insecure-secret-key-change-in-production-32chars'
    )
    JWT_ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    CORS_ORIGINS: str = 'http://localhost:5173,http://127.0.0.1:5173'
    REDIS_URL: str = ''
    RATE_LIMIT_ENABLED: bool = True

    AI_API_KEY: str = ''
    AI_MODEL: str = 'gemini-2.5-flash'
    AI_API_BASE_URL: str = 'https://generativelanguage.googleapis.com/v1beta/models'
    AI_TIMEOUT_SECONDS: float = 8.0

    FRONTEND_URL: str = 'http://localhost:5173'
    SMTP_HOST: str = ''
    SMTP_PORT: int = Field(default=587, ge=1, le=65535)
    SMTP_USERNAME: str = ''
    SMTP_PASSWORD: str = ''
    SMTP_FROM_EMAIL: str = 'no-reply@expensetracker.local'
    SMTP_USE_TLS: bool = True
    SMTP_TIMEOUT_SECONDS: float = 10.0

    @model_validator(mode='after')
    def resolve_and_validate_config(self) -> 'Settings':
        if self.DATABASE_URL.startswith('postgres://'):
            self.DATABASE_URL = self.DATABASE_URL.replace('postgres://', 'postgresql+psycopg://', 1)
        elif self.DATABASE_URL.startswith('postgresql://'):
            self.DATABASE_URL = self.DATABASE_URL.replace('postgresql://', 'postgresql+psycopg://', 1)

        if 'YOUR_PG_PASSWORD' in self.DATABASE_URL and self.POSTGRES_PASSWORD and 'YOUR_PG_PASSWORD' not in self.POSTGRES_PASSWORD:
            encoded_user = quote_plus(self.POSTGRES_USER)
            encoded_pw = quote_plus(self.POSTGRES_PASSWORD)
            self.DATABASE_URL = (
                f'postgresql+psycopg://{encoded_user}:{encoded_pw}@localhost:5432/{self.POSTGRES_DB}'
            )

        if self.APP_ENV.lower() == 'production':
            if (
                self.JWT_SECRET_KEY.startswith('dev-only')
                or self.JWT_SECRET_KEY.startswith('replace-with')
                or len(self.JWT_SECRET_KEY) < 32
            ):
                raise ValueError(
                    'Production environment requires a secure JWT_SECRET_KEY (at least 32 characters).'
                )
            if (
                'postgres:postgres@localhost' in self.DATABASE_URL
                or 'YOUR_PG_PASSWORD' in self.DATABASE_URL
            ):
                raise ValueError(
                    'Production environment cannot use a default or placeholder DATABASE_URL.'
                )
            if '*' in self.cors_origin_list:
                raise ValueError(
                    'Production environment cannot allow wildcard (*) CORS_ORIGINS.'
                )
            if not self.REDIS_URL.strip():
                raise ValueError(
                    'Production environment requires REDIS_URL (token revocation and '
                    'rate limiting must be shared across workers, not per-process memory).'
                )
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(',') if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
