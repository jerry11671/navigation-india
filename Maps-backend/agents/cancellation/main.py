"""
Cancellation Agent - Handles ride cancellations with regulatory compliance.

This agent:
- Processes cancellation requests with reason codes
- Implements atomic swap logic for race conditions
- Triggers penalty calculations via Treasurer
- Handles medical emergency alerts
"""

import asyncio
import json
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from shared.logger import logger, set_request_id, generate_request_id
from shared.redis_client import get_redis
from shared.cancellation import (
    CancellationRecord,
    calculate_penalty,
    RiderCancellationReason,
    DriverCancellationReason,
    MEDICAL_EMERGENCY_REASONS,
    SUPERVISOR_REVIEW_REASONS
)
from shared.outbox import OutboxRepository, OutboxEvent, OutboxStatus
from shared.internal_communication import create_internal_request
import uuid


# ============================================================================
# Configuration
# ============================================================================

CANCELLATION_QUEUE = "cancellation_queue"
SUPERVISOR_ALERT_QUEUE = "supervisor_alerts"
FINANCIAL_RETRY_QUEUE = "Financial_Retry_Queue"
PROCESSING_INTERVAL = 1.0  # seconds

# Atomic swap Lua script
# Ensures that if Rider cancels at exact moment Driver starts trip,
# the 'Start Trip' takes priority
ATOMIC_CANCEL_SWAP_LUA = """
local ride_key = KEYS[1]
local current_status = ARGV[1]
local new_status = ARGV[2]
local actor = ARGV[3]

-- Check current status atomically
local existing_status = redis.call('HGET', ride_key, 'status')

-- If status is already 'IN_PROGRESS' (trip started), cancel cannot proceed
if existing_status == 'IN_PROGRESS' then
    return {0, 'TRIP_STARTED', existing_status}
end

-- If status doesn't match expected, return conflict
if existing_status ~= current_status then
    return {0, 'STATUS_MISMATCH', existing_status}
end

-- Atomically update status
redis.call('HSET', ride_key, 'status', new_status)
redis.call('HSET', ride_key, 'cancelled_by', actor)
redis.call('HSET', ride_key, 'cancelled_at', redis.call('TIME')[1])

return {1, 'CANCELLED', new_status}
"""


# ============================================================================
# Application State
# ============================================================================

class CancellationState:
    """Application state for the Cancellation agent."""
    
    def __init__(self):
        self.processing_task: Optional[asyncio.Task] = None
        self.user_cancellation_counts: Dict[str, int] = {}
        self.redis = get_redis()
        self.outbox_repo = OutboxRepository(self.redis)
        self.atomic_swap_script = None
        self.user_cancellation_counts: Dict[str, int] = {}  # Track consecutive cancellations


state = CancellationState()


# ============================================================================
# Atomic Operations
# ============================================================================

def get_atomic_swap_script(redis_client):
    """Get or compile the atomic cancel swap Lua script."""
    if state.atomic_swap_script is None:
        state.atomic_swap_script = redis_client.register_script(ATOMIC_CANCEL_SWAP_LUA)
    return state.atomic_swap_script


async def process_cancellation_atomically(
    redis,
    cancellation: CancellationRecord
) -> Dict[str, Any]:
    """
    Process cancellation with atomic swap logic.
    
    Prevents race condition where Rider cancels at exact moment Driver starts trip.
    
    Args:
        redis: Redis client
        cancellation: Cancellation record
        
    Returns:
        Result of atomic operation
    """
    ride_key = f"ride:{cancellation.ride_uuid}"
    
    # Get current ride status
    ride_data = redis.hgetall(ride_key)
    if not ride_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride {cancellation.ride_uuid} not found"
        )
    
    current_status = ride_data.get("status", "UNKNOWN")
    
    # Execute atomic swap script
    script = get_atomic_swap_script(redis)
    result = script(
        keys=[ride_key],
        args=[current_status, "CANCELLED", cancellation.actor]
    )
    
    if result[0] == 0:
        error_type = result[1]
        existing_status = result[2]
        
        if error_type == "TRIP_STARTED":
            # Trip already started - cancellation cannot proceed
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "TRIP_ALREADY_STARTED",
                    "message": "Cannot cancel ride - trip has already started",
                    "current_status": existing_status
                }
            )
        elif error_type == "STATUS_MISMATCH":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "STATUS_MISMATCH",
                    "message": f"Ride status changed during cancellation",
                    "expected_status": current_status,
                    "actual_status": existing_status
                }
            )

    try:
        redis.srem("index:active_rides", cancellation.ride_uuid)
    except Exception as e:
        logger.warning(f"Failed to remove ride {cancellation.ride_uuid} from index:active_rides: {e}")

    try:
        redis.zrem("geo:rides", cancellation.ride_uuid)
        redis.zrem("index:geo:rides", cancellation.ride_uuid)
    except Exception as e:
        logger.warning(f"Failed to remove ride {cancellation.ride_uuid} from geo indices: {e}")

    try:
        redis.delete(f"bids:{cancellation.ride_uuid}")
    except Exception as e:
        logger.warning(f"Failed to delete bids hash for ride {cancellation.ride_uuid}: {e}")
    
    return {
        "success": True,
        "ride_uuid": cancellation.ride_uuid,
        "status": result[2],
        "cancelled_by": cancellation.actor
    }


