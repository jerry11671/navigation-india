from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from app.core.redis import get_redis_client

SKIPPED_THROTTLE_STATUS = "SKIPPED_THROTTLE"

PROMO_CATEGORY = "PROMO"
INFO_CATEGORY = "INFO"
CRITICAL_CATEGORY = "CRITICAL"

_PROMO_TTL_SECONDS = 24 * 60 * 60
_INFO_WINDOW_SECONDS = 60 * 60
_INFO_MAX_PER_WINDOW = 5


@dataclass(frozen=True)
class ThrottleDecision:
    allowed: bool
    normalized_category: Optional[str]
    redis_key: Optional[str] = None
    current_count: Optional[int] = None
    limit: Optional[int] = None
    window_seconds: Optional[int] = None


def _normalize_category(category: str) -> Optional[str]:
    raw = category
    if hasattr(raw, "value"):
        raw = getattr(raw, "value")
    value = str(raw or "").strip().upper()
    if not value:
        return None

    if value in {"CRITICAL"}:
        return CRITICAL_CATEGORY

    if value in {"PROMO", "PROMOTIONAL", "MARKETING"}:
        return PROMO_CATEGORY

    if value in {"INFO", "INFORMATIONAL"}:
        return INFO_CATEGORY

    return None


def _rate_limit_key(user_id: str, normalized_category: str) -> str:
    return f"rate_limit:{user_id}:{normalized_category}"


_INFO_INCR_WITH_TTL_LUA = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
  redis.call('EXPIRE', KEYS[1], tonumber(ARGV[1]))
end
return current
""".strip()


async def check_and_reserve(user_id: str, category: str) -> ThrottleDecision:
    normalized = _normalize_category(category)
    if normalized is None:
        return ThrottleDecision(allowed=True, normalized_category=None)

    if normalized == CRITICAL_CATEGORY:
        return ThrottleDecision(allowed=True, normalized_category=normalized)

    user_id = (user_id or "").strip()
    if not user_id:
        return ThrottleDecision(allowed=True, normalized_category=normalized)

    client = await get_redis_client()
    if client is None:
        return ThrottleDecision(allowed=True, normalized_category=normalized)

    key = _rate_limit_key(user_id, normalized)

    if normalized == PROMO_CATEGORY:
        ok = await client.set(key, str(int(time.time())), nx=True, ex=_PROMO_TTL_SECONDS)
        return ThrottleDecision(
            allowed=bool(ok),
            normalized_category=normalized,
            redis_key=key,
            current_count=1 if ok else 1,
            limit=1,
            window_seconds=_PROMO_TTL_SECONDS,
        )

    if normalized == INFO_CATEGORY:
        current = await client.eval(_INFO_INCR_WITH_TTL_LUA, 1, key, _INFO_WINDOW_SECONDS)
        count = int(current)
        return ThrottleDecision(
            allowed=count <= _INFO_MAX_PER_WINDOW,
            normalized_category=normalized,
            redis_key=key,
            current_count=count,
            limit=_INFO_MAX_PER_WINDOW,
            window_seconds=_INFO_WINDOW_SECONDS,
        )

    return ThrottleDecision(allowed=True, normalized_category=normalized)


# Hook for future batching/summarizer logic (burst collapse) to be integrated by the StreamConsumer.
