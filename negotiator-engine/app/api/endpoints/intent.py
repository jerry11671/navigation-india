from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.auth import UserPayload, get_current_user
from app.core.config import settings
from app.core.connections import ConnectionManager
from app.core.events import EVENT_RIDE_REQUEST
from app.core.nervous_system import EventProducer
from app.schemas.intent import RideIntentRequest, RideIntentResponse
from fastapi_limiter.depends import RateLimiter
from app.core.rate_limit import rate_limit_callback

router = APIRouter()
manager = ConnectionManager()

_LOCK_TTL_SECONDS = 5
_AUCTION_TTL_SECONDS = 600

_GEO_ACTIVE_AUCTIONS_KEY = "geo:active_auctions"

_UNLOCK_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
  return redis.call('del', KEYS[1])
end
return 0
"""


def _write_auction_state(
    *,
    redis_client: Any,
    auction_id: str,
    user_id: str,
    payload: RideIntentRequest,
    now: datetime,
    expires_at: datetime,
) -> None:
    state_key = f"auction:{auction_id}:state"
    active_key = f"user:{user_id}:active_auction"

    origin_addr = payload.origin.address or ""
    dest_addr = payload.dest.address or ""

    mapping: Dict[str, str] = {
        "auction_id": auction_id,
        "user_id": user_id,
        "auto_bid": "1" if bool(payload.auto_bid) else "0",
        "origin_lat": str(float(payload.origin.lat)),
        "origin_lon": str(float(payload.origin.lon)),
        "origin_address": origin_addr,
        "dest_lat": str(float(payload.dest.lat)),
        "dest_lon": str(float(payload.dest.lon)),
        "dest_address": dest_addr,
        "created_at": str(int(now.timestamp())),
        "expires_at": str(int(expires_at.timestamp())),
        "status": "ACTIVE",
    }

    pipe = redis_client.pipeline()
    pipe.hset(state_key, mapping=mapping)
    pipe.expire(state_key, _AUCTION_TTL_SECONDS)
    pipe.geoadd(_GEO_ACTIVE_AUCTIONS_KEY, {auction_id: (float(payload.origin.lon), float(payload.origin.lat))})
    pipe.set(active_key, auction_id, ex=_AUCTION_TTL_SECONDS)
    pipe.execute()


def _read_existing_auction(
    *,
    redis_client: Any,
    user_id: str,
) -> Optional[Dict[str, str]]:
    active_key = f"user:{user_id}:active_auction"
    auction_id = redis_client.get(active_key)
    if not isinstance(auction_id, str) or not auction_id.strip():
        return None

    auction_id = auction_id.strip()
    state_key = f"auction:{auction_id}:state"
    state = redis_client.hgetall(state_key)
    if not isinstance(state, dict) or not state:
        pipe = redis_client.pipeline()
        pipe.delete(active_key)
        pipe.delete(state_key)
        pipe.zrem(_GEO_ACTIVE_AUCTIONS_KEY, auction_id)
        pipe.execute()
        return None

    state_user = str(state.get("user_id") or "").strip()
    if state_user and state_user != user_id:
        pipe = redis_client.pipeline()
        pipe.delete(active_key)
        pipe.delete(state_key)
        pipe.zrem(_GEO_ACTIVE_AUCTIONS_KEY, auction_id)
        pipe.execute()
        return None

    status_raw = str(state.get("status") or "").strip().upper()
    if status_raw and status_raw != "ACTIVE":
        pipe = redis_client.pipeline()
        pipe.delete(active_key)
        pipe.delete(state_key)
        pipe.zrem(_GEO_ACTIVE_AUCTIONS_KEY, auction_id)
        pipe.execute()
        return None

    expires_epoch = state.get("expires_at")
    if expires_epoch is not None:
        try:
            if int(expires_epoch) <= int(datetime.now(timezone.utc).timestamp()):
                pipe = redis_client.pipeline()
                pipe.delete(active_key)
                pipe.delete(state_key)
                pipe.zrem(_GEO_ACTIVE_AUCTIONS_KEY, auction_id)
                pipe.execute()
                return None
        except Exception:
            pass

    state["auction_id"] = auction_id
    return state


@router.post(
    "/intent",
    response_model=RideIntentResponse,
    dependencies=[Depends(RateLimiter(times=10, minutes=1, callback=rate_limit_callback))],
)
async def create_bid_intent(
    payload: RideIntentRequest,
    user: UserPayload = Depends(get_current_user),
) -> RideIntentResponse:
    if bool(payload.auto_bid) and str(user.entitlement or "").strip().upper() != "PREMIUM":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "PREMIUM_REQUIRED"},
        )

    redis_client = manager.get_redis_client()

    user_id = str(user.user_id or "").strip()
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "INVALID_TOKEN"})

    lock_key = f"lock:user:{user_id}"
    lock_value = uuid.uuid4().hex

    acquired = await asyncio.to_thread(redis_client.set, lock_key, lock_value, nx=True, ex=_LOCK_TTL_SECONDS)
    if not acquired:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={"error": "REQUEST_IN_PROGRESS"},
        )

    try:
        existing_state = await asyncio.to_thread(_read_existing_auction, redis_client=redis_client, user_id=user_id)
        if existing_state is not None:
            auction_id = str(existing_state.get("auction_id") or "").strip()
            expires_epoch = existing_state.get("expires_at")
            expires_at: datetime
            try:
                expires_at = datetime.fromtimestamp(int(expires_epoch or 0), tz=timezone.utc)
            except Exception:
                expires_at = datetime.now(timezone.utc) + timedelta(seconds=_AUCTION_TTL_SECONDS)

            published_key = f"auction:{auction_id}:ride_request_published"
            published = await asyncio.to_thread(redis_client.get, published_key)
            if not (isinstance(published, str) and published.strip()):
                producer = EventProducer(manager)
                publish_result = await producer.publish_ride_event(
                    ride_id=auction_id,
                    event_type=EVENT_RIDE_REQUEST,
                    rider_id=user_id,
                    trace_id=auction_id,
                    payload=dict(existing_state),
                )
                if not publish_result.ok:
                    raise HTTPException(
                        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                        detail={"error": "STREAM_UNAVAILABLE"},
                    )
                await asyncio.to_thread(redis_client.set, published_key, publish_result.entry_id or "1", ex=_AUCTION_TTL_SECONDS)

            websocket_url = f"{settings.WS_BASE_URL.rstrip('/')}/auction/{auction_id}"
            return RideIntentResponse(auction_id=auction_id, websocket_url=websocket_url, expires_at=expires_at)

        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=_AUCTION_TTL_SECONDS)
        auction_id = uuid.uuid4().hex

        await asyncio.to_thread(
            _write_auction_state,
            redis_client=redis_client,
            auction_id=auction_id,
            user_id=user_id,
            payload=payload,
            now=now,
            expires_at=expires_at,
        )

        producer = EventProducer(manager)
        publish_result = await producer.publish_ride_event(
            ride_id=auction_id,
            event_type=EVENT_RIDE_REQUEST,
            rider_id=user_id,
            trace_id=auction_id,
            timestamp_ms=int(now.timestamp() * 1000),
            payload={
                "origin_lat": float(payload.origin.lat),
                "origin_lon": float(payload.origin.lon),
                "origin_address": payload.origin.address,
                "dest_lat": float(payload.dest.lat),
                "dest_lon": float(payload.dest.lon),
                "dest_address": payload.dest.address,
                "auto_bid": bool(payload.auto_bid),
                "expires_at": int(expires_at.timestamp()),
            },
        )
        if not publish_result.ok:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={"error": "STREAM_UNAVAILABLE"},
            )

        await asyncio.to_thread(
            redis_client.set,
            f"auction:{auction_id}:ride_request_published",
            publish_result.entry_id or "1",
            ex=_AUCTION_TTL_SECONDS,
        )

        websocket_url = f"{settings.WS_BASE_URL.rstrip('/')}/auction/{auction_id}"
        return RideIntentResponse(auction_id=auction_id, websocket_url=websocket_url, expires_at=expires_at)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail={"error": "REDIS_UNAVAILABLE"})
    finally:
        try:
            await asyncio.to_thread(redis_client.eval, _UNLOCK_SCRIPT, 1, lock_key, lock_value)
        except Exception:
            pass
