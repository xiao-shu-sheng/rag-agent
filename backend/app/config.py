from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "RAG Agent"
    postgres_uri: str
    redis_url: str = "redis://localhost:6379/0"
    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    verification_code_seconds: int = 300
    qq_email: str = Field(min_length=3)
    qq_email_auth_code: str = Field(min_length=1)
    qq_smtp_host: str = "smtp.qq.com"
    qq_smtp_port: int = Field(default=465, gt=0, le=65535)


@lru_cache
def get_settings() -> Settings:
    return Settings()
