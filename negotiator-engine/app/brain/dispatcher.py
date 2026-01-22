"""
Entanglement Engine - Quantum Matching for Shared Rides

Implements Route Superposition logic:
- Finds optimal vehicle matches considering shared ride opportunities
- Computes detour impact and profit implications
- Maximizes seat utilization while maintaining service quality

Match Types:
- PRIVATE: Exclusive ride, full vehicle capacity reserved
- SHARED: Entangled ride, co-riding with existing passengers
- NO_MATCH: No suitable vehicle found
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from app.brain.registry import (
    VehicleState,
    VehicleStatus,
    VehicleCapacity,
    can_entangle,
    compute_optimal_stop_sequence,
)
from app.brain.schemas import (
    RiderProfile,
    DriverProfile,
    RideContext,
    MatchResult,
)
from app.brain.pricing_quantum import (
    calculate_efficiency_dividend,
    format_dividend_notification,
    DividendContext,
    DividendResult,
)
from app.core.connections import ConnectionManager
from app.core.events import EVENT_WALLET_CREDIT
from app.core.nervous_system import EventProducer


class MatchType(str, Enum):
    PRIVATE = "PRIVATE"
    SHARED = "SHARED"
    NO_MATCH = "NO_MATCH"


@dataclass
class MatchCandidate:
    """Candidate vehicle for matching."""
    vehicle: VehicleState
    driver: Optional[DriverProfile] = None
    distance_km: float = 0.0
    eta_min: float = 0.0
    detour_km: float = 0.0
    detour_percent: float = 0.0
    match_type: MatchType = MatchType.PRIVATE
    score: float = 0.0
    co_riders: List[str] = field(default_factory=list)


class QuantumDispatcher:
    """
    Quantum matching engine for ride dispatch.
    
    Implements multi-objective optimization:
    1. Capacity utilization (fill seats)
    2. Detour minimization (rider experience)
    3. Profit maximization (platform margin)
    4. Driver fairness (earnings distribution)
    """
    
    MAX_DETOUR_PERCENT = 15.0
    MAX_ETA_MIN = 15.0
    MIN_PROFIT_MARGIN = 0.10
    SHARED_RIDER_DISCOUNT = 0.30
    SHARED_DRIVER_BONUS = 0.30
    
    WEIGHT_DISTANCE = 0.25
    WEIGHT_ETA = 0.30
    WEIGHT_CAPACITY = 0.20
    WEIGHT_DRIVER_SCORE = 0.15
    WEIGHT_PROFIT = 0.10
    
    def __init__(
        self,
        max_detour_percent: float = MAX_DETOUR_PERCENT,
        max_eta_min: float = MAX_ETA_MIN,
        min_profit_margin: float = MIN_PROFIT_MARGIN,
    ):
        self.max_detour_percent = max_detour_percent
        self.max_eta_min = max_eta_min
        self.min_profit_margin = min_profit_margin
    
    def find_quantum_match(
        self,
        rider: RiderProfile,
        context: RideContext,
        available_vehicles: List[VehicleState],
        driver_profiles: Optional[Dict[str, DriverProfile]] = None,
    ) -> MatchResult:
        """
        Find optimal match using quantum superposition logic.
        
        Algorithm:
        1. Filter vehicles by basic eligibility
        2. Score PARTIAL vehicles for shared ride potential
        3. Score AVAILABLE vehicles for private rides
        4. Return best match (prefer shared if profitable)
        
        Args:
            rider: Rider profile with preferences
            context: Ride context (origin, dest, constraints)
            available_vehicles: List of candidate vehicles
            driver_profiles: Optional driver profiles for scoring
            
        Returns:
            MatchResult with match type and details
        """
        if not available_vehicles:
            return MatchResult(
                match_type=MatchType.NO_MATCH.value,
                reason="no_vehicles_available",
            )
        
        driver_profiles = driver_profiles or {}
        requested_seats = context.requested_seats
        
        shared_candidates: List[MatchCandidate] = []
        private_candidates: List[MatchCandidate] = []
        
        for vehicle in available_vehicles:
            distance_km = self._haversine_km(
                context.origin_lat, context.origin_lon,
                vehicle.lat, vehicle.lon,
            )
            
            eta_min = self._estimate_eta(distance_km, vehicle.speed_kmh)
            
            if eta_min > self.max_eta_min:
                continue
            
            driver = driver_profiles.get(vehicle.driver_id)
            
            if vehicle.status == VehicleStatus.PARTIAL and rider.accepts_shared_rides and context.allow_shared:
                if can_entangle(vehicle, requested_seats):
                    detour_km, detour_pct = self._compute_detour(
                        vehicle, context.origin_lat, context.origin_lon,
                        context.dest_lat, context.dest_lon,
                    )
                    
                    if detour_pct <= min(self.max_detour_percent, rider.max_detour_percent):
                        candidate = MatchCandidate(
                            vehicle=vehicle,
                            driver=driver,
                            distance_km=distance_km,
                            eta_min=eta_min,
                            detour_km=detour_km,
                            detour_percent=detour_pct,
                            match_type=MatchType.SHARED,
                            co_riders=[s.get("rider_id", "") for s in vehicle.current_stops if s.get("stop_type") == "pickup"],
                        )
                        candidate.score = self._score_shared_candidate(candidate, rider, context)
                        shared_candidates.append(candidate)
            
            elif vehicle.status == VehicleStatus.AVAILABLE:
                if vehicle.can_accept_passengers(requested_seats):
                    candidate = MatchCandidate(
                        vehicle=vehicle,
                        driver=driver,
                        distance_km=distance_km,
                        eta_min=eta_min,
                        match_type=MatchType.PRIVATE,
                    )
                    candidate.score = self._score_private_candidate(candidate, rider, context)
                    private_candidates.append(candidate)
        
        best_shared = max(shared_candidates, key=lambda c: c.score) if shared_candidates else None
        best_private = max(private_candidates, key=lambda c: c.score) if private_candidates else None
        
        winner = self._select_winner(best_shared, best_private, rider, context)
        
        if winner is None:
            return MatchResult(
                match_type=MatchType.NO_MATCH.value,
                reason="no_eligible_vehicles",
            )
        
        return MatchResult(
            match_type=winner.match_type.value,
            driver_id=winner.vehicle.driver_id,
            vehicle_type=winner.vehicle.vehicle_type.value,
            available_seats=winner.vehicle.available_seats(),
            detour_percent=winner.detour_percent,
            eta_min=winner.eta_min,
            confidence_score=winner.score,
            reason="optimal_match",
            co_riders=winner.co_riders,
        )
    
    def _score_shared_candidate(
        self,
        candidate: MatchCandidate,
        rider: RiderProfile,
        context: RideContext,
    ) -> float:
        """
        Score a shared ride candidate.
        
        Higher score = better match. Factors:
        - Lower distance/ETA = better
        - Lower detour = better
        - Higher capacity utilization = better
        - Higher driver rating = better
        """
        distance_score = 1.0 - min(candidate.distance_km / 10.0, 1.0)
        eta_score = 1.0 - min(candidate.eta_min / self.max_eta_min, 1.0)
        detour_score = 1.0 - min(candidate.detour_percent / self.max_detour_percent, 1.0)
        
        vehicle = candidate.vehicle
        utilization = (vehicle.current_passengers + context.requested_seats) / vehicle.max_capacity
        capacity_score = utilization
        
        driver_score = 0.8
        if candidate.driver:
            driver_score = (candidate.driver.avg_rating - 1.0) / 4.0 * 0.5
            driver_score += (1.0 - candidate.driver.cancellation_rate_7d) * 0.3
            driver_score += candidate.driver.acceptance_rate_7d * 0.2
        
        profit_bonus = 0.15
        
        score = (
            self.WEIGHT_DISTANCE * distance_score +
            self.WEIGHT_ETA * eta_score +
            self.WEIGHT_CAPACITY * capacity_score +
            self.WEIGHT_DRIVER_SCORE * driver_score +
            self.WEIGHT_PROFIT * profit_bonus +
            (1.0 - candidate.detour_percent / 100.0) * 0.15
        )
        
        return min(1.0, max(0.0, score))
    
    def _score_private_candidate(
        self,
        candidate: MatchCandidate,
        rider: RiderProfile,
        context: RideContext,
    ) -> float:
        """Score a private ride candidate."""
        distance_score = 1.0 - min(candidate.distance_km / 10.0, 1.0)
        eta_score = 1.0 - min(candidate.eta_min / self.max_eta_min, 1.0)
        
        driver_score = 0.8
        if candidate.driver:
            driver_score = (candidate.driver.avg_rating - 1.0) / 4.0 * 0.5
            driver_score += (1.0 - candidate.driver.cancellation_rate_7d) * 0.3
            driver_score += candidate.driver.acceptance_rate_7d * 0.2
        
        score = (
            self.WEIGHT_DISTANCE * distance_score +
            self.WEIGHT_ETA * eta_score +
            self.WEIGHT_DRIVER_SCORE * driver_score +
            0.3 * 0.5
        )
        
        return min(1.0, max(0.0, score))
    
    def _select_winner(
        self,
        shared: Optional[MatchCandidate],
        private: Optional[MatchCandidate],
        rider: RiderProfile,
        context: RideContext,
    ) -> Optional[MatchCandidate]:
        """
        Select winner between shared and private candidates.
        
        Business logic:
        - If rider prefers private, choose private
        - If shared has significantly better score, choose shared
        - Otherwise, choose based on rider preference
        """
        if shared is None and private is None:
            return None
        
        if shared is None:
            return private
        
        if private is None:
            return shared
        
        if rider.ride_preference.value == "private":
            return private
        
        if rider.ride_preference.value == "shared":
            return shared
        
        shared_advantage = shared.score - private.score
        
        if shared_advantage > 0.1:
            return shared
        elif shared_advantage < -0.1:
            return private
        else:
            if rider.price_sensitivity > 0.5:
                return shared
            return private
    
    def _compute_detour(
        self,
        vehicle: VehicleState,
        pickup_lat: float,
        pickup_lon: float,
        dropoff_lat: float,
        dropoff_lon: float,
    ) -> Tuple[float, float]:
        """
        Compute detour distance and percentage for adding new stops.
        
        Returns:
            Tuple of (detour_km, detour_percent)
        """
        if not vehicle.current_stops:
            return 0.0, 0.0
        
        new_pickup = {"lat": pickup_lat, "lon": pickup_lon, "stop_type": "pickup"}
        new_dropoff = {"lat": dropoff_lat, "lon": dropoff_lon, "stop_type": "dropoff"}
        
        _, detour_km = compute_optimal_stop_sequence(
            vehicle.current_stops.copy(),
            new_pickup,
            new_dropoff,
            vehicle.lat,
            vehicle.lon,
        )
        
        direct_distance = self._haversine_km(pickup_lat, pickup_lon, dropoff_lat, dropoff_lon)
        
        if direct_distance <= 0:
            return detour_km, 0.0
        
        detour_percent = (detour_km / direct_distance) * 100.0
        return detour_km, detour_percent
    
    def _estimate_eta(self, distance_km: float, current_speed_kmh: float) -> float:
        """Estimate ETA in minutes."""
        avg_speed = max(current_speed_kmh, 20.0)
        return (distance_km / avg_speed) * 60.0
    
    def _haversine_km(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Haversine distance in kilometers."""
        r = 6371.0
        phi1 = math.radians(lat1)
        phi2 = math.radians(lat2)
        d_phi = math.radians(lat2 - lat1)
        d_lam = math.radians(lon2 - lon1)
        a = math.sin(d_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lam / 2.0) ** 2
        return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


