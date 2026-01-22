import asyncio
import json
import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, Optional

from redis.exceptions import ConnectionError as RedisConnectionError, TimeoutError as RedisTimeoutError
from shared.circuit_breaker import CircuitBreakerConfig, CircuitBreakerOpenError, get_circuit_breaker_with_config
from shared.logger import logger
from shared.redis_client import get_redis

from agents.treasurer.fallback_engine import FareContext, SmartFallbackCalculator
from agents.treasurer.models import FareEstimate, FareFinance, FarePricing, FareTrace, FareVehicle, NexusDataError


def _env(name: str, default: str) -> str:
    value = (os.getenv(name) or "").strip()
    return value if value else default


class NexusClient:
    _instance: Optional["NexusClient"] = None

    def __new__(cls) -> "NexusClient":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return

        self._inbox = _env("NEXUS_INBOX", "NEXUS_INBOX")
        self._verdict_prefix = _env("NEXUS_VERDICT_PREFIX", "NEXUS_VERDICT")
        self._shadow_inbox = _env("SHADOW_INBOX", "SHADOW_INBOX")
        self._shadow_verdict_prefix = _env("SHADOW_VERDICT_PREFIX", "SHADOW_VERDICT")
        self._timeout_ms = int(_env("NEXUS_RPC_TIMEOUT_MS", "1500"))
        self._allow_dev_auth_bypass = (os.getenv("ALLOW_DEV_AUTH_BYPASS") or "").strip().lower() in {"1", "true", "yes", "y"}

        self._fallback = SmartFallbackCalculator()

        # Isolate RPC thread work from the default asyncio threadpool.
        # During Redis blackout, other background tasks can occupy the global pool and starve /fares/simulate.
        self._rpc_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="nexus_rpc")

        self._breaker = get_circuit_breaker_with_config(
            "nexus_rpc",
            CircuitBreakerConfig(
                failure_threshold=int(_env("NEXUS_CB_FAILURE_THRESHOLD", "3")),
                success_threshold=int(_env("NEXUS_CB_SUCCESS_THRESHOLD", "1")),
                timeout=float(_env("NEXUS_CB_OPEN_SECONDS", "30")),
                window_seconds=float(_env("NEXUS_CB_WINDOW_SECONDS", "10")),
                expected_exception=(Exception,),
            ),
            logger=logger,
        )

        self._initialized = True

    def get_fare_quote(self, trace_id: str, context: FareContext) -> FareEstimate:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(self.get_fare_quote_async(trace_id, context))
        raise RuntimeError("Use await NexusClient.get_fare_quote_async(...) in async contexts")

    async def get_fare_quote_async(self, trace_id: str, context: FareContext) -> FareEstimate:
        try:
            return await self._breaker.call_async(self._get_fare_quote_uncached, trace_id, context)
        except CircuitBreakerOpenError as e:
            return self._fallback_estimate(trace_id, context, reason=f"circuit_open:{e}")
        except (RedisConnectionError, RedisTimeoutError) as e:
            return self._fallback_estimate(trace_id, context, reason=f"redis_unavailable:{e}")
        except TimeoutError as e:
            return self._fallback_estimate(trace_id, context, reason=f"timeout:{e}")
        except NexusDataError as e:
            return self._fallback_estimate(trace_id, context, reason=f"bad_data:{e}")
        except Exception as e:
            return self._fallback_estimate(trace_id, context, reason=f"error:{e}")

    async def _get_fare_quote_uncached(self, trace_id: str, context: FareContext) -> FareEstimate:
        # Redis client/socket/DNS failures can block longer than our RPC timeout.
        # Bound the overall call so /fares/simulate returns quickly during blackout tests.
        loop = asyncio.get_running_loop()
        verdict_future = loop.run_in_executor(self._rpc_executor, self._rpc_call, trace_id, context)
        verdict = await asyncio.wait_for(
            verdict_future,
            timeout=max((self._timeout_ms / 1000.0) + 0.5, 2.0),
        )
        estimate = self._parse_estimate(trace_id, context, verdict)
        estimate.raw = verdict
        return estimate

    async def quote(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        trace_id = str(inputs.get("trace_id") or "").strip() or uuid.uuid4().hex[:16]
        ctx = FareContext(
            trace_id=trace_id,
            vehicle_type=str(inputs.get("vehicle_type") or inputs.get("vehicle_code") or "auto"),
            dist_km=float(inputs.get("dist_km") or 0),
            time_min=float(inputs.get("time_min") or 0),
            driver_sub=str(inputs.get("driver_sub") or inputs.get("driver_sub_tier") or inputs.get("driver_subscription") or "BASIC"),
            is_shadow=bool(inputs.get("is_shadow")) or self._allow_dev_auth_bypass,
            confirmed_time=bool(inputs.get("confirmed_time")),
            request_type=str(inputs.get("request_type") or "QUOTE"),
            booking_timestamp_ms=(
                int(inputs.get("booking_timestamp_ms"))
                if inputs.get("booking_timestamp_ms") is not None
                else (int(inputs.get("booking_time_ms")) if inputs.get("booking_time_ms") is not None else None)
            ),
            cancellation_reason=(str(inputs.get("cancellation_reason") or "").strip() or None),
        )

        estimate = await self.get_fare_quote_async(trace_id, ctx)
        return self._estimate_to_verdict_dict(estimate)

    async def get_cancellation_quote(self, trace_id: str, vehicle_type: str, booking_time_ms: int) -> Dict[str, Any]:
        ctx = FareContext(
            trace_id=str(trace_id),
            vehicle_type=str(vehicle_type or "auto"),
            dist_km=0.0,
            time_min=0.0,
            driver_sub="BASIC",
            is_shadow=self._allow_dev_auth_bypass,
            confirmed_time=False,
            request_type="CANCEL",
            booking_timestamp_ms=int(booking_time_ms),
            cancellation_reason=None,
        )
        estimate = await self.get_fare_quote_async(str(trace_id), ctx)
        return self._estimate_to_verdict_dict(estimate)

    def _rpc_call(self, trace_id: str, context: FareContext) -> Dict[str, Any]:
        redis_client = get_redis()
        use_shadow = bool(context.is_shadow) or self._allow_dev_auth_bypass
        inbox = self._shadow_inbox if use_shadow else self._inbox
        verdict_prefix = self._shadow_verdict_prefix if use_shadow else self._verdict_prefix

        channel = f"{verdict_prefix}:{trace_id}"
        cache_key = f"{channel}:CACHE"

        pubsub = redis_client.pubsub(ignore_subscribe_messages=True)
        pubsub.subscribe(channel)

        payload = {
            "trace_id": trace_id,
            "inputs": {
                "trace_id": trace_id,
                "request_type": str(getattr(context, "request_type", "QUOTE") or "QUOTE"),
                "booking_timestamp_ms": getattr(context, "booking_timestamp_ms", None),
                "cancellation_reason": getattr(context, "cancellation_reason", None),
                "vehicle_type": context.vehicle_type,
                "vehicle_code": context.vehicle_type,
                "dist_km": context.dist_km,
                "time_min": context.time_min,
                "confirmed_time": bool(context.confirmed_time),
            },
        }
        redis_client.lpush(inbox, json.dumps(payload))

        deadline = time.time() + (self._timeout_ms / 1000.0)
        try:
            while time.time() < deadline:
                cached = None
                try:
                    cached = redis_client.get(cache_key)
                except Exception:
                    cached = None

                if cached:
                    return json.loads(cached)

                msg = pubsub.get_message(timeout=0.1)
                if msg and msg.get("data"):
                    data = msg["data"]
                    if isinstance(data, str):
                        return json.loads(data)
                    return json.loads(data.decode("utf-8"))

            raise TimeoutError("nexus rpc timeout")
        finally:
            try:
                pubsub.unsubscribe(channel)
                pubsub.close()
            except Exception:
                pass

    def _require_keys(self, verdict: Dict[str, Any]) -> None:
        final = (verdict or {}).get("final")
        if not isinstance(final, dict):
            raise NexusDataError("missing final")
        pricing = final.get("pricing")
        if not isinstance(pricing, dict):
            raise NexusDataError("missing final.pricing")
        if pricing.get("total") is None:
            raise NexusDataError("missing final.pricing.total")
        if pricing.get("gst_amount") is None or pricing.get("gst_percent") is None:
            raise NexusDataError("missing gst fields")

    def _parse_estimate(self, trace_id: str, context: FareContext, verdict: Dict[str, Any]) -> FareEstimate:
        self._require_keys(verdict)
        final = verdict.get("final") or {}
        vehicle = final.get("vehicle") or {}
        pricing = final.get("pricing") or {}
        finance = final.get("finance") or {}

        return FareEstimate(
            trace_id=str(trace_id),
            trace=FareTrace(
                source=str((final.get("trace") or {}).get("source") or "NEXUS"),
                shadow=bool(context.is_shadow),
                reason=str((final.get("trace") or {}).get("reason") or "") or None,
            ),
            vehicle=FareVehicle(
                vehicle_type=str(vehicle.get("vehicle_type") or context.vehicle_type),
                pricing_model=str(vehicle.get("pricing_model") or "DISTANCE_TIME"),
                hourly_rate=vehicle.get("hourly_rate"),
                billed_hours=vehicle.get("billed_hours"),
                confirmed_time=bool(vehicle.get("confirmed_time")),
                min_shift_hours=vehicle.get("min_shift_hours"),
                proposed_fare=vehicle.get("proposed_fare"),
            ),
            pricing=FarePricing(
                base_fare=float(pricing.get("base_fare") or 0),
                safety_fee=float(pricing.get("safety_fee") or 0),
                insurance_fee=float(pricing.get("insurance_fee") or 0),
                gst_percent=float(pricing.get("gst_percent") or 0),
                gst_amount=float(pricing.get("gst_amount") or 0),
                total=float(pricing.get("total") or 0),
            ),
            finance=FareFinance(
                commission_percent=float(finance.get("commission_percent") or 0),
                commission_amount=float(finance.get("commission_amount") or 0),
            ),
            raw=None,
        )

    def _fallback_estimate(self, trace_id: str, context: FareContext, reason: str) -> FareEstimate:
        estimate = self._fallback.calculate(context)
        estimate.trace = FareTrace(source="fallback", shadow=bool(context.is_shadow), reason=reason)
        return estimate

    def _estimate_to_verdict_dict(self, estimate: FareEstimate) -> Dict[str, Any]:
        is_fallback = (estimate.trace.source or "").strip().lower() == "fallback"
        reason = estimate.trace.reason

        final = {
            "trace": {"source": estimate.trace.source, "shadow": bool(estimate.trace.shadow), "reason": reason},
            "vehicle": estimate.vehicle.model_dump(),
            "pricing": estimate.pricing.model_dump(),
            "finance": estimate.finance.model_dump(),
        }

        return {
            "trace_id": estimate.trace_id,
            "fallback": bool(is_fallback),
            "reason": reason,
            "votes": {},
            "final": final,
        }
