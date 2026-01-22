from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
import redis.asyncio as redis

from app.api.god_mode import AdminContext, require_admin4
from app.brain.founder_persona import FounderPersona
from app.core.config import AppConfig

router = APIRouter(prefix="/v1/streams", tags=["streams"])


async def event_generator(admin_id: str):
    """
    Server-Sent Events generator for real-time Architect updates.
    
    Streams:
    - Findings from Log Intelligence
    - Resonance state changes
    - Shadow Lab experiment results
    - Conversation prompts
    """
    config = AppConfig.from_env()
    persona = FounderPersona(config=config)
    
    # Connect to Redis for pubsub
    redis_client = None
    if config.redis_url:
        try:
            redis_client = await redis.from_url(config.redis_url, decode_responses=True)
            pubsub = redis_client.pubsub()
            await pubsub.subscribe(f"architect:updates:{admin_id}")
        except Exception as e:
            print(f"Failed to connect to Redis: {e}")
            redis_client = None
    
    try:
        # Send initial connection event
        yield f"data: {json.dumps({'type': 'connected', 'timestamp': time.time()})}\n\n"
        
        # If Redis is available, listen for pubsub messages
        if redis_client:
            while True:
                try:
                    message = await asyncio.wait_for(
                        pubsub.get_message(ignore_subscribe_messages=True),
                        timeout=30.0
                    )
                    
                    if message and message["type"] == "message":
                        data = json.loads(message["data"])
                        
                        # Apply time-aware tone
                        if "message" in data:
                            tone = persona.get_time_aware_tone()
                            data["message"] = persona.apply_time_aware_tone(
                                message=data["message"],
                                tone=tone
                            )
                        
                        yield f"data: {json.dumps(data)}\n\n"
                    
                    # Send heartbeat every 30 seconds
                    else:
                        yield f"data: {json.dumps({'type': 'heartbeat', 'timestamp': time.time()})}\n\n"
                
                except asyncio.TimeoutError:
                    # Send heartbeat on timeout
                    yield f"data: {json.dumps({'type': 'heartbeat', 'timestamp': time.time()})}\n\n"
                
                await asyncio.sleep(0.1)
        
        else:
            # Fallback: Long-polling simulation
            while True:
                yield f"data: {json.dumps({'type': 'heartbeat', 'timestamp': time.time()})}\n\n"
                await asyncio.sleep(30)
    
    finally:
        if redis_client:
            await pubsub.unsubscribe(f"architect:updates:{admin_id}")
            await redis_client.close()


@router.get("/sse")
async def sse_stream(ctx: AdminContext = Depends(require_admin4)):
    """
    Server-Sent Events endpoint for real-time Architect communication.
    
    Usage:
    ```javascript
    const eventSource = new EventSource('/v1/streams/sse');
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log(data);
    };
    ```
    """
    return StreamingResponse(
        event_generator(ctx.admin_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


async def publish_update(*, admin_id: str, update: Dict[str, Any]) -> None:
    """
    Publish an update to the admin's SSE stream via Redis pubsub.
    
    Usage:
    ```python
    await publish_update(
        admin_id="admin_cto45",
        update={
            "type": "finding",
            "severity": "HIGH",
            "message": "I detected a memory leak. Already optimizing it.",
        }
    )
    ```
    """
    config = AppConfig.from_env()
    
    if not config.redis_url:
        print("Redis not configured. Cannot publish update.")
        return
    
    try:
        redis_client = await redis.from_url(config.redis_url, decode_responses=True)
        await redis_client.publish(
            f"architect:updates:{admin_id}",
            json.dumps(update)
        )
        await redis_client.close()
    except Exception as e:
        print(f"Failed to publish update: {e}")
