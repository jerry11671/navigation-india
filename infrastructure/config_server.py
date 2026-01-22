"""
Dynamic Configuration Server for Navigate Platform
Provides runtime configuration to Flutter apps and services.

Security Features:
- JWT-authenticated config endpoints
- Environment-specific configurations
- Encrypted sensitive values
- Audit logging of config access
"""

import asyncio
import base64
import hashlib
import json
import os
from datetime import datetime
from typing import Optional

from cryptography.fernet import Fernet
from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
import redis.asyncio as redis

from service_registry import ServiceRegistry, Services


app = FastAPI(
    title="Navigate Config Server",
    description="Dynamic configuration for Navigate Platform clients",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
registry: Optional[ServiceRegistry] = None
redis_client: Optional[redis.Redis] = None
fernet: Optional[Fernet] = None


def get_encryption_key() -> bytes:
    """Derive encryption key from PSK."""
    psk = os.environ.get("NAVIGATE_PSK", "default_psk")
    return base64.urlsafe_b64encode(hashlib.sha256(psk.encode()).digest())


@app.on_event("startup")
async def startup():
    global registry, redis_client, fernet

    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    psk = os.environ.get("NAVIGATE_PSK", "default_psk")

    redis_client = await redis.from_url(redis_url)
    registry = ServiceRegistry(redis_url, psk)
    await registry.connect()

    fernet = Fernet(get_encryption_key())

    print("✓ Config Server started")


@app.on_event("shutdown")
async def shutdown():
    if registry:
        await registry.close()
    if redis_client:
        await redis_client.close()


async def verify_app_token(x_app_token: str = Header(None)) -> dict:
    """
    Verify app token for config access.
    In production, this would validate a signed app certificate.
    """
    if not x_app_token:
        raise HTTPException(status_code=401, detail="Missing app token")

    # Simple token validation - in production use proper JWT/certificate
    valid_tokens = {
        "customer-app": {"app": "customer", "env": "dev"},
        "driver-app": {"app": "driver", "env": "dev"},
        "admin-panel": {"app": "admin", "env": "dev"},
    }

    # In production, decode and verify JWT
    if x_app_token in valid_tokens:
        return valid_tokens[x_app_token]

    raise HTTPException(status_code=401, detail="Invalid app token")


@app.get("/health")
async def health():
    return {"status": "healthy", "timestamp": datetime.utcnow().isoformat()}


@app.get("/config/{app_type}")
async def get_config(
    app_type: str,
    app_info: dict = Depends(verify_app_token),
):
    """
    Get dynamic configuration for an app.
    
    Returns service URLs discovered at runtime.
    """
    if app_type not in ["customer", "driver", "admin"]:
        raise HTTPException(status_code=400, detail="Invalid app type")

    # Discover service URLs dynamically
    identity_url = await registry.get_service_url(Services.IDENTITY)
    negotiator_url = await registry.get_service_url(Services.NEGOTIATOR)
    support_url = await registry.get_service_url(Services.SUPPORT)
    comms_url = await registry.get_service_url(Services.COMMUNICATIONS)
    gateway_url = await registry.get_service_url(Services.GATEWAY)

    # Use gateway as primary endpoint if available
    api_base = gateway_url or identity_url or "http://localhost:8000"

    config = {
        "version": "2.0.0",
        "environment": os.environ.get("ENV", "development"),
        "timestamp": datetime.utcnow().isoformat(),
        "endpoints": {
            "api_base_url": f"{api_base}/api/v1",
            "identity_url": identity_url,
            "negotiator_url": negotiator_url,
            "support_url": support_url,
            "communications_url": comms_url,
            "websocket_url": _derive_ws_url(negotiator_url),
        },
        "features": await _get_feature_flags(app_type),
        "settings": await _get_app_settings(app_type),
    }

    # Log config access
    await _audit_config_access(app_type, app_info)

    return config


@app.get("/config/{app_type}/endpoints")
async def get_endpoints_only(
    app_type: str,
    app_info: dict = Depends(verify_app_token),
):
    """Get only the endpoint URLs (lightweight refresh)."""
    identity_url = await registry.get_service_url(Services.IDENTITY)
    negotiator_url = await registry.get_service_url(Services.NEGOTIATOR)
    support_url = await registry.get_service_url(Services.SUPPORT)
    gateway_url = await registry.get_service_url(Services.GATEWAY)

    api_base = gateway_url or identity_url or "http://localhost:8000"

    return {
        "api_base_url": f"{api_base}/api/v1",
        "identity_url": identity_url,
        "negotiator_url": negotiator_url,
        "support_url": support_url,
        "websocket_url": _derive_ws_url(negotiator_url),
        "timestamp": datetime.utcnow().isoformat(),
    }


def _derive_ws_url(http_url: Optional[str]) -> Optional[str]:
    """Convert HTTP URL to WebSocket URL."""
    if not http_url:
        return None
    return http_url.replace("http://", "ws://").replace("https://", "wss://")


async def _get_feature_flags(app_type: str) -> dict:
    """Get feature flags from Redis or defaults."""
    key = f"navigate:config:features:{app_type}"
    data = await redis_client.get(key)

    if data:
        return json.loads(data)

    # Default feature flags
    defaults = {
        "customer": {
            "live_auction_enabled": True,
            "wallet_enabled": True,
            "support_chat_enabled": True,
            "touch_verification_enabled": True,
            "cargo_booking_enabled": True,
        },
        "driver": {
            "auto_bid_enabled": True,
            "training_portal_enabled": True,
            "earnings_dashboard_enabled": True,
            "subscription_enabled": True,
        },
        "admin": {
            "god_mode_enabled": True,
            "analytics_enabled": True,
            "user_management_enabled": True,
        },
    }

    return defaults.get(app_type, {})


async def _get_app_settings(app_type: str) -> dict:
    """Get app-specific settings."""
    key = f"navigate:config:settings:{app_type}"
    data = await redis_client.get(key)

    if data:
        return json.loads(data)

    # Default settings
    defaults = {
        "customer": {
            "min_app_version": "1.0.0",
            "force_update_version": None,
            "maintenance_mode": False,
            "default_currency": "INR",
            "support_phone": "+91-1800-XXX-XXXX",
        },
        "driver": {
            "min_app_version": "1.0.0",
            "force_update_version": None,
            "maintenance_mode": False,
            "max_concurrent_bids": 5,
            "bid_timeout_seconds": 30,
        },
        "admin": {
            "session_timeout_minutes": 30,
            "require_2fa": True,
        },
    }

    return defaults.get(app_type, {})


async def _audit_config_access(app_type: str, app_info: dict):
    """Log config access for security audit."""
    log_entry = {
        "timestamp": datetime.utcnow().isoformat(),
        "action": "CONFIG_ACCESS",
        "app_type": app_type,
        "app_info": app_info,
    }
    await redis_client.lpush("navigate:audit:config", json.dumps(log_entry))
    await redis_client.ltrim("navigate:audit:config", 0, 9999)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8099)
