from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional


class ActionType(str, Enum):
    break_chain = "break_chain"
    pause_chain = "pause_chain"
    update_eta = "update_eta"
    add_buffer_time = "add_buffer_time"
    reroute_driver = "reroute_driver"
    alert_ops = "alert_ops"
    notify_driver = "notify_driver"
    notify_rider_b = "notify_rider_b"
    cancel_rider_b = "cancel_rider_b"
    redispatch_rider_b = "redispatch_rider_b"
    repool_rider = "repool_rider"
    filter_mismatch = "filter_mismatch"
    cache_next_ride = "cache_next_ride"
    cache_data = "cache_data"
    force_logout_after_drop = "force_logout_after_drop"
    grant_priority_dispatch = "grant_priority_dispatch"
    apply_discount = "apply_discount"
    surge_share_bonus = "surge_share_bonus"
    ignore = "ignore"
    hard_stop = "hard_stop"
    flag_vehicle_offline = "flag_vehicle_offline"
    emergency_break = "emergency_break"
    emergency_protocol = "emergency_protocol"
    block_chain = "block_chain"
    auto_route = "auto_route"
    filter_chain = "filter_chain"
    sms_fallback = "sms_fallback"
    assume_ghost = "assume_ghost"
    re_weave = "re_weave"
    re_evaluate = "re_evaluate"
    keep_chain = "keep_chain"
    check_capacity = "check_capacity"
    check_profile = "check_profile"
    silent_unmatch = "silent_unmatch"
    update_nav = "update_nav"
    ping_check = "ping_check"
    check_tolerance = "check_tolerance"
    re_route = "re_route"
    trust_dead_reckoning = "trust_dead_reckoning"
    global_pause = "global_pause"
    evacuate = "evacuate"
    suggest_break = "suggest_break"
    sentinel_flag = "sentinel_flag"
    default_rate = "default_rate"
    log_error = "log_error"
    filter_permit = "filter_permit"
    fast_track = "fast_track"


class EdgeCase(str, Enum):
    Unknown = "Unknown"
    Rider_A_Change_Dest = "Rider_A_Change_Dest"
    Rider_A_Add_Stop = "Rider_A_Add_Stop"
    Rider_A_Late_Payment = "Rider_A_Late_Payment"
    Rider_A_Mess = "Rider_A_Mess"
    Rider_A_Lost_Item = "Rider_A_Lost_Item"
    Rider_A_Dispute = "Rider_A_Dispute"
    Rider_A_Overstay = "Rider_A_Overstay"
    Rider_A_Refusal = "Rider_A_Refusal"
    Rider_A_Ghost = "Rider_A_Ghost"
    Rider_A_Drunk = "Rider_A_Drunk"
    Fuel_Low_Warning = "Fuel_Low_Warning"
    EV_Charge_Critical = "EV_Charge_Critical"
    Bio_Break_Request = "Bio_Break_Request"
    Shift_End_Approaching = "Shift_End_Approaching"
    Vehicle_Breakdown = "Vehicle_Breakdown"
    Fatigue_Detected = "Fatigue_Detected"
    Tyre_Puncture = "Tyre_Puncture"
    Phone_Overheat = "Phone_Overheat"
    Data_Loss = "Data_Loss"
    Accident_Detected = "Accident_Detected"
    Rider_B_Cancel = "Rider_B_Cancel"
    Rider_B_Move = "Rider_B_Move"
    Rider_B_Surge = "Rider_B_Surge"
    Rider_B_Luggage = "Rider_B_Luggage"
    Rider_B_Pet = "Rider_B_Pet"
    Rider_B_Rating_Drop = "Rider_B_Rating_Drop"
    Rider_B_Payment_Fail = "Rider_B_Payment_Fail"
    Rider_B_Message = "Rider_B_Message"
    Rider_B_Dormant = "Rider_B_Dormant"
    Rider_B_Fraud = "Rider_B_Fraud"
    Traffic_Spike = "Traffic_Spike"
    Road_Closure = "Road_Closure"
    Weather_Onset = "Weather_Onset"
    GPS_Drift = "GPS_Drift"
    Toll_Gate = "Toll_Gate"
    Police_Check = "Police_Check"
    Zone_Block = "Zone_Block"
    Network_Blackspot = "Network_Blackspot"
    Strike_Protest = "Strike_Protest"
    VIP_Movement = "VIP_Movement"
    Profit_Inversion = "Profit_Inversion"
    Better_Offer = "Better_Offer"
    Chain_Fatigue = "Chain_Fatigue"
    Promo_Abuse = "Promo_Abuse"
    Commission_Error = "Commission_Error"
    Payout_Fail = "Payout_Fail"
    Tax_Boundary = "Tax_Boundary"
    Capacity_Mismatch = "Capacity_Mismatch"
    Surge_Mismatch = "Surge_Mismatch"
    UI_Glitch = "UI_Glitch"


@dataclass(frozen=True)
class ChainEvent:
    type: EdgeCase
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ChainState:
    chain_id: str
    driver_id: str
    rider_a_id: Optional[str] = None
    rider_b_id: Optional[str] = None
    chain_value_inr: float = 0.0
    rider_b_tolerance_min: Optional[float] = None
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GuardAction:
    type: ActionType
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GuardDecision:
    actions: List[GuardAction] = field(default_factory=list)


def _guard_action(action_type: ActionType, payload: Optional[Dict[str, Any]] = None) -> GuardAction:
    return GuardAction(type=action_type, payload=dict(payload or {}))


def _copy_actions(actions: List[GuardAction]) -> List[GuardAction]:
    return [GuardAction(type=a.type, payload=dict(a.payload or {})) for a in actions]


def _static_handler(actions: List[GuardAction]) -> Callable[[ChainState, ChainEvent], GuardDecision]:
    def _handler(state: ChainState, event: ChainEvent) -> GuardDecision:
        return GuardDecision(actions=_copy_actions(actions))

    return _handler


def _coerce_float(value: Any) -> Optional[float]:
    if value is None:
        return None
    try:
        return float(value)
    except Exception:
        return None


def _get_float(data: Dict[str, Any], *keys: str, default: float = 0.0) -> float:
    for key in keys:
        raw = data.get(key)
        parsed = _coerce_float(raw)
        if parsed is not None:
            return float(parsed)
    return float(default)


