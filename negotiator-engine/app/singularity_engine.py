from __future__ import annotations

import os
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from loguru import logger

from app.core.connections import ConnectionManager


def _env_str(name: str, default: str) -> str:
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return str(default)
    return str(raw)


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return int(default)
    try:
        return int(float(raw))
    except Exception:
        return int(default)


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not str(raw).strip():
        return float(default)
    try:
        return float(raw)
    except Exception:
        return float(default)


def _to_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _to_int(value: Any) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(float(value))
    except Exception:
        return None


def _clamp01(x: float) -> float:
    return max(0.0, min(1.0, float(x)))


def _norm_inverse(v: Optional[float], v_min: float, v_max: float, fallback: float) -> float:
    if v is None:
        return float(fallback)
    if v_max <= v_min:
        return 1.0
    return _clamp01((v_max - float(v)) / (v_max - v_min))


def _norm_direct(v: Optional[float], v_min: float, v_max: float, fallback: float) -> float:
    if v is None:
        return float(fallback)
    if v_max <= v_min:
        return 1.0
    return _clamp01((float(v) - v_min) / (v_max - v_min))


@dataclass(frozen=True)
class SingularitySettings:
    redis_latency_threshold_ms: int
    ghosting_network_latency_cutoff_ms: int
    safety_score_threshold: float

    hungry_multiplier: float
    hungry_ratio_threshold: float

    ghosting_penalty_weight: float

    patience_low_threshold: float

    window_demand_gt_supply_seconds: float
    window_supply_gte_demand_seconds: float
    window_low_patience_seconds: float

    elasticity_factor_key: str
    demand_key: str
    supply_key: str

    rider_weight_price: float
    rider_weight_eta: float
    rider_weight_distance: float

    driver_weight_price: float
    driver_weight_eta: float
    driver_weight_distance: float

    nash_epsilon: float

    @classmethod
    def from_env(cls) -> "SingularitySettings":
        return cls(
            redis_latency_threshold_ms=_env_int("SINGULARITY_REDIS_LATENCY_THRESHOLD_MS", 100),
            ghosting_network_latency_cutoff_ms=_env_int("SINGULARITY_GHOSTING_NETWORK_LATENCY_CUTOFF_MS", 500),
            safety_score_threshold=_env_float("SINGULARITY_SAFETY_SCORE_THRESHOLD", 0.5),
            hungry_multiplier=_env_float("SINGULARITY_HUNGRY_MULTIPLIER", 1.25),
            hungry_ratio_threshold=_env_float("SINGULARITY_HUNGRY_RATIO_THRESHOLD", 0.9),
            ghosting_penalty_weight=_env_float("SINGULARITY_GHOSTING_PENALTY_WEIGHT", 0.2),
            patience_low_threshold=_env_float("SINGULARITY_PATIENCE_LOW_THRESHOLD", 0.2),
            window_demand_gt_supply_seconds=_env_float("SINGULARITY_WINDOW_DEMAND_GT_SUPPLY_SECONDS", 60.0),
            window_supply_gte_demand_seconds=_env_float("SINGULARITY_WINDOW_SUPPLY_GTE_DEMAND_SECONDS", 300.0),
            window_low_patience_seconds=_env_float("SINGULARITY_WINDOW_LOW_PATIENCE_SECONDS", 45.0),
            elasticity_factor_key=_env_str("SINGULARITY_ELASTICITY_FACTOR_KEY", "singularity:elasticity_factor"),
            demand_key=_env_str("SINGULARITY_DEMAND_KEY", "singularity:demand"),
            supply_key=_env_str("SINGULARITY_SUPPLY_KEY", "singularity:supply"),
            rider_weight_price=_env_float("SINGULARITY_RIDER_WEIGHT_PRICE", 0.55),
            rider_weight_eta=_env_float("SINGULARITY_RIDER_WEIGHT_ETA", 0.30),
            rider_weight_distance=_env_float("SINGULARITY_RIDER_WEIGHT_DISTANCE", 0.15),
            driver_weight_price=_env_float("SINGULARITY_DRIVER_WEIGHT_PRICE", 0.65),
            driver_weight_eta=_env_float("SINGULARITY_DRIVER_WEIGHT_ETA", 0.15),
            driver_weight_distance=_env_float("SINGULARITY_DRIVER_WEIGHT_DISTANCE", 0.20),
            nash_epsilon=_env_float("SINGULARITY_NASH_EPSILON", 1e-6),
        )


