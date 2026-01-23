"""
Next-Gen Route Optimization Service API
Deep Reinforcement Learning (PPO) for Indian Roads
FastAPI Service Integration
"""

from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from deep_rl_optimizer import DeepRLRouteOptimizer
from dataclasses import asdict

app = FastAPI(
    title="Next-Gen Route Optimization Service",
    description="Deep RL route optimization for Indian roads",
    version="4.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

optimizer: Optional[DeepRLRouteOptimizer] = None


@app.on_event("startup")
async def startup():
    global optimizer
    optimizer = DeepRLRouteOptimizer()
    await optimizer.connect(redis_url="redis://redis:6379/4")
    print("✅ Next-Gen Route Optimization Service ready (Deep RL - PPO)")


@app.on_event("shutdown")
async def shutdown():
    if optimizer:
        await optimizer.close()


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "next-gen-route-optimization",
        "version": "4.0.0",
        "algorithm": "Deep Reinforcement Learning (PPO)",
        "optimizations": "Indian roads, traffic, weather, monsoon, tolls"
    }


@app.get("/route/optimize")
async def optimize_route(
    origin_lat: float = Query(..., ge=-90, le=90),
    origin_lon: float = Query(..., ge=-180, le=180),
    dest_lat: float = Query(..., ge=-90, le=90),
    dest_lon: float = Query(..., ge=-180, le=180),
    vehicle_type: str = "car",
    prefer_highways: float = Query(0.5, ge=0, le=1),
    avoid_tolls: float = Query(0.3, ge=0, le=1),
    comfort_priority: float = Query(0.6, ge=0, le=1),
    speed_priority: float = Query(0.7, ge=0, le=1)
):
    """
    Get optimized route using Deep RL
    
    The RL agent learns optimal strategies considering:
    - Indian traffic patterns
    - Monsoon and weather
    - Road quality
    - Toll costs
    - Driver preferences
    """
    try:
        driver_preferences = {
            'prefer_highways': prefer_highways,
            'avoid_tolls': avoid_tolls,
            'comfort_priority': comfort_priority,
            'speed_priority': speed_priority
        }
        
        route = await optimizer.optimize_route(
            origin_lat, origin_lon, dest_lat, dest_lon,
            driver_preferences, vehicle_type
        )
        
        return {
            "success": True,
            "route": {
                "origin": {"lat": origin_lat, "lon": origin_lon},
                "destination": {"lat": dest_lat, "lon": dest_lon},
                "segments": route.segments,
                "summary": {
                    "total_distance_km": round(route.total_distance, 2),
                    "estimated_time_min": round(route.estimated_time, 1),
                    "estimated_time_with_traffic_min": round(route.estimated_time_with_traffic, 1),
                    "traffic_delay_min": round(route.estimated_time_with_traffic - route.estimated_time, 1),
                    "fuel_consumption_liters": round(route.fuel_consumption, 2),
                    "toll_cost_inr": round(route.toll_cost, 2),
                    "comfort_score": round(route.comfort_score, 2),
                    "safety_score": round(route.safety_score, 2)
                },
                "warnings": route.warnings,
                "recommendations": route.recommendations
            },
            "model": "Deep RL (PPO) v4.0",
            "optimized_for": "Indian road conditions"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/route/alternatives")
async def get_alternative_routes(
    origin_lat: float = Query(..., ge=-90, le=90),
    origin_lon: float = Query(..., ge=-180, le=180),
    dest_lat: float = Query(..., ge=-90, le=90),
    dest_lon: float = Query(..., ge=-180, le=180),
    count: int = Query(3, ge=1, le=5)
):
    """Get multiple alternative routes"""
    try:
        # Generate alternatives with different preferences
        preference_sets = [
            {'prefer_highways': 0.8, 'avoid_tolls': 0.2, 'comfort_priority': 0.5, 'speed_priority': 0.9},  # Fastest
            {'prefer_highways': 0.5, 'avoid_tolls': 0.8, 'comfort_priority': 0.7, 'speed_priority': 0.5},  # Cheapest
            {'prefer_highways': 0.6, 'avoid_tolls': 0.5, 'comfort_priority': 0.9, 'speed_priority': 0.6},  # Most comfortable
        ]
        
        routes = []
        for i, prefs in enumerate(preference_sets[:count]):
            route = await optimizer.optimize_route(
                origin_lat, origin_lon, dest_lat, dest_lon,
                prefs, "car"
            )
            
            route_type = ["Fastest", "Cheapest", "Most Comfortable"][i]
            routes.append({
                "type": route_type,
                "distance_km": round(route.total_distance, 2),
                "time_min": round(route.estimated_time_with_traffic, 1),
                "toll_cost": round(route.toll_cost, 2),
                "comfort_score": round(route.comfort_score, 2),
                "segments": len(route.segments)
            })
        
        return {
            "success": True,
            "routes": routes,
            "count": len(routes),
            "recommendation": "Choose based on your priority: speed, cost, or comfort"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/route/eta")
async def get_eta(
    origin_lat: float = Query(..., ge=-90, le=90),
    origin_lon: float = Query(..., ge=-180, le=180),
    dest_lat: float = Query(..., ge=-90, le=90),
    dest_lon: float = Query(..., ge=-180, le=180)
):
    """Get quick ETA without full route optimization"""
    try:
        # Quick estimation using simplified RL
        route = await optimizer.optimize_route(
            origin_lat, origin_lon, dest_lat, dest_lon,
            {'prefer_highways': 0.5, 'avoid_tolls': 0.3, 'comfort_priority': 0.6, 'speed_priority': 0.7},
            "car"
        )
        
        return {
            "success": True,
            "eta": {
                "distance_km": round(route.total_distance, 2),
                "time_without_traffic_min": round(route.estimated_time, 1),
                "time_with_traffic_min": round(route.estimated_time_with_traffic, 1),
                "confidence": "high"
            }
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8097)
