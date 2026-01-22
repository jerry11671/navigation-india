from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.god_mode import AdminContext, require_admin4
from app.brain.incubator import Incubator
from app.brain.netra import Netra
from app.brain.dharma import Dharma
from app.brain.chanakya import Chanakya

router = APIRouter(prefix="/v1/bharat", tags=["bharat_protocol"])


class DisasterActivationRequest(BaseModel):
    city: str
    event_type: str
    severity: str = "HIGH"


@router.get("/market/analyze")
def analyze_market(ctx: AdminContext = Depends(require_admin4)) -> Dict[str, Any]:
    """
    Analyze market dynamics using Bharat Protocol (Netra + Dharma + Chanakya).
    
    Returns comprehensive market intelligence report including:
    - New competitors detected
    - Strategic recommendations
    - Cultural alerts
    """
    incubator = Incubator()
    report = incubator.analyze_market_dynamics()

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "report": report,
    }


@router.get("/netra/alerts")
def get_netra_alerts(
    limit: int = 10, ctx: AdminContext = Depends(require_admin4)
) -> Dict[str, Any]:
    """
    Get recent competitor alerts from Netra (The All-Seeing Eye).
    """
    netra = Netra()
    alerts = netra.get_alerts(limit=limit)

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "alerts": alerts,
    }


@router.get("/dharma/surge-policy/{city}")
def check_surge_policy(
    city: str, ctx: AdminContext = Depends(require_admin4)
) -> Dict[str, Any]:
    """
    Check surge pricing policy for a city based on cultural events and disasters.
    """
    dharma = Dharma()
    policy = dharma.check_surge_policy(city=city)

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "city": city,
        "policy": policy,
    }


@router.post("/dharma/disaster/activate")
def activate_disaster_mode(
    payload: DisasterActivationRequest, ctx: AdminContext = Depends(require_admin4)
) -> Dict[str, Any]:
    """
    Activate disaster mode for a city (zero-profit, community support).
    """
    dharma = Dharma()
    dharma.activate_disaster_mode(
        city=payload.city, event_type=payload.event_type, severity=payload.severity
    )

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "message": f"Disaster mode activated for {payload.city}",
        "event_type": payload.event_type,
        "policy": "Zero-profit mode enabled. Community support active.",
    }


@router.post("/dharma/disaster/deactivate/{city}")
def deactivate_disaster_mode(
    city: str, ctx: AdminContext = Depends(require_admin4)
) -> Dict[str, Any]:
    """
    Deactivate disaster mode for a city.
    """
    dharma = Dharma()
    dharma.deactivate_disaster_mode(city=city)

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "message": f"Disaster mode deactivated for {city}",
    }


@router.get("/chanakya/recommendations")
def get_strategic_recommendations(
    limit: int = 10, ctx: AdminContext = Depends(require_admin4)
) -> Dict[str, Any]:
    """
    Get recent strategic recommendations from Chanakya (The Game Theorist).
    """
    chanakya = Chanakya()
    recommendations = chanakya.get_recommendations(limit=limit)

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "recommendations": [
            {
                "competitor_name": r.competitor_name,
                "strategy": r.strategy,
                "reasoning": r.reasoning,
                "estimated_impact": r.estimated_impact,
                "risk_level": r.risk_level,
                "actions": r.actions,
                "created_at": r.created_at,
            }
            for r in recommendations
        ],
    }


@router.get("/dashboard")
def get_bharat_dashboard(ctx: AdminContext = Depends(require_admin4)) -> Dict[str, Any]:
    """
    Get comprehensive Bharat Protocol dashboard data.
    
    Returns:
    - The Radar (Netra): Recent competitor alerts
    - The Mood Ring (Dharma): Current cultural/disaster policies
    - The War Room (Chanakya): Strategic recommendations
    """
    netra = Netra()
    dharma = Dharma()
    chanakya = Chanakya()

    # Get recent alerts and recommendations
    netra_alerts = netra.get_alerts(limit=5)
    chanakya_recommendations = chanakya.get_recommendations(limit=5)

    # Check surge policies for major cities
    major_cities = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad"]
    surge_policies = {}
    for city in major_cities:
        surge_policies[city] = dharma.check_surge_policy(city=city)

    return {
        "ok": True,
        "admin_id": ctx.admin_id,
        "radar": {
            "title": "The Radar (Netra)",
            "alerts": netra_alerts,
            "status": f"{len(netra_alerts)} recent competitor alerts",
        },
        "mood_ring": {
            "title": "The Mood Ring (Dharma)",
            "surge_policies": surge_policies,
            "status": "Monitoring cultural events and disasters",
        },
        "war_room": {
            "title": "The War Room (Chanakya)",
            "recommendations": [
                {
                    "competitor_name": r.competitor_name,
                    "strategy": r.strategy,
                    "reasoning": r.reasoning,
                    "estimated_impact": r.estimated_impact,
                }
                for r in chanakya_recommendations
            ],
            "status": f"{len(chanakya_recommendations)} strategic recommendations",
        },
    }
