import json
import os
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, Optional

from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider


@dataclass(frozen=True)
class FareRule:
    id: int
    city_id: str
    vehicle_type: str
    category: str
    pricing_model: str
    base_fare: Decimal
    per_km_rate: Decimal
    per_minute_rate: Decimal
    gst_percent: Decimal
    min_shift_hours: Optional[Decimal]
    commission_type: str
    commission_value: Decimal
    commission_cap: Optional[Decimal]
    bid_step_amount: Decimal
    min_bid_floor_percent: Decimal
    is_active: bool


class FareCalculator:
    def __init__(self, service_name: str = "treasurer") -> None:
        self._service_name = service_name
        self._redis_ttl_seconds = int(os.getenv("FARE_RULE_CACHE_TTL_SECONDS", "600"))
        self._night_multiplier = self._decimal(os.getenv("TITANIUM_NIGHT_MULTIPLIER", "1"))
        self._cash_rounding_increment = self._decimal(os.getenv("CASH_ROUNDING_INCREMENT", "0"))

    def _cache_key(self, city_id: str, vehicle_type: str) -> str:
        return f"fare_rule:{city_id}:{vehicle_type}".lower()

    def _decimal(self, value: Any) -> Decimal:
        if value is None:
            return Decimal("0")
        return Decimal(str(value))

    def _row_to_rule(self, row: Dict[str, Any]) -> FareRule:
        return FareRule(
            id=int(row["id"]),
            city_id=str(row["city_id"]),
            vehicle_type=str(row["vehicle_type"]),
            category=str(row["category"]),
            pricing_model=str(row["pricing_model"]),
            base_fare=self._decimal(row["base_fare"]),
            per_km_rate=self._decimal(row["per_km_rate"]),
            per_minute_rate=self._decimal(row["per_minute_rate"]),
            gst_percent=self._decimal(row["gst_percent"]),
            min_shift_hours=self._decimal(row["min_shift_hours"]) if row.get("min_shift_hours") is not None else None,
            commission_type=str(row["commission_type"]),
            commission_value=self._decimal(row["commission_value"]),
            commission_cap=self._decimal(row["commission_cap"]) if row.get("commission_cap") is not None else None,
            bid_step_amount=self._decimal(row["bid_step_amount"]),
            min_bid_floor_percent=self._decimal(row["min_bid_floor_percent"]),
            is_active=bool(row["is_active"]),
        )

    def get_fare_rule(self, city_id: str, vehicle_type: str) -> FareRule:
        city_id = (city_id or "GLOBAL").strip() or "GLOBAL"
        vehicle_type = (vehicle_type or "").strip().lower()
        if not vehicle_type:
            raise ValueError("vehicle_type is required")

        redis = get_redis()
        cache_key = self._cache_key(city_id, vehicle_type)
        cached = None
        try:
            cached = redis.get(cache_key)
        except Exception:
            cached = None

        if cached:
            try:
                data = json.loads(cached)
                return self._row_to_rule(data)
            except Exception:
                pass

        rule = self._load_rule_from_db(city_id, vehicle_type)
        if rule is None and city_id != "GLOBAL":
            rule = self._load_rule_from_db("GLOBAL", vehicle_type)

        if rule is None:
            raise ValueError(f"Fare rule not found for city_id={city_id} vehicle_type={vehicle_type}")

        try:
            redis.setex(cache_key, self._redis_ttl_seconds, json.dumps(rule.__dict__, default=str))
        except Exception:
            pass

        return rule

    def _load_rule_from_db(self, city_id: str, vehicle_type: str) -> Optional[FareRule]:
        provider = get_resource_provider()
        with provider.get_postgres_connection(self._service_name) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT
                        id, city_id, vehicle_type, category, pricing_model,
                        base_fare, per_km_rate, per_minute_rate, gst_percent,
                        min_shift_hours,
                        commission_type, commission_value, commission_cap,
                        bid_step_amount, min_bid_floor_percent,
                        is_active
                    FROM fare_rules
                    WHERE city_id = %s AND vehicle_type = %s AND is_active = TRUE
                    LIMIT 1
                    """,
                    (city_id, vehicle_type),
                )
                row = cur.fetchone()
                if not row:
                    return None
                columns = [desc[0] for desc in cur.description]
                return self._row_to_rule(dict(zip(columns, row)))

    def calculate_display_price(self, vehicle_type: str, dist_km: float, time_min: float, city_id: str = "GLOBAL") -> Dict[str, Any]:
        rule = self.get_fare_rule(city_id, vehicle_type)

        if rule.pricing_model == "DISTANCE_TIME":
            dist = self._decimal(dist_km)
            minutes = self._decimal(time_min)
            total = rule.base_fare + (dist * rule.per_km_rate) + (minutes * rule.per_minute_rate)
            display_amount = self._money(total)
            return {"display_amount": float(display_amount), "label": "Total Estimate", "unit": "FIXED"}

        if rule.pricing_model == "HOURLY":
            hourly_rate = rule.base_fare + (Decimal("60") * rule.per_minute_rate)
            display_amount = self._money(hourly_rate)
            min_shift_hours = rule.min_shift_hours or Decimal("1")
            min_duration = f"{self._strip_trailing_zeros(min_shift_hours)} hr"
            return {
                "display_amount": float(display_amount),
                "label": "Per Hour",
                "unit": "HOURLY",
                "min_duration": min_duration,
            }

        raise ValueError(f"Unknown pricing_model: {rule.pricing_model}")

    def calculate_breakdown(
        self,
        vehicle_type: str,
        dist_km: float,
        time_min: float,
        city_id: str = "GLOBAL",
        confirmed_time: bool = False,
        subscription: Optional[Dict[str, Any]] = None,
        is_night: bool = False,
        toll_amount: float = 0,
        cash_rounding: bool = False,
    ) -> Dict[str, Any]:
        rule = self.get_fare_rule(city_id, vehicle_type)
        dist = self._decimal(dist_km)
        minutes = self._decimal(time_min)
        toll = self._money(self._decimal(toll_amount))

        pre_tax = Decimal("0")
        hourly_rate = None
        billed_hours = None

        if rule.pricing_model == "DISTANCE_TIME":
            pre_tax = rule.base_fare + (dist * rule.per_km_rate) + (minutes * rule.per_minute_rate)

        elif rule.pricing_model == "HOURLY":
            hourly_rate = rule.base_fare + (Decimal("60") * rule.per_minute_rate)
            min_shift_hours = rule.min_shift_hours or Decimal("1")

            if confirmed_time:
                raw_hours = (minutes / Decimal("60")) if minutes > 0 else Decimal("0")
                billed_hours = raw_hours if raw_hours >= min_shift_hours else min_shift_hours
                pre_tax = hourly_rate * billed_hours
            else:
                pre_tax = Decimal("0")

        else:
            raise ValueError(f"Unknown pricing_model: {rule.pricing_model}")

        night_applied = False
        if is_night and pre_tax > 0 and self._night_multiplier and self._night_multiplier != Decimal("1"):
            pre_tax = self._money(pre_tax * self._night_multiplier)
            night_applied = True

        gst = self._money(pre_tax * (rule.gst_percent / Decimal("100")))
        fare_total = self._money(pre_tax + gst)

        commission_base = fare_total
        commission = self._calculate_commission(commission_base, rule.commission_type, rule.commission_value, rule.commission_cap)

        subscription_commission_discount_percent = Decimal("0")
        if subscription:
            try:
                subscription_commission_discount_percent = self._decimal(subscription.get("commission_discount_percent"))
            except Exception:
                subscription_commission_discount_percent = Decimal("0")

        if subscription_commission_discount_percent > 0 and commission > 0:
            commission = self._money(commission * (Decimal("1") - (subscription_commission_discount_percent / Decimal("100"))))

        total_before_rounding = fare_total + (toll if fare_total > 0 else Decimal("0"))

        cash_rounding_applied = False
        cash_rounding_adjustment = Decimal("0")
        total = self._money(total_before_rounding)

        if cash_rounding and self._cash_rounding_increment and self._cash_rounding_increment > 0 and total > 0:
            rounded = self._round_to_increment(total, self._cash_rounding_increment)
            cash_rounding_adjustment = self._money(rounded - total)
            total = rounded
            cash_rounding_applied = True

        payout_speed_value = None
        if subscription:
            payout_speed_value = subscription.get("payout_speed")

        return {
            "city_id": rule.city_id,
            "vehicle_type": rule.vehicle_type,
            "pricing_model": rule.pricing_model,
            "category": rule.category,
            "pre_tax_amount": float(self._money(pre_tax)),
            "gst_percent": float(rule.gst_percent),
            "gst_amount": float(gst),
            "total_amount": float(total),
            "toll_amount": float(toll),
            "night": {
                "is_night": bool(is_night),
                "multiplier": float(self._night_multiplier) if self._night_multiplier else 1.0,
                "applied": bool(night_applied),
            },
            "cash_rounding": {
                "requested": bool(cash_rounding),
                "increment": float(self._cash_rounding_increment) if self._cash_rounding_increment else 0.0,
                "applied": bool(cash_rounding_applied),
                "adjustment": float(cash_rounding_adjustment),
            },
            "reverse_tax": {
                "inclusive_total": float(self._money(fare_total)),
                "exclusive_amount": float(self._money(pre_tax)),
                "gst_amount": float(gst),
            },
            "hourly": {
                "hourly_rate": float(self._money(hourly_rate)) if hourly_rate is not None else None,
                "billed_hours": float(billed_hours) if billed_hours is not None else None,
                "confirmed_time": bool(confirmed_time),
            },
            "commission": {
                "type": rule.commission_type,
                "value": float(rule.commission_value),
                "cap": float(rule.commission_cap) if rule.commission_cap is not None else None,
                "amount": float(self._money(commission)),
                "discount_percent": float(subscription_commission_discount_percent),
            },
            "subscription": {
                "payout_speed": payout_speed_value,
            },
        }

    def _calculate_commission(self, total_amount: Decimal, ctype: str, cvalue: Decimal, cap: Optional[Decimal]) -> Decimal:
        ctype = (ctype or "PERCENT").upper()
        if ctype == "PERCENT":
            raw = total_amount * (cvalue / Decimal("100"))
        elif ctype == "FIXED":
            raw = cvalue
        else:
            raw = Decimal("0")

        if cap is not None:
            return raw if raw <= cap else cap
        return raw

    def _money(self, value: Decimal) -> Decimal:
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def _round_to_increment(self, value: Decimal, increment: Decimal) -> Decimal:
        if increment <= 0:
            return self._money(value)
        steps = (value / increment).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        return self._money(steps * increment)

    def _strip_trailing_zeros(self, value: Decimal) -> str:
        text = format(value.normalize(), "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
        return text
