import os
from typing import Literal

from pydantic import AliasChoices, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENV: Literal["dev", "development", "prod", "production", "staging"] = Field(default="dev")
    REDIS_URL: str = Field(default="redis://nexus-redis:6379/0")
    DB_URL: str = Field(default="postgresql://user:pass@nexus-db:5432/nexus")
    SHADOW_DB_URL: str = Field(default="postgresql://user:pass@nexus-db:5432/nexus_shadow")
    CORS_ORIGINS: str = Field(default="http://localhost:3000")
    NEXUS_INBOX: str = Field(default="NEXUS_INBOX")
    SHADOW_INBOX: str = Field(default="SHADOW_INBOX")
    NEXUS_VERDICT_PREFIX: str = Field(default="NEXUS_VERDICT")
    SHADOW_VERDICT_PREFIX: str = Field(default="SHADOW_VERDICT")
    NIGHT_MULTIPLIER: float = Field(default=1.25, ge=1.0)
    MARKET_SIGNAL_STALE_MINUTES: int = Field(default=30, ge=1)
    LONG_DURATION_MINUTES: int = Field(default=480, ge=1)
    LONG_DURATION_HOURLY_DISCOUNT: float = Field(default=0.10, ge=0.0, le=0.9)
    AGENT_TIMEOUT_MS: int = Field(default=500, ge=1)
    MAX_RETRIES: int = Field(default=3, ge=0)

    MAPS_JWT_SECRET: str = Field(
        default="",
        validation_alias=AliasChoices("MAPS_JWT_SECRET", "NAVIGATE_JWT_SECRET", "JWT_SECRET"),
    )
    MAPS_JWT_ALGORITHM: str = Field(default="HS256")
    WS_BASE_URL: str = Field(default="ws://localhost:8000/ws")

    MAPBOX_BASE_URL: str = Field(default="https://api.mapbox.com")
    MAPBOX_ACCESS_TOKEN: str = Field(default="")

    MAPS_GATEWAY_URL: str = Field(
        default="http://gateway:8000",
        validation_alias=AliasChoices("MAPS_GATEWAY_URL", "GATEWAY_URL", "GATEWAY_BASE_URL"),
    )
    NAVIGATE_PSK: str = Field(
        default="navigate_psk_dev",
        validation_alias=AliasChoices("NAVIGATE_PSK", "PSK_SECRET"),
    )
    
    # Service Discovery
    SERVICE_NAME: str = Field(default="negotiator-engine")
    SERVICE_PORT: int = Field(default=8006)
    ENABLE_SERVICE_REGISTRY: bool = Field(default=True)

    WALKING_DISCOUNT_MIN_METERS: float = Field(default=100.0, ge=0.0)
    WALKING_DISCOUNT_AMOUNT: float = Field(default=50.0, ge=0.0)
    NIGHT_WALKING_VETO_MIN_METERS: float = Field(default=50.0, ge=0.0)

    @model_validator(mode="after")
    def _validate_critical(self) -> "Settings":
        for key in ["REDIS_URL", "DB_URL", "SHADOW_DB_URL", "MAPS_JWT_SECRET", "WS_BASE_URL", "MAPS_JWT_ALGORITHM"]:
            value = getattr(self, key)
            if value is None or not str(value).strip():
                raise ValueError(f"{key} is required")

        for key in ["NEXUS_INBOX", "SHADOW_INBOX", "NEXUS_VERDICT_PREFIX", "SHADOW_VERDICT_PREFIX"]:
            value = getattr(self, key)
            if value is None or not str(value).strip():
                raise ValueError(f"{key} is required")

        if self.ENV in {"prod", "staging"}:
            for key in ["REDIS_URL", "DB_URL", "SHADOW_DB_URL", "WS_BASE_URL"]:
                if os.getenv(key) is None:
                    raise ValueError(f"{key} must be set explicitly when ENV={self.ENV}")

            if (
                os.getenv("MAPS_JWT_SECRET") is None
                and os.getenv("NAVIGATE_JWT_SECRET") is None
                and os.getenv("JWT_SECRET") is None
            ):
                raise ValueError(f"MAPS_JWT_SECRET must be set explicitly when ENV={self.ENV}")
        return self


settings = Settings()
