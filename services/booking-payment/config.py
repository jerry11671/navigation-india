"""
Booking & Payment Service - Centralized Configuration
"""
from pydantic import BaseSettings, validator, Field
from typing import Optional


class ServiceConfig(BaseSettings):
    """Booking & Payment Service Configuration"""
    
    # Service
    SERVICE_NAME: str = "booking-payment"
    SERVICE_VERSION: str = "2.0.0"
    PORT: int = Field(default=8006, env="PORT")
    ENVIRONMENT: str = Field(default="development", env="ENVIRONMENT")
    
    # Redis
    REDIS_URL: str = Field(default="redis://redis:6379/2", env="REDIS_URL")
    REDIS_MAX_CONNECTIONS: int = Field(default=50, env="REDIS_MAX_CONNECTIONS")
    
    # Inter-service URLs - SINGLE SOURCE OF TRUTH
    CORE_API_URL: str = Field(default="http://core-api:8000", env="CORE_API_URL")
    LOCATION_SERVICE_URL: str = Field(default="http://location-service:8003", env="LOCATION_SERVICE_URL")
    NOTIFICATION_SERVICE_URL: str = Field(default="http://notification:8004", env="NOTIFICATION_SERVICE_URL")
    
    # Service timeouts
    CORE_API_TIMEOUT: int = Field(default=10, env="CORE_API_TIMEOUT")
    LOCATION_SERVICE_TIMEOUT: int = Field(default=10, env="LOCATION_SERVICE_TIMEOUT")
    NOTIFICATION_SERVICE_TIMEOUT: int = Field(default=5, env="NOTIFICATION_SERVICE_TIMEOUT")
    
    # Payment Gateways
    RAZORPAY_KEY_ID: Optional[str] = Field(None, env="RAZORPAY_KEY_ID")
    RAZORPAY_KEY_SECRET: Optional[str] = Field(None, env="RAZORPAY_KEY_SECRET")
    STRIPE_SECRET_KEY: Optional[str] = Field(None, env="STRIPE_SECRET_KEY")
    
    # Pricing
    BASE_FARE: float = Field(default=50.0, env="BASE_FARE")
    PER_KM_RATE: float = Field(default=12.0, env="PER_KM_RATE")
    PER_MIN_RATE: float = Field(default=2.0, env="PER_MIN_RATE")
    
    # Database
    DATABASE_URL: str = Field(
        default="postgresql://navigate_admin:password@postgres:5432/navigate_operations",
        env="DATABASE_URL"
    )
    TREASURY_DB_URL: str = Field(
        default="postgresql://navigate_admin:password@postgres:5432/navigate_treasury",
        env="TREASURY_DB_URL"
    )
    WALLET_DB_URL: str = Field(
        default="postgresql://navigate_admin:password@postgres:5432/navigate_wallets",
        env="WALLET_DB_URL"
    )
    PAYMENT_DB_URL: str = Field(
        default="postgresql://navigate_admin:password@postgres:5432/navigate_payments",
        env="PAYMENT_DB_URL"
    )
    
    # Performance
    HTTP_CONNECTION_POOL_SIZE: int = Field(default=100, env="HTTP_CONNECTION_POOL_SIZE")
    HTTP_MAX_KEEPALIVE: int = Field(default=20, env="HTTP_MAX_KEEPALIVE")
    
    # Caching
    CACHE_FARE_ESTIMATE_TTL: int = Field(default=300, env="CACHE_FARE_ESTIMATE_TTL")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


_config: Optional[ServiceConfig] = None

def get_config() -> ServiceConfig:
    global _config
    if _config is None:
        _config = ServiceConfig()
    return _config
