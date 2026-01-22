import os
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENV: Literal["dev", "prod", "staging"] = Field(default="dev")
    IDENTITY_DB_URL: str = Field(default="postgresql+asyncpg://admin:admin_password@localhost:5432/project_atlas")
    NAVIGATE_JWT_SECRET: str = Field(default="")
    REDIS_URL: str = Field(default="redis://localhost:6379/0")
    CORS_ORIGINS: str = Field(default="")
    
    # Service Discovery
    NAVIGATE_PSK: str = Field(default="navigate_psk_dev")
    SERVICE_NAME: str = Field(default="identity-service")
    SERVICE_PORT: int = Field(default=8030)
    ENABLE_SERVICE_REGISTRY: bool = Field(default=True)
    
    # Driver Verification
    DIGILOCKER_API_KEY: str = Field(default="")
    DIGILOCKER_BASE_URL: str = Field(default="https://api.digitallocker.gov.in/public/oauth2/1")
    SUPPORT_ENCRYPTION_KEY: str = Field(default="")  # 32-byte Fernet key for PII encryption

    def _to_async_url(self, url: str) -> str:
        if url.startswith("postgresql+asyncpg://"):
            return url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def database_url(self) -> str:
        return self._to_async_url(self.IDENTITY_DB_URL)

    @model_validator(mode="after")
    def _validate_critical(self) -> "Settings":
        for key in ["IDENTITY_DB_URL", "NAVIGATE_JWT_SECRET"]:
            value = getattr(self, key)
            if value is None or not str(value).strip():
                raise ValueError(f"{key} is required")

        if self.ENV in {"prod", "staging"}:
            for key in ["IDENTITY_DB_URL", "NAVIGATE_JWT_SECRET", "DIGILOCKER_API_KEY", "SUPPORT_ENCRYPTION_KEY"]:
                if os.getenv(key) is None:
                    raise ValueError(f"{key} must be set explicitly when ENV={self.ENV}")
        return self


settings = Settings()
