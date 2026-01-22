"""
Matchmaker Agent - Handles ride requests and bid matching.

This agent manages the ride-sharing matching process, accepting ride requests
and driver bids, then matching them based on various criteria.
"""

import asyncio
import json
import math
import os
import sys
import uuid
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime

from fastapi import FastAPI, HTTPException, status, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator, ValidationError

from domain.interfaces import IRepository, ILogger, IGeospatialService, ICacheProvider
from domain.entities import Ride, Bid, RideStatus, Location as DomainLocation
from domain.websocket_entities import AcceptBidRequest, AcceptBidResponse, DriverState, ClockSyncResponse
from domain.premium_entities import PremiumFilters, Gender
from domain.subscription_entities import Subscription, SubscriptionTier, SubscriptionStatus
from domain.entitlement_entities import Capability
from shared.entitlement_client import EntitlementClient
from shared.factory import ServiceFactory
from shared.openapi_config import get_openapi_config
from shared.redis_client import get_redis
from shared.resilience import (
    generate_trace_id, log_bau_break, ErrorCodes, create_fail_safe_response
)
from shared.metrics import MetricsFactory
from shared.health_check import check_dependency_health, get_unhealthy_dependencies
from shared.circuit_breaker import get_circuit_breaker
from shared.boot_state import BootState
from agents.matchmaker.websocket_manager import WebSocketManager
from agents.matchmaker.counter_offer import CounterOfferHandler


# ============================================================================
# Pydantic Models
# ============================================================================

class Location(BaseModel):
    """Geographic location with latitude and longitude."""
    lat: float = Field(..., description="Latitude")
    lon: float = Field(..., description="Longitude")
    
    @field_validator('lat', 'lon')
    @classmethod
    def validate_coordinates(cls, v, info):
        """Validate coordinates are within India's bounds."""
        field_name = info.field_name
        if field_name == 'lat':
            if not (8.4 <= v <= 37.6):
                raise ValueError(f"Latitude {v} is outside India's bounds (8.4 to 37.6)")
        elif field_name == 'lon':
            if not (68.7 <= v <= 97.2):
                raise ValueError(f"Longitude {v} is outside India's bounds (68.7 to 97.2)")
        return v


class RideRequest(BaseModel):
    """
    Ride request model.
    
    Represents a ride request from a rider with pickup and dropoff locations.
    Price may be adjusted by surge multiplier (global or location-based).
    Ride is stored in Redis with 120-second TTL for atomic auction.
    Supports Premium Filters for premium service tiers.
    """
    uuid: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="Unique ride request ID (UUID v4)",
        example="123e4567-e89b-12d3-a456-426614174000"
    )
    pickup: Location = Field(
        ...,
        description="Pickup location (must be within India's bounds)",
        example={"lat": 28.6139, "lon": 77.2090, "address": "Connaught Place, New Delhi"}
    )
    dropoff: Location = Field(
        ...,
        description="Dropoff location (must be within India's bounds)",
        example={"lat": 28.5355, "lon": 77.3910, "address": "Indira Gandhi International Airport"}
    )
    price: Optional[float] = Field(
        None,
        description="Requested price in INR (optional, may be adjusted by surge multiplier)",
        example=250.0,
        ge=0
    )
    status: str = Field(
        default="OPEN",
        description="Request status: OPEN (accepting bids), BOOKED (bid accepted), COMPLETED, CANCELLED",
        example="OPEN"
    )
    rider_id: Optional[str] = Field(
        None,
        description="Rider/Passenger ID (for premium filters and subscription checks)",
        example="passenger-123"
    )
    premium_filters: Optional[PremiumFilters] = Field(
        None,
        description="Premium filters: ExtraBag, GenderPreference, EliteMatch",
        example={
            "extra_bag": True,
            "gender_preference": "FEMALE",
            "elite_match": True
        }
    )
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Creation timestamp in ISO 8601 format (UTC)",
        example="2024-06-15T10:00:00+05:30"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "uuid": "123e4567-e89b-12d3-a456-426614174000",
                "pickup": {"lat": 40.7128, "lon": -74.0060},
                "dropoff": {"lat": 40.7589, "lon": -73.9851},
                "price": 25.50,
                "status": "OPEN"
            }
        }


class Bid(BaseModel):
    """
    Driver bid model.
    
    Represents a driver's bid on a ride request.
    Driver location is validated to be within 3km of pickup location.
    Bid is stored in Redis with driver location for geospatial tracking.
    """
    ride_uuid: str = Field(
        ...,
        description="Ride request UUID this bid is for",
        example="123e4567-e89b-12d3-a456-426614174000"
    )
    driver_id: str = Field(
        ...,
        description="Driver identifier (unique driver ID)",
        example="driver-789"
    )
    driver_location: Location = Field(
        ...,
        description="Driver's current location (must be within 3km of pickup, validated using Haversine + Redis GEODIST)",
        example={"lat": 28.6140, "lon": 77.2095}
    )
    bid_price: float = Field(
        ...,
        description="Driver's bid price in INR",
        example=240.0,
        ge=0
    )
    estimated_arrival: int = Field(
        ...,
        description="Estimated arrival time in minutes",
        example=5,
        ge=1
    )
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Creation timestamp in ISO 8601 format (UTC)",
        example="2024-06-15T10:00:30+05:30"
    )
    
    class Config:
        json_schema_extra = {
            "example": {
                "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
                "driver_id": "driver-123",
                "driver_location": {"lat": 28.6139, "lon": 77.2090},
                "bid_price": 23.00,
                "estimated_arrival": 5
            }
        }


# ============================================================================
# Application State
# ============================================================================

class MatchmakerState:
    """Application state for the Matchmaker agent."""
    
    def __init__(
        self,
        repo: IRepository,
        logger: ILogger,
        geospatial: Optional[IGeospatialService] = None,
        cache: Optional[ICacheProvider] = None
    ):
        """
        Initialize Matchmaker state with dependencies.
        
        Args:
            repo: Repository adapter (injected)
            logger: Logger adapter (injected)
            geospatial: Geospatial service (optional)
            cache: Cache provider (optional)
        """
        self.repo = repo
        self.logger = logger
        self.active_rides: Dict[str, RideRequest] = {}
        self.active_bids: Dict[str, List[Bid]] = {}
        self.redis_circuit = get_circuit_breaker("redis", logger)
        self.watchdog_task: Optional[asyncio.Task] = None
        
        # Initialize WebSocket manager if dependencies available
        if geospatial and cache:
            self.ws_manager = WebSocketManager(geospatial, cache, logger, repo)
            self.ws_manager.start_health_check()
            self.ws_manager.start_expiry_checker()  # Start 30s TTL expiry checker
            self.counter_offer_handler = CounterOfferHandler(self.ws_manager, logger)
        else:
            self.ws_manager = None
            self.counter_offer_handler = None
        
        # Initialize EntitlementClient for capability-based gating
        subscription_agent_url = os.getenv("SUBSCRIPTION_AGENT_URL", "http://subscription:8000")
        self.entitlement_client = EntitlementClient(subscription_agent_url)


