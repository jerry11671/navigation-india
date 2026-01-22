from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.auth import UserContext, get_current_user
from app.core.database import get_db
from app.core.redis import get_redis_client
from app.models.preferences import DriverPreferences, RiderPreferences

router = APIRouter()

_PREFERENCES_CACHE_TTL_S = 60 * 60 * 24


class AutoBidPreferencesPatch(BaseModel):
    auto_bid_enabled: Optional[bool] = None
    min_profit_margin: Optional[float] = Field(default=None)


class AutoBidPreferencesOut(BaseModel):
    auto_bid_enabled: bool = False
    min_profit_margin: float = 0.0


@router.patch("/preferences/auto-bid")
async def patch_auto_bid_preferences(
    payload: AutoBidPreferencesPatch,
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis_client: Optional[Redis] = Depends(get_redis_client),
) -> dict:
    if payload.auto_bid_enabled is True:
        entitlement = (current_user.entitlement or "").strip().upper()
        if entitlement != "PREMIUM":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Premium Subscription Required for Auto-Bid",
            )

    claims = current_user.claims or {}
    has_driver_claim = claims.get("driver_id") is not None
    has_rider_claim = claims.get("passenger_id") is not None or claims.get("rider_id") is not None

    update_driver = has_driver_claim or (not has_driver_claim and not has_rider_claim)
    update_rider = has_rider_claim or (not has_driver_claim and not has_rider_claim)

    driver_prefs: Optional[DriverPreferences] = None
    rider_prefs: Optional[RiderPreferences] = None

    async with session.begin():
        if update_driver:
            driver_prefs = await session.get(DriverPreferences, current_user.user_id)
            if driver_prefs is None:
                driver_prefs = DriverPreferences(user_id=current_user.user_id)
            if payload.auto_bid_enabled is not None:
                driver_prefs.auto_bid_enabled = payload.auto_bid_enabled
            if payload.min_profit_margin is not None:
                driver_prefs.min_profit_margin = payload.min_profit_margin
            session.add(driver_prefs)

        if update_rider:
            rider_prefs = await session.get(RiderPreferences, current_user.user_id)
            if rider_prefs is None:
                rider_prefs = RiderPreferences(user_id=current_user.user_id)
            if payload.auto_bid_enabled is not None:
                rider_prefs.auto_bid_enabled = payload.auto_bid_enabled
            if payload.min_profit_margin is not None:
                rider_prefs.min_profit_margin = payload.min_profit_margin
            session.add(rider_prefs)

    effective_auto_bid_enabled = False
    effective_min_profit_margin = 0.0
    if update_driver and driver_prefs is not None:
        effective_auto_bid_enabled = bool(driver_prefs.auto_bid_enabled)
        effective_min_profit_margin = float(driver_prefs.min_profit_margin or 0.0)
    elif update_rider and rider_prefs is not None:
        effective_auto_bid_enabled = bool(rider_prefs.auto_bid_enabled)
        effective_min_profit_margin = float(rider_prefs.min_profit_margin or 0.0)

    if redis_client is not None:
        cache_key = f"user:{current_user.user_id}:preferences"
        cache_payload = {
            "auto_bid": effective_auto_bid_enabled,
            "min_margin": effective_min_profit_margin,
        }
        try:
            await redis_client.set(
                cache_key,
                json.dumps(cache_payload, separators=(",", ":"), sort_keys=True),
                ex=_PREFERENCES_CACHE_TTL_S,
            )
        except Exception:
            pass

    return {"status": "ok"}


@router.get("/preferences/auto-bid")
async def get_auto_bid_preferences(
    current_user: UserContext = Depends(get_current_user),
    session: AsyncSession = Depends(get_db),
    redis_client: Optional[Redis] = Depends(get_redis_client),
) -> AutoBidPreferencesOut:
    cache_key = f"user:{current_user.user_id}:preferences"
    if redis_client is not None:
        cached: Optional[str]
        try:
            cached = await redis_client.get(cache_key)
        except Exception:
            cached = None

        if cached:
            try:
                parsed = json.loads(cached)
            except Exception:
                parsed = None

            if isinstance(parsed, dict):
                auto_bid_value = parsed.get("auto_bid")
                if auto_bid_value is None:
                    auto_bid_value = parsed.get("auto_bid_enabled")

                min_margin_value = parsed.get("min_margin")
                if min_margin_value is None:
                    min_margin_value = parsed.get("min_profit_margin")

                return AutoBidPreferencesOut(
                    auto_bid_enabled=bool(auto_bid_value) if auto_bid_value is not None else False,
                    min_profit_margin=float(min_margin_value or 0.0),
                )

    claims: dict[str, Any] = current_user.claims or {}
    has_driver_claim = claims.get("driver_id") is not None
    has_rider_claim = claims.get("passenger_id") is not None or claims.get("rider_id") is not None

    prefs: Optional[DriverPreferences | RiderPreferences]
    if has_rider_claim and not has_driver_claim:
        prefs = await session.get(RiderPreferences, current_user.user_id)
        if prefs is None:
            prefs = await session.get(DriverPreferences, current_user.user_id)
    else:
        prefs = await session.get(DriverPreferences, current_user.user_id)
        if prefs is None and has_rider_claim:
            prefs = await session.get(RiderPreferences, current_user.user_id)

    auto_bid_enabled = bool(prefs.auto_bid_enabled) if prefs is not None else False
    min_profit_margin = float((prefs.min_profit_margin if prefs is not None else None) or 0.0)

    response = AutoBidPreferencesOut(
        auto_bid_enabled=auto_bid_enabled,
        min_profit_margin=min_profit_margin,
    )

    if redis_client is not None:
        cache_payload = {
            "auto_bid": response.auto_bid_enabled,
            "min_margin": response.min_profit_margin,
        }
        try:
            await redis_client.set(
                cache_key,
                json.dumps(cache_payload, separators=(",", ":"), sort_keys=True),
                ex=_PREFERENCES_CACHE_TTL_S,
            )
        except Exception:
            pass

    return response
