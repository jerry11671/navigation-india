import json
from typing import Any, Dict, Optional

from redis.asyncio import Redis
from redis.asyncio.connection import ConnectionPool

from app.core.config import settings

_redis_pool: Optional[ConnectionPool] = None
_redis_client: Optional[Redis] = None


async def get_redis_client() -> Optional[Redis]:
    global _redis_pool, _redis_client

    if not settings.REDIS_URL or not settings.REDIS_URL.strip():
        return None

    if _redis_client is None:
        _redis_pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=50,
            health_check_interval=30,
        )
        _redis_client = Redis(connection_pool=_redis_pool)

    try:
        await _redis_client.ping()
    except Exception:
        return None

    return _redis_client


# Alias for backward compatibility
get_redis = get_redis_client


async def publish_json(channel: str, payload: Dict[str, Any]) -> bool:
    client = await get_redis_client()
    if client is None:
        return False
    try:
        message = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        await client.publish(channel, message)
        return True
    except Exception:
        return False
