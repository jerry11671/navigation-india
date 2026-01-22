from __future__ import annotations

import asyncio
import hashlib
import hmac
import os
import time
from decimal import Decimal
from typing import Any, Dict, Optional

import httpx
from fastapi import HTTPException, status

from shared.logger import logger


# --------------------------------------------------------------------------
# Configuration & Validation
# --------------------------------------------------------------------------

def require_env(key: str, default: Optional[str] = None) -> str:
    val = os.getenv(key, default)
    if val is None:
        logger.warning(f"⚠️ Missing Config: {key}")
        return ""
    return str(val)


def _first_env(keys: list[str], default: Optional[str] = None) -> str:
    for key in keys:
        val = os.getenv(key)
        if val is not None:
            return str(val)
    if default is None:
        return ""
    return str(default)


RAZORPAY_WEBHOOK_SECRET = require_env("RAZORPAY_WEBHOOK_SECRET")
RAZORPAY_MODE = require_env("RAZORPAY_MODE", "live").lower()

ZOHO_ORG_ID = _first_env(["ZOHO_BOOKS_ORG_ID", "ZOHO_ORG_ID"])
ZOHO_CLIENT_ID = _first_env(["ZOHO_BOOKS_CLIENT_ID", "ZOHO_CLIENT_ID"])
ZOHO_CLIENT_SECRET = _first_env(["ZOHO_BOOKS_CLIENT_SECRET", "ZOHO_CLIENT_SECRET"])
ZOHO_REFRESH_TOKEN = _first_env(["ZOHO_BOOKS_REFRESH_TOKEN", "ZOHO_REFRESH_TOKEN"])

# Support Data Residency (.in vs .com)
ZOHO_TOKEN_URL = require_env("ZOHO_OAUTH_TOKEN_URL")
ZOHO_API_BASE = _first_env(["ZOHO_API_BASE", "ZOHO_BOOKS_API_BASE", "ZOHO_BASE_URL"])


# --------------------------------------------------------------------------
# Shared State & HTTP Client
# --------------------------------------------------------------------------


class FortifiedZohoState:
    def __init__(self) -> None:
        self.zoho_access_token: Optional[str] = None
        self.zoho_token_expires_at: float = 0.0
        self.lock = asyncio.Lock()
        self.http_client = httpx.AsyncClient(timeout=15.0)


state = FortifiedZohoState()


async def close_http_client() -> None:
    try:
        await state.http_client.aclose()
    except Exception:
        pass


def get_http_client() -> httpx.AsyncClient:
    return state.http_client


# --------------------------------------------------------------------------
# 1. Razorpay Security (HMAC-SHA256)
# --------------------------------------------------------------------------


def verify_razorpay_webhook(payload: bytes, signature: str) -> bool:
    if RAZORPAY_MODE in ["mock", "stub", "fake"]:
        return True

    if not RAZORPAY_WEBHOOK_SECRET or not signature:
        return False

    try:
        secret_bytes = RAZORPAY_WEBHOOK_SECRET.encode("utf-8")
        expected_signature = hmac.new(
            key=secret_bytes,
            msg=payload,
            digestmod=hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected_signature, signature)
    except Exception as e:
        logger.error(f"Signature Verification Error: {str(e)}")
        return False


# --------------------------------------------------------------------------
# 2. Zoho OAuth Helper (Thread-Safe Token Lifecycle)
# --------------------------------------------------------------------------


async def invalidate_zoho_token() -> None:
    async with state.lock:
        state.zoho_access_token = None
        state.zoho_token_expires_at = 0.0


async def get_zoho_access_token() -> str:
    async with state.lock:
        now = time.time()
        if state.zoho_access_token and state.zoho_token_expires_at > (now + 60):
            return state.zoho_access_token

        if not (ZOHO_TOKEN_URL and ZOHO_CLIENT_ID and ZOHO_CLIENT_SECRET and ZOHO_REFRESH_TOKEN):
            logger.error("❌ Zoho Token Refresh Failed: Missing required Zoho OAuth config")
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Financial Service Unavailable")

        logger.info("🔄 Refreshing Zoho Access Token...")
        params = {
            "refresh_token": ZOHO_REFRESH_TOKEN,
            "client_id": ZOHO_CLIENT_ID,
            "client_secret": ZOHO_CLIENT_SECRET,
            "grant_type": "refresh_token",
        }
        redirect_uri = os.getenv("ZOHO_OAUTH_REDIRECT_URI")
        if redirect_uri:
            params["redirect_uri"] = str(redirect_uri)

        try:
            resp = await state.http_client.post(ZOHO_TOKEN_URL, params=params)
            resp.raise_for_status()

            data = resp.json()
            if "access_token" not in data:
                raise ValueError("Missing access_token in response")

            state.zoho_access_token = str(data["access_token"])
            state.zoho_token_expires_at = now + float(data.get("expires_in", 3600))
            return state.zoho_access_token
        except Exception as e:
            logger.error(f"❌ Zoho Token Refresh Failed: {str(e)}")
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Financial Service Unavailable")


