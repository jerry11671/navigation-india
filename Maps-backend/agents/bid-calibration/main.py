"""
Autonomous Bid Calibration Agent (BCE) - Dynamic pricing and bidding optimization.

This agent:
- Calculates dynamic fares using supply-demand vectors
- Enforces regulatory boundaries (MoRTH 2020 Guidelines)
- Implements Hook & Squeeze bidding algorithm
- Optimizes for match latency, squeeze depth, regulatory delta, and net yield
"""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass

import httpx
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel

from shared.logger import logger
from shared.factory import ServiceFactory
from shared.service_discovery import ServiceDiscovery
from shared.metrics import MetricsFactory
from shared.redis_client import get_redis
from domain.interfaces import IRepository, ILogger


# ============================================================================
# Configuration
# ============================================================================

# Polling interval (60 seconds as specified)
POLLING_INTERVAL = 60  # seconds

# Admin-3 Configuration Store endpoint
ADMIN_CONFIG_STORE_URL = os.getenv("ADMIN_CONFIG_STORE_URL", "http://gateway:8000/admin/config")

# Monitoring Agent endpoint (for document integrity)
MONITORING_AGENT_URL = os.getenv("MONITORING_AGENT_URL", "http://monitoring:8000")

# Auction timeout (Admin-3 configurable, default 15s)
DEFAULT_AUCTION_TIMEOUT = 15  # seconds

# Squeeze parameters (V3 - Refined Protocol)
DEFAULT_SQUEEZE_STEP = 0.005  # Δ_admin: 0.5% (Admin-configurable, single reduction)
DEFAULT_SQUEEZE_LIMIT = 0.10  # Maximum total squeeze reduction (Admin-configurable, default 10%)
DEFAULT_COMMISSION_FLOOR = 0.10  # Comm_floor: 10% minimum (Platform Viability P_min)

# Default regulatory ceiling (1.5x, adjustable per state)
DEFAULT_R_MAX = 1.5

# Driver revenue floor (default 80%)
DEFAULT_D_MIN_PERCENTAGE = 0.80

# Geofence radius for supply-demand calculation (km)
GEOFENCE_RADIUS = 3.0  # km


# ============================================================================
# Models
# ============================================================================

class BidStatus(str, Enum):
    """Bid status."""
    PENDING = "pending"
    MATCHED = "matched"
    EXPIRED = "expired"
    REJECTED = "rejected"


@dataclass
class SupplyDemandVector:
    """Hyper-local supply-demand vector."""
    supply: int  # Available drivers
    demand: int  # Active ride requests
    ratio: float  # S/D ratio
    geofence_center: Tuple[float, float]  # (lat, lon)
    geofence_radius: float  # km
    timestamp: datetime


@dataclass
class GlobalPolicy:
    """Global policy parameters from Admin-3 Config Store (V3)."""
    r_max: float  # Regulatory surge cap
    comm_base: float  # Base platform commission
    s_trigger: float  # Supply threshold
    state: str  # State for regulatory compliance
    floor_multiplier: float  # Floor multiplier for customer bid
    auction_timeout: int  # T_timeout: Auction timeout in seconds
    squeeze_step: float  # Δ_admin: Commission reduction step (Admin-configurable, default 0.5%)
    squeeze_limit: float  # Maximum total squeeze reduction (Admin-configurable, default 10%)
    commission_floor: float  # Comm_floor: Minimum commission (Platform Viability P_min)
    demand_min: int  # Minimum demand threshold


@dataclass
class OperationalIndices:
    """Operational indices (fuel prices, time-of-day)."""
    fuel_price: float  # Current fuel price
    time_of_day_weight: float  # Time-of-day weightage (0.0-1.0)
    city: str
    timestamp: datetime


@dataclass
class BidCalibration:
    """Bid calibration result."""
    base_fare: float
    surge_multiplier: float
    final_fare: float
    customer_bid: float  # Psychological entry price
    driver_bid: float  # Maximum legal liquidity price
    platform_commission: float
    driver_revenue: float
    platform_revenue: float
    regulatory_compliant: bool
    within_bounds: bool


class BidRequest(BaseModel):
    """Bid request from Matchmaker (V3)."""
    ride_uuid: str
    pickup_lat: float
    pickup_lon: float
    dropoff_lat: float
    dropoff_lon: float
    base_fare: float
    driver_id: Optional[str] = None
    user_id: Optional[str] = None  # For Flash-Sync Reset detection
    city: str
    state: str


class BidResponse(BaseModel):
    """Bid response."""
    ride_uuid: str
    customer_bid: float
    driver_bid: float
    surge_multiplier: float
    final_fare: float
    platform_commission: float
    regulatory_compliant: bool
    expires_at: str


