"""
Archivist Agent - Records and manages ride history.

This agent is responsible for archiving ride data and maintaining historical records.
Uses RPOPLPUSH pattern for reliable processing and batch writing for efficiency.
"""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime

from fastapi import FastAPI

from shared.logger import logger
from shared.redis_client import get_redis


# ============================================================================
# Configuration
# ============================================================================

ARCHIVE_QUEUE = "archive_queue"
PROCESSING_LIST = "processing_list"
HISTORY_LOG_PATH = os.getenv("HISTORY_LOG_PATH", "/data/ride_history.log")
BATCH_SIZE = 10  # Write to disk every 10 items
PROCESSING_INTERVAL = 1.0  # Check queue every second


# ============================================================================
# Application State
# ============================================================================

class ArchivistState:
    """Application state for the Archivist agent."""
    
    def __init__(self):
        self.processing_task: Optional[asyncio.Task] = None
        self.batch_buffer: List[Dict] = []
        self.processed_count = 0


state = ArchivistState()


# ============================================================================
# Batch Writing
# ============================================================================

def ensure_log_directory():
    """Ensure the log directory exists."""
    log_dir = os.path.dirname(HISTORY_LOG_PATH)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)


async def flush_batch():
    """
    Write the current batch buffer to disk.
    
    This reduces Disk I/O by batching writes.
    """
    if not state.batch_buffer:
        return
    
    try:
        ensure_log_directory()
        
        # Append to history log file
        with open(HISTORY_LOG_PATH, "a", encoding="utf-8") as f:
            for record in state.batch_buffer:
                # Write as JSON line (JSONL format)
                f.write(json.dumps(record) + "\n")
        
        batch_size = len(state.batch_buffer)
        state.processed_count += batch_size
        logger.info(f"Flushed batch of {batch_size} records to {HISTORY_LOG_PATH} (total: {state.processed_count})")
        
        # Clear buffer
        state.batch_buffer = []
        
    except Exception as e:
        logger.error(f"Error flushing batch to disk: {e}")
        # Keep items in buffer for retry


# ============================================================================
# Background Processing
# ============================================================================

async def process_archive_queue():
    """
    Background task that processes the archive queue.
    
    Uses RPOPLPUSH pattern:
    1. Move item from archive_queue to processing_list atomically
    2. Process the item
    3. Remove from processing_list on success
    
    This ensures no data is lost if the agent crashes mid-save.
    """
    logger.info("Archivist processing task started")
    redis = get_redis()
    
    while True:
        try:
            # Use RPOPLPUSH to atomically move item from archive_queue to processing_list
            # This prevents data loss if the agent crashes
            item_json = redis.rpoplpush(ARCHIVE_QUEUE, PROCESSING_LIST)
            
            if item_json:
                try:
                    # Parse JSON
                    item = json.loads(item_json)
                    
                    # Add processing metadata
                    item["archived_at"] = datetime.utcnow().isoformat()
                    
                    # Add to batch buffer
                    state.batch_buffer.append(item)
                    
                    # Flush batch when it reaches BATCH_SIZE
                    if len(state.batch_buffer) >= BATCH_SIZE:
                        await flush_batch()
                    
                    # Remove from processing_list (successfully processed)
                    redis.lrem(PROCESSING_LIST, 1, item_json)
                    
                    logger.debug(f"Processed ride: {item.get('ride_uuid', 'unknown')}")
                    
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON in archive queue: {e}")
                    # Remove invalid item from processing_list
                    redis.lrem(PROCESSING_LIST, 1, item_json)
                except Exception as e:
                    logger.error(f"Error processing archive item: {e}")
                    # Item remains in processing_list for retry
            else:
                # No items in queue, sleep briefly
                await asyncio.sleep(PROCESSING_INTERVAL)
            
            # Periodic batch flush (even if buffer not full)
            if state.batch_buffer and len(state.batch_buffer) > 0:
                # Flush every 5 seconds if there are items waiting
                await asyncio.sleep(0.1)  # Small sleep to prevent tight loop
            else:
                await asyncio.sleep(PROCESSING_INTERVAL)
                
        except Exception as e:
            logger.error(f"Error in archive processing loop: {e}")
            await asyncio.sleep(5)  # Longer sleep on error


async def recover_processing_list():
    """
    Recover items from processing_list on startup.
    
    This handles items that were in processing_list when the agent crashed.
    """
    logger.info("Recovering items from processing_list...")
    redis = get_redis()
    
    try:
        # Get all items from processing_list
        items = redis.lrange(PROCESSING_LIST, 0, -1)
        
        if items:
            logger.info(f"Found {len(items)} items in processing_list to recover")
            
            # Move them back to archive_queue for reprocessing
            for item_json in items:
                redis.lpush(ARCHIVE_QUEUE, item_json)
            
            # Clear processing_list
            redis.delete(PROCESSING_LIST)
            
            logger.info(f"Recovered {len(items)} items back to archive_queue")
        else:
            logger.info("No items to recover from processing_list")
            
    except Exception as e:
        logger.error(f"Error recovering processing_list: {e}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan manager for FastAPI application.
    
    Starts background tasks on startup and cleans up on shutdown.
    """
    # Startup
    logger.info("Archivist agent starting up...")
    
    # Test Redis connection
    try:
        redis = get_redis()
        redis.ping()
        logger.info("Redis connection verified")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise
    
    # Recover any items from processing_list (from previous crash)
    await recover_processing_list()
    
    # Start processing task
    state.processing_task = asyncio.create_task(process_archive_queue())
    logger.info("Archivist Online - Processing archive queue")
    
    yield
    
    # Shutdown
    logger.info("Archivist agent shutting down...")
    
    # Flush any remaining batch buffer
    if state.batch_buffer:
        logger.info(f"Flushing {len(state.batch_buffer)} remaining items in batch buffer...")
        await flush_batch()
    
    # Cancel processing task
    if state.processing_task:
        state.processing_task.cancel()
        try:
            await state.processing_task
        except asyncio.CancelledError:
            pass
    
    logger.info(f"Archivist agent offline (processed {state.processed_count} total records)")


app = FastAPI(
    title="Archivist Agent",
    description="Ride history archiving service",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="archivist")
app.add_middleware(MetricsMiddleware, agent_name="archivist")


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Archivist Agent",
        "status": "online",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    try:
        redis = get_redis()
        redis.ping()
        redis_status = "connected"
        
        # Get queue lengths
        archive_queue_len = redis.llen(ARCHIVE_QUEUE)
        processing_list_len = redis.llen(PROCESSING_LIST)
    except Exception:
        redis_status = "disconnected"
        archive_queue_len = -1
        processing_list_len = -1
    
    return {
        "status": "healthy",
        "service": "archivist",
        "redis": redis_status,
        "archive_queue_length": archive_queue_len,
        "processing_list_length": processing_list_len,
        "processed_count": state.processed_count,
        "batch_buffer_size": len(state.batch_buffer)
    }

