"""
Generic Object Pool - Zero Allocation After Initialization
Reduces memory allocation from O(n) to O(1)
"""

from typing import Any, Callable, List, Set


class ObjectPool:
    """
    Generic object pool for zero-allocation operations
    
    Theory:
    - Pre-allocate N objects at startup
    - Acquire/release from pool (no new/delete)
    - Memory allocation: O(1) after initialization
    
    Use cases:
    - Agent objects (auction agents)
    - Connection objects (database, Redis)
    - Request/response objects
    - Temporary buffers
    """

    def __init__(self, factory: Callable, pool_size: int = 100):
        """
        Initialize object pool
        
        Args:
            factory: Function that creates new object
            pool_size: Number of objects to pre-allocate
        """
        self.pool_size = pool_size
        self.factory = factory
        
        # Pre-allocate all objects - O(n) one-time cost
        self.objects: List[Any] = [factory() for _ in range(pool_size)]
        
        # Track available/in-use
        self.available: List[int] = list(range(pool_size))
        self.in_use: Set[int] = set()

    def acquire(self) -> Any:
        """
        Acquire object from pool - O(1)
        
        Returns: Object from pool
        Raises: RuntimeError if pool exhausted
        """
        if not self.available:
            # Pool exhausted - could expand pool or raise error
            raise RuntimeError(f"Object pool exhausted (size: {self.pool_size})")
        
        # Get index from available list - O(1)
        idx = self.available.pop()
        self.in_use.add(idx)
        
        return self.objects[idx]

    def release(self, obj: Any):
        """
        Release object back to pool - O(1)
        
        Args:
            obj: Object to release
        """
        # Find object index - O(n) but n is small (pool size)
        try:
            idx = self.objects.index(obj)
        except ValueError:
            # Object not from this pool
            return
        
        if idx in self.in_use:
            self.in_use.remove(idx)
            self.available.append(idx)
            
            # Reset object state if has reset method
            if hasattr(obj, 'reset'):
                obj.reset()

    def get_stats(self) -> Dict[str, int]:
        """Get pool statistics"""
        return {
            "pool_size": self.pool_size,
            "available": len(self.available),
            "in_use": len(self.in_use),
            "utilization": len(self.in_use) / self.pool_size,
        }

    def expand_pool(self, additional_size: int):
        """
        Expand pool size dynamically
        
        Args:
            additional_size: Number of objects to add
        """
        current_size = len(self.objects)
        
        for i in range(additional_size):
            obj = self.factory()
            self.objects.append(obj)
            self.available.append(current_size + i)
        
        self.pool_size += additional_size
