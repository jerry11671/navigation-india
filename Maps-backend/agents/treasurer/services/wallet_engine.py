from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider
from shared.resilience import ErrorCodes
from agents.treasurer.services.wallet_cache import set_cached_wallet_balance, invalidate_wallet_cache

_FROZEN_KEY_PREFIX = "sentinel:frozen:"
_STREAM_WALLET = "stream:wallet"


def _is_user_frozen(redis_client, user_id: str) -> bool:
    if user_id is None:
        return False
    uid = str(user_id).strip()
    if not uid:
        return False
    try:
        return bool(redis_client.exists(f"{_FROZEN_KEY_PREFIX}{uid}"))
    except Exception:
        return False


@dataclass(frozen=True)
class WalletDividendResult:
    status: str
    reference_id: str
    wallet_id: Optional[int] = None
    transaction_id: Optional[int] = None
    balance: Optional[Decimal] = None
    non_withdrawable_balance: Optional[Decimal] = None


def process_dividend(
    user_id: str,
    amount: Decimal,
    reference_id: str,
    reason: Optional[str] = None,
    ride_uuid: Optional[str] = None,
    user_type: str = "DRIVER",
    service_name: Optional[str] = None,
    emit_event: bool = True,
) -> WalletDividendResult:
    if not reference_id or not str(reference_id).strip():
        raise ValueError("reference_id is required")

    redis = get_redis()
    if _is_user_frozen(redis, user_id):
        raise ValueError(f"{ErrorCodes.NAV_COMPLIANCE_BLOCK}:ACCOUNT_FROZEN")

    amt = _money(amount)
    if amt <= Decimal("0"):
        raise ValueError("amount must be positive")

    if ride_uuid:
        surplus = _get_current_trip_surplus(ride_uuid)
        if amt > surplus:
            raise ValueError("amount exceeds current_trip_surplus")

    provider = get_resource_provider()
    svc = service_name or os.getenv("SERVICE_NAME", "treasurer")

    with provider.get_postgres_connection(svc) as conn:
        conn.autocommit = False
        try:
            wallet_id = _ensure_wallet(conn, user_id=user_id, user_type=user_type)

            with conn.cursor() as cur:
                expires_at = datetime.utcnow() + timedelta(days=30)
                cur.execute(
                    """
                    INSERT INTO wallet_transactions (
                        wallet_id,
                        user_id,
                        user_type,
                        amount,
                        transaction_type,
                        reason,
                        is_withdrawable,
                        expires_at,
                        reference_id
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (reference_id) DO NOTHING
                    RETURNING id
                    """,
                    (
                        wallet_id,
                        user_id,
                        user_type,
                        amt,
                        "EFFICIENCY_DIVIDEND",
                        reason,
                        False,
                        expires_at,
                        reference_id,
                    ),
                )
                row = cur.fetchone()
                if not row:
                    conn.rollback()
                    return WalletDividendResult(status="SKIPPED_DUPLICATE", reference_id=reference_id)

                transaction_id = int(row[0])

            balance, non_withdrawable = _credit_locked(conn, wallet_id=wallet_id, amount=amt)
            conn.commit()

            if emit_event:
                try:
                    ts_ms = int(time.time() * 1000)
                    uid = str(user_id).strip()
                    ref = str(reference_id).strip()
                    wallet_payload: Dict[str, Any] = {
                        "wallet_id": wallet_id,
                        "transaction_id": transaction_id,
                        "balance": str(balance),
                        "non_withdrawable_balance": str(non_withdrawable),
                        "reference_id": reference_id,
                    }
                    if reason is not None:
                        wallet_payload["reason"] = reason
                    if ride_uuid is not None:
                        wallet_payload["ride_uuid"] = ride_uuid
                    if user_type is not None:
                        wallet_payload["user_type"] = user_type

                    fields: Dict[str, Any] = {
                        "event_type": "WALLET_CREDIT",
                        "user_id": uid,
                        "amount": str(amt),
                        "reference_id": ref,
                        "timestamp_ms": str(ts_ms),
                        "event_id": uuid.uuid4().hex,
                        "version": "1",
                        "payload": json.dumps(wallet_payload, ensure_ascii=False, default=str),
                    }
                    if ride_uuid:
                        fields["ride_uuid"] = str(ride_uuid).strip()
                    if user_type:
                        fields["user_type"] = str(user_type).strip().upper()

                    redis.xadd(_STREAM_WALLET, fields, maxlen=10_000, approximate=True)
                except Exception as exc:
                    logger.warning(f"Failed to emit WALLET_CREDIT event reference_id={reference_id}: {exc}")

            return WalletDividendResult(
                status="APPLIED",
                reference_id=reference_id,
                wallet_id=wallet_id,
                transaction_id=transaction_id,
                balance=balance,
                non_withdrawable_balance=non_withdrawable,
            )
        except Exception:
            conn.rollback()
            raise


def _get_current_trip_surplus(ride_uuid: str) -> Decimal:
    redis = get_redis()
    raw = redis.get(f"master_vault:{ride_uuid}")
    if raw is None:
        raise ValueError("master_vault not found")

    payload: Any = raw
    if isinstance(payload, str):
        import json

        payload = json.loads(payload)

    if not isinstance(payload, dict):
        raise ValueError("master_vault invalid")

    navigate_total_revenue = _money(Decimal(str(payload.get("navigate_total_revenue") or "0")))
    margin_gap = _money(Decimal(str(payload.get("margin_gap") or "0")))
    surplus = min(navigate_total_revenue, margin_gap)
    if surplus < Decimal("0"):
        surplus = Decimal("0")
    return surplus


def _ensure_wallet(conn, user_id: str, user_type: str) -> int:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO wallets (user_id, user_type, balance, status)
            VALUES (%s, %s, 0, 'ACTIVE')
            ON CONFLICT (user_id, user_type) DO UPDATE SET
                updated_at = CURRENT_TIMESTAMP
            RETURNING id
            """,
            (user_id, user_type),
        )
        wallet_id = cur.fetchone()[0]
        return int(wallet_id)


def _credit_locked(conn, wallet_id: int, amount: Decimal) -> tuple[Decimal, Decimal]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT balance, non_withdrawable_balance, status
            FROM wallets
            WHERE id = %s
            FOR UPDATE
            """,
            (wallet_id,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("wallet not found")

        balance, non_withdrawable, status = row
        if status != "ACTIVE":
            raise ValueError("wallet is not active")

        current_balance = Decimal(str(balance))
        current_non_withdrawable = Decimal(str(non_withdrawable))

        new_balance = _money(current_balance + amount)
        new_non_withdrawable = _money(current_non_withdrawable + amount)

        cur.execute(
            """
            UPDATE wallets
            SET balance = %s,
                non_withdrawable_balance = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
            """,
            (new_balance, new_non_withdrawable, wallet_id),
        )

        # Cache the updated balance (will be invalidated on next transaction)
        try:
            # Get user_id and user_type from wallet_id for cache key
            cur.execute("SELECT user_id, user_type FROM wallets WHERE id = %s", (wallet_id,))
            wallet_row = cur.fetchone()
            if wallet_row:
                set_cached_wallet_balance(
                    user_id=wallet_row[0],
                    user_type=wallet_row[1],
                    balance=new_balance,
                    non_withdrawable_balance=new_non_withdrawable
                )
        except Exception as cache_err:
            logger.warning(f"Failed to cache wallet balance: {cache_err}")

        return new_balance, new_non_withdrawable


def _money(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
