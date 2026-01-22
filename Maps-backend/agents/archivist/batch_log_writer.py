"""
Batch Log Writer for Archivist Agent.

Batches log writes every 500ms or 100 records for high-throughput scenarios.
"""

import json
from typing import List, Dict, Any
from pathlib import Path

from shared.batch_processor import BatchProcessor
from shared.logger import logger


class LogBatchWriter:
    """
    Batch writer for ride history logs.
    
    Optimized for 100k+ concurrent users with batch writing.
    """
    
    def __init__(self, log_path: str, logger_instance):
        """
        Initialize log batch writer.
        
        Args:
            log_path: Path to log file
            logger_instance: Logger instance
        """
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.logger = logger_instance
        
        # Create batch processor
        self.batch_processor = BatchProcessor(
            batch_size=100,  # 100 records
            batch_interval_ms=500.0,  # Or 500ms
            write_function=self._write_logs_batch,
            logger_instance=logger_instance
        )
    
    async def add_ride(self, ride_data: Dict[str, Any]) -> None:
        """
        Add ride to batch queue.
        
        Args:
            ride_data: Ride data to write
        """
        await self.batch_processor.add_item(ride_data)
    
    async def _write_logs_batch(self, rides: List[Dict[str, Any]]) -> None:
        """
        Write batch of rides to log file.
        
        Args:
            rides: List of ride data
        """
        try:
            # Open file in append mode
            with open(self.log_path, "a", encoding="utf-8") as f:
                for ride in rides:
                    # Write as JSONL (one JSON object per line)
                    f.write(json.dumps(ride) + "\n")
            
            self.logger.info(
                f"Batch write completed: {len(rides)} rides written to {self.log_path}"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to write log batch: {e}")
            # In production, would move to retry queue
            raise
    
    def start(self):
        """Start batch processing."""
        self.batch_processor.start()
    
    async def stop(self):
        """Stop batch processing and flush remaining."""
        await self.batch_processor.stop()
    
    def get_buffer_size(self) -> int:
        """Get current buffer size."""
        return self.batch_processor.get_buffer_size()

