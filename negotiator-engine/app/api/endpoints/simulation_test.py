"""
Simulation Test Endpoint - View Simulated Data

DEV/STAGING ONLY - Shows simulated market data for testing.
"""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, HTTPException

from app.brain.data_simulator import get_simulated_market_context, is_simulation_enabled


router = APIRouter()


@router.get("/test-simulation/{geohash}")
async def test_simulation(geohash: str) -> Dict[str, Any]:
    """
    Test simulation endpoint - shows simulated market data.
    
    DEV/STAGING ONLY - Returns 403 in production.
    
    Args:
        geohash: Geographic hash to simulate
        
    Returns:
        Simulated market context
    """
    if not is_simulation_enabled():
        raise HTTPException(
            status_code=403,
            detail="Simulation disabled in production"
        )
    
    context = get_simulated_market_context(geohash)
    
    return {
        "simulation_enabled": True,
        "geohash": context.geohash,
        "timestamp": context.timestamp,
        "weather": {
            "rain_intensity": context.weather.rain_intensity,
            "flood_risk": context.weather.flood_risk,
            "temperature_celsius": context.weather.temperature_celsius,
            "visibility_km": context.weather.visibility_km,
            "wind_speed_kmh": context.weather.wind_speed_kmh,
            "is_extreme": context.weather.is_extreme,
            "weather_multiplier": context.weather.get_weather_multiplier(),
        },
        "event": {
            "event_type": context.event.event_type.value,
            "demand_multiplier": context.event.demand_multiplier,
            "event_capacity": context.event.event_capacity,
            "end_time_minutes": context.event.end_time_minutes,
            "is_ending_soon": context.event.is_ending_soon,
        },
        "traffic": {
            "friction_score": context.traffic.friction_score,
            "road_condition": context.traffic.road_condition.value,
            "congestion_trend": context.traffic.congestion_trend.value,
            "average_speed_kmh": context.traffic.average_speed_kmh,
            "incident_count": context.traffic.incident_count,
            "traffic_multiplier": context.traffic.get_traffic_multiplier(),
        },
        "supply_demand": {
            "active_requests": context.supply_demand.active_requests,
            "available_drivers": context.supply_demand.available_drivers,
            "demand_supply_ratio": context.supply_demand.demand_supply_ratio,
            "acceptance_rate": context.supply_demand.acceptance_rate,
            "average_wait_time_min": context.supply_demand.average_wait_time_min,
            "surge_multiplier": context.supply_demand.get_surge_multiplier(),
        },
        "competitor": {
            "competitor_surge": context.competitor.competitor_surge,
            "price_delta_percent": context.competitor.price_delta_percent,
            "availability_ratio": context.competitor.availability_ratio,
        },
        "zone_info": {
            "zone_type": context.zone_type,
            "is_airport_zone": context.is_airport_zone,
            "is_commercial_zone": context.is_commercial_zone,
            "is_residential_zone": context.is_residential_zone,
        },
    }


@router.get("/simulation-status")
async def simulation_status() -> Dict[str, Any]:
    """
    Check if simulation is enabled.
    
    Returns:
        Simulation status
    """
    import os
    
    return {
        "simulation_enabled": is_simulation_enabled(),
        "environment": os.getenv("ENV", "dev"),
        "message": "Simulation active - using mock data" if is_simulation_enabled() else "Production mode - using real APIs",
    }
