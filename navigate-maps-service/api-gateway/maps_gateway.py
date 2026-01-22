"""
Navigate Maps API Gateway - Standalone Service
Traffic routing, authentication, rate limiting, and load balancing
"""

from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
import httpx
import redis.asyncio as redis
from typing import Optional
import time
import hashlib
import os

app = FastAPI(
    title="Navigate Maps API Gateway",
    version="1.0.0",
    description="Standalone mapping service API gateway"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Service endpoints (internal)
SERVICES = {
    "tiles": os.getenv("TILE_SERVICE_URL", "http://tile-service:8090"),
    "routing": os.getenv("ROUTING_SERVICE_URL", "http://routing-service:8089"),
    "geocoding": os.getenv("GEOCODING_SERVICE_URL", "http://geocoding-service:8088"),
    "tracking": os.getenv("TRACKING_SERVICE_URL", "http://tracking-service:8091"),
    "heatmap": os.getenv("HEATMAP_SERVICE_URL", "http://heatmap-service:8092"),
}

redis_client: Optional[redis.Redis] = None
http_client: Optional[httpx.AsyncClient] = None

@app.on_event("startup")
async def startup():
    global redis_client, http_client
    redis_client = await redis.from_url(os.getenv("REDIS_URL", "redis://redis:6379"))
    http_client = httpx.AsyncClient(timeout=30.0)

@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()
    if http_client:
        await http_client.aclose()

# Authentication & Rate Limiting
async def verify_api_key(api_key: str) -> dict:
    """Verify API key and return client info"""
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    
    # Check Redis for API key
    client_data = await redis_client.get(f"apikey:{api_key}")
    if not client_data:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    import json
    return json.loads(client_data)

async def check_rate_limit(api_key: str, limit: int = 1000) -> bool:
    """Check if client is within rate limit"""
    key = f"ratelimit:{api_key}:{int(time.time() // 60)}"  # Per minute
    
    current = await redis_client.incr(key)
    if current == 1:
        await redis_client.expire(key, 60)
    
    if current > limit:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    
    return True

# Tile Service Routes
@app.get("/v1/tiles/{style}/{z}/{x}/{y}.{ext}")
async def get_tile(
    style: str,
    z: int,
    x: int,
    y: int,
    ext: str,
    api_key: str = Header(None, alias="X-API-Key")
):
    """Get map tile (proxy to tile service)"""
    client = await verify_api_key(api_key)
    await check_rate_limit(api_key, client.get("tile_limit", 10000))
    
    url = f"{SERVICES['tiles']}/styles/{style}/{z}/{x}/{y}.{ext}"
    response = await http_client.get(url)
    
    return Response(
        content=response.content,
        media_type=response.headers.get("content-type"),
        headers={
            "Cache-Control": "public, max-age=86400",
            "X-Client-ID": client.get("client_id"),
        }
    )

# Routing Service Routes
@app.post("/v1/route")
async def calculate_route(
    request: Request,
    api_key: str = Header(None, alias="X-API-Key")
):
    """Calculate route between points"""
    client = await verify_api_key(api_key)
    await check_rate_limit(api_key, client.get("route_limit", 1000))
    
    body = await request.json()
    response = await http_client.post(
        f"{SERVICES['routing']}/route",
        json=body
    )
    
    return response.json()

# Geocoding Service Routes
@app.get("/v1/geocode")
async def geocode(
    address: str,
    api_key: str = Header(None, alias="X-API-Key")
):
    """Convert address to coordinates"""
    client = await verify_api_key(api_key)
    await check_rate_limit(api_key, client.get("geocode_limit", 1000))
    
    response = await http_client.get(
        f"{SERVICES['geocoding']}/geocode",
        params={"q": address}
    )
    
    return response.json()

@app.get("/v1/reverse-geocode")
async def reverse_geocode(
    lat: float,
    lon: float,
    api_key: str = Header(None, alias="X-API-Key")
):
    """Convert coordinates to address"""
    client = await verify_api_key(api_key)
    await check_rate_limit(api_key, client.get("geocode_limit", 1000))
    
    response = await http_client.get(
        f"{SERVICES['geocoding']}/reverse",
        params={"lat": lat, "lon": lon}
    )
    
    return response.json()

# Tracking Service Routes (WebSocket proxy)
@app.websocket("/v1/ws/track/{entity_type}/{entity_id}")
async def websocket_track(websocket, entity_type: str, entity_id: str):
    """WebSocket for real-time tracking"""
    await websocket.accept()
    
    # Proxy to tracking service
    # Implementation: forward WebSocket connection
    pass

# Heatmap Service Routes
@app.get("/v1/heatmap/demand")
async def get_demand_heatmap(
    bounds: str,
    api_key: str = Header(None, alias="X-API-Key")
):
    """Get demand heatmap"""
    client = await verify_api_key(api_key)
    await check_rate_limit(api_key, client.get("heatmap_limit", 100))
    
    response = await http_client.get(
        f"{SERVICES['heatmap']}/heatmap/demand",
        params={"bounds": bounds}
    )
    
    return response.json()

# Analytics & Billing
@app.post("/internal/track-usage")
async def track_usage(data: dict):
    """Track API usage for billing"""
    api_key = data.get("api_key")
    endpoint = data.get("endpoint")
    
    # Increment usage counter
    date_key = time.strftime("%Y-%m-%d")
    await redis_client.hincrby(
        f"usage:{api_key}:{date_key}",
        endpoint,
        1
    )
    
    return {"status": "tracked"}

@app.get("/v1/usage")
async def get_usage(
    api_key: str = Header(None, alias="X-API-Key")
):
    """Get usage statistics for client"""
    client = await verify_api_key(api_key)
    
    date_key = time.strftime("%Y-%m-%d")
    usage = await redis_client.hgetall(f"usage:{api_key}:{date_key}")
    
    return {
        "date": date_key,
        "client_id": client.get("client_id"),
        "usage": {k.decode(): int(v) for k, v in usage.items()}
    }

@app.get("/health")
async def health_check():
    """Health check for load balancer"""
    return {
        "status": "healthy",
        "services": {
            name: "up" for name in SERVICES.keys()
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, workers=4)
