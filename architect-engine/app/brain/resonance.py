from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig


@dataclass
class ResonanceScore:
    overall_score: float
    cultural_alignment: float
    user_trust: float
    operational_efficiency: float
    timestamp: float
    components: Dict[str, float]
    strategic_state: str
    margin_adjustment: float
    reasoning: str


class ResonanceMetric:
    """
    The Resonance Metric (formerly Satya) - Measures Integration
    
    Quantifies how "integrated" and "aligned" the system is with:
    - Cultural values
    - User sentiment
    - Operational goals
    - Ethical principles
    
    Score range: 0.0 (dissonance) to 1.0 (perfect resonance)
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._history_path = base_dir / "resonance_history.json"
        self._history: List[Dict[str, Any]] = []
        self._load_history()

    def calculate_resonance(
        self,
        *,
        cultural_decisions: Optional[List[Dict[str, Any]]] = None,
        user_feedback: Optional[List[Dict[str, Any]]] = None,
        operational_metrics: Optional[Dict[str, float]] = None,
    ) -> ResonanceScore:
        """
        Calculate overall resonance score based on multiple dimensions.
        
        Args:
            cultural_decisions: Recent decisions and their cultural alignment
            user_feedback: User sentiment and trust metrics
            operational_metrics: System performance and efficiency
        
        Returns:
            ResonanceScore with overall and component scores
        """
        components: Dict[str, float] = {}

        # 1. Cultural Alignment Score
        cultural_score = self._calculate_cultural_alignment(cultural_decisions or [])
        components["cultural_alignment"] = cultural_score

        # 2. User Trust Score
        trust_score = self._calculate_user_trust(user_feedback or [])
        components["user_trust"] = trust_score

        # 3. Operational Efficiency Score
        efficiency_score = self._calculate_operational_efficiency(operational_metrics or {})
        components["operational_efficiency"] = efficiency_score

        # 4. Ethical Compliance Score
        ethics_score = self._calculate_ethical_compliance(cultural_decisions or [])
        components["ethical_compliance"] = ethics_score

        # Calculate weighted overall score (0-100 scale)
        overall_score = (
            cultural_score * 0.35
            + trust_score * 0.35
            + efficiency_score * 0.20
            + ethics_score * 0.10
        ) * 100

        # Profit Elasticity Logic
        strategic_state, margin_adjustment, reasoning = self._calculate_profit_elasticity(
            resonance=overall_score,
            demand=operational_metrics.get("demand_level", "MEDIUM"),
            user_sentiment=user_feedback,
        )

        score = ResonanceScore(
            overall_score=overall_score,
            cultural_alignment=cultural_score,
            user_trust=trust_score,
            operational_efficiency=efficiency_score,
            timestamp=time.time(),
            components=components,
            strategic_state=strategic_state,
            margin_adjustment=margin_adjustment,
            reasoning=reasoning,
        )

        self._save_score(score)
        return score

    def _calculate_cultural_alignment(self, decisions: List[Dict[str, Any]]) -> float:
        """
        Calculate cultural alignment score based on recent decisions.
        
        Measures:
        - How many decisions were approved vs vetoed
        - Severity of vetoed decisions
        - Alignment with cultural calendar
        """
        if not decisions:
            return 0.75  # Neutral baseline

        approved = sum(1 for d in decisions if d.get("verdict") == "APPROVED")
        total = len(decisions)

        # Base score from approval rate
        approval_rate = approved / total if total > 0 else 0.75

        # Penalty for severe violations
        severe_violations = sum(
            1 for d in decisions
            if d.get("verdict") == "VETO" and d.get("reason") == "discrimination"
        )

        penalty = severe_violations * 0.2
        score = max(0.0, approval_rate - penalty)

        return min(1.0, score)

    def _calculate_user_trust(self, feedback: List[Dict[str, Any]]) -> float:
        """
        Calculate user trust score based on feedback and sentiment.
        
        Measures:
        - User ratings
        - Sentiment analysis
        - Churn rate
        - Support ticket volume
        """
        if not feedback:
            return 0.70  # Neutral baseline

        # Average user rating (0-5 scale, normalized to 0-1)
        ratings = [f.get("rating", 3.5) for f in feedback if "rating" in f]
        avg_rating = sum(ratings) / len(ratings) if ratings else 3.5
        rating_score = avg_rating / 5.0

        # Sentiment score (positive sentiment = higher trust)
        sentiments = [f.get("sentiment", "NEUTRAL") for f in feedback]
        positive = sum(1 for s in sentiments if s == "POSITIVE")
        negative = sum(1 for s in sentiments if s == "NEGATIVE")
        sentiment_score = (positive - negative + len(sentiments)) / (2 * len(sentiments)) if sentiments else 0.5

        # Combine scores
        trust_score = (rating_score * 0.6 + sentiment_score * 0.4)

        return min(1.0, max(0.0, trust_score))

    def _calculate_operational_efficiency(self, metrics: Dict[str, float]) -> float:
        """
        Calculate operational efficiency score.
        
        Measures:
        - System uptime
        - Response time
        - Error rate
        - Resource utilization
        """
        if not metrics:
            return 0.80  # Neutral baseline

        # Uptime score (target: 99.9%)
        uptime = metrics.get("uptime", 0.999)
        uptime_score = min(1.0, uptime)

        # Response time score (target: < 200ms)
        response_time = metrics.get("response_time_ms", 150)
        response_score = max(0.0, 1.0 - (response_time - 100) / 500)

        # Error rate score (target: < 0.1%)
        error_rate = metrics.get("error_rate", 0.001)
        error_score = max(0.0, 1.0 - error_rate * 100)

        # Combine scores
        efficiency_score = (uptime_score * 0.4 + response_score * 0.3 + error_score * 0.3)

        return min(1.0, max(0.0, efficiency_score))

    def _calculate_profit_elasticity(
        self, *, resonance: float, demand: str, user_sentiment: Optional[List[Dict[str, Any]]]
    ) -> tuple[str, float, str]:
        """
        Calculate strategic state and margin adjustment based on Profit Elasticity.
        
        The Invisible Hand Logic:
        - HARVEST: High trust + High demand = Increase margin (+2%)
        - HEAL: Low trust = Decrease margin (-5%) to rebuild goodwill
        - MAINTAIN: Balanced state = No change (0%)
        
        Returns:
            (strategic_state, margin_adjustment, reasoning)
        """
        # HARVEST Mode: High Trust + High Demand
        if resonance > 85 and demand == "HIGH":
            return (
                "HARVEST",
                0.02,  # +2% margin
                "High trust (resonance > 85) + high demand detected. Increasing margin by 2% to maximize profit while maintaining satisfaction.",
            )

        # HEAL Mode: Fragile Trust
        elif resonance < 75:
            return (
                "HEAL",
                -0.05,  # -5% margin
                f"Trust is fragile (resonance {resonance:.1f} < 75). Reducing margin by 5% to invest in goodwill and rebuild user confidence.",
            )

        # CAUTIOUS HARVEST: High trust but medium demand
        elif resonance > 85 and demand == "MEDIUM":
            return (
                "CAUTIOUS_HARVEST",
                0.01,  # +1% margin
                "High trust but moderate demand. Gentle margin increase (+1%) to avoid triggering price sensitivity.",
            )

        # MAINTAIN: Balanced state
        else:
            return (
                "MAINTAIN",
                0.0,  # No change
                f"Resonance at {resonance:.1f}. Maintaining current margin strategy.",
            )

    def _calculate_ethical_compliance(self, decisions: List[Dict[str, Any]]) -> float:
        """
        Calculate ethical compliance score.
        
        Measures:
        - Anti-discrimination adherence
        - Disaster response appropriateness
        - Cultural sensitivity
        """
        if not decisions:
            return 1.0  # Perfect baseline (no violations)

        # Check for discrimination violations
        discrimination_violations = sum(
            1 for d in decisions
            if d.get("verdict") == "VETO" and d.get("reason") == "discrimination"
        )

        # Check for disaster response
        disaster_responses = sum(
            1 for d in decisions
            if "disaster" in str(d.get("context", "")).lower()
            and d.get("verdict") == "APPROVED"
        )

        # Perfect score if no violations
        if discrimination_violations == 0:
            ethics_score = 1.0
        else:
            # Severe penalty for discrimination
            ethics_score = max(0.0, 1.0 - (discrimination_violations * 0.5))

        # Bonus for appropriate disaster responses
        if disaster_responses > 0:
            ethics_score = min(1.0, ethics_score + 0.05)

        return ethics_score

    def get_resonance_trend(self, *, days: int = 7) -> Dict[str, Any]:
        """
        Get resonance trend over the past N days.
        
        Returns:
        {
            "current": 0.85,
            "average": 0.82,
            "trend": "IMPROVING",
            "history": [...]
        }
        """
        cutoff = time.time() - (days * 24 * 60 * 60)
        recent = [h for h in self._history if h["timestamp"] >= cutoff]

        if not recent:
            return {
                "current": 0.75,
                "average": 0.75,
                "trend": "STABLE",
                "history": [],
            }

        scores = [h["overall_score"] for h in recent]
        current = scores[-1] if scores else 0.75
        average = sum(scores) / len(scores)

        # Determine trend
        if len(scores) >= 2:
            first_half = sum(scores[: len(scores) // 2]) / (len(scores) // 2)
            second_half = sum(scores[len(scores) // 2 :]) / (len(scores) - len(scores) // 2)
            
            if second_half > first_half + 0.05:
                trend = "IMPROVING"
            elif second_half < first_half - 0.05:
                trend = "DECLINING"
            else:
                trend = "STABLE"
        else:
            trend = "STABLE"

        return {
            "current": current,
            "average": average,
            "trend": trend,
            "history": recent[-10:],  # Last 10 data points
        }

    def _save_score(self, score: ResonanceScore) -> None:
        """
        Save resonance score to history.
        """
        record = {
            "timestamp": score.timestamp,
            "overall_score": score.overall_score,
            "cultural_alignment": score.cultural_alignment,
            "user_trust": score.user_trust,
            "operational_efficiency": score.operational_efficiency,
            "components": score.components,
            "strategic_state": score.strategic_state,
            "margin_adjustment": score.margin_adjustment,
            "reasoning": score.reasoning,
        }

        self._history.append(record)

        # Keep only last 1000 records
        if len(self._history) > 1000:
            self._history = self._history[-1000:]

        self._history_path.parent.mkdir(parents=True, exist_ok=True)
        self._history_path.write_text(json.dumps(self._history, indent=2), encoding="utf-8")

    def _load_history(self) -> None:
        """
        Load resonance history from disk.
        """
        if not self._history_path.exists():
            return

        try:
            self._history = json.loads(self._history_path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"Failed to load resonance history: {e}")
            self._history = []
