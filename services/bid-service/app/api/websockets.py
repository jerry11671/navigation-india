"""
WebSocket API Endpoints
Real-time bidding connections for customers and drivers
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
import logging

from app.core.database import get_db
from app.websocket.handlers import ws_handler

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/customer/{customer_id}")
async def customer_websocket(
    websocket: WebSocket,
    customer_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Customer WebSocket endpoint for real-time bid notifications
    
    Connection URL: ws://localhost:8040/ws/customer/{customer_id}
    
    Outgoing events to customer:
    - CONNECTED: Connection established
    - NEW_BID: New bid received
    - BID_RANKING_UPDATE: Bid rankings updated
    - DRIVER_MATCHED: Driver matched to ride
    - PING: Heartbeat ping
    
    Incoming events from customer:
    - SUBSCRIBE_RIDE: Subscribe to ride request updates
    - ACCEPT_BID: Accept specific bid
    - CANCEL_RIDE: Cancel ride request
    - PONG: Heartbeat response
    """
    await ws_handler.handle_customer_connection(
        websocket=websocket,
        customer_id=customer_id,
        db=db
    )


@router.websocket("/driver/{driver_id}")
async def driver_websocket(
    websocket: WebSocket,
    driver_id: str,
    zone_id: str = Query(default="zone_default"),
    db: AsyncSession = Depends(get_db)
):
    """
    Driver WebSocket endpoint for real-time ride request notifications
    
    Connection URL: ws://localhost:8040/ws/driver/{driver_id}?zone_id={zone_id}
    
    Outgoing events to driver:
    - CONNECTED: Connection established
    - NEW_RIDE_REQUEST: New ride request in zone
    - BID_ACCEPTED: Driver's bid was accepted
    - BID_REJECTED: Driver's bid was rejected
    - RIDE_CANCELLED: Customer cancelled ride
    - PING: Heartbeat ping
    
    Incoming events from driver:
    - SUBMIT_BID: (Should use REST API instead)
    - WITHDRAW_BID: Withdraw submitted bid
    - UPDATE_LOCATION: Update current location
    - PONG: Heartbeat response
    """
    await ws_handler.handle_driver_connection(
        websocket=websocket,
        driver_id=driver_id,
        zone_id=zone_id,
        db=db
    )
