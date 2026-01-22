from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.brain.netra import Netra
from app.brain.horizon import HorizonScanner
from app.brain.shadow_lab import ShadowLab


@dataclass
class MarketingCampaign:
    campaign_id: str
    name: str
    campaign_type: str
    budget: float
    status: str
    cac: float
    ltv: float
    roi: float
    created_at: float


class CMO:
    """
    Chief Marketing Officer - The Growth Hacker
    
    Responsibilities:
    - Brand strategy
    - Customer acquisition
    - Retention campaigns
    - Market positioning
    - Competitor analysis (Netra/Horizon Scanner)
    - Content strategy
    - Social media monitoring
    - PR and reputation management
    - Growth experiments (Shadow Lab)
    
    Autonomous Actions:
    - Organic content creation
    - Social media monitoring
    - Competitor tracking
    - A/B testing (Shadow Lab)
    - Retention campaigns (no spend)
    
    Requires Chairman Approval:
    - Paid advertising campaigns
    - Major brand pivots
    - Sponsorships
    - PR crisis spending
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._campaigns_path = base_dir / "marketing_campaigns.json"
        self._campaigns: List[Dict[str, Any]] = []
        self.netra = Netra(config=config)
        self.horizon_scanner = HorizonScanner(config=config)
        self.shadow_lab = ShadowLab(config=config)
        self._load_campaigns()

    async def monitor_competitors(self) -> Dict[str, Any]:
        """
        Monitor competitors using Netra and Horizon Scanner.
        
        CMO's primary responsibility: Know the competition.
        """
        print("🔍 CMO: Monitoring competitors...")
        
        # Scan Play Store
        play_store_competitors = self.netra.scan_play_store()
        
        # Scan for market anomalies
        market_anomalies = await self.horizon_scanner.scan_market_anomalies()
        
        return {
            "new_competitors": len(play_store_competitors),
            "market_anomalies": len(market_anomalies.get("new_players", [])),
            "social_trends": len(market_anomalies.get("social_trends", [])),
            "recommendation": self._generate_competitive_response(play_store_competitors),
        }

    def _generate_competitive_response(self, competitors: List[Any]) -> str:
        """
        Generate strategic response to competitor activity.
        
        CMO is NOT impulsive - recommends organic strategies first.
        """
        if not competitors:
            return "No new competitors. Focus on retention and organic growth."
        
        high_threat = [c for c in competitors if c.rating >= 4.0]
        
        if high_threat:
            return f"Detected {len(high_threat)} high-quality competitors. Recommend: Strengthen brand positioning through organic content (no paid ads). Highlight reliability and safety."
        else:
            return f"Detected {len(competitors)} new competitors (low threat). Monitor and maintain current strategy."

    async def run_growth_experiments(self) -> Dict[str, Any]:
        """
        Run autonomous A/B tests via Shadow Lab.
        
        CMO manages Shadow Lab for growth optimization.
        """
        print("🧪 CMO: Running growth experiments...")
        
        active_experiments = self.shadow_lab.get_active_experiments()
        scaled_experiments = self.shadow_lab.get_scaled_experiments()
        
        return {
            "active_experiments": len(active_experiments),
            "scaled_experiments": len(scaled_experiments),
            "experiments": [
                {
                    "name": exp.name,
                    "status": exp.status,
                    "test_group_size": f"{exp.test_group_size*100:.1f}%",
                    "improvement": f"{((exp.test_metric - exp.control_metric) / exp.control_metric * 100):.2f}%" if exp.control_metric > 0 else "N/A",
                }
                for exp in active_experiments
            ],
        }

    def calculate_marketing_metrics(self) -> Dict[str, Any]:
        """
        Calculate key marketing metrics.
        
        Metrics:
        - CAC (Customer Acquisition Cost)
        - LTV (Lifetime Value)
        - LTV:CAC ratio
        - Viral coefficient
        - Brand sentiment
        """
        # Placeholder: In production, calculate from actual data
        return {
            "cac": 150.0,  # ₹150 per customer
            "ltv": 1800.0,  # ₹1800 lifetime value
            "ltv_cac_ratio": 12.0,  # 12:1 ratio (healthy)
            "viral_coefficient": 1.2,  # Each user brings 1.2 new users
            "brand_sentiment": 0.75,  # 75% positive sentiment
            "organic_growth_rate": 0.08,  # 8% monthly organic growth
            "recommendation": "Healthy metrics. LTV:CAC ratio > 3:1. Continue organic strategy.",
        }

    def _load_campaigns(self) -> None:
        """
        Load campaign history.
        """
        if self._campaigns_path.exists():
            try:
                self._campaigns = json.loads(self._campaigns_path.read_text(encoding="utf-8"))
            except Exception:
                self._campaigns = []
