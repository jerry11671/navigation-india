"""
Level 2100 Cargo Pricing Engine - Quantum Edition

Ingests real-time chaotic data for intelligent cargo pricing with fairness guarantees.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional, Tuple

from app.brain.cargo_pricing import (
    CargoPricingEngine,
    CargoConfig,
    WeightCategory,
    VolumeCategory,
    FragilityLevel,
    UrgencyLevel,
)
from app.brain.ingestion_service import ingestion_engine
from app.brain.pricing_inputs import (
    MarketContext,
    BackhaulContext,
    FAIRNESS_GUARDRAILS,
)


@dataclass
class QuantumCargoPricingResult:
    """Enhanced cargo pricing result with quantum factors."""
    base_price_inr: float
    final_price_inr: float
    driver_payout_inr: float
    platform_margin_inr: float
    
    # Quantum multipliers
    weather_multiplier: float
    traffic_multiplier: float
    urgency_multiplier: float
    backhaul_discount: float
    driver_incentive: float
    
    # Transparency
    breakdown: Dict[str, float]
    explanations: List[str]
    fairness_applied: bool
    market_context: Dict[str, any]


@dataclass
class SharedCargoRequest:
    """Request for shared cargo pricing (multi-sender consolidation)."""
    sender_id: str
    weight_kg: float
    volume_category: VolumeCategory
    origin_geohash: str
    destination_geohash: str
    urgency: UrgencyLevel
    fragility: FragilityLevel


class QuantumCargoPricingEngine:
    """
    Level 2100 Cargo Pricing with real-time data ingestion.
    
    Formula:
        Base = Standard cargo calculation
        Weather_Adj = Base × weather_multiplier (rain, flood risk)
        Traffic_Adj = Weather_Adj × traffic_multiplier (congestion, incidents)
        Backhaul_Adj = Traffic_Adj × backhaul_discount (return cargo opportunity)
        Driver_Adj = Backhaul_Adj × driver_incentive (burnout compensation)
        Final = Fairness_Guardrails(Driver_Adj)
    
    Fairness Guarantees:
    - Never exceed 3x base price
    - Transparent explanations for all surges
    - Loyal customer discounts
    - First-time user protection
    """
    
    def __init__(self, config: Optional[CargoConfig] = None):
        self.base_engine = CargoPricingEngine(config)
        self.config = config or CargoConfig()
    
    async def calculate_quantum_cargo_price(
        self,
        distance_km: float,
        duration_min: float,
        weight_kg: float,
        volume_category: VolumeCategory,
        fragility: FragilityLevel,
        urgency: UrgencyLevel,
        origin_geohash: str,
        destination_geohash: str,
        declared_value_inr: float = 0.0,
        loading_time_min: int = 0,
        num_floors: int = 0,
        num_stops: int = 1,
        requires_proof: bool = False,
        is_return_trip: bool = False,
        driver_id: Optional[str] = None,
        # Customer attributes
        is_loyal_customer: bool = False,
        is_first_time: bool = False,
        is_subscriber: bool = False,
    ) -> QuantumCargoPricingResult:
        """
        Calculate cargo price with Level 2100 quantum factors.
        
        Returns:
            QuantumCargoPricingResult with full transparency
        """
        # 1. Get base price from standard engine
        base_result = self.base_engine.calculate_cargo_price(
            distance_km=distance_km,
            duration_min=duration_min,
            weight_kg=weight_kg,
            volume_category=volume_category,
            fragility=fragility,
            urgency=urgency,
            declared_value_inr=declared_value_inr,
            loading_time_min=loading_time_min,
            num_floors=num_floors,
            num_stops=num_stops,
            requires_proof=requires_proof,
            is_return_trip=is_return_trip,
            surge_multiplier=1.0,  # We'll apply quantum surge separately
        )
        
        base_price = Decimal(str(base_result.rider_fare_inr))
        
        # 2. Fetch God Variables (real-time market context)
        market = await ingestion_engine.get_market_context(
            geohash=origin_geohash,
            driver_id=driver_id,
        )
        
        # 3. Calculate quantum multipliers
        
        # A. Weather Risk Premium
        weather_mult = Decimal(str(market.weather.get_weather_multiplier()))
        
        # B. Traffic Friction Premium
        traffic_mult = Decimal(str(market.traffic.get_traffic_multiplier()))
        
        # C. Urgency-based surge (from base engine)
        urgency_mult = self.config.urgency_multipliers[urgency]
        
        # D. Backhaul Opportunity Discount
        backhaul = await self._calculate_backhaul_opportunity(
            origin_geohash, destination_geohash, weight_kg
        )
        backhaul_discount = Decimal(str(backhaul.get_backhaul_discount()))
        
        # E. Driver Incentive (burnout compensation)
        driver_incentive = Decimal("1.0")
        if market.driver and market.driver.needs_incentive():
            driver_incentive = Decimal(str(market.driver.get_incentive_multiplier()))
        
        # 4. Apply multipliers sequentially
        price_after_weather = base_price * weather_mult
        price_after_traffic = price_after_weather * traffic_mult
        price_after_backhaul = price_after_traffic * backhaul_discount
        price_after_driver = price_after_backhaul  # Driver incentive affects payout, not price
        
        calculated_price = price_after_driver
        
        # 5. Apply Fairness Guardrails
        final_price, explanations = FAIRNESS_GUARDRAILS.apply_guardrails(
            base_price=float(base_price),
            calculated_price=float(calculated_price),
            is_loyal=is_loyal_customer,
            is_first_time=is_first_time,
            is_subscriber=is_subscriber,
        )
        
        final_price_dec = Decimal(str(final_price))
        
        # 6. Calculate driver payout with incentive
        commission_rate = self.config.commission_percent / Decimal("100")
        base_driver_payout = final_price_dec * (Decimal("1") - commission_rate)
        driver_payout = base_driver_payout * driver_incentive
        
        # 7. Platform margin
        platform_margin = final_price_dec - driver_payout
        
        # 8. Build transparency breakdown
        breakdown = {
            "base_price": float(base_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "distance_km": distance_km,
            "weight_kg": weight_kg,
            "volume_category": volume_category.value,
            "fragility": fragility.value,
            "urgency": urgency.value,
            
            # Quantum factors
            "weather_multiplier": float(weather_mult),
            "weather_impact_inr": float((price_after_weather - base_price).quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "traffic_multiplier": float(traffic_mult),
            "traffic_impact_inr": float((price_after_traffic - price_after_weather).quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "backhaul_discount": float(backhaul_discount),
            "backhaul_savings_inr": float((price_after_traffic - price_after_backhaul).quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "driver_incentive": float(driver_incentive),
            
            # Final
            "calculated_price": float(calculated_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "fairness_adjustment_inr": float((final_price_dec - calculated_price).quantize(Decimal("0.01"), ROUND_HALF_UP)),
        }
        
        # 9. Add contextual explanations
        if weather_mult > 1.1:
            if market.weather.flood_risk:
                explanations.append("🌊 Flood risk: Guaranteed delivery with extra safety measures")
            elif market.weather.rain_intensity > 5:
                explanations.append("🌧️ Heavy rain: Additional time and care required")
        
        if traffic_mult > 1.2:
            if market.traffic.incident_count > 0:
                explanations.append(f"⚠️ {market.traffic.incident_count} traffic incident(s): Route adjustments needed")
            else:
                explanations.append("🚦 Heavy traffic: Extended delivery time")
        
        if backhaul_discount < 1.0:
            savings_pct = int((1.0 - float(backhaul_discount)) * 100)
            explanations.append(f"♻️ Backhaul optimization: {savings_pct}% discount (return cargo available)")
        
        if driver_incentive > 1.0:
            explanations.append("👨‍✈️ Driver incentive applied for challenging conditions")
        
        return QuantumCargoPricingResult(
            base_price_inr=float(base_price.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            final_price_inr=float(final_price_dec.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            driver_payout_inr=float(driver_payout.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            platform_margin_inr=float(platform_margin.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            weather_multiplier=float(weather_mult),
            traffic_multiplier=float(traffic_mult),
            urgency_multiplier=float(urgency_mult),
            backhaul_discount=float(backhaul_discount),
            driver_incentive=float(driver_incentive),
            breakdown=breakdown,
            explanations=explanations,
            fairness_applied=len(explanations) > 0,
            market_context={
                "geohash": market.geohash,
                "timestamp": market.timestamp,
                "rain_intensity": market.weather.rain_intensity,
                "traffic_friction": market.traffic.friction_score,
                "demand_supply_ratio": market.supply_demand.demand_supply_ratio,
            },
        )
    
    async def calculate_shared_cargo_price(
        self,
        requests: List[SharedCargoRequest],
        route_distance_km: float,
        route_duration_min: float,
    ) -> Dict[str, any]:
        """
        Calculate pricing for shared cargo (multiple senders, one vehicle).
        
        Formula:
            Individual_Base = Standard cargo price for each sender
            Consolidation_Discount = 20-40% based on utilization
            Sender_Price = Individual_Base × (1 - Consolidation_Discount)
            Driver_Payout = Sum(Individual_Base) × 1.2 (20% bonus for complexity)
            Platform_Margin = Sum(Sender_Prices) - Driver_Payout
        
        Args:
            requests: List of cargo requests to consolidate
            route_distance_km: Total route distance
            route_duration_min: Total route duration
            
        Returns:
            Pricing breakdown for each sender + driver + platform
        """
        if not requests:
            return {"error": "No cargo requests provided"}
        
        # Calculate individual prices
        individual_prices = []
        total_weight = 0.0
        
        for req in requests:
            # Get base price for each cargo
            base_result = self.base_engine.calculate_cargo_price(
                distance_km=route_distance_km / len(requests),  # Approximate per-sender distance
                duration_min=route_duration_min / len(requests),
                weight_kg=req.weight_kg,
                volume_category=req.volume_category,
                fragility=req.fragility,
                urgency=req.urgency,
            )
            
            individual_prices.append({
                "sender_id": req.sender_id,
                "individual_price": base_result.rider_fare_inr,
                "weight_kg": req.weight_kg,
            })
            
            total_weight += req.weight_kg
        
        # Calculate consolidation discount based on utilization
        num_senders = len(requests)
        if num_senders >= 4:
            consolidation_discount = 0.40  # 40% discount for 4+ senders
        elif num_senders == 3:
            consolidation_discount = 0.30  # 30% discount for 3 senders
        elif num_senders == 2:
            consolidation_discount = 0.20  # 20% discount for 2 senders
        else:
            consolidation_discount = 0.0
        
        # Calculate sender prices with discount
        sender_pricing = []
        total_sender_revenue = Decimal("0")
        
        for item in individual_prices:
            individual = Decimal(str(item["individual_price"]))
            discounted = individual * (Decimal("1") - Decimal(str(consolidation_discount)))
            
            sender_pricing.append({
                "sender_id": item["sender_id"],
                "individual_price_inr": float(individual.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "shared_price_inr": float(discounted.quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "savings_inr": float((individual - discounted).quantize(Decimal("0.01"), ROUND_HALF_UP)),
                "savings_percent": consolidation_discount * 100,
                "weight_kg": item["weight_kg"],
            })
            
            total_sender_revenue += discounted
        
        # Driver gets 20% bonus for handling multiple cargos
        sum_individual = sum(Decimal(str(p["individual_price"])) for p in individual_prices)
        driver_payout = sum_individual * Decimal("1.20")
        
        # Platform margin
        platform_margin = total_sender_revenue - driver_payout
        
        return {
            "success": True,
            "pricing_type": "shared_cargo",
            "num_senders": num_senders,
            "total_weight_kg": total_weight,
            "consolidation_discount_percent": consolidation_discount * 100,
            "sender_pricing": sender_pricing,
            "driver_payout_inr": float(driver_payout.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "platform_margin_inr": float(platform_margin.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "total_sender_revenue_inr": float(total_sender_revenue.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            "explanation": f"Shared cargo with {num_senders} senders: {int(consolidation_discount * 100)}% discount per sender, driver gets 20% bonus",
        }
    
    async def _calculate_backhaul_opportunity(
        self,
        origin_geohash: str,
        destination_geohash: str,
        weight_kg: float,
    ) -> BackhaulContext:
        """
        Calculate backhaul opportunity (return cargo probability).
        
        In production:
        - Query cargo demand database for return route
        - Check historical backhaul success rate
        - Consider time of day, day of week patterns
        
        For now, use heuristic based on zone types.
        """
        # Simplified: Assume higher backhaul probability for commercial zones
        # In production, this would query real cargo demand data
        
        # Mock: 40% probability of finding return cargo
        return_probability = 0.4
        
        return BackhaulContext(
            has_return_cargo=False,  # Would be True if confirmed booking
            return_probability=return_probability,
            return_distance_km=0.0,
            empty_km_saved=0.0,
        )


# Module-level instance
_quantum_cargo_engine = QuantumCargoPricingEngine()


async def calculate_quantum_cargo_price(
    distance_km: float,
    duration_min: float,
    weight_kg: float,
    volume_category: str,
    fragility: str,
    urgency: str,
    origin_geohash: str,
    destination_geohash: str,
    declared_value_inr: float = 0.0,
    loading_time_min: int = 0,
    num_floors: int = 0,
    num_stops: int = 1,
    requires_proof: bool = False,
    is_return_trip: bool = False,
    driver_id: Optional[str] = None,
    is_loyal_customer: bool = False,
    is_first_time: bool = False,
    is_subscriber: bool = False,
) -> QuantumCargoPricingResult:
    """
    Module-level function for Level 2100 cargo pricing.
    
    Returns:
        QuantumCargoPricingResult with real-time factors and transparency
    """
    return await _quantum_cargo_engine.calculate_quantum_cargo_price(
        distance_km=distance_km,
        duration_min=duration_min,
        weight_kg=weight_kg,
        volume_category=VolumeCategory(volume_category.lower()),
        fragility=FragilityLevel(fragility.lower()),
        urgency=UrgencyLevel(urgency.lower()),
        origin_geohash=origin_geohash,
        destination_geohash=destination_geohash,
        declared_value_inr=declared_value_inr,
        loading_time_min=loading_time_min,
        num_floors=num_floors,
        num_stops=num_stops,
        requires_proof=requires_proof,
        is_return_trip=is_return_trip,
        driver_id=driver_id,
        is_loyal_customer=is_loyal_customer,
        is_first_time=is_first_time,
        is_subscriber=is_subscriber,
    )
