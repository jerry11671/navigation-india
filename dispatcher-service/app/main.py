from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .schemas import DashboardBid, NegotiationResponse, RideContext
from .cortex import Cortex
from .neural_bus import NeuralBus
import asyncio
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.cortex = Cortex()
    app.state.bus = NeuralBus("dispatcher")
    print("Titanium Dispatcher: Online")
    yield
    try:
        await app.state.bus.close()
    except Exception:
        pass
    print("Titanium Dispatcher: Offline")

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "Titanium V13500: The Resilient Nervous System"}


@app.get("/system/health")
async def health():
    cortex: Cortex = app.state.cortex
    weather = await cortex.get_real_weather()
    bus_health = await app.state.bus.health_check()

    vitality = 100
    if not bus_health:
        vitality -= 20
    if weather["condition"] == "Sensor Offline":
        vitality -= 20
    return {
        "status": "healthy" if vitality > 50 else "degraded",
        "atlas_tile": {
            "status_color": "GREEN" if vitality == 100 else "ORANGE",
            "vitality_score": vitality,
            "headline": f"{weather['temp']}°C / {weather['condition'].upper()}",
            "subtext": "NEURAL BUS ACTIVE" if bus_health else "BUS SEVERED",
        },
    }


@app.post("/dispatch/bid", response_model=NegotiationResponse)
async def negotiate(bid: DashboardBid):
    try:
        asyncio.create_task(
            app.state.bus.publish(
                "market_events",
                {
                    "type": "BID_RECEIVED",
                    "driver_id": bid.driver_id,
                    "amount": bid.amount,
                    "context": bid.context.model_dump(),
                },
            )
        )
    except Exception:
        pass

    cortex: Cortex = app.state.cortex
    weather_task = cortex.get_real_weather()
    lotus_task = cortex.consult_lotus(bid.driver_id)

    weather, lotus_profile = await asyncio.gather(weather_task, lotus_task)
    tags = lotus_profile.get("tags", {})
    patience_mult = cortex.calculate_patience(bid.driver_id)

    pressure = 0.0
    trace = []

    if weather.get("storm"):
        pressure += 0.5
        trace.append("⛈️ SEVERE STORM (+50%)")
    elif weather.get("rain"):
        pressure += 0.2
        trace.append("🌧️ Rain (+20%)")
    else:
        trace.append("☀️ Clear")

    is_urgent = bid.context.urgency_score > 5
    if is_urgent:
        if "Rapid_Transit" in tags:
            pressure -= 0.15
            trace.append("🚀 SYNERGY: #RapidTransit matched with Urgency")
        elif "Snail_Pace" in tags:
            pressure += 0.25
            trace.append("⚠️ FRICTION: #SnailPace driver in Rush Hour")
        else:
            pressure += 0.1
            trace.append("🔥 High Urgency Demand")

    if "Hygiene_Hero" in tags:
        pressure += 0.05
        trace.append("✨ Cleanliness Premium")

    if patience_mult < 0.8:
        trace.append(f"📉 Retention Protocol: Discounting {int((1 - patience_mult) * 100)}%")

    base_cost = bid.target_price * 0.7
    dynamic_cap = bid.target_price * (1.0 + pressure) * patience_mult

    min_allowed = base_cost if patience_mult > 0.9 else base_cost * 0.9
    dynamic_cap = max(dynamic_cap, min_allowed)

    status = "REJECT"
    final_reason = ""

    if bid.amount <= bid.target_price:
        status = "ACCEPT"
        final_reason = "✅ Instant Approval."
    elif bid.amount <= dynamic_cap:
        status = "COUNTER"
        final_reason = f"⚖️ Market Equilibrium: ${dynamic_cap:.2f}."
    else:
        status = "REJECT"
        final_reason = f"❌ Bid ${bid.amount} exceeds valuation ${dynamic_cap:.2f}."

    cortex.record_interaction(bid.driver_id, status)

    return {"status": status, "reasoning": " | ".join(trace) + " || " + final_reason}
