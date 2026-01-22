import json
import os
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    ENV: Literal["dev", "prod", "staging"] = Field(default="dev")
    DB_URL: str = Field(default="")
    REDIS_URL: str = Field(default="")
    NAVIGATE_JWT_SECRET: str = Field(default="")
    COMMS_FERNET_KEY: str = Field(default="")
    FIREBASE_CREDENTIALS_JSON: str = Field(default="")
    CORS_ORIGINS: str = Field(default="")
    WS_ALLOWED_ORIGINS: str = Field(default="")
    WS_NONCE_TTL_SECONDS: int = Field(default=60)
    COMMS_PUBLIC_URL: str = Field(default="")
    MSG91_AUTHKEY: str = Field(default="")

    def _to_async_url(self, url: str) -> str:
        if url.startswith("postgresql+asyncpg://"):
            return url
        if url.startswith("postgresql://"):
            return url.replace("postgresql://", "postgresql+asyncpg://", 1)
        return url

    @property
    def database_url(self) -> str:
        return self._to_async_url(self.DB_URL)

    def _firebase_credentials_json_str(self) -> str:
        value = (self.FIREBASE_CREDENTIALS_JSON or "").strip()
        if not value:
            return ""
        if value.startswith("{"):
            return value
        try:
            with open(value, "r", encoding="utf-8") as f:
                return json.dumps(json.load(f))
        except Exception:
            return ""

    @model_validator(mode="after")
    def _validate_critical(self) -> "Settings":
        for key in ["DB_URL", "REDIS_URL", "NAVIGATE_JWT_SECRET", "COMMS_FERNET_KEY"]:
            value = getattr(self, key)
            if value is None or not str(value).strip():
                raise ValueError(f"{key} is required")

        if self.ENV in {"prod", "staging"}:
            if not self._firebase_credentials_json_str():
                raise ValueError("FIREBASE_CREDENTIALS_JSON must be a JSON string or a valid file path in prod/staging")
            for key in ["DB_URL", "REDIS_URL", "NAVIGATE_JWT_SECRET", "COMMS_FERNET_KEY", "FIREBASE_CREDENTIALS_JSON"]:
                if os.getenv(key) is None:
                    raise ValueError(f"{key} must be set explicitly when ENV={self.ENV}")
        return self


settings = Settings()
