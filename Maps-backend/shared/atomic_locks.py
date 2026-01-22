"""
Atomic Locking - Redis Lua scripts for atomic operations.

Ensures data integrity even when 10+ instances of the same agent are running concurrently.
"""

from typing import Optional, Dict, Any, Tuple
import json


# Atomic lock Lua script
# Ensures only one instance can acquire a lock at a time
ACQUIRE_LOCK_LUA = """
local lock_key = KEYS[1]
local lock_value = ARGV[1]
local ttl = tonumber(ARGV[2])

-- Try to set lock (only if key doesn't exist)
local result = redis.call('SET', lock_key, lock_value, 'NX', 'EX', ttl)

if result then
    return {1, 'LOCK_ACQUIRED', lock_value}
else
    -- Check if lock is still held by same instance
    local current_value = redis.call('GET', lock_key)
    if current_value == lock_value then
        -- Extend TTL
        redis.call('EXPIRE', lock_key, ttl)
        return {1, 'LOCK_EXTENDED', lock_value}
    else
        return {0, 'LOCK_HELD_BY_OTHER', current_value}
    end
end
"""

# Release lock Lua script
# Only releases if lock is held by the same instance
RELEASE_LOCK_LUA = """
local lock_key = KEYS[1]
local lock_value = ARGV[1]

-- Check if lock is held by this instance
local current_value = redis.call('GET', lock_key)

if current_value == lock_value then
    redis.call('DEL', lock_key)
    return {1, 'LOCK_RELEASED'}
else
    return {0, 'LOCK_NOT_HELD', current_value or 'NONE'}
end
"""

# Atomic bid acceptance Lua script (enhanced)
ATOMIC_BID_ACCEPT_LUA = """
local ride_key = KEYS[1]
local archive_queue = KEYS[2]
local expected_status = ARGV[1]
local new_status = ARGV[2]
local driver_id = ARGV[3]
local lock_key = KEYS[3]
local lock_value = ARGV[4]
local lock_ttl = tonumber(ARGV[5])

-- Acquire lock first
local lock_result = redis.call('SET', lock_key, lock_value, 'NX', 'EX', lock_ttl)
if not lock_result then
    return {0, 'LOCK_FAILED', 'Another instance is processing this ride'}
end

-- Check current status atomically
local existing_status = redis.call('HGET', ride_key, 'status')

-- If status doesn't match expected, release lock and return conflict
if existing_status ~= expected_status then
    redis.call('DEL', lock_key)
    return {0, 'STATUS_MISMATCH', existing_status}
end

-- Atomically update status
redis.call('HSET', ride_key, 'status', new_status)
redis.call('HSET', ride_key, 'driver_id', driver_id)
redis.call('HSET', ride_key, 'booked_at', redis.call('TIME')[1])

-- Add to archive queue
redis.call('LPUSH', archive_queue, ride_key)

-- Release lock
redis.call('DEL', lock_key)

return {1, 'BID_ACCEPTED', new_status}
"""

# Atomic cancellation Lua script (enhanced)
ATOMIC_CANCEL_LUA = """
local ride_key = KEYS[1]
local current_status = ARGV[1]
local new_status = ARGV[2]
local actor = ARGV[3]
local lock_key = KEYS[2]
local lock_value = ARGV[4]
local lock_ttl = tonumber(ARGV[5])

-- Acquire lock first
local lock_result = redis.call('SET', lock_key, lock_value, 'NX', 'EX', lock_ttl)
if not lock_result then
    return {0, 'LOCK_FAILED', 'Another instance is processing this ride'}
end

-- Check current status atomically
local existing_status = redis.call('HGET', ride_key, 'status')

-- If status is already 'IN_PROGRESS' (trip started), cancel cannot proceed
if existing_status == 'IN_PROGRESS' then
    redis.call('DEL', lock_key)
    return {0, 'TRIP_STARTED', existing_status}
end

-- If status doesn't match expected, release lock and return conflict
if existing_status ~= current_status then
    redis.call('DEL', lock_key)
    return {0, 'STATUS_MISMATCH', existing_status}
end

-- Atomically update status
redis.call('HSET', ride_key, 'status', new_status)
redis.call('HSET', ride_key, 'cancelled_by', actor)
redis.call('HSET', ride_key, 'cancelled_at', redis.call('TIME')[1])

-- Release lock
redis.call('DEL', lock_key)

return {1, 'CANCELLED', new_status}
"""


