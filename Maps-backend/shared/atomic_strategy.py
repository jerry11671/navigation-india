"""
Atomic Operations Strategy Pattern.

Implements high-speed auction logic with distributed cache support.
"""

from typing import Optional, Callable, Any, List
from abc import ABC, abstractmethod

from domain.interfaces import ICacheProvider
from shared.logger import logger


class AtomicStrategy(ABC):
    """Abstract atomic operation strategy."""
    
    @abstractmethod
    async def execute_atomic(
        self,
        operation: Callable,
        lock_key: str,
        timeout: int = 10
    ) -> Any:
        """
        Execute operation atomically.
        
        Args:
            operation: Operation to execute
            lock_key: Lock key
            timeout: Lock timeout in seconds
            
        Returns:
            Operation result
        """
        pass


class LuaAtomicStrategy(AtomicStrategy):
    """
    Lua-based atomic strategy for distributed caches.
    
    Uses Lua scripts for atomic operations in Redis/KeyDB.
    """
    
    def __init__(self, cache_provider: ICacheProvider):
        """
        Initialize Lua atomic strategy.
        
        Args:
            cache_provider: Cache provider with Lua support
        """
        self.cache = cache_provider
    
    async def execute_atomic(
        self,
        operation: Callable,
        lock_key: str,
        timeout: int = 10
    ) -> Any:
        """
        Execute operation using Lua script for atomicity.
        
        Args:
            operation: Operation to execute
            lock_key: Lock key
            timeout: Lock timeout
            
        Returns:
            Operation result
        """
        # Lua script for atomic lock
        lua_script = f"""
        local lock_key = KEYS[1]
        local timeout = ARGV[1]
        local lock_value = ARGV[2]
        
        -- Try to acquire lock
        local acquired = redis.call('SET', lock_key, lock_value, 'NX', 'EX', timeout)
        
        if acquired then
            return 1
        else
            return 0
        end
        """
        
        import uuid
        lock_value = str(uuid.uuid4())
        
        try:
            # Try to acquire lock
            result = await self.cache.execute_lua(
                lua_script,
                [lock_key],
                [timeout, lock_value]
            )
            
            if result == 1:
                # Lock acquired, execute operation
                try:
                    return await operation()
                finally:
                    # Release lock
                    await self.cache.delete(lock_key)
            else:
                # Lock not acquired
                raise Exception(f"Failed to acquire lock: {lock_key}")
                
        except Exception as e:
            logger.error(f"Lua atomic operation failed: {e}")
            raise


class SemaphoreAtomicStrategy(AtomicStrategy):
    """
    Semaphore-based atomic strategy for local locks.
    
    Fallback when distributed cache is not available.
    """
    
    def __init__(self):
        """Initialize semaphore atomic strategy."""
        import asyncio
        self.locks: Dict[str, asyncio.Semaphore] = {}
        self._lock = asyncio.Lock()
    
    async def execute_atomic(
        self,
        operation: Callable,
        lock_key: str,
        timeout: int = 10
    ) -> Any:
        """
        Execute operation using semaphore for atomicity.
        
        Args:
            operation: Operation to execute
            lock_key: Lock key
            timeout: Lock timeout (not used for semaphores)
            
        Returns:
            Operation result
        """
        import asyncio
        
        # Get or create semaphore for this lock key
        async with self._lock:
            if lock_key not in self.locks:
                self.locks[lock_key] = asyncio.Semaphore(1)
            semaphore = self.locks[lock_key]
        
        # Acquire semaphore (only one operation at a time)
        async with semaphore:
            return await operation()


class AtomicStrategyFactory:
    """Factory for creating atomic strategies."""
    
    @staticmethod
    def create_strategy(cache_provider: Optional[ICacheProvider] = None) -> AtomicStrategy:
        """
        Create atomic strategy based on available resources.
        
        Args:
            cache_provider: Cache provider (if available)
            
        Returns:
            Atomic strategy instance
        """
        # If distributed cache with Lua support is available, use Lua strategy
        if cache_provider and hasattr(cache_provider, "execute_lua"):
            try:
                # Test if Lua is supported
                return LuaAtomicStrategy(cache_provider)
            except:
                # Fallback to semaphore
                return SemaphoreAtomicStrategy()
        
        # Fallback to semaphore for local locks
        return SemaphoreAtomicStrategy()