# --------------------------------------------------------------------------
# 3. Zoho Contact Management (Resilient)
# --------------------------------------------------------------------------


def _redis_get(redis_client: Any, key: str) -> Optional[str]:
    try:
        val = redis_client.get(key)
    except Exception:
        return None

    if not val:
        return None

    if isinstance(val, (bytes, bytearray)):
        try:
            return val.decode("utf-8")
        except Exception:
            return None

    return str(val)


def _redis_setex(redis_client: Any, key: str, ttl_seconds: int, value: str) -> None:
    try:
        redis_client.setex(key, int(ttl_seconds), value)
    except Exception:
        return


async def get_or_create_zoho_contact_id(redis_client: Any, ride_data: Dict[str, Any]) -> Optional[str]:
    user_id = ride_data.get("rider_id") or ride_data.get("passenger_id")
    if not user_id:
        return None

    if not (ZOHO_API_BASE and ZOHO_ORG_ID):
        logger.error("Zoho Contact Error: Missing required Zoho API config")
        return None

    cache_key = f"zoho:contact:v2:{user_id}"
    cached_id = _redis_get(redis_client, cache_key)
    if cached_id:
        return cached_id

    token = await get_zoho_access_token()
    headers = {
        "Authorization": f"Zoho-oauthtoken {token}",
        "X-com-zoho-books-organizationid": ZOHO_ORG_ID,
    }

    name = str(
        ride_data.get("passenger_name")
        or ride_data.get("customer_name")
        or ride_data.get("rider_name")
        or user_id
    ).strip()

    try:
        resp = await state.http_client.get(
            f"{ZOHO_API_BASE}/contacts",
            headers=headers,
            params={
                "organization_id": ZOHO_ORG_ID,
                "contact_name": name,
            },
        )

        contact_id: Optional[str] = None
        if resp.status_code == 200:
            contacts = resp.json().get("contacts", [])
            if contacts:
                contact_id = contacts[0].get("contact_id")

        if not contact_id:
            create_payload = {
                "contact_name": name,
                "contact_persons": [
                    {
                        "mobile": ride_data.get("passenger_phone")
                        or ride_data.get("customer_phone")
                        or "",
                        "email": ride_data.get("passenger_email")
                        or ride_data.get("customer_email")
                        or "",
                        "is_primary_contact": True,
                    }
                ],
            }
            c_resp = await state.http_client.post(
                f"{ZOHO_API_BASE}/contacts",
                headers=headers,
                params={"organization_id": ZOHO_ORG_ID},
                json=create_payload,
            )
            if c_resp.status_code in (200, 201):
                contact_id = c_resp.json().get("contact", {}).get("contact_id")

        if contact_id:
            _redis_setex(redis_client, cache_key, 86400 * 7, str(contact_id))
            return str(contact_id)

    except Exception as e:
        logger.error(f"Zoho Contact Error: {e}")
        return None

    return None


