from __future__ import annotations

import asyncio
import json
import logging
import os
import threading
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from app.core.config import settings


logger = logging.getLogger(__name__)

try:
    import firebase_admin
    from firebase_admin import credentials, messaging

    _FIREBASE_AVAILABLE = True
    _FIREBASE_IMPORT_ERROR: Optional[str] = None
except Exception as exc:
    firebase_admin = None  # type: ignore[assignment]
    credentials = None  # type: ignore[assignment]
    messaging = None  # type: ignore[assignment]
    _FIREBASE_AVAILABLE = False
    _FIREBASE_IMPORT_ERROR = str(exc)


@dataclass(frozen=True)
class MulticastSendResult:
    success_count: int
    failure_count: int
    errors: Dict[str, str]


_firebase_app: Optional[Any] = None
_firebase_lock = threading.Lock()
_firebase_init_attempted = False
_firebase_init_error: Optional[str] = None
_mock_logged = False


def _env_forces_mock() -> bool:
    return str(os.getenv("FIREBASE_MODE") or "").strip().lower() == "mock"


def _load_credential_payload() -> tuple[Optional[Dict[str, Any]], Optional[str]]:
    raw = settings._firebase_credentials_json_str()
    if not raw:
        return None, "missing_credentials"

    try:
        payload: Any = json.loads(raw)
    except Exception:
        return None, "invalid_json"

    if not isinstance(payload, dict) or not payload:
        return None, "empty_credentials"

    return payload, None


def _should_use_mock() -> tuple[bool, Optional[str]]:
    if _env_forces_mock():
        return True, "forced_by_env"

    if not _FIREBASE_AVAILABLE:
        return True, "firebase_admin_unavailable"

    if _firebase_init_attempted and _firebase_app is None and _firebase_init_error:
        return True, "firebase_init_failed"

    payload, reason = _load_credential_payload()
    if payload is None:
        return True, reason

    return False, None


def get_fcm_provider_state() -> Dict[str, Any]:
    use_mock, reason = _should_use_mock()
    return {
        "mode": "mock" if use_mock else "firebase",
        "reason": str(reason or ""),
        "firebase_available": bool(_FIREBASE_AVAILABLE),
        "firebase_import_error": str(_FIREBASE_IMPORT_ERROR or ""),
        "firebase_app_initialized": bool(_firebase_app is not None),
        "firebase_init_error": str(_firebase_init_error or ""),
    }


def _log_mock_once(reason: Optional[str]) -> None:
    global _mock_logged

    if _mock_logged:
        return

    _mock_logged = True

    details = str(reason or "").strip()
    import_error = str(_FIREBASE_IMPORT_ERROR or "").strip()

    if import_error:
        logger.warning("FCM provider running in mock mode: %s (%s)", details or "unspecified", import_error)
    else:
        logger.warning("FCM provider running in mock mode: %s", details or "unspecified")


def _get_firebase_app() -> Optional[Any]:
    global _firebase_app, _firebase_init_attempted, _firebase_init_error

    if not _FIREBASE_AVAILABLE:
        return None

    if _firebase_app is not None:
        return _firebase_app

    if _firebase_init_attempted:
        return None

    with _firebase_lock:
        if _firebase_app is not None:
            return _firebase_app

        if _firebase_init_attempted:
            return None

        _firebase_init_attempted = True

        try:
            _firebase_app = firebase_admin.get_app()  # type: ignore[union-attr]
            _firebase_init_error = None
            return _firebase_app
        except Exception as exc:
            if not isinstance(exc, ValueError):
                _firebase_init_error = str(exc)
                return None

        payload, reason = _load_credential_payload()
        if payload is None:
            _firebase_init_error = str(reason or "missing_credentials")
            return None

        try:
            cred = credentials.Certificate(payload)  # type: ignore[union-attr]
            _firebase_app = firebase_admin.initialize_app(cred)  # type: ignore[union-attr]
            _firebase_init_error = None
            return _firebase_app
        except Exception as exc:
            try:
                _firebase_app = firebase_admin.get_app()  # type: ignore[union-attr]
                _firebase_init_error = None
                return _firebase_app
            except Exception:
                _firebase_init_error = str(exc)
                return None


def _coerce_data_payload(data: Dict[str, Any]) -> Dict[str, str]:
    payload: Dict[str, str] = {}

    for key, value in (data or {}).items():
        k = str(key or "").strip()
        if not k:
            continue
        if value is None:
            continue
        payload[k] = str(value)

    return payload


async def send_silent_multicast(
    *,
    tokens: List[str],
    data: Dict[str, Any],
) -> MulticastSendResult:
    clean_tokens = [t.strip() for t in (tokens or []) if str(t or "").strip()]
    if not clean_tokens:
        return MulticastSendResult(success_count=0, failure_count=0, errors={})

    use_mock, reason = _should_use_mock()
    if use_mock:
        _log_mock_once(reason)
        return MulticastSendResult(success_count=len(clean_tokens), failure_count=0, errors={})

    app = _get_firebase_app()
    if app is None:
        _log_mock_once(_firebase_init_error or "firebase_init_failed")
        return MulticastSendResult(success_count=len(clean_tokens), failure_count=0, errors={})

    multicast_message = messaging.MulticastMessage(
        tokens=clean_tokens,
        data=_coerce_data_payload(data),
        android=messaging.AndroidConfig(
            priority="high",
            ttl=0,
            notification=messaging.AndroidNotification(channel_id="hermes_critical"),
        ),
        apns=messaging.APNSConfig(
            headers={"apns-priority": "10"},
            payload=messaging.APNSPayload(
                aps=messaging.Aps(
                    content_available=True,
                    sound="critical",
                )
            ),
        ),
    )

    response: messaging.BatchResponse = await asyncio.to_thread(
        messaging.send_each_for_multicast,
        multicast_message,
        app=app,
    )

    errors: Dict[str, str] = {}

    for idx, send_response in enumerate(response.responses):
        if send_response.success:
            continue
        token = clean_tokens[idx] if idx < len(clean_tokens) else str(idx)
        exc = send_response.exception
        errors[token] = str(exc) if exc is not None else "unknown_error"

    return MulticastSendResult(
        success_count=response.success_count,
        failure_count=response.failure_count,
        errors=errors,
    )
