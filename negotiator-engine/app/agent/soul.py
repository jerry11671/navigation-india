from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional

from app.brain.pricing_quantum import calculate_price


class SoulStrategy(str, Enum):
    HUNTER = "HUNTER"
    FLOW = "FLOW"


def _safe_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(value)))


@dataclass
class AgentSoul:
    driver_id: str
    strategy: SoulStrategy = SoulStrategy.FLOW

    risk: float = 0.5
    ghosting_score: float = 0.0
    current_earnings_velocity: float = 1.0
    rolling_7d_earnings_velocity: float = 1.0

    def decide_bid(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        distance_km = _safe_float(market_data.get("distance_km"))
        duration_min = _safe_float(market_data.get("duration_min"))
        surge_multiplier = _safe_float(market_data.get("surge_multiplier")) or 1.0
        is_night_time = bool(market_data.get("is_night_time") or market_data.get("is_night") or False)

        base_price: Optional[float] = None
        if distance_km is not None and duration_min is not None:
            try:
                pricing = calculate_price(
                    distance_km=float(distance_km),
                    duration_min=float(duration_min),
                    mode="private",
                    surge_multiplier=float(surge_multiplier),
                    is_night=bool(is_night_time),
                )
                base_price = float(pricing.rider_fare_inr)
            except Exception:
                base_price = None

        driver_floor = _safe_float(market_data.get("driver_floor"))
        driver_ceiling = _safe_float(market_data.get("driver_ceiling"))

        if base_price is None:
            if driver_floor is not None and driver_ceiling is not None and driver_ceiling >= driver_floor:
                base_price = (driver_floor + driver_ceiling) / 2.0
            elif driver_floor is not None:
                base_price = driver_floor
            else:
                base_price = 120.0

        min_price = driver_floor if driver_floor is not None else base_price * 0.85
        max_price = driver_ceiling if driver_ceiling is not None else base_price * 1.25
        if max_price < min_price:
            max_price = min_price

        jitter = random.random()
        if self.strategy == SoulStrategy.HUNTER:
            bid_price = min_price + jitter * 0.18 * (max_price - min_price)
        else:
            bid_price = min_price + (0.45 + jitter * 0.55) * (max_price - min_price)

        eta_min = _safe_float(market_data.get("eta_min"))
        if eta_min is None:
            eta_min = 3.0 + random.random() * 10.0
        else:
            eta_min = max(1.0, float(eta_min) + (random.random() - 0.5) * 2.0)

        if distance_km is None:
            distance_km = 1.0 + random.random() * 12.0

        bid_price = float(round(_clamp(bid_price, 0.0, 1e9), 2))
        eta_min = float(round(_clamp(eta_min, 0.1, 1e6), 2))
        distance_km = float(round(_clamp(distance_km, 0.0, 1e6), 2))

        return {
            "driver_id": self.driver_id,
            "bid_price": bid_price,
            "eta_min": eta_min,
            "distance_km": distance_km,
            "ghosting_score": float(round(_clamp(self.ghosting_score, 0.0, 1.0), 3)),
            "current_earnings_velocity": float(self.current_earnings_velocity),
            "rolling_7d_earnings_velocity": float(self.rolling_7d_earnings_velocity),
            "metadata": {
                "strategy": self.strategy.value,
                "risk": float(round(_clamp(self.risk, 0.0, 1.0), 3)),
            },
        }

    def accept_chain(self, offer: Dict[str, Any]) -> bool:
        offered = _safe_float(offer.get("bid_price"))
        if offered is None:
            offered = _safe_float(offer.get("price"))

        floor = _safe_float(offer.get("driver_floor"))
        if floor is None:
            floor = _safe_float(offer.get("min_price"))

        if floor is not None and offered is not None and offered < floor:
            return False

        base_prob = 0.85 if self.strategy == SoulStrategy.HUNTER else 0.7
        risk = _clamp(self.risk, 0.0, 1.0)
        prob = base_prob + (0.10 * (1.0 - risk))
        return random.random() < _clamp(prob, 0.0, 0.98)
