from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from app.agents.base import RequestType
from app.agents.growth_agent import GrowthAgent
from app.core import event_loop
from app.route_manager import ManifestStop, _validate_velocity


class _FakeResult:
    def __init__(self, mappings_first=None, scalar=None):
        self._mappings_first = mappings_first
        self._scalar = scalar

    def mappings(self):
        return self

    def first(self):
        return None

    def scalar_one_or_none(self):
        return None

    def scalar_one(self):
        return 1


class _FakeSession:
    async def execute(self, *_args, **_kwargs):
        return _FakeResult()

    async def commit(self):
        return None

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


async def _test_grace_buffer_cancellation_trigger() -> None:
    fixed_now_ms = 1_700_000_000_000
    booking_created_at_ms = fixed_now_ms - 125_001

    with patch.object(event_loop.time, "time", return_value=fixed_now_ms / 1000.0):
        ctx = event_loop._build_context(
            {
                "city_id": "GLOBAL",
                "vehicle_type": "mini_bus",
                "request_type": "CANCEL",
                "booking_created_at_ms": booking_created_at_ms,
            },
            "trace123",
            is_shadow=False,
        )

    assert ctx.duration_held_ms is not None
    assert abs((ctx.duration_held_ms / 1000.0) - 120.001) < 1e-6

    async def _fake_fetch_vehicle_matrix_async(_db_session, _code):
        return {
            "base_fare": 100.0,
        }

    with patch("app.agents.growth_agent.fetch_vehicle_matrix_async", new=_fake_fetch_vehicle_matrix_async):
        resp = await GrowthAgent().run(ctx, _FakeSession())

    assert resp.suggested_price is not None
    assert resp.reasoning == "Cancellation > 120s"


async def _test_smart_haggler_round_capped() -> None:
    ctx = event_loop._build_context(
        {
            "city_id": "GLOBAL",
            "vehicle_type": "auto",
            "request_type": "QUOTE",
            "customer_bid": 10.0,
            "driver_floor": 200.0,
            "driver_ceiling": 400.0,
            "surge_multiplier": 1.0,
            "negotiation_round": 10,
        },
        "trace456",
        is_shadow=False,
    )

    async def _fake_fetch_vehicle_matrix_async(_db_session, _code):
        return {
            "base_fare": 100.0,
        }

    with patch("app.agents.growth_agent.fetch_vehicle_matrix_async", new=_fake_fetch_vehicle_matrix_async):
        resp = await GrowthAgent().run(ctx, _FakeSession())

    assert resp.suggested_price == 200.0
    assert resp.reasoning == "FINAL_OFFER"
    assert ctx.request_type == RequestType.QUOTE


def _test_manifest_teleportation_velocity_reject() -> None:
    stops = [
        ManifestStop(lat=12.9716, lon=77.5946, timestamp_ms=0),
        ManifestStop(lat=13.9716, lon=78.5946, timestamp_ms=1_000),
    ]

    try:
        _validate_velocity(stops)
    except Exception as e:
        detail = getattr(e, "detail", None)
        if isinstance(detail, dict) and detail.get("error") == "INVALID_MANIFEST_VELOCITY":
            return
        raise

    raise AssertionError("Expected INVALID_MANIFEST_VELOCITY rejection")


async def main() -> None:
    await _test_grace_buffer_cancellation_trigger()
    await _test_smart_haggler_round_capped()
    _test_manifest_teleportation_velocity_reject()
    print("audit_checks: ok")


if __name__ == "__main__":
    asyncio.run(main())
