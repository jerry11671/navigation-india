from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.brain.netra import CompetitorProfile, Netra
from app.core.config import AppConfig


@dataclass
class StrategicRecommendation:
    competitor_name: str
    strategy: str
    reasoning: str
    estimated_impact: str
    risk_level: str
    actions: List[str]
    created_at: float


class Chanakya:
    """
    The Game Theorist - Strategic Response to Competition
    
    Analyzes new competitors and recommends strategies:
    1. The Hug - Propose inter-operability pact (share fleets)
    2. The Crush - Sniper discounts in competitor's active geofences
    3. The Ignore - Let them self-destruct if rating < 3.0
    4. The Cooperate - Don't fight government-backed services
    
    Philosophy: Ruthless Logic with Moral Duty (Dharma)
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._recommendations_path = base_dir / "strategic_recommendations.json"
        self._netra = Netra(config=config)
        self._recommendations: List[StrategicRecommendation] = []
        self._load_recommendations()

    def analyze_new_competitor(self, *, competitor: CompetitorProfile) -> StrategicRecommendation:
        """
        Analyze a new competitor and generate strategic recommendation.
        
        Decision Tree:
        1. If rating < 3.0 → IGNORE (self-destructing)
        2. If government-backed → COOPERATE (don't fight the State)
        3. If high-quality (rating >= 4.0) → HUG (propose partnership)
        4. If burning cash (low prices) → CRUSH (sniper discounts)
        """
        strategy = "ANALYZE"
        reasoning = ""
        actions: List[str] = []
        estimated_impact = "UNKNOWN"
        risk_level = "MEDIUM"

        # Rule 1: Ignore self-destructing competitors
        if competitor.rating < 3.0:
            strategy = "IGNORE"
            reasoning = f"{competitor.name} has poor rating ({competitor.rating}). Users will churn naturally. No action needed."
            estimated_impact = "NEGLIGIBLE"
            risk_level = "LOW"
            actions = ["Monitor rating trends", "Track user sentiment"]

        # Rule 2: Cooperate with government-backed services
        elif self._is_government_backed(competitor):
            strategy = "COOPERATE"
            reasoning = f"{competitor.name} appears to be government-backed. Fighting the State is futile and damages reputation."
            estimated_impact = "NEUTRAL"
            risk_level = "LOW"
            actions = [
                "Propose inter-operability agreement",
                "Offer to share fleet during peak hours",
                "Highlight Navigate's superior technology",
            ]

        # Rule 3: Hug high-quality competitors
        elif competitor.rating >= 4.0 and competitor.rank and competitor.rank <= 10:
            strategy = "HUG"
            reasoning = f"{competitor.name} is high-quality (rating {competitor.rating}, rank #{competitor.rank}). Partnership could expand market."
            estimated_impact = "POSITIVE"
            risk_level = "MEDIUM"
            actions = [
                "Attempt to query their API for inter-operability",
                "Propose fleet-sharing agreement",
                "Explore acquisition if valuation is reasonable",
            ]

        # Rule 4: Crush cash-burning competitors
        elif self._is_burning_cash(competitor):
            strategy = "CRUSH"
            reasoning = f"{competitor.name} is burning cash with unsustainable pricing. Targeted discounts will accelerate their collapse."
            estimated_impact = "HIGH"
            risk_level = "HIGH"
            actions = [
                "Identify competitor's active geofences",
                "Deploy 'Sniper Discounts' only in those zones",
                "Highlight Navigate's reliability in marketing",
                "Monitor competitor's burn rate",
            ]

        # Rule 5: Quality moat strategy
        else:
            strategy = "QUALITY_MOAT"
            reasoning = f"{competitor.name} is a standard competitor. Focus on reliability and service quality to differentiate."
            estimated_impact = "MEDIUM"
            risk_level = "LOW"
            actions = [
                "Launch 'Reliability Guarantee' campaign",
                "Highlight Navigate's safety features",
                "Improve driver training and ratings",
                "Monitor competitor's feature releases",
            ]

        recommendation = StrategicRecommendation(
            competitor_name=competitor.name,
            strategy=strategy,
            reasoning=reasoning,
            estimated_impact=estimated_impact,
            risk_level=risk_level,
            actions=actions,
            created_at=time.time(),
        )

        self._recommendations.append(recommendation)
        self._save_recommendations()

        return recommendation

    def recommend_pricing_strategy(
        self, *, city: str, competitor_surge: float, our_surge: float
    ) -> Dict[str, Any]:
        """
        Recommend pricing strategy based on competitor behavior.
        
        Example:
        - Competitor (Uber) surging 3x due to IPL match
        - Recommendation: Keep our price at 1.5x to capture 40% of churned users
        """
        if competitor_surge > our_surge * 1.5:
            # Competitor is price-gouging, we can capture market share
            recommended_surge = min(competitor_surge * 0.7, our_surge * 1.2)
            return {
                "recommended_surge": recommended_surge,
                "strategy": "CAPTURE_CHURN",
                "reasoning": f"Competitor surging {competitor_surge}x. We can capture churned users at {recommended_surge}x.",
                "estimated_market_share_gain": "30-40%",
            }

        elif competitor_surge < our_surge * 0.8:
            # Competitor is undercutting us
            recommended_surge = max(competitor_surge * 1.1, 1.0)
            return {
                "recommended_surge": recommended_surge,
                "strategy": "MATCH_AND_DIFFERENTIATE",
                "reasoning": f"Competitor undercutting at {competitor_surge}x. Match price but highlight reliability.",
                "estimated_market_share_gain": "10-20%",
            }

        else:
            # Prices are competitive
            return {
                "recommended_surge": our_surge,
                "strategy": "MAINTAIN",
                "reasoning": "Prices are competitive. Focus on service quality.",
                "estimated_market_share_gain": "0-5%",
            }

    def detect_predatory_pricing(self, *, competitor: CompetitorProfile) -> bool:
        """
        Detect if a competitor is engaging in predatory pricing (burning cash to kill competition).
        
        Signals:
        - Prices consistently below cost
        - Massive marketing spend
        - VC-backed with recent funding
        """
        # Placeholder: In production, this would analyze pricing data, funding rounds, etc.
        # For now, we'll use heuristics based on rating and rank
        
        if competitor.rating >= 3.5 and competitor.rank and competitor.rank <= 15:
            # High-quality service at low rank suggests aggressive pricing
            return True
        
        return False

    def _is_government_backed(self, competitor: CompetitorProfile) -> bool:
        """
        Detect if a competitor is government-backed.
        
        Signals:
        - Name contains "Yatri", "Sathi", "Seva", "Namma"
        - App ID contains government domain
        """
        govt_keywords = ["yatri", "sathi", "seva", "namma", "govt", "government"]
        name_lower = competitor.name.lower()
        
        for keyword in govt_keywords:
            if keyword in name_lower:
                return True
        
        if competitor.app_id and "gov" in competitor.app_id.lower():
            return True
        
        return False

    def _is_burning_cash(self, competitor: CompetitorProfile) -> bool:
        """
        Detect if a competitor is burning cash with unsustainable pricing.
        
        Signals:
        - High growth rate
        - Low prices (would need pricing API integration)
        - Recent VC funding (would need Crunchbase integration)
        """
        # Placeholder: In production, integrate with pricing APIs and funding databases
        if competitor.growth_rate == "HIGH":
            return True
        
        return False

    def get_recommendations(self, *, limit: int = 10) -> List[StrategicRecommendation]:
        """
        Get recent strategic recommendations.
        """
        return self._recommendations[-limit:]

    def _load_recommendations(self) -> None:
        """
        Load strategic recommendations from disk.
        """
        if not self._recommendations_path.exists():
            return

        try:
            data = json.loads(self._recommendations_path.read_text(encoding="utf-8"))
            self._recommendations = [
                StrategicRecommendation(
                    competitor_name=r["competitor_name"],
                    strategy=r["strategy"],
                    reasoning=r["reasoning"],
                    estimated_impact=r["estimated_impact"],
                    risk_level=r["risk_level"],
                    actions=r["actions"],
                    created_at=r["created_at"],
                )
                for r in data
            ]
        except Exception as e:
            print(f"Failed to load strategic recommendations: {e}")

    def _save_recommendations(self) -> None:
        """
        Save strategic recommendations to disk.
        """
        data = [
            {
                "competitor_name": r.competitor_name,
                "strategy": r.strategy,
                "reasoning": r.reasoning,
                "estimated_impact": r.estimated_impact,
                "risk_level": r.risk_level,
                "actions": r.actions,
                "created_at": r.created_at,
            }
            for r in self._recommendations
        ]

        self._recommendations_path.parent.mkdir(parents=True, exist_ok=True)
        self._recommendations_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
