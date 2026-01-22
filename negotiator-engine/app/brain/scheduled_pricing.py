"""
Scheduled Ride Pricing Engine

Handles advance booking with predictive surge, discounts, and cancellation policies.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Dict, Optional, Tuple

from app.brain.pricing_quantum import PricingMode, QuantumPricingEngine


class ScheduleWindow(str, Enum):
    IMMEDIATE = "immediate"  # <2h
    SHORT = "short"  # 2-6h
    MEDIUM = "medium"  # 6-12h
    LONG = "long"  # 12-24h
    ADVANCE = "advance"  # 24h+


@dataclass(frozen=True)
class ScheduledConfig:
    """Scheduled ride pricing configuration."""
    # Advance booking discounts
    advance_discounts: Dict[ScheduleWindow, Decimal] = None
    
    # Cancellation penalties
    cancellation_penalties: Dict[ScheduleWindow, Decimal] = None
    
    # Price lock guarantee (max % above locked price)
    price_lock_cap_percent: Decimal = Decimal("20.00")
    
    # Predictive surge confidence threshold
    min_prediction_confidence: Decimal = Decimal("0.70")
    
    # Fallback surge if prediction fails
    fallback_surge: Decimal = Decimal("1.00")
    
    def __post_init__(self):
        if self.advance_discounts is None:
            object.__setattr__(self, 'advance_discounts', {
                ScheduleWindow.IMMEDIATE: Decimal("0.00"),
                ScheduleWindow.SHORT: Decimal("0.02"),
                ScheduleWindow.MEDIUM: Decimal("0.05"),
                ScheduleWindow.LONG: Decimal("0.10"),
                ScheduleWindow.ADVANCE: Decimal("0.15"),
            })
        
        if self.cancellation_penalties is None:
            object.__setattr__(self, 'cancellation_penalties', {
                ScheduleWindow.ADVANCE: Decimal("0.00"),
                ScheduleWindow.LONG: Decimal("0.10"),
                ScheduleWindow.MEDIUM: Decimal("0.25"),
                ScheduleWindow.SHORT: Decimal("0.50"),
                ScheduleWindow.IMMEDIATE: Decimal("0.75"),
            })


@dataclass
class ScheduledPricingResult:
    """Result of scheduled ride pricing."""
    locked_price_inr: float
    max_actual_price_inr: float
    advance_discount_percent: float
    discount_amount_inr: float
    predicted_surge: float
    prediction_confidence: float
    cancellation_penalty_percent: float
    pickup_time: str
    hours_until_pickup: float
    schedule_window: str
    breakdown: Dict[str, float]


@dataclass
class PredictedSurge:
    """Predicted surge multiplier with confidence."""
    surge_multiplier: float
    confidence: float
    factors: Dict[str, float]


class ScheduledPricingEngine:
    """
    Scheduled ride pricing with predictive surge and price lock guarantee.
    
    Features:
    - Advance booking discounts (up to 15%)
    - Predictive surge pricing
    - Price lock guarantee (max 20% above locked)
    - Dynamic cancellation penalties
    """
    
    def __init__(
        self,
        config: Optional[ScheduledConfig] = None,
        quantum_engine: Optional[QuantumPricingEngine] = None,
    ):
        self.config = config or ScheduledConfig()
        self.quantum_engine = quantum_engine or QuantumPricingEngine()
    
    def calculate_scheduled_price(
        self,
        distance_km: float,
        duration_min: float,
        pickup_datetime: datetime,
        mode: PricingMode = PricingMode.PRIVATE,
        pickup_location: Optional[Dict[str, float]] = None,
        is_night: bool = False,
        is_rain: bool = False,
        driver_tier: str = "BASIC",
    ) -> ScheduledPricingResult:
        """
        Calculate scheduled ride price with predictive surge.
        
        Args:
            distance_km: Trip distance
            duration_min: Trip duration
            pickup_datetime: Scheduled pickup time
            mode: Private or shared
            pickup_location: {"lat": x, "lng": y}
            is_night: Night time pricing
            is_rain: Weather pricing
            driver_tier: Driver tier
            
        Returns:
            ScheduledPricingResult with locked price and guarantees
        """
        now = datetime.utcnow()
        hours_until = (pickup_datetime - now).total_seconds() / 3600.0
        
        # Determine schedule window
        schedule_window = self._determine_window(hours_until)
        
        # Get advance booking discount
        discount_pct = self.config.advance_discounts[schedule_window]
        
        # Predict surge at pickup time
        predicted_surge = self._predict_surge(
            pickup_datetime=pickup_datetime,
            pickup_location=pickup_location,
            distance_km=distance_km,
        )
        
        # Calculate base price with predicted surge
        base_result = self.quantum_engine.calculate_price(
            distance_km=distance_km,
            duration_min=duration_min,
            mode=mode,
            surge_multiplier=predicted_surge.surge_multiplier,
            is_night=is_night,
            is_rain=is_rain,
            driver_tier=driver_tier,
        )
        
        base_price = Decimal(str(base_result.rider_fare_inr))
        
        # Apply advance booking discount
        discount_amount = base_price * discount_pct
        locked_price = base_price - discount_amount
        
        # Calculate max actual price (price lock guarantee)
        price_lock_cap = Decimal("1") + (self.config.price_lock_cap_percent / Decimal("100"))
        max_actual_price = locked_price * price_lock_cap
        
        # Cancellation penalty
        cancellation_penalty_pct = self.config.cancellation_penalties[schedule_window]
        
        return ScheduledPricingResult(
            locked_price_inr=float(locked_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            max_actual_price_inr=float(max_actual_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            advance_discount_percent=float(discount_pct * 100),
            discount_amount_inr=float(discount_amount.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            predicted_surge=predicted_surge.surge_multiplier,
            prediction_confidence=predicted_surge.confidence,
            cancellation_penalty_percent=float(cancellation_penalty_pct * 100),
            pickup_time=pickup_datetime.isoformat(),
            hours_until_pickup=hours_until,
            schedule_window=schedule_window.value,
            breakdown={
                "base_price_with_surge": float(base_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "distance_km": distance_km,
                "duration_min": duration_min,
                "mode": mode.value,
                "predicted_surge_factors": predicted_surge.factors,
                "price_lock_cap_percent": float(self.config.price_lock_cap_percent),
            },
        )
    
    def calculate_cancellation_fee(
        self,
        locked_price_inr: float,
        pickup_datetime: datetime,
        is_no_show: bool = False,
    ) -> Tuple[float, str]:
        """
        Calculate cancellation fee based on time until pickup.
        
        Args:
            locked_price_inr: Original locked price
            pickup_datetime: Scheduled pickup time
            is_no_show: Whether rider didn't show up
            
        Returns:
            Tuple of (cancellation_fee, reason)
        """
        if is_no_show:
            return locked_price_inr, "no_show_100_percent"
        
        now = datetime.utcnow()
        hours_until = (pickup_datetime - now).total_seconds() / 3600.0
        
        schedule_window = self._determine_window(hours_until)
        penalty_pct = self.config.cancellation_penalties[schedule_window]
        
        fee = Decimal(str(locked_price_inr)) * penalty_pct
        
        return (
            float(fee.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            f"{schedule_window.value}_{int(penalty_pct * 100)}_percent"
        )
    
    def _determine_window(self, hours_until: float) -> ScheduleWindow:
        """Determine schedule window from hours until pickup."""
        if hours_until < 2:
            return ScheduleWindow.IMMEDIATE
        elif hours_until < 6:
            return ScheduleWindow.SHORT
        elif hours_until < 12:
            return ScheduleWindow.MEDIUM
        elif hours_until < 24:
            return ScheduleWindow.LONG
        else:
            return ScheduleWindow.ADVANCE
    
    def _predict_surge(
        self,
        pickup_datetime: datetime,
        pickup_location: Optional[Dict[str, float]],
        distance_km: float,
    ) -> PredictedSurge:
        """
        Predict surge multiplier at pickup time.
        
        In production, this would use ML model with features:
        - Historical demand at this time/location
        - Day of week, hour, holiday calendar
        - Weather forecast
        - Events calendar
        - Traffic predictions
        
        For now, use heuristic-based prediction.
        """
        hour = pickup_datetime.hour
        weekday = pickup_datetime.weekday()
        
        # Base surge
        surge = 1.0
        confidence = 0.8
        factors = {}
        
        # Peak hour surge (7-9 AM, 5-8 PM)
        if (7 <= hour <= 9) or (17 <= hour <= 20):
            surge *= 1.3
            factors["peak_hour"] = 1.3
            confidence = 0.85
        
        # Weekend surge
        if weekday >= 5:  # Saturday, Sunday
            surge *= 1.15
            factors["weekend"] = 1.15
        
        # Late night surge (10 PM - 2 AM)
        if hour >= 22 or hour <= 2:
            surge *= 1.25
            factors["late_night"] = 1.25
        
        # Long distance premium
        if distance_km > 20:
            surge *= 1.1
            factors["long_distance"] = 1.1
        
        # Cap surge
        surge = min(surge, 2.5)
        
        # If confidence too low, use fallback
        if confidence < float(self.config.min_prediction_confidence):
            surge = float(self.config.fallback_surge)
            confidence = 0.5
            factors["fallback"] = True
        
        return PredictedSurge(
            surge_multiplier=round(surge, 2),
            confidence=round(confidence, 2),
            factors=factors,
        )


# Module-level instance
_scheduled_engine = ScheduledPricingEngine()


def calculate_scheduled_price(
    distance_km: float,
    duration_min: float,
    pickup_datetime: datetime,
    mode: str = "private",
    pickup_location: Optional[Dict[str, float]] = None,
    is_night: bool = False,
    is_rain: bool = False,
    driver_tier: str = "BASIC",
) -> ScheduledPricingResult:
    """
    Module-level function for scheduled ride pricing.
    
    Returns:
        ScheduledPricingResult with locked price and guarantees
    """
    pricing_mode = PricingMode.SHARED if mode.lower() == "shared" else PricingMode.PRIVATE
    
    return _scheduled_engine.calculate_scheduled_price(
        distance_km=distance_km,
        duration_min=duration_min,
        pickup_datetime=pickup_datetime,
        mode=pricing_mode,
        pickup_location=pickup_location,
        is_night=is_night,
        is_rain=is_rain,
        driver_tier=driver_tier,
    )


def calculate_cancellation_fee(
    locked_price_inr: float,
    pickup_datetime: datetime,
    is_no_show: bool = False,
) -> Tuple[float, str]:
    """
    Module-level function for cancellation fee calculation.
    
    Returns:
        Tuple of (fee, reason)
    """
    return _scheduled_engine.calculate_cancellation_fee(
        locked_price_inr=locked_price_inr,
        pickup_datetime=pickup_datetime,
        is_no_show=is_no_show,
    )
