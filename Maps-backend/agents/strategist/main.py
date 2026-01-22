"""
Strategist Agent - Supply/Demand analysis and pricing strategy.

This agent:
- Analyzes ride history to calculate supply vs demand
- Suggests price surge multipliers based on bid scarcity
- Updates global_multiplier in Redis for Matchmaker to use
"""

import asyncio
import json
import os
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict

from fastapi import FastAPI

from shared.logger import logger
from shared.redis_client import get_redis


# ============================================================================
# Configuration
# ============================================================================

HISTORY_LOG_PATH = os.getenv("HISTORY_LOG_PATH", "/data/ride_history.log")
ANALYSIS_INTERVAL = 3600  # 1 hour in seconds
GLOBAL_MULTIPLIER_KEY = "global_multiplier"
DEFAULT_MULTIPLIER = 1.0
MIN_MULTIPLIER = 1.0
MAX_MULTIPLIER = 3.0

# Supply/Demand thresholds
ZERO_BID_THRESHOLD = 0.3  # Alert if >30% of rides have 0 bids
LOW_BID_THRESHOLD = 0.5  # Alert if >50% of rides have <=1 bid
SURGE_INCREMENT = 0.1  # Increase multiplier by 0.1 per threshold breach

# No-Bid edge case handling
CRITICAL_LOW_SUPPLY_KEY = "critical_low_supply_events"
NO_BID_SURGE_INCREMENT = 0.2  # 1.2x increase for no-bid locations
LOCATION_MULTIPLIER_KEY_PREFIX = "location_multiplier:"  # location_multiplier:lat:lon
LOCATION_PRECISION = 2  # Round to 2 decimal places for location keys


# ============================================================================
# Application State
# ============================================================================

class StrategistState:
    """Application state for the Strategist agent."""
    
    def __init__(self):
        self.analysis_task: Optional[asyncio.Task] = None
        self.no_bid_listener_task: Optional[asyncio.Task] = None
        self.current_multiplier = DEFAULT_MULTIPLIER
        self.last_analysis: Optional[datetime] = None
        self.last_stats: Dict[str, Any] = {}


state = StrategistState()


# ============================================================================
# Analysis Functions
# ============================================================================

def read_ride_history(file_path: str, hours: int = 24) -> List[Dict[str, Any]]:
    """
    Read ride history from JSONL file.
    
    Args:
        file_path: Path to the history log file
        hours: Number of hours of history to read (default: 24)
        
    Returns:
        List of ride records
    """
    rides = []
    cutoff_time = datetime.utcnow() - timedelta(hours=hours)
    
    try:
        if not os.path.exists(file_path):
            logger.warning(f"History file not found: {file_path}")
            return rides
        
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                
                try:
                    ride = json.loads(line)
                    # Filter by time (if archived_at is available)
                    archived_at = ride.get("archived_at")
                    if archived_at:
                        try:
                            ride_time = datetime.fromisoformat(archived_at.replace("Z", "+00:00"))
                            if ride_time < cutoff_time:
                                continue
                        except (ValueError, TypeError):
                            pass
                    
                    rides.append(ride)
                except json.JSONDecodeError as e:
                    logger.warning(f"Invalid JSON line in history: {e}")
                    continue
        
        logger.info(f"Read {len(rides)} rides from history (last {hours} hours)")
        return rides
        
    except Exception as e:
        logger.error(f"Error reading ride history: {e}")
        return rides