async def create_zoho_penalty_invoice(
    redis_client: Any,
    penalty_data: Dict[str, Any],
    cancellation_data: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    ride_id = cancellation_data.get("ride_uuid") or cancellation_data.get("ride_id")
    if not ride_id:
        return None

    if not (ZOHO_API_BASE and ZOHO_ORG_ID):
        logger.error("Invoice Exception: Missing required Zoho API config")
        return None

    actor = str(cancellation_data.get("actor") or "").strip().lower()
    offender_id = ""
    if actor == "driver":
        offender_id = str(cancellation_data.get("driver_id") or "").strip()
    else:
        offender_id = str(cancellation_data.get("rider_id") or cancellation_data.get("passenger_id") or "").strip()

    if not offender_id:
        return None

    idempotency_key = f"zoho:invoice:penalty:{ride_id}:{actor or 'unknown'}"
    existing = _redis_get(redis_client, idempotency_key)
    if existing:
        return {"invoice": {"invoice_id": existing}}

    ride_stub = {
        "rider_id": offender_id,
        "passenger_name": cancellation_data.get("passenger_name")
        or cancellation_data.get("customer_name")
        or cancellation_data.get("rider_name")
        or offender_id,
        "passenger_phone": cancellation_data.get("passenger_phone")
        or cancellation_data.get("customer_phone")
        or "",
        "passenger_email": cancellation_data.get("passenger_email")
        or cancellation_data.get("customer_email")
        or "",
    }

    contact_id = await get_or_create_zoho_contact_id(redis_client, ride_stub)
    if not contact_id:
        logger.warning("Skipping Invoice: No Contact ID")
        return None

    try:
        penalty_amount = Decimal(str(penalty_data.get("penalty_amount", 0))).quantize(Decimal("0.01"))
        penalty_amount_float = float(penalty_amount)
    except Exception:
        penalty_amount_float = 0.0

    reason_code = str(cancellation_data.get("reason_code") or "")
    payload = {
        "customer_id": contact_id,
        "reference_number": f"{ride_id}:PENALTY",
        "date": time.strftime("%Y-%m-%d"),
        "place_of_supply": cancellation_data.get("place_of_supply", "36"),
        "line_items": [
            {
                "name": f"Cancellation Penalty - Ride {ride_id}",
                "description": f"Cancellation penalty for {actor or 'unknown'} cancellation. Reason: {reason_code}",
                "rate": penalty_amount_float,
                "quantity": 1,
                "hsn_or_sac": "9964",
            }
        ],
        "is_inclusive_tax": False,
    }

    navigate_share = penalty_data.get("navigate_share")
    if navigate_share is not None:
        payload["notes"] = f"Cancellation penalty: {navigate_share} INR (10% aggregator fee)"

    try:
        token = await get_zoho_access_token()
        headers = {
            "Authorization": f"Zoho-oauthtoken {token}",
            "X-com-zoho-books-organizationid": ZOHO_ORG_ID,
        }

        resp = await state.http_client.post(
            f"{ZOHO_API_BASE}/invoices",
            headers=headers,
            params={"organization_id": ZOHO_ORG_ID},
            json=payload,
        )

        if resp.status_code in (200, 201):
            data = resp.json()
            inv_id = data.get("invoice", {}).get("invoice_id")
            if inv_id:
                _redis_setex(redis_client, idempotency_key, 604800, str(inv_id))
                logger.info(f"✅ Invoice Created: {inv_id}")
            return data

        if resp.status_code == 401:
            await invalidate_zoho_token()
            logger.error("Zoho 401: Token Invalidated")
            return None

        logger.error(f"Zoho Error {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Invoice Exception: {e}")

    return None


# --------------------------------------------------------------------------
# 4. Zoho Invoice Creation (Atomic & Precise)
# --------------------------------------------------------------------------


async def create_zoho_invoice(redis_client: Any, payment_data: Dict[str, Any], ride_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    ride_id = ride_data.get("ride_uuid") or ride_data.get("ride_id")
    if not ride_id:
        return None

    if not (ZOHO_API_BASE and ZOHO_ORG_ID):
        logger.error("Invoice Exception: Missing required Zoho API config")
        return None

    idempotency_key = f"zoho:invoice:ride:{ride_id}"
    existing = _redis_get(redis_client, idempotency_key)
    if existing:
        return {"invoice": {"invoice_id": existing}}

    contact_id = await get_or_create_zoho_contact_id(redis_client, ride_data)
    if not contact_id:
        logger.warning("Skipping Invoice: No Contact ID")
        return None

    try:
        amount_paisa = payment_data.get("amount_paisa")
        if amount_paisa is None:
            amount_inr = Decimal(str(payment_data.get("amount", 0)))
            amount_curr = amount_inr.quantize(Decimal("0.01"))
        else:
            amount_curr = (Decimal(str(amount_paisa)) / Decimal(100)).quantize(Decimal("0.01"))
        amount_curr_float = float(amount_curr)
    except Exception:
        amount_curr_float = 0.0

    payload = {
        "customer_id": contact_id,
        "reference_number": str(ride_id),
        "date": time.strftime("%Y-%m-%d"),
        "place_of_supply": ride_data.get("place_of_supply", "36"),
        "line_items": [
            {
                "name": f"Ride {ride_id}",
                "rate": amount_curr_float,
                "quantity": 1,
                "hsn_or_sac": "9964",
                "tax_id": ride_data.get("zoho_tax_id", ""),
            }
        ],
        "is_inclusive_tax": False,
    }

    try:
        token = await get_zoho_access_token()
        headers = {
            "Authorization": f"Zoho-oauthtoken {token}",
            "X-com-zoho-books-organizationid": ZOHO_ORG_ID,
        }

        resp = await state.http_client.post(
            f"{ZOHO_API_BASE}/invoices",
            headers=headers,
            params={"organization_id": ZOHO_ORG_ID},
            json=payload,
        )

        if resp.status_code in (200, 201):
            data = resp.json()
            inv_id = data.get("invoice", {}).get("invoice_id")
            if inv_id:
                _redis_setex(redis_client, idempotency_key, 604800, str(inv_id))
                logger.info(f"✅ Invoice Created: {inv_id}")
            return data

        if resp.status_code == 401:
            await invalidate_zoho_token()
            logger.error("Zoho 401: Token Invalidated")
            return None

        logger.error(f"Zoho Error {resp.status_code}: {resp.text}")
    except Exception as e:
        logger.error(f"Invoice Exception: {e}")

    return None
