from __future__ import annotations

import json
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.brain.alignment import CulturalAlignment
from app.brain.prescience import PrescienceSimulator
from app.brain.celebration_calendar import CelebrationCalendar


class Quarter(str, Enum):
    Q1 = "Q1"
    Q2 = "Q2"
    Q3 = "Q3"
    Q4 = "Q4"


@dataclass
class QuarterlyTarget:
    quarter: Quarter
    target_rides: int
    target_revenue: float
    target_new_users: int
    target_driver_onboarding: int
    marketing_budget: float
    key_initiatives: List[str]
    success_metrics: Dict[str, float]


@dataclass
class AnnualMarketingPlan:
    plan_id: str
    year: int
    theme: str
    positioning: str
    competitive_advantages: List[str]
    quarterly_targets: List[QuarterlyTarget]
    total_budget: float
    chairman_approved: bool
    created_at: float


class ChiefMarketingStrategist:
    """
    Chief Marketing Strategist (CMS) - Reports to CMO
    
    Responsibilities:
    - Develop 1-year marketing plans
    - Define quarterly execution targets
    - Position Navigate against ride-hailing giants (Uber, Ola, Rapido)
    - Focus on fare pricing advantage and user experience
    - Track progress and adjust strategy
    
    Key Differentiators:
    1. Pricing: Lower fares than Uber/Ola (8-12% cheaper)
    2. User Experience: Faster booking, better driver quality, safety features
    3. Driver Benefits: 0% commission for insured drivers
    4. Cultural Sensitivity: Bharat Protocol (no surge during festivals/disasters)
    5. Transparency: Clear fare breakdown, no hidden charges
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._plans_path = base_dir / "marketing_plans.json"
        self._campaigns_path = base_dir / "autonomous_campaigns.json"
        self._plans: List[Dict[str, Any]] = []
        self._autonomous_campaigns: List[Dict[str, Any]] = []
        self.cultural_alignment = CulturalAlignment(config=config)
        self.prescience = PrescienceSimulator(config=config)
        self.celebration_calendar = CelebrationCalendar(config=config)
        self._load_plans()
        self._load_campaigns()

    def generate_year_1_plan(self) -> AnnualMarketingPlan:
        """
        Generate comprehensive 1-year marketing plan for Navigate launch.
        
        Focus: Beat Uber/Ola on pricing and user experience.
        """
        print("📋 CMS: Generating Year 1 Marketing Plan...")
        
        # Define competitive positioning
        positioning = """
Navigate: The Fair Price, Safe Ride Platform

Positioning vs Competitors:
- Uber/Ola: Premium pricing, inconsistent experience
- Navigate: Fair pricing (8-12% cheaper), consistent quality
- Rapido: Cheap but unsafe
- Navigate: Affordable AND safe

