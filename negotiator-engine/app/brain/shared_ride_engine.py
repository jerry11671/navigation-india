"""
Shared Ride Engine - Optimized Multi-Passenger Pooling

Implements the correct shared ride flow:
1. Multiple passengers share the same vehicle SIMULTANEOUSLY
2. OTP verification required at each passenger boarding
3. Optimized drop order minimizing P1 wait time
4. Payment collected at ride start (wallet deduction)
5. Driver payout based on subscription tier

Drop Order Optimization Rules:
- P1 (first passenger) should not wait excessively in car
- If P3 has a closer drop, prioritize to minimize overall journey
- Use weighted scoring: distance + wait_time_penalty
"""

from __future__ import annotations

import hashlib
import math
import random
import string
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field


class PassengerStatus(str, Enum):
    """Status of passenger in shared ride."""
    WAITING_PICKUP = "WAITING_PICKUP"
    OTP_PENDING = "OTP_PENDING"
    BOARDED = "BOARDED"
    DROPPED = "DROPPED"
    CANCELLED = "CANCELLED"


class PaymentStatus(str, Enum):
    """Payment status for passenger."""
    PENDING = "PENDING"
    COLLECTED = "COLLECTED"
    REFUNDED = "REFUNDED"
    FAILED = "FAILED"


class DriverSubscriptionTier(str, Enum):
    """Driver subscription tiers affecting payout timing."""
    BASIC = "BASIC"
    PREMIUM = "PREMIUM"
    ELITE = "ELITE"


class PayoutSpeed(str, Enum):
    """When driver receives payment."""
    INSTANT_ON_COMPLETE = "INSTANT_ON_COMPLETE"  # Premium/Elite: after each ride
    DAILY_MIDNIGHT = "DAILY_MIDNIGHT"  # Basic: 00:05am next day


@dataclass
class SharedRidePassenger:
    """A passenger in a shared ride."""
    passenger_id: str
    name: str
    phone: str
    
    pickup_lat: float
    pickup_lon: float
    pickup_address: str
    
    drop_lat: float
    drop_lon: float
    drop_address: str
    
    fare_amount: Decimal
    payment_status: PaymentStatus = PaymentStatus.PENDING
    
    boarding_otp: str = ""
    otp_verified: bool = False
    otp_generated_at: Optional[float] = None
    otp_verified_at: Optional[float] = None
    
    status: PassengerStatus = PassengerStatus.WAITING_PICKUP
    boarded_at: Optional[float] = None
    dropped_at: Optional[float] = None
    
    sequence_pickup: int = 0
    sequence_drop: int = 0
    
    estimated_wait_minutes: float = 0.0
    actual_wait_minutes: float = 0.0
    
    def generate_otp(self) -> str:
        """Generate 4-digit OTP for boarding verification."""
        self.boarding_otp = ''.join(random.choices(string.digits, k=4))
        self.otp_generated_at = time.time()
        self.status = PassengerStatus.OTP_PENDING
        return self.boarding_otp
    
    def verify_otp(self, entered_otp: str) -> bool:
        """Verify OTP entered by driver."""
        if not self.boarding_otp:
            return False
        
        if self.otp_generated_at and (time.time() - self.otp_generated_at) > 600:
            return False
        
        if entered_otp == self.boarding_otp:
            self.otp_verified = True
            self.otp_verified_at = time.time()
            self.status = PassengerStatus.BOARDED
            self.boarded_at = time.time()
            return True
        return False


