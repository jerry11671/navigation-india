"""
Booking Timeout & Concurrent Booking Prevention - Level 2100

Features:
- Automatic booking timeout (10 minutes for driver search)
- Smart booking limits:
  - 2 passenger rides max (sequential, each after previous confirmed)
  - 1 cargo ride max (can be booked alongside passenger rides)
  - New booking only after previous is CONFIRMED (driver assigned)
- Background job for stale booking cleanup
- Graceful degradation handling

Booking Rules:
- User can have max 2 PASSENGER bookings + 1 CARGO booking active
- Each new booking requires previous booking of same type to be CONFIRMED
- CONFIRMED = driver_assigned, driver_en_route, in_progress, or completed
- PENDING = pending, searching_driver (cannot book another of same type)
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import uuid4


class BookingStatus(str, Enum):
    PENDING = "pending"
    SEARCHING_DRIVER = "searching_driver"
    DRIVER_ASSIGNED = "driver_assigned"
    DRIVER_EN_ROUTE = "driver_en_route"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"
    FAILED = "failed"


# Statuses that count as "active" bookings
ACTIVE_STATUSES = {
    BookingStatus.PENDING,
    BookingStatus.SEARCHING_DRIVER,
    BookingStatus.DRIVER_ASSIGNED,
    BookingStatus.DRIVER_EN_ROUTE,
    BookingStatus.IN_PROGRESS,
}

# Statuses where booking is CONFIRMED (driver accepted)
# User can book another ride only after reaching this status
CONFIRMED_STATUSES = {
    BookingStatus.DRIVER_ASSIGNED,
    BookingStatus.DRIVER_EN_ROUTE,
    BookingStatus.IN_PROGRESS,
}

# Statuses where booking is still PENDING (waiting for driver)
# Cannot book another ride of same type while in this status
PENDING_STATUSES = {
    BookingStatus.PENDING,
    BookingStatus.SEARCHING_DRIVER,
}

# Booking type classification
class BookingType(str, Enum):
    PASSENGER = "passenger"           # Phase 1, 2, 4, 5 (non-cargo) - Blue theme
    CARGO = "cargo"                   # Phase 3 only (cargo without passenger) - Orange theme
    PASSENGER_WITH_CARGO = "passenger_with_cargo"  # Passenger traveling with cargo - Purple theme


# Maximum bookings per type
MAX_PASSENGER_BOOKINGS = 2      # Can have up to 2 passenger rides
MAX_CARGO_BOOKINGS = 1          # Can have 1 cargo-only delivery
MAX_PASSENGER_CARGO_BOOKINGS = 1  # Can have 1 passenger+cargo combined ride

# Color themes for UI (hex colors)
BOOKING_TYPE_COLORS = {
    BookingType.PASSENGER: {
        "primary": "#2196F3",      # Blue
        "secondary": "#BBDEFB",    # Light Blue
        "accent": "#1565C0",       # Dark Blue
        "gradient_start": "#42A5F5",
        "gradient_end": "#1976D2",
        "icon": "directions_car",
    },
    BookingType.CARGO: {
        "primary": "#FF9800",      # Orange
        "secondary": "#FFE0B2",    # Light Orange
        "accent": "#E65100",       # Dark Orange
        "gradient_start": "#FFA726",
        "gradient_end": "#F57C00",
        "icon": "local_shipping",
    },
    BookingType.PASSENGER_WITH_CARGO: {
        "primary": "#9C27B0",      # Purple
        "secondary": "#E1BEE7",    # Light Purple
        "accent": "#6A1B9A",       # Dark Purple
        "gradient_start": "#AB47BC",
        "gradient_end": "#7B1FA2",
        "icon": "airport_shuttle",
    },
}

# Timeout configurations (seconds)
TIMEOUT_CONFIG = {
    BookingStatus.PENDING: 300,           # 5 minutes to confirm
    BookingStatus.SEARCHING_DRIVER: 600,  # 10 minutes to find driver
    BookingStatus.DRIVER_ASSIGNED: 900,   # 15 minutes for driver to arrive
    BookingStatus.DRIVER_EN_ROUTE: 3600,  # 1 hour max en route
}


@dataclass
class BookingTimeout:
    booking_id: str
    status: BookingStatus
    created_at: datetime
    timeout_at: datetime
    user_id: str
    booking_type: BookingType = BookingType.PASSENGER
    vehicle_phase: int = 1
    
    is_expired: bool = False
    expired_at: Optional[datetime] = None
    
    def check_expired(self) -> bool:
        if datetime.utcnow() > self.timeout_at:
            self.is_expired = True
            self.expired_at = datetime.utcnow()
            return True
        return False
    
    def time_remaining_seconds(self) -> int:
        delta = self.timeout_at - datetime.utcnow()
        return max(0, int(delta.total_seconds()))


class BookingTimeoutEngine:
    """
    Booking Timeout Management
    
    Handles:
    - Automatic timeout for stale bookings
    - Concurrent booking prevention
    - Background cleanup jobs
    """
    
    def __init__(self, redis_client=None, notification_service=None):
        self.redis = redis_client
        self.notifications = notification_service
        
        # In-memory stores
        self._timeouts: Dict[str, BookingTimeout] = {}
        self._user_active_bookings: Dict[str, Set[str]] = {}
        
        # Background task
        self._cleanup_task: Optional[asyncio.Task] = None
    
    async def start_background_cleanup(self):
        """Start background cleanup task"""
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    async def _cleanup_loop(self):
        """Background loop to check for expired bookings"""
        while True:
            await asyncio.sleep(30)  # Check every 30 seconds
            await self._check_expired_bookings()
    
    async def _check_expired_bookings(self):
        """Check and handle expired bookings"""
        now = datetime.utcnow()
        expired = []
        
        for booking_id, timeout in list(self._timeouts.items()):
            if timeout.check_expired():
                expired.append(timeout)
        
        for timeout in expired:
            await self._handle_timeout(timeout)
    
    async def _handle_timeout(self, timeout: BookingTimeout):
        """Handle a timed-out booking"""
        # Remove from active tracking
        if timeout.user_id in self._user_active_bookings:
            self._user_active_bookings[timeout.user_id].discard(timeout.booking_id)
        
        # Update status
        timeout.is_expired = True
        timeout.expired_at = datetime.utcnow()
        
        # Notify user
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=timeout.user_id,
                    user_type="customer",
                    notification_type="booking_timeout",
                    title="Booking Timed Out",
                    body=f"Your booking could not find a driver within the time limit. Please try again.",
                    priority="high",
                    action_data={"booking_id": timeout.booking_id},
                )
            )
        
        # TODO: Trigger refund if payment was made
    
    # =========================================================================
    # CONCURRENT BOOKING PREVENTION
    # =========================================================================
    
    async def check_can_create_booking(
        self, 
        user_id: str,
        booking_type: BookingType = BookingType.PASSENGER,
        vehicle_phase: int = 1,
    ) -> Dict[str, Any]:
        """
        Check if user can create a new booking
        
        Rules:
        - Max 2 PASSENGER bookings active at a time
        - Max 1 CARGO booking active at a time
        - Max 1 PASSENGER_WITH_CARGO booking active at a time
        - New booking only allowed after previous booking of SAME TYPE is CONFIRMED
        - CONFIRMED = driver_assigned, driver_en_route, in_progress
        - Cannot book if any booking of same type is in PENDING status
        
        Edge Cases Handled:
        1. User has 0 bookings -> Can book any type
        2. User has 1 passenger booking PENDING -> Cannot book another passenger, CAN book cargo
        3. User has 1 passenger booking CONFIRMED -> Can book 2nd passenger
        4. User has 2 passenger bookings (both CONFIRMED) -> Cannot book 3rd passenger
        5. User has 1 cargo booking PENDING -> Cannot book another cargo, CAN book passenger
        6. User has 1 cargo booking CONFIRMED -> Cannot book another cargo (max 1)
        7. User has passenger+cargo booking PENDING -> Cannot book another passenger+cargo
        8. User has passenger+cargo booking CONFIRMED -> Cannot book another (max 1)
        9. Different types are independent - passenger pending doesn't block cargo
        """
        active_bookings = self._user_active_bookings.get(user_id, set())
        
        # Categorize active bookings by type and status
        passenger_pending = []
        passenger_confirmed = []
        cargo_pending = []
        cargo_confirmed = []
        passenger_cargo_pending = []
        passenger_cargo_confirmed = []
        
        for booking_id in active_bookings:
            timeout = self._timeouts.get(booking_id)
            if not timeout or timeout.is_expired:
                continue
            if timeout.status not in ACTIVE_STATUSES:
                continue
            
            if timeout.booking_type == BookingType.CARGO:
                if timeout.status in PENDING_STATUSES:
                    cargo_pending.append(booking_id)
                elif timeout.status in CONFIRMED_STATUSES:
                    cargo_confirmed.append(booking_id)
            elif timeout.booking_type == BookingType.PASSENGER_WITH_CARGO:
                if timeout.status in PENDING_STATUSES:
                    passenger_cargo_pending.append(booking_id)
                elif timeout.status in CONFIRMED_STATUSES:
                    passenger_cargo_confirmed.append(booking_id)
            else:  # PASSENGER
                if timeout.status in PENDING_STATUSES:
                    passenger_pending.append(booking_id)
                elif timeout.status in CONFIRMED_STATUSES:
                    passenger_confirmed.append(booking_id)
        
        # Check based on requested booking type
        if booking_type == BookingType.CARGO:
            # Rule: Max 1 cargo booking
            total_cargo = len(cargo_pending) + len(cargo_confirmed)
            if total_cargo >= MAX_CARGO_BOOKINGS:
                return {
                    "can_create": False,
                    "reason": "max_cargo_bookings_reached",
                    "active_booking_ids": cargo_pending + cargo_confirmed,
                    "message": f"You already have {total_cargo} cargo booking(s). Maximum allowed is {MAX_CARGO_BOOKINGS}.",
                }
            
            # Rule: Cannot book cargo if another cargo is pending
            if cargo_pending:
                return {
                    "can_create": False,
                    "reason": "cargo_booking_pending",
                    "active_booking_ids": cargo_pending,
                    "message": "Please wait for your current cargo booking to be confirmed before booking another.",
                }
        
        elif booking_type == BookingType.PASSENGER_WITH_CARGO:
            # Rule: Max 1 passenger+cargo booking
            total_passenger_cargo = len(passenger_cargo_pending) + len(passenger_cargo_confirmed)
            if total_passenger_cargo >= MAX_PASSENGER_CARGO_BOOKINGS:
                return {
                    "can_create": False,
                    "reason": "max_passenger_cargo_bookings_reached",
                    "active_booking_ids": passenger_cargo_pending + passenger_cargo_confirmed,
                    "message": f"You already have {total_passenger_cargo} passenger+cargo booking(s). Maximum allowed is {MAX_PASSENGER_CARGO_BOOKINGS}.",
                }
            
            # Rule: Cannot book passenger+cargo if another is pending
            if passenger_cargo_pending:
                return {
                    "can_create": False,
                    "reason": "passenger_cargo_booking_pending",
                    "active_booking_ids": passenger_cargo_pending,
                    "message": "Please wait for your current passenger+cargo booking to be confirmed before booking another.",
                }
        
        else:  # PASSENGER
            # Rule: Max 2 passenger bookings
            total_passenger = len(passenger_pending) + len(passenger_confirmed)
            if total_passenger >= MAX_PASSENGER_BOOKINGS:
                return {
                    "can_create": False,
                    "reason": "max_passenger_bookings_reached",
                    "active_booking_ids": passenger_pending + passenger_confirmed,
                    "message": f"You already have {total_passenger} passenger booking(s). Maximum allowed is {MAX_PASSENGER_BOOKINGS}.",
                }
            
            # Rule: Cannot book passenger if another passenger is pending
            if passenger_pending:
                return {
                    "can_create": False,
                    "reason": "passenger_booking_pending",
                    "active_booking_ids": passenger_pending,
                    "message": "Please wait for your current ride to be confirmed (driver assigned) before booking another.",
                }
        
        return {
            "can_create": True,
            "reason": None,
            "active_booking_ids": [],
            "message": None,
            "current_passenger_count": len(passenger_pending) + len(passenger_confirmed),
            "current_cargo_count": len(cargo_pending) + len(cargo_confirmed),
            "current_passenger_cargo_count": len(passenger_cargo_pending) + len(passenger_cargo_confirmed),
        }
    
    async def get_user_booking_summary(self, user_id: str) -> Dict[str, Any]:
        """
        Get a summary of user's active bookings for UI display
        
        Returns booking counts, status, and color themes for each type
        """
        active_bookings = self._user_active_bookings.get(user_id, set())
        
        passenger_bookings = []
        cargo_bookings = []
        passenger_cargo_bookings = []
        
        for booking_id in active_bookings:
            timeout = self._timeouts.get(booking_id)
            if not timeout or timeout.is_expired:
                continue
            if timeout.status not in ACTIVE_STATUSES:
                continue
            
            booking_info = {
                "booking_id": timeout.booking_id,
                "status": timeout.status.value,
                "is_confirmed": timeout.status in CONFIRMED_STATUSES,
                "is_pending": timeout.status in PENDING_STATUSES,
                "created_at": timeout.created_at.isoformat(),
                "timeout_at": timeout.timeout_at.isoformat(),
                "time_remaining_seconds": timeout.time_remaining_seconds(),
            }
            
            if timeout.booking_type == BookingType.CARGO:
                cargo_bookings.append(booking_info)
            elif timeout.booking_type == BookingType.PASSENGER_WITH_CARGO:
                passenger_cargo_bookings.append(booking_info)
            else:
                passenger_bookings.append(booking_info)
        
        return {
            "user_id": user_id,
            "passenger": {
                "bookings": passenger_bookings,
                "count": len(passenger_bookings),
                "max_allowed": MAX_PASSENGER_BOOKINGS,
                "can_book_more": len(passenger_bookings) < MAX_PASSENGER_BOOKINGS and not any(
                    b["is_pending"] for b in passenger_bookings
                ),
                "has_pending": any(b["is_pending"] for b in passenger_bookings),
                "theme": BOOKING_TYPE_COLORS[BookingType.PASSENGER],
            },
            "cargo": {
                "bookings": cargo_bookings,
                "count": len(cargo_bookings),
                "max_allowed": MAX_CARGO_BOOKINGS,
                "can_book_more": len(cargo_bookings) < MAX_CARGO_BOOKINGS and not any(
                    b["is_pending"] for b in cargo_bookings
                ),
                "has_pending": any(b["is_pending"] for b in cargo_bookings),
                "theme": BOOKING_TYPE_COLORS[BookingType.CARGO],
            },
            "passenger_with_cargo": {
                "bookings": passenger_cargo_bookings,
                "count": len(passenger_cargo_bookings),
                "max_allowed": MAX_PASSENGER_CARGO_BOOKINGS,
                "can_book_more": len(passenger_cargo_bookings) < MAX_PASSENGER_CARGO_BOOKINGS and not any(
                    b["is_pending"] for b in passenger_cargo_bookings
                ),
                "has_pending": any(b["is_pending"] for b in passenger_cargo_bookings),
                "theme": BOOKING_TYPE_COLORS[BookingType.PASSENGER_WITH_CARGO],
            },
            "total_active": len(passenger_bookings) + len(cargo_bookings) + len(passenger_cargo_bookings),
        }
    
    async def register_booking(
        self,
        booking_id: str,
        user_id: str,
        status: BookingStatus = BookingStatus.PENDING,
        booking_type: BookingType = BookingType.PASSENGER,
        vehicle_phase: int = 1,
    ) -> BookingTimeout:
        """Register a new booking for timeout tracking"""
        # Check concurrent booking with type awareness
        check = await self.check_can_create_booking(user_id, booking_type, vehicle_phase)
        if not check["can_create"]:
            raise ValueError(check["message"])
        
        timeout_seconds = TIMEOUT_CONFIG.get(status, 600)
        now = datetime.utcnow()
        
        timeout = BookingTimeout(
            booking_id=booking_id,
            status=status,
            created_at=now,
            timeout_at=now + timedelta(seconds=timeout_seconds),
            user_id=user_id,
            booking_type=booking_type,
            vehicle_phase=vehicle_phase,
        )
        
        self._timeouts[booking_id] = timeout
        
        # Track user's active bookings
        if user_id not in self._user_active_bookings:
            self._user_active_bookings[user_id] = set()
        self._user_active_bookings[user_id].add(booking_id)
        
        # Store in Redis for distributed access
        if self.redis:
            await self.redis.setex(
                f"booking_timeout:{booking_id}",
                timeout_seconds + 60,  # Extra buffer
                f"{user_id}:{status.value}:{timeout.timeout_at.isoformat()}"
            )
            await self.redis.sadd(f"user_active_bookings:{user_id}", booking_id)
        
        return timeout
    
    async def update_booking_status(
        self,
        booking_id: str,
        new_status: BookingStatus,
    ) -> Optional[BookingTimeout]:
        """Update booking status and reset timeout"""
        timeout = self._timeouts.get(booking_id)
        if not timeout:
            return None
        
        timeout.status = new_status
        
        # Reset timeout based on new status
        if new_status in TIMEOUT_CONFIG:
            timeout.timeout_at = datetime.utcnow() + timedelta(
                seconds=TIMEOUT_CONFIG[new_status]
            )
        
        # If completed/cancelled, remove from active tracking
        if new_status in {BookingStatus.COMPLETED, BookingStatus.CANCELLED, BookingStatus.TIMED_OUT}:
            if timeout.user_id in self._user_active_bookings:
                self._user_active_bookings[timeout.user_id].discard(booking_id)
            
            if self.redis:
                await self.redis.srem(f"user_active_bookings:{timeout.user_id}", booking_id)
        
        return timeout
    
    async def get_booking_timeout(self, booking_id: str) -> Optional[BookingTimeout]:
        """Get timeout info for a booking"""
        return self._timeouts.get(booking_id)
    
    async def get_user_active_bookings(self, user_id: str) -> List[str]:
        """Get all active booking IDs for a user"""
        return list(self._user_active_bookings.get(user_id, set()))
    
    async def cancel_booking(self, booking_id: str) -> bool:
        """Cancel a booking and remove from tracking"""
        timeout = self._timeouts.get(booking_id)
        if not timeout:
            return False
        
        await self.update_booking_status(booking_id, BookingStatus.CANCELLED)
        return True
    
    async def extend_timeout(
        self,
        booking_id: str,
        additional_seconds: int,
    ) -> Optional[BookingTimeout]:
        """Extend timeout for a booking (e.g., driver delayed)"""
        timeout = self._timeouts.get(booking_id)
        if not timeout:
            return None
        
        timeout.timeout_at += timedelta(seconds=additional_seconds)
        return timeout


# =============================================================================
# GRACEFUL DEGRADATION
# =============================================================================

class CircuitState(str, Enum):
    CLOSED = "closed"      # Normal operation
    OPEN = "open"          # Failing, reject requests
    HALF_OPEN = "half_open"  # Testing if recovered


@dataclass
class CircuitBreaker:
    """Circuit breaker for external service calls"""
    name: str
    failure_threshold: int = 5
    recovery_timeout_seconds: int = 30
    
    state: CircuitState = CircuitState.CLOSED
    failure_count: int = 0
    last_failure_time: Optional[datetime] = None
    last_success_time: Optional[datetime] = None
    
    def record_success(self):
        self.failure_count = 0
        self.state = CircuitState.CLOSED
        self.last_success_time = datetime.utcnow()
    
    def record_failure(self):
        self.failure_count += 1
        self.last_failure_time = datetime.utcnow()
        
        if self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN
    
    def can_execute(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        
        if self.state == CircuitState.OPEN:
            # Check if recovery timeout has passed
            if self.last_failure_time:
                elapsed = (datetime.utcnow() - self.last_failure_time).total_seconds()
                if elapsed >= self.recovery_timeout_seconds:
                    self.state = CircuitState.HALF_OPEN
                    return True
            return False
        
        # HALF_OPEN: allow one request to test
        return True


class GracefulDegradationEngine:
    """
    Graceful degradation for external services
    
    Handles:
    - Circuit breakers for external APIs
    - Fallback responses
    - Service health tracking
    """
    
    def __init__(self):
        self._circuits: Dict[str, CircuitBreaker] = {}
        self._fallbacks: Dict[str, Callable] = {}
    
    def register_service(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: int = 30,
        fallback: Optional[Callable] = None,
    ):
        """Register a service with circuit breaker"""
        self._circuits[name] = CircuitBreaker(
            name=name,
            failure_threshold=failure_threshold,
            recovery_timeout_seconds=recovery_timeout,
        )
        if fallback:
            self._fallbacks[name] = fallback
    
    async def execute(
        self,
        service_name: str,
        operation: Callable,
        *args,
        **kwargs,
    ) -> Any:
        """Execute operation with circuit breaker protection"""
        circuit = self._circuits.get(service_name)
        if not circuit:
            # No circuit breaker, execute directly
            return await operation(*args, **kwargs)
        
        if not circuit.can_execute():
            # Circuit is open, use fallback
            fallback = self._fallbacks.get(service_name)
            if fallback:
                return await fallback(*args, **kwargs)
            raise Exception(f"Service {service_name} is unavailable")
        
        try:
            result = await operation(*args, **kwargs)
            circuit.record_success()
            return result
        except Exception as e:
            circuit.record_failure()
            
            # Try fallback
            fallback = self._fallbacks.get(service_name)
            if fallback:
                return await fallback(*args, **kwargs)
            raise
    
    def get_service_health(self) -> Dict[str, Dict]:
        """Get health status of all services"""
        return {
            name: {
                "state": circuit.state.value,
                "failure_count": circuit.failure_count,
                "last_failure": circuit.last_failure_time.isoformat() if circuit.last_failure_time else None,
                "last_success": circuit.last_success_time.isoformat() if circuit.last_success_time else None,
            }
            for name, circuit in self._circuits.items()
        }


# Global instances
_timeout_engine: Optional[BookingTimeoutEngine] = None
_degradation_engine: Optional[GracefulDegradationEngine] = None


async def get_timeout_engine(redis_client=None, notification_service=None) -> BookingTimeoutEngine:
    global _timeout_engine
    if not _timeout_engine:
        _timeout_engine = BookingTimeoutEngine(redis_client, notification_service)
        await _timeout_engine.start_background_cleanup()
    return _timeout_engine


def get_degradation_engine() -> GracefulDegradationEngine:
    global _degradation_engine
    if not _degradation_engine:
        _degradation_engine = GracefulDegradationEngine()
        
        # Register common services
        _degradation_engine.register_service("razorpay", failure_threshold=3, recovery_timeout=60)
        _degradation_engine.register_service("zoho", failure_threshold=5, recovery_timeout=120)
        _degradation_engine.register_service("maps", failure_threshold=3, recovery_timeout=30)
        _degradation_engine.register_service("fcm", failure_threshold=5, recovery_timeout=60)
    
    return _degradation_engine
