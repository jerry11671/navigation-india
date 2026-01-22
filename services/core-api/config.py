"""
Core API Service - Centralized Configuration
Single source of truth for all service configuration
"""
from pydantic import BaseSettings, validator, Field
from typing import Optional
import os


class ServiceConfig(BaseSettings):
    """Core API Service Configuration with validation"""
    
    # ========================================================================
    # SERVICE CONFIGURATION
    # ========================================================================
    SERVICE_NAME: str = "core-api"
    SERVICE_VERSION: str = "2.0.0"
    PORT: int = Field(default=8000, env="PORT")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    DEBUG: bool = Field(default=False, env="DEBUG")
    
    # ========================================================================
    # SECURITY
    # ========================================================================
    JWT_SECRET: str = Field(..., env="JWT_SECRET")  # Required
    JWT_EXPIRY: int = Field(default=3600, env="JWT_EXPIRY")
    OTP_EXPIRY: int = Field(default=300, env="OTP_EXPIRY")  # 5 minutes
    
    @validator("JWT_SECRET")
    def validate_jwt_secret(cls, v):
        if len(v) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        if v == "change_me_in_production":
            raise ValueError("JWT_SECRET must be changed from default")
        return v
    
    # ========================================================================
    # DATABASE
    # ========================================================================
    DATABASE_URL: str = Field(
        default="postgresql://navigate_admin:password@postgres:5432/navigate_auth",
        env="DATABASE_URL"
    )
    DB_POOL_SIZE: int = Field(default=20, env="DB_POOL_SIZE")
    DB_MAX_OVERFLOW: int = Field(default=10, env="DB_MAX_OVERFLOW")
    DB_POOL_RECYCLE: int = Field(default=3600, env="DB_POOL_RECYCLE")
    
    # ========================================================================
    # REDIS
    # ========================================================================
    REDIS_URL: str = Field(default="redis://redis:6379/0", env="REDIS_URL")
    REDIS_MAX_CONNECTIONS: int = Field(default=50, env="REDIS_MAX_CONNECTIONS")
    REDIS_SOCKET_TIMEOUT: int = Field(default=5, env="REDIS_SOCKET_TIMEOUT")
    
    # ========================================================================
    # API SETU (Driver Verification)
    # ========================================================================
    API_SETU_CLIENT_ID: Optional[str] = Field(None, env="API_SETU_CLIENT_ID")
    API_SETU_API_KEY: Optional[str] = Field(None, env="API_SETU_API_KEY")
    API_SETU_BASE_URL: str = Field(
        default="https://apisetu.gov.in/certificate/v3/transport",
        env="API_SETU_BASE_URL"
    )
    API_SETU_TIMEOUT: int = Field(default=30, env="API_SETU_TIMEOUT")
    
    # ========================================================================
    # GOOGLE CLOUD PLATFORM
    # ========================================================================
    GCP_PROJECT_ID: Optional[str] = Field(None, env="GCP_PROJECT_ID")
    GCS_BUCKET_NAME: str = Field(
        default="navigate-driver-documents",
        env="GCS_BUCKET_NAME"
    )
    DOCUMENT_AI_PROCESSOR_ID: Optional[str] = Field(None, env="DOCUMENT_AI_PROCESSOR_ID")
    DOCUMENT_AI_LOCATION: str = Field(default="us", env="DOCUMENT_AI_LOCATION")
    
    # ========================================================================
    # INTER-SERVICE COMMUNICATION
    # ========================================================================
    LOCATION_SERVICE_URL: str = Field(
        default="http://location-service:8003",
        env="LOCATION_SERVICE_URL"
    )
    LOCATION_SERVICE_TIMEOUT: int = Field(default=10, env="LOCATION_SERVICE_TIMEOUT")
    
    NOTIFICATION_SERVICE_URL: str = Field(
        default="http://notification:8004",
        env="NOTIFICATION_SERVICE_URL"
    )
    NOTIFICATION_SERVICE_TIMEOUT: int = Field(default=5, env="NOTIFICATION_SERVICE_TIMEOUT")
    
    BOOKING_SERVICE_URL: str = Field(
        default="http://booking-payment:8006",
        env="BOOKING_SERVICE_URL"
    )
    BOOKING_SERVICE_TIMEOUT: int = Field(default=10, env="BOOKING_SERVICE_TIMEOUT")
    
    # ========================================================================
    # SMS CONFIGURATION
    # ========================================================================
    SMS_API_KEY: Optional[str] = Field(None, env="SMS_API_KEY")
    SMS_GATEWAY_URL: Optional[str] = Field(None, env="SMS_GATEWAY_URL")
    
    # ========================================================================
    # EMAIL CONFIGURATION (Zoho SMTP)
    # ========================================================================
    MAIL_SERVER: str = Field(default="smtppro.zoho.in", env="MAIL_SERVER")
    MAIL_PORT: int = Field(default=465, env="MAIL_PORT")
    MAIL_USERNAME: Optional[str] = Field(None, env="MAIL_USERNAME")
    MAIL_PASSWORD: Optional[str] = Field(None, env="MAIL_PASSWORD")
    MAIL_USE_TLS: bool = Field(default=False, env="MAIL_USE_TLS")
    MAIL_USE_SSL: bool = Field(default=True, env="MAIL_USE_SSL")
    MAIL_FROM_NAME: str = Field(default="Navigate India", env="MAIL_FROM_NAME")
    
    # Email addresses for different purposes
    SUPPORT_EMAIL: str = Field(default="support@navigate-india.com", env="SUPPORT_EMAIL")
    LEGAL_EMAIL: str = Field(default="legal@navigate-india.com", env="LEGAL_EMAIL")
    FOUNDER_EMAIL: str = Field(default="vani.kunchapu@navigate-india.com", env="FOUNDER_EMAIL")
    
    # ========================================================================
    # CACHING
    # ========================================================================
    CACHE_DRIVER_SEARCH_TTL: int = Field(default=60, env="CACHE_DRIVER_SEARCH_TTL")
    CACHE_FARE_ESTIMATE_TTL: int = Field(default=300, env="CACHE_FARE_ESTIMATE_TTL")
    CACHE_USER_PROFILE_TTL: int = Field(default=600, env="CACHE_USER_PROFILE_TTL")
    
    # ========================================================================
    # PERFORMANCE
    # ========================================================================
    HTTP_CONNECTION_POOL_SIZE: int = Field(default=100, env="HTTP_CONNECTION_POOL_SIZE")
    HTTP_MAX_KEEPALIVE: int = Field(default=20, env="HTTP_MAX_KEEPALIVE")
    HTTP_TIMEOUT: int = Field(default=30, env="HTTP_TIMEOUT")
    
    # ========================================================================
    # RATE LIMITING
    # ========================================================================
    RATE_LIMIT_OTP: str = Field(default="10/hour", env="RATE_LIMIT_OTP")
    RATE_LIMIT_API: str = Field(default="100/minute", env="RATE_LIMIT_API")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Singleton instance
_config: Optional[ServiceConfig] = None


def get_config() -> ServiceConfig:
    """Get configuration singleton"""
    global _config
    if _config is None:
        _config = ServiceConfig()
    return _config


def reload_config():
    """Reload configuration (useful for testing)"""
    global _config
    _config = ServiceConfig()
    return _config


# Validation on import
if __name__ != "__main__":
    config = get_config()
    
    # Fail-fast validation
    if config.ENVIRONMENT == "production":
        required_fields = [
            ("API_SETU_CLIENT_ID", config.API_SETU_CLIENT_ID),
            ("API_SETU_API_KEY", config.API_SETU_API_KEY),
            ("GCP_PROJECT_ID", config.GCP_PROJECT_ID),
        ]
        
        missing = [name for name, value in required_fields if not value]
        if missing:
            raise ValueError(
                f"Production deployment requires: {', '.join(missing)}"
            )