@dataclass
class SharedRide:
    """
    A shared ride with multiple passengers.
    
    Flow:
    1. P1 books ride, driver accepts
    2. Payment collected from P1 wallet at ride start
    3. Driver picks up P1, verifies OTP
    4. P2 can join while P1 is in car (entanglement)
    5. Payment collected from P2 wallet
    6. Driver picks up P2, verifies OTP
    7. Optimized drop order computed
    8. Drop passengers in optimal order
    9. Driver payout based on subscription
    """
    ride_id: str
    driver_id: str
    driver_name: str
    vehicle_number: str
    vehicle_type: str
    
    driver_subscription: DriverSubscriptionTier = DriverSubscriptionTier.BASIC
    payout_speed: PayoutSpeed = PayoutSpeed.DAILY_MIDNIGHT
    
    passengers: List[SharedRidePassenger] = field(default_factory=list)
    
    max_passengers: int = 3
    
    current_lat: float = 0.0
    current_lon: float = 0.0
    
    ride_started_at: Optional[float] = None
    ride_completed_at: Optional[float] = None
    
    total_fare_collected: Decimal = Decimal("0")
    driver_earnings: Decimal = Decimal("0")
    platform_fee: Decimal = Decimal("0")
    
    optimized_route: List[Dict[str, Any]] = field(default_factory=list)
    
    def add_passenger(self, passenger: SharedRidePassenger) -> bool:
        """Add passenger to shared ride if capacity allows."""
        if len(self.passengers) >= self.max_passengers:
            return False
        
        passenger.generate_otp()
        passenger.sequence_pickup = len(self.passengers)
        self.passengers.append(passenger)
        self._recompute_drop_order()
        return True
    
    def collect_payment(self, passenger_id: str, wallet_balance: Decimal) -> Dict[str, Any]:
        """
        Collect payment from passenger wallet at ride start.
        
        Returns dict with success status and details.
        """
        passenger = self._get_passenger(passenger_id)
        if not passenger:
            return {"success": False, "error": "passenger_not_found"}
        
        if passenger.payment_status == PaymentStatus.COLLECTED:
            return {"success": True, "already_collected": True}
        
        if wallet_balance < passenger.fare_amount:
            shortfall = passenger.fare_amount - wallet_balance
            return {
                "success": False,
                "error": "insufficient_balance",
                "shortfall": float(shortfall),
                "action": "pull_funds_to_wallet",
            }
        
        passenger.payment_status = PaymentStatus.COLLECTED
        self.total_fare_collected += passenger.fare_amount
        
        return {
            "success": True,
            "amount_collected": float(passenger.fare_amount),
            "passenger_id": passenger_id,
        }
    
    def verify_boarding_otp(self, passenger_id: str, otp: str) -> Dict[str, Any]:
        """
        Verify OTP when passenger boards.
        
        Driver must verify OTP before passenger can board.
        """
        passenger = self._get_passenger(passenger_id)
        if not passenger:
            return {"success": False, "error": "passenger_not_found"}
        
        if passenger.payment_status != PaymentStatus.COLLECTED:
            return {"success": False, "error": "payment_not_collected"}
        
        if passenger.verify_otp(otp):
            self._update_wait_times()
            return {
                "success": True,
                "passenger_id": passenger_id,
                "passenger_name": passenger.name,
                "boarded_at": passenger.boarded_at,
                "next_action": self._get_next_action(),
            }
        
        return {"success": False, "error": "invalid_otp"}
    
    def start_ride(self) -> Dict[str, Any]:
        """Start the shared ride after first passenger boards."""
        boarded = [p for p in self.passengers if p.status == PassengerStatus.BOARDED]
        if not boarded:
            return {"success": False, "error": "no_passengers_boarded"}
        
        self.ride_started_at = time.time()
        self._recompute_drop_order()
        
        return {
            "success": True,
            "ride_id": self.ride_id,
            "started_at": self.ride_started_at,
            "passengers_boarded": len(boarded),
            "optimized_route": self.optimized_route,
        }
    
    def drop_passenger(self, passenger_id: str) -> Dict[str, Any]:
        """Mark passenger as dropped at their destination."""
        passenger = self._get_passenger(passenger_id)
        if not passenger:
            return {"success": False, "error": "passenger_not_found"}
        
        if passenger.status != PassengerStatus.BOARDED:
            return {"success": False, "error": "passenger_not_boarded"}
        
        passenger.status = PassengerStatus.DROPPED
        passenger.dropped_at = time.time()
        
        remaining = [p for p in self.passengers if p.status == PassengerStatus.BOARDED]
        
        if not remaining:
            return self._complete_ride()
        
        self._recompute_drop_order()
        
        return {
            "success": True,
            "passenger_id": passenger_id,
            "dropped_at": passenger.dropped_at,
            "remaining_passengers": len(remaining),
            "next_stop": self.optimized_route[0] if self.optimized_route else None,
        }
    
    def _complete_ride(self) -> Dict[str, Any]:
        """Complete the ride and process driver payout."""
        self.ride_completed_at = time.time()
        
        platform_rate = Decimal("0.15")
        self.platform_fee = (self.total_fare_collected * platform_rate).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        self.driver_earnings = self.total_fare_collected - self.platform_fee
        
        payout_result = self._process_driver_payout()
        
        return {
            "success": True,
            "ride_completed": True,
            "ride_id": self.ride_id,
            "completed_at": self.ride_completed_at,
            "total_fare": float(self.total_fare_collected),
            "platform_fee": float(self.platform_fee),
            "driver_earnings": float(self.driver_earnings),
            "payout": payout_result,
            "passengers_served": len([p for p in self.passengers if p.status == PassengerStatus.DROPPED]),
        }
    
    def _process_driver_payout(self) -> Dict[str, Any]:
        """
        Process driver payout based on subscription tier.
        
        Premium/Elite: Immediate credit after ride completion
        Basic: Held until 00:05am, requires logout 11:30pm-00:05am
        """
        if self.driver_subscription in (DriverSubscriptionTier.PREMIUM, DriverSubscriptionTier.ELITE):
            return {
                "payout_speed": PayoutSpeed.INSTANT_ON_COMPLETE.value,
                "credited_immediately": True,
                "amount": float(self.driver_earnings),
                "credited_at": time.time(),
            }
        
        return {
            "payout_speed": PayoutSpeed.DAILY_MIDNIGHT.value,
            "credited_immediately": False,
            "amount": float(self.driver_earnings),
            "scheduled_at": "00:05:00",
            "requires_logout": True,
            "logout_window": {"start": "23:30:00", "end": "00:05:00"},
            "logout_duration_minutes": 35,
        }
    
    def _recompute_drop_order(self) -> None:
        """
        Recompute optimal drop order.
        
        Optimization rules:
        1. P1 should not wait excessively (weight: 1.5x)
        2. Prefer closer drops to minimize journey
        3. If P3 drop is much closer, prioritize it
        4. Balance fairness with efficiency
        """
        boarded = [p for p in self.passengers if p.status == PassengerStatus.BOARDED]
        if not boarded:
            self.optimized_route = []
            return
        
        scored_passengers = []
        for i, p in enumerate(boarded):
            distance_to_drop = self._haversine_km(
                self.current_lat, self.current_lon,
                p.drop_lat, p.drop_lon
            )
            
            wait_time = 0.0
            if p.boarded_at:
                wait_time = (time.time() - p.boarded_at) / 60.0
            
            wait_penalty = wait_time * 0.1
            if i == 0:
                wait_penalty *= 1.5
            
            score = distance_to_drop + wait_penalty
            
            scored_passengers.append((score, p))
        
        scored_passengers.sort(key=lambda x: x[0])
        
        self.optimized_route = []
        for i, (score, p) in enumerate(scored_passengers):
            p.sequence_drop = i
            self.optimized_route.append({
                "sequence": i,
                "type": "dropoff",
                "passenger_id": p.passenger_id,
                "passenger_name": p.name,
                "lat": p.drop_lat,
                "lon": p.drop_lon,
                "address": p.drop_address,
                "distance_km": self._haversine_km(
                    self.current_lat, self.current_lon,
                    p.drop_lat, p.drop_lon
                ),
                "estimated_wait_minutes": p.actual_wait_minutes,
            })
    
    def _update_wait_times(self) -> None:
        """Update actual wait times for boarded passengers."""
        for p in self.passengers:
            if p.status == PassengerStatus.BOARDED and p.boarded_at:
                p.actual_wait_minutes = (time.time() - p.boarded_at) / 60.0
    
    def _get_passenger(self, passenger_id: str) -> Optional[SharedRidePassenger]:
        """Get passenger by ID."""
        for p in self.passengers:
            if p.passenger_id == passenger_id:
                return p
        return None
    
    def _get_next_action(self) -> Dict[str, Any]:
        """Get next action for driver."""
        waiting_pickup = [p for p in self.passengers if p.status == PassengerStatus.WAITING_PICKUP]
        otp_pending = [p for p in self.passengers if p.status == PassengerStatus.OTP_PENDING]
        boarded = [p for p in self.passengers if p.status == PassengerStatus.BOARDED]
        
        if otp_pending:
            p = otp_pending[0]
            return {
                "action": "pickup_passenger",
                "passenger_id": p.passenger_id,
                "passenger_name": p.name,
                "pickup_address": p.pickup_address,
                "lat": p.pickup_lat,
                "lon": p.pickup_lon,
            }
        
        if boarded and self.optimized_route:
            next_drop = self.optimized_route[0]
            return {
                "action": "drop_passenger",
                "passenger_id": next_drop["passenger_id"],
                "passenger_name": next_drop["passenger_name"],
                "drop_address": next_drop["address"],
                "lat": next_drop["lat"],
                "lon": next_drop["lon"],
            }
        
        return {"action": "wait_for_passengers"}
    
    def _haversine_km(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate distance in km using Haversine formula."""
        r = 6371.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lam = math.radians(lon2 - lon1)
        a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
        return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


def compute_optimal_shared_drop_order(
    driver_lat: float,
    driver_lon: float,
    passengers: List[Dict[str, Any]],
    max_p1_wait_minutes: float = 15.0,
) -> List[Dict[str, Any]]:
    """
    Compute optimal drop order for shared ride passengers.
    
    Algorithm:
    1. Calculate distance to each drop point
    2. Apply wait time penalty (P1 gets 1.5x weight)
    3. If any passenger exceeds max wait, prioritize them
    4. Sort by weighted score
    
    Args:
        driver_lat: Current driver latitude
        driver_lon: Current driver longitude
        passengers: List of passenger dicts with drop coords and board time
        max_p1_wait_minutes: Maximum acceptable wait for first passenger
        
    Returns:
        Ordered list of passengers for drop sequence
    """
    def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lam = math.radians(lon2 - lon1)
        a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
        return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))
    
    scored = []
    current_time = time.time()
    
    for i, p in enumerate(passengers):
        drop_lat = float(p.get("drop_lat", 0))
        drop_lon = float(p.get("drop_lon", 0))
        boarded_at = p.get("boarded_at", current_time)
        
        distance = haversine_km(driver_lat, driver_lon, drop_lat, drop_lon)
        
        wait_minutes = (current_time - boarded_at) / 60.0 if boarded_at else 0
        
        wait_penalty = wait_minutes * 0.1
        if i == 0:
            wait_penalty *= 1.5
        
        if wait_minutes > max_p1_wait_minutes and i == 0:
            score = -1000
        else:
            score = distance + wait_penalty
        
        scored.append({
            **p,
            "drop_sequence": 0,
            "distance_km": distance,
            "wait_minutes": wait_minutes,
            "score": score,
        })
    
    scored.sort(key=lambda x: x["score"])
    
    for i, p in enumerate(scored):
        p["drop_sequence"] = i
    
    return scored
