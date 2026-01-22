from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import AppConfig
from app.security.anti_fingerprint import AntiFingerprintingService


@dataclass
class CompetitorProfile:
    name: str
    app_id: Optional[str]
    rank: Optional[int]
    category: str
    growth_rate: str
    sentiment: str
    rating: float
    detected_at: float
    source: str
    metadata: Dict[str, Any]


class Netra:
    """
    The All-Seeing Eye - Dynamic Competitor Discovery
    
    Monitors:
    1. Google Play Store Top Charts (Travel & Local category, India region)
    2. Social media trends for new competitor mentions
    3. Unknown apps entering the market
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._known_competitors_path = base_dir / "known_competitors.json"
        self._competitor_alerts_path = base_dir / "competitor_alerts.json"
        self._known_competitors: Dict[str, CompetitorProfile] = {}
        self._load_known_competitors()

    def scan_play_store(self) -> List[CompetitorProfile]:
        """
        Scrape Google Play Store Top Free apps in TRAVEL_AND_LOCAL category for India.
        Returns list of detected competitors.
        
        SECURITY: Uses anti-fingerprinting to prevent competitor detection.
        
        Note: This is a placeholder implementation. In production, you would:
        - Use Google Play Store Scraper API or similar service
        - Parse HTML from play.google.com/store/apps/category/TRAVEL_AND_LOCAL
        - Filter by region=IN
        - Use rotating proxies
        - Randomize user agents
        """
        detected: List[CompetitorProfile] = []
        
        try:
            # Anti-fingerprinting: Use random user agent
            anti_fingerprint = AntiFingerprintingService()
            user_agent = anti_fingerprint.get_random_user_agent()
            
            # Placeholder: In production, integrate with Play Store API or scraper
            # For now, we'll simulate detection logic
            print("🔍 Netra: Scanning Google Play Store (TRAVEL_AND_LOCAL, region=IN)...")
            print(f"   Using anonymized request (User-Agent: {user_agent[:50]}...)")
            
            # Example: You would call an external API here
            # response = httpx.get("https://play.google.com/store/apps/category/TRAVEL_AND_LOCAL?gl=IN")
            # Parse response and extract app data
            
            # Simulated detection (replace with real scraper)
            simulated_top_apps = [
                {"name": "Uber", "app_id": "com.ubercab", "rank": 1, "rating": 4.2},
                {"name": "Ola", "app_id": "com.olacabs", "rank": 2, "rating": 4.1},
                {"name": "Rapido", "app_id": "com.rapido", "rank": 3, "rating": 4.3},
                {"name": "Namma Yatri", "app_id": "in.juspay.nammayatri", "rank": 4, "rating": 4.5},
            ]
            
            for app in simulated_top_apps:
                if app["name"] not in self._known_competitors:
                    profile = CompetitorProfile(
                        name=app["name"],
                        app_id=app.get("app_id"),
                        rank=app.get("rank"),
                        category="TRAVEL_AND_LOCAL",
                        growth_rate="UNKNOWN",
                        sentiment="NEUTRAL",
                        rating=app.get("rating", 0.0),
                        detected_at=time.time(),
                        source="play_store",
                        metadata={"region": "IN"},
                    )
                    detected.append(profile)
                    self._alert_new_competitor(profile)
        
        except Exception as e:
            print(f"❌ Netra: Play Store scan failed: {e}")
        
        return detected

    def scan_social_media(self, *, hashtags: Optional[List[str]] = None) -> List[CompetitorProfile]:
        """
        Monitor Indian social media hashtags for new competitor mentions.
        
        Hashtags to monitor:
        - #CabScam, #SurgePricing, #BangaloreTraffic, #MumbaiCabs, etc.
        
        Signal: If a new brand name is mentioned > 500 times with "better than Navigate"
        
        Note: This requires integration with Twitter/X API, Reddit API, or similar.
        """
        detected: List[CompetitorProfile] = []
        
        if hashtags is None:
            hashtags = [
                "#CabScam",
                "#SurgePricing",
                "#BangaloreTraffic",
                "#MumbaiCabs",
                "#DelhiRides",
            ]
        
        try:
            print(f"🔍 Netra: Scanning social media for hashtags: {hashtags}")
            
            # Placeholder: In production, integrate with Twitter API, Reddit API, etc.
            # Example:
            # for hashtag in hashtags:
            #     tweets = twitter_api.search(hashtag, count=100)
            #     analyze mentions and sentiment
            
            # Simulated detection
            # If you detect a new brand mentioned frequently, create a profile
            
        except Exception as e:
            print(f"❌ Netra: Social media scan failed: {e}")
        
        return detected

    def analyze_competitor(self, *, competitor_name: str) -> Optional[Dict[str, Any]]:
        """
        Deep analysis of a detected competitor.
        
        Returns:
        - Pricing model
        - Feature set
        - User sentiment
        - Growth trajectory
        """
        if competitor_name in self._known_competitors:
            profile = self._known_competitors[competitor_name]
            return {
                "name": profile.name,
                "rank": profile.rank,
                "rating": profile.rating,
                "sentiment": profile.sentiment,
                "growth_rate": profile.growth_rate,
                "threat_level": self._calculate_threat_level(profile),
            }
        
        return None

    def _calculate_threat_level(self, profile: CompetitorProfile) -> str:
        """
        Calculate threat level based on rating, rank, and growth rate.
        
        Returns: "CRITICAL", "HIGH", "MEDIUM", "LOW", "NEGLIGIBLE"
        """
        if profile.rating < 3.0:
            return "NEGLIGIBLE"
        
        if profile.rank and profile.rank <= 5:
            if profile.rating >= 4.0:
                return "CRITICAL"
            return "HIGH"
        
        if profile.rank and profile.rank <= 20:
            return "MEDIUM"
        
        return "LOW"

    def _alert_new_competitor(self, profile: CompetitorProfile) -> None:
        """
        Log a new competitor alert.
        """
        alert = {
            "timestamp": time.time(),
            "competitor_name": profile.name,
            "rank": profile.rank,
            "rating": profile.rating,
            "threat_level": self._calculate_threat_level(profile),
            "source": profile.source,
        }
        
        alerts = self._load_alerts()
        alerts.append(alert)
        self._save_alerts(alerts)
        
        print(f"⚠️ NETRA ALERT: New Competitor Detected - {profile.name} (Rank #{profile.rank}, Rating: {profile.rating})")

    def get_alerts(self, *, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent competitor alerts.
        """
        alerts = self._load_alerts()
        return alerts[-limit:]

    def mark_as_known(self, *, competitor_name: str, profile: CompetitorProfile) -> None:
        """
        Add a competitor to the known list.
        """
        self._known_competitors[competitor_name] = profile
        self._save_known_competitors()

    def _load_known_competitors(self) -> None:
        """
        Load known competitors from disk.
        """
        if not self._known_competitors_path.exists():
            # Initialize with default known competitors
            self._known_competitors = {
                "Uber": CompetitorProfile(
                    name="Uber",
                    app_id="com.ubercab",
                    rank=1,
                    category="TRAVEL_AND_LOCAL",
                    growth_rate="STABLE",
                    sentiment="NEUTRAL",
                    rating=4.2,
                    detected_at=time.time(),
                    source="manual",
                    metadata={},
                ),
                "Ola": CompetitorProfile(
                    name="Ola",
                    app_id="com.olacabs",
                    rank=2,
                    category="TRAVEL_AND_LOCAL",
                    growth_rate="STABLE",
                    sentiment="NEUTRAL",
                    rating=4.1,
                    detected_at=time.time(),
                    source="manual",
                    metadata={},
                ),
            }
            self._save_known_competitors()
            return

        try:
            data = json.loads(self._known_competitors_path.read_text(encoding="utf-8"))
            for name, comp_data in data.items():
                self._known_competitors[name] = CompetitorProfile(
                    name=comp_data["name"],
                    app_id=comp_data.get("app_id"),
                    rank=comp_data.get("rank"),
                    category=comp_data["category"],
                    growth_rate=comp_data["growth_rate"],
                    sentiment=comp_data["sentiment"],
                    rating=comp_data["rating"],
                    detected_at=comp_data["detected_at"],
                    source=comp_data["source"],
                    metadata=comp_data.get("metadata", {}),
                )
        except Exception as e:
            print(f"Failed to load known competitors: {e}")

    def _save_known_competitors(self) -> None:
        """
        Save known competitors to disk.
        """
        data: Dict[str, Any] = {}
        for name, profile in self._known_competitors.items():
            data[name] = {
                "name": profile.name,
                "app_id": profile.app_id,
                "rank": profile.rank,
                "category": profile.category,
                "growth_rate": profile.growth_rate,
                "sentiment": profile.sentiment,
                "rating": profile.rating,
                "detected_at": profile.detected_at,
                "source": profile.source,
                "metadata": profile.metadata,
            }

        self._known_competitors_path.parent.mkdir(parents=True, exist_ok=True)
        self._known_competitors_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_alerts(self) -> List[Dict[str, Any]]:
        """
        Load competitor alerts from disk.
        """
        if not self._competitor_alerts_path.exists():
            return []

        try:
            return json.loads(self._competitor_alerts_path.read_text(encoding="utf-8"))
        except Exception:
            return []

    def _save_alerts(self, alerts: List[Dict[str, Any]]) -> None:
        """
        Save competitor alerts to disk.
        """
        self._competitor_alerts_path.parent.mkdir(parents=True, exist_ok=True)
        self._competitor_alerts_path.write_text(json.dumps(alerts, indent=2), encoding="utf-8")
