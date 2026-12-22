from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "De Dhakka! API"
    app_version: str = "0.3.0"
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://dedhakka:local_dev_only_change_me@db:5432/dedhakka"
    cors_origins: str = "http://localhost:5173"
    log_level: str = "INFO"
    secret_key: str = "dev_only_change_this_secret_key_please_32_chars"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 20
    refresh_token_days: int = 30
    otp_expiry_minutes: int = 5
    otp_max_attempts: int = 5
    google_client_id: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_production_secrets(self):
        if self.app_env.lower() == "production" and (self.secret_key.startswith("dev_only") or len(self.secret_key) < 32):
            raise ValueError("Production requires a unique SECRET_KEY of at least 32 characters")
        return self

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
