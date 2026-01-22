from fastapi import FastAPI
from pydantic import BaseModel
import random

app = FastAPI()


class RouteRequest(BaseModel):
    origin: str
    destination: str


@app.get("/")
def root():
    return {"service": "Titanium Maps", "status": "ONLINE"}


@app.get("/system/health")
def health():
    return {
        "status": "healthy",
        "atlas_tile": {
            "status_color": "GREEN",
            "vitality_score": 100,
            "headline": "GPS LOCKED",
            "subtext": "Global Routing Active",
        },
    }


@app.post("/navigate/estimate")
def estimate_route(route: RouteRequest):
    # Simulation Logic for India Market
    # Random traffic factor
    traffic = random.choice(["LIGHT", "MODERATE", "HEAVY", "GRIDLOCK"])
    base_time = random.randint(15, 60)

    multiplier = 1.0
    if traffic == "HEAVY":
        multiplier = 1.5
    if traffic == "GRIDLOCK":
        multiplier = 2.5
    return {
        "origin": route.origin,
        "destination": route.destination,
        "distance_km": random.randint(5, 25),
        "eta_minutes": int(base_time * multiplier),
        "traffic_condition": traffic,
    }