# ============================================================================
# Cancellation Processing
# ============================================================================

async def process_cancellation(cancellation: CancellationRecord) -> Dict[str, Any]:
    """
    Process cancellation with penalty calculation and workflow triggers.
    
    Args:
        cancellation: Cancellation record
        
    Returns:
        Processing result
    """
    redis = get_redis()
    
    # Calculate penalty
    penalty = calculate_penalty(cancellation)
    
    # Log cancellation
    logger.info(
        f"Ride {cancellation.ride_uuid} cancelled by {cancellation.actor}. "
        f"Reason: {cancellation.reason_code}. "
        f"Penalty: ₹{penalty.penalty_amount} "
        f"(Exempt: {penalty.is_exempt})"
    )
    
    # Check for medical emergency
    medical_reason_values = {r.value for r in MEDICAL_EMERGENCY_REASONS}
    if cancellation.reason_code in medical_reason_values:
        # Trigger Supervisor alert for manual audit
        alert = {
            "event_type": "MEDICAL_EMERGENCY_CANCELLATION",
            "ride_uuid": cancellation.ride_uuid,
            "actor": cancellation.actor,
            "reason_code": cancellation.reason_code,
            "timestamp": datetime.utcnow().isoformat(),
            "requires_audit": True
        }
        redis.lpush(SUPERVISOR_ALERT_QUEUE, json.dumps(alert))
        logger.warning(
            f"🚨 MEDICAL_EMERGENCY: Ride {cancellation.ride_uuid} cancelled. "
            f"Supervisor alert triggered for manual audit."
        )
    
    # Check for supervisor review reasons
    supervisor_reason_values = {r.value for r in SUPERVISOR_REVIEW_REASONS}
    if cancellation.reason_code in supervisor_reason_values:
        alert = {
            "event_type": "SUPERVISOR_REVIEW_REQUIRED",
            "ride_uuid": cancellation.ride_uuid,
            "actor": cancellation.actor,
            "reason_code": cancellation.reason_code,
            "timestamp": datetime.utcnow().isoformat()
        }
        redis.lpush(SUPERVISOR_ALERT_QUEUE, json.dumps(alert))
        logger.warning(
            f"Supervisor review required for ride {cancellation.ride_uuid}: "
            f"{cancellation.reason_code}"
        )
    
    # Track consecutive cancellations
    user_id = cancellation.rider_id if cancellation.actor == "rider" else cancellation.driver_id
    if user_id:
        state.user_cancellation_counts[user_id] = state.user_cancellation_counts.get(user_id, 0) + 1
        
        if state.user_cancellation_counts[user_id] >= 3:
            logger.warning(
                f"Consecutive cancellations detected for User {user_id}. "
                f"Flagging for Strategist."
            )
            # Flag for Strategist (could trigger surge multiplier or account review)
            strategist_flag = {
                "user_id": user_id,
                "user_type": cancellation.actor,
                "cancellation_count": state.user_cancellation_counts[user_id],
                "timestamp": datetime.utcnow().isoformat()
            }
            redis.lpush("user_cancellation_flags", json.dumps(strategist_flag))
    
    # If not exempt, trigger penalty processing
    if not penalty.is_exempt:
        penalty_request = {
            "ride_uuid": cancellation.ride_uuid,
            "actor": cancellation.actor,
            "penalty_amount": penalty.penalty_amount,
            "driver_share": penalty.driver_share,
            "rider_share": penalty.rider_share,
            "navigate_share": penalty.navigate_share,
            "cancellation": cancellation.dict(),
            "penalty": penalty.dict()
        }
        
        # Push to penalty queue for Treasurer
        redis.lpush("penalty_queue", json.dumps(penalty_request))
        logger.info(
            f"Penalty request queued for ride {cancellation.ride_uuid}: "
            f"₹{penalty.penalty_amount} (Navigate: ₹{penalty.navigate_share})"
        )
    
    # Write to outbox instead of calling archivist directly
    # This ensures cancellation succeeds even if archivist is temporarily down
    outbox_event = OutboxEvent(
        event_id=str(uuid.uuid4()),
        event_type="RideCancelled",
        target_agent="archivist",
        payload={
            "ride_uuid": cancellation.ride_uuid,
            "cancelled_by": cancellation.actor,
            "reason_code": cancellation.reason_code,
            "cancelled_at": cancellation.cancelled_at,
            "ride_status_at_cancel": cancellation.ride_status_at_cancel,
            "ride_fare": cancellation.ride_fare,
            "penalty": penalty.dict(),
            "cancellation": cancellation.dict()
        },
        status=OutboxStatus.PENDING
    )
    
    # Save to outbox (atomic operation)
    state.outbox_repo.save_event(outbox_event)
    logger.info(
        f"RideCancelled event written to outbox: {outbox_event.event_id} "
        f"(will be delivered to archivist by outbox-relay)"
    )
    
    return {
        "success": True,
        "ride_uuid": cancellation.ride_uuid,
        "penalty": penalty.dict(),
        "processed_at": datetime.utcnow().isoformat(),
        "outbox_event_id": outbox_event.event_id
    }