class ChainGuardian:
    def __init__(self) -> None:
        self._handlers: Dict[EdgeCase, Callable[[ChainState, ChainEvent], GuardDecision]] = {}
        self.register_handlers()

    def register(
        self,
        edge_case: EdgeCase,
        handler: Callable[[ChainState, ChainEvent], GuardDecision],
    ) -> None:
        self._handlers[edge_case] = handler

    def register_handlers(self) -> None:
        def _nested(data: Dict[str, Any], *path: str) -> Any:
            current: Any = data
            for key in path:
                if not isinstance(current, dict):
                    return None
                current = current.get(key)
            return current

        def _norm(value: Any) -> str:
            if value is None:
                return ""
            return str(value).strip().upper()

        def _split_tags(raw: Any) -> List[str]:
            if raw is None:
                return []
            if isinstance(raw, (list, tuple, set)):
                tags: List[str] = []
                for item in raw:
                    token = _norm(item)
                    if token:
                        tags.append(token)
                return tags
            if isinstance(raw, str):
                cleaned = raw.replace("|", ",").replace(";", ",")
                parts = [p.strip() for p in cleaned.split(",")]
                return [p.upper() for p in parts if p]
            token = _norm(raw)
            return [token] if token else []

        def rider_a_change_dest(state: ChainState, event: ChainEvent) -> GuardDecision:
            distance_km = _get_float(event.data, "distance_km", "dropoff_variance_km", "variance_km", default=0.0)
            if distance_km <= 0.0:
                distance_m = _get_float(event.data, "distance_m", "dropoff_variance_m", "variance_m", default=0.0)
                if distance_m > 0.0:
                    distance_km = float(distance_m) / 1000.0
            if distance_km > 1.0:
                return _decision(_act(ActionType.break_chain, reason="Destination Changed > 1km"))
            return GuardDecision()

        def rider_a_add_stop(state: ChainState, event: ChainEvent) -> GuardDecision:
            stop_duration_s = _get_float(event.data, "stop_duration", "stop_duration_s", "stop_duration_sec", default=0.0)
            if stop_duration_s <= 0.0:
                stop_duration_min = _get_float(event.data, "stop_duration_min", "stop_min", "stop_minutes", default=0.0)
                if stop_duration_min > 0.0:
                    stop_duration_s = float(stop_duration_min) * 60.0
            detour_m = _get_float(event.data, "detour_distance", "detour_distance_m", "detour_m", "detour_meters", default=0.0)
            if detour_m <= 0.0:
                detour_km = _get_float(event.data, "detour_distance_km", "detour_km", default=0.0)
                if detour_km > 0.0:
                    detour_m = float(detour_km) * 1000.0
            if stop_duration_s > 180.0 or detour_m > 500.0:
                return _decision(_act(ActionType.break_chain, reason="Stop Added/Detour"))
            return GuardDecision()

        def rider_a_late_payment(state: ChainState, event: ChainEvent) -> GuardDecision:
            payment_mode = _norm(event.data.get("payment_mode") or event.data.get("mode"))
            if payment_mode != "CASH":
                return GuardDecision()
            wait_time_s = _get_float(event.data, "wait_time", "wait_time_s", "wait_time_sec", "wait_time_seconds", default=0.0)
            if wait_time_s <= 0.0:
                wait_time_min = _get_float(event.data, "wait_min", "wait_minutes", default=0.0)
                if wait_time_min > 0.0:
                    wait_time_s = float(wait_time_min) * 60.0

            if wait_time_s > 300.0:
                return _decision(
                    _act(ActionType.notify_rider_b, delay="2 mins"),
                    _act(ActionType.break_chain, reason="Late Payment"),
                )

            if wait_time_s > 120.0:
                return _decision(_act(ActionType.notify_rider_b, delay="2 mins"))

            return GuardDecision()

        def rider_a_mess(state: ChainState, event: ChainEvent) -> GuardDecision:
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if report and report != "VEHICLE_SOILED" and not _as_bool(event.data.get("vehicle_soiled"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.hard_stop, reason="Vehicle Soiled", target="Rider_A"))

        def rider_a_lost_item(state: ChainState, event: ChainEvent) -> GuardDecision:
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if report and report != "FOUND_ITEM" and not _as_bool(event.data.get("found_item"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.pause_chain, reason="Return Trip Required"))

        def rider_a_dispute(state: ChainState, event: ChainEvent) -> GuardDecision:
            if not _as_bool(event.data.get("sos_signal") or event.data.get("sos"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.emergency_break, reason="Safety Trigger"))

        def rider_a_overstay(state: ChainState, event: ChainEvent) -> GuardDecision:
            dropoff_wait_s = _get_float(event.data, "dropoff_wait", "dropoff_wait_s", "dropoff_wait_sec", default=0.0)
            if dropoff_wait_s <= 0.0:
                dropoff_wait_min = _get_float(event.data, "dropoff_wait_min", "wait_min", "wait_minutes", default=0.0)
                if dropoff_wait_min > 0.0:
                    dropoff_wait_s = float(dropoff_wait_min) * 60.0

            if dropoff_wait_s > 600.0:
                return _decision(_act(ActionType.break_chain, reason="Overstay"))
            if dropoff_wait_s > 300.0:
                return _decision(_act(ActionType.update_eta, add_buffer=300))
            return GuardDecision()

        def rider_a_refusal(state: ChainState, event: ChainEvent) -> GuardDecision:
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if report and report != "REFUSAL_TO_EXIT" and not _as_bool(event.data.get("refusal_to_exit"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.emergency_break, reason="Passenger Refusal"))

        def rider_a_ghost(state: ChainState, event: ChainEvent) -> GuardDecision:
            pickup_status = _norm(event.data.get("pickup_status"))
            if pickup_status != "NO_SHOW" and not _as_bool(event.data.get("no_show"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.fast_track, reason="Rider A Ghost", target="Rider_B"))

        def rider_a_drunk(state: ChainState, event: ChainEvent) -> GuardDecision:
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if report and report != "UNSAFE_PASSENGER" and not _as_bool(event.data.get("unsafe_passenger"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.pause_chain, reason="Driver Safety Check"))

        def fuel_low_warning(state: ChainState, event: ChainEvent) -> GuardDecision:
            fuel_range_km = _as_float(_nested(event.data, "telemetry", "fuel_range"), default=0.0)
            if fuel_range_km <= 0.0:
                fuel_range_km = _get_float(event.data, "fuel_range", "fuel_range_km", default=0.0)
            if fuel_range_km < 20.0:
                return _decision(_act(ActionType.block_chain, reason="Refuel Needed"))
            return GuardDecision()

        def ev_charge_critical(state: ChainState, event: ChainEvent) -> GuardDecision:
            battery_level = _as_float(_nested(event.data, "telemetry", "battery_level"), default=0.0)
            if battery_level <= 0.0:
                battery_level = _get_float(event.data, "battery_level", "battery_pct", "battery_percent", default=0.0)
            if battery_level > 1.0:
                battery_level = float(battery_level) / 100.0
            if battery_level < 0.15:
                return _decision(_act(ActionType.auto_route, reason="Critical Battery", target="Nearest_Charger"))
            return GuardDecision()

        def bio_break_request(state: ChainState, event: ChainEvent) -> GuardDecision:
            driver_status = _norm(event.data.get("driver_status") or _nested(event.data, "driver", "status"))
            if driver_status != "PAUSED":
                return GuardDecision()
            return _decision(_act(ActionType.break_chain, reason="Driver Break Request"))

        def shift_end_approaching(state: ChainState, event: ChainEvent) -> GuardDecision:
            driver_mode = _norm(event.data.get("driver_mode") or _nested(event.data, "driver", "mode"))
            if driver_mode != "HEAD_HOME":
                return GuardDecision()
            return _decision(_act(ActionType.filter_chain, reason="Home Vector Only"))

        def vehicle_breakdown(state: ChainState, event: ChainEvent) -> GuardDecision:
            obd_fault_code = event.data.get("obd_fault_code") or _nested(event.data, "telemetry", "obd_fault_code")
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if not obd_fault_code and report != "BREAKDOWN" and not _as_bool(event.data.get("breakdown"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.emergency_break, reason="Vehicle Failure"))

        def fatigue_detected(state: ChainState, event: ChainEvent) -> GuardDecision:
            drive_time_hours = _get_float(event.data, "drive_time", "drive_time_hours", default=0.0)
            if drive_time_hours <= 0.0:
                drive_time_s = _get_float(event.data, "drive_time_s", "drive_time_sec", "drive_time_seconds", default=0.0)
                if drive_time_s > 0.0:
                    drive_time_hours = float(drive_time_s) / 3600.0
            fatigue_score = _as_float(_nested(event.data, "telemetry", "fatigue_score"), default=0.0)
            if fatigue_score <= 0.0:
                fatigue_score = _get_float(event.data, "fatigue_score", default=0.0)
            if drive_time_hours > 10.0 or fatigue_score > 0.8:
                return _decision(_act(ActionType.force_logout_after_drop, reason="Fatigue Protocol"))
            return GuardDecision()

        def tyre_puncture(state: ChainState, event: ChainEvent) -> GuardDecision:
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if report and report != "FLAT_TYRE" and not _as_bool(event.data.get("flat_tyre"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.break_chain, reason="Maintenance Required"))

        def phone_overheat(state: ChainState, event: ChainEvent) -> GuardDecision:
            thermal_state = _norm(_nested(event.data, "device", "thermal_state") or event.data.get("thermal_state"))
            if thermal_state != "CRITICAL":
                return GuardDecision()
            return _decision(_act(ActionType.sms_fallback, reason="Device Overheat"))

        def data_loss(state: ChainState, event: ChainEvent) -> GuardDecision:
            last_heartbeat_age_s = _get_float(event.data, "last_heartbeat_age", "last_heartbeat_age_s", default=0.0)
            if last_heartbeat_age_s <= 0.0:
                last_heartbeat_age_s = _get_float(event.data, "heartbeat_gap_s", "no_heartbeat_s", "gap_s", default=0.0)
            if last_heartbeat_age_s > 120.0:
                return _decision(_act(ActionType.assume_ghost, reason="Connection Lost"))
            return GuardDecision()

        def accident_detected(state: ChainState, event: ChainEvent) -> GuardDecision:
            g_force = _as_float(_nested(event.data, "telemetry", "g_force"), default=0.0)
            if g_force <= 0.0:
                g_force = _get_float(event.data, "g_force", default=0.0)
            if g_force > 4.0:
                return _decision(_act(ActionType.emergency_protocol, reason="Crash Detected"))
            return GuardDecision()

        def rider_b_cancel(state: ChainState, event: ChainEvent) -> GuardDecision:
            event_type = _norm(_nested(event.data, "event", "type") or event.data.get("event_type") or event.data.get("type"))
            if event_type != "CANCEL" and not _as_bool(event.data.get("cancelled"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.re_weave, reason="Next Rider Cancelled"))

        def rider_b_move(state: ChainState, event: ChainEvent) -> GuardDecision:
            distance_km = _get_float(event.data, "distance_km", "pickup_variance_km", "variance_km", default=0.0)
            if distance_km <= 0.0:
                distance_m = _get_float(event.data, "distance_m", "pickup_variance_m", "variance_m", default=0.0)
                if distance_m > 0.0:
                    distance_km = float(distance_m) / 1000.0
            if distance_km > 0.5:
                return _decision(_act(ActionType.re_evaluate, reason="Pickup Changed"))
            return GuardDecision()

        def rider_b_surge(state: ChainState, event: ChainEvent) -> GuardDecision:
            current_surge = _get_float(event.data, "current_surge", "surge_current", default=0.0)
            locked_surge = _get_float(event.data, "locked_surge", "surge_locked", default=0.0)
            if current_surge > locked_surge:
                return _decision(_act(ActionType.keep_chain, reason="Honor Lock", windfall_bonus=True))
            return GuardDecision()

        def rider_b_luggage(state: ChainState, event: ChainEvent) -> GuardDecision:
            tags = _split_tags(event.data.get("tags") or _nested(event.data, "rider_b", "tags"))
            trunk_space = _norm(_nested(event.data, "vehicle", "trunk_space") or event.data.get("trunk_space"))
            if "LUGGAGE" in tags and trunk_space == "NONE":
                return _decision(_act(ActionType.break_chain, reason="Capacity Mismatch"))
            return GuardDecision()

        def rider_b_pet(state: ChainState, event: ChainEvent) -> GuardDecision:
            tags = _split_tags(event.data.get("tags") or _nested(event.data, "rider_b", "tags"))
            allow_pets = _as_bool(_nested(event.data, "driver", "preferences", "allow_pets"), default=True)
            if _nested(event.data, "driver", "preferences", "allow_pets") is None:
                allow_pets = _as_bool(event.data.get("allow_pets"), default=allow_pets)
            if "PET" in tags and allow_pets is False:
                return _decision(_act(ActionType.break_chain, reason="Policy Mismatch"))
            return GuardDecision()

        def rider_b_rating_drop(state: ChainState, event: ChainEvent) -> GuardDecision:
            rider_rating = _get_float(event.data, "rider_rating", "rating", default=5.0)
            if rider_rating < 3.0:
                return _decision(_act(ActionType.silent_unmatch, reason="Risk Threshold"))
            return GuardDecision()

        def rider_b_payment_fail(state: ChainState, event: ChainEvent) -> GuardDecision:
            pre_auth_status = _norm(event.data.get("pre_auth_status") or event.data.get("preauth_status"))
            if pre_auth_status != "FAILED" and not _as_bool(event.data.get("pre_auth_failed"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.cancel_rider_b, reason="Payment Declined"))

        def rider_b_message(state: ChainState, event: ChainEvent) -> GuardDecision:
            message_received = event.data.get("message") is not None or _as_bool(event.data.get("message_received"), default=True)
            if not message_received:
                return GuardDecision()
            return _decision(_act(ActionType.update_nav, message_context="Update"))

        def rider_b_dormant(state: ChainState, event: ChainEvent) -> GuardDecision:
            app_state = _norm(event.data.get("app_state"))
            background_s = _get_float(event.data, "background_duration_s", "background_s", "background_seconds", default=0.0)
            if app_state == "BACKGROUND" and background_s > 900.0:
                return _decision(_act(ActionType.ping_check, reason="Rider Inactive"))
            return GuardDecision()

        def rider_b_fraud(state: ChainState, event: ChainEvent) -> GuardDecision:
            if not _as_bool(event.data.get("sentinel_flag"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.block_chain, reason="Security Risk"))

        def traffic_spike(state: ChainState, event: ChainEvent) -> GuardDecision:
            eta_delta_s = _get_float(event.data, "eta_delta", "eta_delta_s", "eta_delta_sec", default=0.0)
            if eta_delta_s <= 0.0:
                eta_delta_min = _get_float(event.data, "eta_delta_min", "eta_increase_min", "delta_eta_min", default=0.0)
                if eta_delta_min > 0.0:
                    eta_delta_s = float(eta_delta_min) * 60.0
            if eta_delta_s > 600.0:
                return _decision(_act(ActionType.check_tolerance, reason="Traffic Delay"))
            return GuardDecision()

        def road_closure(state: ChainState, event: ChainEvent) -> GuardDecision:
            route_blocked = _as_bool(event.data.get("route_blocked") or event.data.get("blocked") or event.data.get("route_is_blocked"), default=False)
            if not route_blocked:
                return GuardDecision()
            detour_km = _get_float(event.data, "detour_km", "detour_distance_km", default=0.0)
            if detour_km <= 0.0:
                detour_m = _get_float(event.data, "detour_m", "detour_distance_m", "detour_meters", default=0.0)
                if detour_m > 0.0:
                    detour_km = float(detour_m) / 1000.0
            if detour_km > 3.0:
                return _decision(_act(ActionType.break_chain, reason="Closure"))
            return _decision(_act(ActionType.re_route, reason="Closure"))

        def weather_onset(state: ChainState, event: ChainEvent) -> GuardDecision:
            weather = _norm(event.data.get("weather"))
            if weather != "HEAVY_RAIN":
                return GuardDecision()
            return _decision(_act(ActionType.add_buffer_time, buffer_seconds=300))

        def gps_drift(state: ChainState, event: ChainEvent) -> GuardDecision:
            gps_accuracy_m = _get_float(event.data, "gps_accuracy", "gps_accuracy_m", "accuracy_m", default=0.0)
            if gps_accuracy_m > 50.0:
                return _decision(_act(ActionType.trust_dead_reckoning, reason="Signal Loss"))
            return GuardDecision()

        def toll_gate(state: ChainState, event: ChainEvent) -> GuardDecision:
            near_toll = _as_bool(event.data.get("near_toll_plaza") or event.data.get("is_near_toll") or event.data.get("toll_plaza"), default=False)
            speed = _get_float(event.data, "speed", "speed_kmh", default=999.0)
            if near_toll and speed < 5.0:
                return _decision(_act(ActionType.update_eta, reason="Toll Queue"))
            return GuardDecision()

        def police_check(state: ChainState, event: ChainEvent) -> GuardDecision:
            report = _norm(event.data.get("report") or event.data.get("driver_report") or event.data.get("incident"))
            if report and report != "POLICE" and not _as_bool(event.data.get("police"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.pause_chain, reason="Authority Check", pause_duration=600))

        def zone_block(state: ChainState, event: ChainEvent) -> GuardDecision:
            dropoff = _norm(event.data.get("dropoff") or event.data.get("dropoff_type") or _nested(event.data, "dropoff", "type"))
            if dropoff != "GATED_COMMUNITY" and not _as_bool(event.data.get("gated_community"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.add_buffer_time, buffer_seconds=300))

        def network_blackspot(state: ChainState, event: ChainEvent) -> GuardDecision:
            network_quality = _norm(event.data.get("network_quality") or _nested(event.data, "network", "quality"))
            if network_quality != "POOR":
                return GuardDecision()
            return _decision(_act(ActionType.cache_data, reason="Offline Mode Prep"))

        def strike_protest(state: ChainState, event: ChainEvent) -> GuardDecision:
            zone_alert = _norm(event.data.get("zone_alert") or event.data.get("alert") or _nested(event.data, "zone", "alert"))
            if zone_alert != "CIVIL_UNREST" and not _as_bool(event.data.get("civil_unrest"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.evacuate, reason="Safety Zone B"))

        def vip_movement(state: ChainState, event: ChainEvent) -> GuardDecision:
            zone_alert = _norm(event.data.get("zone_alert") or event.data.get("alert") or _nested(event.data, "zone", "alert"))
            if zone_alert != "ROAD_BLOCK_VIP" and not _as_bool(event.data.get("road_block_vip"), default=False):
                return GuardDecision()
            return _decision(_act(ActionType.global_pause, reason="Traffic Hold"))

        def profit_inversion(state: ChainState, event: ChainEvent) -> GuardDecision:
            operating_cost = _get_float(event.data, "operating_cost", default=0.0)
            locked_revenue = _get_float(event.data, "locked_revenue", "locked_revenue_inr", default=0.0)
            if operating_cost > locked_revenue:
                return _decision(_act(ActionType.ignore, reason="Sunk Cost"))
            return GuardDecision()

        def better_offer(state: ChainState, event: ChainEvent) -> GuardDecision:
            chain_value_inr = float(state.chain_value_inr)
            new_offer_value = _get_float(
                event.data,
                "new_offer_value",
                "new_offer_value_inr",
                "new_opportunity_value_inr",
                "new_value_inr",
                "opportunity_value_inr",
                default=0.0,
            )
            if float(new_offer_value) > float(chain_value_inr) * 3.0:
                return self.evaluate_golden_snitch(
                    chain_value_inr=float(chain_value_inr),
                    new_opportunity_value_inr=float(new_offer_value),
                )
            return GuardDecision()

        def chain_fatigue(state: ChainState, event: ChainEvent) -> GuardDecision:
            consecutive_chains = int(_get_float(event.data, "consecutive_chains", "chains", default=0.0))
            if consecutive_chains >= 4:
                return _decision(_act(ActionType.suggest_break, reason="Driver Welfare"))
            return GuardDecision()

        def promo_abuse(state: ChainState, event: ChainEvent) -> GuardDecision:
            rider_a_id = str(event.data.get("rider_a_id") or state.rider_a_id or "").strip()
            rider_b_id = str(event.data.get("rider_b_id") or state.rider_b_id or "").strip()
            if rider_a_id and rider_b_id and rider_a_id == rider_b_id:
                return _decision(_act(ActionType.sentinel_flag, reason="Gaming detected"))
            return GuardDecision()

        def commission_error(state: ChainState, event: ChainEvent) -> GuardDecision:
            ledger_status = _norm(event.data.get("ledger_status"))
            if ledger_status != "ERROR":
                return GuardDecision()
            return _decision(_act(ActionType.default_rate, reason="Fail Safe"))

        def payout_fail(state: ChainState, event: ChainEvent) -> GuardDecision:
            wallet_status = _norm(event.data.get("wallet_status"))
            if wallet_status != "FROZEN":
                return GuardDecision()
            return _decision(_act(ActionType.log_error, reason="Wallet Lock - Ops Review"))

        def tax_boundary(state: ChainState, event: ChainEvent) -> GuardDecision:
            crosses_border = _as_bool(event.data.get("state_border") or event.data.get("crosses_state_border"), default=False)
            permit = _norm(event.data.get("permit"))
            if crosses_border and permit == "CITY_ONLY":
                return _decision(_act(ActionType.filter_permit, reason="Regulatory Boundary"))
            return GuardDecision()

        def capacity_mismatch(state: ChainState, event: ChainEvent) -> GuardDecision:
            pax_a = _get_float(event.data, "pax_count_a", "pax_a", default=0.0)
            pax_b = _get_float(event.data, "pax_count_b", "pax_b", default=0.0)
            capacity = _get_float(event.data, "vehicle_capacity", "capacity", default=0.0)
            if capacity > 0.0 and (pax_a + pax_b) > capacity:
                return _decision(_act(ActionType.ignore, reason="Driver Discretion"))
            return GuardDecision()

        def surge_mismatch(state: ChainState, event: ChainEvent) -> GuardDecision:
            market_rate = _get_float(event.data, "market_rate", "market_surge", default=0.0)
            locked_rate = _get_float(event.data, "locked_rate", "locked_surge", default=0.0)
            if locked_rate > 0.0 and market_rate > (locked_rate * 1.5):
                return _decision(_act(ActionType.surge_share_bonus, reason="Retention Bonus"))
            return GuardDecision()

        def ui_glitch(state: ChainState, event: ChainEvent) -> GuardDecision:
            ack_received = _as_bool(event.data.get("ack_received"), default=True)
            if ack_received is False:
                return _decision(_act(ActionType.sms_fallback, reason="Client Sync Fail"))
            return GuardDecision()

        self.register(EdgeCase.Rider_A_Change_Dest, rider_a_change_dest)
        self.register(EdgeCase.Rider_A_Add_Stop, rider_a_add_stop)
        self.register(EdgeCase.Rider_A_Late_Payment, rider_a_late_payment)
        self.register(EdgeCase.Rider_A_Mess, rider_a_mess)
        self.register(EdgeCase.Rider_A_Lost_Item, rider_a_lost_item)
        self.register(EdgeCase.Rider_A_Dispute, rider_a_dispute)
        self.register(EdgeCase.Rider_A_Overstay, rider_a_overstay)
        self.register(EdgeCase.Rider_A_Refusal, rider_a_refusal)
        self.register(EdgeCase.Rider_A_Ghost, rider_a_ghost)
        self.register(EdgeCase.Rider_A_Drunk, rider_a_drunk)

        self.register(EdgeCase.Fuel_Low_Warning, fuel_low_warning)
        self.register(EdgeCase.EV_Charge_Critical, ev_charge_critical)
        self.register(EdgeCase.Bio_Break_Request, bio_break_request)
        self.register(EdgeCase.Shift_End_Approaching, shift_end_approaching)
        self.register(EdgeCase.Vehicle_Breakdown, vehicle_breakdown)
        self.register(EdgeCase.Fatigue_Detected, fatigue_detected)
        self.register(EdgeCase.Tyre_Puncture, tyre_puncture)
        self.register(EdgeCase.Phone_Overheat, phone_overheat)
        self.register(EdgeCase.Data_Loss, data_loss)
        self.register(EdgeCase.Accident_Detected, accident_detected)

        self.register(EdgeCase.Rider_B_Cancel, rider_b_cancel)
        self.register(EdgeCase.Rider_B_Move, rider_b_move)
        self.register(EdgeCase.Rider_B_Surge, rider_b_surge)
        self.register(EdgeCase.Rider_B_Luggage, rider_b_luggage)
        self.register(EdgeCase.Rider_B_Pet, rider_b_pet)
        self.register(EdgeCase.Rider_B_Rating_Drop, rider_b_rating_drop)
        self.register(EdgeCase.Rider_B_Payment_Fail, rider_b_payment_fail)
        self.register(EdgeCase.Rider_B_Message, rider_b_message)
        self.register(EdgeCase.Rider_B_Dormant, rider_b_dormant)
        self.register(EdgeCase.Rider_B_Fraud, rider_b_fraud)

        self.register(EdgeCase.Traffic_Spike, traffic_spike)
        self.register(EdgeCase.Road_Closure, road_closure)
        self.register(EdgeCase.Weather_Onset, weather_onset)
        self.register(EdgeCase.GPS_Drift, gps_drift)
        self.register(EdgeCase.Toll_Gate, toll_gate)
        self.register(EdgeCase.Police_Check, police_check)
        self.register(EdgeCase.Zone_Block, zone_block)
        self.register(EdgeCase.Network_Blackspot, network_blackspot)
        self.register(EdgeCase.Strike_Protest, strike_protest)
        self.register(EdgeCase.VIP_Movement, vip_movement)

        self.register(EdgeCase.Profit_Inversion, profit_inversion)
        self.register(EdgeCase.Better_Offer, better_offer)
        self.register(EdgeCase.Chain_Fatigue, chain_fatigue)
        self.register(EdgeCase.Promo_Abuse, promo_abuse)
        self.register(EdgeCase.Commission_Error, commission_error)
        self.register(EdgeCase.Payout_Fail, payout_fail)
        self.register(EdgeCase.Tax_Boundary, tax_boundary)
        self.register(EdgeCase.Capacity_Mismatch, capacity_mismatch)
        self.register(EdgeCase.Surge_Mismatch, surge_mismatch)
        self.register(EdgeCase.UI_Glitch, ui_glitch)

    def evaluate(self, state: ChainState, event: ChainEvent) -> GuardDecision:
        handler = self._handlers.get(event.type)
        if handler is None:
            return GuardDecision()
        try:
            return handler(state, event)
        except Exception as exc:
            return GuardDecision(
                actions=[
                    GuardAction(
                        ActionType.log_error,
                        {"edge_case": event.type.value, "error": type(exc).__name__},
                    )
                ]
            )

    def evaluate_golden_snitch(
        self,
        *,
        chain_value_inr: float,
        new_opportunity_value_inr: float,
    ) -> GuardDecision:
        if float(new_opportunity_value_inr) > float(chain_value_inr) * 3.0:
            discount_pct = 0.10
            return GuardDecision(
                actions=[
                    GuardAction(ActionType.break_chain, {"reason": "golden_snitch"}),
                    GuardAction(
                        ActionType.notify_driver,
                        {"message": "✨ High Value Override! Re-routing you to Premium Ride."},
                    ),
                    GuardAction(
                        ActionType.grant_priority_dispatch,
                        {"target": "rider_b"},
                    ),
                    GuardAction(
                        ActionType.apply_discount,
                        {"target": "rider_b", "discount_pct": discount_pct},
                    ),
                ]
            )
        return GuardDecision()


