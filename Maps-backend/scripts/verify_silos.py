import argparse
import json
import os
import socket
import sys
import uuid
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple
from urllib.parse import urlparse

try:
    import httpx
except ModuleNotFoundError:
    print("FATAL: Missing dependency 'httpx'. Install dependencies with: python -m pip install -r requirements.txt")
    raise SystemExit(2)

try:
    import redis
except ModuleNotFoundError:
    print("FATAL: Missing dependency 'redis'. Install dependencies with: python -m pip install -r requirements.txt")
    raise SystemExit(2)


@dataclass
class CheckResult:
    name: str
    passed: bool
    details: str = ""


class Reporter:
    def __init__(self) -> None:
        self.results: list[CheckResult] = []

    def ok(self, name: str, details: str = "") -> None:
        self.results.append(CheckResult(name=name, passed=True, details=details))
        if details:
            print(f"[PASS] {name} - {details}")
        else:
            print(f"[PASS] {name}")

    def fail(self, name: str, details: str = "") -> None:
        self.results.append(CheckResult(name=name, passed=False, details=details))
        if details:
            print(f"[FAIL] {name} - {details}")
        else:
            print(f"[FAIL] {name}")

    @property
    def passed(self) -> int:
        return sum(1 for r in self.results if r.passed)

    @property
    def failed(self) -> int:
        return sum(1 for r in self.results if not r.passed)


def _dec2(value: Any) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _parse_host_port(url: str) -> Tuple[str, int]:
    parsed = urlparse(url)
    if not parsed.hostname:
        raise ValueError(f"Invalid url (missing hostname): {url}")

    port: Optional[int] = parsed.port
    if port is None:
        if parsed.scheme == "https":
            port = 443
        else:
            port = 80

    return parsed.hostname, port


def _socket_check(host: str, port: int, timeout_seconds: float = 2.0) -> Tuple[bool, str]:
    try:
        with socket.create_connection((host, port), timeout=timeout_seconds):
            return True, ""
    except Exception as e:
        return False, str(e)


def _read_dockerignore() -> Tuple[bool, str]:
    backend_dir = Path(__file__).resolve().parents[1]
    dockerignore_path = backend_dir / ".dockerignore"
    if not dockerignore_path.exists():
        return False, f"Missing {dockerignore_path}"

    content = dockerignore_path.read_text(encoding="utf-8", errors="replace")
    patterns = [
        line.strip()
        for line in content.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]

    if "scripts/" not in patterns:
        return False, "Missing required ignore rule: scripts/"

    return True, ""


def _http_json(client: httpx.Client, method: str, url: str, *, headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, Any]]:
    try:
        resp = client.request(method, url, headers=headers)
    except Exception as e:
        return 0, {"_error": str(e)}
    try:
        data = resp.json()
    except Exception:
        data = {"_non_json_body": resp.text}
    return resp.status_code, data


def _http_bytes(client: httpx.Client, method: str, url: str, *, headers: Optional[Dict[str, str]] = None) -> Tuple[int, bytes, Dict[str, str]]:
    try:
        resp = client.request(method, url, headers=headers)
        return resp.status_code, resp.content, dict(resp.headers)
    except Exception as e:
        return 0, b"", {"_error": str(e)}


def _assert_keys_exact(reporter: Reporter, name: str, payload: Dict[str, Any], expected_keys: Iterable[str]) -> None:
    expected = set(expected_keys)
    actual = set(payload.keys())
    if actual != expected:
        reporter.fail(name, f"Unexpected keys. expected={sorted(expected)} actual={sorted(actual)}")
        return
    reporter.ok(name)


