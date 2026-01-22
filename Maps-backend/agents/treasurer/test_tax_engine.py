import asyncio
import importlib.util
import os
import sys
import unittest


_repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)


def _load_module(name: str, relative_path: str):
    here = os.path.dirname(__file__)
    path = os.path.join(here, relative_path)
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tax_engine_mod = _load_module("tax_engine", os.path.join("services", "tax_engine.py"))


class TaxEngineTests(unittest.TestCase):
    def test_free_driver_split(self):
        out = tax_engine_mod.calculate_split(
            market_price=210.0,
            driver_plan="free",
            passenger_plan="free",
        )
        self.assertAlmostEqual(out["gst"], 10.0)
        self.assertAlmostEqual(out["navigate_revenue"], 40.0)
        self.assertAlmostEqual(out["driver_payout"], 160.0)

    def test_titanium_driver_split(self):
        out = tax_engine_mod.calculate_split(
            market_price=210.0,
            driver_plan="titanium",
            passenger_plan="free",
        )
        self.assertAlmostEqual(out["gst"], 10.0)
        self.assertAlmostEqual(out["navigate_revenue"], 20.0)
        self.assertAlmostEqual(out["driver_payout"], 180.0)

    def test_premium_passenger_cap(self):
        out = tax_engine_mod.calculate_split(
            market_price=250.0,
            driver_plan="free",
            passenger_plan="premium",
            base_price=200.0,
        )
        total = out["gst"] + out["navigate_revenue"] + out["driver_payout"]
        self.assertAlmostEqual(total, 220.0)
        self.assertLess(total, 250.0)

    def test_fetch_internal_status_safe_fail_when_url_empty(self):
        original = os.environ.get("SUBSCRIPTION_URL")
        os.environ["SUBSCRIPTION_URL"] = ""
        try:
            out = asyncio.run(tax_engine_mod.fetch_internal_status("user-123"))
            self.assertEqual(out["plan"], "free")
            self.assertEqual(out["is_valid"], False)
        finally:
            if original is None:
                del os.environ["SUBSCRIPTION_URL"]
            else:
                os.environ["SUBSCRIPTION_URL"] = original

    def test_calculate_split_for_users_uses_internal_status(self):
        original = tax_engine_mod.fetch_internal_status

        async def _stub(user_id: str):
            if user_id == "driver":
                return {"plan": "titanium", "is_valid": True}
            if user_id == "passenger":
                return {"plan": "premium", "is_valid": True}
            return {"plan": "free", "is_valid": False}

        tax_engine_mod.fetch_internal_status = _stub
        try:
            out = asyncio.run(
                tax_engine_mod.calculate_split_for_users(
                    market_price=250.0,
                    driver_id="driver",
                    passenger_id="passenger",
                    base_price=200.0,
                )
            )
            total = out["gst"] + out["navigate_revenue"] + out["driver_payout"]
            self.assertAlmostEqual(total, 220.0)
            self.assertAlmostEqual(out["navigate_revenue"], 20.0)
        finally:
            tax_engine_mod.fetch_internal_status = original


if __name__ == "__main__":
    unittest.main()