def _register_handlers(guardian: ChainGuardian) -> ChainGuardian:
    def rider_a_change_dest(state: ChainState, event: ChainEvent) -> GuardDecision:
        variance_km = _get_float(event.data, "dropoff_variance_km", "variance_km", default=0.0)
        if variance_km <= 0.0:
            variance_m = _get_float(event.data, "dropoff_variance_m", "variance_m", default=0.0)
            if variance_m > 0.0:
                variance_km = variance_m / 1000.0
        if variance_km > 1.0:
            return GuardDecision(
                actions=[
                    _guard_action(
                        ActionType.break_chain,
                        {"reason": "rider_a_change_dest", "variance_km": round(float(variance_km), 3)},
                    )
                ]
            )
        return GuardDecision()

    def rider_a_add_stop(state: ChainState, event: ChainEvent) -> GuardDecision:
        stop_min = _get_float(event.data, "stop_min", "stop_minutes", default=0.0)
        if stop_min <= 0.0:
            stop_s = _get_float(event.data, "stop_duration_s", "stop_duration_sec", default=0.0)
            if stop_s > 0.0:
                stop_min = stop_s / 60.0
        detour_m = _get_float(event.data, "detour_m", "detour_meters", default=0.0)
        if stop_min > 3.0 or detour_m > 500.0:
            return GuardDecision(
                actions=[
                    _guard_action(
                        ActionType.break_chain,
                        {
                            "reason": "rider_a_add_stop",
                            "stop_min": round(float(stop_min), 2),
                            "detour_m": int(detour_m),
                        },
                    )
                ]
            )
        return GuardDecision()

    def rider_a_late_payment(state: ChainState, event: ChainEvent) -> GuardDecision:
        payment_mode = str(event.data.get("payment_mode") or event.data.get("mode") or "").strip().lower()
        cash_mode = bool(event.data.get("cash_mode")) or payment_mode == "cash"
        wait_min = _get_float(event.data, "wait_min", "wait_minutes", default=0.0)
        if not cash_mode:
            return GuardDecision()
        if wait_min > 5.0:
            return GuardDecision(
                actions=[
                    _guard_action(ActionType.notify_rider_b, {"reason": "rider_a_late_payment", "wait_min": wait_min}),
                    _guard_action(ActionType.break_chain, {"reason": "rider_a_late_payment", "wait_min": wait_min}),
                ]
            )
        if wait_min > 2.0:
            return GuardDecision(
                actions=[
                    _guard_action(ActionType.notify_rider_b, {"reason": "rider_a_late_payment", "wait_min": wait_min})
                ]
            )
        return GuardDecision()

    def rider_a_overstay(state: ChainState, event: ChainEvent) -> GuardDecision:
        wait_min = _get_float(event.data, "dropoff_wait_min", "wait_min", "wait_minutes", default=0.0)
        if wait_min > 10.0:
            return GuardDecision(actions=[_guard_action(ActionType.break_chain, {"reason": "rider_a_overstay", "wait_min": wait_min})])
        if wait_min > 5.0:
            return GuardDecision(
                actions=[
                    _guard_action(ActionType.update_eta, {"reason": "rider_a_overstay", "delay_min": round(float(wait_min), 2)})
                ]
            )
        return GuardDecision()

    def ev_charge_critical(state: ChainState, event: ChainEvent) -> GuardDecision:
        battery_pct = _get_float(event.data, "battery_pct", "battery_percent", default=100.0)
        if battery_pct < 15.0:
            return GuardDecision(
                actions=[
                    _guard_action(ActionType.auto_route, {"target": "charger", "battery_pct": round(float(battery_pct), 1)}),
                    _guard_action(ActionType.break_chain, {"reason": "ev_charge_critical", "battery_pct": round(float(battery_pct), 1)}),
                ]
            )
        return GuardDecision()

    def data_loss(state: ChainState, event: ChainEvent) -> GuardDecision:
        gap_s = _get_float(event.data, "heartbeat_gap_s", "no_heartbeat_s", "gap_s", default=0.0)
        if gap_s > 120.0:
            return GuardDecision(
                actions=[
                    _guard_action(ActionType.assume_ghost, {"reason": "data_loss", "gap_s": int(gap_s)}),
                    _guard_action(ActionType.redispatch_rider_b, {"reason": "data_loss"}),
                ]
            )
        return GuardDecision()

    def traffic_spike(state: ChainState, event: ChainEvent) -> GuardDecision:
        eta_increase_min = _get_float(event.data, "eta_increase_min", "delta_eta_min", "eta_delta_min", default=0.0)
        tolerance_min = state.rider_b_tolerance_min
        if tolerance_min is None:
            tolerance_min = _coerce_float(event.data.get("tolerance_min"))
        tolerance_value = float(tolerance_min) if tolerance_min is not None else None

        if eta_increase_min < 10.0:
            return GuardDecision()

        actions: List[GuardAction] = [
            _guard_action(
                ActionType.check_tolerance,
                {"eta_increase_min": round(float(eta_increase_min), 2), "tolerance_min": tolerance_value},
            )
        ]

        if tolerance_value is not None and eta_increase_min > tolerance_value:
            actions.append(
                _guard_action(
                    ActionType.break_chain,
                    {
                        "reason": "traffic_spike",
                        "eta_increase_min": round(float(eta_increase_min), 2),
                        "tolerance_min": tolerance_value,
                    },
                )
            )
        else:
            actions.append(
                _guard_action(
                    ActionType.update_eta,
                    {"reason": "traffic_spike", "delay_min": round(float(eta_increase_min), 2)},
                )
            )

        return GuardDecision(actions=actions)

    def road_closure(state: ChainState, event: ChainEvent) -> GuardDecision:
        detour_km = _get_float(event.data, "detour_km", default=0.0)
        if detour_km <= 0.0:
            detour_m = _get_float(event.data, "detour_m", "detour_meters", default=0.0)
            if detour_m > 0.0:
                detour_km = detour_m / 1000.0
        if detour_km > 3.0:
            return GuardDecision(actions=[_guard_action(ActionType.break_chain, {"reason": "road_closure", "detour_km": round(float(detour_km), 2)})])
        return GuardDecision(actions=[_guard_action(ActionType.reroute_driver, {"reason": "road_closure", "detour_km": round(float(detour_km), 2)})])

    def better_offer(state: ChainState, event: ChainEvent) -> GuardDecision:
        new_value_inr = _get_float(
            event.data,
            "new_opportunity_value_inr",
            "new_value_inr",
            "opportunity_value_inr",
            "whale_value_inr",
            default=0.0,
        )
        return guardian.evaluate_golden_snitch(chain_value_inr=float(state.chain_value_inr), new_opportunity_value_inr=float(new_value_inr))

    guardian.register(EdgeCase.Rider_A_Change_Dest, rider_a_change_dest)
    guardian.register(EdgeCase.Rider_A_Add_Stop, rider_a_add_stop)
    guardian.register(EdgeCase.Rider_A_Late_Payment, rider_a_late_payment)
    guardian.register(
        EdgeCase.Rider_A_Mess,
        _static_handler(
            [
                _guard_action(ActionType.hard_stop, {"reason": "rider_a_mess", "cancel_rider_b": True, "offline_driver": True}),
                _guard_action(ActionType.cancel_rider_b, {"reason": "rider_a_mess"}),
                _guard_action(ActionType.break_chain, {"reason": "rider_a_mess"}),
            ]
        ),
    )
    guardian.register(EdgeCase.Rider_A_Lost_Item, _static_handler([_guard_action(ActionType.pause_chain, {"reason": "rider_a_lost_item"})]))
    guardian.register(
        EdgeCase.Rider_A_Dispute,
        _static_handler(
            [
                _guard_action(ActionType.emergency_break, {"reason": "rider_a_dispute", "cancel_all": True}),
                _guard_action(ActionType.cancel_rider_b, {"reason": "rider_a_dispute"}),
                _guard_action(ActionType.break_chain, {"reason": "rider_a_dispute"}),
            ]
        ),
    )
    guardian.register(EdgeCase.Rider_A_Overstay, rider_a_overstay)
    guardian.register(
        EdgeCase.Rider_A_Refusal,
        _static_handler(
            [
                _guard_action(ActionType.emergency_break, {"reason": "rider_a_refusal", "cancel_all": True}),
                _guard_action(ActionType.alert_ops, {"reason": "rider_a_refusal"}),
                _guard_action(ActionType.cancel_rider_b, {"reason": "rider_a_refusal"}),
                _guard_action(ActionType.break_chain, {"reason": "rider_a_refusal"}),
            ]
        ),
    )
    guardian.register(EdgeCase.Rider_A_Ghost, _static_handler([_guard_action(ActionType.fast_track, {"reason": "rider_a_ghost", "target": "rider_b"})]))
    guardian.register(EdgeCase.Rider_A_Drunk, _static_handler([_guard_action(ActionType.pause_chain, {"reason": "rider_a_drunk"})]))

    guardian.register(EdgeCase.Fuel_Low_Warning, _static_handler([_guard_action(ActionType.block_chain, {"reason": "fuel_low_warning"})]))
    guardian.register(EdgeCase.EV_Charge_Critical, ev_charge_critical)
    guardian.register(EdgeCase.Bio_Break_Request, _static_handler([_guard_action(ActionType.break_chain, {"reason": "bio_break_request"})]))
    guardian.register(EdgeCase.Shift_End_Approaching, _static_handler([_guard_action(ActionType.filter_chain, {"reason": "shift_end_approaching", "mode": "home_vector_only"})]))
    guardian.register(
        EdgeCase.Vehicle_Breakdown,
        _static_handler(
            [
                _guard_action(ActionType.emergency_break, {"reason": "vehicle_breakdown"}),
                _guard_action(ActionType.redispatch_rider_b, {"reason": "vehicle_breakdown"}),
            ]
        ),
    )
    guardian.register(EdgeCase.Fatigue_Detected, _static_handler([_guard_action(ActionType.force_logout_after_drop, {"reason": "fatigue_detected"})]))
    guardian.register(EdgeCase.Tyre_Puncture, _static_handler([_guard_action(ActionType.break_chain, {"reason": "tyre_puncture"})]))
    guardian.register(EdgeCase.Phone_Overheat, _static_handler([_guard_action(ActionType.sms_fallback, {"reason": "phone_overheat"})]))
    guardian.register(EdgeCase.Data_Loss, data_loss)
    guardian.register(EdgeCase.Accident_Detected, _static_handler([_guard_action(ActionType.emergency_protocol, {"reason": "accident_detected"})]))

    guardian.register(EdgeCase.Rider_B_Cancel, _static_handler([_guard_action(ActionType.re_weave, {"reason": "rider_b_cancel", "find_next": "rider_c"})]))
    guardian.register(EdgeCase.Rider_B_Move, _static_handler([_guard_action(ActionType.re_evaluate, {"reason": "rider_b_move", "check": "profit"})]))
    guardian.register(EdgeCase.Rider_B_Surge, _static_handler([_guard_action(ActionType.keep_chain, {"reason": "rider_b_surge", "windfall_bonus": True})]))
    guardian.register(EdgeCase.Rider_B_Luggage, _static_handler([_guard_action(ActionType.check_capacity, {"reason": "rider_b_luggage", "break_if": "hatchback_or_cng"})]))
    guardian.register(EdgeCase.Rider_B_Pet, _static_handler([_guard_action(ActionType.check_profile, {"reason": "rider_b_pet", "break_if": "allergy"})]))
    guardian.register(EdgeCase.Rider_B_Rating_Drop, _static_handler([_guard_action(ActionType.silent_unmatch, {"reason": "rider_b_rating_drop"})]))
    guardian.register(EdgeCase.Rider_B_Payment_Fail, _static_handler([_guard_action(ActionType.cancel_rider_b, {"reason": "rider_b_payment_fail"})]))
    guardian.register(EdgeCase.Rider_B_Message, _static_handler([_guard_action(ActionType.update_nav, {"reason": "rider_b_message"})]))
    guardian.register(EdgeCase.Rider_B_Dormant, _static_handler([_guard_action(ActionType.ping_check, {"reason": "rider_b_dormant"})]))
    guardian.register(
        EdgeCase.Rider_B_Fraud,
        _static_handler(
            [
                _guard_action(ActionType.block_chain, {"reason": "rider_b_fraud"}),
                _guard_action(ActionType.sentinel_flag, {"reason": "rider_b_fraud"}),
            ]
        ),
    )

    guardian.register(EdgeCase.Traffic_Spike, traffic_spike)
    guardian.register(EdgeCase.Road_Closure, road_closure)
    guardian.register(EdgeCase.Weather_Onset, _static_handler([_guard_action(ActionType.add_buffer_time, {"reason": "weather_onset", "buffer_min": 5})]))
    guardian.register(EdgeCase.GPS_Drift, _static_handler([_guard_action(ActionType.trust_dead_reckoning, {"reason": "gps_drift"})]))
    guardian.register(EdgeCase.Toll_Gate, _static_handler([_guard_action(ActionType.update_eta, {"reason": "toll_gate"})]))
    guardian.register(
        EdgeCase.Police_Check,
        _static_handler(
            [
                _guard_action(ActionType.pause_chain, {"reason": "police_check"}),
                _guard_action(ActionType.add_buffer_time, {"reason": "police_check", "buffer_min": 10}),
            ]
        ),
    )
    guardian.register(EdgeCase.Zone_Block, _static_handler([_guard_action(ActionType.add_buffer_time, {"reason": "zone_block", "buffer_min": 5})]))
    guardian.register(EdgeCase.Network_Blackspot, _static_handler([_guard_action(ActionType.cache_next_ride, {"reason": "network_blackspot", "target": "rider_b"})]))
    guardian.register(
        EdgeCase.Strike_Protest,
        _static_handler(
            [
                _guard_action(ActionType.evacuate, {"reason": "strike_protest"}),
                _guard_action(ActionType.cancel_rider_b, {"reason": "strike_protest"}),
            ]
        ),
    )
    guardian.register(EdgeCase.VIP_Movement, _static_handler([_guard_action(ActionType.global_pause, {"reason": "vip_movement"})]))

    guardian.register(EdgeCase.Profit_Inversion, _static_handler([_guard_action(ActionType.ignore, {"reason": "profit_inversion"})]))
    guardian.register(EdgeCase.Better_Offer, better_offer)
    guardian.register(EdgeCase.Chain_Fatigue, _static_handler([_guard_action(ActionType.suggest_break, {"reason": "chain_fatigue"})]))
    guardian.register(EdgeCase.Promo_Abuse, _static_handler([_guard_action(ActionType.sentinel_flag, {"reason": "promo_abuse"})]))
    guardian.register(EdgeCase.Commission_Error, _static_handler([_guard_action(ActionType.default_rate, {"reason": "commission_error"})]))
    guardian.register(EdgeCase.Payout_Fail, _static_handler([_guard_action(ActionType.log_error, {"reason": "payout_fail"})]))
    guardian.register(EdgeCase.Tax_Boundary, _static_handler([_guard_action(ActionType.filter_permit, {"reason": "tax_boundary"})]))
    guardian.register(EdgeCase.Capacity_Mismatch, _static_handler([_guard_action(ActionType.ignore, {"reason": "capacity_mismatch"})]))
    guardian.register(EdgeCase.Surge_Mismatch, _static_handler([_guard_action(ActionType.surge_share_bonus, {"reason": "surge_mismatch"})]))
    guardian.register(EdgeCase.UI_Glitch, _static_handler([_guard_action(ActionType.sms_fallback, {"reason": "ui_glitch"})]))

    return guardian


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except Exception:
        return default


