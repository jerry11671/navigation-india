"""
Bid Service Configuration
Autonomous bid collection and auction management
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class BidServiceConfig(BaseSettings):
    """Configuration for bid service"""
    
    # Service Info
    SERVICE_NAME: str = "bid-service"
    SERVICE_PORT: int = int(os.getenv("BID_SERVICE_PORT", "8040"))
    SERVICE_HOST: str = os.getenv("BID_SERVICE_HOST", "0.0.0.0")
    
    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://navigate:navigate@localhost:5432/navigate_db"
    )
    
    # Redis
    REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))
    REDIS_PASSWORD: Optional[str] = os.getenv("REDIS_PASSWORD")
    
    # WebSocket
    WS_HEARTBEAT_INTERVAL: int = 30  # seconds
    WS_MAX_CONNECTIONS_PER_USER: int = 3
    
    # Bid Settings
    DEFAULT_BID_DEADLINE_SECONDS: int = 30
    MIN_BID_DEADLINE_SECONDS: int = 10
    MAX_BID_DEADLINE_SECONDS: int = 300  # 5 minutes
    MAX_BIDS_PER_DRIVER_PER_HOUR: int = 20
    MIN_BIDS_FOR_AUTO_SELECT: int = 1
    
    # Ranking Weights
    PRICE_WEIGHT: float = 0.40
    DRIVER_RATING_WEIGHT: float = 0.30
    ETA_WEIGHT: float = 0.20
    VEHICLE_CONDITION_WEIGHT: float = 0.10
    ML_BLEND_WEIGHT: float = 0.30  # Blend 70% rule-based, 30% ML
    
    # Compliance Limits
    MAX_SURGE_MULTIPLIER: float = 1.5  # Regulatory cap
    MAX_COMMISSION_RATE: float = 0.20  # 20% max
    MIN_BASE_FARE_AUTO: float = 30.0  # ₹30 minimum for auto
    MIN_BASE_FARE_SEDAN: float = 50.0  # ₹50 minimum for sedan
    MIN_BASE_FARE_SUV: float = 80.0  # ₹80 minimum for SUV
    MIN_BASE_FARE_BIKE: float = 20.0  # ₹20 minimum for bike
    
    # Driver Work Hours Compliance
    MAX_DRIVER_CONTINUOUS_HOURS: int = 12
    MIN_DRIVER_BREAK_HOURS: int = 10
    
    # Insurance Compliance
    MIN_HEALTH_INSURANCE: float = 500000.0  # ₹5 Lakhs
    MIN_TERM_INSURANCE: float = 1000000.0  # ₹10 Lakhs
    
    # ML Model
    ML_MODEL_PATH: str = os.getenv(
        "BID_RANKING_MODEL_PATH",
        "models/bid_ranking_v3.h5"
    )
    ML_MODEL_ENABLED: bool = os.getenv("ML_MODEL_ENABLED", "false").lower() == "true"
    
    # Service Discovery
    ENABLE_SERVICE_REGISTRY: bool = os.getenv("ENABLE_SERVICE_REGISTRY", "true").lower() == "true"
    NAVIGATE_PSK: Optional[str] = os.getenv("NAVIGATE_PSK")
    
    # Negotiator Engine
    NEGOTIATOR_ENGINE_URL: str = os.getenv(
        "NEGOTIATOR_ENGINE_URL",
        "http://localhost:8006"
    )
    
    # Wallet Service
    WALLET_SERVICE_URL: str = os.getenv(
        "WALLET_SERVICE_URL",
        "http://localhost:8030"
    )
    
    # Core API
    CORE_API_URL: str = os.getenv(
        "CORE_API_URL",
        "http://localhost:8001"
    )
    
    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    class Config:
        env_file = ".env"
        case_sensitive = True


config = BidServiceConfig()
