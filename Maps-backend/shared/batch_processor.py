"""
Batch Processor - High-Performance Batch Writing.

Optimizes I/O by batching writes every 500ms or 100 records.
"""

import asyncio
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime
from collections import deque

from shared.logger import logger


class BatchProcessor:
    """
    Batch processor for high-throughput I/O operations.
    
    Batches items and writes them every 500ms or when batch size reaches threshold.
    """
    
    def __init__(
        self,
        batch_size: int = 100,
        batch_interval_ms: float = 500.0,
        write_function: Optional[Callable] = None,
        logger_instance=None
    ):
        """
        Initialize batch processor.
        
        Args:
            batch_size: Maximum batch size before forced write
            batch_interval_ms: Maximum time (ms) before forced write
            write_function: Function to call for batch writes
            logger_instance: Logger instance
        """
        self.batch_size = batch_size
        self.batch_interval_ms = batch_interval_ms
        self.write_function = write_function
        self.logger = logger_instance or logger
        
        self.buffer: deque = deque()
        self.last_write_time: Optional[float] = None
        self.processing_task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
    
    async def add_item(self, item: Dict[str, Any]) -> None:
        """
        Add item to batch buffer.
        
        Args:
            item: Item to add
        """
        async with self._lock:
            self.buffer.append({
                **item,
                "added_at": datetime.utcnow().isoformat()
            })
            
            # Check if batch size reached
            if len(self.buffer) >= self.batch_size:
                await self._flush_batch()
    
    async def _flush_batch(self) -> int:
        """
        Flush current batch to storage.
        
        Returns:
            Number of items written
        """
        if not self.buffer:
            return 0
        
        items_to_write = list(self.buffer)
        self.buffer.clear()
        self.last_write_time = asyncio.get_event_loop().time()
        
        if self.write_function:
            try:
                await self.write_function(items_to_write)
                self.logger.info(f"Batch write completed: {len(items_to_write)} items")
                return len(items_to_write)
            except Exception as e:
                self.logger.error(f"Batch write failed: {e}")
                # Re-add items to buffer for retry
                self.buffer.extendleft(reversed(items_to_write))
                return 0
        
        return 0
    
    async def _processing_loop(self):
        """
        Background task to periodically flush batches.
        """
        while True:
            try:
                await asyncio.sleep(self.batch_interval_ms / 1000.0)  # Convert ms to seconds
                
                async with self._lock:
                    # Check if enough time has passed
                    current_time = asyncio.get_event_loop().time()
                    if (
                        self.buffer and
                        (self.last_write_time is None or
                         (current_time - self.last_write_time) * 1000 >= self.batch_interval_ms)
                    ):
                        await self._flush_batch()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in batch processing loop: {e}")
                await asyncio.sleep(1)
    
    def start(self):
        """Start batch processing."""
        if self.processing_task is None or self.processing_task.done():
            self.processing_task = asyncio.create_task(self._processing_loop())
            self.logger.info(
                f"Batch processor started "
                f"(batch_size={self.batch_size}, interval={self.batch_interval_ms}ms)"
            )
    
    async def stop(self):
        """Stop batch processing and flush remaining items."""
        if self.processing_task:
            self.processing_task.cancel()
            try:
                await self.processing_task
            except asyncio.CancelledError:
                pass
        
        # Flush remaining items
        async with self._lock:
            await self._flush_batch()
        
        self.logger.info("Batch processor stopped")
    
    def get_buffer_size(self) -> int:
        """Get current buffer size."""
        return len(self.buffer)

