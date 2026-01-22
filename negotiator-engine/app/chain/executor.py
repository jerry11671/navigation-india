from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import httpx
import jwt as pyjwt
from loguru import logger

from app.chain.guardian import ActionType, ChainEvent, ChainState, GuardAction, GuardDecision
from app.core.config import settings
from app.core.connections import ConnectionManager
from app.sentinel.utils import safe_int


@dataclass(frozen=True)
class ActionExecution:
    action: GuardAction
    ok: bool
    meta: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None


class ChainExecutor:
    def __init__(
        self,
        manager: Optional[ConnectionManager] = None,
        *,
        state_ttl_seconds: int = 172800,
        action_history_max_len: int = 200,
    ) -> None:
        self._manager = manager or ConnectionManager()
        self._state_ttl_seconds = int(state_ttl_seconds)
        self._action_history_max_len = int(action_history_max_len)
        self._http_client: Optional[httpx.AsyncClient] = None

    def _get_http_client(self) -> httpx.AsyncClient:
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(timeout=httpx.Timeout(10.0, connect=5.0))
        return self._http_client

    def _generate_service_jwt(self, service_name: str = "negotiator-engine") -> str:
        """Generate JWT token for service-to-service authentication."""
        secret = str(settings.MAPS_JWT_SECRET or "").strip()
        if not secret:
            raise ValueError("MAPS_JWT_SECRET not configured")
        now = int(time.time())
        payload = {
            "sub": service_name,
            "svc": service_name,
            "service": service_name,
            "iat": now,
            "exp": now + 3600,
        }
        return pyjwt.encode(payload, secret, algorithm=settings.MAPS_JWT_ALGORITHM)

    async def execute(self, *, state: ChainState, event: ChainEvent, decision: GuardDecision) -> List[ActionExecution]:
        results: List[ActionExecution] = []
        for action in decision.actions or []:
            results.append(await self._execute_action(state=state, event=event, action=action))
        return results

    def _state_key(self, chain_id: str) -> str:
        return f"chain:{chain_id}:state"

    def _pause_key(self, chain_id: str) -> str:
        return f"chain:{chain_id}:paused"

    def _driver_reroute_key(self, driver_id: str) -> str:
        return f"driver:{driver_id}:reroute"

    def _notify_key(self, chain_id: str) -> str:
        return f"chain:{chain_id}:notifications"

    def _action_history_key(self, chain_id: str) -> str:
        return f"chain:{chain_id}:action_history"

    async def _execute_action(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        try:
            if action.type == ActionType.break_chain:
                result = await self._break_chain(state=state, event=event, action=action)
            elif action.type == ActionType.pause_chain:
                result = await self._pause_chain(state=state, event=event, action=action)
            elif action.type in (ActionType.reroute_driver, ActionType.re_route, ActionType.update_nav, ActionType.auto_route):
                result = await self._reroute_driver(state=state, event=event, action=action)
            elif action.type in (ActionType.notify_rider_b, ActionType.notify_driver, ActionType.sms_fallback, ActionType.alert_ops):
                result = await self._notify(state=state, event=event, action=action)
            elif action.type == ActionType.cancel_rider_b:
                result = await self._cancel_rider_b(state=state, event=event, action=action)
            elif action.type == ActionType.redispatch_rider_b:
                result = await self._redispatch_rider_b(state=state, event=event, action=action)
            elif action.type == ActionType.force_logout_after_drop:
                result = await self._force_logout_after_drop(state=state, event=event, action=action)
            elif action.type == ActionType.log_error:
                result = await self._log_error(state=state, event=event, action=action)
            else:
                result = await self._record_only(state=state, event=event, action=action)

            await self._append_action_history(state=state, event=event, action=action, result=result)
            return result
        except Exception as exc:
            err = f"{type(exc).__name__}: {exc}"
            logger.error(f"chain executor error: chain_id={state.chain_id} action={action.type.value} err={err}")
            failure = ActionExecution(action=action, ok=False, error=err)
            try:
                await self._append_action_history(state=state, event=event, action=action, result=failure)
            except Exception:
                pass
            return failure

    async def _append_action_history(
        self,
        *,
        state: ChainState,
        event: ChainEvent,
        action: GuardAction,
        result: ActionExecution,
    ) -> None:
        key = self._action_history_key(state.chain_id)
        now_ms = int(time.time() * 1000)
        row = {
            "timestamp_ms": now_ms,
            "chain_id": state.chain_id,
            "driver_id": state.driver_id,
            "edge_case": event.type.value,
            "action": {"type": action.type.value, "payload": dict(action.payload or {})},
            "result": {"ok": result.ok, "error": result.error, "meta": dict(result.meta or {})},
        }
        raw = json.dumps(row, default=str)

        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            pipe = redis_client.pipeline()
            pipe.lpush(key, raw)
            pipe.ltrim(key, 0, max(0, self._action_history_max_len - 1))
            pipe.expire(key, self._state_ttl_seconds)
            pipe.execute()

        await asyncio.to_thread(_do)

    async def _break_chain(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        """Break chain: cancel Rider B's current ride and optionally re-request."""
        state_key = self._state_key(state.chain_id)
        now_ms = int(time.time() * 1000)
        reason = str((action.payload or {}).get("reason") or "").strip()
        
        meta: Dict[str, Any] = {"status": "BROKEN", "reason": reason}
        
        # Extract Rider B ride UUID from chain state meta
        rider_b_ride_uuid = str(state.meta.get("rider_b_ride_uuid") or state.meta.get("rider_b_auction_id") or "").strip()
        
        if rider_b_ride_uuid and state.rider_b_id:
            # Attempt to cancel Rider B's current ride via cancellation service
            try:
                cancel_result = await self._cancel_ride_via_api(
                    ride_uuid=rider_b_ride_uuid,
                    rider_id=state.rider_b_id,
                    reason=f"chain_break:{reason}",
                )
                meta["rider_b_cancel"] = cancel_result
            except Exception as exc:
                logger.warning(f"chain break: cancel rider_b failed: {exc}")
                meta["rider_b_cancel_error"] = str(exc)
            
            # Optionally re-request ride for Rider B (if pickup/dropoff in meta)
            rider_b_pickup_lat = state.meta.get("rider_b_pickup_lat")
            rider_b_pickup_lon = state.meta.get("rider_b_pickup_lon")
            rider_b_dropoff_lat = state.meta.get("rider_b_dropoff_lat")
            rider_b_dropoff_lon = state.meta.get("rider_b_dropoff_lon")
            
            if all([rider_b_pickup_lat, rider_b_pickup_lon, rider_b_dropoff_lat, rider_b_dropoff_lon]):
                try:
                    redispatch_result = await self._request_ride_via_api(
                        rider_id=state.rider_b_id,
                        pickup_lat=float(rider_b_pickup_lat),
                        pickup_lon=float(rider_b_pickup_lon),
                        dropoff_lat=float(rider_b_dropoff_lat),
                        dropoff_lon=float(rider_b_dropoff_lon),
                    )
                    meta["rider_b_redispatch"] = redispatch_result
                except Exception as exc:
                    logger.warning(f"chain break: redispatch rider_b failed: {exc}")
                    meta["rider_b_redispatch_error"] = str(exc)
        
        # Update chain state in Redis
        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            pipe = redis_client.pipeline()
            pipe.hset(
                state_key,
                mapping={
                    "status": "BROKEN",
                    "broken_reason": reason,
                    "broken_at_ms": str(now_ms),
                    "updated_at_ms": str(now_ms),
                },
            )
            pipe.expire(state_key, self._state_ttl_seconds)
            pipe.execute()
        
        await asyncio.to_thread(_do)
        return ActionExecution(action=action, ok=True, meta=meta)

    async def _pause_chain(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        state_key = self._state_key(state.chain_id)
        pause_key = self._pause_key(state.chain_id)
        now_ms = int(time.time() * 1000)
        reason = str((action.payload or {}).get("reason") or "").strip()
        ttl_seconds = (
            safe_int((action.payload or {}).get("pause_duration"))
            or safe_int((action.payload or {}).get("pause_duration_s"))
            or safe_int((action.payload or {}).get("pause_duration_sec"))
            or safe_int((action.payload or {}).get("duration_s"))
            or safe_int((action.payload or {}).get("ttl"))
            or 600
        )
        ttl_seconds = max(30, int(ttl_seconds))

        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            pipe = redis_client.pipeline()
            pipe.setex(pause_key, ttl_seconds, "1")
            pipe.hset(
                state_key,
                mapping={
                    "status": "PAUSED",
                    "pause_reason": reason,
                    "paused_at_ms": str(now_ms),
                    "pause_ttl_seconds": str(ttl_seconds),
                    "updated_at_ms": str(now_ms),
                },
            )
            pipe.expire(state_key, self._state_ttl_seconds)
            pipe.execute()

        await asyncio.to_thread(_do)
        return ActionExecution(action=action, ok=True, meta={"status": "PAUSED", "ttl_seconds": ttl_seconds, "reason": reason})

    async def _reroute_driver(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        key = self._driver_reroute_key(state.driver_id)
        now_ms = int(time.time() * 1000)
        payload = dict(action.payload or {})
        payload.setdefault("chain_id", state.chain_id)
        payload.setdefault("driver_id", state.driver_id)
        payload.setdefault("edge_case", event.type.value)
        payload.setdefault("action_type", action.type.value)
        payload.setdefault("timestamp_ms", now_ms)

        raw = json.dumps(payload, default=str)

        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            redis_client.setex(key, 3600, raw)

        await asyncio.to_thread(_do)
        return ActionExecution(action=action, ok=True, meta={"driver_id": state.driver_id})

    async def _notify(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        """Send notifications to riders, drivers, or ops via communications-service."""
        key = self._notify_key(state.chain_id)
        now_ms = int(time.time() * 1000)
        payload = dict(action.payload or {})
        payload.setdefault("chain_id", state.chain_id)
        payload.setdefault("driver_id", state.driver_id)
        payload.setdefault("edge_case", event.type.value)
        payload.setdefault("action_type", action.type.value)
        payload.setdefault("timestamp_ms", now_ms)
        
        meta: Dict[str, Any] = {}
        
        # Determine notification target and send via API
        if action.type == ActionType.notify_rider_b and state.rider_b_id:
            try:
                reason = str(payload.get("reason") or "").strip()
                delay = str(payload.get("delay") or payload.get("wait_min") or "").strip()
                variables = {"reason": reason, "delay": delay, "chain_id": state.chain_id}
                
                notify_result = await self._send_notification_via_api(
                    user_id=state.rider_b_id,
                    template_slug="panopticon_alert",
                    category="WARNING",
                    variables=variables,
                )
                meta["notify_rider_b"] = notify_result
            except Exception as exc:
                logger.warning(f"notify rider_b failed: {exc}")
                meta["notify_rider_b_error"] = str(exc)
        
        elif action.type == ActionType.notify_driver and state.driver_id:
            try:
                message = str(payload.get("message") or payload.get("reason") or "").strip()
                variables = {"message": message, "chain_id": state.chain_id}
                
                notify_result = await self._send_notification_via_api(
                    user_id=state.driver_id,
                    template_slug="panopticon_alert",
                    category="INFO",
                    variables=variables,
                )
                meta["notify_driver"] = notify_result
            except Exception as exc:
                logger.warning(f"notify driver failed: {exc}")
                meta["notify_driver_error"] = str(exc)
        
        elif action.type == ActionType.alert_ops:
            # For ops alerts, log critically and store in Redis for ops dashboard
            reason = str(payload.get("reason") or "").strip()
            logger.critical(f"OPS ALERT: chain_id={state.chain_id} driver_id={state.driver_id} reason={reason} event={event.type.value}")
            meta["alert_ops"] = {"logged": True, "reason": reason}
        
        # Store notification record in Redis
        raw = json.dumps(payload, default=str)
        
        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            pipe = redis_client.pipeline()
            pipe.lpush(key, raw)
            pipe.ltrim(key, 0, 99)
            pipe.expire(key, self._state_ttl_seconds)
            pipe.execute()
        
        await asyncio.to_thread(_do)
        return ActionExecution(action=action, ok=True, meta=meta)

    async def _cancel_rider_b(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        """Cancel Rider B's current ride via API and update chain state."""
        state_key = self._state_key(state.chain_id)
        now_ms = int(time.time() * 1000)
        reason = str((action.payload or {}).get("reason") or "").strip()
        
        meta: Dict[str, Any] = {"rider_b_status": "CANCELED", "reason": reason}
        
        # Extract Rider B ride UUID from chain state meta
        rider_b_ride_uuid = str(state.meta.get("rider_b_ride_uuid") or state.meta.get("rider_b_auction_id") or "").strip()
        
        if rider_b_ride_uuid and state.rider_b_id:
            # Cancel via API
            try:
                cancel_result = await self._cancel_ride_via_api(
                    ride_uuid=rider_b_ride_uuid,
                    rider_id=state.rider_b_id,
                    reason=f"cancel_rider_b:{reason}",
                )
                meta["api_cancel"] = cancel_result
            except Exception as exc:
                logger.warning(f"cancel_rider_b API call failed: {exc}")
                meta["api_cancel_error"] = str(exc)
        
        # Update chain state in Redis
        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            pipe = redis_client.pipeline()
            pipe.hset(
                state_key,
                mapping={
                    "rider_b_status": "CANCELED",
                    "rider_b_cancel_reason": reason,
                    "rider_b_cancel_at_ms": str(now_ms),
                    "updated_at_ms": str(now_ms),
                },
            )
            pipe.expire(state_key, self._state_ttl_seconds)
            pipe.execute()
        
        await asyncio.to_thread(_do)
        return ActionExecution(action=action, ok=True, meta=meta)

    async def _redispatch_rider_b(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        """Re-request ride for Rider B after cancellation or chain break."""
        reason = str((action.payload or {}).get("reason") or "").strip()
        meta: Dict[str, Any] = {"action": "redispatch_rider_b", "reason": reason}
        
        if not state.rider_b_id:
            return ActionExecution(action=action, ok=False, error="no_rider_b_id", meta=meta)
        
        # Extract Rider B pickup/dropoff from chain state meta
        rider_b_pickup_lat = state.meta.get("rider_b_pickup_lat")
        rider_b_pickup_lon = state.meta.get("rider_b_pickup_lon")
        rider_b_dropoff_lat = state.meta.get("rider_b_dropoff_lat")
        rider_b_dropoff_lon = state.meta.get("rider_b_dropoff_lon")
        
        if not all([rider_b_pickup_lat, rider_b_pickup_lon, rider_b_dropoff_lat, rider_b_dropoff_lon]):
            return ActionExecution(action=action, ok=False, error="missing_rider_b_location_data", meta=meta)
        
        try:
            redispatch_result = await self._request_ride_via_api(
                rider_id=state.rider_b_id,
                pickup_lat=float(rider_b_pickup_lat),
                pickup_lon=float(rider_b_pickup_lon),
                dropoff_lat=float(rider_b_dropoff_lat),
                dropoff_lon=float(rider_b_dropoff_lon),
            )
            meta["redispatch_result"] = redispatch_result
            return ActionExecution(action=action, ok=True, meta=meta)
        except Exception as exc:
            logger.error(f"redispatch_rider_b failed: {exc}")
            return ActionExecution(action=action, ok=False, error=str(exc), meta=meta)

    async def _force_logout_after_drop(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        """Force driver logout/offline after current ride drop-off using Redis freeze pattern."""
        reason = str((action.payload or {}).get("reason") or "").strip()
        ttl_seconds = safe_int((action.payload or {}).get("ttl_seconds")) or 3600
        
        try:
            await self._freeze_driver_via_redis(
                driver_id=state.driver_id,
                reason=f"force_logout_after_drop:{reason}",
                ttl_seconds=int(ttl_seconds),
            )
            return ActionExecution(
                action=action,
                ok=True,
                meta={"driver_frozen": True, "reason": reason, "ttl_seconds": ttl_seconds},
            )
        except Exception as exc:
            logger.error(f"force_logout_after_drop failed: {exc}")
            return ActionExecution(action=action, ok=False, error=str(exc))

    async def _log_error(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        payload = dict(action.payload or {})
        logger.error(f"chain log_error: chain_id={state.chain_id} edge_case={event.type.value} payload={payload}")
        return ActionExecution(action=action, ok=True)

    async def _cancel_ride_via_api(self, *, ride_uuid: str, rider_id: str, reason: str) -> Dict[str, Any]:
        """Cancel ride via Maps-backend cancellation service."""
        gateway_url = str(settings.MAPS_GATEWAY_URL or "").strip().rstrip("/")
        if not gateway_url:
            raise ValueError("MAPS_GATEWAY_URL not configured")
        
        token = self._generate_service_jwt()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        
        # Build cancellation payload matching CancellationRecord schema
        payload = {
            "ride_uuid": ride_uuid,
            "actor": "rider",
            "reason_code": "CHANGED_MIND",
            "reason_text": reason,
            "ride_fare": 0.0,
            "ride_status_at_cancel": "OPEN",
            "rider_id": rider_id,
        }
        
        url = f"{gateway_url}/api/cancellation/cancel"
        client = self._get_http_client()
        
        try:
            resp = await client.post(url, json=payload, headers=headers, timeout=5.0)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"cancel_ride_via_api failed: status={exc.response.status_code} body={exc.response.text}")
            raise
        except Exception as exc:
            logger.error(f"cancel_ride_via_api failed: {exc}")
            raise

    async def _request_ride_via_api(
        self,
        *,
        rider_id: str,
        pickup_lat: float,
        pickup_lon: float,
        dropoff_lat: float,
        dropoff_lon: float,
    ) -> Dict[str, Any]:
        """Request new ride via Maps-backend matchmaker service."""
        gateway_url = str(settings.MAPS_GATEWAY_URL or "").strip().rstrip("/")
        if not gateway_url:
            raise ValueError("MAPS_GATEWAY_URL not configured")
        
        token = self._generate_service_jwt()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        
        # Build ride request payload matching RideRequest schema
        payload = {
            "pickup": {"lat": pickup_lat, "lon": pickup_lon},
            "dropoff": {"lat": dropoff_lat, "lon": dropoff_lon},
            "rider_id": rider_id,
            "status": "OPEN",
        }
        
        url = f"{gateway_url}/api/matchmaker/request_ride"
        client = self._get_http_client()
        
        try:
            resp = await client.post(url, json=payload, headers=headers, timeout=5.0)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"request_ride_via_api failed: status={exc.response.status_code} body={exc.response.text}")
            raise
        except Exception as exc:
            logger.error(f"request_ride_via_api failed: {exc}")
            raise

    async def _send_notification_via_api(
        self,
        *,
        user_id: str,
        template_slug: str,
        category: str,
        variables: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Send notification via communications-service internal alerts endpoint."""
        gateway_url = str(settings.MAPS_GATEWAY_URL or "").strip().rstrip("/")
        if not gateway_url:
            raise ValueError("MAPS_GATEWAY_URL not configured")
        
        token = self._generate_service_jwt()
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        
        # Build alert payload matching InternalAlertIn schema
        payload = {
            "user_id": user_id,
            "template_slug": template_slug,
            "category": category,
            "variables": variables,
        }
        
        # Communications service is not exposed via gateway, use direct service URL
        # In production, this would be routed through gateway or service mesh
        url = "http://communications-service:8040/internal/alerts"
        client = self._get_http_client()
        
        try:
            resp = await client.post(url, json=payload, headers=headers, timeout=3.0)
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPStatusError as exc:
            logger.error(f"send_notification_via_api failed: status={exc.response.status_code} body={exc.response.text}")
            raise
        except Exception as exc:
            logger.error(f"send_notification_via_api failed: {exc}")
            raise

    async def _freeze_driver_via_redis(self, *, driver_id: str, reason: str, ttl_seconds: int = 3600) -> None:
        """Freeze driver by setting sentinel:frozen:{driver_id} key in Redis (soft-block pattern)."""
        freeze_key = f"sentinel:frozen:{driver_id}"
        freeze_data = json.dumps({"reason": reason, "frozen_at": int(time.time()), "source": "chain_executor"})
        
        def _do() -> None:
            redis_client = self._manager.get_redis_client()
            redis_client.setex(freeze_key, ttl_seconds, freeze_data)
        
        await asyncio.to_thread(_do)
        logger.warning(f"driver frozen: driver_id={driver_id} reason={reason} ttl={ttl_seconds}s")

    async def _record_only(self, *, state: ChainState, event: ChainEvent, action: GuardAction) -> ActionExecution:
        return ActionExecution(action=action, ok=True, meta={"record_only": True})
