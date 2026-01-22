"""
Notification Service - Centralized Configuration
"""
from pydantic import BaseSettings, Field
from typing import Optional


class ServiceConfig(BaseSettings):
    """Notification Service Configuration"""
    
    # Service
    SERVICE_NAME: str = "notification"
    SERVICE_VERSION: str = "2.0.0"
    PORT: int = Field(default=8004, env="PORT")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # Redis
    REDIS_URL: str = Field(default="redis://redis:6379/3", env="REDIS_URL")
    REDIS_MAX_CONNECTIONS: int = Field(default=30, env="REDIS_MAX_CONNECTIONS")
    
    # Firebase Cloud Messaging
    FCM_SERVER_KEY: Optional[str] = Field(None, env="FCM_SERVER_KEY")
    FCM_API_URL: str = Field(default="https://fcm.googleapis.com/fcm/send", env="FCM_API_URL")
    FCM_TIMEOUT: int = Field(default=10, env="FCM_TIMEOUT")
    
    # SMS Gateway
    SMS_API_KEY: Optional[str] = Field(None, env="SMS_API_KEY")
    SMS_GATEWAY_URL: Optional[str] = Field(None, env="SMS_GATEWAY_URL")
    SMS_TIMEOUT: int = Field(default=10, env="SMS_TIMEOUT")
    
    # Email (SMTP)
    SMTP_HOST: str = Field(default="smtp.gmail.com", env="SMTP_HOST")
    SMTP_PORT: int = Field(default=587, env="SMTP_PORT")
    SMTP_USER: Optional[str] = Field(None, env="SMTP_USER")
    SMTP_PASSWORD: Optional[str] = Field(None, env="SMTP_PASSWORD")
    SMTP_USE_TLS: bool = Field(default=True, env="SMTP_USE_TLS")
    
    # Performance
    HTTP_CONNECTION_POOL_SIZE: int = Field(default=50, env="HTTP_CONNECTION_POOL_SIZE")
    HTTP_MAX_KEEPALIVE: int = Field(default=10, env="HTTP_MAX_KEEPALIVE")
    
    # Notification Settings
    NOTIFICATION_HISTORY_TTL: int = Field(default=604800, env="NOTIFICATION_HISTORY_TTL")  # 7 days
    NOTIFICATION_RETRY_ATTEMPTS: int = Field(default=3, env="NOTIFICATION_RETRY_ATTEMPTS")
    NOTIFICATION_RETRY_DELAY: int = Field(default=60, env="NOTIFICATION_RETRY_DELAY")  # seconds
    
    # Rate Limiting
    RATE_LIMIT_PUSH: int = Field(default=100, env="RATE_LIMIT_PUSH")  # per minute
    RATE_LIMIT_SMS: int = Field(default=20, env="RATE_LIMIT_SMS")  # per minute
    RATE_LIMIT_EMAIL: int = Field(default=50, env="RATE_LIMIT_EMAIL")  # per minute
    
    class Config:
        env_file = ".env"
        case_sensitive = True


_config: Optional[ServiceConfig] = None

def get_config() -> ServiceConfig:
    global _config
    if _config is None:
        _config = ServiceConfig()
    return _config
