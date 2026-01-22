"""
Domain Entities - Core business objects.

These are pure Python objects with no infrastructure dependencies.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class RideStatus(str, Enum):
    """Ride status enumeration."""
    OPEN = "OPEN"
    BOOKED = "BOOKED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


@dataclass
class Location:
    """Geographic location."""
    lat: float
    lon: float
    address: Optional[str] = None


@dataclass
class Ride:
    """Ride entity - core business object."""
    uuid: str
    pickup: Location
    dropoff: Location
    price: float
    status: RideStatus = RideStatus.OPEN
    rider_id: Optional[str] = None
    driver_id: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    cancelled_at: Optional[str] = None
    cancelled_by: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert ride to dictionary."""
        return {
            "uuid": self.uuid,
            "pickup": {
                "lat": self.pickup.lat,
                "lon": self.pickup.lon,
                "address": self.pickup.address
            },
            "dropoff": {
                "lat": self.dropoff.lat,
                "lon": self.dropoff.lon,
                "address": self.dropoff.address
            },
            "price": self.price,
            "status": self.status.value,
            "rider_id": self.rider_id,
            "driver_id": self.driver_id,
            "created_at": self.created_at,
            "cancelled_at": self.cancelled_at,
            "cancelled_by": self.cancelled_by,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Ride":
        """Create ride from dictionary."""
        return cls(
            uuid=data["uuid"],
            pickup=Location(
                lat=data["pickup"]["lat"],
                lon=data["pickup"]["lon"],
                address=data["pickup"].get("address")
            ),
            dropoff=Location(
                lat=data["dropoff"]["lat"],
                lon=data["dropoff"]["lon"],
                address=data["dropoff"].get("address")
            ),
            price=data["price"],
            status=RideStatus(data.get("status", "OPEN")),
            rider_id=data.get("rider_id"),
            driver_id=data.get("driver_id"),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            cancelled_at=data.get("cancelled_at"),
            cancelled_by=data.get("cancelled_by"),
            metadata=data.get("metadata", {})
        )


@dataclass
class Bid:
    """Bid entity - driver bid on a ride."""
    ride_uuid: str
    driver_id: str
    amount: float
    driver_lat: float
    driver_lon: float
    submitted_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert bid to dictionary."""
        return {
            "ride_uuid": self.ride_uuid,
            "driver_id": self.driver_id,
            "amount": self.amount,
            "driver_lat": self.driver_lat,
            "driver_lon": self.driver_lon,
            "submitted_at": self.submitted_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Bid":
        """Create bid from dictionary."""
        return cls(
            ride_uuid=data["ride_uuid"],
            driver_id=data["driver_id"],
            amount=data["amount"],
            driver_lat=data["driver_lat"],
            driver_lon=data["driver_lon"],
            submitted_at=data.get("submitted_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


@dataclass
class Payment:
    """Payment entity - financial transaction."""
    ride_uuid: str
    amount: float
    currency: str = "INR"
    payment_id: Optional[str] = None
    order_id: Optional[str] = None
    status: str = "pending"
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert payment to dictionary."""
        return {
            "ride_uuid": self.ride_uuid,
            "amount": self.amount,
            "currency": self.currency,
            "payment_id": self.payment_id,
            "order_id": self.order_id,
            "status": self.status,
            "created_at": self.created_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Payment":
        """Create payment from dictionary."""
        return cls(
            ride_uuid=data["ride_uuid"],
            amount=data["amount"],
            currency=data.get("currency", "INR"),
            payment_id=data.get("payment_id"),
            order_id=data.get("order_id"),
            status=data.get("status", "pending"),
            created_at=data.get("created_at", datetime.utcnow().isoformat()),
            metadata=data.get("metadata", {})
        )


@dataclass
class CancellationRecord:
    """Cancellation record entity."""
    ride_uuid: str
    actor: str  # 'rider' or 'driver'
    reason_code: str
    reason_text: Optional[str] = None
    cancelled_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    ride_fare: float = 0.0
    ride_status_at_cancel: str = "OPEN"
    driver_id: Optional[str] = None
    rider_id: Optional[str] = None
    wait_time_minutes: Optional[float] = None
    estimated_arrival_minutes: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert cancellation to dictionary."""
        return {
            "ride_uuid": self.ride_uuid,
            "actor": self.actor,
            "reason_code": self.reason_code,
            "reason_text": self.reason_text,
            "cancelled_at": self.cancelled_at,
            "ride_fare": self.ride_fare,
            "ride_status_at_cancel": self.ride_status_at_cancel,
            "driver_id": self.driver_id,
            "rider_id": self.rider_id,
            "wait_time_minutes": self.wait_time_minutes,
            "estimated_arrival_minutes": self.estimated_arrival_minutes
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CancellationRecord":
        """Create cancellation from dictionary."""
        return cls(
            ride_uuid=data["ride_uuid"],
            actor=data["actor"],
            reason_code=data["reason_code"],
            reason_text=data.get("reason_text"),
            cancelled_at=data.get("cancelled_at", datetime.utcnow().isoformat()),
            ride_fare=data.get("ride_fare", 0.0),
            ride_status_at_cancel=data.get("ride_status_at_cancel", "OPEN"),
            driver_id=data.get("driver_id"),
            rider_id=data.get("rider_id"),
            wait_time_minutes=data.get("wait_time_minutes"),
            estimated_arrival_minutes=data.get("estimated_arrival_minutes")
        )

