"""
AI Demand Prediction Service - Production Grade
Navigate India

Advanced ensemble ML system with 20+ features for maximum accuracy.
Real-time predictions with <50ms latency.
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import asdict

from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import aioredis
import asyncpg
from demand_predictor import StateOfTheArtDemandPredictor, DemandPrediction
import httpx

app = FastAPI(
    title="AI Demand Prediction Service",
    description="Advanced ML-powered demand forecasting and surge optimization",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# GLOBALS
# ============================================================================

predictor = StateOfTheArtDemandPredictor()
redis: Optional[aioredis.Redis] = None
db_pool: Optional[asyncpg.Pool] = None


# ============================================================================
# STARTUP/SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup():
    """Initialize service"""
    global redis, db_pool
    
    print("🚀 Starting AI Demand Prediction Service...")
    
    # Connect to Redis
    redis = await aioredis.create_redis_pool("redis://redis:6379/3")
    print("✅ Connected to Redis")
    
    # Connect to PostgreSQL
    db_pool = await asyncpg.create_pool(
        "postgresql://navigate:password@postgres:5432/navigate_demand",
        min_size=10,
        max_size=50
    )
    print("✅ Connected to PostgreSQL")
    
    # Load/train ML models
    await predictor.load_or_train(redis, db_pool)
    print("✅ ML models ready")
    
    # Start background tasks
    asyncio.create_task(continuous_prediction_loop())
    print("✅ Background prediction loop started")
    
    print("🎉 AI Demand Prediction Service ready!")


@app.on_event("shutdown")
async def shutdown():
    """Cleanup on shutdown"""
    if redis:
        redis.close()
        await redis.wait_closed()
    if db_pool:
        await db_pool.close()
    print("👋 AI Demand Prediction Service stopped")


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "ai-demand-prediction",
        "model_trained": predictor.trained,
        "model_version": predictor.model_version,
        "timestamp": datetime.now().isoformat()
    }


@app.get("/predict/location")
async def predict_location_demand(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    timestamp: Optional[str] = None
):
    """
    Predict demand for specific location.
    
    Returns comprehensive prediction with surge multiplier and recommendations.
    """
    try:
        ts = datetime.fromisoformat(timestamp) if timestamp else None
        prediction = await predictor.predict_demand(lat, lon, ts, redis)
        
        # Notify other services
        await notify_surge_update(prediction)
        
        return {
            "success": True,
            "prediction": asdict(prediction),
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/predict/city/{city}")
async def predict_city_demand(city: str, background_tasks: BackgroundTasks):
    """
    Generate demand heatmap for entire city.
    
    Returns grid of predictions across city.
    """
    try:
        predictions = await predictor.predict_city_heatmap(city)
        
        # Update heatmap in background
        background_tasks.add_task(update_city_heatmap, city, predictions)
        
        return {
            "success": True,
            "city": city,
            "predictions": [asdict(p) for p in predictions],
            "grid_size": len(predictions),
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/hotzones/{city}")
async def get_hot_zones(city: str, min_surge: float = 1.5):
    """
    Get current hot zones (high demand areas) in city.
    
    Returns top zones sorted by demand.
    """
    try:
        predictions = await predictor.predict_city_heatmap(city)
        
        # Filter high demand zones
        hot_zones = [p for p in predictions if p.surge_multiplier >= min_surge]
        hot_zones.sort(key=lambda x: x.predicted_rides_per_hour, reverse=True)
        
        return {
            "success": True,
            "city": city,
            "hot_zones": [asdict(p) for p in hot_zones[:20]],  # Top 20
            "total_zones": len(hot_zones),
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/recommendations/driver/{driver_id}")
async def get_driver_recommendations(driver_id: str):
    """
    Get personalized demand-based recommendations for driver.
    
    Suggests best zones based on current location and demand.
    """
    try:
        # Get driver location
        driver_location = await get_driver_location(driver_id)
        if not driver_location:
            raise HTTPException(status_code=404, detail="Driver not found")
        
        # Get nearby predictions
        city = driver_location.get("city", "bangalore")
        predictions = await predictor.predict_city_heatmap(city)
        
        # Find nearest high-demand zones
        driver_lat, driver_lon = driver_location["lat"], driver_location["lon"]
        recommendations = []
        
        for pred in predictions:
            if pred.demand_level in ["high", "very_high", "extreme"]:
                distance = calculate_distance(
                    driver_lat, driver_lon,
                    pred.lat, pred.lon
                )
                if distance <= 5.0:  # Within 5km
                    recommendations.append({
                        "zone": asdict(pred),
                        "distance_km": round(distance, 2),
                        "estimated_time_min": round(distance * 3, 0),  # Approx 3 min/km in traffic
                        "potential_earnings": round(pred.predicted_rides_per_hour * pred.surge_multiplier * 150, 2)
                    })
        
        recommendations.sort(key=lambda x: x["potential_earnings"], reverse=True)
        
        return {
            "success": True,
            "driver_id": driver_id,
            "current_location": driver_location,
            "recommendations": recommendations[:5],  # Top 5
            "generated_at": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/surge/update")
async def manual_surge_update(data: dict):
    """
    Manually trigger surge update for specific area.
    
    Used for emergency surge adjustments.
    """
    try:
        lat = data.get("lat")
        lon = data.get("lon")
        multiplier = data.get("multiplier", 1.5)
        
        if not lat or not lon:
            raise HTTPException(status_code=400, detail="Missing lat/lon")
        
        # Update surge in system
        await update_surge_pricing(lat, lon, multiplier)
        
        return {
            "success": True,
            "message": f"Surge updated to {multiplier}x for area ({lat}, {lon})",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# BACKGROUND TASKS
# ============================================================================

async def continuous_prediction_loop():
    """
    Continuous background loop generating predictions.
    
    Updates predictions every 5 minutes for all cities.
    """
    while True:
        try:
            cities = ["bangalore", "mumbai", "delhi", "hyderabad", "chennai"]
            
            for city in cities:
                predictions = await predictor.predict_city_heatmap(city)
                await update_city_heatmap(city, predictions)
                
                # Update surge pricing
                for pred in predictions:
                    if pred.surge_multiplier > 1.0:
                        await update_surge_pricing(pred.lat, pred.lon, pred.surge_multiplier)
            
            # Wait 5 minutes
            await asyncio.sleep(300)
        except Exception as e:
            print(f"Error in prediction loop: {e}")
            await asyncio.sleep(60)


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

async def get_driver_location(driver_id: str) -> Optional[Dict]:
    """Get current driver location from location service"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"http://location-service:8091/location/driver/{driver_id}",
                timeout=2.0
            )
            if response.status_code == 200:
                return response.json()
    except:
        pass
    return None