def main() -> int:
    parser = argparse.ArgumentParser(prog="verify_silos.py")
    parser.add_argument("--url", default="http://localhost:8000")
    parser.add_argument("--redis", default="localhost")
    parser.add_argument("--keep-data", action="store_true")
    args = parser.parse_args()

    reporter = Reporter()

    print("=== Chaos-Proof Financial Silo Verifier ===")

    ok_dockerignore, dockerignore_details = _read_dockerignore()
    if ok_dockerignore:
        reporter.ok("Maps-backend/.dockerignore", "scripts/ is present")
    else:
        reporter.fail("Maps-backend/.dockerignore", dockerignore_details)

    api_host, api_port = "", 0
    try:
        api_host, api_port = _parse_host_port(args.url)
        ok, err = _socket_check(api_host, api_port)
        if ok:
            reporter.ok("API TCP connect", f"{api_host}:{api_port}")
        else:
            reporter.fail("API TCP connect", f"{api_host}:{api_port} - {err}")
    except Exception as e:
        reporter.fail("API URL parse", str(e))

    ok, err = _socket_check(args.redis, 6379)
    if ok:
        reporter.ok("Redis TCP connect", f"{args.redis}:6379")
    else:
        reporter.fail("Redis TCP connect", f"{args.redis}:6379 - {err}")

    redis_password_set = bool(os.getenv("REDIS_PASSWORD"))
    if redis_password_set:
        reporter.ok("REDIS_PASSWORD env", "set")
    else:
        reporter.fail("REDIS_PASSWORD env", "not set")

    r = redis.Redis(
        host=args.redis,
        password=os.getenv("REDIS_PASSWORD"),
        decode_responses=True,
    )

    try:
        r.ping()
        reporter.ok("Redis PING")
    except Exception as e:
        reporter.fail("Redis PING", str(e))

    base_url = args.url.rstrip("/")

    with httpx.Client(timeout=10.0) as client:
        try:
            health_status, health_body = _http_json(client, "GET", f"{base_url}/health")
            if health_status == 200:
                reporter.ok("API /health", "200")
            else:
                reporter.fail("API /health", f"{health_status} {health_body}")
        except Exception as e:
            reporter.fail("API /health", str(e))

        test_keys: list[str] = []
        try:
            ride_uuid = str(uuid.uuid4())
            rider_id = f"verify_rider_{uuid.uuid4().hex[:8]}"
            driver_id = f"verify_driver_{uuid.uuid4().hex[:8]}"

            total_fare = _dec2("100.00")
            safety_fee = _dec2("10.00")
            gst = _dec2((total_fare + safety_fee) * _dec2("0.18"))
            total_paid = _dec2(total_fare + safety_fee + gst)

            driver_gross = _dec2("100.00")
            commission_percentage = _dec2("10.00")
            commission_deduction = _dec2(driver_gross * (commission_percentage / _dec2("100")))
            driver_net = _dec2(driver_gross - commission_deduction)

            rider_silo_key = f"financial_silo:rider:{ride_uuid}"
            driver_silo_key = f"financial_silo:driver:{ride_uuid}"
            master_key = f"master_vault:{ride_uuid}"

            rider_silo_payload = {
                "ride_uuid": ride_uuid,
                "rider_id": rider_id,
                "total_fare": float(total_fare),
                "safety_fee": float(safety_fee),
                "gst": float(gst),
                "total_paid": float(total_paid),
            }

            driver_silo_payload = {
                "ride_uuid": ride_uuid,
                "driver_id": driver_id,
                "your_earnings": float(driver_net),
            }

            master_payload = {
                "ride_uuid": ride_uuid,
                "driver_id": driver_id,
                "rider_id": rider_id,
                "rider_total_paid": float(total_paid),
                "base_fare": float(total_fare),
                "surge_multiplier": 1.0,
                "surge_amount": 0.0,
                "safety_fee": float(safety_fee),
                "gst": float(gst),
                "driver_net_earnings": float(driver_net),
                "driver_gross_earnings": float(driver_gross),
                "commission_deduction": float(commission_deduction),
                "commission_percentage": float(commission_percentage),
                "commission_type": "VEHICLE_BASED",
                "navigate_commission": float(commission_deduction),
                "navigate_total_revenue": float(commission_deduction + safety_fee),
                "margin_gap": float(total_paid - driver_net),
                "vehicle_type": "SEDAN",
                "insurance_status": "VERIFIED",
                "health_insurance_valid": True,
                "term_insurance_valid": True,
                "compliance_snapshot": {"source": "verify_silos", "ts": str(uuid.uuid4())},
                "safety_fee_config": {"default_safety_fee": float(safety_fee), "min_safety_fee": 0.0, "max_safety_fee": 9999.0},
                "commission_config": {"vehicle_rates": {"SEDAN": float(commission_percentage)}, "insurance_override_enabled": True, "standard_commission": float(commission_percentage)},
                "created_by": "verify_silos",
                "audit_signature": f"verify-{uuid.uuid4().hex}",
            }

            for key, payload in (
                (rider_silo_key, rider_silo_payload),
                (driver_silo_key, driver_silo_payload),
                (master_key, master_payload),
            ):
                r.set(key, json.dumps(payload, ensure_ascii=False))
                test_keys.append(key)

            reporter.ok("Redis inject", f"ride_uuid={ride_uuid}")

            rider_headers = {"X-User-ID": rider_id, "X-User-Type": "RIDER"}
            driver_headers = {"X-User-ID": driver_id, "X-User-Type": "DRIVER"}
            admin_headers = {"X-Admin-ID": "verify_admin"}

            status_code, body = _http_json(client, "GET", f"{base_url}/financial/rider/{ride_uuid}", headers=rider_headers)
            if status_code != 200:
                reporter.fail("Rider view (happy)", f"status={status_code} body={body}")
            else:
                _assert_keys_exact(
                    reporter,
                    "Rider view shape",
                    body,
                    ["ride_uuid", "total_fare", "safety_fee", "gst", "total_paid"],
                )

                if _dec2(body["total_paid"]) != total_paid:
                    reporter.fail("Rider view totals", f"expected total_paid={total_paid} got={body.get('total_paid')}")
                elif _dec2(body["total_fare"]) != total_fare or _dec2(body["safety_fee"]) != safety_fee or _dec2(body["gst"]) != gst:
                    reporter.fail("Rider view line items", f"expected fare={total_fare}, fee={safety_fee}, gst={gst} got={body}")
                else:
                    reporter.ok("Rider view totals")

            status_code, body = _http_json(client, "GET", f"{base_url}/financial/driver/{ride_uuid}", headers=driver_headers)
            if status_code != 200:
                reporter.fail("Driver view (happy)", f"status={status_code} body={body}")
            else:
                expected_keys = ["ride_uuid", "your_earnings"]
                _assert_keys_exact(reporter, "Driver view shape", body, expected_keys)

                if _dec2(body["your_earnings"]) != driver_net:
                    reporter.fail("Driver view earnings", f"expected your_earnings={driver_net} got={body.get('your_earnings')}")
                else:
                    reporter.ok("Driver view earnings")

            status_code, body = _http_json(client, "GET", f"{base_url}/financial/master/{ride_uuid}", headers=admin_headers)
            if status_code != 200:
                reporter.fail("Master vault (happy)", f"status={status_code} body={body}")
            else:
                if _dec2(body.get("rider_total_paid")) != total_paid:
                    reporter.fail("Master vault total_paid", f"expected rider_total_paid={total_paid} got={body.get('rider_total_paid')}")
                elif _dec2(body.get("driver_net_earnings")) != driver_net:
                    reporter.fail("Master vault driver_net", f"expected driver_net_earnings={driver_net} got={body.get('driver_net_earnings')}")
                elif _dec2(body.get("margin_gap")) != _dec2(total_paid - driver_net):
                    reporter.fail("Master vault margin_gap", f"expected margin_gap={_dec2(total_paid - driver_net)} got={body.get('margin_gap')}")
                else:
                    reporter.ok("Master vault integrity")

            status_code, _ = _http_json(
                client,
                "GET",
                f"{base_url}/financial/rider/{ride_uuid}",
                headers={"X-User-ID": "not_the_owner", "X-User-Type": "RIDER"},
            )
            if status_code == 403:
                reporter.ok("IDOR: rider ownership enforced", "403")
            else:
                reporter.fail("IDOR: rider ownership enforced", f"expected 403 got {status_code}")

            status_code, _ = _http_json(
                client,
                "GET",
                f"{base_url}/financial/driver/{ride_uuid}",
                headers={"X-User-ID": "not_the_owner", "X-User-Type": "DRIVER"},
            )
            if status_code == 403:
                reporter.ok("IDOR: driver ownership enforced", "403")
            else:
                reporter.fail("IDOR: driver ownership enforced", f"expected 403 got {status_code}")

            status_code, _ = _http_json(
                client,
                "GET",
                f"{base_url}/financial/rider/{ride_uuid}",
                headers={"X-User-ID": rider_id, "X-User-Type": "DRIVER"},
            )
            if status_code == 403:
                reporter.ok("Role spoof: rider endpoint rejects DRIVER", "403")
            else:
                reporter.fail("Role spoof: rider endpoint rejects DRIVER", f"expected 403 got {status_code}")

            status_code, _ = _http_json(
                client,
                "GET",
                f"{base_url}/financial/driver/{ride_uuid}",
                headers={"X-User-ID": driver_id, "X-User-Type": "RIDER"},
            )
            if status_code == 403:
                reporter.ok("Role spoof: driver endpoint rejects RIDER", "403")
            else:
                reporter.fail("Role spoof: driver endpoint rejects RIDER", f"expected 403 got {status_code}")

            missing_ride_uuid = str(uuid.uuid4())
            status_code, _ = _http_json(client, "GET", f"{base_url}/financial/rider/{missing_ride_uuid}", headers=rider_headers)
            if status_code == 404:
                reporter.ok("Missing ride returns 404", "404")
            else:
                reporter.fail("Missing ride returns 404", f"expected 404 got {status_code}")

            status_code, _ = _http_json(client, "GET", f"{base_url}/financial/rider/{ride_uuid}", headers={"X-User-Type": "RIDER"})
            if status_code in (400, 422):
                reporter.ok("Malformed headers rejected", str(status_code))
            else:
                reporter.fail("Malformed headers rejected", f"expected 400/422 got {status_code}")

            zero_ride_uuid = str(uuid.uuid4())
            zero_rider_id = f"verify_rider_{uuid.uuid4().hex[:8]}"
            zero_driver_id = f"verify_driver_{uuid.uuid4().hex[:8]}"

            zero_rider_key = f"financial_silo:rider:{zero_ride_uuid}"
            zero_driver_key = f"financial_silo:driver:{zero_ride_uuid}"
            zero_master_key = f"master_vault:{zero_ride_uuid}"

            zero_rider_payload = {
                "ride_uuid": zero_ride_uuid,
                "rider_id": zero_rider_id,
                "total_fare": 0.0,
                "safety_fee": 0.0,
                "gst": 0.0,
                "total_paid": 0.0,
            }
            zero_driver_payload = {
                "ride_uuid": zero_ride_uuid,
                "driver_id": zero_driver_id,
                "your_earnings": 0.0,
            }
            zero_master_payload = {
                "ride_uuid": zero_ride_uuid,
                "driver_id": zero_driver_id,
                "rider_id": zero_rider_id,
                "rider_total_paid": 0.0,
                "base_fare": 0.0,
                "surge_multiplier": 1.0,
                "surge_amount": 0.0,
                "safety_fee": 0.0,
                "gst": 0.0,
                "driver_net_earnings": 0.0,
                "driver_gross_earnings": 0.0,
                "commission_deduction": 0.0,
                "commission_percentage": 0.0,
                "commission_type": "STANDARD",
                "navigate_commission": 0.0,
                "navigate_total_revenue": 0.0,
                "margin_gap": 0.0,
                "vehicle_type": "SEDAN",
                "insurance_status": "MISSING",
                "health_insurance_valid": False,
                "term_insurance_valid": False,
                "compliance_snapshot": {"source": "verify_silos"},
                "safety_fee_config": {"default_safety_fee": 0.0, "min_safety_fee": 0.0, "max_safety_fee": 0.0},
                "commission_config": {"vehicle_rates": {"SEDAN": 0.0}, "insurance_override_enabled": True, "standard_commission": 0.0},
                "created_by": "verify_silos",
                "audit_signature": f"verify-{uuid.uuid4().hex}",
            }

            for key, payload in (
                (zero_rider_key, zero_rider_payload),
                (zero_driver_key, zero_driver_payload),
                (zero_master_key, zero_master_payload),
            ):
                r.set(key, json.dumps(payload, ensure_ascii=False))
                test_keys.append(key)

            status_code, body = _http_json(
                client,
                "GET",
                f"{base_url}/financial/rider/{zero_ride_uuid}",
                headers={"X-User-ID": zero_rider_id, "X-User-Type": "RIDER"},
            )
            if status_code != 200:
                reporter.fail("Zero fare rider view", f"expected 200 got {status_code} body={body}")
            else:
                if _dec2(body.get("total_paid")) == _dec2("0"):
                    reporter.ok("Zero fare rider view", "200")
                else:
                    reporter.fail("Zero fare rider view", f"expected total_paid=0 got {body.get('total_paid')}")

            unicode_ride_uuid = str(uuid.uuid4())
            unicode_driver_id = f"verify_driver_{uuid.uuid4().hex[:8]}"
            unicode_rider_id = f"verify_rider_{uuid.uuid4().hex[:8]}"

            unicode_label = "ईंधन समायोजन – 燃料调整 – Δ"

            unicode_rider_key = f"financial_silo:rider:{unicode_ride_uuid}"
            unicode_driver_key = f"financial_silo:driver:{unicode_ride_uuid}"
            unicode_master_key = f"master_vault:{unicode_ride_uuid}"

            unicode_rider_payload = {
                "ride_uuid": unicode_ride_uuid,
                "rider_id": unicode_rider_id,
                "total_fare": 50.0,
                "safety_fee": 0.0,
                "gst": 9.0,
                "total_paid": 59.0,
            }
            unicode_driver_payload = {
                "ride_uuid": unicode_ride_uuid,
                "driver_id": unicode_driver_id,
                "your_earnings": 45.0,
                "adjustment_label": unicode_label,
            }
            unicode_master_payload = {
                "ride_uuid": unicode_ride_uuid,
                "driver_id": unicode_driver_id,
                "rider_id": unicode_rider_id,
                "rider_total_paid": 59.0,
                "base_fare": 50.0,
                "surge_multiplier": 1.0,
                "surge_amount": 0.0,
                "safety_fee": 0.0,
                "gst": 9.0,
                "driver_net_earnings": 45.0,
                "driver_gross_earnings": 50.0,
                "commission_deduction": 5.0,
                "commission_percentage": 10.0,
                "commission_type": "VEHICLE_BASED",
                "navigate_commission": 5.0,
                "navigate_total_revenue": 5.0,
                "margin_gap": 14.0,
                "vehicle_type": "SEDAN",
                "insurance_status": "VERIFIED",
                "health_insurance_valid": True,
                "term_insurance_valid": True,
                "compliance_snapshot": {"source": "verify_silos"},
                "safety_fee_config": {"default_safety_fee": 0.0, "min_safety_fee": 0.0, "max_safety_fee": 0.0},
                "commission_config": {"vehicle_rates": {"SEDAN": 10.0}, "insurance_override_enabled": True, "standard_commission": 10.0},
                "created_by": "verify_silos",
                "audit_signature": f"verify-{uuid.uuid4().hex}",
            }

            for key, payload in (
                (unicode_rider_key, unicode_rider_payload),
                (unicode_driver_key, unicode_driver_payload),
                (unicode_master_key, unicode_master_payload),
            ):
                r.set(key, json.dumps(payload, ensure_ascii=False))
                test_keys.append(key)

            status_code, body = _http_json(
                client,
                "GET",
                f"{base_url}/financial/driver/{unicode_ride_uuid}",
                headers={"X-User-ID": unicode_driver_id, "X-User-Type": "DRIVER"},
            )
            if status_code != 200:
                reporter.fail("Unicode adjustment label", f"expected 200 got {status_code} body={body}")
            else:
                if body.get("adjustment_label") == unicode_label:
                    reporter.ok("Unicode adjustment label", "preserved")
                else:
                    reporter.fail("Unicode adjustment label", f"mismatch got={body.get('adjustment_label')}")

            status_code, content, headers = _http_bytes(
                client,
                "GET",
                f"{base_url}/financial/rider/{ride_uuid}/pdf",
                headers=rider_headers,
            )
            if status_code == 200 and content:
                reporter.ok("Rider PDF endpoint", headers.get("content-type", ""))
            else:
                reporter.fail("Rider PDF endpoint", f"status={status_code} content_len={len(content)}")

            status_code, content, headers = _http_bytes(
                client,
                "GET",
                f"{base_url}/financial/driver/{ride_uuid}/pdf",
                headers=driver_headers,
            )
            if status_code == 200 and content:
                reporter.ok("Driver PDF endpoint", headers.get("content-type", ""))
            else:
                reporter.fail("Driver PDF endpoint", f"status={status_code} content_len={len(content)}")

        except Exception as e:
            reporter.fail("Test suite execution", str(e))
        finally:
            if not args.keep_data:
                if test_keys:
                    try:
                        r.delete(*test_keys)
                        reporter.ok("Redis cleanup", f"deleted={len(test_keys)} keys")
                    except Exception as e:
                        reporter.fail("Redis cleanup", str(e))
            else:
                reporter.ok("Redis cleanup", "--keep-data set")

    print("=== Summary ===")
    print(f"Passed: {reporter.passed}")
    print(f"Failed: {reporter.failed}")

    if reporter.failed > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