@dataclass
class EntanglementResult:
    """
    Result of rider entanglement (adding rider to shared ride).
    
    Contains match details, dividend calculations, and notification payloads.
    """
    success: bool = False
    match_type: str = "SHARED"
    driver_id: Optional[str] = None
    vehicle_type: Optional[str] = None
    
    new_rider_id: str = ""
    existing_rider_ids: List[str] = field(default_factory=list)
    total_riders: int = 0
    
    dividend_result: Optional[DividendResult] = None
    notifications: List[Dict[str, Any]] = field(default_factory=list)
    wallet_credit_events: List[Dict[str, Any]] = field(default_factory=list)
    
    error: Optional[str] = None


_dispatcher = QuantumDispatcher()


def find_quantum_match(
    rider: RiderProfile,
    context: RideContext,
    available_vehicles: List[VehicleState],
    driver_profiles: Optional[Dict[str, DriverProfile]] = None,
) -> MatchResult:
    """
    Module-level function for quantum matching.
    
    Convenience wrapper around QuantumDispatcher.find_quantum_match().
    """
    return _dispatcher.find_quantum_match(
        rider=rider,
        context=context,
        available_vehicles=available_vehicles,
        driver_profiles=driver_profiles,
    )


def entangle_riders(
    new_rider_id: str,
    new_rider_fare: float,
    vehicle: VehicleState,
    existing_rider_fares: Dict[str, float],
    driver_payout_inr: float,
    platform_margin_inr: float,
    rider_contexts: Optional[Dict[str, DividendContext]] = None,
) -> EntanglementResult:
    """
    Entangle a new rider with existing shared ride passengers.
    
    When a new passenger joins:
    1. Recalculate efficiency dividends for ALL riders
    2. Generate push notifications for existing riders (they mined credits!)
    3. Prepare WALLET_CREDIT_EVENT payloads for Redis pub/sub
    
    Args:
        new_rider_id: ID of the newly joined rider
        new_rider_fare: Fare paid by new rider (base price, no discount)
        vehicle: Current vehicle state
        existing_rider_fares: Dict of existing rider_id -> fare
        driver_payout_inr: Total driver payout for this trip
        platform_margin_inr: Platform's retained margin
        rider_contexts: Optional per-rider DividendContext for agentic optimization
        
    Returns:
        EntanglementResult with dividends, notifications, and Redis events
    """
    all_rider_fares = {**existing_rider_fares, new_rider_id: new_rider_fare}
    total_revenue = sum(all_rider_fares.values())
    
    total_riders = len(all_rider_fares)
    existing_ids = list(existing_rider_fares.keys())
    
    vehicle_context = DividendContext(
        max_seats=vehicle.max_capacity,
        seats_filled=vehicle.current_passengers + 1,
        seats_available=vehicle.available_seats() - 1,
        entanglement_sequence=len(existing_rider_fares) + 1,
    )
    
    dividend_result = calculate_efficiency_dividend(
        total_revenue_inr=total_revenue,
        driver_payout_inr=driver_payout_inr,
        platform_margin_inr=platform_margin_inr,
        rider_fares=all_rider_fares,
        dividend_share_percent=50.0,
        max_credit_percent=40.0,
        context=vehicle_context,
        rider_contexts=rider_contexts,
    )
    
    notifications: List[Dict[str, Any]] = []
    wallet_events: List[Dict[str, Any]] = []
    
    for rider_id in existing_ids:
        credit_amount = dividend_result.rider_credits.get(rider_id, 0.0)
        
        if credit_amount > 0:
            notif = format_dividend_notification(rider_id, credit_amount)
            notifications.append(notif)

            reference_id = f"EFFDIV:{vehicle.driver_id}:{new_rider_id}:{rider_id}"
            wallet_event = {
                "event_type": "WALLET_CREDIT",
                "user_id": rider_id,
                "amount": credit_amount,
                "reference_id": reference_id,
                "user_type": "PASSENGER",
                "payload": {
                    "reason": "efficiency_dividend",
                    "source": "shared_ride_entanglement",
                    "triggered_by": new_rider_id,
                    "vehicle_id": vehicle.driver_id,
                    "seats_filled": vehicle_context.seats_filled,
                    "total_riders": total_riders,
                },
            }
            wallet_events.append(wallet_event)
    
    return EntanglementResult(
        success=True,
        match_type="SHARED",
        driver_id=vehicle.driver_id,
        vehicle_type=vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, 'value') else str(vehicle.vehicle_type),
        new_rider_id=new_rider_id,
        existing_rider_ids=existing_ids,
        total_riders=total_riders,
        dividend_result=dividend_result,
        notifications=notifications,
        wallet_credit_events=wallet_events,
    )