async def notify_surge_update(prediction: DemandPrediction):
    """Notify pricing service of surge changes"""
    if prediction.surge_multiplier <= 1.0:
        return
    
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                "http://negotiator-engine:8006/pricing/surge/update",
                json={
                    "lat": prediction.lat,
                    "lon": prediction.lon,
                    "surge_multiplier": prediction.surge_multiplier,
                    "demand_level": prediction.demand_level,
                    "timestamp": prediction.timestamp
                },
                timeout=2.0
            )
    except:
        pass


async def update_city_heatmap(city: str, predictions: List[DemandPrediction]):
    """Update city heatmap in Redis"""
    if not redis:
        return
    
    cache_key = f"heatmap:{city}:{datetime.now().strftime('%Y%m%d%H%M')}"
    data = [asdict(p) for p in predictions]
    await redis.setex(cache_key, 600, json.dumps(data))  # 10 min cache


async def update_surge_pricing(lat: float, lon: float, multiplier: float):
    """Update surge pricing in negotiator service"""
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                "http://negotiator-engine:8006/surge/set",
                json={"lat": lat, "lon": lon, "multiplier": multiplier},
                timeout=2.0
            )
    except:
        pass


def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate Haversine distance in km"""
    import math
    
    R = 6371.0
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (
        math.sin(delta_lat / 2) ** 2 +
        math.cos(lat1_rad) * math.cos(lat2_rad) *
        math.sin(delta_lon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8096)
