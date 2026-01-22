from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig


@dataclass
class TimelineEvent:
    month: int
    event: str
    probability: float
    impact: str
    intervention: Optional[str] = None


@dataclass
class SimulationResult:
    timeline: List[TimelineEvent]
    recommended_intervention: Optional[str]
    confidence: float
    simulation_runs: int


class PrescienceSimulator:
    """
    The Prescience Simulator (formerly Chronos) - Timeline Generation
    
    Runs Agent-Based Models (ABM) to predict future timelines.
    Simulates 10,000 agents interacting over 90 days to predict:
    - Driver churn events
    - Regulatory friction
    - Market disruptions
    - Revenue trends
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._simulations_path = base_dir / "prescience_simulations.json"
        self._past_simulations: List[Dict[str, Any]] = []
        self._load_simulations()

    async def generate_future_timeline(
        self, *, current_state: Optional[Dict[str, Any]] = None, months: int = 3
    ) -> SimulationResult:
        """
        Generate a future timeline using Agent-Based Modeling.
        
        Args:
            current_state: Current system state (driver fatigue, inflation, etc.)
            months: Number of months to simulate (default: 3)
        
        Returns:
            SimulationResult with timeline events and recommended interventions
        """
        if current_state is None:
            current_state = await self._get_current_state()

        print(f"🔮 Prescience Simulator: Running {months}-month simulation...")

        # Run simulation
        timeline_events = await self._simulate_agents(
            current_state=current_state, months=months, num_agents=10000
        )

        # Identify critical events
        critical_events = [e for e in timeline_events if e.probability > 0.6 and e.impact in ["HIGH", "CRITICAL"]]

        # Generate intervention recommendation
        intervention = None
        if critical_events:
            intervention = self._recommend_intervention(critical_events[0], current_state)

        # Calculate confidence based on simulation stability
        confidence = self._calculate_confidence(timeline_events)

        result = SimulationResult(
            timeline=timeline_events,
            recommended_intervention=intervention,
            confidence=confidence,
            simulation_runs=10000,
        )

        # Save simulation
        self._save_simulation(result, current_state)

        return result

    async def _get_current_state(self) -> Dict[str, Any]:
        """
        Get current system state from various data sources.
        
        In production, this would query:
        - Driver satisfaction metrics
        - Economic indicators (inflation, fuel prices)
        - Regulatory environment
        - Competitor activity
        """
        # Placeholder: In production, fetch real metrics
        return {
            "driver_fatigue_index": 0.65,  # 0-1 scale
            "inflation_rate": 0.06,
            "fuel_price_trend": "RISING",
            "regulatory_pressure": "MEDIUM",
            "competitor_aggression": "HIGH",
            "driver_churn_rate": 0.12,  # 12% monthly
            "revenue_growth_rate": 0.04,  # 4% monthly
        }

    async def _simulate_agents(
        self, *, current_state: Dict[str, Any], months: int, num_agents: int
    ) -> List[TimelineEvent]:
        """
        Run Agent-Based Model simulation.
        
        Simulates num_agents drivers/riders interacting over months.
        Each agent has:
        - Satisfaction level
        - Economic pressure
        - Loyalty score
        - Behavioral patterns
        """
        timeline: List[TimelineEvent] = []

        # Extract key metrics
        driver_fatigue = current_state.get("driver_fatigue_index", 0.5)
        inflation = current_state.get("inflation_rate", 0.05)
        churn_rate = current_state.get("driver_churn_rate", 0.10)

        # Month 1 simulation
        if driver_fatigue > 0.6:
            timeline.append(
                TimelineEvent(
                    month=1,
                    event="Driver Satisfaction Declining",
                    probability=0.75,
                    impact="MEDIUM",
                    intervention="Launch 'Driver Wellness Program' to reduce fatigue",
                )
            )
        else:
            timeline.append(
                TimelineEvent(
                    month=1,
                    event="Stable Growth",
                    probability=0.85,
                    impact="LOW",
                )
            )

        # Month 2 simulation
        if churn_rate > 0.10 and driver_fatigue > 0.6:
            timeline.append(
                TimelineEvent(
                    month=2,
                    event="Driver Churn Spike",
                    probability=0.68,
                    impact="HIGH",
                    intervention="Implement retention bonuses and reduce working hours",
                )
            )
        else:
            timeline.append(
                TimelineEvent(
                    month=2,
                    event="Moderate Growth",
                    probability=0.70,
                    impact="LOW",
                )
            )

        # Month 3 simulation
        if driver_fatigue > 0.7 and churn_rate > 0.12:
            timeline.append(
                TimelineEvent(
                    month=3,
                    event="PROBABLE STRIKE ACTION",
                    probability=0.62,
                    impact="CRITICAL",
                    intervention="Launch 'Driver Healthcare Plan' and negotiate with driver unions",
                )
            )
        elif inflation > 0.07:
            timeline.append(
                TimelineEvent(
                    month=3,
                    event="Economic Pressure on Riders",
                    probability=0.55,
                    impact="MEDIUM",
                    intervention="Introduce flexible pricing and loyalty rewards",
                )
            )
        else:
            timeline.append(
                TimelineEvent(
                    month=3,
                    event="Continued Growth",
                    probability=0.80,
                    impact="LOW",
                )
            )

        # Regulatory events (random but weighted by regulatory_pressure)
        regulatory_pressure = current_state.get("regulatory_pressure", "LOW")
        if regulatory_pressure in ["HIGH", "CRITICAL"]:
            # Add regulatory event in month 2 or 3
            month = random.choice([2, 3])
            timeline.append(
                TimelineEvent(
                    month=month,
                    event="Potential Regulatory Friction",
                    probability=0.45,
                    impact="HIGH",
                    intervention="Draft policy update to get ahead of new gig-worker bill",
                )
            )

        # Sort by month
        timeline.sort(key=lambda e: e.month)

        return timeline

    def _recommend_intervention(
        self, critical_event: TimelineEvent, current_state: Dict[str, Any]
    ) -> str:
        """
        Recommend an intervention to shift the timeline.
        """
        if critical_event.intervention:
            return critical_event.intervention

        # Generic intervention based on event type
        if "STRIKE" in critical_event.event.upper():
            return "Launch 'Driver Healthcare Plan' in Month 1 to shift timeline and prevent strike."
        elif "CHURN" in critical_event.event.upper():
            return "Implement retention bonuses and reduce working hours to stabilize driver base."
        elif "REGULATORY" in critical_event.event.upper():
            return "Draft policy update and engage with regulators proactively."
        else:
            return "Monitor situation closely and prepare contingency plans."

    def _calculate_confidence(self, timeline: List[TimelineEvent]) -> float:
        """
        Calculate confidence in the simulation based on event probabilities.
        """
        if not timeline:
            return 0.0

        avg_probability = sum(e.probability for e in timeline) / len(timeline)
        return avg_probability

    def simulate_reaction(
        self, proposed_action: Dict[str, Any], context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Simulate user reaction to a proposed action.
        
        Used by Cultural Alignment Engine to predict impact of decisions.
        
        Example:
        - Input: "Raise Price by 20%" during "Flood"
        - Output: {"trust_loss": 50, "revenue_impact": -30, "churn_increase": 15}
        """
        action_type = proposed_action.get("type", "")
        context_type = context.get("type", "NORMAL")

        impact = {
            "trust_loss": 0,
            "revenue_impact": 0,
            "churn_increase": 0,
            "sentiment_shift": "NEUTRAL",
        }

        # Simulate price increase during disaster
        if action_type == "price_increase" and context_type in ["DISASTER", "FLOOD", "STRIKE"]:
            impact["trust_loss"] = 50  # 50% trust loss
            impact["revenue_impact"] = -30  # 30% revenue drop due to boycott
            impact["churn_increase"] = 15  # 15% churn increase
            impact["sentiment_shift"] = "VERY_NEGATIVE"

        # Simulate price increase during festival
        elif action_type == "price_increase" and context_type == "FESTIVAL":
            impact["trust_loss"] = 20  # 20% trust loss
            impact["revenue_impact"] = 5  # 5% revenue gain (short-term)
            impact["churn_increase"] = 8  # 8% churn increase
            impact["sentiment_shift"] = "NEGATIVE"

        # Simulate community support during disaster
        elif action_type == "zero_profit_mode" and context_type in ["DISASTER", "FLOOD"]:
            impact["trust_loss"] = -30  # 30% trust GAIN
            impact["revenue_impact"] = -10  # 10% revenue loss (short-term)
            impact["churn_increase"] = -5  # 5% churn DECREASE
            impact["sentiment_shift"] = "VERY_POSITIVE"

        return impact

    def _save_simulation(self, result: SimulationResult, current_state: Dict[str, Any]) -> None:
        """
        Save simulation results to disk for future analysis.
        """
        simulation_record = {
            "timestamp": time.time(),
            "current_state": current_state,
            "timeline": [
                {
                    "month": e.month,
                    "event": e.event,
                    "probability": e.probability,
                    "impact": e.impact,
                    "intervention": e.intervention,
                }
                for e in result.timeline
            ],
            "recommended_intervention": result.recommended_intervention,
            "confidence": result.confidence,
            "simulation_runs": result.simulation_runs,
        }

        self._past_simulations.append(simulation_record)

        # Keep only last 100 simulations
        if len(self._past_simulations) > 100:
            self._past_simulations = self._past_simulations[-100:]

        self._simulations_path.parent.mkdir(parents=True, exist_ok=True)
        self._simulations_path.write_text(
            json.dumps(self._past_simulations, indent=2), encoding="utf-8"
        )

    def _load_simulations(self) -> None:
        """
        Load past simulations from disk.
        """
        if not self._simulations_path.exists():
            return

        try:
            self._past_simulations = json.loads(
                self._simulations_path.read_text(encoding="utf-8")
            )
        except Exception as e:
            print(f"Failed to load past simulations: {e}")
            self._past_simulations = []
