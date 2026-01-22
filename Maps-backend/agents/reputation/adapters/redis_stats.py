from __future__ import annotations

from typing import List, Optional, Tuple


try:
    from redis import Redis
except ImportError:  # pragma: no cover
    Redis = object  # type: ignore

from shared.redis_client import get_redis


class RedisTagManager:
    def __init__(self, redis: Optional[Redis] = None):
        self._redis: Redis = redis or get_redis()

    def increment_tag(self, driver_id: str, tag_name: str, sentiment: str) -> None:
        sentiment_norm = (sentiment or "").strip().lower()
        if sentiment_norm in {"positive", "pos", "+", "good"}:
            key = f"reputation:driver:{driver_id}:tags:pos"
        else:
            key = f"reputation:driver:{driver_id}:tags:neg"

        # ZINCRBY key increment member
        self._redis.zincrby(key, 1, tag_name)

    def get_top_badges(self, driver_id: str, limit: int = 3) -> List[Tuple[str, float]]:
        key = f"reputation:driver:{driver_id}:tags:pos"
        raw = self._redis.zrevrange(key, 0, max(0, limit - 1), withscores=True)

        results: List[Tuple[str, float]] = []
        for member, score in raw:
            tag = member.decode("utf-8") if isinstance(member, (bytes, bytearray)) else str(member)
            results.append((tag, float(score)))
        return results