async def publish_wallet_credit_events(
    events: List[Dict[str, Any]],
    redis_client: Any,
    channel: str = "stream:wallet",
) -> int:
    """
    Publish WALLET_CREDIT_EVENT payloads to Redis pub/sub.
    
    Args:
        events: List of wallet credit event dicts
        redis_client: Async Redis client
        channel: Redis channel name
        
    Returns:
        Number of events published
    """
    published = 0
    producer = EventProducer(ConnectionManager())

    for event in events:
        try:
            user_id = str(
                event.get("user_id")
                or event.get("rider_id")
                or event.get("passenger_id")
                or event.get("uid")
                or ""
            ).strip()
            if not user_id:
                continue

            amount_raw = event.get("amount")
            if amount_raw is None:
                amount_raw = event.get("amount_inr")
            if amount_raw is None:
                amount_raw = event.get("amountInr")
            if amount_raw is None:
                continue

            try:
                amount = Decimal(str(amount_raw)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            except Exception:
                continue

            user_type_raw = event.get("user_type") or event.get("userType")
            user_type: Optional[str]
            if user_type_raw is None or not str(user_type_raw).strip():
                if event.get("rider_id") or event.get("passenger_id"):
                    user_type = "PASSENGER"
                elif event.get("driver_id"):
                    user_type = "DRIVER"
                else:
                    user_type = None
            else:
                user_type = str(user_type_raw).strip().upper()

            ride_uuid_raw = event.get("ride_uuid") or event.get("ride_id") or event.get("auction_id")
            ride_uuid = str(ride_uuid_raw).strip() if ride_uuid_raw is not None else None
            if ride_uuid == "":
                ride_uuid = None

            reference_id_raw = event.get("reference_id") or event.get("referenceId")
            reference_id = str(reference_id_raw).strip() if reference_id_raw is not None else ""
            if not reference_id:
                def _int_or_none(value: Any) -> Optional[int]:
                    try:
                        return int(value)
                    except Exception:
                        return None

                fingerprint = {
                    "user_id": user_id,
                    "user_type": user_type or "",
                    "ride_uuid": ride_uuid or "",
                    "amount": str(amount),
                    "reason": str(event.get("reason") or ""),
                    "source": str(event.get("source") or ""),
                    "triggered_by": str(event.get("triggered_by") or ""),
                    "vehicle_id": str(event.get("vehicle_id") or ""),
                    "seats_filled": _int_or_none(event.get("seats_filled")),
                    "total_riders": _int_or_none(event.get("total_riders")),
                }
                digest = hashlib.sha256(
                    json.dumps(fingerprint, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                ).hexdigest()[:32]
                reference_id = f"neg-wallet-credit:{digest}"

            payload_to_emit: Optional[Dict[str, Any]] = None
            payload_raw = event.get("payload")
            if isinstance(payload_raw, dict):
                payload_to_emit = payload_raw
            elif payload_raw is not None:
                try:
                    parsed = json.loads(str(payload_raw))
                    if isinstance(parsed, dict):
                        payload_to_emit = parsed
                except Exception:
                    payload_to_emit = None
            if payload_to_emit is None:
                payload_to_emit = dict(event)

            result = await producer.emit_wallet_event(
                user_id=user_id,
                event_type=EVENT_WALLET_CREDIT,
                amount=amount,
                payload=payload_to_emit,
                reference_id=reference_id,
                ride_uuid=ride_uuid,
                user_type=user_type,
            )
            if result.ok:
                published += 1
        except Exception:
            pass
     
    return published