def _as_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    if isinstance(value, str):
        v = value.strip().lower()
        if v in {"true", "1", "yes", "y", "t"}:
            return True
        if v in {"false", "0", "no", "n", "f"}:
            return False
    return default


def _act(action_type: ActionType, **payload: Any) -> GuardAction:
    return GuardAction(type=action_type, payload=payload)


def _decision(*actions: GuardAction) -> GuardDecision:
    return GuardDecision(actions=list(actions))


def _handle_rider_a_change_dest(state: ChainState, event: ChainEvent) -> GuardDecision:
    variance_km = _as_float(event.data.get("dropoff_variance_km"), default=0.0)
    if variance_km <= 0.0:
        variance_m = _as_float(event.data.get("dropoff_variance_m"), default=0.0)
        if variance_m > 0.0:
            variance_km = variance_m / 1000.0

    if variance_km > 1.0:
        return _decision(
            _act(
                ActionType.break_chain,
                reason="rider_a_change_dest",
                dropoff_variance_km=variance_km,
            )
        )
    return GuardDecision()


def _handle_rider_a_add_stop(state: ChainState, event: ChainEvent) -> GuardDecision:
    stop_min = _as_float(event.data.get("stop_duration_min"), default=0.0)
    detour_m = _as_float(event.data.get("detour_m"), default=0.0)
    if stop_min > 3.0 or detour_m > 500.0:
        return _decision(
            _act(
                ActionType.break_chain,
                reason="rider_a_add_stop",
                stop_duration_min=stop_min,
                detour_m=detour_m,
            )
        )
    return GuardDecision()