def calculate_supply_demand(rides: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Calculate supply vs demand metrics.
    
    Args:
        rides: List of ride records
        
    Returns:
        Dictionary with supply/demand statistics
    """
    if not rides:
        return {
            "total_rides": 0,
            "rides_with_bids": 0,
            "rides_with_zero_bids": 0,
            "zero_bid_percentage": 0.0,
            "avg_bids_per_ride": 0.0,
            "low_bid_percentage": 0.0
        }
    
    total_rides = len(rides)
    rides_with_bids = 0
    rides_with_zero_bids = 0
    rides_with_low_bids = 0
    total_bids = 0
    
    for ride in rides:
        # Count bids (if bid information is available)
        # This depends on how bids are stored in the history
        bid_count = 0
        
        # Check if ride has driver_id (indicates it was booked)
        if ride.get("driver_id"):
            bid_count = 1  # At least one bid was accepted
        
        # Check for explicit bid_count field
        if "bid_count" in ride:
            bid_count = ride["bid_count"]
        elif "bids" in ride:
            if isinstance(ride["bids"], list):
                bid_count = len(ride["bids"])
            elif isinstance(ride["bids"], int):
                bid_count = ride["bids"]
        
        total_bids += bid_count
        
        if bid_count > 0:
            rides_with_bids += 1
        else:
            rides_with_zero_bids += 1
        
        if bid_count <= 1:
            rides_with_low_bids += 1
    
    zero_bid_percentage = (rides_with_zero_bids / total_rides) * 100 if total_rides > 0 else 0.0
    low_bid_percentage = (rides_with_low_bids / total_rides) * 100 if total_rides > 0 else 0.0
    avg_bids_per_ride = total_bids / total_rides if total_rides > 0 else 0.0
    
    return {
        "total_rides": total_rides,
        "rides_with_bids": rides_with_bids,
        "rides_with_zero_bids": rides_with_zero_bids,
        "zero_bid_percentage": zero_bid_percentage,
        "avg_bids_per_ride": avg_bids_per_ride,
        "low_bid_percentage": low_bid_percentage,
        "total_bids": total_bids
    }


def calculate_price_multiplier(stats: Dict[str, Any]) -> float:
    """
    Calculate price surge multiplier based on supply/demand.
    
    Args:
        stats: Supply/demand statistics
        
    Returns:
        Price multiplier (1.0 to MAX_MULTIPLIER)
    """
    multiplier = DEFAULT_MULTIPLIER
    
    zero_bid_pct = stats.get("zero_bid_percentage", 0.0) / 100.0
    low_bid_pct = stats.get("low_bid_percentage", 0.0) / 100.0
    
    # Increase multiplier if many rides have zero bids (high demand, low supply)
    if zero_bid_pct > ZERO_BID_THRESHOLD:
        # Calculate how much above threshold
        excess = zero_bid_pct - ZERO_BID_THRESHOLD
        multiplier_increase = (excess / ZERO_BID_THRESHOLD) * SURGE_INCREMENT * 5
        multiplier += multiplier_increase
        logger.info(
            f"Zero bid percentage ({zero_bid_pct*100:.1f}%) exceeds threshold "
            f"({ZERO_BID_THRESHOLD*100}%), suggesting price surge"
        )
    
    # Increase multiplier if many rides have low bids
    if low_bid_pct > LOW_BID_THRESHOLD:
        excess = low_bid_pct - LOW_BID_THRESHOLD
        multiplier_increase = (excess / LOW_BID_THRESHOLD) * SURGE_INCREMENT * 3
        multiplier += multiplier_increase
        logger.info(
            f"Low bid percentage ({low_bid_pct*100:.1f}%) exceeds threshold "
            f"({LOW_BID_THRESHOLD*100}%), suggesting price surge"
        )
    
    # Decrease multiplier if supply is good (many bids per ride)
    avg_bids = stats.get("avg_bids_per_ride", 0.0)
    if avg_bids > 3.0:  # Good supply
        multiplier_decrease = min(0.2, (avg_bids - 3.0) * 0.05)
        multiplier -= multiplier_decrease
        logger.info(f"Good supply (avg {avg_bids:.1f} bids/ride), reducing multiplier")
    
    # Clamp multiplier to valid range
    multiplier = max(MIN_MULTIPLIER, min(MAX_MULTIPLIER, multiplier))
    
    return round(multiplier, 2)


async def analyze_and_update_multiplier():
    """
    Analyze ride history and update global_multiplier in Redis.
    
    This function:
    1. Reads ride_history.jsonl
    2. Calculates supply vs demand
    3. Determines price surge multiplier
    4. Updates Redis key global_multiplier
    """
    logger.info("Starting supply/demand analysis...")
    
    try:
        # Read ride history (last 24 hours)
        rides = read_ride_history(HISTORY_LOG_PATH, hours=24)
        
        if not rides:
            logger.warning("No ride history found, keeping default multiplier")
            state.current_multiplier = DEFAULT_MULTIPLIER
            state.last_stats = {}
        else:
            # Calculate supply/demand metrics
            stats = calculate_supply_demand(rides)
            state.last_stats = stats
            
            # Calculate price multiplier
            new_multiplier = calculate_price_multiplier(stats)
            
            # Update Redis
            redis = get_redis()
            redis.set(GLOBAL_MULTIPLIER_KEY, str(new_multiplier))
            
            # Log change
            if new_multiplier != state.current_multiplier:
                logger.info(
                    f"Price multiplier updated: {state.current_multiplier} → {new_multiplier} "
                    f"(zero_bid: {stats['zero_bid_percentage']:.1f}%, "
                    f"avg_bids: {stats['avg_bids_per_ride']:.2f})"
                )
            else:
                logger.debug(
                    f"Price multiplier unchanged: {new_multiplier} "
                    f"(zero_bid: {stats['zero_bid_percentage']:.1f}%, "
                    f"avg_bids: {stats['avg_bids_per_ride']:.2f})"
                )
            
            state.current_multiplier = new_multiplier
        
        state.last_analysis = datetime.utcnow()
        
    except Exception as e:
        logger.error(f"Error in supply/demand analysis: {e}")


async def analysis_loop():
    """
    Background task that runs supply/demand analysis periodically.
    
    Runs every ANALYSIS_INTERVAL seconds.
    """
    logger.info("Supply/demand analysis loop started")
    
    # Run initial analysis
    await analyze_and_update_multiplier()
    
    while True:
        try:
            await asyncio.sleep(ANALYSIS_INTERVAL)
            await analyze_and_update_multiplier()
        except Exception as e:
            logger.error(f"Error in analysis loop: {e}")
            await asyncio.sleep(60)  # Wait 1 minute before retrying


async def no_bid_listener_loop():
    while True:
        try:
            await asyncio.sleep(3600)
        except Exception as e:
            logger.error(f"Error in no-bid listener loop: {e}")
            await asyncio.sleep(60)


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
    logger.info("Strategist agent starting up...")
    
    # Test Redis connection
    try:
        redis = get_redis()
        redis.ping()
        logger.info("Redis connection verified")
        
        # Initialize global_multiplier if not exists
        if not redis.exists(GLOBAL_MULTIPLIER_KEY):
            redis.set(GLOBAL_MULTIPLIER_KEY, str(DEFAULT_MULTIPLIER))
            logger.info(f"Initialized {GLOBAL_MULTIPLIER_KEY} to {DEFAULT_MULTIPLIER}")
        else:
            current = redis.get(GLOBAL_MULTIPLIER_KEY)
            state.current_multiplier = float(current) if current else DEFAULT_MULTIPLIER
            logger.info(f"Current {GLOBAL_MULTIPLIER_KEY}: {state.current_multiplier}")
            
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")
        raise
    
    # Start background tasks
    state.analysis_task = asyncio.create_task(analysis_loop())
    state.no_bid_listener_task = asyncio.create_task(no_bid_listener_loop())
    logger.info("Strategist agent online")
    
    yield
    
    # Shutdown
    logger.info("Strategist agent shutting down...")
    if state.analysis_task:
        state.analysis_task.cancel()
        try:
            await state.analysis_task
        except asyncio.CancelledError:
            pass
    
    if state.no_bid_listener_task:
        state.no_bid_listener_task.cancel()
        try:
            await state.no_bid_listener_task
        except asyncio.CancelledError:
            pass
    
    logger.info("Strategist agent offline")


app = FastAPI(
    title="Strategist Agent",
    description="Supply/demand analysis and pricing strategy service",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="strategist")
app.add_middleware(MetricsMiddleware, agent_name="strategist")


# ============================================================================
# API Endpoints
# ============================================================================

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
        
        # Get current multiplier
        multiplier = redis.get(GLOBAL_MULTIPLIER_KEY)
        current_multiplier = float(multiplier) if multiplier else DEFAULT_MULTIPLIER
    except Exception:
        redis_status = "disconnected"
        current_multiplier = state.current_multiplier
    
    return {
        "status": "healthy",
        "service": "strategist",
        "redis": redis_status,
        "current_multiplier": current_multiplier,
        "last_analysis": state.last_analysis.isoformat() if state.last_analysis else None,
        "last_stats": state.last_stats
    }


@app.get("/multiplier")
async def get_multiplier() -> Dict[str, Any]:
    """
    Get current price multiplier.
    
    Returns:
        Current multiplier and statistics
    """
    try:
        redis = get_redis()
        multiplier = redis.get(GLOBAL_MULTIPLIER_KEY)
        current_multiplier = float(multiplier) if multiplier else DEFAULT_MULTIPLIER
    except Exception:
        current_multiplier = state.current_multiplier
    
    return {
        "multiplier": current_multiplier,
        "last_analysis": state.last_analysis.isoformat() if state.last_analysis else None,
        "statistics": state.last_stats
    }


@app.post("/analyze")
async def trigger_analysis() -> Dict[str, Any]:
    """
    Manually trigger supply/demand analysis.
    
    Returns:
        Analysis results
    """
    await analyze_and_update_multiplier()
    
    return {
        "status": "completed",
        "multiplier": state.current_multiplier,
        "statistics": state.last_stats,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Strategist Agent",
        "status": "online",
        "version": "1.0.0",
        "description": "Supply/demand analysis and pricing strategy"
    }

