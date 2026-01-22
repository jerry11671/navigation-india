"""
Counter-Offer Handler for Priority-Driven Bid Management.

Handles counter-offer creation and priority-weighted broadcasting.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from domain.websocket_entities import CounterOfferPayload, BidPriority
from shared.logger import logger


class CounterOfferHandler:
    """
    Handles counter-offer logic for priority-driven bid management.
    
    Counter-offers have Priority 1 (highest) and must be placed at top of min-heap.
    """
    
    def __init__(self, ws_manager, logger_instance):
        """
        Initialize counter-offer handler.
        
        Args:
            ws_manager: WebSocket manager instance
            logger_instance: Logger instance
        """
        self.ws_manager = ws_manager
        self.logger = logger_instance
        self.COUNTER_OFFER_TTL = 30.0  # 30 seconds TTL
    
    async def create_counter_offer(
        self,
        ride_id: str,
        driver_id: str,
        new_fare: float,
        original_bid_id: Optional[str] = None,
        message: Optional[str] = None
    ) -> CounterOfferPayload:
        """
        Create a counter-offer with Priority 1 (highest).
        
        Args:
            ride_id: Ride identifier
            driver_id: Driver identifier (target driver)
            new_fare: New fare amount in counter-offer
            original_bid_id: Original bid ID if this is a counter
            message: Optional message from rider
            
        Returns:
            Counter-offer payload
        """
        created_at = datetime.utcnow()
        expires_at = created_at + timedelta(seconds=self.COUNTER_OFFER_TTL)
        
        counter_offer = CounterOfferPayload(
            ride_id=ride_id,
            original_bid_id=original_bid_id,
            new_fare=new_fare,
            message=message,
            created_at=created_at.isoformat(),
            expires_at=expires_at.isoformat(),
            server_timestamp=created_at.isoformat()
        )
        
        self.logger.info(
            f"Counter-offer created for ride {ride_id} to driver {driver_id}: "
            f"INR {new_fare} (Priority 1)"
        )
        
        return counter_offer
    
    async def broadcast_counter_offer(
        self,
        counter_offer: CounterOfferPayload,
        driver_id: str,
        pickup_lat: float,
        pickup_lon: float,
        pickup_address: str,
        dropoff_lat: float,
        dropoff_lon: float,
        dropoff_address: str
    ) -> bool:
        """
        Broadcast counter-offer to specific driver with Priority 1.
        
        Counter-offers are placed at the absolute top of the min-heap.
        
        Args:
            counter_offer: Counter-offer payload
            driver_id: Target driver identifier
            pickup_lat: Pickup latitude
            pickup_lon: Pickup longitude
            pickup_address: Pickup address
            dropoff_lat: Dropoff latitude
            dropoff_lon: Dropoff longitude
            dropoff_address: Dropoff address
            
        Returns:
            True if successfully broadcasted
        """
        if not self.ws_manager:
            self.logger.error("WebSocket manager not available for counter-offer broadcast")
            return False
        
        # Calculate time remaining (30 seconds from creation)
        created_at = datetime.fromisoformat(counter_offer.created_at)
        expires_at = datetime.fromisoformat(counter_offer.expires_at)
        time_remaining = int((expires_at - datetime.utcnow()).total_seconds())
        
        if time_remaining <= 0:
            self.logger.warning(f"Counter-offer for ride {counter_offer.ride_id} already expired")
            return False
        
        # Broadcast with is_counter_offer=True (Priority 1)
        notified_count = await self.ws_manager.broadcast_bid(
            ride_id=counter_offer.ride_id,
            pickup_lat=pickup_lat,
            pickup_lon=pickup_lon,
            pickup_address=pickup_address,
            dropoff_lat=dropoff_lat,
            dropoff_lon=dropoff_lon,
            dropoff_address=dropoff_address,
            fare_estimate=counter_offer.new_fare,
            time_remaining_seconds=time_remaining,
            surge_multiplier=1.0,
            is_counter_offer=True,  # Priority 1
            original_bid_id=counter_offer.original_bid_id
        )
        
        if notified_count > 0:
            self.logger.info(
                f"Counter-offer for ride {counter_offer.ride_id} broadcasted to driver {driver_id} "
                f"(Priority 1, expires in {time_remaining}s)"
            )
            return True
        else:
            self.logger.warning(
                f"Counter-offer for ride {counter_offer.ride_id} not broadcasted "
                f"(driver {driver_id} not within 3km or not connected)"
            )
            return False