def _handle_rider_a_late_payment(state: ChainState, event: ChainEvent) -> GuardDecision:
    waiting_min = _as_float(event.data.get("waiting_for_cash_min"), default=0.0)
    if waiting_min <= 0.0:
        waiting_sec = _as_float(event.data.get("waiting_for_cash_sec"), default=0.0)
        if waiting_sec > 0.0:
            waiting_min = waiting_sec / 60.0

    if waiting_min > 5.0:
        return _decision(
            _act(
                ActionType.break_chain,
                reason="rider_a_late_payment",
                waiting_for_cash_min=waiting_min,
            )
        )

    if waiting_min > 2.0:
        return _decision(
            _act(
                ActionType.notify_rider_b,
                message="Delay warning: driver is waiting for payment.",
                waiting_for_cash_min=waiting_min,
            )
        )

    return GuardDecision()


def _handle_rider_a_mess(state: ChainState, event: ChainEvent) -> GuardDecision:
    return _decision(
        _act(ActionType.hard_stop, reason="rider_a_mess"),
        _act(ActionType.cancel_rider_b, reason="rider_a_mess"),
        _act(ActionType.flag_vehicle_offline, reason="rider_a_mess"),
    )


def _handle_rider_a_lost_item(state: ChainState, event: ChainEvent) -> GuardDecision:
    return _decision(
        _act(ActionType.pause_chain, reason="rider_a_lost_item"),
        _act(ActionType.redispatch_rider_b, reason="rider_a_lost_item"),
    )