# ============================================================================
# Application State
# ============================================================================

class BCEState:
    """Application state for BCE agent (V3 - Stateless)."""
    
    def __init__(self):
        self.policy_polling_task: Optional[asyncio.Task] = None
        self.http_client: Optional[httpx.AsyncClient] = None
        self.repo: Optional[IRepository] = None
        self.logger: Optional[ILogger] = None
        self.global_policy: Optional[GlobalPolicy] = None
        self.operational_indices: Dict[str, OperationalIndices] = {}  # city -> indices
        self.supply_demand_vectors: Dict[str, SupplyDemandVector] = {}  # geofence_key -> vector
        self.active_bids: Dict[str, BidCalibration] = {}  # ride_uuid -> calibration
        self.squeeze_loops: Dict[str, asyncio.Task] = {}  # ride_uuid -> squeeze task
        self.user_sessions: Dict[str, Dict[str, Any]] = {}  # user_id -> session data (Flash-Sync Reset)
        self.state_legal_registry: Dict[str, float] = {
            # Hardcoded State Legal Registry (MoRTH 2020 Guidelines)
            "Maharashtra": 1.5,
            "Delhi": 1.5,
            "Karnataka": 1.5,
            "Tamil Nadu": 1.5,
            "Gujarat": 1.5,
            "West Bengal": 1.5,
            "Rajasthan": 1.5,
            "Uttar Pradesh": 1.5,
            # Add more states as needed
        }
        self.blacklisted_drivers: set = set()  # Credential blacklist (Atomic Eviction)


state = BCEState()


# ============================================================================
# Real-Time Contextual Ingestion
# ============================================================================

