"""
Outbox Relay Agent - Processes outbox events and delivers to target agents.

This agent runs as a background process, polling the outbox and delivering events
to target agents (e.g., Archivist) for long-term storage.
"""

import asyncio
import os
import uuid
import httpx
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, status

from shared.logger import logger, set_request_id, generate_request_id
from shared.redis_client import get_redis
from shared.outbox import OutboxRepository, OutboxEvent, OutboxStatus
from shared.internal_communication import create_internal_request


# ============================================================================
# Configuration
# ============================================================================

RELAY_INTERVAL = 5.0  # seconds
MAX_RETRIES = 3
AGENT_ENDPOINTS = {
    "archivist": os.getenv("ARCHIVIST_URL", "http://archivist:8000"),
    "treasurer": os.getenv("TREASURER_URL", "http://treasurer:8000"),
    "supervisor": os.getenv("SUPERVISOR_URL", "http://supervisor:8000"),
}


# ============================================================================
# Application State
# ============================================================================

class OutboxRelayState:
    """Application state for Outbox Relay agent."""
    
    def __init__(self):
        """Initialize state."""
        self.redis = get_redis()
        self.outbox_repo = OutboxRepository(self.redis)
        self.http_client = httpx.AsyncClient(timeout=10.0)
        self.processed_count = 0
        self.failed_count = 0


state: Optional[OutboxRelayState] = None


# ============================================================================
# Event Processing
# ============================================================================

async def deliver_event(event: OutboxEvent) -> bool:
    """
    Deliver event to target agent.
    
    Args:
        event: Outbox event to deliver
        
    Returns:
        True if delivered successfully
    """
    if not state:
        return False
    
    try:
        # Get target agent endpoint
        target_url = AGENT_ENDPOINTS.get(event.target_agent)
        if not target_url:
            logger.error(f"Unknown target agent: {event.target_agent}")
            return False
        
        # Create internal request
        internal_request = create_internal_request(
            from_agent="outbox-relay",
            to_agent=event.target_agent,
            request_type=event.event_type,
            request_id=event.event_id,
            **event.payload
        )
        
        # Deliver to target agent
        endpoint = f"{target_url}/internal/events"
        response = await state.http_client.post(
            endpoint,
            json=internal_request.dict(),
            headers={"X-Request-ID": event.event_id}
        )
        
        if response.status_code == 200:
            logger.info(f"Event {event.event_id} delivered to {event.target_agent}")
            return True
        else:
            logger.error(
                f"Failed to deliver event {event.event_id} to {event.target_agent}: "
                f"HTTP {response.status_code}"
            )
            return False
            
    except httpx.TimeoutException:
        logger.error(f"Timeout delivering event {event.event_id} to {event.target_agent}")
        return False
    except Exception as e:
        logger.error(f"Error delivering event {event.event_id}: {e}")
        return False


async def process_outbox_events():
    """
    Background task that processes outbox events.
    
    Polls for pending events and delivers them to target agents.
    """
    if not state:
        return
    
    logger.info("Outbox relay processor started")
    
    while True:
        try:
            # Get pending events
            pending_events = state.outbox_repo.get_pending_events(limit=10)
            
            for event in pending_events:
                # Mark as processing
                state.outbox_repo.mark_processing(event.event_id)
                
                # Set request_id for tracing
                set_request_id(event.event_id)
                
                # Deliver event
                success = await deliver_event(event)
                
                if success:
                    state.outbox_repo.mark_completed(event.event_id)
                    state.processed_count += 1
                else:
                    # Mark as failed (will retry if retry_count < 3)
                    state.outbox_repo.mark_failed(
                        event.event_id,
                        f"Failed to deliver to {event.target_agent}",
                        increment_retry=True
                    )
                    state.failed_count += 1
            
            # Sleep before next poll
            await asyncio.sleep(RELAY_INTERVAL)
            
        except Exception as e:
            logger.error(f"Error in outbox relay processor: {e}")
            await asyncio.sleep(RELAY_INTERVAL)


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager."""
    global state
    
    state = OutboxRelayState()
    
    logger.info("Outbox Relay agent starting up...")
    
    # Start background processor
    processor_task = asyncio.create_task(process_outbox_events())
    
    logger.info("Outbox Relay agent online")
    
    yield
    
    # Shutdown
    logger.info("Outbox Relay agent shutting down...")
    processor_task.cancel()
    try:
        await processor_task
    except asyncio.CancelledError:
        pass
    
    if state:
        await state.http_client.aclose()
    
    logger.info("Outbox Relay agent offline")


app = FastAPI(
    title="Outbox Relay Agent",
    description="Processes outbox events and delivers to target agents",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="outbox-relay")
app.add_middleware(MetricsMiddleware, agent_name="outbox-relay")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "outbox-relay"}
    
    try:
        redis_status = "connected" if state.redis.ping() else "disconnected"
    except:
        redis_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "outbox-relay",
        "redis": redis_status,
        "processed": state.processed_count,
        "failed": state.failed_count
    }


@app.get("/stats")
async def get_stats() -> Dict[str, Any]:
    """Get outbox relay statistics."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    # Get pending count
    pending_events = state.outbox_repo.get_pending_events(limit=1000)
    pending_count = len(pending_events)
    
    return {
        "processed": state.processed_count,
        "failed": state.failed_count,
        "pending": pending_count
    }
