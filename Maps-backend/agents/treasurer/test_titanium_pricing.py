import importlib.util
import os
import sys
import unittest
from decimal import Decimal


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


fare_calculator_mod = _load_module("fare_calculator", "fare_calculator.py")
FareCalculator = fare_calculator_mod.FareCalculator
FareRule = fare_calculator_mod.FareRule


class _StubFareCalculator(FareCalculator):
    def __init__(self, rule: FareRule):
        super().__init__(service_name="treasurer")
        self._rule = rule

    def get_fare_rule(self, city_id: str, vehicle_type: str):
        return self._rule


class FareCalculatorTests(unittest.TestCase):
    def test_display_price_distance_time(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="auto",
            category="PASSENGER",
            pricing_model="DISTANCE_TIME",
            base_fare=Decimal("10"),
            per_km_rate=Decimal("2"),
            per_minute_rate=Decimal("1"),
            gst_percent=Decimal("5"),
            min_shift_hours=None,
            commission_type="PERCENT",
            commission_value=Decimal("0"),
            commission_cap=None,
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)
        out = calc.calculate_display_price(vehicle_type="auto", dist_km=5, time_min=3, city_id="GLOBAL")
        self.assertEqual(out["label"], "Total Estimate")
        self.assertEqual(out["unit"], "FIXED")
        self.assertAlmostEqual(out["display_amount"], 23.0)

    def test_display_price_hourly(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="jcb",
            category="CONSTRUCTION",
            pricing_model="HOURLY",
            base_fare=Decimal("100"),
            per_km_rate=Decimal("0"),
            per_minute_rate=Decimal("2"),
            gst_percent=Decimal("5"),
            min_shift_hours=Decimal("4"),
            commission_type="PERCENT",
            commission_value=Decimal("0"),
            commission_cap=None,
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)
        out = calc.calculate_display_price(vehicle_type="jcb", dist_km=0, time_min=0, city_id="GLOBAL")
        self.assertEqual(out["label"], "Per Hour")
        self.assertEqual(out["unit"], "HOURLY")
        self.assertEqual(out["min_duration"], "4 hr")
        self.assertAlmostEqual(out["display_amount"], 220.0)

    def test_breakdown_hourly_requires_confirmed_time(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="jcb",
            category="CONSTRUCTION",
            pricing_model="HOURLY",
            base_fare=Decimal("100"),
            per_km_rate=Decimal("0"),
            per_minute_rate=Decimal("2"),
            gst_percent=Decimal("5"),
            min_shift_hours=Decimal("2"),
            commission_type="PERCENT",
            commission_value=Decimal("0"),
            commission_cap=None,
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)

        out_unconfirmed = calc.calculate_breakdown(
            vehicle_type="jcb",
            dist_km=0,
            time_min=90,
            city_id="GLOBAL",
            confirmed_time=False,
            subscription=None,
        )
        self.assertAlmostEqual(out_unconfirmed["total_amount"], 0.0)
        self.assertEqual(out_unconfirmed["hourly"]["confirmed_time"], False)

        out_confirmed = calc.calculate_breakdown(
            vehicle_type="jcb",
            dist_km=0,
            time_min=90,
            city_id="GLOBAL",
            confirmed_time=True,
            subscription=None,
        )

        # hourly_rate = 100 + 60*2 = 220
        # raw_hours = 1.5, min_shift = 2 => billed_hours = 2
        # pre_tax = 440, gst = 22, total = 462
        self.assertAlmostEqual(out_confirmed["pre_tax_amount"], 440.0)
        self.assertAlmostEqual(out_confirmed["gst_amount"], 22.0)
        self.assertAlmostEqual(out_confirmed["total_amount"], 462.0)
        self.assertAlmostEqual(out_confirmed["hourly"]["hourly_rate"], 220.0)
        self.assertAlmostEqual(out_confirmed["hourly"]["billed_hours"], 2.0)

    def test_commission_cap_applies(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="auto",
            category="PASSENGER",
            pricing_model="DISTANCE_TIME",
            base_fare=Decimal("100"),
            per_km_rate=Decimal("0"),
            per_minute_rate=Decimal("0"),
            gst_percent=Decimal("0"),
            min_shift_hours=None,
            commission_type="PERCENT",
            commission_value=Decimal("20"),
            commission_cap=Decimal("10"),
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)
        out = calc.calculate_breakdown(vehicle_type="auto", dist_km=0, time_min=0, city_id="GLOBAL")
        self.assertAlmostEqual(out["total_amount"], 100.0)
        self.assertAlmostEqual(out["commission"]["amount"], 10.0)

    def test_commission_fixed(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="auto",
            category="PASSENGER",
            pricing_model="DISTANCE_TIME",
            base_fare=Decimal("100"),
            per_km_rate=Decimal("0"),
            per_minute_rate=Decimal("0"),
            gst_percent=Decimal("0"),
            min_shift_hours=None,
            commission_type="FIXED",
            commission_value=Decimal("7.5"),
            commission_cap=None,
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)
        out = calc.calculate_breakdown(vehicle_type="auto", dist_km=0, time_min=0, city_id="GLOBAL")
        self.assertAlmostEqual(out["total_amount"], 100.0)
        self.assertAlmostEqual(out["commission"]["amount"], 7.5)

    def test_reverse_tax_fields_consistent(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="auto",
            category="PASSENGER",
            pricing_model="DISTANCE_TIME",
            base_fare=Decimal("10"),
            per_km_rate=Decimal("2"),
            per_minute_rate=Decimal("1"),
            gst_percent=Decimal("5"),
            min_shift_hours=None,
            commission_type="PERCENT",
            commission_value=Decimal("0"),
            commission_cap=None,
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)
        out = calc.calculate_breakdown(vehicle_type="auto", dist_km=5, time_min=3, city_id="GLOBAL")
        self.assertAlmostEqual(out["reverse_tax"]["inclusive_total"], out["total_amount"])
        self.assertAlmostEqual(out["reverse_tax"]["exclusive_amount"], out["pre_tax_amount"])
        self.assertAlmostEqual(out["reverse_tax"]["gst_amount"], out["gst_amount"])

    def test_subscription_payout_speed_passthrough(self):
        rule = FareRule(
            id=1,
            city_id="GLOBAL",
            vehicle_type="auto",
            category="PASSENGER",
            pricing_model="DISTANCE_TIME",
            base_fare=Decimal("10"),
            per_km_rate=Decimal("0"),
            per_minute_rate=Decimal("0"),
            gst_percent=Decimal("0"),
            min_shift_hours=None,
            commission_type="PERCENT",
            commission_value=Decimal("0"),
            commission_cap=None,
            bid_step_amount=Decimal("0"),
            min_bid_floor_percent=Decimal("0"),
            is_active=True,
        )

        calc = _StubFareCalculator(rule)
        out = calc.calculate_breakdown(
            vehicle_type="auto",
            dist_km=0,
            time_min=0,
            city_id="GLOBAL",
            confirmed_time=False,
            subscription={"payout_speed": "INSTANT_ON_START"},
        )
        self.assertEqual(out["subscription"]["payout_speed"], "INSTANT_ON_START")


if __name__ == "__main__":
    unittest.main()