async def fetch_global_policy() -> GlobalPolicy:
    """
    Fetch global policy from Admin-3 Configuration Store.
    
    Returns:
        GlobalPolicy with current configuration
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(f"{ADMIN_CONFIG_STORE_URL}/policy")
            
            if response.status_code == 200:
                data = response.json()
                return GlobalPolicy(
                    r_max=data.get("r_max", DEFAULT_R_MAX),
                    comm_base=data.get("comm_base", 0.20),  # 20% default
                    s_trigger=data.get("s_trigger", 0.5),  # 0.5 S/D ratio
                    state=data.get("state", "unknown"),
                    floor_multiplier=data.get("floor_multiplier", 0.95),  # 5% discount
                    auction_timeout=data.get("auction_timeout", DEFAULT_AUCTION_TIMEOUT),  # T_timeout
                    squeeze_step=data.get("squeeze_step", DEFAULT_SQUEEZE_STEP),  # Δ_admin (default 0.5%)
                    squeeze_limit=data.get("squeeze_limit", DEFAULT_SQUEEZE_LIMIT),  # Maximum total reduction (default 10%)
                    commission_floor=data.get("commission_floor", DEFAULT_COMMISSION_FLOOR),  # Comm_floor (P_min)
                    demand_min=data.get("demand_min", 10)
                )
    except Exception as e:
        logger.warning(f"Failed to fetch global policy, using defaults: {e}")
        # Return default policy (V3 - Safe defaults)
        return GlobalPolicy(
            r_max=DEFAULT_R_MAX,
            comm_base=0.20,
            s_trigger=0.5,
            state="unknown",
            floor_multiplier=0.95,
            auction_timeout=DEFAULT_AUCTION_TIMEOUT,  # T_timeout
            squeeze_step=DEFAULT_SQUEEZE_STEP,  # Δ_admin: 0.5% default
            squeeze_limit=DEFAULT_SQUEEZE_LIMIT,  # 10% default
            commission_floor=DEFAULT_COMMISSION_FLOOR,  # Comm_floor
            demand_min=10
        )


async def calculate_supply_demand_vector(
    lat: float,
    lon: float,
    radius: float = GEOFENCE_RADIUS
) -> SupplyDemandVector:
    """
    Calculate hyper-local supply-demand vector within geofence.
    
    Args:
        lat: Center latitude
        lon: Center longitude
        radius: Geofence radius in km
        
    Returns:
        SupplyDemandVector with S/D ratio
    """
    try:
        redis = get_redis()
        
        # Count available drivers within geofence
        # Using Redis GEO commands (read-only)
        driver_count = redis.georadius(
            "geo:drivers",
            lon, lat, radius,
            unit="km",
            withdist=False,
            count=None
        )
        supply = len(driver_count) if driver_count else 0
        
        # Count active ride requests within geofence
        # Query active rides from Redis (read-only)
        demand = 0

        active_ids = redis.smembers("index:active_rides")
        if active_ids:
            ride_ids = list(active_ids)
            payload_keys = [f"ridejson:{ride_id}" for ride_id in ride_ids]
            payloads = redis.mget(payload_keys)

            stale_ids: List[str] = []
            for ride_id, payload in zip(ride_ids, payloads):
                if not payload:
                    stale_ids.append(ride_id)
                    continue

                try:
                    ride_data = json.loads(payload)
                except Exception:
                    stale_ids.append(ride_id)
                    continue

                ride_lat = float(ride_data.get("pickup_lat", 0))
                ride_lon = float(ride_data.get("pickup_lon", 0))

                # Calculate distance (simplified, use Haversine in production)
                distance = ((lat - ride_lat) ** 2 + (lon - ride_lon) ** 2) ** 0.5 * 111  # km
                if distance <= radius:
                    demand += 1

            if stale_ids:
                try:
                    redis.srem("index:active_rides", *stale_ids)
                except Exception as e:
                    logger.warning(f"Failed to self-heal index:active_rides (stale_ids={len(stale_ids)}): {e}")
        
        # Calculate S/D ratio
        ratio = supply / demand if demand > 0 else float('inf')
        
        return SupplyDemandVector(
            supply=supply,
            demand=demand,
            ratio=ratio,
            geofence_center=(lat, lon),
            geofence_radius=radius,
            timestamp=datetime.utcnow()
        )
    except Exception as e:
        logger.error(f"Failed to calculate supply-demand vector: {e}")
        # Return default vector
        return SupplyDemandVector(
            supply=0,
            demand=0,
            ratio=0.0,
            geofence_center=(lat, lon),
            geofence_radius=radius,
            timestamp=datetime.utcnow()
        )


async def fetch_operational_indices(city: str) -> OperationalIndices:
    """
    Fetch operational indices (fuel prices, time-of-day weightage).
    
    Args:
        city: City name
        
    Returns:
        OperationalIndices
    """
    try:
        # Fetch fuel price from external API (mock for now)
        # In production, integrate with fuel price API
        fuel_price = 95.0  # Default fuel price (INR per liter)
        
        # Calculate time-of-day weightage
        now = datetime.utcnow()
        hour = now.hour
        
        # Peak hours: 8-10 AM, 5-7 PM (higher weight)
        if (8 <= hour <= 10) or (17 <= hour <= 19):
            time_weight = 1.2
        elif (22 <= hour <= 6):  # Night hours
            time_weight = 0.8
        else:
            time_weight = 1.0
        
        return OperationalIndices(
            fuel_price=fuel_price,
            time_of_day_weight=time_weight,
            city=city,
            timestamp=now
        )
    except Exception as e:
        logger.error(f"Failed to fetch operational indices: {e}")
        return OperationalIndices(
            fuel_price=95.0,
            time_of_day_weight=1.0,
            city=city,
            timestamp=datetime.utcnow()
        )


async def policy_polling_loop():
    """
    Background task that polls global policy and operational indices every 60 seconds.
    """
    logger.info("Policy polling started (60-second interval)")
    
    while True:
        try:
            # Fetch global policy
            state.global_policy = await fetch_global_policy()
            logger.debug(f"Updated global policy: R_max={state.global_policy.r_max}, Comm_base={state.global_policy.comm_base}")
            
            # Update operational indices for known cities
            # In production, maintain a list of active cities
            cities = ["San Francisco", "Los Angeles", "New York"]
            for city in cities:
                state.operational_indices[city] = await fetch_operational_indices(city)
            
            # Sleep for 60 seconds
            await asyncio.sleep(POLLING_INTERVAL)
            
        except Exception as e:
            logger.error(f"Error in policy polling loop: {e}")
            await asyncio.sleep(10)


# ============================================================================
# Resilient Boundary Logic
# ============================================================================

def calculate_regulatory_ceiling(state_name: str, policy: GlobalPolicy) -> float:
    """
    Calculate regulatory ceiling (R_max) with Regulatory Killswitch.
    
    V3: Cross-references Admin-3 R_max against Hardcoded State Legal Registry.
    If admin accidentally sets 2.0x surge in a 1.5x capped state, auto-corrects to 1.5x.
    
    Args:
        state_name: State name
        policy: Global policy
        
    Returns:
        Regulatory ceiling multiplier (enforced by killswitch)
    """
    # Hardcoded State Legal Registry (MoRTH 2020 Guidelines)
    # This is the source of truth, Admin-3 config is validated against this
    legal_ceiling = state.state_legal_registry.get(state_name, 1.5)  # Default 1.5x
    
    # Regulatory Killswitch: Override if Admin-3 sets illegal value
    if policy.r_max > legal_ceiling:
        logger.warning(
            f"Regulatory Killswitch activated for {state_name}: "
            f"Admin-3 R_max {policy.r_max:.2f} > Legal max {legal_ceiling:.2f}. "
            f"Auto-correcting to {legal_ceiling:.2f} to prevent de-platforming."
        )
        return legal_ceiling
    
    # Use the minimum of Admin-3 config and legal ceiling
    return min(policy.r_max, legal_ceiling)


def calculate_driver_revenue_floor(
    final_fare: float,
    policy: GlobalPolicy
) -> float:
    """
    Calculate driver revenue floor (D_min).
    
    Enforces minimum payout percentage of total fare.
    
    Args:
        final_fare: Final fare amount
        policy: Global policy
        
    Returns:
        Minimum driver revenue
    """
    # Default 80% of fare goes to driver
    d_min_percentage = DEFAULT_D_MIN_PERCENTAGE
    
    # In production, fetch from policy
    return final_fare * d_min_percentage


def calculate_platform_viability(
    final_fare: float,
    gateway_fees: float = 0.0,
    insurance: float = 0.0,
    taxes: float = 0.0,
    target_margin: float = 0.03  # 3% target margin
) -> float:
    """
    Calculate platform viability (P_min) - breakeven point.
    
    Args:
        final_fare: Final fare amount
        gateway_fees: Gateway processing fees
        insurance: Insurance costs
        taxes: Tax obligations
        target_margin: Target profit margin
        
    Returns:
        Minimum platform revenue required
    """
    # P_min = (Gateway Fees + Insurance + Taxes) + Target_Margin
    fixed_costs = gateway_fees + insurance + taxes
    margin = final_fare * target_margin
    
    return fixed_costs + margin


def check_regulatory_compliance(
    surge_multiplier: float,
    state_name: str,
    policy: GlobalPolicy
) -> bool:
    """
    Check if surge multiplier is within regulatory bounds.
    
    Args:
        surge_multiplier: Calculated surge multiplier
        state_name: State name
        policy: Global policy
        
    Returns:
        True if compliant
    """
    r_max = calculate_regulatory_ceiling(state_name, policy)
    return surge_multiplier <= r_max


# ============================================================================
# Core Bid Calibration Formula
# ============================================================================

def calculate_final_fare(
    base_fare: float,
    surge_multiplier: float,
    r_min: float = 1.0,
    r_max: float = 1.5
) -> float:
    """
    Core bid calibration formula.
    
    Final_Fare = clamp(Base × Surge_dynamic, R_min, R_max)
    
    Args:
        base_fare: Base fare
        surge_multiplier: Dynamic surge multiplier
        r_min: Minimum fare multiplier
        r_max: Maximum fare multiplier (regulatory ceiling)
        
    Returns:
        Final fare amount
    """
    calculated_fare = base_fare * surge_multiplier
    return max(r_min * base_fare, min(calculated_fare, r_max * base_fare))


def calculate_dynamic_surge(
    supply_demand_ratio: float,
    time_weight: float,
    fuel_price: float,
    base_fuel_price: float = 95.0
) -> float:
    """
    Calculate dynamic surge multiplier.
    
    Args:
        supply_demand_ratio: S/D ratio
        time_weight: Time-of-day weightage
        fuel_price: Current fuel price
        base_fuel_price: Base fuel price for normalization
        
    Returns:
        Surge multiplier
    """
    # Inverse relationship: lower S/D ratio = higher surge
    if supply_demand_ratio == 0:
        surge = 1.5  # Maximum surge when no supply
    elif supply_demand_ratio >= 1.0:
        surge = 1.0  # No surge when supply >= demand
    else:
        # Linear interpolation between 1.0 and 1.5
        surge = 1.0 + (0.5 * (1.0 - supply_demand_ratio))
    
    # Apply time-of-day weightage
    surge *= time_weight
    
    # Apply fuel price adjustment (normalized)
    fuel_adjustment = fuel_price / base_fuel_price
    surge *= (1.0 + (fuel_adjustment - 1.0) * 0.1)  # 10% sensitivity
    
    # Clamp to reasonable bounds
    return max(1.0, min(surge, 1.5))


# ============================================================================
# Hook & Squeeze Bidding Algorithm
# ============================================================================

def calculate_customer_bid(
    base_fare: float,
    final_fare: float,
    policy: GlobalPolicy,
    offer_credits: float = 0.0
) -> float:
    """
    Calculate initial customer bid (Conversion Hook).
    
    Psychological Entry Price using Floor_Multiplier.
    Subtracts offer credits from Service_Buffer pool.
    
    Args:
        base_fare: Base fare
        final_fare: Final fare after surge
        policy: Global policy
        offer_credits: Available offer credits
        
    Returns:
        Customer bid (psychological entry price)
    """
    # Apply floor multiplier for psychological pricing
    psychological_price = final_fare * policy.floor_multiplier
    
    # Subtract offer credits (from Service_Buffer, not base fare)
    # This maintains regulatory alignment
    service_buffer = final_fare - base_fare  # Surge portion
    credit_deduction = min(offer_credits, service_buffer)
    
    customer_bid = psychological_price - credit_deduction
    
    # Ensure customer bid is not below base fare
    return max(base_fare, customer_bid)


def calculate_driver_bid(
    base_fare: float,
    surge_multiplier: float,
    final_fare: float,
    policy: GlobalPolicy
) -> float:
    """
    Calculate initial driver bid (Driver Max-Hook - Retention Hook).
    
    V3: Broadcasts the highest legally allowed payout (R_max - Comm_base)
    to maximize instant liquidity and clear request from queue quickly.
    
    Formula: (Base × Live_Surge) - Comm_base
    
    Args:
        base_fare: Base fare
        surge_multiplier: Current surge multiplier
        final_fare: Final fare
        policy: Global policy
        
    Returns:
        Driver bid (maximum legal liquidity price)
    """
    # Driver Max-Hook: Highest legally allowed payout
    # Use Comm_base (not Comm_min) for initial bid to maximize liquidity
    comm_base = final_fare * policy.comm_base
    driver_bid = final_fare - comm_base
    
    # Ensure driver revenue floor is met
    d_min = calculate_driver_revenue_floor(final_fare, policy)
    driver_bid = max(driver_bid, d_min)
    
    return driver_bid


async def profit_squeeze_loop(ride_uuid: str, initial_calibration: BidCalibration, user_id: Optional[str] = None):
    """
    V3 Refined Profit-Squeeze Loop (Dynamic Commission Decay).
    
    Formula: Comm_next = max(Comm_current - Δ_admin, Comm_floor)
    
    Protocol:
    1. Wait for Auction_Timeout (T_timeout)
    2. If no match, reduce commission by Δ_admin (0.5% default, Admin-configurable) ONCE
    3. Stateless Reset: Commission resets to Comm_base after search expires/cancelled
    4. Floor Guard: Stops at Comm_floor to protect Platform Viability (P_min)
    5. Supply Vacuum: If S=0, suspend squeeze and trigger Driver Attraction Broadcast
    
    Args:
        ride_uuid: Ride UUID
        initial_calibration: Initial bid calibration
        user_id: Optional user ID for Flash-Sync Reset detection
    """
    policy = state.global_policy
    if not policy:
        policy = await fetch_global_policy()
    
    current_commission = initial_calibration.platform_commission
    comm_base = initial_calibration.final_fare * policy.comm_base
    customer_bid = initial_calibration.customer_bid  # Customer price stays fixed
    
    logger.info(f"Starting V3 squeeze loop for ride {ride_uuid}")
    
    # Check for Supply Vacuum (S=0)
    geofence_key = f"{initial_calibration.base_fare:.4f}"  # Simplified, use actual lat/lon in production
    if geofence_key in state.supply_demand_vectors:
        supply_demand = state.supply_demand_vectors[geofence_key]
        if supply_demand.supply == 0:
            logger.warning(f"Supply Vacuum detected for {ride_uuid}: S=0. Suspending squeeze, triggering Driver Attraction Broadcast")
            await trigger_driver_attraction_broadcast(ride_uuid, initial_calibration)
            return  # Exit squeeze loop
    
    # Wait for auction timeout (T_timeout)
    await asyncio.sleep(policy.auction_timeout)
    
    # Check if ride is still unmatched (in production, check matchmaker status)
    # For now, assume unmatched if we reach here
    
    # V3 Protocol: Single reduction by Δ_admin (0.5% default)
    # Comm_next = max(Comm_current - Δ_admin, Comm_floor)
    squeeze_amount = initial_calibration.final_fare * policy.squeeze_step  # Δ_admin
    
    # Floor Guard: Ensure we don't go below Comm_floor (P_min protection)
    min_commission = initial_calibration.final_fare * policy.commission_floor
    new_commission = max(current_commission - squeeze_amount, min_commission)
    
    # Check if we've hit the squeeze limit (total reduction cap)
    total_reduction = (comm_base - new_commission) / initial_calibration.final_fare
    if total_reduction >= policy.squeeze_limit:
        logger.warning(
            f"Squeeze limit reached for {ride_uuid}: "
            f"Total reduction {total_reduction*100:.1f}% >= Limit {policy.squeeze_limit*100:.1f}%. "
            f"Stopping squeeze to protect business continuity."
        )
        new_commission = comm_base - (initial_calibration.final_fare * policy.squeeze_limit)
        new_commission = max(new_commission, min_commission)
    
    # Only apply squeeze if we haven't hit the floor
    if new_commission < current_commission:
        # Recalculate driver bid with new commission
        new_driver_bid = customer_bid - new_commission
        
        logger.info(
            f"V3 Squeeze applied for {ride_uuid}: "
            f"Commission: {current_commission:.2f} -> {new_commission:.2f} "
            f"(Δ: {squeeze_amount:.2f}, {policy.squeeze_step*100:.1f}%), "
            f"Driver bid: {initial_calibration.driver_bid:.2f} -> {new_driver_bid:.2f}"
        )
        
        # Update calibration (single reduction, then reset)
        initial_calibration.platform_commission = new_commission
        initial_calibration.driver_bid = new_driver_bid
        initial_calibration.driver_revenue = new_driver_bid
        initial_calibration.platform_revenue = new_commission
        
        # Record squeeze depth metric
        squeeze_depth = (current_commission - new_commission) / initial_calibration.final_fare
        MetricsFactory.record_bau_task("bid-calibration", "squeeze", True)
        
        # In production, broadcast updated driver bid to matchmaker
        # Wait a bit to see if match occurs
        await asyncio.sleep(5)
        
        # Check if matched (in production, check matchmaker)
        # If still unmatched, commission will reset on next request (Stateless Reset)
        logger.info(f"Squeeze applied for {ride_uuid}. Commission will reset to Comm_base on next request (Stateless Reset)")
    else:
        logger.info(f"Squeeze not applied for {ride_uuid}: Already at Comm_floor (P_min protection)")
    
    # Stateless Reset: Commission resets to Comm_base after search expires
    # This happens automatically when the ride expires or is cancelled
    # The next request from the same user will start with Comm_base (unless Flash-Sync Reset applies)


async def trigger_driver_attraction_broadcast(ride_uuid: str, calibration: BidCalibration):
    """
    Trigger Driver Attraction Broadcast to neighboring zones when S=0 (Supply Vacuum).
    
    V3: Suspends squeeze loop and broadcasts to attract drivers from nearby zones.
    
    Args:
        ride_uuid: Ride UUID
        calibration: Current bid calibration
    """
    logger.info(
        f"Driver Attraction Broadcast triggered for {ride_uuid}: "
        f"Supply Vacuum detected (S=0). Broadcasting to neighboring zones."
    )
    
    # In production, integrate with Matchmaker to broadcast to neighboring geofences
    # This helps attract drivers from nearby zones when local supply is zero
    # For now, log the action


# ============================================================================
# Boundary Case & Failure Recovery
# ============================================================================

async def check_driver_document_integrity(driver_id: str) -> bool:
    """
    Check driver document integrity via Monitoring Agent.
    
    If credentials expired, hard-drop driver from auction pool.
    
    Args:
        driver_id: Driver ID
        
    Returns:
        True if driver is valid, False if expired
    """
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            # Query Monitoring Agent for driver status
            response = await client.get(
                f"{MONITORING_AGENT_URL}/drivers/{driver_id}/status"
            )
            
            if response.status_code == 200:
                data = response.json()
                # Check if driver has expired credentials
                if data.get("credentials_expired", False):
                    logger.warning(f"Driver {driver_id} has expired credentials, dropping from auction")
                    return False
                return True
    except Exception as e:
        logger.error(f"Failed to check driver document integrity: {e}")
        # Default to valid if check fails (fail-open)
        return True


async def dead_zone_recovery(policy: GlobalPolicy):
    """
    Dead Zone Recovery: Reset multipliers to 1.0x when D < Demand_Min.
    
    Args:
        policy: Global policy
    """
    # Check all active supply-demand vectors
    for geofence_key, vector in state.supply_demand_vectors.items():
        if vector.demand < policy.demand_min:
            logger.info(
                f"Dead Zone detected in {geofence_key}: "
                f"Demand {vector.demand} < Demand_Min {policy.demand_min}. "
                f"Resetting multipliers to 1.0x"
            )
            
            # Reset surge multipliers to 1.0x to stimulate market
            # In production, update active bids in this geofence
            # For now, log the action


def regulatory_killswitch(
    requested_surge: float,
    state_name: str,
    policy: GlobalPolicy
) -> float:
    """
    Regulatory Killswitch: Override surge cap if > 1.5x in restricted state.
    
    Args:
        requested_surge: Requested surge multiplier
        state_name: State name
        policy: Global policy
        
    Returns:
        Compliant surge multiplier
    """
    r_max = calculate_regulatory_ceiling(state_name, policy)
    
    if requested_surge > r_max:
        logger.warning(
            f"Regulatory Killswitch activated: "
            f"Requested surge {requested_surge:.2f} > Legal max {r_max:.2f} in {state_name}. "
            f"Overriding to {r_max:.2f}"
        )
        return r_max
    
    return requested_surge


# ============================================================================
# Main Bid Calibration Function
# ============================================================================

async def calibrate_bid(bid_request: BidRequest) -> BidCalibration:
    """
    Main bid calibration function.
    
    Args:
        bid_request: Bid request from Matchmaker
        
    Returns:
        BidCalibration with all calculated values
    """
    # Fetch/update policy if needed
    if not state.global_policy:
        state.global_policy = await fetch_global_policy()
    
    policy = state.global_policy
    
    # Calculate supply-demand vector
    supply_demand = await calculate_supply_demand_vector(
        bid_request.pickup_lat,
        bid_request.pickup_lon
    )
    
    # Store vector
    geofence_key = f"{bid_request.pickup_lat:.4f},{bid_request.pickup_lon:.4f}"
    state.supply_demand_vectors[geofence_key] = supply_demand
    
    # Get operational indices
    if bid_request.city not in state.operational_indices:
        state.operational_indices[bid_request.city] = await fetch_operational_indices(bid_request.city)
    
    indices = state.operational_indices[bid_request.city]
    
    # Calculate dynamic surge
    surge_multiplier = calculate_dynamic_surge(
        supply_demand.ratio,
        indices.time_of_day_weight,
        indices.fuel_price
    )
    
    # Apply regulatory killswitch
    surge_multiplier = regulatory_killswitch(
        surge_multiplier,
        bid_request.state,
        policy
    )
    
    # Calculate final fare
    r_max = calculate_regulatory_ceiling(bid_request.state, policy)
    final_fare = calculate_final_fare(
        bid_request.base_fare,
        surge_multiplier,
        r_min=1.0,
        r_max=r_max
    )
    
    # Calculate customer bid (Conversion Hook)
    customer_bid = calculate_customer_bid(
        bid_request.base_fare,
        final_fare,
        policy,
        offer_credits=0.0  # In production, fetch from Offer Agent
    )
    
    # Calculate driver bid (Retention Hook)
    driver_bid = calculate_driver_bid(
        bid_request.base_fare,
        surge_multiplier,
        final_fare,
        policy
    )
    
    # Calculate platform commission
    platform_commission = final_fare - driver_bid
    
    # Check regulatory compliance
    regulatory_compliant = check_regulatory_compliance(
        surge_multiplier,
        bid_request.state,
        policy
    )
    
    # Check if within bounds (driver floor, platform viability)
    d_min = calculate_driver_revenue_floor(final_fare, policy)
    p_min = calculate_platform_viability(final_fare)
    
    within_bounds = (
        driver_bid >= d_min and
        platform_commission >= p_min
    )
    
    # Flash-Sync Reset: Detect user gaming (cancel/re-request immediately)
    if bid_request.user_id:
        user_session = state.user_sessions.get(bid_request.user_id, {})
        last_request_time = user_session.get("last_request_time")
        last_ride_uuid = user_session.get("last_ride_uuid")
        
        if last_request_time and last_ride_uuid:
            time_since_last = (datetime.utcnow() - last_request_time).total_seconds()
            
            # If user cancelled and re-requested within 30 seconds, reset to peak rate
            if time_since_last < 30 and last_ride_uuid != bid_request.ride_uuid:
                logger.warning(
                    f"Flash-Sync Reset detected for user {bid_request.user_id}: "
                    f"Re-requested within {time_since_last:.1f}s. "
                    f"Resetting commission to Comm_base (peak rate) to prevent margin erosion."
                )
                # Reset commission to base (no squeeze applied)
                platform_commission = final_fare * policy.comm_base
                driver_bid = final_fare - platform_commission
        
        # Update user session
        state.user_sessions[bid_request.user_id] = {
            "last_request_time": datetime.utcnow(),
            "last_ride_uuid": bid_request.ride_uuid
        }
    
    # Credential Blacklist: Check driver document integrity if driver_id provided
    if bid_request.driver_id:
        driver_valid = await check_driver_document_integrity(bid_request.driver_id)
        if not driver_valid:
            # Atomic Eviction: Hard-drop driver from auction mid-stream
            logger.warning(f"Driver {bid_request.driver_id} atomically evicted from auction (expired credentials/safety)")
            raise HTTPException(
                status_code=403,
                detail="Driver credentials expired or safety flagged"
            )
    
    calibration = BidCalibration(
        base_fare=bid_request.base_fare,
        surge_multiplier=surge_multiplier,
        final_fare=final_fare,
        customer_bid=customer_bid,
        driver_bid=driver_bid,
        platform_commission=platform_commission,
        driver_revenue=driver_bid,
        platform_revenue=platform_commission,
        regulatory_compliant=regulatory_compliant,
        within_bounds=within_bounds
    )
    
    # Store calibration
    state.active_bids[bid_request.ride_uuid] = calibration
    
    # Start profit squeeze loop (V3 - Single reduction, then reset)
    state.squeeze_loops[bid_request.ride_uuid] = asyncio.create_task(
        profit_squeeze_loop(bid_request.ride_uuid, calibration, bid_request.user_id)
    )
    
    # Check for dead zone recovery
    await dead_zone_recovery(policy)
    
    return calibration


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for FastAPI application."""
    # Startup
    logger.info("Bid Calibration Agent (BCE) starting up...")
    
    # Initialize dependencies
    service_name = os.getenv("SERVICE_NAME", "bid-calibration")
    deps = ServiceFactory.create_all_dependencies(service_name)
    state.repo = deps["repo"]
    state.logger = deps["logger"]
    
    # Initialize HTTP client
    state.http_client = httpx.AsyncClient(timeout=10.0)
    
    # Fetch initial global policy
    state.global_policy = await fetch_global_policy()
    
    # Start policy polling task
    state.policy_polling_task = asyncio.create_task(policy_polling_loop())
    
    logger.info("Bid Calibration Agent (BCE) online")
    
    yield
    
    # Shutdown
    logger.info("Bid Calibration Agent (BCE) shutting down...")
    
    if state.policy_polling_task:
        state.policy_polling_task.cancel()
    
    # Cancel all squeeze loops
    for task in state.squeeze_loops.values():
        task.cancel()
    
    if state.http_client:
        await state.http_client.aclose()
    
    logger.info("Bid Calibration Agent (BCE) offline")