class AtomicLock:
    """
    Atomic lock using Redis Lua scripts.
    
    Ensures only one instance can acquire a lock at a time.
    """
    
    def __init__(self, redis_client, lock_key: str, lock_value: str, ttl: int = 30):
        """
        Initialize atomic lock.
        
        Args:
            redis_client: Redis client instance
            lock_key: Lock key
            lock_value: Unique value for this instance
            ttl: Lock TTL in seconds
        """
        self.redis = redis_client
        self.lock_key = lock_key
        self.lock_value = lock_value
        self.ttl = ttl
        self.acquire_script = redis_client.register_script(ACQUIRE_LOCK_LUA)
        self.release_script = redis_client.register_script(RELEASE_LOCK_LUA)
    
    def acquire(self) -> Tuple[bool, str]:
        """
        Acquire lock atomically.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            result = self.acquire_script(
                keys=[self.lock_key],
                args=[self.lock_value, str(self.ttl)]
            )
            
            success = result[0] == 1
            message = result[1] if len(result) > 1 else "UNKNOWN"
            
            return success, message
        except Exception as e:
            return False, f"Error acquiring lock: {e}"
    
    def release(self) -> Tuple[bool, str]:
        """
        Release lock atomically.
        
        Returns:
            Tuple of (success, message)
        """
        try:
            result = self.release_script(
                keys=[self.lock_key],
                args=[self.lock_value]
            )
            
            success = result[0] == 1
            message = result[1] if len(result) > 1 else "UNKNOWN"
            
            return success, message
        except Exception as e:
            return False, f"Error releasing lock: {e}"
    
    def __enter__(self):
        """Context manager entry."""
        success, message = self.acquire()
        if not success:
            raise Exception(f"Failed to acquire lock: {message}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.release()


def execute_atomic_bid_accept(
    redis_client,
    ride_key: str,
    archive_queue: str,
    expected_status: str,
    new_status: str,
    driver_id: str,
    lock_value: str,
    lock_ttl: int = 30
) -> Tuple[bool, str, Optional[str]]:
    """
    Execute atomic bid acceptance with locking.
    
    Args:
        redis_client: Redis client instance
        ride_key: Ride key
        archive_queue: Archive queue key
        expected_status: Expected current status
        new_status: New status to set
        driver_id: Driver ID
        lock_value: Unique lock value for this instance
        lock_ttl: Lock TTL in seconds
        
    Returns:
        Tuple of (success, message, current_status)
    """
    lock_key = f"lock:{ride_key}"
    script = redis_client.register_script(ATOMIC_BID_ACCEPT_LUA)
    
    try:
        result = script(
            keys=[ride_key, archive_queue, lock_key],
            args=[expected_status, new_status, driver_id, lock_value, str(lock_ttl)]
        )
        
        success = result[0] == 1
        message = result[1] if len(result) > 1 else "UNKNOWN"
        current_status = result[2] if len(result) > 2 else None
        
        return success, message, current_status
    except Exception as e:
        return False, f"Error executing atomic bid accept: {e}", None


def execute_atomic_cancel(
    redis_client,
    ride_key: str,
    current_status: str,
    new_status: str,
    actor: str,
    lock_value: str,
    lock_ttl: int = 30
) -> Tuple[bool, str, Optional[str]]:
    """
    Execute atomic cancellation with locking.
    
    Args:
        redis_client: Redis client instance
        ride_key: Ride key
        current_status: Current status
        new_status: New status to set
        actor: Who is cancelling
        lock_value: Unique lock value for this instance
        lock_ttl: Lock TTL in seconds
        
    Returns:
        Tuple of (success, message, current_status)
    """
    lock_key = f"lock:{ride_key}"
    script = redis_client.register_script(ATOMIC_CANCEL_LUA)
    
    try:
        result = script(
            keys=[ride_key, lock_key],
            args=[current_status, new_status, actor, lock_value, str(lock_ttl)]
        )
        
        success = result[0] == 1
        message = result[1] if len(result) > 1 else "UNKNOWN"
        current_status = result[2] if len(result) > 2 else None
        
        return success, message, current_status
    except Exception as e:
        return False, f"Error executing atomic cancel: {e}", None
