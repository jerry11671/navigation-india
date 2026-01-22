"""
Wallet Balance Cache - Redis-backed caching for wallet balances.
Reduces DB load by caching frequently accessed wallet data.
"""

from decimal import Decimal
from typing import Optional, Tuple
import json

from shared.redis_client import get_redis
from shared.logger import logger

WALLET_CACHE_PREFIX = "wallet:cache:"
WALLET_CACHE_TTL = 60  # 60 seconds TTL


def get_cached_wallet_balance(user_id: str, user_type: str) -> Optional[Tuple[Decimal, Decimal]]:
    """
    Get cached wallet balance from Redis.
    
    Args:
        user_id: User identifier
        user_type: User type (DRIVER, PASSENGER)
        
    Returns:
        Tuple of (balance, non_withdrawable_balance) or None if not cached
    """
    try:
        redis = get_redis()
        cache_key = f"{WALLET_CACHE_PREFIX}{user_type}:{user_id}"
        cached = redis.get(cache_key)
        
        if cached is None:
            return None
        
        data = json.loads(cached) if isinstance(cached, str) else cached
        balance = Decimal(str(data.get("balance", "0")))
        non_withdrawable = Decimal(str(data.get("non_withdrawable_balance", "0")))
        
        return balance, non_withdrawable
    except Exception as e:
        logger.warning(f"Failed to get cached wallet balance for {user_type}:{user_id}: {e}")
        return None


def set_cached_wallet_balance(
    user_id: str,
    user_type: str,
    balance: Decimal,
    non_withdrawable_balance: Decimal
) -> None:
    """
    Cache wallet balance in Redis.
    
    Args:
        user_id: User identifier
        user_type: User type (DRIVER, PASSENGER)
        balance: Total wallet balance
        non_withdrawable_balance: Non-withdrawable portion
    """
    try:
        redis = get_redis()
        cache_key = f"{WALLET_CACHE_PREFIX}{user_type}:{user_id}"
        
        data = {
            "balance": str(balance),
            "non_withdrawable_balance": str(non_withdrawable_balance),
        }
        
        redis.setex(cache_key, WALLET_CACHE_TTL, json.dumps(data))
    except Exception as e:
        logger.warning(f"Failed to cache wallet balance for {user_type}:{user_id}: {e}")


def invalidate_wallet_cache(user_id: str, user_type: str) -> None:
    """
    Invalidate cached wallet balance.
    
    Args:
        user_id: User identifier
        user_type: User type (DRIVER, PASSENGER)
    """
    try:
        redis = get_redis()
        cache_key = f"{WALLET_CACHE_PREFIX}{user_type}:{user_id}"
        redis.delete(cache_key)
    except Exception as e:
        logger.warning(f"Failed to invalidate wallet cache for {user_type}:{user_id}: {e}")