# Initialize state with dependencies (will be set in lifespan)
state: Optional[MatchmakerState] = None

# Redis TTL for ride keys (120 seconds for atomic auction)
RIDE_TTL = 120

# Geospatial limits
DEFAULT_SPATIAL_RADIUS_KM = 5.0
MAX_BID_DISTANCE_KM = DEFAULT_SPATIAL_RADIUS_KM
MAX_BID_DISTANCE_M = int(DEFAULT_SPATIAL_RADIUS_KM * 1000)
EARTH_RADIUS_KM = 6371.0
EARTH_RADIUS_M = 6371000.0

# India bounds for coordinate validation
INDIA_LAT_MIN = 8.4
INDIA_LAT_MAX = 37.6
INDIA_LON_MIN = 68.7
INDIA_LON_MAX = 97.2

# Global multiplier key for price surge
GLOBAL_MULTIPLIER_KEY = "global_multiplier"
DEFAULT_MULTIPLIER = 1.0

_FROZEN_KEY_PREFIX = "sentinel:frozen:"


def _is_user_frozen(redis_client, user_id: str) -> bool:
    if user_id is None:
        return False
    uid = str(user_id).strip()
    if not uid:
        return False
    try:
        return bool(redis_client.exists(f"{_FROZEN_KEY_PREFIX}{uid}"))
    except Exception:
        return False

# Lua script for atomic bid acceptance
# This script atomically checks status, verifies it's OPEN, and sets to BOOKED
# Prevents race conditions where two drivers win the same ride
ACCEPT_BID_LUA_SCRIPT = """
local ride_key = KEYS[1]
local archive_queue = KEYS[2]
local expected_status = ARGV[1]
local new_status = ARGV[2]
local driver_id = ARGV[3]
local bid_price = ARGV[4]
local ride_data = ARGV[5]

-- Check if ride key exists (handles TTL expiry)
local exists = redis.call('EXISTS', ride_key)
if exists == 0 then
    return {0, 'RIDE_EXPIRED'}
end

-- Check current status atomically
local current_status = redis.call('HGET', ride_key, 'status')

-- If status is not OPEN, reject (could be BOOKED, CANCELLED, etc.)
if current_status ~= expected_status then
    return {0, 'STATUS_CONFLICT:' .. (current_status or 'UNKNOWN')}
end

-- Atomically update status to BOOKED (prevents double-booking)
redis.call('HSET', ride_key, 'status', new_status)
redis.call('HSET', ride_key, 'driver_id', driver_id)
redis.call('HSET', ride_key, 'bid_price', bid_price)
local time_result = redis.call('TIME')
redis.call('HSET', ride_key, 'booked_at', time_result[1] .. '.' .. time_result[2])

-- Move to archive_queue (as JSON string)
redis.call('LPUSH', archive_queue, ride_data)

-- Return success
return {1, 'Bid accepted and ride moved to archive_queue'}
"""

# Compile Lua script once
_accept_bid_script = None


def get_accept_bid_script(redis_client):
    """Get or compile the accept_bid Lua script."""
    global _accept_bid_script
    if _accept_bid_script is None:
        _accept_bid_script = redis_client.register_script(ACCEPT_BID_LUA_SCRIPT)
    return _accept_bid_script