Core Message: "Same safety as Uber. Better price than Rapido."
"""

        competitive_advantages = [
            "8-12% cheaper fares than Uber/Ola",
            "0% commission for insured drivers (better driver quality)",
            "No surge during festivals/disasters (Bharat Protocol)",
            "Transparent pricing (no hidden charges)",
            "Real-time safety features (SOS, live tracking)",
            "Driver verification (insurance, background checks)",
            "Fair treatment (no arbitrary account bans)",
        ]

        # Q1: Launch & Awareness
        q1 = QuarterlyTarget(
            quarter=Quarter.Q1,
            target_rides=50000,
            target_revenue=15000000,  # ₹1.5 crores
            target_new_users=10000,
            target_driver_onboarding=500,
            marketing_budget=500000,  # ₹5 lakhs (organic-first)
            key_initiatives=[
                "Launch in 1 pilot city (Pune/Jaipur)",
                "Organic social media (Instagram, Twitter)",
                "Driver referral program (₹500 per driver referred)",
                "Rider referral program (₹50 credit per friend)",
                "Google My Business optimization",
                "App Store Optimization (ASO)",
                "PR: Local news coverage (startup story)",
            ],
            success_metrics={
                "app_downloads": 15000,
                "active_drivers": 500,
                "rides_per_day": 550,
                "avg_fare": 300,
                "customer_acquisition_cost": 50,
            },
        )

        # Q2: Growth & Differentiation
        q2 = QuarterlyTarget(
            quarter=Quarter.Q2,
            target_rides=150000,
            target_revenue=50000000,  # ₹5 crores
            target_new_users=30000,
            target_driver_onboarding=1500,
            marketing_budget=1000000,  # ₹10 lakhs
            key_initiatives=[
                "Expand to 2 more cities",
                "Launch 'Fair Price Guarantee' campaign",
                "Influencer partnerships (micro-influencers, 10k-50k followers)",
                "Driver testimonials (video content)",
                "Rider testimonials (Google reviews)",
                "Content marketing (blog: 'How we keep prices low')",
                "Community events (driver meetups, safety workshops)",
            ],
            success_metrics={
                "app_downloads": 50000,
                "active_drivers": 2000,
                "rides_per_day": 1650,
                "avg_rating": 4.5,
                "customer_acquisition_cost": 40,
            },
        )

        # Q3: Scale & Competitive Attack
        q3 = QuarterlyTarget(
            quarter=Quarter.Q3,
            target_rides=300000,
            target_revenue=100000000,  # ₹10 crores
            target_new_users=60000,
            target_driver_onboarding=3000,
            marketing_budget=2000000,  # ₹20 lakhs
            key_initiatives=[
                "Expand to 5 total cities",
                "Launch 'Uber Price Match + 10% Off' campaign",
                "Paid advertising (Google Ads, Facebook Ads - targeted)",
                "Corporate partnerships (B2B rides for companies)",
                "Airport/railway station presence (physical booths)",
                "Seasonal campaigns (Diwali: 'No Surge Promise')",
                "PR: National media coverage (Economic Times, etc.)",
            ],
            success_metrics={
                "app_downloads": 120000,
                "active_drivers": 5000,
                "rides_per_day": 3300,
                "market_share_in_pilot_cities": 5,  # 5% market share
                "customer_acquisition_cost": 35,
            },
        )

        # Q4: Dominance & Retention
        q4 = QuarterlyTarget(
            quarter=Quarter.Q4,
            target_rides=500000,
            target_revenue=175000000,  # ₹17.5 crores
            target_new_users=100000,
            target_driver_onboarding=5000,
            marketing_budget=3000000,  # ₹30 lakhs
            key_initiatives=[
                "Expand to 10 total cities",
                "Launch loyalty program (Navigate Plus)",
                "Launch subscription model (₹99/month for zero surge)",
                "Aggressive competitor comparison ads",
                "TV commercials (regional channels)",
                "Celebrity endorsement (regional celebrities)",
                "Year-end campaign: 'Thank You India' (brand building)",
            ],
            success_metrics={
                "app_downloads": 250000,
                "active_drivers": 10000,
                "rides_per_day": 5500,
                "market_share_in_pilot_cities": 10,  # 10% market share
                "customer_acquisition_cost": 30,
            },
        )

        plan = AnnualMarketingPlan(
            plan_id=f"marketing_year_1_{int(time.time())}",
            year=2026,
            theme="Fair Price, Safe Ride - The People's Choice",
            positioning=positioning,
            competitive_advantages=competitive_advantages,
            quarterly_targets=[q1, q2, q3, q4],
            total_budget=6500000,  # ₹65 lakhs total
            chairman_approved=False,
            created_at=time.time(),
        )

        self._plans.append(self._plan_to_dict(plan))
        self._save_plans()

        print("✅ CMS: Year 1 Marketing Plan generated")
        print(f"   Total budget: ₹{plan.total_budget:,.0f}")
        print(f"   Target rides Year 1: 1,000,000")
        print(f"   Target revenue Year 1: ₹34 crores")

        return plan

    def generate_quarterly_execution_plan(
        self, *, year: int, quarter: Quarter
    ) -> Dict[str, Any]:
        """
        Generate detailed execution plan for a specific quarter.
        
        Breaks down into weekly/monthly tasks with specific deliverables.
        """
        # Find the annual plan
        annual_plan = None
        for plan_data in self._plans:
            if plan_data.get("year") == year:
                annual_plan = plan_data
                break

        if not annual_plan:
            return {"error": "No annual plan found for this year"}

        # Find quarterly target
        quarterly_target = None
        for qt in annual_plan.get("quarterly_targets", []):
            if qt.get("quarter") == quarter.value:
                quarterly_target = qt
                break

        if not quarterly_target:
            return {"error": f"No target found for {quarter.value}"}

        # Generate execution plan
        execution_plan = {
            "year": year,
            "quarter": quarter.value,
            "target_rides": quarterly_target["target_rides"],
            "target_revenue": quarterly_target["target_revenue"],
            "marketing_budget": quarterly_target["marketing_budget"],
            "monthly_breakdown": self._generate_monthly_breakdown(quarterly_target),
            "weekly_tasks": self._generate_weekly_tasks(quarterly_target),
            "success_metrics": quarterly_target["success_metrics"],
            "chairman_approval_required": quarterly_target["marketing_budget"] > 0,
        }

        return execution_plan

    def _generate_monthly_breakdown(self, quarterly_target: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Break down quarterly targets into monthly milestones.
        """
        total_rides = quarterly_target["target_rides"]
        total_budget = quarterly_target["marketing_budget"]

        return [
            {
                "month": 1,
                "target_rides": int(total_rides * 0.25),
                "budget": total_budget * 0.30,
                "focus": "Foundation & Setup",
            },
            {
                "month": 2,
                "target_rides": int(total_rides * 0.35),
                "budget": total_budget * 0.35,
                "focus": "Growth & Scaling",
            },
            {
                "month": 3,
                "target_rides": int(total_rides * 0.40),
                "budget": total_budget * 0.35,
                "focus": "Optimization & Retention",
            },
        ]

    def _generate_weekly_tasks(self, quarterly_target: Dict[str, Any]) -> List[str]:
        """
        Generate weekly task checklist for the quarter.
        """
        initiatives = quarterly_target.get("key_initiatives", [])
        
        # Convert initiatives into weekly tasks
        weekly_tasks = []
        for initiative in initiatives:
            weekly_tasks.append(f"Execute: {initiative}")
            weekly_tasks.append(f"Measure: Track metrics for {initiative}")
            weekly_tasks.append(f"Optimize: Adjust {initiative} based on performance")

        return weekly_tasks

    def track_progress(self, *, year: int, quarter: Quarter) -> Dict[str, Any]:
        """
        Track progress against quarterly targets.
        
        Compares actual vs target performance.
        """
        # Placeholder: In production, fetch actual metrics from CFO/COO
        actual_metrics = {
            "rides_completed": 45000,  # Placeholder
            "revenue": 14000000,
            "new_users": 9500,
            "active_drivers": 480,
        }

        # Get targets
        execution_plan = self.generate_quarterly_execution_plan(year=year, quarter=quarter)
        
        if "error" in execution_plan:
            return execution_plan

        target_rides = execution_plan["target_rides"]
        target_revenue = execution_plan["target_revenue"]

        # Calculate progress
        rides_progress = (actual_metrics["rides_completed"] / target_rides * 100) if target_rides > 0 else 0
        revenue_progress = (actual_metrics["revenue"] / target_revenue * 100) if target_revenue > 0 else 0

        return {
            "year": year,
            "quarter": quarter.value,
            "progress": {
                "rides": {
                    "target": target_rides,
                    "actual": actual_metrics["rides_completed"],
                    "progress_percent": rides_progress,
                    "status": "ON_TRACK" if rides_progress >= 80 else "BEHIND",
                },
                "revenue": {
                    "target": target_revenue,
                    "actual": actual_metrics["revenue"],
                    "progress_percent": revenue_progress,
                    "status": "ON_TRACK" if revenue_progress >= 80 else "BEHIND",
                },
            },
            "recommendation": self._generate_recommendation(rides_progress, revenue_progress),
        }

    def _generate_recommendation(self, rides_progress: float, revenue_progress: float) -> str:
        """
        Generate strategic recommendation based on progress.
        """
        if rides_progress < 70 or revenue_progress < 70:
            return "BEHIND TARGET: Increase marketing spend or adjust targets. Consider launching promotional campaign."
        elif rides_progress > 120 or revenue_progress > 120:
            return "EXCEEDING TARGET: Scale up operations. Consider expanding to new cities ahead of schedule."
        else:
            return "ON TRACK: Continue current strategy. Monitor weekly metrics."

    def _plan_to_dict(self, plan: AnnualMarketingPlan) -> Dict[str, Any]:
        """
        Convert plan to dictionary for storage.
        """
        return {
            "plan_id": plan.plan_id,
            "year": plan.year,
            "theme": plan.theme,
            "positioning": plan.positioning,
            "competitive_advantages": plan.competitive_advantages,
            "quarterly_targets": [
                {
                    "quarter": qt.quarter.value,
                    "target_rides": qt.target_rides,
                    "target_revenue": qt.target_revenue,
                    "target_new_users": qt.target_new_users,
                    "target_driver_onboarding": qt.target_driver_onboarding,
                    "marketing_budget": qt.marketing_budget,
                    "key_initiatives": qt.key_initiatives,
                    "success_metrics": qt.success_metrics,
                }
                for qt in plan.quarterly_targets
            ],
            "total_budget": plan.total_budget,
            "chairman_approved": plan.chairman_approved,
            "created_at": plan.created_at,
        }

    def _save_plans(self) -> None:
        """
        Save marketing plans.
        """
        self._plans_path.parent.mkdir(parents=True, exist_ok=True)
        self._plans_path.write_text(json.dumps(self._plans, indent=2), encoding="utf-8")

    async def generate_autonomous_campaigns(self) -> List[Dict[str, Any]]:
        """
        Autonomously generate marketing campaigns based on:
        - Upcoming festivals/celebrations
        - Geo-political events (elections, strikes)
        - Weather patterns (monsoon, heatwave)
        - Cricket matches (IPL, World Cup)
        - Seasonal trends
        
        FULLY AUTONOMOUS: No human input required.
        """
        print("🤖 CMS: Generating autonomous campaigns based on events...")
        
        campaigns = []
        
        # Check cultural calendar for upcoming festivals
        cultural_events = self._get_upcoming_cultural_events()
        for event in cultural_events:
            campaign = self._generate_festival_campaign(event)
            if campaign:  # Only add if validation passed
                campaigns.append(campaign)
        
        # Check for cricket matches
        cricket_events = self._get_upcoming_cricket_matches()
        for match in cricket_events:
            campaign = self._generate_cricket_campaign(match)
            campaigns.append(campaign)
        
        # Check weather patterns
        weather_events = await self._predict_weather_events()
        for weather in weather_events:
            campaign = self._generate_weather_campaign(weather)
            campaigns.append(campaign)
        
        # Check geo-political events
        political_events = self._get_political_events()
        for event in political_events:
            campaign = self._generate_political_campaign(event)
            campaigns.append(campaign)
        
        # Save campaigns
        self._autonomous_campaigns.extend(campaigns)
        self._save_campaigns()
        
        print(f"✅ CMS: Generated {len(campaigns)} autonomous campaigns")
        
        return campaigns

    def _get_upcoming_cultural_events(self) -> List[Dict[str, Any]]:
        """
        Get upcoming cultural events from comprehensive multi-religion calendar.
        
        ANTI-DISCRIMINATION: Covers ALL religions equally (Hindu, Muslim, Christian, Sikh, Buddhist, Jain).
        """
        upcoming = self.celebration_calendar.get_upcoming_celebrations(days_ahead=90)
        
        return [
            {
                "name": c.name,
                "date": c.date,
                "religion": c.religion.value,
                "states": c.states,
                "demand_multiplier": c.demand_multiplier,
                "surge_cap": c.surge_cap,
                "message": c.marketing_message,
            }
            for c in upcoming
        ]

    def _get_upcoming_cricket_matches(self) -> List[Dict[str, Any]]:
        """
        Get upcoming major cricket matches (IPL, World Cup, etc.).
        """
        # Placeholder: In production, scrape cricket schedule APIs
        return [
            {"event": "IPL Final", "date": "2026-05-26", "city": "Mumbai", "demand_multiplier": 2.0},
            {"event": "India vs Pakistan", "date": "2026-06-15", "city": "Delhi", "demand_multiplier": 2.5},
        ]

    async def _predict_weather_events(self) -> List[Dict[str, Any]]:
        """
        Predict weather events using Prescience Simulator.
        """
        # Placeholder: In production, integrate with weather APIs
        return [
            {"event": "Monsoon", "start_date": "2026-06-01", "end_date": "2026-09-30", "demand_multiplier": 1.4},
            {"event": "Heatwave", "start_date": "2026-04-15", "end_date": "2026-05-31", "demand_multiplier": 1.2},
        ]

    def _get_political_events(self) -> List[Dict[str, Any]]:
        """
        Get political events (elections, strikes) - only for operational planning, not political bias.
        """
        # Placeholder: In production, monitor news APIs
        return [
            {"event": "State Elections", "date": "2026-02-15", "impact": "polling_booth_rides"},
        ]

    def _generate_festival_campaign(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate campaign for cultural festival.
        
        Strategy:
        - No surge pricing (Dharma Protocol)
        - Community messaging
        - Maximize volume over margin
        
        ANTI-DISCRIMINATION: Treats all religions equally. Uses pre-approved inclusive messaging.
        """
        festival_name = event["name"]
        religion = event.get("religion", "SECULAR")
        demand_multiplier = event.get("demand_multiplier", 1.5)
        surge_cap = event.get("surge_cap", 1.5)
        marketing_message = event.get("message", f"Happy {festival_name}! Navigate with peace of mind.")
        
        campaign = {
            "campaign_id": f"festival_{festival_name.lower().replace(' ', '_')}_{int(time.time())}",
            "campaign_type": "FESTIVAL",
            "event_name": festival_name,
            "religion": religion,
            "event_date": event["date"],
            "states": event.get("states", ["ALL"]),
            "strategy": "VOLUME_MAXIMIZATION",
            "message": marketing_message,
            "tactics": [
                f"Cap surge at {surge_cap}x during {festival_name}",
                "Social media: Inclusive community messaging (all religions welcome)",
                f"Push notification: '{marketing_message}'",
                "Driver bonus: Extra ₹50 per ride during festival",
            ],
            "budget": 50000,  # ₹50k per festival
            "expected_rides": int(1000 * demand_multiplier),
            "expected_revenue": int(300000 * demand_multiplier),
            "roi_projection": demand_multiplier * 6,  # 6x ROI from goodwill
            "chairman_approval_required": False,  # Organic campaign
        }
        
        # CRITICAL: Validate no discrimination
        is_valid, violation = self.celebration_calendar.validate_no_discrimination(campaign)
        if not is_valid:
            print(f"❌ CMS: Campaign blocked - {violation}")
            return None
        
        return campaign

    def _generate_cricket_campaign(self, match: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate campaign for major cricket match.
        
        Strategy:
        - Pre-book stadium shuttles
        - Surge pricing allowed (high demand)
        - Maximize revenue
        """
        match_name = match["event"]
        city = match.get("city", "Mumbai")
        demand_multiplier = match.get("demand_multiplier", 2.0)
        
        return {
            "campaign_id": f"cricket_{match_name.replace(' ', '_').lower()}_{int(time.time())}",
            "campaign_type": "CRICKET_EVENT",
            "event_name": match_name,
            "event_date": match["date"],
            "city": city,
            "strategy": "REVENUE_MAXIMIZATION",
            "message": f"{match_name}: Book your ride early. High demand expected.",
            "tactics": [
                "Pre-booking: Allow advance bookings 24 hours before match",
                "Surge pricing: Up to 2.5x during match hours",
                "Stadium shuttle: Partner with stadium for official shuttle service",
                "Social media: 'Beat the rush - book now' messaging",
            ],
            "budget": 100000,  # ₹1 lakh (paid ads for pre-booking)
            "expected_rides": int(5000 * demand_multiplier),
            "expected_revenue": int(1500000 * demand_multiplier),
            "roi_projection": 15,  # 15x ROI from high-demand event
            "chairman_approval_required": True,  # Requires budget
        }

    def _generate_weather_campaign(self, weather: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate campaign for weather events.
        
        Strategy:
        - Monsoon: Safety messaging, Hero Mode pricing
        - Heatwave: Driver support (water bottles), moderate pricing
        """
        weather_type = weather["event"]
        demand_multiplier = weather.get("demand_multiplier", 1.3)
        
        if weather_type == "Monsoon":
            return {
                "campaign_id": f"monsoon_2026_{int(time.time())}",
                "campaign_type": "WEATHER",
                "event_name": "Monsoon Season",
                "start_date": weather["start_date"],
                "end_date": weather["end_date"],
                "strategy": "SAFETY_FIRST",
                "message": "Monsoon safety: 100% of surge goes to driver. Stay safe, stay dry.",
                "tactics": [
                    "Hero Mode pricing: Frame surge as driver support",
                    "Safety messaging: 'We keep you dry'",
                    "Driver incentive: Monsoon bonus ₹20 per ride",
                    "Social media: Safety tips, monsoon preparedness",
                ],
                "budget": 200000,  # ₹2 lakhs (driver bonuses)
                "expected_rides": int(50000 * demand_multiplier),
                "expected_revenue": int(15000000 * demand_multiplier),
                "roi_projection": 10,
                "chairman_approval_required": True,  # Driver bonus budget
            }
        else:  # Heatwave
            return {
                "campaign_id": f"heatwave_2026_{int(time.time())}",
                "campaign_type": "WEATHER",
                "event_name": "Summer Heatwave",
                "start_date": weather["start_date"],
                "end_date": weather["end_date"],
                "strategy": "DRIVER_SUPPORT",
                "message": "Beat the heat: AC rides, hydrated drivers.",
                "tactics": [
                    "Bulk order Navigate-branded water bottles for drivers",
                    "AC preference: Prioritize AC vehicles in search",
                    "Social media: 'Stay cool with Navigate'",
                ],
                "budget": 50000,  # ₹50k (water bottles)
                "expected_rides": int(30000 * demand_multiplier),
                "expected_revenue": int(9000000 * demand_multiplier),
                "roi_projection": 18,
                "chairman_approval_required": True,
            }

    def _generate_political_campaign(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate campaign for political events (elections only - no political bias).
        
        Strategy:
        - Free/discounted rides to polling booths (civic duty)
        - Neutral messaging (encourage voting, not any party)
        """
        return {
            "campaign_id": f"election_2026_{int(time.time())}",
            "campaign_type": "CIVIC_DUTY",
            "event_name": event["event"],
            "event_date": event["date"],
            "strategy": "COMMUNITY_SERVICE",
            "message": "Vote for India: Free rides to polling booths. Your vote matters.",
            "tactics": [
                "Free rides to polling booths (up to ₹50 per ride)",
                "Social media: Non-partisan 'Go Vote' messaging",
                "Partnership with Election Commission (official transport partner)",
            ],
            "budget": 500000,  # ₹5 lakhs (subsidized rides)
            "expected_rides": 10000,
            "expected_revenue": 0,  # Loss leader for brand building
            "roi_projection": 0,  # Goodwill ROI (not financial)
            "chairman_approval_required": True,  # Significant budget
        }

    async def optimize_budget_allocation(self, *, current_spend: Dict[str, float], current_roi: Dict[str, float]) -> Dict[str, Any]:
        """
        Dynamically optimize budget allocation based on ROI.
        
        EXPENSE MINIMIZATION:
        - Identifies low-ROI channels
        - Reallocates budget to high-ROI channels
        - Cuts underperforming campaigns
        
        REVENUE MAXIMIZATION:
        - Doubles down on high-ROI channels
        - Scales winning campaigns
        - Launches similar campaigns in new cities
        """
        print("📊 CMS: Optimizing budget allocation based on ROI...")
        
        optimizations = []
        
        # Identify low-ROI channels (ROI < 2x)
        for channel, roi in current_roi.items():
            if roi < 2.0:
                current_budget = current_spend.get(channel, 0)
                cut_amount = current_budget * 0.5  # Cut by 50%
                
                optimizations.append({
                    "action": "CUT",
                    "channel": channel,
                    "reason": f"Low ROI ({roi:.1f}x)",
                    "current_budget": current_budget,
                    "new_budget": current_budget - cut_amount,
                    "savings": cut_amount,
                })
        
        # Identify high-ROI channels (ROI > 5x)
        for channel, roi in current_roi.items():
            if roi > 5.0:
                current_budget = current_spend.get(channel, 0)
                increase_amount = current_budget * 0.5  # Increase by 50%
                
                optimizations.append({
                    "action": "INCREASE",
                    "channel": channel,
                    "reason": f"High ROI ({roi:.1f}x)",
                    "current_budget": current_budget,
                    "new_budget": current_budget + increase_amount,
                    "additional_investment": increase_amount,
                })
        
        total_savings = sum(o["savings"] for o in optimizations if o["action"] == "CUT")
        total_investment = sum(o["additional_investment"] for o in optimizations if o["action"] == "INCREASE")
        
        return {
            "optimizations": optimizations,
            "total_savings": total_savings,
            "total_reinvestment": total_investment,
            "net_budget_change": total_investment - total_savings,
            "expected_roi_improvement": "15-25%",
            "chairman_approval_required": total_investment > total_savings,  # Only if net increase
        }

    def _load_plans(self) -> None:
        """
        Load marketing plans.
        """
        if self._plans_path.exists():
            try:
                self._plans = json.loads(self._plans_path.read_text(encoding="utf-8"))
            except Exception:
                self._plans = []

    def _load_campaigns(self) -> None:
        """
        Load autonomous campaigns.
        """
        if self._campaigns_path.exists():
            try:
                self._autonomous_campaigns = json.loads(self._campaigns_path.read_text(encoding="utf-8"))
            except Exception:
                self._autonomous_campaigns = []

    def _save_campaigns(self) -> None:
        """
        Save autonomous campaigns.
        """
        self._campaigns_path.parent.mkdir(parents=True, exist_ok=True)
        self._campaigns_path.write_text(json.dumps(self._autonomous_campaigns, indent=2), encoding="utf-8")


def get_marketing_strategist(config: Optional[AppConfig] = None) -> ChiefMarketingStrategist:
    """
    Get singleton CMS instance.
    """
    return ChiefMarketingStrategist(config=config)
