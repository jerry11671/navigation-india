import argparse
import json
import os
import sys
import urllib.error
import urllib.request


TILE_PRESETS = [
     {
         "title": "Chat Escalations",
         "color": "red",
         "query": "category=chat_escalation&status=OPEN",
     },
     {
         "title": "Chat Safety Escalations",
         "color": "red",
         "query": "category=chat_escalation&trigger=safety&status=OPEN",
     },
    {
        "title": "Payment Failures",
        "color": "red",
        "query": "category=payment&severity=critical",
    },
    {
        "title": "Safety Alerts (SOS)",
        "color": "red",
        "query": "category=safety",
    },
    {
        "title": "Booking Latency",
        "color": "orange",
        "query": "category=booking&latency_ms>5000",
    },
    {
        "title": "Driver Churn",
        "color": "orange",
        "query": "category=driver_ops",
    },
    {
        "title": "Active Users",
        "color": "cyan",
        "query": "status=active",
    },
]


def _normalize_base_url(raw: str) -> str:
    base = (raw or "").strip()
    if not base:
        return ""
    return base.rstrip("/")


def _post_json(url: str, payload: dict, timeout_s: float) -> tuple[int, str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url=url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            return int(resp.status), resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8") if exc.fp else ""
        return int(exc.code), body


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Seed Command Center tiles via POST /tiles/create")
    parser.add_argument(
        "--base-url",
        default=os.getenv("SUPPORT_SERVICE_BASE_URL", ""),
        help="Support Service base URL (or set SUPPORT_SERVICE_BASE_URL)",
    )
    parser.add_argument("--timeout", type=float, default=4.0, help="HTTP timeout (seconds)")
    args = parser.parse_args(argv)

    base_url = _normalize_base_url(args.base_url)
    if not base_url:
        print("ERROR: missing base URL. Provide --base-url or set SUPPORT_SERVICE_BASE_URL", file=sys.stderr)
        return 2

    endpoint = f"{base_url}/tiles/create"

    created = 0
    skipped = 0

    for preset in TILE_PRESETS:
        status, body = _post_json(endpoint, preset, timeout_s=args.timeout)

        if status in {200, 201}:
            created += 1
            print(f"CREATED: {preset['title']}")
        elif status == 409:
            skipped += 1
            print(f"EXISTS:  {preset['title']}")
        else:
            print(f"ERROR:   {preset['title']} -> HTTP {status} {body}", file=sys.stderr)
            return 1

    print(f"Done. created={created} skipped={skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
