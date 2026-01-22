import argparse
import asyncio
import json
import random
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from faker import Faker


def _normalize_total(value: int) -> int:
    if value <= 0:
        raise ValueError("--total must be > 0")
    return value


def _random_created_at(rng: random.Random, max_age_hours: int) -> datetime:
    now = datetime.now(timezone.utc)
    delta_s = rng.randint(0, max(1, int(max_age_hours)) * 3600)
    return now - timedelta(seconds=delta_s)


def _payload(fake: Faker, *, category: str, latency_ms: float | None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "category": category,
        "message": fake.sentence(nb_words=12),
        "trace_id": fake.uuid4(),
        "customer_id": fake.uuid4(),
    }

    if latency_ms is not None:
        payload["latency_ms"] = round(float(latency_ms), 2)

    return payload


async def _inject(args: argparse.Namespace) -> int:
    try:
        from app.core.database import AsyncSessionLocal
        from app.core.security import encrypt_text
        from app.models.ticket import SupportTicket
    except Exception as exc:
        raise RuntimeError(
            "Failed to import support-service modules. Run from support-service/ and ensure DB_URL and SUPPORT_ENCRYPTION_KEY are set."
        ) from exc

    rng = random.Random(args.seed)
    fake = Faker()
    if args.seed is not None:
        Faker.seed(args.seed)

    specs: list[dict[str, Any]] = []

    def add_many(
        n: int,
        *,
        category: str,
        severity: str,
        status: str,
        latency_range: tuple[float, float] | None = None,
    ) -> None:
        for _ in range(int(n)):
            latency = None
            if latency_range is not None:
                latency = rng.uniform(latency_range[0], latency_range[1])

            specs.append(
                {
                    "category": category,
                    "severity": severity,
                    "status": status,
                    "latency_ms": latency,
                }
            )

    add_many(args.payment_critical, category="payment", severity="CRITICAL", status="OPEN")
    add_many(args.safety, category="safety", severity="HIGH", status="OPEN")
    add_many(
        args.booking_latency,
        category="booking",
        severity="MEDIUM",
        status="OPEN",
        latency_range=(5500, 15000),
    )
    add_many(args.driver_churn, category="driver_ops", severity="HIGH", status="OPEN")
    add_many(args.active_users, category="active_user", severity="LOW", status="ACTIVE")

    remaining = int(args.total) - len(specs)
    if remaining < 0:
        raise ValueError(
            "Bucket totals exceed --total. Reduce --payment-critical/--safety/--booking-latency/--driver-churn/--active-users or increase --total."
        )

    filler_categories = ["general", "billing", "account", "maps", "dispatch", "support"]
    filler_severities = ["LOW", "MEDIUM", "HIGH"]
    filler_statuses = ["OPEN", "OPEN", "OPEN", "RESOLVED"]

    for _ in range(remaining):
        category = rng.choice(filler_categories)
        severity = rng.choice(filler_severities)
        status = rng.choice(filler_statuses)
        latency_ms = None

        if category == "booking" and rng.random() < 0.25:
            latency_ms = rng.uniform(50, 4500)

        specs.append(
            {
                "category": category,
                "severity": severity,
                "status": status,
                "latency_ms": latency_ms,
            }
        )

    rng.shuffle(specs)

    tickets: list[Any] = []
    by_category: Counter[str] = Counter()
    by_severity: Counter[str] = Counter()
    by_status: Counter[str] = Counter()

    for spec in specs:
        by_category[str(spec["category"])] += 1
        by_severity[str(spec["severity"]).upper()] += 1
        by_status[str(spec["status"]).upper()] += 1

        plaintext = json.dumps(
            _payload(fake, category=str(spec["category"]), latency_ms=spec["latency_ms"]),
            separators=(",", ":"),
        )

        tickets.append(
            SupportTicket(
                status=str(spec["status"]).upper(),
                severity=str(spec["severity"]).upper(),
                encrypted_description=encrypt_text(plaintext),
                created_at=_random_created_at(rng, args.max_age_hours),
            )
        )

    async with AsyncSessionLocal() as session:
        session.add_all(tickets)

        if args.dry_run:
            await session.rollback()
        else:
            await session.commit()

    print(f"Prepared {len(specs)} tickets (dry_run={bool(args.dry_run)}).")
    print(f"By category: {dict(by_category)}")
    print(f"By severity: {dict(by_severity)}")
    print(f"By status:   {dict(by_status)}")

    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description="Inject synthetic SupportTicket rows directly into the DB to drive /tiles/live counts"
    )

    parser.add_argument("--total", type=int, default=50, help="Total tickets to create")
    parser.add_argument(
        "--max-age-hours",
        type=int,
        default=72,
        help="Randomize created_at within the last N hours",
    )
    parser.add_argument("--seed", type=int, default=None, help="Random seed for reproducibility")
    parser.add_argument("--dry-run", action="store_true", help="Generate tickets but do not commit")

    parser.add_argument(
        "--payment-critical",
        type=int,
        default=5,
        help="Count for category=payment & severity=CRITICAL (Payment Failures tile)",
    )
    parser.add_argument(
        "--safety",
        type=int,
        default=2,
        help="Count for category=safety (Safety Alerts tile)",
    )
    parser.add_argument(
        "--booking-latency",
        type=int,
        default=10,
        help="Count for category=booking & latency_ms>5000 (Booking Latency tile)",
    )
    parser.add_argument(
        "--driver-churn",
        type=int,
        default=8,
        help="Count for category=driver_ops (Driver Churn tile)",
    )
    parser.add_argument(
        "--active-users",
        type=int,
        default=15,
        help="Count for status=ACTIVE (Active Users tile)",
    )

    args = parser.parse_args(argv)

    try:
        args.total = _normalize_total(args.total)
        return asyncio.run(_inject(args))
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