class SingularityEngine:
    def __init__(
        self,
        *,
        manager: Optional[ConnectionManager] = None,
        settings: Optional[SingularitySettings] = None,
    ) -> None:
        self._manager = manager or ConnectionManager()
        self._settings = settings or SingularitySettings.from_env()

    def _redis_get(self, redis_client, key: str) -> Tuple[Optional[str], int]:
        start = time.perf_counter()
        raw = redis_client.get(key)
        latency_ms = int((time.perf_counter() - start) * 1000.0)
        if raw is None:
            return None, latency_ms
        return str(raw), latency_ms

    def _fetch_market(self) -> Tuple[Optional[float], Optional[int], Optional[int], Optional[int]]:
        try:
            redis_client = self._manager.get_redis_client()

            ef_raw, ef_lat = self._redis_get(redis_client, self._settings.elasticity_factor_key)
            d_raw, d_lat = self._redis_get(redis_client, self._settings.demand_key)
            s_raw, s_lat = self._redis_get(redis_client, self._settings.supply_key)

            ef = _to_float(ef_raw)
            demand = _to_int(d_raw)
            supply = _to_int(s_raw)

            return ef, demand, supply, max(ef_lat, d_lat, s_lat)
        except Exception as e:
            logger.warning(f"singularity market read failed: {e}")
            return None, None, None, None

    def _compute_window_seconds(
        self,
        *,
        candidates: List[Dict[str, Any]],
        demand: Optional[int],
        supply: Optional[int],
        elasticity_factor: Optional[float],
    ) -> float:
        if demand is not None and supply is not None and supply > 0 and demand > supply:
            window = float(self._settings.window_demand_gt_supply_seconds)
        else:
            window = float(self._settings.window_supply_gte_demand_seconds)

        min_patience: Optional[float] = None
        for c in candidates:
            p = _to_float(c.get("patience"))
            if p is None:
                p = _to_float(c.get("patience_elasticity"))
            if p is None:
                continue
            min_patience = p if min_patience is None else min(min_patience, p)

        if min_patience is not None and min_patience < float(self._settings.patience_low_threshold):
            window = min(window, float(self._settings.window_low_patience_seconds))

        if elasticity_factor is not None:
            ef = float(elasticity_factor)
            if ef > 0:
                ef = max(0.25, min(4.0, ef))
                window = window / ef

        window = max(float(self._settings.window_low_patience_seconds), window)
        window = min(float(self._settings.window_supply_gte_demand_seconds), window)
        return float(window)

    def _is_hungry(self, candidate: Dict[str, Any]) -> bool:
        cur = _to_float(candidate.get("current_earnings_velocity"))
        avg = _to_float(candidate.get("rolling_7d_earnings_velocity"))
        if cur is None or avg is None or avg <= 0:
            return False
        return (cur / avg) < float(self._settings.hungry_ratio_threshold)

    def _ghosting_penalty(self, candidate: Dict[str, Any], context: Dict[str, Any]) -> float:
        safety = _to_float(context.get("safety_score"))
        if safety is None:
            safety = _to_float(candidate.get("safety_score"))

        net_latency = _to_int(context.get("network_latency_ms"))
        if net_latency is None:
            net_latency = _to_int(candidate.get("network_latency_ms"))

        if safety is not None and safety < float(self._settings.safety_score_threshold):
            return 0.0
        if net_latency is not None and net_latency > int(self._settings.ghosting_network_latency_cutoff_ms):
            return 0.0

        g = _to_float(candidate.get("ghosting_score"))
        if g is None:
            meta = candidate.get("metadata")
            if isinstance(meta, dict):
                g = _to_float(meta.get("ghosting_score"))
        g = g if g is not None else 0.0
        return _clamp01(float(self._settings.ghosting_penalty_weight) * _clamp01(g))

    def _static_proximity(self, candidates: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        def key(c: Dict[str, Any]) -> Tuple[float, float, float]:
            dist = _to_float(c.get("distance_km"))
            eta = _to_float(c.get("eta_min"))
            price = _to_float(c.get("bid_price"))
            return (
                dist if dist is not None else float("inf"),
                eta if eta is not None else float("inf"),
                price if price is not None else float("inf"),
            )

        best: Optional[Dict[str, Any]] = None
        best_key: Optional[Tuple[float, float, float]] = None
        for c in candidates:
            k = key(c)
            if best is None or (best_key is not None and k < best_key):
                best = c
                best_key = k
        return best

    def resolve(
        self,
        *,
        trace_id: str,
        candidates: List[Dict[str, Any]],
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        ctx = dict(context or {})

        ef, demand, supply, redis_latency_ms = self._fetch_market()
        window_seconds = self._compute_window_seconds(
            candidates=candidates,
            demand=demand,
            supply=supply,
            elasticity_factor=ef,
        )

        if not candidates:
            return {
                "trace_id": trace_id,
                "strategy": "none",
                "winner_driver_id": None,
                "winner_bid_price": None,
                "window_seconds": window_seconds,
                "redis_latency_ms": redis_latency_ms,
                "elasticity_factor": ef,
                "demand": demand,
                "supply": supply,
                "scores": {},
            }

        if redis_latency_ms is not None and redis_latency_ms > int(self._settings.redis_latency_threshold_ms):
            winner = self._static_proximity(candidates)
            return {
                "trace_id": trace_id,
                "strategy": "static_proximity",
                "winner_driver_id": (winner or {}).get("driver_id"),
                "winner_bid_price": _to_float((winner or {}).get("bid_price")),
                "window_seconds": window_seconds,
                "redis_latency_ms": redis_latency_ms,
                "elasticity_factor": ef,
                "demand": demand,
                "supply": supply,
                "scores": {},
            }

        prices = [_to_float(c.get("bid_price")) for c in candidates]
        etas = [_to_float(c.get("eta_min")) for c in candidates]
        dists = [_to_float(c.get("distance_km")) for c in candidates]

        price_vals = [p for p in prices if p is not None]
        eta_vals = [e for e in etas if e is not None]
        dist_vals = [d for d in dists if d is not None]

        p_min = min(price_vals) if price_vals else 0.0
        p_max = max(price_vals) if price_vals else 1.0
        e_min = min(eta_vals) if eta_vals else 0.0
        e_max = max(eta_vals) if eta_vals else 1.0
        d_min = min(dist_vals) if dist_vals else 0.0
        d_max = max(dist_vals) if dist_vals else 1.0

        scores: Dict[str, Dict[str, Any]] = {}
        winner: Optional[Dict[str, Any]] = None
        winner_score: Optional[float] = None

        for c in candidates:
            driver_id = str(c.get("driver_id") or "").strip()
            if not driver_id:
                continue

            bid_price = _to_float(c.get("bid_price"))
            eta = _to_float(c.get("eta_min"))
            dist = _to_float(c.get("distance_km"))

            rider_price = _norm_inverse(bid_price, p_min, p_max, 0.5)
            driver_price = _norm_direct(bid_price, p_min, p_max, 0.5)
            eta_score = _norm_inverse(eta, e_min, e_max, 0.5)
            dist_score = _norm_inverse(dist, d_min, d_max, 0.5)

            rider_u = (
                float(self._settings.rider_weight_price) * rider_price
                + float(self._settings.rider_weight_eta) * eta_score
                + float(self._settings.rider_weight_distance) * dist_score
            )

            driver_u = (
                float(self._settings.driver_weight_price) * driver_price
                + float(self._settings.driver_weight_eta) * eta_score
                + float(self._settings.driver_weight_distance) * dist_score
            )

            base = (rider_u + float(self._settings.nash_epsilon)) * (driver_u + float(self._settings.nash_epsilon))

            penalty = self._ghosting_penalty(c, ctx)
            hungry = self._is_hungry(c)

            score = base * (float(self._settings.hungry_multiplier) if hungry else 1.0) * (1.0 - penalty)

            scores[driver_id] = {
                "rider_utility": rider_u,
                "driver_utility": driver_u,
                "nash_base": base,
                "ghosting_penalty": penalty,
                "hungry": hungry,
                "final_score": score,
                "bid_price": bid_price,
                "eta_min": eta,
                "distance_km": dist,
            }

            if winner is None or winner_score is None or score > winner_score:
                winner = c
                winner_score = score

        return {
            "trace_id": trace_id,
            "strategy": "nash_pareto",
            "winner_driver_id": (winner or {}).get("driver_id"),
            "winner_bid_price": _to_float((winner or {}).get("bid_price")),
            "window_seconds": window_seconds,
            "redis_latency_ms": redis_latency_ms,
            "elasticity_factor": ef,
            "demand": demand,
            "supply": supply,
            "scores": scores,
        }
