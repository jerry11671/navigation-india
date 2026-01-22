from __future__ import annotations

import os
from decimal import Decimal
from typing import Optional

from shared.resource_provider import get_resource_provider


class LedgerVault:
    def __init__(self, service_name: Optional[str] = None, campaign_name: str = "GLOBAL_REFERRAL_2026") -> None:
        self._service_name = service_name or os.getenv("SERVICE_NAME", "treasurer")
        self._campaign_name = campaign_name

    def process_payout(self, beneficiary_id: str, amount: float, idempotency_key: str) -> str:
        provider = get_resource_provider()
        amt = Decimal(str(amount))

        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = False
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT status FROM payout_ledger WHERE idempotency_key = %s",
                        (idempotency_key,),
                    )
                    row = cur.fetchone()
                    if row:
                        conn.rollback()
                        return "SKIPPED_DUPLICATE"

                    cur.execute(
                        """
                        SELECT current_spend, total_limit, is_active
                        FROM growth_budget
                        WHERE campaign_name = %s
                        FOR UPDATE
                        """,
                        (self._campaign_name,),
                    )
                    budget_row = cur.fetchone()
                    if not budget_row:
                        conn.rollback()
                        return "CONFIG_ERROR"

                    current_spend, total_limit, is_active = budget_row
                    current = Decimal(str(current_spend))
                    limit = Decimal(str(total_limit))

                    if not bool(is_active):
                        status = "INACTIVE"
                    elif current + amt > limit:
                        status = "BLOCKED_CAP"
                    else:
                        cur.execute(
                            "UPDATE growth_budget SET current_spend = current_spend + %s WHERE campaign_name = %s",
                            (amt, self._campaign_name),
                        )
                        status = "PAID"

                    cur.execute(
                        """
                        INSERT INTO payout_ledger (idempotency_key, beneficiary_id, amount, status)
                        VALUES (%s, %s, %s, %s)
                        """,
                        (idempotency_key, beneficiary_id, amt, status),
                    )

                conn.commit()
                return status
            except Exception as exc:
                conn.rollback()
                if getattr(exc, "pgcode", None) == "23505":
                    return "SKIPPED_DUPLICATE"
                return "SYSTEM_ERROR"
