"""
WebSocket Entities for Real-Time Bidding System.

Defines schemas for WebSocket messages and driver state management.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class DriverState(str, Enum):
    """Driver application state."""
    IDLE = "IDLE"
    ACTIVE_RIDE = "ACTIVE_RIDE"
    ACCEPTING_BID = "ACCEPTING_BID"
    RIDE_COMPLETED = "RIDE_COMPLETED"


class BidUrgency(str, Enum):
    """Bid urgency level."""
    LOW = "LOW"  # > 2 minutes remaining
    MEDIUM = "MEDIUM"  # 1-2 minutes remaining
    HIGH = "HIGH"  # < 1 minute remaining
    CRITICAL = "CRITICAL"  # < 30 seconds remaining


class BidPriority(int, Enum):
    """Bid priority level for edge device min-heap."""
    COUNTER_OFFER = 1  # Highest priority - counter-offers
    NEW_BID = 2  # Standard new bid requests
    QUEUED_RIDE = 3  # Fixed priority - accepted rides in queue (no expiry)


class BidPayload(BaseModel):
    """
    Real-time bid payload sent via WebSocket to drivers.
    
    Only sent if driver is within 3km radius of pickup location.
    Supports priority-driven queue management on edge devices.
    """
    ride_id: str = Field(..., description="Unique ride identifier")
    pickup_lat: float = Field(..., description="Pickup latitude")
    pickup_lon: float = Field(..., description="Pickup longitude")
    pickup_address: str = Field(..., description="Human-readable pickup address")
    dropoff_lat: float = Field(..., description="Dropoff latitude")
    dropoff_lon: float = Field(..., description="Dropoff longitude")
    dropoff_address: str = Field(..., description="Human-readable dropoff address")
    pickup_dist: float = Field(..., description="Distance from driver to pickup in kilometers")
    fare_estimate: float = Field(..., description="Estimated fare in INR")
    urgency_score: BidUrgency = Field(..., description="Urgency level based on time remaining")
    time_remaining_seconds: int = Field(..., description="Seconds until ride expires")
    surge_multiplier: float = Field(default=1.0, description="Surge multiplier applied")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Bid creation timestamp (UTC)")
    priority: BidPriority = Field(default=BidPriority.NEW_BID, description="Priority level for edge device min-heap (1=Counter-Offer, 2=New Bid)")
    is_counter_offer: bool = Field(default=False, description="True if this is a counter-offer (highest priority)")
    expires_at: str = Field(..., description="Absolute expiry timestamp (UTC) - 30 seconds from creation")
    server_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Server timestamp for clock sync")
    
    class Config:
        json_schema_extra = {
            "example": {
                "ride_id": "ride-12345",
                "pickup_lat": 28.6139,
                "pickup_lon": 77.2090,
                "pickup_address": "Connaught Place, New Delhi",
                "dropoff_lat": 28.5355,
                "dropoff_lon": 77.3910,
                "dropoff_address": "India Gate, New Delhi",
                "pickup_dist": 2.5,
                "fare_estimate": 250.0,
                "urgency_score": "MEDIUM",
                "time_remaining_seconds": 90,
                "surge_multiplier": 1.5,
                "created_at": "2024-07-20T10:30:00.123456Z"
            }
        }


class DriverConnectionState(BaseModel):
    """
    Driver WebSocket connection state.
    
    Tracks driver location, state, and active ride information.
    """
    driver_id: str = Field(..., description="Driver identifier")
    current_lat: float = Field(..., description="Current driver latitude")
    current_lon: float = Field(..., description="Current driver longitude")
    state: DriverState = Field(default=DriverState.IDLE, description="Current driver state")
    active_ride_id: Optional[str] = Field(None, description="Currently active ride ID (if any)")
    queued_rides: List[str] = Field(default_factory=list, description="List of accepted ride IDs in queue")
    connected_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Connection timestamp")
    last_location_update: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Last location update")
    
    class Config:
        json_schema_extra = {
            "example": {
                "driver_id": "driver-abc123",
                "current_lat": 28.6139,
                "current_lon": 77.2090,
                "state": "ACTIVE_RIDE",
                "active_ride_id": "ride-67890",
                "queued_rides": ["ride-12345"],
                "connected_at": "2024-07-20T10:00:00.000000Z",
                "last_location_update": "2024-07-20T10:30:00.000000Z"
            }
        }


class WebSocketMessage(BaseModel):
    """Base WebSocket message structure."""
    type: str = Field(..., description="Message type")
    payload: Dict[str, Any] = Field(..., description="Message payload")
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Message timestamp")


class BidNotificationMessage(WebSocketMessage):
    """Bid notification message sent to driver."""
    type: str = Field(default="BID_NOTIFICATION", description="Message type")
    payload: BidPayload = Field(..., description="Bid payload")


class ConnectionStatusMessage(WebSocketMessage):
    """Connection status message."""
    type: str = Field(default="CONNECTION_STATUS", description="Message type")
    payload: Dict[str, Any] = Field(..., description="Status payload")


class AcceptBidRequest(BaseModel):
    """Request to accept a bid via WebSocket."""
    ride_id: str = Field(..., description="Ride ID to accept")
    driver_id: str = Field(..., description="Driver ID")
    driver_lat: float = Field(..., description="Current driver latitude")
    driver_lon: float = Field(..., description="Current driver longitude")


class AcceptBidResponse(BaseModel):
    """Response to bid acceptance."""
    success: bool = Field(..., description="Whether bid was accepted")
    ride_id: str = Field(..., description="Ride ID")
    message: str = Field(..., description="Response message")
    queued: bool = Field(default=False, description="Whether ride was queued (driver has active ride)")
    queue_position: Optional[int] = Field(None, description="Position in queue if queued")


class CounterOfferPayload(BaseModel):
    """
    Counter-offer payload for priority-driven bid management.
    
    Counter-offers have Priority 1 (highest) and must be placed at top of min-heap.
    """
    ride_id: str = Field(..., description="Ride identifier for counter-offer")
    original_bid_id: Optional[str] = Field(None, description="Original bid ID if this is a counter")
    new_fare: float = Field(..., description="New fare amount in counter-offer")
    message: Optional[str] = Field(None, description="Optional message from rider")
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Counter-offer creation timestamp (UTC)")
    expires_at: str = Field(..., description="Absolute expiry timestamp (UTC) - 30 seconds from creation")
    server_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Server timestamp for clock sync")


class BidExpiryNotification(BaseModel):
    """Notification sent when a bid expires (30-second TTL)."""
    ride_id: str = Field(..., description="Expired ride identifier")
    expired_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Expiry timestamp (UTC)")
    reason: str = Field(default="TTL_EXPIRED", description="Expiry reason")


class ClockSyncResponse(BaseModel):
    """Clock sync response for edge device time synchronization."""
    server_timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Current server timestamp (UTC)")
    server_time_unix: float = Field(..., description="Unix timestamp (seconds since epoch)")
    timezone: str = Field(default="UTC", description="Server timezone")

