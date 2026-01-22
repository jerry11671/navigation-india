"""
Supervisor Agent - Health monitoring and system management.

This agent provides:
- Health monitoring of all agents
- Self-healing capabilities (alerts for unresponsive agents)
- Watchdog for queue monitoring
"""

import asyncio
import json
import os
import sys
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from enum import Enum

import httpx
from fastapi import FastAPI, Response, status

from shared.logger import logger
from shared.redis_client import get_redis
from shared.boot_state import BootState


# ============================================================================
# Configuration
# ============================================================================

# Agent endpoints (using Docker DNS)
AGENT_ENDPOINTS = {
    "gateway": "http://gateway:8000",
    "matchmaker": "http://matchmaker:8000",
    "archivist": "http://archivist:8000",
    "treasurer": "http://treasurer:8000",
}

HEALTH_CHECK_INTERVAL = 30  # seconds
WATCHDOG_CHECK_INTERVAL = 30  # seconds
ARCHIVE_QUEUE_THRESHOLD = 100  # Alert if queue exceeds this
HTTP_TIMEOUT = 5.0  # seconds

# Auction lifecycle configuration
RIDE_TTL = 120  # seconds (matches Matchmaker)
WARNING_THRESHOLD = 90  # seconds (warn at 90s if 0 bids)
EXPIRY_CHANNEL = "__keyspace@0__:ride:*"  # Redis keyspace notification pattern
CRITICAL_LOW_SUPPLY_KEY = "critical_low_supply_events"  # Redis key for Strategist


# ============================================================================
# Enums and Models
# ============================================================================

