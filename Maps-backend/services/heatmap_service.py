"""
Heatmap Generation Service - Demand & Traffic Visualization.

Generates real-time heatmaps from aggregated data for:
- Ride demand by location
- Driver availability density
- Traffic congestion patterns
- Historical hotspot analysis

Optimized for 1.5M+ users with Redis-backed aggregation.
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import redis.asyncio as redis
import json
import asyncio
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import math
import os
from collections import defaultdict
import hashlib

app = FastAPI(title="Navigate Heatmap Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
redis_client: Optional[redis.Redis] = None


@app.on_event("startup")
async def startup():
    global redis_client
    redis_client = await redis.from_url(REDIS_URL)


@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()


def geohash(lat: float, lon: float, precision: int = 6) -> str:
    """Generate geohash for location bucketing."""
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    
    base32 = "0123456789bcdefghjkmnpqrstuvwxyz"
    hash_str = ""
    bits = 0
    bit = 0
    
    while len(hash_str) < precision:
        if bits % 2 == 0:
            mid = (lon_range[0] + lon_range[1]) / 2
            if lon > mid:
                bit |= (1 << (4 - (bits % 5)))
                lon_range[0] = mid
            else:
                lon_range[1] = mid
        else:
            mid = (lat_range[0] + lat_range[1]) / 2
            if lat > mid:
                bit |= (1 << (4 - (bits % 5)))
                lat_range[0] = mid
            else:
                lat_range[1] = mid
        
        bits += 1
        
        if bits % 5 == 0:
            hash_str += base32[bit]
            bit = 0
    
    return hash_str


@app.post("/heatmap/record-demand")
async def record_demand(data: dict):
    """
    Record ride demand for heatmap generation.
    
    Payload: {"lat": 28.6139, "lon": 77.2090, "timestamp": "..."}
    """
    lat = data.get("lat")
    lon = data.get("lon")
    
    if lat is None or lon is None:
        raise HTTPException(status_code=400, detail="lat and lon required")
    
    hash_key = geohash(lat, lon, precision=6)
    
    hour_key = datetime.utcnow().strftime("%Y-%m-%d-%H")
    
    await redis_client.zincrby(f"demand:hour:{hour_key}", 1, hash_key)
    
    await redis_client.zincrby("demand:total", 1, hash_key)
    
    await redis_client.expire(f"demand:hour:{hour_key}", 86400)
    
    return {"status": "recorded", "geohash": hash_key}


@app.post("/heatmap/record-traffic")
async def record_traffic(data: dict):
    """
    Record traffic data from driver GPS traces.
    
    Payload: {"lat": 28.6139, "lon": 77.2090, "speed": 15, "timestamp": "..."}
    """
    lat = data.get("lat")
    lon = data.get("lon")
    speed = data.get("speed", 0)
    
    if lat is None or lon is None:
        raise HTTPException(status_code=400, detail="lat and lon required")
    
    hash_key = geohash(lat, lon, precision=7)
    
    congestion_score = max(0, 60 - speed) / 60.0 * 100
    
    await redis_client.zadd(
        f"traffic:current",
        {hash_key: congestion_score},
        nx=False
    )
    
    await redis_client.expire("traffic:current", 600)
    
    return {"status": "recorded", "congestion_score": congestion_score}


@app.get("/heatmap/demand")
async def get_demand_heatmap(
    bounds: str = Query(..., description="Format: min_lat,min_lon,max_lat,max_lon"),
    time_window: str = Query("current", description="current, 1h, 24h, 7d")
):
    """
    Get demand heatmap for specified bounds.
    
    Returns GeoJSON with intensity values for visualization.
    """
    try:
        min_lat, min_lon, max_lat, max_lon = map(float, bounds.split(","))
    except:
        raise HTTPException(status_code=400, detail="Invalid bounds format")
    
    if time_window == "current":
        hour_key = datetime.utcnow().strftime("%Y-%m-%d-%H")
        data = await redis_client.zrange(f"demand:hour:{hour_key}", 0, -1, withscores=True)
    else:
        data = await redis_client.zrange("demand:total", 0, -1, withscores=True)
    
    features = []
    for geohash_key, count in data:
        if isinstance(geohash_key, bytes):
            geohash_key = geohash_key.decode()
        
        lat, lon = decode_geohash(geohash_key)
        
        if min_lat <= lat <= max_lat and min_lon <= lon <= max_lon:
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [lon, lat]
                },
                "properties": {
                    "intensity": float(count),
                    "geohash": geohash_key
                }
            })
    
    return {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "time_window": time_window,
            "bounds": bounds,
            "point_count": len(features)
        }
    }


@app.get("/heatmap/traffic")
async def get_traffic_heatmap(
    bounds: str = Query(..., description="Format: min_lat,min_lon,max_lat,max_lon")
):
    """
    Get real-time traffic congestion heatmap.
    
    Returns GeoJSON with congestion scores (0-100).
    """
    try:
        min_lat, min_lon, max_lat, max_lon = map(float, bounds.split(","))
    except:
        raise HTTPException(status_code=400, detail="Invalid bounds format")
    
    data = await redis_client.zrange("traffic:current", 0, -1, withscores=True)
    
    features = []
    for geohash_key, congestion_score in data:
        if isinstance(geohash_key, bytes):
            geohash_key = geohash_key.decode()
        
        lat, lon = decode_geohash(geohash_key)
        
        if min_lat <= lat <= max_lat and min_lon <= lon <= max_lon:
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [lon, lat]
                },
                "properties": {
                    "congestion": float(congestion_score),
                    "level": get_congestion_level(congestion_score)
                }
            })
    
    return {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "bounds": bounds,
            "point_count": len(features)
        }
    }


@app.get("/heatmap/drivers")
async def get_driver_density(
    bounds: str = Query(..., description="Format: min_lat,min_lon,max_lat,max_lon")
):
    """Get driver availability heatmap."""
    try:
        min_lat, min_lon, max_lat, max_lon = map(float, bounds.split(","))
    except:
        raise HTTPException(status_code=400, detail="Invalid bounds format")
    
    center_lat = (min_lat + max_lat) / 2
    center_lon = (min_lon + max_lon) / 2
    
    radius_km = haversine_distance(min_lat, min_lon, max_lat, max_lon) / 2
    
    drivers = await redis_client.georadius(
        "drivers:geo",
        center_lon, center_lat,
        radius_km,
        unit="km",
        withcoord=True
    )
    
    density_map = defaultdict(int)
    for driver_id, coords in drivers:
        lon, lat = coords
        hash_key = geohash(lat, lon, precision=6)
        density_map[hash_key] += 1
    
    features = []
    for hash_key, count in density_map.items():
        lat, lon = decode_geohash(hash_key)
        features.append({
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [lon, lat]
            },
            "properties": {
                "driver_count": count
            }
        })
    
    return {
        "type": "FeatureCollection",
        "features": features,
        "metadata": {
            "total_drivers": len(drivers),
            "clusters": len(features)
        }
    }


def decode_geohash(hash_str: str) -> tuple:
    """Decode geohash to lat/lon."""
    lat_range = [-90.0, 90.0]
    lon_range = [-180.0, 180.0]
    
    base32 = "0123456789bcdefghjkmnpqrstuvwxyz"
    
    for char in hash_str:
        idx = base32.index(char)
        for i in range(4, -1, -1):
            bit = (idx >> i) & 1
            if len(lat_range) == len(lon_range):
                if bit:
                    lon_range[0] = (lon_range[0] + lon_range[1]) / 2
                else:
                    lon_range[1] = (lon_range[0] + lon_range[1]) / 2
            else:
                if bit:
                    lat_range[0] = (lat_range[0] + lat_range[1]) / 2
                else:
                    lat_range[1] = (lat_range[0] + lat_range[1]) / 2
    
    return (
        (lat_range[0] + lat_range[1]) / 2,
        (lon_range[0] + lon_range[1]) / 2
    )


def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance in km."""
    R = 6371.0
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) *
         math.sin(delta_lon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


def get_congestion_level(score: float) -> str:
    """Convert congestion score to level."""
    if score < 20:
        return "free"
    elif score < 40:
        return "light"
    elif score < 60:
        return "moderate"
    elif score < 80:
        return "heavy"
    else:
        return "severe"


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8092, workers=4)
