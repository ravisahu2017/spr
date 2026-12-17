from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    APP_NAME: str = "SPR Infra Homes ERP API"
    APP_VERSION: str = "0.1.0"
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "spr-dev-secret-change-in-production"
    COOKIE_SECURE: bool | None = None
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = (
        "postgresql+psycopg://spr_admin:spr_dev_password@postgres:5432/spr_infra_erp"
    )

    STORAGE_BACKEND: str = "local"
    MEDIA_ROOT: str = "/app/storage/media"

    NOTIFICATION_PROVIDER: str = "mock"
    SPR_WHATSAPP_API_URL: str | None = None
    SPR_WHATSAPP_API_TOKEN: str | None = None
    SPR_WHATSAPP_PHONE_NUMBER_ID: str | None = None
    SPR_SMS_API_URL: str | None = None
    SPR_SMS_API_KEY: str | None = None
    SPR_SMS_SENDER_ID: str = "SPRINF"
    PORTAL_PUBLIC_URL: str = "http://localhost:3000"

    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def cookie_secure(self) -> bool:
        if self.COOKIE_SECURE is not None:
            return self.COOKIE_SECURE
        return self.APP_ENV == "production"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()


settings = get_settings()
