from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import AppConfig


@dataclass
class MarketAnomaly:
    anomaly_type: str
    severity: str
    description: str
    detected_at: float
    data: Dict[str, Any]


class HorizonScanner:
    """
    The Horizon Scanner (formerly Netra) - Rational Discovery
    
    Scans the external environment for Unknown Unknowns:
    1. App Store Scraper - Detects "High Growth, Low Age" apps
    2. Social Signal Processor - Detects "Brand Switch" keywords
    3. Market Anomaly Detection - Statistical outliers in market behavior
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._anomalies_path = base_dir / "market_anomalies.json"
        self._known_competitors_path = base_dir / "known_competitors.json"
        self._anomalies: List[MarketAnomaly] = []
        self._known_competitors: Dict[str, Any] = {}
        self._load_data()

    async def scan_market_anomalies(self) -> Dict[str, Any]:
        """
        Comprehensive market scan for anomalies.
        
        Returns:
        {
            "new_players": [...],
            "social_trends": [...],
            "statistical_anomalies": [...],
            "summary": "..."
        }
        """
        report = {
            "timestamp": time.time(),
            "new_players": [],
            "social_trends": [],
            "statistical_anomalies": [],
            "summary": "",
        }

        # 1. App Store Scraper - Look for "High Growth, Low Age" apps
        new_entrants = await self._scrape_top_charts()
        if new_entrants:
            for app in new_entrants:
                report["new_players"].append({
                    "name": app["name"],
                    "rank": app.get("rank"),
                    "rating": app.get("rating"),
                    "age_days": app.get("age_days", 0),
                    "growth_rate": app.get("growth_rate", "UNKNOWN"),
                })
                
                # Create anomaly record
                anomaly = MarketAnomaly(
                    anomaly_type="NEW_PLAYER",
                    severity="HIGH" if app.get("rank", 100) <= 10 else "MEDIUM",
                    description=f"New player '{app['name']}' just cracked the Top {app.get('rank', '?')}. They are aggressive.",
                    detected_at=time.time(),
                    data=app,
                )
                self._anomalies.append(anomaly)

        # 2. Social Signal Processor - Detect "Brand Switch" keywords
        trends = await self._analyze_social_noise()
        if trends:
            report["social_trends"] = trends
            for trend in trends:
                anomaly = MarketAnomaly(
                    anomaly_type="SOCIAL_SHIFT",
                    severity=trend.get("severity", "LOW"),
                    description=trend.get("description", ""),
                    detected_at=time.time(),
                    data=trend,
                )
                self._anomalies.append(anomaly)

        # 3. Statistical Anomaly Detection
        # Look for unusual patterns in our own metrics
        stat_anomalies = await self._detect_statistical_anomalies()
        if stat_anomalies:
            report["statistical_anomalies"] = stat_anomalies

        # Generate summary
        total_anomalies = len(new_entrants) + len(trends) + len(stat_anomalies)
        if total_anomalies > 0:
            report["summary"] = f"Detected {total_anomalies} market anomalies requiring attention."
        else:
            report["summary"] = "Market is stable. No significant anomalies detected."

        self._save_anomalies()
        return report

    async def _scrape_top_charts(self) -> List[Dict[str, Any]]:
        """
        Scrape Google Play Store for "High Growth, Low Age" apps in Transport category.
        
        Returns apps that are:
        - In Top 20
        - Less than 180 days old
        - Not in known_competitors list
        """
        detected: List[Dict[str, Any]] = []

        try:
            print("🔍 Horizon Scanner: Scanning Play Store for new entrants...")
            
            # Placeholder: In production, integrate with Play Store Scraper API
            # Example: google-play-scraper, or custom scraper
            
            # Simulated detection
            simulated_apps = [
                {
                    "name": "Rapido",
                    "app_id": "com.rapido",
                    "rank": 3,
                    "rating": 4.3,
                    "age_days": 45,
                    "growth_rate": "HIGH",
                },
                {
                    "name": "Namma Yatri",
                    "app_id": "in.juspay.nammayatri",
                    "rank": 4,
                    "rating": 4.5,
                    "age_days": 120,
                    "growth_rate": "MEDIUM",
                },
            ]

            for app in simulated_apps:
                if app["name"] not in self._known_competitors:
                    if app["age_days"] < 180 and app["rank"] <= 20:
                        detected.append(app)
                        self._known_competitors[app["name"]] = app

        except Exception as e:
            print(f"❌ Horizon Scanner: Play Store scan failed: {e}")

        return detected

    async def _analyze_social_noise(self) -> List[Dict[str, Any]]:
        """
        Analyze social media for "Brand Switch" keywords.
        
        Keywords to detect:
        - "Deleting Navigate for X"
        - "Switched to X from Navigate"
        - "X is better than Navigate"
        """
        trends: List[Dict[str, Any]] = []

        try:
            print("🔍 Horizon Scanner: Analyzing social media trends...")
            
            # Placeholder: In production, integrate with Twitter/X API, Reddit API
            # Look for mentions of competitor brands with sentiment analysis
            
            # Simulated detection
            # If a brand is mentioned > 500 times with "better than Navigate", flag it
            
        except Exception as e:
            print(f"❌ Horizon Scanner: Social analysis failed: {e}")

        return trends

    async def _detect_statistical_anomalies(self) -> List[Dict[str, Any]]:
        """
        Detect statistical anomalies in our own metrics.
        
        Examples:
        - Sudden 20% drop in bookings in a city
        - Driver churn rate spike
        - Unusual surge pricing patterns
        """
        anomalies: List[Dict[str, Any]] = []

        try:
            # Placeholder: In production, connect to metrics database
            # Run statistical tests (Z-score, moving averages, etc.)
            
            # Example anomaly detection:
            # if abs(current_metric - moving_average) > 2 * std_dev:
            #     flag as anomaly
            
            pass

        except Exception as e:
            print(f"❌ Horizon Scanner: Statistical analysis failed: {e}")

        return anomalies

    def get_recent_anomalies(self, *, limit: int = 10) -> List[MarketAnomaly]:
        """
        Get recent market anomalies.
        """
        return self._anomalies[-limit:]

    def _load_data(self) -> None:
        """
        Load known competitors and anomalies from disk.
        """
        # Load known competitors
        if self._known_competitors_path.exists():
            try:
                self._known_competitors = json.loads(
                    self._known_competitors_path.read_text(encoding="utf-8")
                )
            except Exception:
                self._known_competitors = {}
        else:
            # Initialize with defaults
            self._known_competitors = {
                "Uber": {"rank": 1, "rating": 4.2},
                "Ola": {"rank": 2, "rating": 4.1},
            }
            self._save_known_competitors()

        # Load anomalies
        if self._anomalies_path.exists():
            try:
                data = json.loads(self._anomalies_path.read_text(encoding="utf-8"))
                self._anomalies = [
                    MarketAnomaly(
                        anomaly_type=a["anomaly_type"],
                        severity=a["severity"],
                        description=a["description"],
                        detected_at=a["detected_at"],
                        data=a["data"],
                    )
                    for a in data
                ]
            except Exception:
                self._anomalies = []

    def _save_anomalies(self) -> None:
        """
        Save anomalies to disk.
        """
        data = [
            {
                "anomaly_type": a.anomaly_type,
                "severity": a.severity,
                "description": a.description,
                "detected_at": a.detected_at,
                "data": a.data,
            }
            for a in self._anomalies
        ]

        self._anomalies_path.parent.mkdir(parents=True, exist_ok=True)
        self._anomalies_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _save_known_competitors(self) -> None:
        """
        Save known competitors to disk.
        """
        self._known_competitors_path.parent.mkdir(parents=True, exist_ok=True)
        self._known_competitors_path.write_text(
            json.dumps(self._known_competitors, indent=2), encoding="utf-8"
        )
