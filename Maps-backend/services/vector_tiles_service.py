"""
Vector Tile Service - High-performance tile serving for 1.5M+ concurrent users.

Serves Mapbox Vector Tiles (MVT) from self-hosted data with aggressive caching.
Uses Redis for hot tiles and supports CDN integration.
"""

from fastapi import FastAPI, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
import redis.asyncio as redis
import asyncio
import httpx
import hashlib
from typing import Optional
import os
import gzip

app = FastAPI(title="Navigate Vector Tile Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379")
TILE_SERVER_URL = os.getenv("TILE_SERVER_URL", "http://tileserver-gl:8080")
CACHE_TTL = 86400 * 30

redis_client: Optional[redis.Redis] = None
http_client: Optional[httpx.AsyncClient] = None


@app.on_event("startup")
async def startup():
    global redis_client, http_client
    redis_client = await redis.from_url(REDIS_URL, decode_responses=False)
    http_client = httpx.AsyncClient(
        timeout=30.0,
        limits=httpx.Limits(max_connections=2000, max_keepalive_connections=500)
    )


@app.on_event("shutdown")
async def shutdown():
    if redis_client:
        await redis_client.close()
    if http_client:
        await http_client.aclose()


def get_cache_key(style: str, z: int, x: int, y: int) -> str:
    """Generate cache key for tile."""
    return f"tile:{style}:{z}:{x}:{y}"


@app.get("/styles/{style}/{z}/{x}/{y}.pbf")
async def get_vector_tile(style: str, z: int, x: int, y: int):
    """
    Serve vector tile with multi-layer caching.
    
    Performance optimizations:
    - Redis hot cache (most accessed tiles)
    - Gzip compression
    - CDN-ready headers
    - Connection pooling
    """
    cache_key = get_cache_key(style, z, x, y)
    
    try:
        cached = await redis_client.get(cache_key)
        if cached:
            return Response(
                content=cached,
                media_type="application/x-protobuf",
                headers={
                    "Content-Encoding": "gzip",
                    "Cache-Control": f"public, max-age={CACHE_TTL}",
                    "Access-Control-Allow-Origin": "*",
                    "X-Cache": "HIT"
                }
            )
        
        tile_url = f"{TILE_SERVER_URL}/styles/{style}/{z}/{x}/{y}.pbf"
        response = await http_client.get(tile_url)
        
        if response.status_code != 200:
            raise HTTPException(status_code=response.status_code, detail="Tile not found")
        
        tile_data = response.content
        
        compressed = gzip.compress(tile_data, compresslevel=6)
        
        asyncio.create_task(redis_client.setex(cache_key, CACHE_TTL, compressed))
        
        return Response(
            content=compressed,
            media_type="application/x-protobuf",
            headers={
                "Content-Encoding": "gzip",
                "Cache-Control": f"public, max-age={CACHE_TTL}",
                "Access-Control-Allow-Origin": "*",
                "X-Cache": "MISS"
            }
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Tile generation failed: {str(e)}")


@app.get("/styles/{style}.json")
async def get_style_json(style: str):
    """Serve style JSON for client configuration."""
    cache_key = f"style:{style}"
    
    cached = await redis_client.get(cache_key)
    if cached:
        return Response(
            content=cached,
            media_type="application/json",
            headers={"Cache-Control": "public, max-age=3600"}
        )
    
    try:
        response = await http_client.get(f"{TILE_SERVER_URL}/styles/{style}.json")
        style_json = response.content
        
        await redis_client.setex(cache_key, 3600, style_json)
        
        return Response(
            content=style_json,
            media_type="application/json",
            headers={"Cache-Control": "public, max-age=3600"}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """Health check for load balancer."""
    try:
        await redis_client.ping()
        return {"status": "healthy", "cache": "connected"}
    except:
        return {"status": "degraded", "cache": "disconnected"}


@app.get("/stats")
async def get_stats():
    """Cache statistics for monitoring."""
    try:
        info = await redis_client.info("stats")
        return {
            "total_commands": info.get("total_commands_processed", 0),
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": (
                info.get("keyspace_hits", 0) / 
                max(info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0), 1)
            ) * 100
        }
    except:
        return {"error": "Stats unavailable"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8090, workers=4)
