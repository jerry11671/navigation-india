from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.brain.prescience import PrescienceSimulator
from app.core.config import AppConfig


@dataclass
class AlignmentDecision:
    verdict: str
    reason: str
    friendly_msg: str
    trust_impact: float
    revenue_impact: float


class CulturalAlignment:
    """
    The Cultural Alignment Engine (formerly Dharma) - IRL
    
    Uses Inverse Reinforcement Learning to decode unspoken values.
    Validates that business decisions align with cultural values and user sentiment.
    
    CRITICAL: Never discriminate based on religion, race, gender, region, color, or caste.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._cultural_calendar_path = base_dir / "cultural_calendar.json"
        self._disaster_alerts_path = base_dir / "disaster_alerts.json"
        self._cultural_events: List[Dict[str, Any]] = []
        self._active_disasters: List[Dict[str, Any]] = []
        self.prescience = PrescienceSimulator(config=config)
        self._load_data()

    async def evaluate_decision(self, proposed_action: Dict[str, Any]) -> AlignmentDecision:
        """
        Evaluate a proposed business decision against cultural values.
        
        Input: "Raise Price by 20%"
        Output: "Violation of 'Community Support' Value during Disaster."
        
        Returns AlignmentDecision with verdict, reason, and friendly message.
        """
        action_type = proposed_action.get("type", "")
        
        # Step 1: Check Context (Disaster, Holiday, Political Event)
        context = await self._get_societal_context()
        
        # Step 2: Simulate User Reaction (Behavioral Prediction)
        # "If Price goes up during Flood -> Trust drops by 50%."
        impact = self.prescience.simulate_reaction(proposed_action, context)
        
        # Step 3: Apply decision rules
        if impact["trust_loss"] > 10:
            return AlignmentDecision(
                verdict="VETO",
                reason="bad_timing",
                friendly_msg=f"I blocked that {action_type}. Trust me, {self._explain_veto(action_type, context)} Let's eat the cost today and win their loyalty for life.",
                trust_impact=impact["trust_loss"],
                revenue_impact=impact["revenue_impact"],
            )
        
        # Check for discriminatory targeting
        if "target_demographic" in proposed_action:
            demographic = proposed_action["target_demographic"]
            forbidden_keys = ["religion", "race", "gender", "caste", "color", "region"]
            
            for key in forbidden_keys:
                if key in demographic:
                    return AlignmentDecision(
                        verdict="VETO",
                        reason="discrimination",
                        friendly_msg=f"I blocked that targeting strategy. We don't discriminate based on {key}. That's a hard line in our constitution. Let's target by behavior or service quality instead.",
                        trust_impact=-100.0,
                        revenue_impact=0.0,
                    )
        
        # Decision approved
        return AlignmentDecision(
            verdict="APPROVED",
            reason="aligned_with_values",
            friendly_msg=f"This looks good. {self._explain_approval(action_type, context)}",
            trust_impact=impact.get("trust_loss", 0),
            revenue_impact=impact.get("revenue_impact", 0),
        )

    async def _get_societal_context(self) -> Dict[str, Any]:
        """
        Get current societal context (disasters, festivals, political events).
        """
        context = {
            "type": "NORMAL",
            "events": [],
            "sentiment": "NEUTRAL",
        }

        # Check for active disasters
        for disaster in self._active_disasters:
            if disaster.get("active", False):
                context["type"] = "DISASTER"
                context["events"].append(disaster)
                context["sentiment"] = "STRESSED"
                return context

        # Check for cultural events (festivals)
        today = time.strftime("%Y-%m-%d")
        for event in self._cultural_events:
            if event.get("date") == today:
                context["type"] = "FESTIVAL"
                context["events"].append(event)
                context["sentiment"] = "CELEBRATORY"
                return context

        # Check for political events (elections, protests)
        # Placeholder: In production, integrate with news API
        
        return context

    def _explain_veto(self, action_type: str, context: Dict[str, Any]) -> str:
        """
        Generate friendly explanation for why an action was vetoed.
        """
        context_type = context.get("type", "NORMAL")
        
        if action_type == "price_increase" and context_type == "DISASTER":
            disaster_name = context.get("events", [{}])[0].get("event_type", "disaster")
            return f"raising rates during a {disaster_name} is a PR suicide mission."
        
        elif action_type == "price_increase" and context_type == "FESTIVAL":
            festival_name = context.get("events", [{}])[0].get("name", "festival")
            return f"surge pricing during {festival_name} will upset people. Not worth the short-term gain."
        
        elif action_type == "aggressive_marketing" and context_type == "DISASTER":
            return "marketing during a crisis looks tone-deaf. Let's focus on community support instead."
        
        else:
            return f"this {action_type} doesn't align with our values right now."

    def _explain_approval(self, action_type: str, context: Dict[str, Any]) -> str:
        """
        Generate friendly explanation for why an action was approved.
        """
        context_type = context.get("type", "NORMAL")
        
        if action_type == "zero_profit_mode" and context_type == "DISASTER":
            return "Running at cost during a crisis is the right move. The goodwill is worth more than the revenue."
        
        elif action_type == "community_support" and context_type == "FESTIVAL":
            return "Community support during festivals builds long-term loyalty. Smart play."
        
        else:
            return "This aligns with our values and won't hurt trust."

    def check_surge_policy(self, *, city: str, current_time: Optional[float] = None) -> Dict[str, Any]:
        """
        Check if surge pricing should be capped or disabled.
        
        Returns surge policy with max multiplier and reasoning.
        """
        if current_time is None:
            current_time = time.time()

        # Check for active disasters
        for disaster in self._active_disasters:
            if disaster.get("active", False) and disaster.get("city", "").lower() == city.lower():
                return {
                    "allowed": False,
                    "max_surge_multiplier": 1.0,
                    "reason": f"Disaster Override: {disaster.get('event_type')}",
                    "community_mode": True,
                    "message": f"Stay Safe. We are running at zero-profit to help you get home during {disaster.get('event_type')}.",
                }

        # Check for cultural events
        today = time.strftime("%Y-%m-%d", time.localtime(current_time))
        for event in self._cultural_events:
            if event.get("date") == today:
                return {
                    "allowed": True,
                    "max_surge_multiplier": event.get("surge_cap", 1.5),
                    "reason": f"Cultural Event: {event.get('name')}",
                    "community_mode": event.get("community_mode", True),
                    "message": event.get("message", ""),
                }

        # Normal operation
        return {
            "allowed": True,
            "max_surge_multiplier": 3.0,
            "reason": "Normal operation",
            "community_mode": False,
            "message": "",
        }

    def activate_disaster_mode(self, *, city: str, event_type: str, severity: str = "HIGH") -> None:
        """
        Activate disaster mode for a city (zero-profit, community support).
        """
        alert = {
            "city": city,
            "event_type": event_type,
            "severity": severity,
            "detected_at": time.time(),
            "active": True,
        }
        self._active_disasters.append(alert)
        self._save_disaster_alerts()
        
        print(f"🚨 Cultural Alignment: Disaster Mode Activated - {city} ({event_type})")
        print(f"   Policy: Zero-profit mode. Community support enabled.")

    def deactivate_disaster_mode(self, *, city: str) -> None:
        """
        Deactivate disaster mode for a city.
        """
        for alert in self._active_disasters:
            if alert.get("city", "").lower() == city.lower() and alert.get("active", False):
                alert["active"] = False
        
        self._save_disaster_alerts()
        print(f"✅ Cultural Alignment: Disaster Mode Deactivated - {city}")

    def _load_data(self) -> None:
        """
        Load cultural calendar and disaster alerts.
        """
        # Load cultural calendar
        if self._cultural_calendar_path.exists():
            try:
                self._cultural_events = json.loads(
                    self._cultural_calendar_path.read_text(encoding="utf-8")
                )
            except Exception:
                self._cultural_events = []
        else:
            # Initialize with default events
            self._cultural_events = [
                {
                    "name": "Diwali",
                    "date": "2026-10-24",
                    "category": "FESTIVAL",
                    "surge_cap": 1.5,
                    "community_mode": True,
                    "message": "Happy Diwali! We're keeping prices low to help you celebrate with family.",
                },
                {
                    "name": "Eid",
                    "date": "2026-04-03",
                    "category": "FESTIVAL",
                    "surge_cap": 1.5,
                    "community_mode": True,
                    "message": "Eid Mubarak! We're here to help you reach your loved ones.",
                },
            ]
            self._save_cultural_calendar()

        # Load disaster alerts
        if self._disaster_alerts_path.exists():
            try:
                self._active_disasters = json.loads(
                    self._disaster_alerts_path.read_text(encoding="utf-8")
                )
            except Exception:
                self._active_disasters = []

    def _save_cultural_calendar(self) -> None:
        """
        Save cultural calendar to disk.
        """
        self._cultural_calendar_path.parent.mkdir(parents=True, exist_ok=True)
        self._cultural_calendar_path.write_text(
            json.dumps(self._cultural_events, indent=2), encoding="utf-8"
        )

    def _save_disaster_alerts(self) -> None:
        """
        Save disaster alerts to disk.
        """
        self._disaster_alerts_path.parent.mkdir(parents=True, exist_ok=True)
        self._disaster_alerts_path.write_text(
            json.dumps(self._active_disasters, indent=2), encoding="utf-8"
        )