def _handle_rider_a_dispute(state: ChainState, event: ChainEvent) -> GuardDecision:
    return _decision(
        _act(ActionType.emergency_break, reason="rider_a_dispute"),
        _act(ActionType.cancel_rider_b, reason="rider_a_dispute"),
    )


def _handle_rider_a_overstay(state: ChainState, event: ChainEvent) -> GuardDecision:
    waiting_min = _as_float(event.data.get("waiting_at_dropoff_min"), default=0.0)
    if waiting_min <= 0.0:
        waiting_sec = _as_float(event.data.get("waiting_at_dropoff_sec"), default=0.0)
        if waiting_sec > 0.0:
            waiting_min = waiting_sec / 60.0

    if waiting_min > 10.0:
        return _decision(
            _act(
                ActionType.break_chain,
                reason="rider_a_overstay",
                waiting_at_dropoff_min=waiting_min,
            )
        )

    if waiting_min > 5.0:
        return _decision(
            _act(
                ActionType.update_eta,
                reason="rider_a_overstay",
                delay_min=waiting_min,
            )
        )

    return GuardDecision()


def _handle_rider_a_refusal(state: ChainState, event: ChainEvent) -> GuardDecision:
    return _decision(
        _act(ActionType.emergency_break, reason="rider_a_refusal"),
        _act(ActionType.cancel_rider_b, reason="rider_a_refusal"),
        _act(ActionType.alert_ops, reason="rider_a_refusal"),
    )


def _handle_rider_a_ghost(state: ChainState, event: ChainEvent) -> GuardDecision:
    return _decision(
        _act(ActionType.fast_track, reason="rider_a_ghost", target="rider_b"),
        _act(ActionType.reroute_driver, reason="rider_a_ghost", target="rider_b"),
    )


def _handle_rider_a_drunk(state: ChainState, event: ChainEvent) -> GuardDecision:
    return _decision(_act(ActionType.pause_chain, reason="rider_a_drunk"))