# ============================================================================
# Geospatial Utilities
# ============================================================================

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate distance between two points using Haversine formula.
    
    Formula: d = 2r * arcsin(√(sin²(Δφ/2) + cos φ₁ cos φ₂ sin²(Δλ/2)))
    
    Args:
        lat1: Latitude of first point (degrees)
        lon1: Longitude of first point (degrees)
        lat2: Latitude of second point (degrees)
        lon2: Longitude of second point (degrees)
        
    Returns:
        Distance in kilometers
    """
    # Convert degrees to radians
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    # Haversine formula
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    
    # Distance in kilometers
    distance_km = EARTH_RADIUS_KM * c
    
    return distance_km


def validate_geospatial_distance(
    redis_client,
    ride_uuid: str,
    driver_lat: float,
    driver_lon: float
) -> tuple[bool, float]:
    """
    Validate driver is within 3km of ride pickup using Redis GEO commands.
    
    Args:
        redis_client: Redis client instance
        ride_uuid: Ride UUID
        driver_lat: Driver latitude
        driver_lon: Driver longitude
        
    Returns:
        Tuple of (is_valid, distance_km)
    """
    ride_key = f"ride:{ride_uuid}"
    geo_key = f"geo:rides"
    
    # Get ride pickup location
    ride_data = redis_client.hgetall(ride_key)
    if not ride_data:
        return False, 0.0
    
    pickup_lat = float(ride_data.get("pickup_lat", 0))
    pickup_lon = float(ride_data.get("pickup_lon", 0))
    
    if pickup_lat == 0 or pickup_lon == 0:
        return False, 0.0
    
    # Calculate distance using Haversine
    distance_km = haversine_distance(pickup_lat, pickup_lon, driver_lat, driver_lon)
    
    # Also verify using Redis GEODIST if ride is in GEO set
    try:
        # Check if ride exists in GEO set
        if redis_client.zrank(geo_key, ride_uuid) is not None:
            # Get distance from Redis GEO (in meters)
            geo_distance_m = redis_client.geodist(geo_key, ride_uuid, f"driver:{ride_uuid}", unit="m")
            if geo_distance_m:
                distance_km = geo_distance_m / 1000.0
    except Exception as e:
        logger.warning(f"Redis GEO command failed, using Haversine: {e}")
    
    is_valid = distance_km <= MAX_BID_DISTANCE_KM
    
    return is_valid, distance_km

# Background Tasks
# ============================================================================

async def watchdog_loop() -> None:
    """
    Background watchdog task that monitors active rides.
    
    This task runs continuously to:
    - Check for expired ride requests
    - Match pending rides with bids
    - Update ride statuses
    """
    if not state:
        return
    
    state.logger.info("Matchmaker watchdog started")
    
    while True:
        try:
            # Monitor active rides
            current_time = datetime.utcnow()
            
            for ride_uuid, ride in list(state.active_rides.items()):
                # Check if ride has been pending too long (e.g., 30 minutes)
                created_at = datetime.fromisoformat(ride.created_at)
                time_diff = (current_time - created_at).total_seconds()
                
                if ride.status == "OPEN" and time_diff > 1800:  # 30 minutes
                    state.logger.warning(f"Ride {ride_uuid} expired after 30 minutes")
                    ride.status = "CANCELLED"
                    # Store in repository for archivist
                    state.repo.update_ride_status(ride_uuid, "CANCELLED")
                    try:
                        redis = get_redis()
                        redis.srem("index:active_rides", ride_uuid)
                        redis.zrem("geo:rides", ride_uuid)
                        redis.zrem("index:geo:rides", ride_uuid)
                        redis.delete(f"bids:{ride_uuid}")
                    except Exception as e:
                        state.logger.warning(f"Failed to remove ride {ride_uuid} from index:active_rides: {e}")
            
            # Sleep for 10 seconds before next check
            await asyncio.sleep(10)
            
        except Exception as e:
            if state:
                state.logger.error(f"Error in watchdog loop: {e}")
            await asyncio.sleep(5)  # Shorter sleep on error


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan manager for FastAPI application.
    
    Starts background tasks on startup and cleans up on shutdown.
    Uses ServiceFactory for dependency injection.
    """
    global state
    
    global state, logger
    
    # Startup - Initialize dependencies via factory
    service_name = os.getenv("SERVICE_NAME", "matchmaker")
    app.state.boot = BootState(service=service_name)
    app.state.boot.require_env(["REDIS_HOST", "REDIS_PORT", "REDIS_PASSWORD", "NAVIGATE_PSK"])

    deps = ServiceFactory.create_all_dependencies(service_name)
    
    # Set global logger
    logger = deps["logger"]
    
    # Initialize state with injected dependencies
    state = MatchmakerState(
        repo=deps["repo"],
        logger=deps["logger"],
        geospatial=deps.get("geospatial"),
        cache=deps.get("cache")
    )
    
    state.logger.info("Matchmaker agent starting up...")
    
    # Dependency health check on startup
    health_results = await check_dependency_health(
        service_name,
        deps,
        state.logger
    )
    
    unhealthy = get_unhealthy_dependencies(health_results)
    if unhealthy:
        trace_id = generate_trace_id()
        log_bau_break(
            ErrorCodes.NAV_BAU_BREAK,
            f"Dependencies unavailable: {', '.join(unhealthy)}",
            service_name,
            unhealthy[0] if unhealthy else None,
            trace_id
        )
        # Don't raise - allow degraded mode, but record reasons for /health
        try:
            for dep in unhealthy:
                app.state.boot.degrade(f"dependency_unhealthy:{dep}")
        except Exception:
            pass
    
    # Test repository connection
    try:
        if not state.repo.ping():
            raise ConnectionError("Repository connection failed")
        state.logger.info("Repository connection verified")
    except Exception as e:
        msg = f"FATAL: matchmaker cannot connect to repository (redis): {e}"
        print(msg, file=sys.stderr)
        try:
            app.state.boot.fatal(msg)
        except Exception:
            pass
        raise SystemExit(1)

    try:
        app.state.boot.mark_ready()
    except Exception:
        pass
    
    # Start watchdog task
    state.watchdog_task = asyncio.create_task(watchdog_loop())
    state.logger.info("Matchmaker agent online")
    
    yield
    
    # Shutdown
    state.logger.info("Matchmaker agent shutting down...")
    if state.watchdog_task:
        state.watchdog_task.cancel()
        try:
            await state.watchdog_task
        except asyncio.CancelledError:
            pass
    state.logger.info("Matchmaker agent offline")
    try:
        app.state.boot.mark_not_ready()
    except Exception:
        pass


app = FastAPI(
    title="Matchmaker Agent",
    description="Ride-sharing matchmaking service",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="matchmaker")
app.add_middleware(MetricsMiddleware, agent_name="matchmaker")


# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """
    Handle validation errors (malformed coordinates, etc.) with 422 status.
    """
    errors = exc.errors()
    error_details = []
    
    for error in errors:
        field = ".".join(str(loc) for loc in error.get("loc", []))
        message = error.get("msg", "Validation error")
        error_details.append({
            "field": field,
            "message": message,
            "type": error.get("type")
        })
    
    logger.warning(f"Validation error: {error_details}")
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "error": "VALIDATION_ERROR",
            "message": "Malformed coordinates or invalid data",
            "details": error_details
        }
    )


# ============================================================================
# API Endpoints
# ============================================================================

@app.post(
    "/request_ride",
    response_model=RideRequest,
    status_code=status.HTTP_201_CREATED,
    tags=["🚴 Rider Journey"],
    summary="Create a new ride request",
    description="""
    ## Create Ride Request
    
    Creates a new ride request with automatic price surge application and 120-second atomic auction window.
    
    ### Business Logic:
    - **Price Surge Application**: 
      - First checks for location-based multiplier (from no-bid events)
      - Falls back to global multiplier from Strategist
      - Multiplier applied to original price
    - **120-Second TTL**: Ride key stored in Redis with exactly 120 seconds TTL
    - **Geospatial Indexing**: Pickup location added to Redis GEO set for distance queries
    - **Coordinate Validation**: Validates coordinates are within India's bounds (Lat: 8.4-37.6, Lon: 68.7-97.2)
    
    ### Following Steps (HATEOAS):
    1. **On 201 Created**: 
       - System triggers Matchmaker Agent to broadcast ride to nearby drivers
       - Ride is now in "OPEN" status and accepting bids
       - Rider should poll `/get_bids` or wait for WebSocket notification
    2. **Within 120 seconds**: 
       - Drivers can submit bids via `POST /submit_bid`
       - Rider can accept a bid via `POST /accept_bid`
    3. **After 120 seconds**: 
       - If no bid accepted, ride expires (HTTP 410 Gone)
       - Supervisor triggers void payment and rider notification workflows
    
    ### Example Request:
    ```json
    {
      "uuid": "123e4567-e89b-12d3-a456-426614174000",
      "pickup": {
        "lat": 28.6139,
        "lon": 77.2090,
        "address": "Connaught Place, New Delhi"
      },
      "dropoff": {
        "lat": 28.5355,
        "lon": 77.3910,
        "address": "Indira Gandhi International Airport"
      },
      "price": 250.0,
      "status": "OPEN"
    }
    ```
    
    ### Example Response (with surge):
    ```json
    {
      "uuid": "123e4567-e89b-12d3-a456-426614174000",
      "pickup": {
        "lat": 28.6139,
        "lon": 77.2090
      },
      "dropoff": {
        "lat": 28.5355,
        "lon": 77.3910
      },
      "price": 275.0,
      "status": "OPEN",
      "created_at": "2024-06-15T10:00:00+05:30"
    }
    ```
    """,
    responses={
        201: {
            "description": "Ride request created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "uuid": "123e4567-e89b-12d3-a456-426614174000",
                        "pickup": {"lat": 28.6139, "lon": 77.2090},
                        "dropoff": {"lat": 28.5355, "lon": 77.3910},
                        "price": 275.0,
                        "status": "OPEN",
                        "created_at": "2024-06-15T10:00:00+05:30"
                    }
                }
            }
        },
        422: {"$ref": "#/components/responses/422_Validation"}
    }
)
async def request_ride(ride: RideRequest) -> RideRequest:
    """
    Create a new ride request.
    
    Applies global_multiplier from Strategist for price surge.
    
    Args:
        ride: Ride request details
        
    Returns:
        Created ride request with UUID (price may be adjusted by multiplier)
        
    Raises:
        HTTPException: 500 with fail-safe response if Redis is down
    """
    trace_id = generate_trace_id()
    logger.info(f"New ride request received: {ride.uuid} (trace_id: {trace_id})")

    rider_id = str(getattr(ride, "rider_id", "") or "").strip()
    if rider_id:
        try:
            redis = get_redis()
            if _is_user_frozen(redis, rider_id):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail={
                        "error": "ACCOUNT_FROZEN",
                        "message": "Account temporarily suspended.",
                        "action": "Contact support.",
                        "trace_id": trace_id,
                    },
                )
        except HTTPException:
            raise
        except Exception:
            pass
    
    # Check circuit breaker for Redis
    if state.redis_circuit.is_open():
        log_bau_break(
            ErrorCodes.NAV_REDIS_DOWN,
            "Redis unavailable - cannot create ride request",
            "matchmaker",
            "redis",
            trace_id
        )
        raise HTTPException(
            status_code=500,
            detail=create_fail_safe_response(
                ErrorCodes.NAV_REDIS_DOWN,
                "We've paused ride requests to protect your data.",
                "Please wait 2 minutes or return to Home.",
                trace_id,
                "matchmaker",
                "redis"
            )
        )
    
    # Apply price surge multiplier if price is set
    # First check location-based multiplier, then fall back to global
    if ride.price:
        try:
            redis = get_redis()
            
            # Check for location-based multiplier (from no-bid events)
            location_key = f"{round(ride.pickup.lat, 2)}:{round(ride.pickup.lon, 2)}"
            location_mult_key = f"location_multiplier:{location_key}"
            location_mult = redis.get(location_mult_key)
            
            if location_mult:
                multiplier = float(location_mult)
                multiplier_type = "location-based"
            else:
                # Fall back to global multiplier
                multiplier_str = redis.get(GLOBAL_MULTIPLIER_KEY)
                multiplier = float(multiplier_str) if multiplier_str else DEFAULT_MULTIPLIER
                multiplier_type = "global"
            
            if multiplier != DEFAULT_MULTIPLIER:
                original_price = ride.price
                ride.price = round(ride.price * multiplier, 2)
                logger.info(
                    f"Applied {multiplier_type} price surge multiplier {multiplier}x: "
                    f"${original_price} → ${ride.price} for ride {ride.uuid} "
                    f"(location: {location_key})"
                )
        except Exception as e:
            logger.warning(f"Failed to apply price multiplier: {e}, using original price")
    
    # Store in memory
    state.active_rides[ride.uuid] = ride
    
    # Store in Redis for persistence with 120-second TTL (atomic auction)
    try:
        redis = get_redis()
        ride_key = f"ride:{ride.uuid}"
        geo_key = "geo:rides"

        ride_payload = {
            "pickup_lat": str(ride.pickup.lat),
            "pickup_lon": str(ride.pickup.lon),
            "dropoff_lat": str(ride.dropoff.lat),
            "dropoff_lon": str(ride.dropoff.lon),
            "price": str(ride.price) if ride.price else "",
            "status": ride.status,
            "rider_id": str(ride.rider_id) if ride.rider_id else "",
            "created_at": ride.created_at
        }

        redis.hset(ride_key, mapping=ride_payload)
        redis.sadd("index:active_rides", ride.uuid)
        redis.set(f"ridejson:{ride.uuid}", json.dumps(ride_payload))
        
        # Set TTL to exactly 120 seconds for atomic auction
        redis.expire(ride_key, RIDE_TTL)
        redis.expire(f"ridejson:{ride.uuid}", RIDE_TTL)
        
        # Add to Redis GEO set for distance calculations
        redis.geoadd(geo_key, ride.pickup.lon, ride.pickup.lat, ride.uuid)
        redis.geoadd("index:geo:rides", ride.pickup.lon, ride.pickup.lat, ride.uuid)
        redis.expire(geo_key, RIDE_TTL + 60)  # Expire GEO set slightly after ride
        redis.expire("index:geo:rides", RIDE_TTL + 60)
        
        logger.info(f"Ride request {ride.uuid} stored in Redis with TTL={RIDE_TTL}s (atomic auction)")
        
        # Record BAU metric: Ride request created
        MetricsFactory.record_bau_task("matchmaker", "ride_request", True)
        
        # Broadcast bid to drivers via WebSocket (if WebSocket manager available)
        if state.ws_manager:
            try:
                # Calculate time remaining (120 seconds - elapsed)
                created_time = datetime.fromisoformat(ride.created_at.replace("+05:30", ""))
                elapsed = (datetime.utcnow() - created_time).total_seconds()
                time_remaining = max(0, int(RIDE_TTL - elapsed))
                
                # Check entitlements for premium filters (capability-based gating)
                premium_filters = None
                if ride.premium_filters and ride.rider_id and hasattr(state, 'entitlement_client'):
                    # Query entitlements from SubscriptionAgent
                    entitlements = await state.entitlement_client.get_entitlements(ride.rider_id)
                    
                    # Check if user has required capabilities
                    if ride.premium_filters.gender_preference == Gender.FEMALE:
                        # API Guarding: Server-side validation for Lady Driver requests
                        # This is a secondary check to prevent manual API bypass attempts
                        
                        # First check capability
                        if not entitlements.has_capability(Capability.CAN_SELECT_LADY_DRIVER):
                            logger.warning(
                                f"User {ride.rider_id} attempted to use lady driver filter without capability"
                            )
                            raise HTTPException(
                                status_code=403,
                                detail={
                                    "error": "Lady_Driver_Unavailable",
                                    "message": "The Lady Driver option is exclusively available to verified female passengers.",
                                    "action": "Please verify your Government ID and ensure your profile gender matches your ID"
                                }
                            )
                        
                        # Secondary server-side check: Verify gender and verification status directly
                        try:
                            passenger = state.repo.get_passenger(ride.rider_id)
                            if not passenger:
                                logger.warning(f"Passenger {ride.rider_id} not found for Lady Driver validation")
                                raise HTTPException(
                                    status_code=403,
                                    detail={
                                        "error": "Lady_Driver_Unavailable",
                                        "message": "User profile not found. Please complete your profile verification.",
                                        "action": "Complete your profile and verify your Government ID"
                                    }
                                )
                            
                            # Check gender and verification status
                            is_female = passenger.gender and passenger.gender.upper() in ["FEMALE", "F"]
                            is_verified = passenger.idv_verified
                            
                            if not is_female:
                                logger.warning(
                                    f"SECURITY: User {ride.rider_id} (gender={passenger.gender}) attempted Lady Driver request. "
                                    f"Rejected - not female."
                                )
                                raise HTTPException(
                                    status_code=403,
                                    detail={
                                        "error": "Lady_Driver_Unavailable",
                                        "message": "The Lady Driver option is exclusively available to verified female passengers to maintain a secure ecosystem for our partners.",
                                        "action": "This feature is restricted to verified female passengers only"
                                    }
                                )
                            
                            if not is_verified:
                                logger.warning(
                                    f"User {ride.rider_id} attempted Lady Driver request without IDV verification. "
                                    f"Rejected - not verified."
                                )
                                raise HTTPException(
                                    status_code=403,
                                    detail={
                                        "error": "Lady_Driver_Unavailable",
                                        "message": "Please verify your Government ID to access the Lady Driver option.",
                                        "action": "Complete IDV verification in your profile settings"
                                    }
                                )
                            
                            # All checks passed - allow Lady Driver request
                            logger.info(
                                f"Lady Driver request validated for user {ride.rider_id}: "
                                f"gender={passenger.gender}, verified={is_verified}"
                            )
                            
                        except HTTPException:
                            raise
                        except Exception as e:
                            logger.error(f"Error validating Lady Driver request for {ride.rider_id}: {e}")
                            # Fail-safe: Deny if validation fails
                            raise HTTPException(
                                status_code=403,
                                detail={
                                    "error": "Lady_Driver_Unavailable",
                                    "message": "Unable to validate request. Please try again or contact support.",
                                    "action": "Contact support if this issue persists"
                                }
                            )
                        
                        # Track usage
                        await state.entitlement_client.track_usage(ride.rider_id, Capability.CAN_SELECT_LADY_DRIVER)
                    
                    if ride.premium_filters.extra_bag:
                        if not entitlements.has_capability(Capability.EXTRA_CABIN_BAG_ALLOWED):
                            logger.warning(
                                f"User {ride.rider_id} attempted to use extra bag filter without capability"
                            )
                            raise HTTPException(
                                status_code=403,
                                detail="Extra bag feature requires Premium subscription"
                            )
                        await state.entitlement_client.track_usage(ride.rider_id, Capability.EXTRA_CABIN_BAG_ALLOWED)
                    
                    if ride.premium_filters.elite_match:
                        if not entitlements.has_capability(Capability.ELITE_MATCH):
                            logger.warning(
                                f"User {ride.rider_id} attempted to use elite match without capability"
                            )
                            raise HTTPException(
                                status_code=403,
                                detail="Elite match feature requires Premium subscription"
                            )
                        await state.entitlement_client.track_usage(ride.rider_id, Capability.ELITE_MATCH)
                    
                    # Convert to PremiumFilters object if all checks pass
                    if isinstance(ride.premium_filters, dict):
                        premium_filters = PremiumFilters.from_dict(ride.premium_filters)
                    else:
                        premium_filters = ride.premium_filters
                elif ride.premium_filters:
                    # Fallback if entitlement_client not available
                    if isinstance(ride.premium_filters, dict):
                        premium_filters = PremiumFilters.from_dict(ride.premium_filters)
                    else:
                        premium_filters = ride.premium_filters
                
                # Broadcast to all drivers within 3km (with premium filtering)
                notified_count = await state.ws_manager.broadcast_bid(
                    ride_id=ride.uuid,
                    pickup_lat=ride.pickup.lat,
                    pickup_lon=ride.pickup.lon,
                    pickup_address=ride.pickup.address or f"{ride.pickup.lat},{ride.pickup.lon}",
                    dropoff_lat=ride.dropoff.lat,
                    dropoff_lon=ride.dropoff.lon,
                    dropoff_address=ride.dropoff.address or f"{ride.dropoff.lat},{ride.dropoff.lon}",
                    fare_estimate=ride.price or 0.0,
                    time_remaining_seconds=time_remaining,
                    surge_multiplier=1.0,  # Could be calculated from multiplier
                    is_counter_offer=False,  # New bid request
                    original_bid_id=None,
                    premium_filters=premium_filters
                )
                
                # Check for Lady_Driver_Unavailable error
                if premium_filters and premium_filters.gender_preference == Gender.FEMALE and notified_count == 0:
                    logger.warning(
                        f"Premium filter GenderPreference=FEMALE: No female drivers available for ride {ride.uuid}"
                    )
                logger.info(f"Bid broadcasted to {notified_count} drivers via WebSocket")
            except Exception as e:
                logger.error(f"Failed to broadcast bid via WebSocket: {e}")
    except Exception as e:
        logger.error(f"Failed to store ride in Redis: {e}")
        # Continue anyway - in-memory storage is still available
    
    return ride


@app.post("/submit_bid", response_model=Bid, status_code=status.HTTP_201_CREATED)
async def submit_bid(bid: Bid) -> Bid:
    """
    Submit a driver bid for a ride request.
    
    Enforces:
    - 3km geospatial limit (403 Forbidden if exceeded)
    - 120-second expiry (410 Gone if expired)
    - Status validation (409 Conflict if not OPEN)
    
    Args:
        bid: Driver bid details (must include driver_location)
        
    Returns:
        Created bid
        
    Raises:
        HTTPException: Various status codes based on validation failures
    """
    logger.info(f"New bid received for ride {bid.ride_uuid} from driver {bid.driver_id}")
    
    redis = get_redis()
    if _is_user_frozen(redis, bid.driver_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "ACCOUNT_FROZEN",
                "message": "Account temporarily suspended.",
                "action": "Contact support.",
            },
        )
    ride_key = f"ride:{bid.ride_uuid}"
    
    # Check if ride exists (handles TTL expiry)
    if not redis.exists(ride_key):
        logger.warning(f"Ride {bid.ride_uuid} not found (likely expired)")
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail={
                "error": "RIDE_EXPIRED",
                "message": f"Ride {bid.ride_uuid} has expired (120-second auction window closed)"
            }
        )
    
    # Get ride status atomically
    ride_status = redis.hget(ride_key, "status")
    
    # Check status - must be OPEN
    if ride_status != "OPEN":
        logger.warning(f"Ride {bid.ride_uuid} status is {ride_status}, not OPEN")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error": "STATUS_CONFLICT",
                "current_status": ride_status,
                "message": f"Ride {bid.ride_uuid} is not OPEN (status: {ride_status})"
            }
        )

    # Validate geospatial radius via Redis GEO (spatial truth in DB)
    radius_km = DEFAULT_SPATIAL_RADIUS_KM
    driver_lat = bid.driver_location.lat
    driver_lon = bid.driver_location.lon

    def _geo_members_within(geo_index_key: str) -> List[str]:
        try:
            # Prefer GEOSEARCH for Redis >= 6.2
            return redis.execute_command(
                "GEOSEARCH",
                geo_index_key,
                "FROMLONLAT",
                driver_lon,
                driver_lat,
                "BYRADIUS",
                radius_km,
                "km",
            )
        except Exception:
            try:
                # Fallback for older Redis
                return redis.georadius(geo_index_key, driver_lon, driver_lat, radius_km, unit="km")
            except Exception:
                return []

    in_radius = False
    for geo_index_key in ("index:geo:rides", "geo:rides"):
        candidates = _geo_members_within(geo_index_key)
        if bid.ride_uuid in candidates:
            in_radius = True
            break

    pickup_lat = float(redis.hget(ride_key, "pickup_lat") or 0)
    pickup_lon = float(redis.hget(ride_key, "pickup_lon") or 0)
    distance_km = haversine_distance(pickup_lat, pickup_lon, driver_lat, driver_lon)

    if not in_radius:
        logger.warning(
            f"Driver {bid.driver_id} is {distance_km:.2f}km away from ride {bid.ride_uuid} "
            f"(limit: {radius_km}km)"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "OUT_OF_RADIUS",
                "distance_km": round(distance_km, 2),
                "limit_km": radius_km,
                "message": f"Driver is {distance_km:.2f}km away, exceeds {radius_km}km limit"
            }
        )

    logger.info(
        f"Bid validated: Driver {bid.driver_id} is {distance_km:.2f}km away "
        f"(within {radius_km}km limit)"
    )
    
    # Store bid
    if bid.ride_uuid not in state.active_bids:
        state.active_bids[bid.ride_uuid] = []
    state.active_bids[bid.ride_uuid].append(bid)
    
    # Store in Redis with driver location for GEO tracking
    try:
        bids_key = f"bids:{bid.ride_uuid}"
        bid_payload = {
            "ride_uuid": bid.ride_uuid,
            "driver_id": bid.driver_id,
            "driver_lat": str(bid.driver_location.lat),
            "driver_lon": str(bid.driver_location.lon),
            "bid_price": str(bid.bid_price),
            "estimated_arrival": str(bid.estimated_arrival),
            "created_at": bid.created_at,
            "distance_km": str(round(distance_km, 2))
        }
        redis.hset(bids_key, bid.driver_id, json.dumps(bid_payload))
        redis.expire(bids_key, RIDE_TTL + 60)
        
        # Add driver location to GEO set for distance verification
        geo_key = "geo:drivers"
        redis.geoadd(geo_key, bid.driver_location.lon, bid.driver_location.lat, f"{bid.ride_uuid}:{bid.driver_id}")
        redis.expire(geo_key, RIDE_TTL + 60)
        
        logger.info(f"Bid stored in Redis: {bids_key} (driver_id={bid.driver_id})")
        
            # Record BAU metric: Bid submitted
        MetricsFactory.record_bau_task("matchmaker", "bid_submit", True)
    except Exception as e:
        logger.error(f"Failed to store bid in Redis: {e}")
        # Record BAU metric: Bid submission failed
        MetricsFactory.record_bau_task("matchmaker", "bid_submit", False)
    
    return bid


@app.post(
    "/accept_bid",
    status_code=status.HTTP_200_OK,
    tags=["🚴 Rider Journey"],
    summary="Accept a driver bid (atomic booking)",
    description="""
    ## Accept Driver Bid
    
    Atomically accepts a driver bid and books the ride using a Lua script to prevent race conditions.
    
    ### Business Logic:
    - **Atomic Lua Script**: 
      - Checks if ride key exists (handles TTL expiry)
      - Verifies ride status is "OPEN"
      - Atomically changes status to "BOOKED"
      - Moves ride data to archive_queue for Archivist processing
      - Prevents double-booking (two drivers winning same ride)
    - **Race Condition Prevention**: 
      - Lua script executes atomically in single CPU cycle
      - Returns HTTP 409 Conflict if status is not "OPEN"
      - Returns error if ride expired (RIDE_EXPIRED)
    - **Periodic Selfie Check (Lady Driver)**: 
      - If ride has gender_preference=FEMALE, selfie verification is logged
      - Server-side validation already performed in request_ride endpoint
      - Prevents account sharing for Lady Driver requests
    
    ### Following Steps (HATEOAS):
    1. **On 200 OK**: 
       - Ride status changed to "BOOKED"
       - Ride moved to archive_queue
       - System triggers Treasurer Agent via `payment_queue`
       - Rider receives confirmation notification
    2. **Payment Flow**: 
       - Treasurer generates Razorpay payment link
       - Rider completes payment
       - Zoho Books invoice created on payment confirmation
    3. **If 409 Conflict**: 
       - Ride already accepted by another driver
       - Rider should check ride status or create new request
    4. **If 410 Gone**: 
       - Ride expired before bid acceptance
       - Rider should create new ride request
    
    ### Example Request:
    ```json
    {
      "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
      "driver_id": "driver-789"
    }
    ```
    
    ### Example Response:
    ```json
    {
      "success": True,
      "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
      "driver_id": "driver-789",
      "status": "BOOKED",
      "message": "Bid accepted and ride moved to archive_queue"
    }
    ```
    """,
    responses={
        200: {
            "description": "Bid accepted successfully",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
                        "driver_id": "driver-789",
                        "status": "BOOKED",
                        "message": "Bid accepted and ride moved to archive_queue"
                    }
                }
            }
        },
        409: {"$ref": "#/components/responses/409_RaceCondition"},
        410: {"$ref": "#/components/responses/410_Gone"}
    }
)
async def accept_bid(ride_uuid: str, driver_id: str) -> Dict[str, Any]:
    """
    Accept a driver bid (atomic booking).
    
    Uses atomic Lua script to prevent race conditions.
    On success, triggers handoff to Treasurer via payment_queue.
    
    Args:
        ride_uuid: Ride UUID
        driver_id: Driver ID
        
    Returns:
        Success response
        
    Raises:
        HTTPException: 500 with fail-safe if Redis down, 409 if race condition
    """
    trace_id = generate_trace_id()
    logger.info(
        f"Accepting bid for ride {ride_uuid} from driver {driver_id} "
        f"(trace_id: {trace_id})"
    )
    
    # Check circuit breaker for Redis
    if state.redis_circuit.is_open():
        log_bau_break(
            ErrorCodes.NAV_REDIS_DOWN,
            "Redis unavailable - cannot accept bid",
            "matchmaker",
            "redis",
            trace_id
        )
        raise HTTPException(
            status_code=500,
            detail=create_fail_safe_response(
                ErrorCodes.NAV_REDIS_DOWN,
                "We've paused bid acceptance to protect your data.",
                "Please wait 2 minutes or return to Home.",
                trace_id,
                "matchmaker",
                "redis"
            )
        )
    """
    Accept a bid for a ride request atomically.
    
    Uses a Lua script to atomically:
    1. Change ride status from OPEN to BOOKED
    2. Move the deal to archive_queue
    
    This prevents double-booking without heavy locks.
    
    Args:
        ride_uuid: UUID of the ride request
        driver_id: ID of the driver whose bid is being accepted
        
    Returns:
        Success status and details
        
    Raises:
        HTTPException: If ride not found, status not OPEN, or bid not found
    """
    logger.info(f"Accepting bid for ride {ride_uuid} from driver {driver_id}")
    
    redis = get_redis()
    ride_key = f"ride:{ride_uuid}"
    archive_queue = "archive_queue"

    if _is_user_frozen(redis, driver_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "ACCOUNT_FROZEN",
                "message": "Account temporarily suspended.",
                "action": "Contact support.",
            },
        )

    ride_data = redis.hgetall(ride_key)
    if not ride_data:
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail={
                "error": "RIDE_EXPIRED",
                "message": f"Ride {ride_uuid} has expired (120-second auction window closed)"
            }
        )

    rider_id = str(ride_data.get("rider_id") or "").strip()
    if rider_id and _is_user_frozen(redis, rider_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "error": "ACCOUNT_FROZEN",
                "message": "Account temporarily suspended.",
                "action": "Contact support.",
            },
        )
    
    # Ride data already retrieved above for selfie check
    
    # Get bid data
    bids_key = f"bids:{ride_uuid}"
    bid_json = redis.hget(bids_key, driver_id)
    if not bid_json:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bid from driver {driver_id} for ride {ride_uuid} not found"
        )

    try:
        bid_data = json.loads(bid_json)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "BID_DATA_CORRUPT", "message": str(e)}
        )
    
    # Prepare ride data as JSON for archive_queue
    ride_json = json.dumps({
        "ride_uuid": ride_uuid,
        "pickup": {"lat": float(ride_data.get("pickup_lat", 0)), "lon": float(ride_data.get("pickup_lon", 0))},
        "dropoff": {"lat": float(ride_data.get("dropoff_lat", 0)), "lon": float(ride_data.get("dropoff_lon", 0))},
        "price": ride_data.get("price"),
        "status": "BOOKED",
        "driver_id": driver_id,
        "bid_price": bid_data.get("bid_price"),
        "estimated_arrival": bid_data.get("estimated_arrival"),
        "created_at": ride_data.get("created_at"),
        "booked_at": datetime.utcnow().isoformat()
    })
    
    # Execute Lua script atomically
    script = get_accept_bid_script(redis)
    result = script(
        keys=[ride_key, archive_queue],
        args=["OPEN", "BOOKED", driver_id, bid_data.get("bid_price", ""), ride_json]
    )
    
    if result[0] == 0:
        # Script returned error - handle different error types
        error_msg = result[1]
        
        if error_msg == "RIDE_EXPIRED":
            raise HTTPException(
                status_code=status.HTTP_410_GONE,
                detail={
                    "error": "RIDE_EXPIRED",
                    "message": f"Ride {ride_uuid} has expired (120-second auction window closed)"
                }
            )
        elif error_msg.startswith("STATUS_CONFLICT"):
            current_status = error_msg.split(":")[1] if ":" in error_msg else "UNKNOWN"
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "STATUS_CONFLICT",
                    "current_status": current_status,
                    "message": f"Ride {ride_uuid} is not OPEN (status: {current_status})"
                }
            )
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "BID_ACCEPTANCE_FAILED", "message": error_msg}
            )

    try:
        redis.expire(ride_key, 86400 * 7)
    except Exception as e:
        logger.warning(f"Failed to extend TTL for booked ride {ride_uuid}: {e}")

    try:
        redis.srem("index:active_rides", ride_uuid)
    except Exception as e:
        logger.warning(f"Failed to remove ride {ride_uuid} from index:active_rides: {e}")

    try:
        redis.zrem("geo:rides", ride_uuid)
        redis.zrem("index:geo:rides", ride_uuid)
    except Exception as e:
        logger.warning(f"Failed to remove ride {ride_uuid} from geo indices: {e}")

    try:
        redis.delete(f"bids:{ride_uuid}")
    except Exception as e:
        logger.warning(f"Failed to delete bids hash for ride {ride_uuid}: {e}")
    
    # Update in-memory state
    if ride_uuid in state.active_rides:
        state.active_rides[ride_uuid].status = "BOOKED"
    
    # Push to payment_queue for Treasurer to process
    try:
        payment_queue = "payment_queue"
        payment_request = {
            "ride_uuid": ride_uuid,
            "driver_id": driver_id,
            "amount": float(bid_data.get("bid_price", 0)),
            "customer_name": ride_data.get("customer_name", "Customer"),  # Should be from ride data
            "customer_email": ride_data.get("customer_email", ""),
            "customer_phone": ride_data.get("customer_phone", ""),
            "description": f"Ride payment for {ride_uuid}"
        }
        redis.lpush(payment_queue, json.dumps(payment_request))
        logger.info(f"Payment request pushed to payment_queue for ride {ride_uuid}")
    except Exception as e:
        logger.error(f"Failed to push to payment_queue: {e}")
        # Don't fail the bid acceptance if payment queue push fails
    
    logger.info(f"Bid accepted: Ride {ride_uuid} booked with driver {driver_id}")
    
    # Record BAU metric: Bid accepted
    MetricsFactory.record_bau_task("matchmaker", "bid_accept", True)
    
    return {
        "success": True,
        "ride_uuid": ride_uuid,
        "driver_id": driver_id,
        "status": "BOOKED",
        "message": "Bid accepted and ride moved to archive_queue"
    }


@app.get("/health")
async def health_check(response: Response) -> Dict[str, Any]:
    """
    Health check endpoint.
    
    Returns:
        Service health status
    """
    boot: Optional[BootState] = getattr(app.state, "boot", None)
    if boot is None:
        boot = BootState(service="matchmaker")

    try:
        redis = get_redis()
        redis.ping()
        redis_status = "connected"
    except Exception:
        redis_status = "disconnected"

    payload = boot.health_payload()
    payload.update(
        {
            "redis": redis_status,
            "active_rides": len(state.active_rides) if state else 0,
            "active_bids": sum(len(bids) for bids in state.active_bids.values()) if state else 0,
        }
    )

    if redis_status != "connected" or not boot.is_ready or boot.fatal_error:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    else:
        response.status_code = status.HTTP_200_OK

    return payload


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Matchmaker Agent",
        "status": "online",
        "version": "1.0.0"
    }


# ============================================================================
# Counter-Offer Endpoints
# ============================================================================

@app.post(
    "/counter-offer",
    status_code=status.HTTP_201_CREATED,
    tags=["🔴 Real-Time Bidding"],
    summary="Create and broadcast counter-offer (Priority 1)",
    description="""
    ## Create Counter-Offer
    
    Creates a counter-offer with Priority 1 (highest) for priority-driven bid management.
    Counter-offers are placed at the absolute top of the edge device min-heap.
    
    ### Business Logic:
    - **Priority 1 (Highest)**: Counter-offers have highest priority in min-heap
    - **30-Second TTL**: Counter-offers expire 30 seconds from creation
    - **O(log n) Insertion**: Edge device performs O(log n) insertion to place at top
    - **UI Highlighting**: Counter-offers trigger pulsing amber border on edge device
    
    ### Following Steps (HATEOAS):
    1. **On 201 Created**:
       - Counter-offer broadcasted to target driver via WebSocket
       - Edge device receives bid with `priority: 1` and `is_counter_offer: True`
       - UI shows pulsing amber border and plays sound notification
       - Bid inserted at top of min-heap (O(log n))
    2. **Within 30 seconds**:
       - Driver can accept counter-offer via WebSocket `ACCEPT_BID` message
       - If driver is on active ride, counter-offer is queued (Priority 1 maintained)
    3. **After 30 seconds**:
       - Counter-offer expires (server sends `BID_EXPIRED` notification)
       - Edge device removes from queue with fade-out animation
    
    ### Example Request:
    ```json
    {
      "ride_id": "ride-12345",
      "driver_id": "driver-789",
      "new_fare": 300.0,
      "original_bid_id": "bid-abc",
      "message": "Rider increased offer to INR 300"
    }
    ```
    
    ### Example Response:
    ```json
    {
      "success": True,
      "counter_offer_id": "counter-xyz",
      "ride_id": "ride-12345",
      "priority": 1,
      "expires_at": "2024-07-20T10:30:30.123456Z",
      "message": "Counter-offer broadcasted to driver"
    }
    ```
    """,
    responses={
        201: {
            "description": "Counter-offer created and broadcasted",
            "content": {
                "application/json": {
                    "example": {
                        "success": True,
                        "counter_offer_id": "counter-xyz",
                        "ride_id": "ride-12345",
                        "priority": 1,
                        "expires_at": "2024-07-20T10:30:30.123456Z"
                    }
                }
            }
        },
        404: {
            "description": "Ride or driver not found"
        }
    }
)
async def create_counter_offer(
    ride_id: str,
    driver_id: str,
    new_fare: float,
    original_bid_id: Optional[str] = None,
    message: Optional[str] = None
) -> Dict[str, Any]:
    """
    Create and broadcast a counter-offer with Priority 1.
    
    Args:
        ride_id: Ride identifier
        driver_id: Target driver identifier
        new_fare: New fare amount in counter-offer
        original_bid_id: Original bid ID (optional)
        message: Optional message from rider
        
    Returns:
        Counter-offer creation response
    """
    if not state.counter_offer_handler:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Counter-offer service unavailable"
        )
    
    # Get ride details from repository
    ride = state.repo.get_ride(ride_id)
    if not ride:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ride {ride_id} not found"
        )
    
    # Create counter-offer
    counter_offer = await state.counter_offer_handler.create_counter_offer(
        ride_id=ride_id,
        driver_id=driver_id,
        new_fare=new_fare,
        original_bid_id=original_bid_id,
        message=message
    )
    
    # Broadcast to driver
    success = await state.counter_offer_handler.broadcast_counter_offer(
        counter_offer=counter_offer,
        driver_id=driver_id,
        pickup_lat=ride.pickup.lat,
        pickup_lon=ride.pickup.lon,
        pickup_address=ride.pickup.address or f"{ride.pickup.lat},{ride.pickup.lon}",
        dropoff_lat=ride.dropoff.lat,
        dropoff_lon=ride.dropoff.lon,
        dropoff_address=ride.dropoff.address or f"{ride.dropoff.lat},{ride.dropoff.lon}"
    )
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Driver {driver_id} not connected or not within 3km radius"
        )
    
    return {
        "success": True,
        "counter_offer_id": f"counter-{counter_offer.ride_id}",
        "ride_id": ride_id,
        "priority": 1,
        "expires_at": counter_offer.expires_at,
        "message": "Counter-offer broadcasted to driver (Priority 1)"
    }


# ============================================================================
# Clock Sync Endpoint (for Supervisor)
# ============================================================================

@app.get(
    "/clock-sync",
    response_model=ClockSyncResponse,
    tags=["🧠 System Intelligence"],
    summary="Get server timestamp for edge device clock sync",
    description="""
    ## Clock Sync Endpoint
    
    Provides server timestamp for edge device clock synchronization.
    Used by Supervisor Agent to periodically sync edge device clocks.
    
    ### Business Logic:
    - **Periodic Sync**: Supervisor calls this endpoint every 5 minutes
    - **30-Second TTL Accuracy**: Ensures edge device 30s expiry is accurate
    - **Network Gap Handling**: Edge device uses local timer if network unavailable
    
    ### Following Steps (HATEOAS):
    1. **Edge Device**: Receives server timestamp and syncs local clock
    2. **Bid Expiry**: Edge device calculates expiry using synced clock
    3. **Network Gap**: If sync fails, edge device uses local timer (graceful degradation)
    
    ### Example Response:
    ```json
    {
      "server_timestamp": "2024-07-20T10:30:00.123456Z",
      "server_time_unix": 1721472600.123456,
      "timezone": "UTC"
    }
    ```
    """,
    responses={
        200: {
            "description": "Server timestamp for clock sync",
            "content": {
                "application/json": {
                    "example": {
                        "server_timestamp": "2024-07-20T10:30:00.123456Z",
                        "server_time_unix": 1721472600.123456,
                        "timezone": "UTC"
                    }
                }
            }
        }
    }
)
async def clock_sync() -> ClockSyncResponse:
    """
    Get server timestamp for edge device clock synchronization.
    
    Returns:
        Clock sync response with server timestamp
    """
    import time
    
    server_time = datetime.utcnow()
    server_time_unix = time.time()
    
    return ClockSyncResponse(
        server_timestamp=server_time.isoformat(),
        server_time_unix=server_time_unix,
        timezone="UTC"
    )
