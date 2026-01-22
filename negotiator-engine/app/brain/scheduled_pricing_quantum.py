"""
Level 2100 Scheduled Ride Pricing Engine - Quantum Edition

Predictive pricing with real-time data ingestion and fairness guarantees.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

from app.brain.scheduled_pricing import (
    ScheduledPricingEngine,
    ScheduledConfig,
    ScheduleWindow,
)
from app.brain.pricing_quantum import PricingMode, QuantumPricingEngine
from app.brain.ingestion_service import ingestion_engine
from app.brain.pricing_inputs import FAIRNESS_GUARDRAILS


@dataclass
class QuantumScheduledPricingResult:
    """Enhanced scheduled pricing result with quantum predictions."""
    locked_price_inr: float
    max_actual_price_inr: float
    advance_discount_percent: float
    discount_amount_inr: float
    
    # Quantum predictions
    predicted_surge: float
    predicted_weather_risk: float
    predicted_event_surge: float
    predicted_traffic_multiplier: float
    prediction_confidence: float
    
    # Guarantees
    price_lock_guarantee: bool
    guaranteed_pickup: bool
    cancellation_penalty_percent: float
    
    # Transparency
    pickup_time: str
    hours_until_pickup: float
    schedule_window: str
    breakdown: Dict[str, float]
    explanations: List[str]
    risk_factors: List[str]


class QuantumScheduledPricingEngine:
    """
    Level 2100 Scheduled Ride Pricing with predictive intelligence.
    
    Formula:
        Base = Standard ride calculation
        Predicted_Surge = ML model prediction (weather + events + traffic + historical)
        Advance_Discount = Discount based on booking window (0-15%)
        Locked_Price = Base × Predicted_Surge × (1 - Advance_Discount)
        Max_Actual = Locked_Price × 1.20 (20% cap guarantee)
        Final = Fairness_Guardrails(Locked_Price)
    
    Fairness Guarantees:
    - Price lock: Actual price never exceeds Max_Actual
    - Transparent predictions: Show why surge is expected
    - Loyal customer discounts
    - First-time user protection
    """
    
    def __init__(
        self,
        config: Optional[ScheduledConfig] = None,
        quantum_engine: Optional[QuantumPricingEngine] = None,
    ):
        self.base_engine = ScheduledPricingEngine(config, quantum_engine)
        self.config = config or ScheduledConfig()
        self.quantum_engine = quantum_engine or QuantumPricingEngine()
    
    async def calculate_quantum_scheduled_price(
        self,
        distance_km: float,
        duration_min: float,
        pickup_datetime: datetime,
        pickup_geohash: str,
        mode: PricingMode = PricingMode.PRIVATE,
        is_night: bool = False,
        is_rain: bool = False,
        driver_tier: str = "BASIC",
        # Customer attributes
        is_loyal_customer: bool = False,
        is_first_time: bool = False,
        is_subscriber: bool = False,
    ) -> QuantumScheduledPricingResult:
        """
        Calculate scheduled ride price with Level 2100 quantum predictions.
        
        Returns:
            QuantumScheduledPricingResult with predictive factors and guarantees
        """
        now = datetime.utcnow()
        hours_until = (pickup_datetime - now).total_seconds() / 3600.0
        
        if hours_until < 0:
            raise ValueError("Pickup time must be in the future")
        
        # 1. Determine schedule window
        schedule_window = self.base_engine._determine_window(hours_until)
        
        # 2. Get advance booking discount
        discount_pct = self.config.advance_discounts[schedule_window]
        
        # 3. Fetch God Variables for PREDICTIVE analysis
        # In production, this would query forecasted data for pickup_datetime
        # For now, we use current data + heuristics
        market = await ingestion_engine.get_market_context(geohash=pickup_geohash)
        
        # 4. Predict surge at pickup time using quantum factors
        predicted_surge, prediction_confidence, surge_factors = await self._predict_quantum_surge(
            pickup_datetime=pickup_datetime,
            pickup_geohash=pickup_geohash,
            market=market,
            distance_km=distance_km,
        )
        
        # 5. Calculate base price with predicted surge
        base_result = self.quantum_engine.calculate_price(
            distance_km=distance_km,
            duration_min=duration_min,
            mode=mode,
            surge_multiplier=predicted_surge,
            is_night=is_night,
            is_rain=is_rain,
            driver_tier=driver_tier,
        )
        
        base_price = Decimal(str(base_result.rider_fare_inr))
        
        # 6. Apply advance booking discount
        discount_amount = base_price * discount_pct
        locked_price = base_price - discount_amount
        
        # 7. Calculate max actual price (price lock guarantee)
        price_lock_cap = Decimal("1") + (self.config.price_lock_cap_percent / Decimal("100"))
        max_actual_price = locked_price * price_lock_cap
        
        # 8. Apply Fairness Guardrails
        final_locked_price, explanations = FAIRNESS_GUARDRAILS.apply_guardrails(
            base_price=float(base_price / (Decimal("1") + discount_pct)),  # Original base without surge
            calculated_price=float(locked_price),
            is_loyal=is_loyal_customer,
            is_first_time=is_first_time,
            is_subscriber=is_subscriber,
        )
        
        final_locked_dec = Decimal(str(final_locked_price))
        final_max_actual = final_locked_dec * price_lock_cap
        
        # 9. Cancellation penalty
        cancellation_penalty_pct = self.config.cancellation_penalties[schedule_window]
        
        # 10. Build transparency breakdown
        breakdown = {
            "base_price_without_surge": float(base_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "predicted_surge": predicted_surge,
            "prediction_confidence": prediction_confidence,
            "advance_discount_percent": float(discount_pct * 100),
            "discount_amount_inr": float(discount_amount.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "locked_price_before_fairness": float(locked_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "fairness_adjustment_inr": float((final_locked_dec - locked_price).quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "price_lock_cap_percent": float(self.config.price_lock_cap_percent),
        }
        
        # 11. Add predictive explanations
        risk_factors = []
        
        # Weather predictions
        if surge_factors.get("weather_risk", 0) > 1.1:
            if market.weather.flood_risk:
                risk_factors.append("🌊 Flood risk predicted at pickup time")
                explanations.append("Weather guarantee: Pickup guaranteed even in flood conditions")
            elif market.weather.rain_intensity > 5:
                risk_factors.append("🌧️ Heavy rain expected at pickup time")
        
        # Event predictions
        if surge_factors.get("event_surge", 0) > 1.3:
            risk_factors.append("🎉 Major event ending near pickup time")
            explanations.append("Event surge predicted: Price locked to protect you")
        
        # Traffic predictions
        if surge_factors.get("traffic_multiplier", 0) > 1.2:
            risk_factors.append("🚦 Heavy traffic expected at pickup time")
        
        # Advance booking benefits
        if discount_pct > 0:
            discount_percent = int(discount_pct * 100)
            explanations.append(f"💰 {discount_percent}% advance booking discount applied")
        
        # Price lock guarantee
        if predicted_surge > 1.2:
            explanations.append(f"🔒 Price locked: Maximum you'll pay is ₹{float(final_max_actual.quantize(Decimal('0.01'), ROUND_HALF_UP))}")
        
        return QuantumScheduledPricingResult(
            locked_price_inr=float(final_locked_dec.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            max_actual_price_inr=float(final_max_actual.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            advance_discount_percent=float(discount_pct * 100),
            discount_amount_inr=float(discount_amount.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            predicted_surge=predicted_surge,
            predicted_weather_risk=surge_factors.get("weather_risk", 1.0),
            predicted_event_surge=surge_factors.get("event_surge", 1.0),
            predicted_traffic_multiplier=surge_factors.get("traffic_multiplier", 1.0),
            prediction_confidence=prediction_confidence,
            price_lock_guarantee=True,
            guaranteed_pickup=True,
            cancellation_penalty_percent=float(cancellation_penalty_pct * 100),
            pickup_time=pickup_datetime.isoformat(),
            hours_until_pickup=hours_until,
            schedule_window=schedule_window.value,
            breakdown=breakdown,
            explanations=explanations,
            risk_factors=risk_factors,
        )
    
    async def _predict_quantum_surge(
        self,
        pickup_datetime: datetime,
        pickup_geohash: str,
        market: any,
        distance_km: float,
    ) -> Tuple[float, float, Dict[str, float]]:
        """
        Predict surge multiplier at pickup time using quantum factors.
        
        In production, this would use:
        - ML model trained on historical data
        - Weather forecasts (not current weather)
        - Event calendars
        - Traffic predictions
        - Historical patterns for this time/location
        
        Returns:
            (surge_multiplier, confidence, factors_dict)
        """
        hour = pickup_datetime.hour
        weekday = pickup_datetime.weekday()
        
        surge_factors = {}
        
        # 1. Base surge from supply-demand
        base_surge = market.supply_demand.get_surge_multiplier()
        surge_factors["supply_demand"] = base_surge
        
        # 2. Time-based patterns (historical)
        time_surge = 1.0
        if (7 <= hour <= 9) or (17 <= hour <= 20):
            time_surge = 1.3  # Peak hours
        elif hour >= 22 or hour <= 2:
            time_surge = 1.25  # Late night
        surge_factors["time_pattern"] = time_surge
        
        # 3. Weather prediction (using current as proxy for forecast)
        weather_risk = market.weather.get_weather_multiplier()
        surge_factors["weather_risk"] = weather_risk
        
        # 4. Event prediction
        event_surge = 1.0
        if market.event.event_type.value != "none":
            event_surge = market.event.get_event_multiplier(distance_from_event_km=2.0)
        surge_factors["event_surge"] = event_surge
        
        # 5. Traffic prediction
        traffic_mult = market.traffic.get_traffic_multiplier()
        surge_factors["traffic_multiplier"] = traffic_mult
        
        # 6. Weekend surge
        weekend_surge = 1.15 if weekday >= 5 else 1.0
        surge_factors["weekend"] = weekend_surge
        
        # 7. Long distance premium
        distance_surge = 1.1 if distance_km > 20 else 1.0
        surge_factors["long_distance"] = distance_surge
        
        # 8. Combine factors (multiplicative)
        combined_surge = (
            base_surge * 0.4 +  # 40% weight on supply-demand
            time_surge * 0.2 +  # 20% weight on time patterns
            weather_risk * 0.15 +  # 15% weight on weather
            event_surge * 0.15 +  # 15% weight on events
            traffic_mult * 0.10  # 10% weight on traffic
        )
        
        # Apply weekend and distance
        combined_surge *= weekend_surge
        combined_surge *= distance_surge
        
        # Cap surge
        combined_surge = min(combined_surge, 2.5)
        combined_surge = max(combined_surge, 0.8)
        
        # Confidence based on data quality
        # In production, this would be ML model confidence
        confidence = 0.75
        if market.event.event_type.value != "none":
            confidence = 0.85  # High confidence if event detected
        if market.weather.is_extreme:
            confidence = 0.90  # High confidence in extreme weather
        
        return round(combined_surge, 2), round(confidence, 2), surge_factors


# Module-level instance
_quantum_scheduled_engine = QuantumScheduledPricingEngine()


async def calculate_quantum_scheduled_price(
    distance_km: float,
    duration_min: float,
    pickup_datetime: datetime,
    pickup_geohash: str,
    mode: str = "private",
    is_night: bool = False,
    is_rain: bool = False,
    driver_tier: str = "BASIC",
    is_loyal_customer: bool = False,
    is_first_time: bool = False,
    is_subscriber: bool = False,
) -> QuantumScheduledPricingResult:
    """
    Module-level function for Level 2100 scheduled ride pricing.
    
    Returns:
        QuantumScheduledPricingResult with predictive factors and guarantees
    """
    pricing_mode = PricingMode.SHARED if mode.lower() == "shared" else PricingMode.PRIVATE
    
    return await _quantum_scheduled_engine.calculate_quantum_scheduled_price(
        distance_km=distance_km,
        duration_min=duration_min,
        pickup_datetime=pickup_datetime,
        pickup_geohash=pickup_geohash,
        mode=pricing_mode,
        is_night=is_night,
        is_rain=is_rain,
        driver_tier=driver_tier,
        is_loyal_customer=is_loyal_customer,
        is_first_time=is_first_time,
        is_subscriber=is_subscriber,
    )
