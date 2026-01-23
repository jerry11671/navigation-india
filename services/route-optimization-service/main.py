"""
Route Optimization Service API
Navigate India - Production Implementation
"""

import asyncio
from typing import Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import aioredis
from indian_route_optimizer import IndianRouteOptimizer, OptimizedRoute
from dataclasses import asdict

app = FastAPI(
    title="Route Optimization Service",
    description="Advanced route optimization for Indian roads",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

optimizer = IndianRouteOptimizer()
redis: Optional[aioredis.Redis] = None


@app.on_event("startup")
async def startup():
    global redis
    redis = await aioredis.create_redis_pool("redis://redis:6379/4")
    print("✅ Route Optimization Service ready")


@app.on_event("shutdown")
async def shutdown():
    if redis:
        redis.close()
        await redis.wait_closed()


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "route-optimization"}


@app.get("/route/optimize")
async def optimize_route(
    origin_lat: float = Query(..., ge=-90, le=90),
    origin_lon: float = Query(..., ge=-180, le=180),
    dest_lat: float = Query(..., ge=-90, le=90),
    dest_lon: float = Query(..., ge=-180, le=180),
    vehicle_type: str = "car",
    avoid_tolls: bool = False,
    prefer_highways: bool = False
):
    """Get optimized route with Indian traffic considerations"""
    try:
        route = await optimizer.optimize_route(
            origin_lat, origin_lon, dest_lat, dest_lon,
            vehicle_type, avoid_tolls, prefer_highways, redis
        )
        return {"success": True, "route": asdict(route)}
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
        routes = await optimizer.find_alternate_routes(
            origin_lat, origin_lon, dest_lat, dest_lon, count
        )
        return {
            "success": True,
            "routes": [asdict(r) for r in routes],
            "count": len(routes)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8097)
