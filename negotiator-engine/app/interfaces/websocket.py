from __future__ import annotations

import asyncio
import json
from typing import Any, Dict, Optional, Set, Tuple

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from loguru import logger

from app.core.connections import ConnectionManager
from app.core.events import STREAM_CHAIN, STREAM_SENTINEL
from app.sentinel.utils import try_parse_json


router = APIRouter()


class ConnectionManagerWS:
    def __init__(self) -> None:
        self._connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, data: Any) -> None:
        async with self._lock:
            conns = list(self._connections)

        if not conns:
            return

        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.discard(ws)


_ws_manager = ConnectionManagerWS()


class AuctionConnectionManagerWS:
    def __init__(self) -> None:
        self._connections: Dict[str, Set[WebSocket]] = {}
        self._lock = asyncio.Lock()

    async def connect(self, auction_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.setdefault(auction_id, set()).add(websocket)

    async def disconnect(self, auction_id: str, websocket: WebSocket) -> None:
        async with self._lock:
            conns = self._connections.get(auction_id)
            if not conns:
                return
            conns.discard(websocket)
            if not conns:
                self._connections.pop(auction_id, None)

    async def broadcast(self, auction_id: str, data: Any) -> None:
        async with self._lock:
            conns = list(self._connections.get(auction_id, set()))

        if not conns:
            return

        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                conns = self._connections.get(auction_id)
                if not conns:
                    return
                for ws in dead:
                    conns.discard(ws)
                if not conns:
                    self._connections.pop(auction_id, None)


_auction_ws_manager = AuctionConnectionManagerWS()


class VisualCortexConnectionManagerWS:
    def __init__(self) -> None:
        self._connections: Set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        async with self._lock:
            self._connections.add(websocket)

    async def disconnect(self, websocket: WebSocket) -> None:
        async with self._lock:
            self._connections.discard(websocket)

    async def broadcast(self, data: Any) -> None:
        async with self._lock:
            conns = list(self._connections)

        if not conns:
            return

        dead: list[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)

        if dead:
            async with self._lock:
                for ws in dead:
                    self._connections.discard(ws)


_visual_cortex_ws_manager = VisualCortexConnectionManagerWS()


_VISUAL_CORTEX_STREAMS: Tuple[str, ...] = (STREAM_CHAIN, STREAM_SENTINEL)


def _normalize_stream_fields(fields: Any) -> Dict[str, Any]:
    if isinstance(fields, dict):
        out: Dict[str, Any] = {}
        for k, v in fields.items():
            out[str(k)] = try_parse_json(v)
        payload = out.get("payload")
        if isinstance(payload, str):
            parsed = try_parse_json(payload)
            if isinstance(parsed, dict):
                out["payload"] = parsed
        return out

    parsed = try_parse_json(fields)
    if isinstance(parsed, dict):
        return parsed

    return {}


def _wrap_stream_event(stream: str, entry_id: str, fields: Any) -> Dict[str, Any]:
    event = _normalize_stream_fields(fields)
    event.setdefault("stream", stream)
    event.setdefault("stream_entry_id", entry_id)
    return event


async def start_visual_cortex_listener(stop_event: asyncio.Event) -> None:
    manager = ConnectionManager()

    last_ids: Dict[str, str] = {s: "$" for s in _VISUAL_CORTEX_STREAMS}

    while not stop_event.is_set():
        try:
            redis_client = manager.get_redis_client()
            items = await asyncio.to_thread(redis_client.xread, streams=last_ids, block=1000, count=100)
            if not items:
                continue

            for stream, entries in items:
                stream_s = str(stream)
                for entry_id, fields in entries or []:
                    entry_id_s = str(entry_id)
                    last_ids[stream_s] = entry_id_s
                    payload = _wrap_stream_event(stream_s, entry_id_s, fields)
                    await _visual_cortex_ws_manager.broadcast(payload)
        except Exception as e:
            logger.error(f"visual cortex listener error: {e}")
            await asyncio.sleep(0.5)


def _extract_auction_id(payload: Any) -> Optional[str]:
    if not isinstance(payload, dict):
        return None

    for key in ("auction_id", "auctionId", "ride_id", "rideId"):
        raw = payload.get(key)
        if raw is None:
            continue
        value = str(raw).strip()
        if value:
            return value

    nested = payload.get("payload")
    if isinstance(nested, dict):
        for key in ("auction_id", "auctionId", "ride_id", "rideId"):
            raw = nested.get(key)
            if raw is None:
                continue
            value = str(raw).strip()
            if value:
                return value

    return None


async def start_live_negotiations_listener(stop_event: asyncio.Event) -> None:
    """Subscribe to Redis channel 'live_negotiations' and broadcast to connected WS clients."""

    manager = ConnectionManager()
    redis_client = manager.get_redis_client()

    loop = asyncio.get_running_loop()
    queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=500)

    def _redis_listen_blocking() -> None:
        pubsub = None
        try:
            pubsub = redis_client.pubsub(ignore_subscribe_messages=True)
            pubsub.subscribe("live_negotiations")

            for msg in pubsub.listen():
                if stop_event.is_set():
                    break
                if not isinstance(msg, dict):
                    continue
                if msg.get("type") != "message":
                    continue

                raw = msg.get("data")
                if raw is None:
                    continue

                try:
                    payload = json.loads(raw)
                except Exception:
                    continue

                try:
                    loop.call_soon_threadsafe(queue.put_nowait, payload)
                except Exception:
                    continue
        except Exception as e:
            logger.error(f"live_negotiations redis listener error: {e}")
        finally:
            try:
                if pubsub is not None:
                    pubsub.close()
            except Exception:
                pass

    listener_task = asyncio.create_task(asyncio.to_thread(_redis_listen_blocking))

    try:
        while not stop_event.is_set():
            try:
                payload = await asyncio.wait_for(queue.get(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            auction_id = _extract_auction_id(payload)
            if auction_id is not None:
                await _auction_ws_manager.broadcast(auction_id, payload)
            await _ws_manager.broadcast(payload)
    finally:
        stop_event.set()
        listener_task.cancel()
        try:
            await listener_task
        except Exception:
            pass


@router.websocket("/live_negotiations")
async def live_negotiations_socket(websocket: WebSocket) -> None:
    await _ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        await _ws_manager.disconnect(websocket)
    except Exception:
        await _ws_manager.disconnect(websocket)
        raise


@router.websocket("/auction/{auction_id}")
async def auction_socket(websocket: WebSocket, auction_id: str) -> None:
    auction_id = str(auction_id or "").strip()
    await _auction_ws_manager.connect(auction_id, websocket)
    try:
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        await _auction_ws_manager.disconnect(auction_id, websocket)
    except Exception:
        await _auction_ws_manager.disconnect(auction_id, websocket)
        raise


@router.websocket("/visual_cortex")
async def visual_cortex_socket(websocket: WebSocket) -> None:
    await _visual_cortex_ws_manager.connect(websocket)
    try:
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        await _visual_cortex_ws_manager.disconnect(websocket)
    except Exception:
        await _visual_cortex_ws_manager.disconnect(websocket)
        raise
