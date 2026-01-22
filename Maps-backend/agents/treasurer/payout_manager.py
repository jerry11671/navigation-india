from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider
from shared.resilience import ErrorCodes

_FROZEN_KEY_PREFIX = "sentinel:frozen:"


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
class WalletRef:
    user_id: str
    user_type: str


class PayoutManager:
    def __init__(self, service_name: str = "treasurer") -> None:
        self._service_name = service_name

    def process_ride_start(
        self,
        ride_id: str,
        passenger_id: str,
        driver_id: str,
        amount: Decimal,
        passenger_user_type: str = "PASSENGER",
        driver_user_type: str = "DRIVER",
        payout_speed: Optional[str] = None,
        commission_amount: Optional[Decimal] = None,
    ) -> Dict[str, Any]:
        """
        Process payment at ride start.
        
        Payment Flow:
        1. Check wallet balance
        2. If insufficient, attempt to pull funds (external payment)
        3. Debit passenger wallet
        4. Create escrow (held until ride completion or midnight sweep)
        
        Payout is NOT released at start - only after ride completion for premium
        or at 00:05am for basic drivers.
        """
        redis = get_redis()
        if _is_user_frozen(redis, passenger_id) or _is_user_frozen(redis, driver_id):
            raise ValueError(f"{ErrorCodes.NAV_COMPLIANCE_BLOCK}:ACCOUNT_FROZEN")

        provider = get_resource_provider()
        commission_amount = commission_amount or Decimal("0")

        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                passenger_wallet_id = self._ensure_wallet(conn, WalletRef(passenger_id, passenger_user_type))
                driver_wallet_id = self._ensure_wallet(conn, WalletRef(driver_id, driver_user_type))

                balance = self._get_wallet_balance(conn, passenger_wallet_id)
                if balance < amount:
                    shortfall = amount - balance
                    conn.rollback()
                    return {
                        "ride_id": ride_id,
                        "success": False,
                        "error": "insufficient_balance",
                        "shortfall": float(shortfall),
                        "action": "pull_funds_to_wallet",
                        "wallet_balance": float(balance),
                        "required_amount": float(amount),
                    }

                self._debit_wallet(conn, passenger_wallet_id, amount)
                escrow_id = self._create_escrow(conn, ride_id, passenger_id, driver_id, amount)

                final_payout_speed = payout_speed or self._get_driver_payout_speed(conn, driver_id) or "DAILY_MIDNIGHT"

                conn.commit()
                return {
                    "ride_id": ride_id,
                    "success": True,
                    "escrow_transaction_id": int(escrow_id),
                    "payout_speed": final_payout_speed,
                    "released": False,
                    "amount_collected": float(amount),
                }
            except Exception:
                conn.rollback()
                raise

    def process_ride_complete(
        self,
        ride_id: str,
        driver_id: str,
        commission_amount: Optional[Decimal] = None,
    ) -> Dict[str, Any]:
        """
        Process driver payout on ride completion.
        
        Payout Rules:
        - PREMIUM/ELITE: Immediate credit after ride completion
        - BASIC: Held until 00:05am, requires logout 23:30-00:05 (35 min)
        """
        redis = get_redis()
        if _is_user_frozen(redis, driver_id):
            raise ValueError(f"{ErrorCodes.NAV_COMPLIANCE_BLOCK}:ACCOUNT_FROZEN")

        provider = get_resource_provider()
        commission_amount = commission_amount or Decimal("0")

        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                escrow = self._get_escrow_by_ride(conn, ride_id)
                if not escrow:
                    conn.rollback()
                    return {"success": False, "error": "escrow_not_found"}

                escrow_id, amount, status = escrow
                if status != "HELD":
                    conn.rollback()
                    return {"success": False, "error": "escrow_already_released"}

                payout_speed = self._get_driver_payout_speed(conn, driver_id) or "DAILY_MIDNIGHT"

                if payout_speed in ("INSTANT_ON_COMPLETE", "INSTANT"):
                    driver_wallet_id = self._ensure_wallet(conn, WalletRef(driver_id, "DRIVER"))
                    net = self._money(Decimal(str(amount)) - commission_amount)
                    if net < 0:
                        net = Decimal("0")
                    self._release_escrow(conn, escrow_id)
                    self._credit_wallet(conn, driver_wallet_id, net)
                    conn.commit()
                    return {
                        "success": True,
                        "ride_id": ride_id,
                        "payout_speed": payout_speed,
                        "credited_immediately": True,
                        "amount": float(net),
                        "credited_at": __import__("time").time(),
                    }

                conn.commit()
                return {
                    "success": True,
                    "ride_id": ride_id,
                    "payout_speed": payout_speed,
                    "credited_immediately": False,
                    "amount": float(Decimal(str(amount)) - commission_amount),
                    "scheduled_at": "00:05:00",
                    "requires_logout": True,
                    "logout_window": {"start": "23:30:00", "end": "00:05:00"},
                    "logout_duration_minutes": 35,
                }
            except Exception:
                conn.rollback()
                raise

    def _get_wallet_balance(self, conn, wallet_id: int) -> Decimal:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT balance FROM wallets WHERE id = %s",
                (wallet_id,),
            )
            row = cur.fetchone()
            if not row:
                return Decimal("0")
            return Decimal(str(row[0]))

    def _get_escrow_by_ride(self, conn, ride_id: str) -> Optional[tuple]:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id, amount, status
                FROM escrow_transactions
                WHERE ride_id = %s
                ORDER BY created_at DESC
                LIMIT 1
                """,
                (ride_id,),
            )
            return cur.fetchone()

    def run_midnight_sweep(self) -> Dict[str, Any]:
        from agents.treasurer.services.payout_engine import run_midnight_sweep

        return run_midnight_sweep(service_name=self._service_name)

    def run_wallet_payout_sweep(self) -> Dict[str, Any]:
        from agents.treasurer.services.payout_engine import run_wallet_payout_sweep

        return run_wallet_payout_sweep(service_name=self._service_name)

    def process_penalty(
        self,
        driver_id: str,
        amount: Decimal,
    ) -> Dict[str, Any]:
        redis = get_redis()
        if _is_user_frozen(redis, driver_id):
            raise ValueError(f"{ErrorCodes.NAV_COMPLIANCE_BLOCK}:ACCOUNT_FROZEN")

        provider = get_resource_provider()

        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                plan = self._get_driver_plan(conn, driver_id)
                waivers_left = 0
                discount_percent = Decimal("0")

                if plan:
                    waiver_count = int(plan.get("cancellation_waiver_count") or 0)
                    used = int(plan.get("cancellation_waivers_used") or 0)
                    waivers_left = max(0, waiver_count - used)
                    discount_percent = Decimal(str(plan.get("penalty_discount_percent") or "0"))

                if waivers_left > 0:
                    self._increment_waiver_used(conn, driver_id)
                    conn.commit()
                    return {"waived": True, "debited": 0.0, "waivers_left": waivers_left - 1}

                discounted = self._money(amount * (Decimal("1") - (discount_percent / Decimal("100"))))
                wallet_id = self._ensure_wallet(conn, WalletRef(driver_id, "DRIVER"))
                self._debit_wallet(conn, wallet_id, discounted)
                conn.commit()
                return {"waived": False, "debited": float(discounted), "waivers_left": 0}
            except Exception:
                conn.rollback()
                raise

    def _ensure_wallet(self, conn, wallet: WalletRef) -> int:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO wallets (user_id, user_type, balance, status)
                VALUES (%s, %s, 0, 'ACTIVE')
                ON CONFLICT (user_id, user_type) DO UPDATE SET
                    updated_at = CURRENT_TIMESTAMP
                RETURNING id
                """,
                (wallet.user_id, wallet.user_type),
            )
            wallet_id = cur.fetchone()[0]
            return int(wallet_id)

    def _debit_wallet(self, conn, wallet_id: int, amount: Decimal) -> None:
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
            new_balance = current - amount
            if new_balance < 0:
                raise ValueError("insufficient balance")

            cur.execute(
                "UPDATE wallets SET balance = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                (self._money(new_balance), wallet_id),
            )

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
            new_balance = current + amount
            cur.execute(
                "UPDATE wallets SET balance = %s, updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                (self._money(new_balance), wallet_id),
            )

    def _create_escrow(self, conn, ride_id: str, passenger_id: str, driver_id: str, amount: Decimal) -> int:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO escrow_transactions (ride_id, passenger_id, driver_id, amount, status)
                VALUES (%s, %s, %s, %s, 'HELD')
                RETURNING id
                """,
                (ride_id, passenger_id, driver_id, self._money(amount)),
            )
            return int(cur.fetchone()[0])

    def _release_escrow(self, conn, escrow_id: int) -> None:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE escrow_transactions SET status = 'RELEASED', updated_at = CURRENT_TIMESTAMP WHERE id = %s",
                (escrow_id,),
            )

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

    def _get_driver_plan(self, conn, driver_id: str) -> Optional[Dict[str, Any]]:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    sp.id,
                    sp.cancellation_waiver_count,
                    sp.penalty_discount_percent,
                    ds.cancellation_waivers_used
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
            return {
                "plan_id": int(row[0]),
                "cancellation_waiver_count": int(row[1] or 0),
                "penalty_discount_percent": float(row[2] or 0),
                "cancellation_waivers_used": int(row[3] or 0),
            }

    def _increment_waiver_used(self, conn, driver_id: str) -> None:
        with conn.cursor() as cur:
            cur.execute(
                """
                UPDATE driver_subscriptions
                SET cancellation_waivers_used = cancellation_waivers_used + 1,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = (
                    SELECT id
                    FROM driver_subscriptions
                    WHERE driver_id = %s
                    ORDER BY created_at DESC
                    LIMIT 1
                )
                """,
                (driver_id,),
            )

    def _money(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
