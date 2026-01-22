from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

from agents.treasurer.services.activity_log import is_driver_eligible_sync
from agents.treasurer.services.tax_engine import calculate_split_for_users_sync
from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider


_FROZEN_KEY_PREFIX = "sentinel:frozen:"
_STREAM_WALLET = "stream:wallet"

_TWO_PLACES = Decimal("0.01")


def _money(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


def _coerce_str(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (bytes, bytearray)):
        try:
            return value.decode("utf-8")
        except Exception:
            return str(value)
    return str(value)


def _load_json_dict(value: Any) -> Optional[Dict[str, Any]]:
    if value is None:
        return None
    if isinstance(value, dict):
        return value

    text = _coerce_str(value).strip()
    if not text:
        return None

    if not text.startswith("{"):
        return None

    try:
        parsed = json.loads(text)
    except Exception:
        return None

    if isinstance(parsed, dict):
        return parsed

    return None


def _is_user_frozen(redis_client, user_id: str) -> bool:
    uid = str(user_id or "").strip()
    if not uid:
        return False
    try:
        return bool(redis_client.exists(f"{_FROZEN_KEY_PREFIX}{uid}"))
    except Exception:
        return False


class PayoutEngine:
    def __init__(self, service_name: Optional[str] = None) -> None:
        self._service_name = service_name or os.getenv("SERVICE_NAME", "treasurer")

    def run_midnight_sweep(self) -> Dict[str, Any]:
        redis = get_redis()
        provider = get_resource_provider()

        released_count = 0
        skipped_blocked = 0
        skipped_frozen = 0
        skipped_non_midnight = 0
        skipped_missing_calc = 0

        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT id, ride_id, passenger_id, amount, driver_id, created_at
                        FROM escrow_transactions
                        WHERE status = 'HELD'
                        """
                    )
                    rows = cur.fetchall() or []

                for row in rows:
                    escrow_id, ride_id, passenger_id, amount, driver_id, created_at = row

                    payout_speed = self._get_driver_payout_speed(conn, str(driver_id)) or "DAILY_MIDNIGHT"
                    if payout_speed != "DAILY_MIDNIGHT":
                        skipped_non_midnight += 1
                        continue

                    if _is_user_frozen(redis, str(driver_id)):
                        skipped_frozen += 1
                        continue

                    date_str = self._coerce_date_str(created_at)
                    if not is_driver_eligible_sync(redis, date_str, str(driver_id), default=True):
                        skipped_blocked += 1
                        continue

                    gross = _money(Decimal(str(amount)))
                    net = self._calculate_driver_net(
                        redis=redis,
                        ride_id=str(ride_id),
                        passenger_id=str(passenger_id),
                        driver_id=str(driver_id),
                        gross_amount=gross,
                    )

                    if net is None:
                        skipped_missing_calc += 1
                        continue

                    driver_wallet_id = self._ensure_wallet(conn, user_id=str(driver_id), user_type="DRIVER")
                    if not self._release_escrow_if_held(conn, int(escrow_id)):
                        continue

                    if net > Decimal("0"):
                        self._credit_wallet(conn, wallet_id=driver_wallet_id, amount=net)

                    released_count += 1

                conn.commit()
                return {
                    "released_count": released_count,
                    "skipped_blocked": skipped_blocked,
                    "skipped_frozen": skipped_frozen,
                    "skipped_non_midnight": skipped_non_midnight,
                    "skipped_missing_calc": skipped_missing_calc,
                }
            except Exception:
                conn.rollback()
                raise

    def run_wallet_payout_sweep(self) -> Dict[str, Any]:
        redis = get_redis()
        provider = get_resource_provider()

        date_str = datetime.now().date().isoformat()
        min_withdrawable = Decimal("100.00")
        tds_rate = Decimal("0.01")

        initiated = 0
        skipped_threshold = 0
        skipped_frozen = 0
        skipped_blocked = 0
        skipped_inactive = 0
        skipped_duplicate = 0
        emit_failures = 0

        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False

            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, user_id
                    FROM wallets
                    WHERE user_type = 'DRIVER'
                      AND status = 'ACTIVE'
                      AND (balance - non_withdrawable_balance) > %s
                    """,
                    (min_withdrawable,),
                )
                candidates = cur.fetchall() or []

            for wallet_id, beneficiary_id in candidates:
                uid = str(beneficiary_id or "").strip()
                if not uid:
                    continue

                if _is_user_frozen(redis, uid):
                    skipped_frozen += 1
                    continue

                if not is_driver_eligible_sync(redis, date_str, uid, default=True):
                    skipped_blocked += 1
                    continue

                idempotency_key = f"wallet_payout:{date_str}:{int(wallet_id)}"

                payout_ledger_id: Optional[int] = None
                gross = Decimal("0")
                tds = Decimal("0")
                net = Decimal("0")
                balance_before = Decimal("0")
                balance_after = Decimal("0")
                non_withdrawable = Decimal("0")

                try:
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
                            conn.rollback()
                            continue

                        balance_raw, non_withdrawable_raw, wallet_status = row
                        if str(wallet_status) != "ACTIVE":
                            conn.rollback()
                            skipped_inactive += 1
                            continue

                        balance_before = _money(Decimal(str(balance_raw or "0")))
                        non_withdrawable = _money(Decimal(str(non_withdrawable_raw or "0")))
                        withdrawable = _money(balance_before - non_withdrawable)
                        if withdrawable <= min_withdrawable:
                            conn.rollback()
                            skipped_threshold += 1
                            continue

                        gross = _money(withdrawable)
                        tds = _money(gross * tds_rate)
                        net = _money(gross - tds)

                        cur.execute(
                            """
                            INSERT INTO payout_ledger (idempotency_key, beneficiary_id, amount, status)
                            VALUES (%s, %s, %s, %s)
                            ON CONFLICT (idempotency_key) DO NOTHING
                            RETURNING id
                            """,
                            (idempotency_key, uid, net, "INITIATED"),
                        )
                        inserted = cur.fetchone()
                        if not inserted:
                            conn.rollback()
                            skipped_duplicate += 1
                            continue

                        payout_ledger_id = int(inserted[0])
                        balance_after = _money(balance_before - gross)
                        if balance_after < 0:
                            conn.rollback()
                            continue

                        cur.execute(
                            "UPDATE wallets SET balance = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                            (balance_after, wallet_id),
                        )

                    conn.commit()
                except Exception as exc:
                    conn.rollback()
                    logger.warning(f"Wallet payout sweep failed wallet_id={wallet_id} user_id={uid}: {exc}")
                    continue

                initiated += 1

                try:
                    ts_ms = int(time.time() * 1000)
                    payload: Dict[str, Any] = {
                        "wallet_id": int(wallet_id),
                        "payout_ledger_id": payout_ledger_id,
                        "idempotency_key": idempotency_key,
                        "gross_amount": str(gross),
                        "tds_amount": str(tds),
                        "net_amount": str(net),
                        "balance_before": str(balance_before),
                        "balance_after": str(balance_after),
                        "non_withdrawable_balance": str(non_withdrawable),
                        "date": date_str,
                        "user_type": "DRIVER",
                    }

                    fields: Dict[str, Any] = {
                        "event_type": "PAYOUT_INITIATED",
                        "user_id": uid,
                        "user_type": "DRIVER",
                        "amount": str(net),
                        "reference_id": idempotency_key,
                        "timestamp_ms": str(ts_ms),
                        "event_id": uuid.uuid4().hex,
                        "version": "1",
                        "payload": json.dumps(payload, ensure_ascii=False, default=str),
                    }

                    redis.xadd(_STREAM_WALLET, fields, maxlen=10_000, approximate=True)
                except Exception as exc:
                    emit_failures += 1
                    logger.warning(f"Failed to emit PAYOUT_INITIATED event wallet_id={wallet_id} reference_id={idempotency_key}: {exc}")

        return {
            "initiated": initiated,
            "skipped_threshold": skipped_threshold,
            "skipped_frozen": skipped_frozen,
            "skipped_blocked": skipped_blocked,
            "skipped_inactive": skipped_inactive,
            "skipped_duplicate": skipped_duplicate,
            "emit_failures": emit_failures,
        }

    def _calculate_driver_net(
        self,
        redis,
        ride_id: str,
        passenger_id: str,
        driver_id: str,
        gross_amount: Decimal,
    ) -> Optional[Decimal]:
        master_vault = self._get_master_vault(redis, ride_id)
        if master_vault and str(master_vault.get("driver_id") or "").strip() == driver_id:
            try:
                net_raw = master_vault.get("driver_net_earnings")
                net = _money(Decimal(str(net_raw or "0")))
            except Exception:
                net = Decimal("0")

            if net < 0:
                net = Decimal("0")
            if net > gross_amount:
                net = gross_amount
            return net

        try:
            split = calculate_split_for_users_sync(
                market_price=float(gross_amount),
                driver_id=driver_id,
                passenger_id=passenger_id,
            )
            payout_raw = split.get("driver_payout")
            net = _money(Decimal(str(payout_raw or "0")))

            if net < 0:
                net = Decimal("0")
            if net > gross_amount:
                net = gross_amount
            return net
        except Exception as exc:
            logger.warning(f"Failed to calculate split for ride_id={ride_id}: {exc}")
            return None

    def _get_master_vault(self, redis, ride_id: str) -> Optional[Dict[str, Any]]:
        key = f"master_vault:{ride_id}"
        try:
            raw = redis.get(key)
        except Exception:
            return None

        return _load_json_dict(raw)

    def _coerce_date_str(self, created_at: Any) -> str:
        if isinstance(created_at, datetime):
            try:
                return created_at.date().isoformat()
            except Exception:
                pass
        try:
            return datetime.now().date().isoformat()
        except Exception:
            return ""

    def _get_driver_payout_speed(self, conn, driver_id: str) -> Optional[str]:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT sp.payout_speed
                FROM driver_subscriptions ds
                JOIN subscription_plans sp ON sp.id = ds.plan_id
                WHERE ds.driver_id = %s
                ORDER BY ds.created_at DESC
                LIMIT 1
                """,
                (driver_id,),
            )
            row = cur.fetchone()
            if not row:
                return None
            return str(row[0])

    def _ensure_wallet(self, conn, user_id: str, user_type: str) -> int:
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

    def _credit_wallet(self, conn, wallet_id: int, amount: Decimal) -> None:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT balance, status
                FROM wallets
                WHERE id = %s
                FOR UPDATE
                """,
                (wallet_id,),
            )
            row = cur.fetchone()
            if not row:
                raise ValueError("wallet not found")

            balance, status = row
            if status != "ACTIVE":
                raise ValueError("wallet is not active")

            current = Decimal(str(balance))
            new_balance = _money(current + amount)
            cur.execute(
                "UPDATE wallets SET balance = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                (new_balance, wallet_id),
            )

    def _release_escrow_if_held(self, conn, escrow_id: int) -> bool:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE escrow_transactions
                SET status = 'RELEASED',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s AND status = 'HELD'
                RETURNING id
                """,
                (escrow_id,),
            )
            row = cur.fetchone()
            return bool(row)


def run_midnight_sweep(service_name: Optional[str] = None) -> Dict[str, Any]:
    return PayoutEngine(service_name=service_name).run_midnight_sweep()


def run_wallet_payout_sweep(service_name: Optional[str] = None) -> Dict[str, Any]:
    return PayoutEngine(service_name=service_name).run_wallet_payout_sweep()
