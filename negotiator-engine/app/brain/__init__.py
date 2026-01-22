"""
Quantum Brain Module - Navigate 2045

Multi-dimensional feature space for real-time ride matching and pricing optimization.
Optimized for minimal memory footprint and vectorized operations.
"""

from app.brain.schemas import (
    RiderProfile,
    DriverProfile,
    RideContext,
    FeatureVector,
    MatchResult,
    PricingResult,
)
from app.brain.registry import (
    VehicleType,
    VehicleState,
    VehicleCapacity,
    can_entangle,
    get_available_capacity,
)
from app.brain.dispatcher import (
    find_quantum_match,
    entangle_riders,
    publish_wallet_credit_events,
    MatchType,
    EntanglementResult,
)
from app.brain.pricing_quantum import (
    calculate_price,
    calculate_driver_payout,
    calculate_efficiency_dividend,
    generate_pricing_strategy,
    format_dividend_notification,
    PricingMode,
    DividendResult,
    DividendContext,
    PricingStrategy,
)

__all__ = [
    "RiderProfile",
    "DriverProfile",
    "RideContext",
    "FeatureVector",
    "MatchResult",
    "PricingResult",
    "VehicleType",
    "VehicleState",
    "VehicleCapacity",
    "can_entangle",
    "get_available_capacity",
    "find_quantum_match",
    "entangle_riders",
    "publish_wallet_credit_events",
    "MatchType",
    "EntanglementResult",
    "calculate_price",
    "calculate_driver_payout",
    "calculate_efficiency_dividend",
    "generate_pricing_strategy",
    "format_dividend_notification",
    "PricingMode",
    "DividendResult",
    "DividendContext",
    "PricingStrategy",
]