async def cancellation_queue_processor():
    """
    Background task that processes cancellation queue.
    """
    logger.info("Cancellation queue processor started")
    redis = get_redis()
    
    while True:
        try:
            # Pop from cancellation_queue (blocking)
            item_json = redis.brpop(CANCELLATION_QUEUE, timeout=PROCESSING_INTERVAL)
            
            if item_json:
                _, item_json = item_json
                try:
                    cancellation_data = json.loads(item_json)
                    cancellation = CancellationRecord(**cancellation_data)
                    
                    # Process cancellation atomically
                    await process_cancellation_atomically(redis, cancellation)
                    
                    # Process penalty and workflows
                    result = await process_cancellation(cancellation)
                    
                    logger.info(f"Cancellation processed: {result}")
                    
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON in cancellation queue: {e}")
                except Exception as e:
                    logger.error(f"Error processing cancellation: {e}")
            
        except Exception as e:
            logger.error(f"Error in cancellation queue processor: {e}")
            await asyncio.sleep(5)


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan manager for FastAPI application.
    """
    logger.info("Cancellation agent starting up...")
    
    # Test Redis connection
    try:
        redis = get_redis()
        redis.ping()
        logger.info("Redis connection verified")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise
    
    # Start processing task
    state.processing_task = asyncio.create_task(cancellation_queue_processor())
    logger.info("Cancellation agent online")
    
    yield
    
    # Shutdown
    logger.info("Cancellation agent shutting down...")
    if state.processing_task:
        state.processing_task.cancel()
        try:
            await state.processing_task
        except asyncio.CancelledError:
            pass
    logger.info("Cancellation agent offline")


app = FastAPI(
    title="Cancellation Agent",
    description="Ride cancellation processing with regulatory compliance",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="cancellation")
app.add_middleware(MetricsMiddleware, agent_name="cancellation")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/cancel", status_code=status.HTTP_200_OK)
async def cancel_ride(cancellation: CancellationRecord) -> Dict[str, Any]:
    """
    Cancel a ride with reason code.
    
    Uses outbox pattern: Writes RideCancelled event to outbox instead of
    calling archivist directly. Ensures cancellation succeeds even if
    archivist is temporarily down.
    
    Args:
        cancellation: Cancellation record with reason code
        
    Returns:
        Cancellation result with penalty information
    """
    # Set request_id for tracing
    request_id = generate_request_id()
    set_request_id(request_id)
    
    redis = get_redis()
    
    # Process cancellation atomically
    atomic_result = await process_cancellation_atomically(redis, cancellation)
    
    # Process penalty and workflows (writes to outbox)
    result = await process_cancellation(cancellation)
    
    return {
        "success": True,
        "ride_uuid": cancellation.ride_uuid,
        "cancelled_by": cancellation.actor,
        "reason_code": cancellation.reason_code,
        "penalty": result["penalty"],
        "atomic_result": atomic_result,
        "outbox_event_id": result.get("outbox_event_id"),
        "request_id": request_id
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    try:
        redis = get_redis()
        redis.ping()
        redis_status = "connected"
        queue_length = redis.llen(CANCELLATION_QUEUE)
    except Exception:
        redis_status = "disconnected"
        queue_length = -1
    
    return {
        "status": "healthy",
        "service": "cancellation",
        "redis": redis_status,
        "cancellation_queue_length": queue_length
    }


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Cancellation Agent",
        "status": "online",
        "version": "1.0.0"
    }

