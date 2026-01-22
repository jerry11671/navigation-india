"""
WebSocket Event Handlers
Real-time bid notifications for customers and drivers
"""
import json
import logging
from typing import Dict, Any
from fastapi import WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.websocket.connection_manager import manager
from app.models.schemas import (
    NewBidEvent,
    BidRankingUpdateEvent,
    DriverMatchedEvent,
    NewRideRequestEvent,
    BidAcceptedEvent,
    BidRejectedEvent
)

logger = logging.getLogger(__name__)


class WebSocketHandler:
    """Handles WebSocket events and routing"""
    
    async def handle_customer_connection(
        self,
        websocket: WebSocket,
        customer_id: str,
        db: AsyncSession
    ):
        """Handle customer WebSocket connection lifecycle"""
        await manager.connect_customer(websocket, customer_id)
        
        try:
            while True:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                await self._handle_customer_message(
                    customer_id,
                    websocket,
                    message,
                    db
                )
        
        except WebSocketDisconnect:
            await manager.disconnect(websocket)
        except Exception as e:
            logger.error(f"Customer WebSocket error: {e}", exc_info=True)
            await manager.disconnect(websocket)
    
    async def handle_driver_connection(
        self,
        websocket: WebSocket,
        driver_id: str,
        zone_id: str,
        db: AsyncSession
    ):
        """Handle driver WebSocket connection lifecycle"""
        await manager.connect_driver(websocket, driver_id, zone_id)
        
        try:
            while True:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                await self._handle_driver_message(
                    driver_id,
                    websocket,
                    message,
                    db
                )
        
        except WebSocketDisconnect:
            await manager.disconnect(websocket)
        except Exception as e:
            logger.error(f"Driver WebSocket error: {e}", exc_info=True)
            await manager.disconnect(websocket)
    
    async def _handle_customer_message(
        self,
        customer_id: str,
        websocket: WebSocket,
        message: Dict[str, Any],
        db: AsyncSession
    ):
        """Route customer messages to appropriate handlers"""
        msg_type = message.get('type')
        
        if msg_type == 'SUBSCRIBE_RIDE':
            ride_request_id = message.get('ride_request_id')
            if ride_request_id:
                await manager.subscribe_to_ride(customer_id, ride_request_id)
                await websocket.send_json({
                    'type': 'SUBSCRIBED',
                    'ride_request_id': ride_request_id
                })
        
        elif msg_type == 'ACCEPT_BID':
            bid_id = message.get('bid_id')
            if bid_id:
                await self._handle_bid_acceptance(customer_id, bid_id, db)
        
        elif msg_type == 'CANCEL_RIDE':
            ride_request_id = message.get('ride_request_id')
            if ride_request_id:
                await self._handle_ride_cancellation(customer_id, ride_request_id, db)
        
        elif msg_type == 'PONG':
            # Heartbeat response
            manager.last_heartbeat[websocket] = message.get('timestamp')
        
        else:
            logger.warning(f"Unknown customer message type: {msg_type}")
    
    async def _handle_driver_message(
        self,
        driver_id: str,
        websocket: WebSocket,
        message: Dict[str, Any],
        db: AsyncSession
    ):
        """Route driver messages to appropriate handlers"""
        msg_type = message.get('type')
        
        if msg_type == 'SUBMIT_BID':
            # Bids are submitted via REST API, not WebSocket
            await websocket.send_json({
                'type': 'ERROR',
                'message': 'Use REST API to submit bids: POST /api/v1/bids'
            })
        
        elif msg_type == 'WITHDRAW_BID':
            bid_id = message.get('bid_id')
            if bid_id:
                await self._handle_bid_withdrawal(driver_id, bid_id, db)
        
        elif msg_type == 'UPDATE_LOCATION':
            location = message.get('location')
            if location:
                await self._handle_location_update(driver_id, location, db)
        
        elif msg_type == 'PONG':
            # Heartbeat response
            manager.last_heartbeat[websocket] = message.get('timestamp')
        
        else:
            logger.warning(f"Unknown driver message type: {msg_type}")
    
    async def _handle_bid_acceptance(
        self,
        customer_id: str,
        bid_id: str,
        db: AsyncSession
    ):
        """Handle customer manually accepting a specific bid"""
        # Implementation in API layer
        pass
    
    async def _handle_ride_cancellation(
        self,
        customer_id: str,
        ride_request_id: str,
        db: AsyncSession
    ):
        """Handle customer cancelling ride request"""
        # Implementation in API layer
        pass
    
    async def _handle_bid_withdrawal(
        self,
        driver_id: str,
        bid_id: str,
        db: AsyncSession
    ):
        """Handle driver withdrawing their bid"""
        # Implementation in API layer
        pass
    
    async def _handle_location_update(
        self,
        driver_id: str,
        location: Dict[str, Any],
        db: AsyncSession
    ):
        """Handle driver location update"""
        # Update driver location in real-time tracking
        pass
    
    # Event Broadcasting Methods
    
    async def broadcast_new_bid(
        self,
        ride_request_id: str,
        bid: Any,
        total_bids: int
    ):
        """Broadcast new bid to customer"""
        event = NewBidEvent(
            bid_id=str(bid.id),
            ride_request_id=ride_request_id,
            driver_name=bid.driver_name,
            driver_rating=bid.driver_rating,
            driver_photo_url=bid.driver_photo_url or "",
            bid_amount=bid.bid_amount,
            estimated_pickup_time=bid.estimated_pickup_time,
            vehicle_number=bid.vehicle_number,
            vehicle_model=bid.vehicle_model,
            rank=bid.rank or 0,
            total_bids=total_bids
        )
        
        await manager.broadcast_to_ride(
            ride_request_id,
            event.dict()
        )
        
        logger.info(f"Broadcast new bid {bid.id} for ride {ride_request_id}")
    
    async def broadcast_ranking_update(
        self,
        ride_request_id: str,
        top_bids: list,
        total_bids: int,
        countdown_seconds: int
    ):
        """Broadcast bid ranking updates to customer"""
        top_3_bids = [
            {
                'rank': bid.rank,
                'driver_name': bid.driver_name,
                'driver_rating': float(bid.driver_rating),
                'amount': float(bid.bid_amount),
                'eta': bid.estimated_pickup_time
            }
            for bid in top_bids[:3]
        ]
        
        event = BidRankingUpdateEvent(
            ride_request_id=ride_request_id,
            top_3_bids=top_3_bids,
            total_bids=total_bids,
            countdown_seconds=countdown_seconds
        )
        
        await manager.broadcast_to_ride(
            ride_request_id,
            event.dict()
        )
        
        logger.info(f"Broadcast ranking update for ride {ride_request_id}")
    
    async def notify_driver_matched(
        self,
        customer_id: str,
        driver: Any,
        final_fare: float,
        eta_minutes: int
    ):
        """Notify customer that driver is matched"""
        event = DriverMatchedEvent(
            ride_request_id="",  # Set by caller
            driver_id=str(driver.id),
            driver_name=driver.name,
            driver_rating=driver.rating,
            driver_phone=driver.phone,
            driver_photo_url=driver.photo_url or "",
            vehicle_number=driver.vehicle_number,
            vehicle_model=driver.vehicle_model,
            final_fare=final_fare,
            eta_minutes=eta_minutes
        )
        
        await manager.send_to_customer(customer_id, event.dict())
        
        logger.info(f"Notified customer {customer_id} of driver match")
    
    async def notify_new_ride_request(
        self,
        zone_id: str,
        ride_request: Any,
        countdown_seconds: int
    ):
        """Notify drivers in zone about new ride request"""
        event = NewRideRequestEvent(
            ride_request_id=str(ride_request.id),
            pickup_location={
                'lat': ride_request.pickup_lat,
                'lng': ride_request.pickup_lng,
                'address': ride_request.pickup_address
            },
            drop_location={
                'lat': ride_request.drop_lat,
                'lng': ride_request.drop_lng,
                'address': ride_request.drop_address
            },
            distance_km=ride_request.estimated_distance_km,
            estimated_fare=ride_request.estimated_base_fare,
            estimated_duration_min=ride_request.estimated_duration_min,
            vehicle_type=ride_request.vehicle_type,
            bid_deadline=ride_request.bid_deadline,
            countdown_seconds=countdown_seconds
        )
        
        await manager.broadcast_to_zone(zone_id, event.dict())
        
        logger.info(
            f"Notified drivers in zone {zone_id} about ride {ride_request.id}"
        )
    
    async def notify_bid_accepted(
        self,
        driver_id: str,
        customer: Any,
        pickup_address: str,
        drop_address: str,
        final_fare: float
    ):
        """Notify driver their bid was accepted"""
        event = BidAcceptedEvent(
            ride_request_id="",  # Set by caller
            customer_name=customer.name,
            customer_rating=customer.rating,
            customer_phone=customer.phone,
            customer_photo_url=customer.photo_url or "",
            pickup_address=pickup_address,
            drop_address=drop_address,
            final_fare=final_fare
        )
        
        await manager.send_to_driver(driver_id, event.dict())
        
        logger.info(f"Notified driver {driver_id} of bid acceptance")
    
    async def notify_bid_rejected(
        self,
        driver_id: str,
        ride_request_id: str,
        reason: str,
        rank: int,
        total_bids: int
    ):
        """Notify driver their bid was rejected"""
        event = BidRejectedEvent(
            ride_request_id=ride_request_id,
            reason=reason,
            your_rank=rank,
            total_bids=total_bids
        )
        
        await manager.send_to_driver(driver_id, event.dict())
        
        logger.info(f"Notified driver {driver_id} of bid rejection")


# Singleton instance
ws_handler = WebSocketHandler()
