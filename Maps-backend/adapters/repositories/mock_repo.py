"""
Mock Repository Adapter - In-memory implementation for testing.
"""

import json
from typing import Optional, List, Dict, Any
from datetime import datetime

from domain.interfaces import IRepository
from domain.entities import Ride, Bid, Payment
from shared.logger import logger


class MockRepository(IRepository):
    """In-memory mock implementation of IRepository for testing."""
    
    def __init__(self, service_name: str = "unknown"):
        """
        Initialize mock repository.
        
        Args:
            service_name: Name of the service using this repository
        """
        self.service_name = service_name
        self._rides: Dict[str, Ride] = {}
        self._bids: Dict[str, Bid] = {}
        self._payments: Dict[str, Payment] = {}
        self._queues: Dict[str, List[Dict[str, Any]]] = {}
        self._keys: Dict[str, str] = {}
        self._geo_data: Dict[str, Dict[str, tuple]] = {}  # key -> {member: (lat, lon)}
        logger.info(f"Initialized [MockRepository] for [{service_name}]")
    
    def save_ride(self, ride: Ride) -> bool:
        """Save a ride to memory."""
        self._rides[ride.uuid] = ride
        return True
    
    def get_ride(self, ride_uuid: str) -> Optional[Ride]:
        """Get a ride from memory."""
        return self._rides.get(ride_uuid)
    
    def update_ride_status(self, ride_uuid: str, status: str) -> bool:
        """Update ride status."""
        if ride_uuid in self._rides:
            self._rides[ride_uuid].status = status
            return True
        return False
    
    def save_bid(self, bid: Bid) -> bool:
        """Save a bid to memory."""
        bid_key = f"{bid.ride_uuid}:{bid.driver_id}"
        self._bids[bid_key] = bid
        return True
    
    def get_bids_for_ride(self, ride_uuid: str) -> List[Bid]:
        """Get all bids for a ride."""
        return [
            bid for key, bid in self._bids.items()
            if key.startswith(f"{ride_uuid}:")
        ]
    
    def save_payment(self, payment: Payment) -> bool:
        """Save payment information."""
        self._payments[payment.ride_uuid] = payment
        return True
    
    def get_payment(self, ride_uuid: str) -> Optional[Payment]:
        """Get payment for a ride."""
        return self._payments.get(ride_uuid)
    
    def queue_push(self, queue_name: str, item: Dict[str, Any]) -> bool:
        """Push item to a queue."""
        if queue_name not in self._queues:
            self._queues[queue_name] = []
        self._queues[queue_name].insert(0, item)
        return True
    
    def queue_pop(self, queue_name: str, timeout: float) -> Optional[Dict[str, Any]]:
        """Pop item from a queue (blocking)."""
        if queue_name not in self._queues:
            self._queues[queue_name] = []
        
        if self._queues[queue_name]:
            return self._queues[queue_name].pop()
        return None
    
    def set_key(self, key: str, value: str, ttl: Optional[int] = None) -> bool:
        """Set a key-value pair with optional TTL."""
        self._keys[key] = value
        return True
    
    def get_key(self, key: str) -> Optional[str]:
        """Get value by key."""
        return self._keys.get(key)
    
    def delete_key(self, key: str) -> bool:
        """Delete a key."""
        if key in self._keys:
            del self._keys[key]
            return True
        return False
    
    def geo_add(self, key: str, lat: float, lon: float, member: str) -> bool:
        """Add geospatial data."""
        if key not in self._geo_data:
            self._geo_data[key] = {}
        self._geo_data[key][member] = (lat, lon)
        return True
    
    def geo_dist(self, key: str, member1: str, member2: str) -> Optional[float]:
        """Get distance between two geospatial members (simplified Haversine)."""
        if key not in self._geo_data:
            return None
        
        if member1 not in self._geo_data[key] or member2 not in self._geo_data[key]:
            return None
        
        # Simplified distance calculation (for testing)
        lat1, lon1 = self._geo_data[key][member1]
        lat2, lon2 = self._geo_data[key][member2]
        
        # Simple approximation
        import math
        R = 6371  # Earth radius in km
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        return R * c
    
    def execute_lua_script(self, script: str, keys: List[str], args: List[str]) -> Any:
        """Execute a Lua script (not supported in mock, returns None)."""
        logger.warning("Lua script execution not supported in MockRepository")
        return None
    
    def ping(self) -> bool:
        """Check connection health (always returns True for mock)."""
        return True

