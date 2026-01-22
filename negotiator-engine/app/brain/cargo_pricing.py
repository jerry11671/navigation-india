"""
Cargo Pricing Engine

Handles freight/package delivery pricing with weight, volume, urgency, and fragility factors.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Dict, Optional, Tuple


class WeightCategory(str, Enum):
    LIGHT = "0-5kg"
    MEDIUM = "5-20kg"
    HEAVY = "20-50kg"
    VERY_HEAVY = "50-100kg"
    EXTRA_HEAVY = "100kg+"


class VolumeCategory(str, Enum):
    ENVELOPE = "envelope"
    SMALL_BOX = "small_box"
    MEDIUM_BOX = "medium_box"
    LARGE_BOX = "large_box"
    OVERSIZED = "oversized"


class FragilityLevel(str, Enum):
    STANDARD = "standard"
    FRAGILE = "fragile"
    HIGH_VALUE = "high_value"
    PERISHABLE = "perishable"


class UrgencyLevel(str, Enum):
    SAME_DAY = "same_day"
    EXPRESS_2H = "express_2h"
    EXPRESS_1H = "express_1h"
    INSTANT = "instant"


@dataclass(frozen=True)
class CargoConfig:
    """Cargo pricing configuration."""
    base_cargo_rate_per_km: Decimal = Decimal("8.00")
    base_cargo_min: Decimal = Decimal("25.00")
    per_minute_rate: Decimal = Decimal("1.00")
    
    # Weight multipliers
    weight_multipliers: Dict[WeightCategory, Decimal] = None
    
    # Volume multipliers
    volume_multipliers: Dict[VolumeCategory, Decimal] = None
    
    # Fragility fees (flat)
    fragility_fees: Dict[FragilityLevel, Decimal] = None
    
    # Urgency multipliers
    urgency_multipliers: Dict[UrgencyLevel, Decimal] = None
    
    # Additional fees
    loading_fee_per_5min: Decimal = Decimal("20.00")
    stairs_fee_per_floor: Decimal = Decimal("10.00")
    proof_of_delivery_fee: Decimal = Decimal("5.00")
    multi_stop_fee: Decimal = Decimal("15.00")
    return_trip_multiplier: Decimal = Decimal("0.50")
    
    # Insurance
    insurance_rate_percent: Decimal = Decimal("2.00")  # 2% of declared value
    min_insurance_fee: Decimal = Decimal("10.00")
    max_insurance_fee: Decimal = Decimal("500.00")
    
    # Guardrails
    min_cargo_fare: Decimal = Decimal("30.00")
    max_surge_multiplier: Decimal = Decimal("2.00")
    min_surge_multiplier: Decimal = Decimal("0.80")
    
    gst_percent: Decimal = Decimal("5.00")
    commission_percent: Decimal = Decimal("12.00")
    
    def __post_init__(self):
        if self.weight_multipliers is None:
            object.__setattr__(self, 'weight_multipliers', {
                WeightCategory.LIGHT: Decimal("1.0"),
                WeightCategory.MEDIUM: Decimal("1.3"),
                WeightCategory.HEAVY: Decimal("1.8"),
                WeightCategory.VERY_HEAVY: Decimal("2.5"),
                WeightCategory.EXTRA_HEAVY: Decimal("3.5"),
            })
        
        if self.volume_multipliers is None:
            object.__setattr__(self, 'volume_multipliers', {
                VolumeCategory.ENVELOPE: Decimal("1.0"),
                VolumeCategory.SMALL_BOX: Decimal("1.2"),
                VolumeCategory.MEDIUM_BOX: Decimal("1.5"),
                VolumeCategory.LARGE_BOX: Decimal("2.0"),
                VolumeCategory.OVERSIZED: Decimal("3.0"),
            })
        
        if self.fragility_fees is None:
            object.__setattr__(self, 'fragility_fees', {
                FragilityLevel.STANDARD: Decimal("0"),
                FragilityLevel.FRAGILE: Decimal("15.00"),
                FragilityLevel.HIGH_VALUE: Decimal("50.00"),
                FragilityLevel.PERISHABLE: Decimal("25.00"),
            })
        
        if self.urgency_multipliers is None:
            object.__setattr__(self, 'urgency_multipliers', {
                UrgencyLevel.SAME_DAY: Decimal("1.0"),
                UrgencyLevel.EXPRESS_2H: Decimal("1.8"),
                UrgencyLevel.EXPRESS_1H: Decimal("2.5"),
                UrgencyLevel.INSTANT: Decimal("3.5"),
            })


@dataclass
class CargoPricingResult:
    """Result of cargo pricing calculation."""
    rider_fare_inr: float
    driver_payout_inr: float
    platform_margin_inr: float
    breakdown: Dict[str, float]
    guardrail_triggered: bool = False
    guardrail_reason: Optional[str] = None


class CargoPricingEngine:
    """
    Cargo pricing engine for freight and package delivery.
    
    Formula:
        Base = base_cargo_rate * distance * weight_mult * volume_mult * urgency_mult
        Extras = fragility_fee + loading_fee + stairs_fee + multi_stop_fee + insurance
        Total = Base + Extras + GST
    """
    
    def __init__(self, config: Optional[CargoConfig] = None):
        self.config = config or CargoConfig()
    
    def calculate_cargo_price(
        self,
        distance_km: float,
        duration_min: float,
        weight_kg: float,
        volume_category: VolumeCategory,
        fragility: FragilityLevel,
        urgency: UrgencyLevel,
        declared_value_inr: float = 0.0,
        loading_time_min: int = 0,
        num_floors: int = 0,
        num_stops: int = 1,
        requires_proof: bool = False,
        is_return_trip: bool = False,
        surge_multiplier: float = 1.0,
    ) -> CargoPricingResult:
        """
        Calculate cargo delivery price.
        
        Args:
            distance_km: Delivery distance
            duration_min: Estimated duration
            weight_kg: Package weight in kg
            volume_category: Package volume category
            fragility: Fragility level
            urgency: Delivery urgency
            declared_value_inr: Declared value for insurance
            loading_time_min: Loading/unloading time
            num_floors: Number of floors (stairs)
            num_stops: Number of delivery stops
            requires_proof: Requires proof of delivery
            is_return_trip: Is this a return trip
            surge_multiplier: Market surge
            
        Returns:
            CargoPricingResult with full breakdown
        """
        dist = Decimal(str(max(0.1, distance_km)))
        dur = Decimal(str(max(1.0, duration_min)))
        weight = Decimal(str(max(0.1, weight_kg)))
        
        # Determine weight category
        weight_cat = self._categorize_weight(float(weight))
        weight_mult = self.config.weight_multipliers[weight_cat]
        
        # Volume multiplier
        volume_mult = self.config.volume_multipliers[volume_category]
        
        # Urgency multiplier
        urgency_mult = self.config.urgency_multipliers[urgency]
        
        # Base fare calculation
        base_distance_fare = dist * self.config.base_cargo_rate_per_km
        base_time_fare = dur * self.config.per_minute_rate
        base_fare = self.config.base_cargo_min + base_distance_fare + base_time_fare
        
        # Apply multipliers
        adjusted_fare = base_fare * weight_mult * volume_mult * urgency_mult
        
        # Surge
        surge = Decimal(str(min(max(surge_multiplier, float(self.config.min_surge_multiplier)), 
                                 float(self.config.max_surge_multiplier))))
        surged_fare = adjusted_fare * surge
        
        # Return trip discount
        if is_return_trip:
            surged_fare = surged_fare * self.config.return_trip_multiplier
        
        # Additional fees
        fragility_fee = self.config.fragility_fees[fragility]
        
        loading_fee = Decimal("0")
        if loading_time_min > 0:
            loading_intervals = (loading_time_min + 4) // 5  # Round up to 5-min intervals
            loading_fee = Decimal(str(loading_intervals)) * self.config.loading_fee_per_5min
        
        stairs_fee = Decimal(str(max(0, num_floors))) * self.config.stairs_fee_per_floor
        
        multi_stop_fee = Decimal("0")
        if num_stops > 1:
            multi_stop_fee = Decimal(str(num_stops - 1)) * self.config.multi_stop_fee
        
        proof_fee = self.config.proof_of_delivery_fee if requires_proof else Decimal("0")
        
        # Insurance
        insurance_fee = Decimal("0")
        if declared_value_inr > 0:
            declared_val = Decimal(str(declared_value_inr))
            insurance_fee = (declared_val * self.config.insurance_rate_percent) / Decimal("100")
            insurance_fee = max(self.config.min_insurance_fee, 
                              min(insurance_fee, self.config.max_insurance_fee))
        
        # Total extras
        total_extras = (fragility_fee + loading_fee + stairs_fee + 
                       multi_stop_fee + proof_fee + insurance_fee)
        
        # Rider fare before GST
        rider_fare = surged_fare + total_extras
        
        # Guardrails
        guardrail_triggered = False
        guardrail_reason = None
        
        if rider_fare < self.config.min_cargo_fare:
            rider_fare = self.config.min_cargo_fare
            guardrail_triggered = True
            guardrail_reason = "min_cargo_fare_enforced"
        
        # GST
        gst_amount = rider_fare * (self.config.gst_percent / Decimal("100"))
        final_rider_fare = rider_fare + gst_amount
        
        # Driver payout (after commission)
        commission_amount = rider_fare * (self.config.commission_percent / Decimal("100"))
        driver_payout = rider_fare - commission_amount
        
        platform_margin = commission_amount
        
        return CargoPricingResult(
            rider_fare_inr=float(final_rider_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            driver_payout_inr=float(driver_payout.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            platform_margin_inr=float(platform_margin.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            breakdown={
                "base_fare": float(base_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "distance_km": float(dist),
                "duration_min": float(dur),
                "weight_kg": float(weight),
                "weight_category": weight_cat.value,
                "weight_multiplier": float(weight_mult),
                "volume_category": volume_category.value,
                "volume_multiplier": float(volume_mult),
                "urgency": urgency.value,
                "urgency_multiplier": float(urgency_mult),
                "surge_multiplier": float(surge),
                "fragility_fee": float(fragility_fee),
                "loading_fee": float(loading_fee),
                "stairs_fee": float(stairs_fee),
                "multi_stop_fee": float(multi_stop_fee),
                "proof_of_delivery_fee": float(proof_fee),
                "insurance_fee": float(insurance_fee),
                "total_extras": float(total_extras.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "rider_fare_before_gst": float(rider_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "gst_amount": float(gst_amount.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "commission_percent": float(self.config.commission_percent),
                "commission_amount": float(commission_amount.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "is_return_trip": is_return_trip,
            },
            guardrail_triggered=guardrail_triggered,
            guardrail_reason=guardrail_reason,
        )
    
    def _categorize_weight(self, weight_kg: float) -> WeightCategory:
        """Categorize weight into appropriate tier."""
        if weight_kg <= 5:
            return WeightCategory.LIGHT
        elif weight_kg <= 20:
            return WeightCategory.MEDIUM
        elif weight_kg <= 50:
            return WeightCategory.HEAVY
        elif weight_kg <= 100:
            return WeightCategory.VERY_HEAVY
        else:
            return WeightCategory.EXTRA_HEAVY


# Module-level instance
_cargo_engine = CargoPricingEngine()


def calculate_cargo_price(
    distance_km: float,
    duration_min: float,
    weight_kg: float,
    volume_category: str,
    fragility: str = "standard",
    urgency: str = "same_day",
    declared_value_inr: float = 0.0,
    loading_time_min: int = 0,
    num_floors: int = 0,
    num_stops: int = 1,
    requires_proof: bool = False,
    is_return_trip: bool = False,
    surge_multiplier: float = 1.0,
) -> CargoPricingResult:
    """
    Module-level function for cargo price calculation.
    
    Returns:
        CargoPricingResult with full breakdown
    """
    vol_cat = VolumeCategory(volume_category.lower())
    frag = FragilityLevel(fragility.lower())
    urg = UrgencyLevel(urgency.lower())
    
    return _cargo_engine.calculate_cargo_price(
        distance_km=distance_km,
        duration_min=duration_min,
        weight_kg=weight_kg,
        volume_category=vol_cat,
        fragility=frag,
        urgency=urg,
        declared_value_inr=declared_value_inr,
        loading_time_min=loading_time_min,
        num_floors=num_floors,
        num_stops=num_stops,
        requires_proof=requires_proof,
        is_return_trip=is_return_trip,
        surge_multiplier=surge_multiplier,
    )
