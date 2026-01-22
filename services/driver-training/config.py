"""
Driver Training Service - Configuration
"""
from pydantic import BaseSettings, Field
from typing import Optional


class ServiceConfig(BaseSettings):
    SERVICE_NAME: str = "driver-training"
    SERVICE_VERSION: str = "1.0.0"
    PORT: int = Field(default=8007, env="PORT")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql://navigate_admin:password@postgres:5432/navigate_drivers",
        env="DATABASE_URL"
    )
    
    # Redis
    REDIS_URL: str = Field(default="redis://redis:6379/4", env="REDIS_URL")
    
    # Video Storage
    VIDEO_STORAGE_PATH: str = Field(default="/app/videos", env="VIDEO_STORAGE_PATH")
    CERTIFICATE_STORAGE_PATH: str = Field(default="/app/certificates", env="CERTIFICATE_STORAGE_PATH")
    
    # Training Settings
    QUIZ_PASS_PERCENTAGE: int = Field(default=70, env="QUIZ_PASS_PERCENTAGE")
    CERTIFICATE_VALIDITY_DAYS: int = Field(default=365, env="CERTIFICATE_VALIDITY_DAYS")
    MAX_QUIZ_ATTEMPTS: int = Field(default=3, env="MAX_QUIZ_ATTEMPTS")
    
    # Video Settings
    VIDEO_QUALITY: str = Field(default="720p", env="VIDEO_QUALITY")
    ENABLE_PROGRESS_TRACKING: bool = Field(default=True, env="ENABLE_PROGRESS_TRACKING")
    MIN_WATCH_PERCENTAGE: int = Field(default=90, env="MIN_WATCH_PERCENTAGE")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


_config: Optional[ServiceConfig] = None

def get_config() -> ServiceConfig:
    global _config
    if _config is None:
        _config = ServiceConfig()
    return _config
