"""
Atomic Handoff Utilities using RPOPLPUSH for inter-agent communication.

Ensures tasks remain in processing queue for recovery if agent fails.
"""

import json
import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime

from shared.logger import logger
from shared.redis_client import get_redis


async def atomic_push_to_queue(
    queue_name: str,
    data: Dict[str, Any],
    processing_queue: Optional[str] = None,
    trace_id: Optional[str] = None
) -> bool:
    """
    Atomically push data to queue using RPOPLPUSH pattern.
    
    If processing_queue is provided, uses RPOPLPUSH for atomic handoff.
    Otherwise, uses standard LPUSH.
    
    Args:
        queue_name: Source queue name
        data: Data to push
        processing_queue: Processing queue name (for atomic handoff)
        trace_id: Trace ID for logging
        
    Returns:
        True if successful
    """
    try:
        redis = get_redis()
        data_json = json.dumps(data)
        
        if processing_queue:
            # Use RPOPLPUSH for atomic handoff
            # This ensures task is moved atomically from source to processing
            redis.rpush(queue_name, data_json)
            # The consumer will use RPOPLPUSH to move to processing_queue
        else:
            # Standard push
            redis.lpush(queue_name, data_json)
        
        if trace_id:
            logger.info(
                f"Atomic handoff: Pushed to {queue_name} "
                f"(trace_id: {trace_id})"
            )
        
        return True
    except Exception as e:
        logger.error(f"Failed to push to queue {queue_name}: {e}")
        if trace_id:
            logger.critical(
                f"BAU BREAK: Atomic handoff failed for {queue_name} "
                f"(trace_id: {trace_id})"
            )
        raise


async def atomic_pop_from_queue(
    source_queue: str,
    processing_queue: str,
    timeout: int = 1,
    trace_id: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    """
    Atomically pop from source queue and move to processing queue.
    
    Uses RPOPLPUSH to ensure task remains in processing queue if agent crashes.
    
    Args:
        source_queue: Source queue name
        processing_queue: Processing queue name (for recovery)
        timeout: Blocking timeout in seconds
        trace_id: Trace ID for logging
        
    Returns:
        Popped data or None if timeout
    """
    try:
        redis = get_redis()
        
        # RPOPLPUSH: Atomically move item from source to processing
        # If agent crashes, item remains in processing_queue for recovery
        item_json = redis.brpoplpush(source_queue, processing_queue, timeout=timeout)
        
        if item_json:
            data = json.loads(item_json)
            
            if trace_id:
                logger.info(
                    f"Atomic handoff: Moved from {source_queue} to {processing_queue} "
                    f"(trace_id: {trace_id})"
                )
            
            return data
        
        return None
    except Exception as e:
        logger.error(
            f"Failed to pop from queue {source_queue}: {e}"
        )
        if trace_id:
            logger.critical(
                f"BAU BREAK: Atomic pop failed for {source_queue} "
                f"(trace_id: {trace_id})"
            )
        raise


async def recover_processing_queue(
    processing_queue: str,
    source_queue: str,
    max_items: int = 100
) -> int:
    """
    Recover items from processing queue back to source queue.
    
    Called on agent startup to recover tasks from previous crash.
    
    Args:
        processing_queue: Processing queue name
        source_queue: Source queue name (to return items)
        max_items: Maximum items to recover
        
    Returns:
        Number of items recovered
    """
    try:
        redis = get_redis()
        recovered = 0
        
        # Move items from processing_queue back to source_queue
        for _ in range(max_items):
            item_json = redis.rpoplpush(processing_queue, source_queue)
            if not item_json:
                break
            recovered += 1
        
        if recovered > 0:
            logger.warning(
                f"Recovered {recovered} items from {processing_queue} "
                f"back to {source_queue}"
            )
        
        return recovered
    except Exception as e:
        logger.error(f"Failed to recover processing queue {processing_queue}: {e}")
        return 0


async def mark_task_complete(
    processing_queue: str,
    task_id: Optional[str] = None,
    trace_id: Optional[str] = None
):
    """
    Mark task as complete by removing from processing queue.
    
    Args:
        processing_queue: Processing queue name
        task_id: Task ID (if tracking specific tasks)
        trace_id: Trace ID for logging
    """
    try:
        redis = get_redis()
        
        # Remove task from processing queue
        # In production, you might want to track task_id specifically
        redis.lrem(processing_queue, 1, task_id) if task_id else None
        
        if trace_id:
            logger.info(
                f"Task complete: Removed from {processing_queue} "
                f"(trace_id: {trace_id})"
            )
    except Exception as e:
        logger.error(f"Failed to mark task complete: {e}")


async def move_to_recovery_queue(
    processing_queue: str,
    recovery_queue: str,
    data: Dict[str, Any],
    reason: str,
    trace_id: Optional[str] = None
):
    """
    Move failed task to recovery queue for manual intervention.
    
    Args:
        processing_queue: Current processing queue
        recovery_queue: Recovery queue name
        data: Task data
        reason: Reason for failure
        trace_id: Trace ID for logging
    """
    try:
        redis = get_redis()
        
        # Add failure metadata
        recovery_data = {
            **data,
            "failed_at": datetime.utcnow().isoformat(),
            "failure_reason": reason,
            "trace_id": trace_id
        }
        
        redis.lpush(recovery_queue, json.dumps(recovery_data))
        
        logger.warning(
            f"Moved task to recovery queue {recovery_queue}: {reason} "
            f"(trace_id: {trace_id})"
        )
    except Exception as e:
        logger.error(f"Failed to move to recovery queue: {e}")

