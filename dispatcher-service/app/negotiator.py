from __future__ import annotations

from dataclasses import dataclass

from .schemas import NegotiationResult, RideContext


@dataclass(frozen=True)
class NegotiationDebug:
    pressure: float
    dynamic_cap: float


def _clamp(value: float, *, low: float, high: float) -> float:
    return max(low, min(high, float(value)))


def _format_money(value: float) -> str:
    return f"${float(value):.2f}".replace(".00", "")


def negotiate(*, target: float, bid: float, is_premium: bool, context: RideContext) -> NegotiationResult:
    """Context-aware negotiation engine.

    Implements the "Market Pressure" algorithm specified by Project Atlas.
    """

    target_f = float(target)
    bid_f = float(bid)

    pressure = 0.5
    cues: list[str] = []

    if bool(context.is_raining):
        pressure += 0.2
        cues.append("🌧️ Rain detected")

    if bool(context.is_rush_hour):
        pressure += 0.2
        cues.append("🚦 Rush hour detected")

    if int(context.urgency_score) >= 8:
        pressure += 0.1
        cues.append("🚨 High urgency")

    if bool(is_premium):
        pressure -= 0.1
        cues.append("⭐ Premium rider")

    pressure = _clamp(pressure, low=0.0, high=1.0)

    dynamic_cap = target_f * (1.0 + (pressure * 0.8))

    debug = NegotiationDebug(pressure=pressure, dynamic_cap=dynamic_cap)

    cue_text = ". ".join(cues) + (". " if cues else "")
    base_reasoning = (
        f"{cue_text}Pressure={debug.pressure:.2f}. "
        f"Dynamic cap={_format_money(debug.dynamic_cap)} (max tolerated). "
        f"Target={_format_money(target_f)}. Bid={_format_money(bid_f)}."
    )

    if bid_f <= target_f:
        return NegotiationResult(
            status="ACCEPT",
            counter_amount=None,
            reasoning=f"{base_reasoning} Great deal found. Accepting.",
        )

    if bid_f <= dynamic_cap:
        if pressure > 0.7:
            counter = bid_f * 0.95
            strategy = "Weak hand (high pressure). Offering close to bid."
        elif pressure < 0.4:
            counter = target_f * 1.05
            strategy = "Strong hand (low pressure). Offering close to target."
        else:
            counter = (target_f + bid_f) / 2.0
            strategy = "Balanced market. Splitting the difference."

        return NegotiationResult(
            status="COUNTER",
            counter_amount=round(float(counter), 2),
            reasoning=(
                f"{base_reasoning} Within cap. {strategy} "
                f"Countering at {_format_money(counter)}."
            ),
        )

    return NegotiationResult(
        status="REJECT",
        counter_amount=None,
        reasoning=f"{base_reasoning} Market too hostile. Rejecting.",
    )