class AgentStatus(str, Enum):
    """Agent health status."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNRESPONSIVE = "unresponsive"
    UNKNOWN = "unknown"


class AgentHealth:
    """Agent health information."""
    
    def __init__(self, name: str):
        self.name = name
        self.status = AgentStatus.UNKNOWN
        self.last_check: Optional[datetime] = None
        self.last_healthy: Optional[datetime] = None
        self.consecutive_failures = 0
        self.response_time: Optional[float] = None
        self.details: Dict[str, Any] = {}


# ============================================================================
# Application State
# ============================================================================

class SupervisorState:
    """Application state for the Supervisor agent."""
    
    def __init__(self):
        self.health_monitor_task: Optional[asyncio.Task] = None
        self.watchdog_task: Optional[asyncio.Task] = None
        self.auction_monitor_task: Optional[asyncio.Task] = None
        self.expiry_listener_task: Optional[asyncio.Task] = None
        self.agent_health: Dict[str, AgentHealth] = {
            name: AgentHealth(name) for name in AGENT_ENDPOINTS.keys()
        }
        self.http_client: Optional[httpx.AsyncClient] = None
        self.redis_pubsub = None
        self.ride_warnings: Dict[str, datetime] = {}  # Track 90s warnings
        self.expiry_audit_log: List[Dict[str, Any]] = []  # Audit log for ghost exceptions


state = SupervisorState()


# ============================================================================
# Health Monitoring
# ============================================================================

async def check_agent_health(agent_name: str, endpoint: str) -> AgentHealth:
    """
    Check health of a single agent.
    
    Args:
        agent_name: Name of the agent
        endpoint: Health check endpoint URL
        
    Returns:
        AgentHealth object with current status
    """
    health = state.agent_health[agent_name]
    health.last_check = datetime.utcnow()
    
    try:
        start_time = asyncio.get_event_loop().time()
        
        response = await state.http_client.get(
            f"{endpoint}/health",
            timeout=HTTP_TIMEOUT
        )
        
        response_time = asyncio.get_event_loop().time() - start_time
        health.response_time = response_time
        
        if response.status_code == 200:
            health.status = AgentStatus.HEALTHY
            health.last_healthy = datetime.utcnow()
            health.consecutive_failures = 0
            health.details = response.json()
            logger.debug(f"Agent {agent_name} is healthy (response time: {response_time:.3f}s)")
        else:
            health.status = AgentStatus.UNHEALTHY
            health.consecutive_failures += 1
            health.details = {"status_code": response.status_code, "error": "Non-200 response"}
            logger.warning(f"Agent {agent_name} returned status {response.status_code}")
            
    except httpx.TimeoutException:
        health.status = AgentStatus.UNRESPONSIVE
        health.consecutive_failures += 1
        health.response_time = None
        health.details = {"error": "Timeout"}
        logger.warning(f"Agent {agent_name} timed out after {HTTP_TIMEOUT}s")
        
    except httpx.ConnectError:
        health.status = AgentStatus.UNRESPONSIVE
        health.consecutive_failures += 1
        health.response_time = None
        health.details = {"error": "Connection error"}
        logger.warning(f"Agent {agent_name} connection failed")
        
    except Exception as e:
        health.status = AgentStatus.UNKNOWN
        health.consecutive_failures += 1
        health.response_time = None
        health.details = {"error": str(e)}
        logger.error(f"Error checking agent {agent_name}: {e}")
    
    return health


async def health_monitor_loop():
    """
    Background task that monitors all agents' health.
    
    Polls /health endpoint of all agents every HEALTH_CHECK_INTERVAL seconds.
    """
    logger.info("Health monitor started")
    
    while True:
        try:
            # Check all agents concurrently
            tasks = [
                check_agent_health(name, endpoint)
                for name, endpoint in AGENT_ENDPOINTS.items()
            ]
            
            await asyncio.gather(*tasks, return_exceptions=True)
            
            # Check for unresponsive agents and log CRITICAL alerts
            for agent_name, health in state.agent_health.items():
                if health.status == AgentStatus.UNRESPONSIVE:
                    if health.consecutive_failures >= 2:  # Alert after 2 consecutive failures
                        logger.critical(
                            f"🚨 CRITICAL: Agent '{agent_name}' is UNRESPONSIVE "
                            f"({health.consecutive_failures} consecutive failures). "
                            f"Last healthy: {health.last_healthy}. "
                            f"In production, this would trigger a Docker restart."
                        )
                elif health.status == AgentStatus.UNHEALTHY:
                    logger.warning(
                        f"Agent '{agent_name}' is unhealthy: {health.details}"
                    )
            
            # Sleep until next check
            await asyncio.sleep(HEALTH_CHECK_INTERVAL)
            
        except Exception as e:
            logger.error(f"Error in health monitor loop: {e}")
            await asyncio.sleep(5)


# ============================================================================
# Watchdog
# ============================================================================

async def watchdog_loop():
    """
    Background task that monitors system queues and metrics.
    
    Alerts if archive_queue grows too large (indicating Archivist lag).
    """
    logger.info("Watchdog started")
    redis = get_redis()
    
    while True:
        try:
            # Check archive_queue length
            archive_queue_length = redis.llen("archive_queue")
            
            if archive_queue_length > ARCHIVE_QUEUE_THRESHOLD:
                logger.critical(
                    f"🚨 WATCHDOG ALERT: archive_queue has {archive_queue_length} items "
                    f"(threshold: {ARCHIVE_QUEUE_THRESHOLD}). "
                    f"This indicates Archivist lag. Consider scaling Archivist or investigating."
                )
            elif archive_queue_length > ARCHIVE_QUEUE_THRESHOLD * 0.8:
                logger.warning(
                    f"Watchdog: archive_queue has {archive_queue_length} items "
                    f"(approaching threshold: {ARCHIVE_QUEUE_THRESHOLD})"
                )
            else:
                logger.debug(f"Watchdog: archive_queue length: {archive_queue_length}")
            
            # Check processing_list length (should be small)
            processing_list_length = redis.llen("processing_list")
            if processing_list_length > 10:
                logger.warning(
                    f"Watchdog: processing_list has {processing_list_length} items "
                    f"(may indicate Archivist processing issues)"
                )
            
            # Check payment_queue length
            payment_queue_length = redis.llen("payment_queue")
            if payment_queue_length > 50:
                logger.warning(
                    f"Watchdog: payment_queue has {payment_queue_length} items "
                    f"(may indicate Treasurer processing lag)"
                )
            
            await asyncio.sleep(WATCHDOG_CHECK_INTERVAL)
            
        except Exception as e:
            logger.error(f"Error in watchdog loop: {e}")
            await asyncio.sleep(5)


# ============================================================================
# Auction Lifecycle Monitoring
# ============================================================================

async def auction_monitor_loop():
    """
    Background task that monitors rides for 90-second warnings.
    
    Checks if rides have 0 bids at the 90-second mark and logs CRITICAL_LOW_SUPPLY events.
    """
    logger.info("Auction monitor started")
    redis = get_redis()
    
    while True:
        try:
            current_time = datetime.utcnow()

            try:
                active_ids = redis.smembers("index:active_rides")
            except Exception as e:
                logger.error(f"Failed to read index:active_rides: {e}")
                active_ids = set()

            for ride_uuid in list(active_ids):
                try:
                    ride_key = f"ride:{ride_uuid}"
                    
                    # Get ride data
                    ride_data = redis.hgetall(ride_key)
                    if not ride_data:
                        continue
                    
                    # Get creation time
                    created_at_str = ride_data.get("created_at")
                    if not created_at_str:
                        continue
                    
                    created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                    age_seconds = (current_time - created_at.replace(tzinfo=None)).total_seconds()
                    
                    # Check if ride is at 90-second mark and hasn't been warned yet
                    if WARNING_THRESHOLD <= age_seconds < WARNING_THRESHOLD + 5:  # 5-second window
                        if ride_uuid not in state.ride_warnings:
                            # Check if ride has any bids
                            bids_key = f"bids:{ride_uuid}"
                            all_bids = redis.hgetall(bids_key)
                            bid_count = len(all_bids)
                            
                            if bid_count == 0:
                                # Log CRITICAL_LOW_SUPPLY event for Strategist
                                event = {
                                    "event_type": "CRITICAL_LOW_SUPPLY",
                                    "ride_uuid": ride_uuid,
                                    "timestamp": current_time.isoformat(),
                                    "age_seconds": age_seconds,
                                    "bid_count": 0,
                                    "status": ride_data.get("status", "UNKNOWN")
                                }
                                
                                # Store in Redis for Strategist
                                redis.lpush(CRITICAL_LOW_SUPPLY_KEY, json.dumps(event))
                                redis.expire(CRITICAL_LOW_SUPPLY_KEY, 3600)  # Keep for 1 hour
                                
                                logger.critical(
                                    f"🚨 CRITICAL_LOW_SUPPLY: Ride {ride_uuid} has 0 bids at {age_seconds:.1f}s "
                                    f"(90s threshold). Event logged for Strategist."
                                )
                                
                                # Mark as warned
                                state.ride_warnings[ride_uuid] = current_time
                    
                    # Clean up old warnings (older than 5 minutes)
                    if ride_uuid in state.ride_warnings:
                        warning_time = state.ride_warnings[ride_uuid]
                        if (current_time - warning_time).total_seconds() > 300:
                            del state.ride_warnings[ride_uuid]
                            
                except Exception as e:
                    logger.error(f"Error processing ride {ride_key}: {e}")
                    continue
            
            await asyncio.sleep(5)  # Check every 5 seconds
            
        except Exception as e:
            logger.error(f"Error in auction monitor loop: {e}")
            await asyncio.sleep(5)


async def handle_expired_ride(ride_uuid: str, expiry_timestamp: datetime):
    """
    Handle expired ride - trigger workflows for Treasurer and Rider.
    
    Args:
        ride_uuid: UUID of the expired ride
        expiry_timestamp: Timestamp when ride expired
    """
    logger.info(f"Processing expired ride: {ride_uuid} (expired at {expiry_timestamp.isoformat()})")
    redis = get_redis()
    
    # Check if ride was booked (has driver_id)
    ride_key = f"ride:{ride_uuid}"
    ride_data = redis.hgetall(ride_key)
    
    # Note: ride_key may not exist if already expired, check order key instead
    order_key = f"order:{ride_uuid}"
    order_data = redis.hgetall(order_key)
    
    has_driver = bool(ride_data.get("driver_id") or order_data.get("driver_id"))
    
    if not has_driver:
        # Ride expired without a driver - trigger workflows
        logger.warning(f"Ride {ride_uuid} expired without driver - triggering workflows")

        # Index hygiene: expired rides should not remain in indices
        try:
            redis.srem("index:active_rides", ride_uuid)
            redis.zrem("geo:rides", ride_uuid)
            redis.zrem("index:geo:rides", ride_uuid)
            redis.delete(f"bids:{ride_uuid}")
        except Exception as e:
            logger.warning(f"Failed index cleanup for expired ride {ride_uuid}: {e}")
        
        # 1. Treasurer.Void_Payment workflow
        try:
            # Check if payment was initiated
            if order_data:
                void_request = {
                    "ride_uuid": ride_uuid,
                    "reason": "RIDE_EXPIRED_NO_DRIVER",
                    "expiry_timestamp": expiry_timestamp.isoformat(),
                    "order_id": order_data.get("order_id")
                }
                
                # Push to void_payment queue (Treasurer will process)
                redis.lpush("void_payment_queue", json.dumps(void_request))
                logger.info(f"Void payment request queued for ride {ride_uuid}")
        except Exception as e:
            logger.error(f"Error queuing void payment for ride {ride_uuid}: {e}")
        
        # 2. Rider.Notify_No_Drivers workflow
        try:
            notification = {
                "ride_uuid": ride_uuid,
                "event_type": "NO_DRIVERS_AVAILABLE",
                "timestamp": expiry_timestamp.isoformat(),
                "message": "No drivers were available for your ride request"
            }
            
            # Push to notification queue (Gateway or notification service will process)
            redis.lpush("rider_notifications", json.dumps(notification))
            logger.info(f"Rider notification queued for ride {ride_uuid}")
        except Exception as e:
            logger.error(f"Error queuing rider notification for ride {ride_uuid}: {e}")
    else:
        logger.info(f"Ride {ride_uuid} expired but was already booked - skipping workflows")


async def expiry_listener_loop():
    """
    Background task that listens to Redis keyspace notifications for expired events.
    
    Monitors for 'expired' events on ride keys and triggers workflows.
    """
    logger.info("Expiry listener started")
    redis = get_redis()
    
    # Create pubsub connection
    pubsub = redis.pubsub(ignore_subscribe_messages=True)
    state.redis_pubsub = pubsub
    
    # Subscribe to expired events for ride keys
    # Pattern: __keyspace@0__:ride:*
    pubsub.psubscribe("__keyspace@0__:ride:*")
    
    logger.info("Subscribed to Redis keyspace notifications for ride:* keys")
    
    try:
        while True:
            try:
                # Get message with timeout
                message = await asyncio.to_thread(pubsub.get_message, timeout=1.0)
                
                if message and message['type'] == 'pmessage':
                    channel = message['channel'].decode('utf-8')
                    data = message['data'].decode('utf-8')
                    
                    # Extract ride UUID from channel
                    # Channel format: __keyspace@0__:ride:{uuid}
                    if 'expired' in channel or data == 'expired':
                        # Extract ride_uuid from channel
                        parts = channel.split(':')
                        if len(parts) >= 3:
                            ride_uuid = ':'.join(parts[2:])  # Handle UUIDs with colons
                            
                            expiry_timestamp = datetime.utcnow()
                            
                            # Audit log entry for ghost exception handling
                            audit_entry = {
                                "event_type": "RIDE_EXPIRED",
                                "ride_uuid": ride_uuid,
                                "expiry_timestamp": expiry_timestamp.isoformat(),
                                "redis_channel": channel,
                                "redis_data": data,
                                "source": "keyspace_notification"
                            }
                            
                            state.expiry_audit_log.append(audit_entry)
                            
                            # Keep only last 1000 audit entries
                            if len(state.expiry_audit_log) > 1000:
                                state.expiry_audit_log = state.expiry_audit_log[-1000:]
                            
                            logger.info(
                                f"🔔 Expiry event received: Ride {ride_uuid} expired "
                                f"(timestamp: {expiry_timestamp.isoformat()})"
                            )
                            
                            # Handle expired ride
                            await handle_expired_ride(ride_uuid, expiry_timestamp)
                
            except Exception as e:
                logger.error(f"Error in expiry listener loop: {e}")
                await asyncio.sleep(1)
                
    except asyncio.CancelledError:
        logger.info("Expiry listener cancelled")
    finally:
        if pubsub:
            pubsub.close()


async def audit_ghost_exception(ride_uuid: str, bid_timestamp: datetime) -> Dict[str, Any]:
    """
    Audit ghost exception - when bid arrives at exact moment of expiry.
    
    Checks Redis audit log to confirm expired event timestamp takes precedence.
    
    Args:
        ride_uuid: UUID of the ride
        bid_timestamp: Timestamp when bid was submitted
        
    Returns:
        Audit result with precedence determination
    """
    logger.warning(f"Ghost exception detected: Bid for ride {ride_uuid} at {bid_timestamp.isoformat()}")
    
    # Check audit log for expiry events
    expiry_events = [
        entry for entry in state.expiry_audit_log
        if entry.get("ride_uuid") == ride_uuid and entry.get("event_type") == "RIDE_EXPIRED"
    ]
    
    if expiry_events:
        # Get most recent expiry event
        latest_expiry = max(expiry_events, key=lambda x: x.get("expiry_timestamp", ""))
        expiry_timestamp_str = latest_expiry.get("expiry_timestamp")
        
        if expiry_timestamp_str:
            expiry_timestamp = datetime.fromisoformat(expiry_timestamp_str)
            
            # Determine precedence
            time_diff = (bid_timestamp - expiry_timestamp.replace(tzinfo=None)).total_seconds()
            
            if time_diff <= 0:
                # Expiry happened before or at same time as bid
                precedence = "EXPIRY_PRECEDES"
                logger.critical(
                    f"🚨 GHOST EXCEPTION RESOLVED: Expiry event ({expiry_timestamp.isoformat()}) "
                    f"takes precedence over bid ({bid_timestamp.isoformat()}). "
                    f"Time difference: {time_diff:.3f}s"
                )
            else:
                # Bid happened before expiry (shouldn't happen, but log it)
                precedence = "BID_PRECEDES"
                logger.warning(
                    f"Ghost exception: Bid ({bid_timestamp.isoformat()}) happened before "
                    f"expiry ({expiry_timestamp.isoformat()}). Time difference: {time_diff:.3f}s"
                )
            
            return {
                "precedence": precedence,
                "expiry_timestamp": expiry_timestamp.isoformat(),
                "bid_timestamp": bid_timestamp.isoformat(),
                "time_difference_seconds": time_diff,
                "audit_entry": latest_expiry
            }
    
    # No expiry event found in audit log
    return {
        "precedence": "UNKNOWN",
        "message": "No expiry event found in audit log",
        "bid_timestamp": bid_timestamp.isoformat()
    }


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan manager for FastAPI application.
    
    Starts background tasks on startup and cleans up on shutdown.
    """
    # Startup
    service_name = os.getenv("SERVICE_NAME", "supervisor")
    app.state.boot = BootState(service=service_name)
    app.state.boot.require_env(["REDIS_HOST", "REDIS_PORT", "REDIS_PASSWORD", "NAVIGATE_PSK"])

    logger.info("Supervisor agent starting up...")
    
    # Test Redis connection
    try:
        redis = get_redis()
        redis.ping()
        logger.info("Redis connection verified")
    except Exception as e:
        msg = f"FATAL: supervisor cannot connect to Redis: {e}"
        print(msg, file=sys.stderr)
        try:
            app.state.boot.fatal(msg)
        except Exception:
            pass
        raise SystemExit(1)
    
    # Initialize HTTP client
    state.http_client = httpx.AsyncClient(timeout=HTTP_TIMEOUT)
    
    # Start background tasks
    state.health_monitor_task = asyncio.create_task(health_monitor_loop())
    state.watchdog_task = asyncio.create_task(watchdog_loop())
    state.auction_monitor_task = asyncio.create_task(auction_monitor_loop())
    state.expiry_listener_task = asyncio.create_task(expiry_listener_loop())

    logger.info("Supervisor agent online")

    try:
        app.state.boot.mark_ready()
    except Exception:
        pass
    
    yield
    
    # Shutdown
    logger.info("Supervisor agent shutting down...")
    
    if state.health_monitor_task:
        state.health_monitor_task.cancel()
        try:
            await state.health_monitor_task
        except asyncio.CancelledError:
            pass
    
    if state.watchdog_task:
        state.watchdog_task.cancel()
        try:
            await state.watchdog_task
        except asyncio.CancelledError:
            pass
    
    if state.auction_monitor_task:
        state.auction_monitor_task.cancel()
        try:
            await state.auction_monitor_task
        except asyncio.CancelledError:
            pass
    
    if state.expiry_listener_task:
        state.expiry_listener_task.cancel()
        try:
            await state.expiry_listener_task
        except asyncio.CancelledError:
            pass
    
    if state.redis_pubsub:
        state.redis_pubsub.close()
    
    if state.http_client:
        await state.http_client.aclose()
    
    logger.info("Supervisor agent offline")
    try:
        app.state.boot.mark_not_ready()
    except Exception:
        pass


