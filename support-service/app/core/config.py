import os
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENV: Literal["dev", "prod", "staging"] = Field(default="dev")
    DB_URL: str = Field(default="")
    REDIS_URL: str = Field(default="")
    SUPPORT_ENCRYPTION_KEY: str = Field(default="")
    CORS_ORIGINS: str = Field(default="")
    NAVIGATE_JWT_SECRET: str = Field(default="")
    JWT_SECRET: str = Field(default="")

    PANOPTICON_IDENTITY_URL: str = Field(default="")
    PANOPTICON_TREASURER_URL: str = Field(default="")
    PANOPTICON_NEGOTIATOR_URL: str = Field(default="")
    PANOPTICON_COMMS_URL: str = Field(default="")
    PANOPTICON_TRAINING_URL: str = Field(default="")
    PANOPTICON_ARCHITECT_URL: str = Field(default="")
    PANOPTICON_API_GATEWAY_URL: str = Field(default="")
    PANOPTICON_CONFIG_SERVER_URL: str = Field(default="")
    PANOPTICON_SCAN_INTERVAL_SECONDS: int = Field(default=10)
    PANOPTICON_HTTP_TIMEOUT_SECONDS: float = Field(default=3.0)
    PANOPTICON_FAILURE_THRESHOLD: int = Field(default=3)
    PANOPTICON_GRAPH_TTL_SECONDS: int = Field(default=30)
    PANOPTICON_ALERT_USER_ID: str = Field(default="")
    PANOPTICON_COMMS_STREAM_LAG_THRESHOLD: int = Field(default=1000)

    # Service Discovery
    NAVIGATE_PSK: str = Field(default="navigate_psk_dev")
    SERVICE_NAME: str = Field(default="support-service")
    SERVICE_PORT: int = Field(default=8020)
    ENABLE_SERVICE_REGISTRY: bool = Field(default=True)

    @property
    def database_url(self) -> str:
        return self.DB_URL

    @model_validator(mode="after")
    def _validate_critical(self) -> "Settings":
        for key in ["DB_URL", "SUPPORT_ENCRYPTION_KEY", "NAVIGATE_JWT_SECRET"]:
            value = getattr(self, key)
            if value is None or not str(value).strip():
                raise ValueError(f"{key} is required")

        if self.ENV in {"prod", "staging"}:
            for key in ["DB_URL", "SUPPORT_ENCRYPTION_KEY", "NAVIGATE_JWT_SECRET"]:
                if os.getenv(key) is None:
                    raise ValueError(f"{key} must be set explicitly when ENV={self.ENV}")
        return self


settings = Settings()