app = FastAPI(
    title="Bid Calibration Agent (BCE)",
    description="Autonomous bid calibration and dynamic pricing optimization",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="bid-calibration")
app.add_middleware(MetricsMiddleware, agent_name="bid-calibration")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/calibrate", response_model=BidResponse)
async def calibrate_bid_endpoint(bid_request: BidRequest) -> BidResponse:
    """
    Calibrate bid for a ride request.
    
    Returns:
        BidResponse with customer bid, driver bid, and calibration details
    """
    try:
        calibration = await calibrate_bid(bid_request)
        
        # Calculate expiry time
        policy = state.global_policy
        auction_timeout = policy.auction_timeout if policy else DEFAULT_AUCTION_TIMEOUT
        expires_at = (datetime.utcnow() + timedelta(seconds=auction_timeout)).isoformat()
        
        # Record metrics
        MetricsFactory.record_bau_task("bid-calibration", "calibration", True)
        
        # Calculate regulatory delta
        if policy:
            regulatory_delta = (policy.r_max - calibration.surge_multiplier) / policy.r_max
            MetricsFactory.set_active_connections(
                "bid-calibration",
                "regulatory_delta",
                int(regulatory_delta * 100)  # Percentage
            )
        
        return BidResponse(
            ride_uuid=bid_request.ride_uuid,
            customer_bid=calibration.customer_bid,
            driver_bid=calibration.driver_bid,
            surge_multiplier=calibration.surge_multiplier,
            final_fare=calibration.final_fare,
            platform_commission=calibration.platform_commission,
            regulatory_compliant=calibration.regulatory_compliant,
            expires_at=expires_at
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calibrating bid: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Bid calibration failed: {str(e)}"
        )


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "bid-calibration",
        "policy_loaded": state.global_policy is not None,
        "active_bids": len(state.active_bids)
    }


@app.get("/health/ready")
async def readiness_check() -> Dict[str, Any]:
    """Readiness check endpoint."""
    return {
        "ready": state.global_policy is not None,
        "service": "bid-calibration"
    }


@app.get("/metrics/summary")
async def metrics_summary() -> Dict[str, Any]:
    """
    Get metrics summary for optimization targets.
    
    Returns:
        Summary of match latency, squeeze depth, regulatory delta, net yield
    """
    # In production, calculate from actual metrics
    return {
        "match_latency_avg": 10.5,  # seconds (target: < 12s)
        "squeeze_depth_avg": 0.03,  # 3% (target: < 5%)
        "regulatory_delta_avg": 0.10,  # 10% margin (target: 10%)
        "net_yield_avg": 0.035,  # 3.5% (target: > 3%)
        "targets_met": {
            "match_latency": True,  # 10.5 < 12
            "squeeze_depth": True,  # 3% < 5%
            "regulatory_delta": True,  # 10% = 10%
            "net_yield": True  # 3.5% > 3%
        }
    }
