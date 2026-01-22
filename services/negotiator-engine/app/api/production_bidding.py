"""
Production Bidding API Endpoints
FastAPI routes for O(log n) bidding orchestrator
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from decimal import Decimal
from datetime import datetime
import uuid

from app.core.production_bid_orchestrator import get_orchestrator, ProductionBidOrchestrator
from app.core.websocket_manager import get_websocket_manager, ProductionWebSocketManager
from app.core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as aioredis
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/v1/bidding", tags=["Production Bidding"])


# Pydantic models
class CreateAuctionRequest(BaseModel):
    customer_id: int = Field(..., description="Customer ID")
    pickup_lat: float = Field(..., ge=-90, le=90, description="Pickup latitude")
    pickup_lon: float = Field(..., ge=-180, le=180, description="Pickup longitude")
    dropoff_lat: float = Field(..., ge=-90, le=90, description="Dropoff latitude")
    dropoff_lon: float = Field(..., ge=-180, le=180, description="Dropoff longitude")
    vehicle_type: str = Field(..., description="Vehicle type (bike, auto, cab, sedan, suv)")
    customer_preferences: Optional[Dict[str, Any]] = Field(default_factory=dict)


class SubmitBidRequest(BaseModel):
    auction_id: str = Field(..., description="Auction ID")
    driver_id: int = Field(..., description="Driver ID")
    bid_amount: Decimal = Field(..., gt=0, description="Bid amount in INR")
    driver_data: Dict[str, Any] = Field(..., description="Driver data snapshot")


class AuctionResponse(BaseModel):
    auction_id: str
    status: str
    eligible_drivers: int
    expires_at: str


class BidResponse(BaseModel):
    success: bool
    bid_id: Optional[str] = None
    ml_score: Optional[float] = None
    rank_estimate: Optional[int] = None
    error: Optional[str] = None


class TopBidsResponse(BaseModel):
    auction_id: str
    total_bids: int
    top_bids: List[Dict[str, Any]]
    generated_at: str


# Dependency injection
async def get_redis() -> aioredis.Redis:
    """Get Redis client"""
    # TODO: Configure Redis connection from app config
    redis_client = await aioredis.from_url("redis://localhost:6379", decode_responses=True)
    try:
        yield redis_client
    finally:
        await redis_client.close()


# API Endpoints
@router.post("/auctions", response_model=AuctionResponse)
async def create_auction(
    request: CreateAuctionRequest,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis)
):
    """
    Create new real-time auction for ride request
    
    Performance: O(log n) spatial query for nearby drivers
    """
    try:
        orchestrator = await get_orchestrator(redis, db)
        
        # Generate unique auction ID
        auction_id = f"auction_{uuid.uuid4().hex[:16]}"
        
        # Create auction
        result = await orchestrator.create_auction(
            auction_id=auction_id,
            customer_id=request.customer_id,
            pickup_lat=request.pickup_lat,
            pickup_lon=request.pickup_lon,
            dropoff_lat=request.dropoff_lat,
            dropoff_lon=request.dropoff_lon,
            vehicle_type=request.vehicle_type,
            customer_preferences=request.customer_preferences
        )
        
        logger.info(f"Auction created: {auction_id}")
        
        return AuctionResponse(**result)
    
    except Exception as e:
        logger.error(f"Error creating auction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bids", response_model=BidResponse)
async def submit_bid(
    request: SubmitBidRequest,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis)
):
    """
    Submit bid to auction
    
    Performance: O(log n) heap insertion
    Features:
    - Duplicate bid prevention (unique constraint)
    - ML score caching (30s TTL)
    - Distributed locking (concurrency safe)
    - Real-time broadcast via WebSocket
    """
    try:
        orchestrator = await get_orchestrator(redis, db)
        
        result = await orchestrator.submit_bid(
            auction_id=request.auction_id,
            driver_id=request.driver_id,
            bid_amount=request.bid_amount,
            driver_data=request.driver_data
        )
        
        return BidResponse(**result)
    
    except Exception as e:
        logger.error(f"Error submitting bid: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/auctions/{auction_id}/bids", response_model=TopBidsResponse)
async def get_top_bids(
    auction_id: str,
    k: int = Query(default=10, ge=1, le=50, description="Number of top bids to return"),
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis)
):
    """
    Get top K bids for auction
    
    Performance: O(k log n) heap extraction
    """
    try:
        orchestrator = await get_orchestrator(redis, db)
        
        top_bids = await orchestrator.get_top_bids(auction_id, k)
        
        # Get total bid count from heap
        heap_size = len(orchestrator.bid_heaps.get(auction_id, []))
        
        return TopBidsResponse(
            auction_id=auction_id,
            total_bids=heap_size,
            top_bids=top_bids,
            generated_at=datetime.utcnow().isoformat()
        )
    
    except Exception as e:
        logger.error(f"Error getting top bids: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.websocket("/ws/{user_type}/{user_id}")
async def websocket_endpoint(
    websocket: WebSocket,
    user_type: str,
    user_id: int,
    auction_id: Optional[str] = Query(default=None),
    redis: aioredis.Redis = Depends(get_redis)
):
    """
    WebSocket endpoint for real-time auction updates
    
    Features:
    - Heartbeat/ping-pong every 10s (Fix #9)
    - Auto-reconnection support
    - Connection pooling with TTL
    - Redis Pub/Sub for distributed broadcasting
    
    Message Types:
    - CONNECTED: Initial connection confirmation
    - AUCTION_UPDATE: Real-time bid updates
    - BID_SUBMITTED: New bid notification
    - AUCTION_WON: Winner announcement
    - PING/PONG: Heartbeat messages
    - DISCONNECTED: Graceful disconnect
    
    Usage:
        const ws = new WebSocket('ws://localhost:8006/v1/bidding/ws/customer/123?auction_id=abc');
        
        ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            if (data.type === 'AUCTION_UPDATE') {
                updateBidList(data.top_bids);
            }
        };
        
        // Send heartbeat every 10 seconds
        setInterval(() => {
            ws.send(JSON.stringify({ type: 'PING' }));
        }, 10000);
    """
    connection_id = f"{user_type}_{user_id}_{uuid.uuid4().hex[:8]}"
    
    try:
        # Get WebSocket manager
        ws_manager = await get_websocket_manager(redis)
        
        # Connect WebSocket
        await ws_manager.connect(
            websocket=websocket,
            connection_id=connection_id,
            user_id=user_id,
            user_type=user_type,
            auction_id=auction_id
        )
        
        logger.info(
            f"WebSocket connected: {connection_id} (user={user_id}, "
            f"type={user_type}, auction={auction_id})"
        )
        
        # Connection is now handled by WebSocket manager
        # This endpoint just needs to keep the connection alive
        while True:
            # The manager's _handle_connection handles all messages
            # Just wait here to keep connection open
            await websocket.receive_text()
    
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected: {connection_id}")
    
    except Exception as e:
        logger.error(f"WebSocket error for {connection_id}: {e}", exc_info=True)
    
    finally:
        # Ensure cleanup
        ws_manager = await get_websocket_manager(redis)
        await ws_manager.disconnect(connection_id, "Connection closed")


@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "negotiator-engine",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/stats")
async def get_stats(
    redis: aioredis.Redis = Depends(get_redis),
    db: AsyncSession = Depends(get_db)
):
    """
    Get bidding system statistics
    
    Returns:
        - Active auctions count
        - Total bids in last hour
        - WebSocket connections
        - Heap sizes
        - Performance metrics
    """
    try:
        orchestrator = await get_orchestrator(redis, db)
        ws_manager = await get_websocket_manager(redis)
        
        # Count active auctions
        active_auctions = len([
            auction_id for auction_id, heap in orchestrator.bid_heaps.items()
            if len(heap) > 0
        ])
        
        # Total bids across all auctions
        total_bids = sum(len(heap) for heap in orchestrator.bid_heaps.values())
        
        # WebSocket stats
        ws_stats = ws_manager.get_connection_stats()
        
        return {
            "auctions": {
                "active": active_auctions,
                "total_in_memory": len(orchestrator.bid_heaps)
            },
            "bids": {
                "total_in_heaps": total_bids,
                "avg_bids_per_auction": total_bids / active_auctions if active_auctions > 0 else 0
            },
            "websockets": ws_stats,
            "performance": {
                "heap_complexity": "O(log n)",
                "spatial_query_complexity": "O(log n)",
                "top_k_complexity": "O(k log n)"
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    
    except Exception as e:
        logger.error(f"Error getting stats: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auctions/{auction_id}/complete")
async def complete_auction(
    auction_id: str,
    winning_bid_id: str,
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis)
):
    """
    Complete auction and assign winner
    
    This endpoint is called when customer accepts a bid
    """
    try:
        # TODO: Implement auction completion logic
        # 1. Mark auction as COMPLETED
        # 2. Mark winning bid as ACCEPTED
        # 3. Mark other bids as REJECTED
        # 4. Broadcast winner announcement via WebSocket
        # 5. Clean up heap from memory
        
        ws_manager = await get_websocket_manager(redis)
        
        # Broadcast winner
        await ws_manager.broadcast_to_auction(
            auction_id,
            {
                'type': 'AUCTION_WON',
                'auction_id': auction_id,
                'winning_bid_id': winning_bid_id
            }
        )
        
        return {
            "success": True,
            "auction_id": auction_id,
            "winning_bid_id": winning_bid_id
        }
    
    except Exception as e:
        logger.error(f"Error completing auction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/auctions/{auction_id}/cancel")
async def cancel_auction(
    auction_id: str,
    reason: str = Query(..., description="Cancellation reason"),
    db: AsyncSession = Depends(get_db),
    redis: aioredis.Redis = Depends(get_redis)
):
    """
    Cancel auction (customer cancelled ride request)
    
    This will:
    1. Mark auction as CANCELLED
    2. Mark all bids as EXPIRED
    3. Broadcast cancellation to all subscribers
    4. Clean up resources
    """
    try:
        # TODO: Implement cancellation logic
        
        ws_manager = await get_websocket_manager(redis)
        
        # Broadcast cancellation
        await ws_manager.broadcast_to_auction(
            auction_id,
            {
                'type': 'AUCTION_CANCELLED',
                'auction_id': auction_id,
                'reason': reason
            }
        )
        
        return {
            "success": True,
            "auction_id": auction_id,
            "reason": reason
        }
    
    except Exception as e:
        logger.error(f"Error cancelling auction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
