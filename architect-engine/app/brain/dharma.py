from __future__ import annotations

import json
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import AppConfig


@dataclass
class CulturalEvent:
    name: str
    date: str
    category: str
    surge_cap: float
    community_mode: bool
    message: str


@dataclass
class DisasterAlert:
    city: str
    event_type: str
    severity: str
    detected_at: float
    active: bool


class Dharma:
    """
    The Cultural Guardian - Sentiment Firewall
    
    Blocks "Capitalist" decisions that violate Indian values:
    1. Calendar of Emotions - Cultural events (Diwali, Eid, Elections, etc.)
    2. Disaster Override - Zero-profit mode during floods, strikes, riots
    3. Tone Check - Indian politeness filter for notifications
    
    CRITICAL: Never discriminate based on religion, race, gender, region, color, or caste.
    All cultural sensitivity must respect diversity and avoid bias.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._cultural_calendar_path = base_dir / "cultural_calendar.json"
        self._disaster_alerts_path = base_dir / "disaster_alerts.json"
        self._cultural_events: List[CulturalEvent] = []
        self._active_disasters: List[DisasterAlert] = []
        self._load_cultural_calendar()
        self._load_disaster_alerts()

    def check_surge_policy(self, *, city: str, current_time: Optional[float] = None) -> Dict[str, Any]:
        """
        Check if surge pricing should be capped or disabled based on cultural events or disasters.
        
        Returns:
        {
            "allowed": bool,
            "max_surge_multiplier": float,
            "reason": str,
            "community_mode": bool,
            "message": str
        }
        """
        if current_time is None:
            current_time = time.time()

        # Check for active disasters
        for disaster in self._active_disasters:
            if disaster.active and disaster.city.lower() == city.lower():
                return {
                    "allowed": False,
                    "max_surge_multiplier": 1.0,
                    "reason": f"Disaster Override: {disaster.event_type}",
                    "community_mode": True,
                    "message": f"Stay Safe. We are running at zero-profit to help you get home during {disaster.event_type}.",
                }

        # Check for cultural events
        today = datetime.fromtimestamp(current_time).strftime("%Y-%m-%d")
        for event in self._cultural_events:
            if event.date == today:
                return {
                    "allowed": True,
                    "max_surge_multiplier": event.surge_cap,
                    "reason": f"Cultural Event: {event.name}",
                    "community_mode": event.community_mode,
                    "message": event.message,
                }

        # Normal operation
        return {
            "allowed": True,
            "max_surge_multiplier": 3.0,
            "reason": "Normal operation",
            "community_mode": False,
            "message": "",
        }

    def scan_for_disasters(self, *, cities: Optional[List[str]] = None) -> List[DisasterAlert]:
        """
        Scan news APIs for disaster keywords: Flood, Strike, Bandh, Riots.
        
        Note: This requires integration with News API (e.g., NewsAPI.org, Google News API).
        """
        if cities is None:
            cities = ["Mumbai", "Delhi", "Bangalore", "Chennai", "Kolkata", "Hyderabad"]

        detected: List[DisasterAlert] = []
        disaster_keywords = ["flood", "strike", "bandh", "riot", "cyclone", "earthquake"]

        try:
            print(f"🔍 Dharma: Scanning news for disasters in {cities}...")
            
            # Placeholder: In production, integrate with News API
            # Example:
            # for city in cities:
            #     response = httpx.get(f"https://newsapi.org/v2/everything?q={city}+disaster&apiKey=...")
            #     Parse response and detect keywords
            
            # Simulated detection (replace with real API)
            # If disaster detected, create alert and activate zero-profit mode
            
        except Exception as e:
            print(f"❌ Dharma: Disaster scan failed: {e}")

        return detected

    def activate_disaster_mode(self, *, city: str, event_type: str, severity: str = "HIGH") -> None:
        """
        Activate disaster mode for a city.
        Sets profit_margin = 0 and enables community support messaging.
        """
        alert = DisasterAlert(
            city=city,
            event_type=event_type,
            severity=severity,
            detected_at=time.time(),
            active=True,
        )
        self._active_disasters.append(alert)
        self._save_disaster_alerts()
        
        print(f"🚨 DHARMA ALERT: Disaster Mode Activated - {city} ({event_type})")
        print(f"   Policy: Zero-profit mode. Community support enabled.")

    def deactivate_disaster_mode(self, *, city: str) -> None:
        """
        Deactivate disaster mode for a city.
        """
        for alert in self._active_disasters:
            if alert.city.lower() == city.lower() and alert.active:
                alert.active = False
        
        self._save_disaster_alerts()
        print(f"✅ Dharma: Disaster Mode Deactivated - {city}")

    def apply_indian_politeness(self, *, message: str, context: str = "general") -> str:
        """
        Filter notifications through an "Indian Politeness" tone.
        
        Examples:
        - Bad: "Your driver is waiting. Hurry up."
        - Good: "Raju ji has arrived. Please take your time, but traffic is building up."
        
        Note: In production, this could use an LLM API for tone adjustment.
        """
        # Simple rule-based politeness (replace with LLM in production)
        polite_message = message
        
        # Add respectful suffix
        if "driver" in message.lower():
            polite_message = polite_message.replace("driver", "driver ji")
        
        # Soften urgency
        if "hurry" in message.lower():
            polite_message = polite_message.replace("Hurry up", "Please take your time, but traffic is building up")
        
        # Add cultural greetings
        if context == "greeting":
            polite_message = f"Namaste! {polite_message}"
        
        return polite_message

    def validate_decision(self, *, decision: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that a business decision does not violate Indian values or anti-discrimination principles.
        
        CRITICAL: Blocks decisions that discriminate based on:
        - Religion, Race, Gender, Region, Color, Caste
        
        Returns:
        {
            "approved": bool,
            "reason": str,
            "alternative": Optional[str]
        }
        """
        decision_type = decision.get("type", "")
        
        # Check for discriminatory targeting
        if "target_demographic" in decision:
            demographic = decision["target_demographic"]
            forbidden_keys = ["religion", "race", "gender", "caste", "color"]
            
            for key in forbidden_keys:
                if key in demographic:
                    return {
                        "approved": False,
                        "reason": f"CONSTITUTIONAL VIOLATION: Decision targets {key}. This violates anti-discrimination principles.",
                        "alternative": "Target by behavior, geography, or service quality instead.",
                    }

        # Check for surge pricing during sensitive events
        if decision_type == "surge_pricing":
            city = decision.get("city", "")
            surge_policy = self.check_surge_policy(city=city)
            
            if not surge_policy["allowed"]:
                return {
                    "approved": False,
                    "reason": surge_policy["reason"],
                    "alternative": surge_policy["message"],
                }
            
            if decision.get("multiplier", 1.0) > surge_policy["max_surge_multiplier"]:
                return {
                    "approved": False,
                    "reason": f"Surge cap exceeded: {surge_policy['reason']}",
                    "alternative": f"Maximum allowed surge: {surge_policy['max_surge_multiplier']}x",
                }

        return {
            "approved": True,
            "reason": "Decision aligns with Dharma principles",
            "alternative": None,
        }

    def _load_cultural_calendar(self) -> None:
        """
        Load cultural events calendar.
        """
        if not self._cultural_calendar_path.exists():
            # Initialize with default Indian cultural events
            self._cultural_events = [
                CulturalEvent(
                    name="Diwali",
                    date="2026-10-24",
                    category="FESTIVAL",
                    surge_cap=1.5,
                    community_mode=True,
                    message="Happy Diwali! We're keeping prices low to help you celebrate with family.",
                ),
                CulturalEvent(
                    name="Eid",
                    date="2026-04-03",
                    category="FESTIVAL",
                    surge_cap=1.5,
                    community_mode=True,
                    message="Eid Mubarak! We're here to help you reach your loved ones.",
                ),
                CulturalEvent(
                    name="Holi",
                    date="2026-03-14",
                    category="FESTIVAL",
                    surge_cap=1.5,
                    community_mode=True,
                    message="Happy Holi! Enjoy the festival of colors safely.",
                ),
                CulturalEvent(
                    name="Christmas",
                    date="2026-12-25",
                    category="FESTIVAL",
                    surge_cap=1.5,
                    community_mode=True,
                    message="Merry Christmas! We're keeping rides affordable for your celebrations.",
                ),
                CulturalEvent(
                    name="Ganesh Chaturthi",
                    date="2026-09-13",
                    category="FESTIVAL",
                    surge_cap=1.3,
                    community_mode=True,
                    message="Ganpati Bappa Morya! We're here to support your celebrations.",
                ),
            ]
            self._save_cultural_calendar()
            return

        try:
            data = json.loads(self._cultural_calendar_path.read_text(encoding="utf-8"))
            self._cultural_events = [
                CulturalEvent(
                    name=e["name"],
                    date=e["date"],
                    category=e["category"],
                    surge_cap=e["surge_cap"],
                    community_mode=e["community_mode"],
                    message=e["message"],
                )
                for e in data
            ]
        except Exception as e:
            print(f"Failed to load cultural calendar: {e}")

    def _save_cultural_calendar(self) -> None:
        """
        Save cultural events calendar.
        """
        data = [
            {
                "name": e.name,
                "date": e.date,
                "category": e.category,
                "surge_cap": e.surge_cap,
                "community_mode": e.community_mode,
                "message": e.message,
            }
            for e in self._cultural_events
        ]

        self._cultural_calendar_path.parent.mkdir(parents=True, exist_ok=True)
        self._cultural_calendar_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_disaster_alerts(self) -> None:
        """
        Load active disaster alerts.
        """
        if not self._disaster_alerts_path.exists():
            return

        try:
            data = json.loads(self._disaster_alerts_path.read_text(encoding="utf-8"))
            self._active_disasters = [
                DisasterAlert(
                    city=a["city"],
                    event_type=a["event_type"],
                    severity=a["severity"],
                    detected_at=a["detected_at"],
                    active=a["active"],
                )
                for a in data
            ]
        except Exception as e:
            print(f"Failed to load disaster alerts: {e}")

    def _save_disaster_alerts(self) -> None:
        """
        Save active disaster alerts.
        """
        data = [
            {
                "city": a.city,
                "event_type": a.event_type,
                "severity": a.severity,
                "detected_at": a.detected_at,
                "active": a.active,
            }
            for a in self._active_disasters
        ]

        self._disaster_alerts_path.parent.mkdir(parents=True, exist_ok=True)
        self._disaster_alerts_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
