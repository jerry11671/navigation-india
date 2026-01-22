"""
Transactional Outbox Pattern - Ensures reliable event delivery.

Instead of calling agents directly, write events to an outbox table.
A separate relay process moves this data to target agents for long-term storage.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field

try:
    from shared.logger import logger
except ImportError:
    import logging
    logger = logging.getLogger(__name__)


class OutboxStatus(str, Enum):
    """Outbox event status."""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class OutboxEvent(BaseModel):
    """
    Outbox event for reliable event delivery.
    
    Events are written to outbox table in the same transaction as business logic.
    A separate relay process then delivers these events to target agents.
    """
    event_id: str = Field(..., description="Unique event identifier")
    event_type: str = Field(..., description="Event type (e.g., 'RideCancelled')")
    target_agent: str = Field(..., description="Target agent to deliver event to")
    payload: Dict[str, Any] = Field(..., description="Event payload (stateless - IDs only)")
    status: OutboxStatus = Field(default=OutboxStatus.PENDING, description="Event status")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Creation timestamp")
    processed_at: Optional[str] = Field(None, description="Processing timestamp")
    retry_count: int = Field(default=0, description="Number of retry attempts")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "target_agent": self.target_agent,
            "payload": self.payload,
            "status": self.status.value,
            "created_at": self.created_at,
            "processed_at": self.processed_at,
            "retry_count": self.retry_count,
            "error_message": self.error_message
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OutboxEvent":
        """Create from dictionary."""
        return cls(
            event_id=data["event_id"],
            event_type=data["event_type"],
            target_agent=data["target_agent"],
            payload=data["payload"],
            status=OutboxStatus(data.get("status", "PENDING")),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            processed_at=data.get("processed_at"),
            retry_count=data.get("retry_count", 0),
            error_message=data.get("error_message")
        )


class OutboxRepository:
    """
    Repository for outbox events.
    
    Stores events in Redis (or PostgreSQL) for reliable delivery.
    """
    
    def __init__(self, redis_client):
        """
        Initialize outbox repository.
        
        Args:
            redis_client: Redis client instance
        """
        self.redis = redis_client
        self.outbox_key_prefix = "outbox:"
        self.pending_set_key = "outbox:pending"
    
    def save_event(self, event: OutboxEvent) -> bool:
        """
        Save event to outbox (atomic operation).
        
        Args:
            event: Outbox event
            
        Returns:
            True if saved successfully
        """
        try:
            event_key = f"{self.outbox_key_prefix}{event.event_id}"
            
            # Save event
            import json
            self.redis.hset(event_key, mapping={
                "event_id": event.event_id,
                "event_type": event.event_type,
                "target_agent": event.target_agent,
                "payload": json.dumps(event.payload),
                "status": event.status.value,
                "created_at": event.created_at,
                "retry_count": str(event.retry_count)
            })
            
            # Add to pending set if status is PENDING
            if event.status == OutboxStatus.PENDING:
                self.redis.sadd(self.pending_set_key, event.event_id)
            
            return True
        except Exception as e:
            logger.error(f"Error saving outbox event: {e}")
            return False
    
    def get_pending_events(self, limit: int = 100) -> List[OutboxEvent]:
        """
        Get pending events for processing.
        
        Args:
            limit: Maximum number of events to return
            
        Returns:
            List of pending events
        """
        try:
            import json
            
            # Get pending event IDs
            pending_ids = self.redis.smembers(self.pending_set_key)
            if not pending_ids:
                return []
            
            events = []
            for event_id in list(pending_ids)[:limit]:
                event_key = f"{self.outbox_key_prefix}{event_id}"
                event_data = self.redis.hgetall(event_key)
                
                if event_data:
                    # Parse payload
                    if "payload" in event_data:
                        event_data["payload"] = json.loads(event_data["payload"])
                    
                    events.append(OutboxEvent.from_dict(event_data))
            
            return events
        except Exception as e:
            logger.error(f"Error getting pending events: {e}")
            return []
    
    def mark_processing(self, event_id: str) -> bool:
        """Mark event as processing."""
        try:
            event_key = f"{self.outbox_key_prefix}{event_id}"
            self.redis.hset(event_key, "status", OutboxStatus.PROCESSING.value)
            self.redis.srem(self.pending_set_key, event_id)
            return True
        except Exception as e:
            logger.error(f"Error marking event as processing: {e}")
            return False
    
    def mark_completed(self, event_id: str) -> bool:
        """Mark event as completed."""
        try:
            event_key = f"{self.outbox_key_prefix}{event_id}"
            self.redis.hset(event_key, mapping={
                "status": OutboxStatus.COMPLETED.value,
                "processed_at": datetime.utcnow().isoformat()
            })
            return True
        except Exception as e:
            logger.error(f"Error marking event as completed: {e}")
            return False
    
    def mark_failed(self, event_id: str, error_message: str, increment_retry: bool = True) -> bool:
        """Mark event as failed."""
        try:
            event_key = f"{self.outbox_key_prefix}{event_id}"
            
            retry_count = 0
            if increment_retry:
                current_retry = self.redis.hget(event_key, "retry_count")
                retry_count = int(current_retry) + 1 if current_retry else 1
            
            self.redis.hset(event_key, mapping={
                "status": OutboxStatus.FAILED.value if retry_count >= 3 else OutboxStatus.PENDING.value,
                "error_message": error_message,
                "retry_count": str(retry_count)
            })
            
            # Re-add to pending if retries remaining
            if retry_count < 3:
                self.redis.sadd(self.pending_set_key, event_id)
            
            return True
        except Exception as e:
            logger.error(f"Error marking event as failed: {e}")
            return False