app = FastAPI(
    title="Supervisor Agent",
    description="Health monitoring and system management service",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="supervisor")
app.add_middleware(MetricsMiddleware, agent_name="supervisor")


# ============================================================================
# API Endpoints
# ============================================================================

@app.get("/health")
async def health_check(response: Response) -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Service health status and agent health summary
    """
    boot: Optional[BootState] = getattr(app.state, "boot", None)
    if boot is None:
        boot = BootState(service="supervisor")

    try:
        redis = get_redis()
        redis.ping()
        redis_status = "connected"
    except Exception:
        redis_status = "disconnected"
    
    # Summarize agent health
    agent_summary = {}
    for agent_name, health in state.agent_health.items():
        agent_summary[agent_name] = {
            "status": health.status.value,
            "last_check": health.last_check.isoformat() if health.last_check else None,
            "last_healthy": health.last_healthy.isoformat() if health.last_healthy else None,
            "consecutive_failures": health.consecutive_failures,
            "response_time": health.response_time
        }
    
    # Count healthy vs unhealthy
    healthy_count = sum(1 for h in state.agent_health.values() if h.status == AgentStatus.HEALTHY)
    total_count = len(state.agent_health)
    
    payload = boot.health_payload()
    payload.update(
        {
            "redis": redis_status,
            "agents": {
                "total": total_count,
                "healthy": healthy_count,
                "unhealthy": total_count - healthy_count,
            },
            "agent_details": agent_summary,
        }
    )

    if redis_status != "connected" or not boot.is_ready or boot.fatal_error:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        response.status_code = status.HTTP_200_OK

    return payload


@app.post("/monitoring/status")
async def receive_monitoring_status(status_packet: Dict[str, Any]) -> Dict[str, Any]:
    """
    Receive system status from Monitoring Agent.
    
    This endpoint receives structured status packets from the Monitoring Agent
    every 10 seconds.
    """
    try:
        # Process status packet
        agent_availability = status_packet.get("agent_availability", {})
        up_count = status_packet.get("up_count", 0)
        down_count = status_packet.get("down_count", 0)
        anomalies = status_packet.get("anomalies", [])
        
        # Update agent health based on monitoring data
        for agent_name, status in agent_availability.items():
            if agent_name in state.agent_health:
                if status == "up":
                    state.agent_health[agent_name].status = AgentStatus.HEALTHY
                elif status == "down":
                    state.agent_health[agent_name].status = AgentStatus.UNRESPONSIVE
        
        # Process anomalies
        for anomaly in anomalies:
            anomaly_type = anomaly.get("type")
            
            if anomaly_type == "silent_failure":
                logger.critical(
                    f"🚨 SILENT FAILURE DETECTED: {anomaly.get('message')} "
                    f"(Duration: {anomaly.get('duration_seconds')}s)"
                )
                # Trigger Supervisor Alert for Admin-3 notification
                # In production, this would trigger re-routing or admin notification
                
            elif anomaly_type == "latency_spike":
                logger.warning(
                    f"⚠️ LATENCY SPIKE: {anomaly.get('city')} - "
                    f"P99: {anomaly.get('latency')}s (threshold: {anomaly.get('threshold')}s)"
                )
                
            elif anomaly_type == "redis_memory_threshold":
                logger.warning(
                    f"⚠️ REDIS MEMORY THRESHOLD: {anomaly.get('message')}"
                )
                
            elif anomaly_type == "agent_down":
                logger.warning(
                    f"⚠️ AGENT DOWN: {anomaly.get('agent')}"
                )
        
        return {
            "status": "received",
            "processed": True,
            "anomalies_count": len(anomalies)
        }
    except Exception as e:
        logger.error(f"Error processing monitoring status: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


@app.post("/monitoring/test-audit")
async def receive_test_audit(audit_report: Dict[str, Any]) -> Dict[str, Any]:
    """
    Receive test audit report from Lifecycle Testing Agent.
    
    This endpoint receives comprehensive audit reports from the Testing Agent
    with step-by-step trace of every agent call and compliance status.
    
    Format:
    {
        "scenario_name": "End-to-End Ride Completion",
        "test_id": "test-123",
        "agents_involved": ["gateway", "matchmaker", ...],
        "regulatory_compliance_status": "PASS",
        "compliance_details": {...},
        "agent_calls": [...]
    }
    """
    try:
        scenario_name = audit_report.get("scenario_name", "Unknown")
        test_id = audit_report.get("test_id", "unknown")
        compliance_status = audit_report.get("regulatory_compliance_status", "UNKNOWN")
        agents_involved = audit_report.get("agents_involved", [])
        
        logger.info(
            f"📊 TEST AUDIT RECEIVED: {scenario_name} (ID: {test_id}) - "
            f"Compliance: {compliance_status}, Agents: {', '.join(agents_involved)}"
        )
        
        # Log compliance status
        if compliance_status == "FAIL":
            logger.warning(
                f"⚠️ COMPLIANCE FAILURE in {scenario_name}: "
                f"{audit_report.get('compliance_details', {})}"
            )
        elif compliance_status == "PASS":
            logger.info(f"✅ COMPLIANCE PASS in {scenario_name}")
        
        # Log errors if any
        errors = audit_report.get("errors", [])
        if errors:
            logger.error(f"❌ TEST ERRORS in {scenario_name}: {errors}")
        
        # Store audit report in Redis for historical tracking
        try:
            redis = get_redis()
            audit_key = f"test_audit:{test_id}"
            redis.setex(
                audit_key,
                86400 * 7,  # 7 days TTL
                json.dumps(audit_report)
            )
            
            # Add to audit log list
            audit_log_key = "test_audit_log"
            redis.lpush(audit_log_key, json.dumps({
                "test_id": test_id,
                "scenario": scenario_name,
                "compliance": compliance_status,
                "timestamp": datetime.utcnow().isoformat()
            }))
            redis.ltrim(audit_log_key, 0, 999)  # Keep last 1000 audits
        except Exception as e:
            logger.warning(f"Failed to store audit report in Redis: {e}")
        
        return {
            "status": "received",
            "test_id": test_id,
            "scenario": scenario_name,
            "compliance_status": compliance_status,
            "processed": True
        }
    except Exception as e:
        logger.error(f"Error processing test audit: {e}")
        return {
            "status": "error",
            "error": str(e)
        }


@app.get("/audit/ghost-exception/{ride_uuid}")
async def get_ghost_exception_audit(ride_uuid: str) -> Dict[str, Any]:
    """
    Get audit information for ghost exception (bid at exact moment of expiry).
    
    Args:
        ride_uuid: UUID of the ride
        
    Returns:
        Audit result with precedence determination
    """
    # Get audit log entries for this ride
    expiry_events = [
        entry for entry in state.expiry_audit_log
        if entry.get("ride_uuid") == ride_uuid
    ]
    
    return {
        "ride_uuid": ride_uuid,
        "audit_entries": expiry_events,
        "total_entries": len(expiry_events),
        "latest_expiry": expiry_events[-1] if expiry_events else None
    }


@app.get("/agents/{agent_name}/health")
async def get_agent_health(agent_name: str) -> Dict[str, Any]:
    """
    Get detailed health information for a specific agent.
    
    Args:
        agent_name: Name of the agent
        
    Returns:
        Detailed health information
    """
    if agent_name not in state.agent_health:
        return {
            "error": f"Agent '{agent_name}' not found",
            "available_agents": list(state.agent_health.keys())
        }
    
    health = state.agent_health[agent_name]
    
    return {
        "agent": agent_name,
        "status": health.status.value,
        "last_check": health.last_check.isoformat() if health.last_check else None,
        "last_healthy": health.last_healthy.isoformat() if health.last_healthy else None,
        "consecutive_failures": health.consecutive_failures,
        "response_time": health.response_time,
        "details": health.details
    }


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Supervisor Agent",
        "status": "online",
        "version": "1.0.0",
        "description": "Health monitoring and system management"
    }

