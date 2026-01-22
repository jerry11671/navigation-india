"""
Wave Function - Quantum Pricing Engine

Dynamic pricing for shared and private rides with revenue guardrails.

Pricing Modes:
- PRIVATE: Base * Distance (full fare, exclusive ride)
- SHARED: (Base * Distance) * 0.7 (30% discount for rider)

Driver Payout:
- PRIVATE: Standard commission deduction
- SHARED: (Base * Distance) * 1.3 (30% bonus for extra work)

Business Profit:
- Gap between (Rider_A_Fare + Rider_B_Fare) and Driver_Payout
- Guardrails prevent revenue leakage
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class PricingMode(str, Enum):
    PRIVATE = "private"
    SHARED = "shared"


@dataclass(frozen=True)
class PricingConfig:
    """Immutable pricing configuration."""
    base_rate_per_km: Decimal = Decimal("12.00")
    base_fare_min: Decimal = Decimal("30.00")
    per_minute_rate: Decimal = Decimal("1.50")
    
    shared_rider_discount: Decimal = Decimal("0.30")
    shared_driver_bonus: Decimal = Decimal("0.30")
    
    min_platform_margin: Decimal = Decimal("0.10")
    max_discount_percent: Decimal = Decimal("0.50")
    max_surge_multiplier: Decimal = Decimal("3.00")
    min_surge_multiplier: Decimal = Decimal("0.80")
    
    safety_fee: Decimal = Decimal("5.00")
    insurance_fee: Decimal = Decimal("1.00")
    gst_percent: Decimal = Decimal("5.00")
    
    gold_commission: Decimal = Decimal("0.00")
    silver_commission: Decimal = Decimal("10.00")
    basic_commission: Decimal = Decimal("15.00")
    
    night_multiplier: Decimal = Decimal("1.25")
    rain_multiplier: Decimal = Decimal("1.15")
    
    min_fare_inr: Decimal = Decimal("25.00")
    max_fare_multiplier: Decimal = Decimal("5.00")


@dataclass
class PricingResult:
    """Result of pricing calculation."""
    mode: str
    rider_fare_inr: float = 0.0
    driver_payout_inr: float = 0.0
    platform_margin_inr: float = 0.0
    discount_applied_inr: float = 0.0
    surge_applied: float = 1.0
    breakdown: Dict[str, float] = None
    guardrail_triggered: bool = False
    guardrail_reason: Optional[str] = None
    
    def __post_init__(self):
        if self.breakdown is None:
            self.breakdown = {}


@dataclass
class DividendResult:
    """
    Result of efficiency dividend calculation.
    
    Dividends are credited to rider wallets AFTER additional passengers join,
    turning savings into earnings (cashback model).
    """
    surplus_inr: float = 0.0
    dividend_pool_inr: float = 0.0
    per_rider_credit_inr: float = 0.0
    num_riders: int = 0
    rider_credits: Dict[str, float] = None
    capped_riders: List[str] = None
    total_distributed_inr: float = 0.0
    platform_retained_inr: float = 0.0
    
    def __post_init__(self):
        if self.rider_credits is None:
            self.rider_credits = {}
        if self.capped_riders is None:
            self.capped_riders = []


@dataclass
class PricingStrategy:
    """
    UI pricing strategy for anchoring.
    
    Displays base price with potential cashback to make sharing feel rewarding.
    """
    base_price_inr: float
    max_cashback_inr: float
    private_label: str
    shared_label: str
    anchor_text: str


@dataclass
class DividendContext:
    """
    Agentic context for dynamic dividend calculation (2050-style).
    
    Multi-dimensional input space for AI-driven dividend optimization.
    Factors in vehicle state, rider behavior, market conditions, and
    environmental signals to compute fair, engagement-maximizing credits.
    """
    max_seats: int = 4
    seats_filled: int = 1
    seats_available: int = 3
    
    rider_lifetime_value: float = 0.0
    rider_loyalty_score: float = 0.5
    rider_referral_potential: float = 0.5
    rider_churn_risk: float = 0.0
    
    time_since_last_ride_days: float = 0.0
    rides_last_30d: int = 0
    avg_rating_given: float = 5.0
    
    demand_supply_ratio: float = 1.0
    surge_active: bool = False
    is_peak_hour: bool = False
    is_promotion_period: bool = False
    
    carbon_offset_km: float = 0.0
    route_efficiency_score: float = 1.0
    
    entanglement_sequence: int = 1
    
    def seat_utilization_ratio(self) -> float:
        """Current seat utilization (0.0 to 1.0)."""
        if self.max_seats <= 0:
            return 0.0
        return min(1.0, self.seats_filled / self.max_seats)
    
    def remaining_capacity_ratio(self) -> float:
        """Remaining capacity as ratio."""
        if self.max_seats <= 0:
            return 0.0
        return min(1.0, self.seats_available / self.max_seats)
    
    def is_nearly_full(self) -> bool:
        """Vehicle is at 75%+ capacity."""
        return self.seat_utilization_ratio() >= 0.75
    
    def is_high_value_rider(self) -> bool:
        """Rider has high LTV or loyalty."""
        return self.rider_lifetime_value > 5000 or self.rider_loyalty_score > 0.7


class QuantumPricingEngine:
    """
    Quantum pricing engine with revenue protection.
    
    All calculations use Decimal for financial precision.
    Implements guardrails to prevent revenue leakage.
    """
    
    def __init__(self, config: Optional[PricingConfig] = None):
        self.config = config or PricingConfig()
    
    def calculate_price(
        self,
        distance_km: float,
        duration_min: float,
        mode: PricingMode,
        surge_multiplier: float = 1.0,
        is_night: bool = False,
        is_rain: bool = False,
        driver_tier: str = "BASIC",
    ) -> PricingResult:
        """
        Calculate ride price with mode-specific adjustments.
        
        Private: Price = Base_Rate * Distance
        Shared: Price = (Base_Rate * Distance) * 0.7 (30% Discount)
        Driver Pay (Shared): (Base_Rate * Distance) * 1.3 (30% Bonus)
        """
        dist = Decimal(str(max(0.1, distance_km)))
        dur = Decimal(str(max(1.0, duration_min)))
        
        base_fare = self._calculate_base_fare(dist, dur)
        
        surge = Decimal(str(min(max(surge_multiplier, float(self.config.min_surge_multiplier)), float(self.config.max_surge_multiplier))))
        surged_fare = base_fare * surge
        
        env_mult = Decimal("1.0")
        if is_night:
            env_mult = env_mult * self.config.night_multiplier
        if is_rain:
            env_mult = env_mult * self.config.rain_multiplier
        adjusted_fare = surged_fare * env_mult
        
        if mode == PricingMode.SHARED:
            rider_fare = adjusted_fare * (Decimal("1") - self.config.shared_rider_discount)
            driver_base = adjusted_fare * (Decimal("1") + self.config.shared_driver_bonus)
        else:
            rider_fare = adjusted_fare
            driver_base = adjusted_fare
        
        commission_rate = self._get_commission_rate(driver_tier)
        driver_payout = driver_base * (Decimal("1") - commission_rate)
        
        rider_fare, driver_payout, guardrail_triggered, guardrail_reason = self._apply_guardrails(
            rider_fare, driver_payout, base_fare, mode
        )
        
        platform_margin = rider_fare - driver_payout
        if platform_margin < rider_fare * self.config.min_platform_margin:
            platform_margin = rider_fare * self.config.min_platform_margin
            driver_payout = rider_fare - platform_margin
            guardrail_triggered = True
            guardrail_reason = "min_margin_enforced"
        
        fees = self._calculate_fees(rider_fare)
        final_rider_fare = rider_fare + fees["total_fees"]
        
        discount_applied = adjusted_fare - rider_fare if mode == PricingMode.SHARED else Decimal("0")
        
        return PricingResult(
            mode=mode.value,
            rider_fare_inr=float(final_rider_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            driver_payout_inr=float(driver_payout.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            platform_margin_inr=float(platform_margin.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            discount_applied_inr=float(discount_applied.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            surge_applied=float(surge),
            breakdown={
                "base_fare": float(base_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "distance_km": float(dist),
                "duration_min": float(dur),
                "surge_multiplier": float(surge),
                "environmental_multiplier": float(env_mult),
                "pre_discount_fare": float(adjusted_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "rider_fare_before_fees": float(rider_fare.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "safety_fee": float(fees["safety_fee"]),
                "insurance_fee": float(fees["insurance_fee"]),
                "gst_amount": float(fees["gst_amount"]),
                "total_fees": float(fees["total_fees"]),
                "commission_rate": float(commission_rate),
            },
            guardrail_triggered=guardrail_triggered,
            guardrail_reason=guardrail_reason,
        )
    
    def calculate_driver_payout(
        self,
        rider_fare_inr: float,
        mode: PricingMode,
        driver_tier: str = "BASIC",
    ) -> Tuple[float, float, Dict[str, Any]]:
        """
        Calculate driver payout from rider fare.
        
        Returns: (driver_payout, platform_margin, breakdown)
        """
        fare = Decimal(str(max(0.0, rider_fare_inr)))
        commission_rate = self._get_commission_rate(driver_tier)
        
        if mode == PricingMode.SHARED:
            payout = fare * (Decimal("1") + self.config.shared_driver_bonus) * (Decimal("1") - commission_rate)
        else:
            payout = fare * (Decimal("1") - commission_rate)
        
        margin = fare - payout
        
        if margin < fare * self.config.min_platform_margin:
            margin = fare * self.config.min_platform_margin
            payout = fare - margin
        
        return (
            float(payout.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            float(margin.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            {
                "commission_rate": float(commission_rate),
                "shared_bonus_applied": mode == PricingMode.SHARED,
                "min_margin_enforced": margin == fare * self.config.min_platform_margin,
            },
        )
    
    def calculate_shared_ride_economics(
        self,
        rider_a_distance_km: float,
        rider_b_distance_km: float,
        shared_distance_km: float,
        detour_km: float,
        driver_tier: str = "BASIC",
    ) -> Dict[str, Any]:
        """
        Calculate economics for a shared ride with two riders.
        
        Shows business case:
        - Rider A pays 70% of private fare
        - Rider B pays 70% of private fare
        - Driver gets 130% of combined base (for extra work)
        - Platform keeps the margin
        """
        dist_a = Decimal(str(max(0.1, rider_a_distance_km)))
        dist_b = Decimal(str(max(0.1, rider_b_distance_km)))
        detour = Decimal(str(max(0.0, detour_km)))
        
        private_fare_a = self.config.base_fare_min + (dist_a * self.config.base_rate_per_km)
        private_fare_b = self.config.base_fare_min + (dist_b * self.config.base_rate_per_km)
        
        shared_fare_a = private_fare_a * (Decimal("1") - self.config.shared_rider_discount)
        shared_fare_b = private_fare_b * (Decimal("1") - self.config.shared_rider_discount)
        
        total_rider_revenue = shared_fare_a + shared_fare_b
        
        effective_distance = dist_a + dist_b - (dist_a.min(dist_b) * Decimal("0.5")) + detour
        driver_base = self.config.base_fare_min + (effective_distance * self.config.base_rate_per_km)
        driver_payout = driver_base * (Decimal("1") + self.config.shared_driver_bonus)
        
        commission_rate = self._get_commission_rate(driver_tier)
        driver_payout = driver_payout * (Decimal("1") - commission_rate)
        
        platform_margin = total_rider_revenue - driver_payout
        
        private_margin_a = private_fare_a * self.config.basic_commission / Decimal("100")
        private_margin_b = private_fare_b * self.config.basic_commission / Decimal("100")
        private_total_margin = private_margin_a + private_margin_b
        
        margin_improvement = platform_margin - private_total_margin
        
        return {
            "rider_a": {
                "private_fare": float(private_fare_a.quantize(Decimal("0.01"))),
                "shared_fare": float(shared_fare_a.quantize(Decimal("0.01"))),
                "savings": float((private_fare_a - shared_fare_a).quantize(Decimal("0.01"))),
                "savings_percent": float(self.config.shared_rider_discount * 100),
            },
            "rider_b": {
                "private_fare": float(private_fare_b.quantize(Decimal("0.01"))),
                "shared_fare": float(shared_fare_b.quantize(Decimal("0.01"))),
                "savings": float((private_fare_b - shared_fare_b).quantize(Decimal("0.01"))),
                "savings_percent": float(self.config.shared_rider_discount * 100),
            },
            "driver": {
                "private_payout_a": float((private_fare_a * (Decimal("1") - commission_rate)).quantize(Decimal("0.01"))),
                "private_payout_b": float((private_fare_b * (Decimal("1") - commission_rate)).quantize(Decimal("0.01"))),
                "shared_payout": float(driver_payout.quantize(Decimal("0.01"))),
                "bonus_earned": float((driver_payout - (private_fare_a + private_fare_b) * (Decimal("1") - commission_rate)).quantize(Decimal("0.01"))),
            },
            "platform": {
                "total_rider_revenue": float(total_rider_revenue.quantize(Decimal("0.01"))),
                "driver_payout": float(driver_payout.quantize(Decimal("0.01"))),
                "margin": float(platform_margin.quantize(Decimal("0.01"))),
                "private_counterfactual_margin": float(private_total_margin.quantize(Decimal("0.01"))),
                "margin_improvement": float(margin_improvement.quantize(Decimal("0.01"))),
                "profitable": platform_margin > Decimal("0"),
            },
            "economics_valid": platform_margin >= total_rider_revenue * self.config.min_platform_margin,
        }
    
    def _calculate_base_fare(self, distance_km: Decimal, duration_min: Decimal) -> Decimal:
        """Calculate base fare from distance and time."""
        distance_fare = distance_km * self.config.base_rate_per_km
        time_fare = duration_min * self.config.per_minute_rate
        total = self.config.base_fare_min + distance_fare + time_fare
        return max(total, self.config.min_fare_inr)
    
    def _get_commission_rate(self, driver_tier: str) -> Decimal:
        """Get commission rate based on driver tier."""
        tier = (driver_tier or "BASIC").strip().upper()
        if tier == "GOLD":
            return self.config.gold_commission / Decimal("100")
        elif tier == "SILVER":
            return self.config.silver_commission / Decimal("100")
        return self.config.basic_commission / Decimal("100")
    
    def _calculate_fees(self, fare: Decimal) -> Dict[str, Decimal]:
        """Calculate safety, insurance, and GST fees."""
        safety = self.config.safety_fee
        insurance = self.config.insurance_fee
        subtotal = fare + safety + insurance
        gst = subtotal * (self.config.gst_percent / Decimal("100"))
        return {
            "safety_fee": safety,
            "insurance_fee": insurance,
            "gst_amount": gst.quantize(Decimal("0.01"), ROUND_HALF_UP),
            "total_fees": (safety + insurance + gst).quantize(Decimal("0.01"), ROUND_HALF_UP),
        }
    
    def _apply_guardrails(
        self,
        rider_fare: Decimal,
        driver_payout: Decimal,
        base_fare: Decimal,
        mode: PricingMode,
    ) -> Tuple[Decimal, Decimal, bool, Optional[str]]:
        """
        Apply revenue protection guardrails.
        
        Prevents:
        - Negative margins
        - Excessive discounts
        - Below-minimum fares
        - Runaway surge pricing
        """
        triggered = False
        reason = None
        
        if rider_fare < self.config.min_fare_inr:
            rider_fare = self.config.min_fare_inr
            triggered = True
            reason = "min_fare_enforced"
        
        max_fare = base_fare * self.config.max_fare_multiplier
        if rider_fare > max_fare:
            rider_fare = max_fare
            triggered = True
            reason = "max_fare_cap"
        
        if mode == PricingMode.SHARED:
            max_discount = base_fare * self.config.max_discount_percent
            if (base_fare - rider_fare) > max_discount:
                rider_fare = base_fare - max_discount
                triggered = True
                reason = "max_discount_cap"
        
        if driver_payout > rider_fare * Decimal("0.95"):
            driver_payout = rider_fare * Decimal("0.90")
            triggered = True
            reason = "margin_protection"
        
        return rider_fare, driver_payout, triggered, reason


_engine = QuantumPricingEngine()


def calculate_price(
    distance_km: float,
    duration_min: float,
    mode: str = "private",
    surge_multiplier: float = 1.0,
    is_night: bool = False,
    is_rain: bool = False,
    driver_tier: str = "BASIC",
) -> PricingResult:
    """
    Module-level function for price calculation.
    
    Args:
        distance_km: Trip distance
        duration_min: Trip duration
        mode: "private" or "shared"
        surge_multiplier: Demand surge factor
        is_night: Night time pricing
        is_rain: Weather pricing
        driver_tier: BASIC/SILVER/GOLD
        
    Returns:
        PricingResult with full breakdown
    """
    pricing_mode = PricingMode.SHARED if mode.lower() == "shared" else PricingMode.PRIVATE
    return _engine.calculate_price(
        distance_km=distance_km,
        duration_min=duration_min,
        mode=pricing_mode,
        surge_multiplier=surge_multiplier,
        is_night=is_night,
        is_rain=is_rain,
        driver_tier=driver_tier,
    )


def calculate_driver_payout(
    rider_fare_inr: float,
    mode: str = "private",
    driver_tier: str = "BASIC",
) -> Tuple[float, float, Dict[str, Any]]:
    """
    Module-level function for driver payout calculation.
    
    Returns: (driver_payout, platform_margin, breakdown)
    """
    pricing_mode = PricingMode.SHARED if mode.lower() == "shared" else PricingMode.PRIVATE
    return _engine.calculate_driver_payout(
        rider_fare_inr=rider_fare_inr,
        mode=pricing_mode,
        driver_tier=driver_tier,
    )


def calculate_efficiency_dividend(
    total_revenue_inr: float,
    driver_payout_inr: float,
    platform_margin_inr: float,
    rider_fares: Dict[str, float],
    dividend_share_percent: float = 50.0,
    max_credit_percent: float = 40.0,
    context: Optional[DividendContext] = None,
    rider_contexts: Optional[Dict[str, DividendContext]] = None,
) -> DividendResult:
    """
    Calculate Dynamic Efficiency Dividends with agentic optimization (2050-style).
    
    Riders pay BASE price upfront. When 2nd/3rd passenger joins,
    savings are credited to wallet as cashback (earnings, not discount).
    
    Agentic Factors (multiply base dividend):
    - Seat Utilization Bonus: Higher fill = higher reward (up to 1.5x)
    - Loyalty Multiplier: High-value riders get priority credits
    - Churn Prevention: At-risk riders get boosted credits
    - Carbon Bonus: Environmental contribution bonus
    - Early Adopter: First shared riders get discovery bonus
    - Market Signal: Adjust based on demand/supply
    
    Formula:
        Surplus = Total_Revenue - Driver_Pay - Platform_Margin
        Dividend_Pool = Surplus * (dividend_share_percent / 100)
        Base_Credit = Dividend_Pool / num_riders
        Final_Credit = Base_Credit * Agentic_Multiplier
    
    Hard Constraint:
        Final_Credit CAPPED at 40% of individual fare (non-negotiable).
    
    Args:
        total_revenue_inr: Sum of all rider fares
        driver_payout_inr: Total driver payout
        platform_margin_inr: Platform's minimum retained margin
        rider_fares: Dict mapping rider_id -> their individual fare
        dividend_share_percent: % of surplus to distribute (default 50%)
        max_credit_percent: Max credit as % of individual fare (default 40%)
        context: Global DividendContext for vehicle/market state
        rider_contexts: Per-rider DividendContext for personalization
        
    Returns:
        DividendResult with per-rider credits and distribution details
    """
    total_rev = Decimal(str(max(0.0, total_revenue_inr)))
    driver_pay = Decimal(str(max(0.0, driver_payout_inr)))
    platform_margin = Decimal(str(max(0.0, platform_margin_inr)))
    share_pct = Decimal(str(min(max(0.0, dividend_share_percent), 100.0))) / Decimal("100")
    max_credit_pct = Decimal(str(min(max(0.0, max_credit_percent), 40.0))) / Decimal("100")
    
    num_riders = len(rider_fares)
    if num_riders == 0:
        return DividendResult(num_riders=0)
    
    surplus = total_rev - driver_pay - platform_margin
    
    if surplus <= Decimal("0"):
        return DividendResult(
            surplus_inr=float(surplus.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            num_riders=num_riders,
            platform_retained_inr=float(platform_margin.quantize(Decimal("0.01"), ROUND_HALF_UP)),
        )
    
    dividend_pool = surplus * share_pct
    base_per_rider = dividend_pool / Decimal(str(num_riders))
    
    ctx = context or DividendContext()
    rider_ctxs = rider_contexts or {}
    
    rider_credits: Dict[str, float] = {}
    capped_riders: List[str] = []
    total_distributed = Decimal("0")
    
    for rider_id, fare in rider_fares.items():
        fare_dec = Decimal(str(max(0.0, fare)))
        hard_cap = fare_dec * max_credit_pct
        
        rider_ctx = rider_ctxs.get(rider_id, ctx)
        multiplier = _compute_agentic_multiplier(ctx, rider_ctx)
        
        boosted_credit = base_per_rider * Decimal(str(multiplier))
        
        if boosted_credit > hard_cap:
            final_credit = hard_cap
            capped_riders.append(rider_id)
        else:
            final_credit = boosted_credit
        
        credit_rounded = float(final_credit.quantize(Decimal("0.01"), ROUND_HALF_UP))
        rider_credits[rider_id] = credit_rounded
        total_distributed += final_credit
    
    platform_retained = surplus - total_distributed + platform_margin
    
    return DividendResult(
        surplus_inr=float(surplus.quantize(Decimal("0.01"), ROUND_HALF_UP)),
        dividend_pool_inr=float(dividend_pool.quantize(Decimal("0.01"), ROUND_HALF_UP)),
        per_rider_credit_inr=float(base_per_rider.quantize(Decimal("0.01"), ROUND_HALF_UP)),
        num_riders=num_riders,
        rider_credits=rider_credits,
        capped_riders=capped_riders,
        total_distributed_inr=float(total_distributed.quantize(Decimal("0.01"), ROUND_HALF_UP)),
        platform_retained_inr=float(platform_retained.quantize(Decimal("0.01"), ROUND_HALF_UP)),
    )


def _compute_agentic_multiplier(
    vehicle_ctx: DividendContext,
    rider_ctx: DividendContext,
) -> float:
    """
    Compute agentic dividend multiplier based on 2050-style signals.
    
    Multi-factor optimization considering:
    1. Seat Utilization (more seats filled = higher reward)
    2. Rider Value (LTV, loyalty, referral potential)
    3. Churn Risk (at-risk riders get boosted credits)
    4. Market Dynamics (supply/demand, surge)
    5. Environmental Impact (carbon offset bonus)
    6. Entanglement Order (early joiners get discovery bonus)
    
    Returns multiplier in range [0.5, 2.0].
    Final credit still hard-capped at 40% of fare.
    """
    multiplier = Decimal("1.0")
    
    utilization = Decimal(str(vehicle_ctx.seat_utilization_ratio()))
    if utilization >= Decimal("0.75"):
        multiplier += Decimal("0.50")
    elif utilization >= Decimal("0.50"):
        multiplier += Decimal("0.25")
    elif utilization >= Decimal("0.25"):
        multiplier += Decimal("0.10")
    
    seats_filled = vehicle_ctx.seats_filled
    if seats_filled >= 4:
        multiplier += Decimal("0.30")
    elif seats_filled >= 3:
        multiplier += Decimal("0.20")
    elif seats_filled >= 2:
        multiplier += Decimal("0.10")
    
    if rider_ctx.is_high_value_rider():
        multiplier += Decimal("0.15")
    
    if rider_ctx.rider_loyalty_score >= 0.8:
        multiplier += Decimal("0.10")
    
    if rider_ctx.rider_referral_potential >= 0.7:
        multiplier += Decimal("0.10")
    
    churn_risk = Decimal(str(min(1.0, rider_ctx.rider_churn_risk)))
    if churn_risk >= Decimal("0.7"):
        multiplier += Decimal("0.25")
    elif churn_risk >= Decimal("0.5"):
        multiplier += Decimal("0.15")
    
    if rider_ctx.time_since_last_ride_days > 30:
        multiplier += Decimal("0.20")
    elif rider_ctx.time_since_last_ride_days > 14:
        multiplier += Decimal("0.10")
    
    dsr = Decimal(str(max(0.1, min(5.0, vehicle_ctx.demand_supply_ratio))))
    if dsr < Decimal("0.8"):
        multiplier += Decimal("0.15")
    elif dsr > Decimal("1.5"):
        multiplier -= Decimal("0.10")
    
    if vehicle_ctx.surge_active:
        multiplier -= Decimal("0.15")
    
    if vehicle_ctx.is_promotion_period:
        multiplier += Decimal("0.20")
    
    carbon_km = Decimal(str(max(0.0, vehicle_ctx.carbon_offset_km)))
    if carbon_km > Decimal("5.0"):
        multiplier += Decimal("0.10")
    
    route_eff = Decimal(str(min(1.5, max(0.5, vehicle_ctx.route_efficiency_score))))
    if route_eff >= Decimal("1.2"):
        multiplier += Decimal("0.10")
    
    seq = vehicle_ctx.entanglement_sequence
    if seq == 1:
        multiplier += Decimal("0.15")
    elif seq == 2:
        multiplier += Decimal("0.10")
    
    final = float(max(Decimal("0.5"), min(Decimal("2.0"), multiplier)))
    return round(final, 2)


def generate_pricing_strategy(
    distance_km: float,
    duration_min: float,
    surge_multiplier: float = 1.0,
    is_night: bool = False,
    is_rain: bool = False,
) -> PricingStrategy:
    """
    Generate UI pricing strategy with value anchoring.
    
    Strategy:
    - Display FULL base price (no discount shown)
    - Show potential cashback as earnings ("earn up to ₹X")
    - Anchors value high, making cashback feel like a reward
    
    Example:
        base_price = ₹200
        max_cashback = ₹80 (40% of fare)
        anchor_text = "Ride Private for ₹200 OR Share and earn up to ₹80 cashback."
    
    Returns:
        PricingStrategy with formatted UI text
    """
    private_result = _engine.calculate_price(
        distance_km=distance_km,
        duration_min=duration_min,
        mode=PricingMode.PRIVATE,
        surge_multiplier=surge_multiplier,
        is_night=is_night,
        is_rain=is_rain,
        driver_tier="BASIC",
    )
    
    base_price = private_result.rider_fare_inr
    max_cashback = round(base_price * 0.40, 2)
    
    private_label = f"Private · ₹{base_price:.0f}"
    shared_label = f"Share · ₹{base_price:.0f} + earn cashback"
    anchor_text = f"Ride Private for ₹{base_price:.0f} OR Share and earn up to ₹{max_cashback:.0f} cashback."
    
    return PricingStrategy(
        base_price_inr=base_price,
        max_cashback_inr=max_cashback,
        private_label=private_label,
        shared_label=shared_label,
        anchor_text=anchor_text,
    )


def format_dividend_notification(rider_id: str, credit_amount: float) -> Dict[str, Any]:
    """
    Format push notification payload for dividend credit.
    
    Returns:
        Dict with notification title, body, and data for push service
    """
    amount_str = f"₹{credit_amount:.0f}" if credit_amount >= 1 else f"₹{credit_amount:.2f}"
    
    return {
        "rider_id": rider_id,
        "notification": {
            "title": "Navigate Credits Mined! 💰",
            "body": f"New passenger added! You just mined {amount_str} in Navigate Credits.",
            "icon": "wallet_credit",
            "sound": "coin_drop",
        },
        "data": {
            "type": "WALLET_CREDIT",
            "amount_inr": credit_amount,
            "reason": "efficiency_dividend",
            "action": "VIEW_WALLET",
        },
    }
