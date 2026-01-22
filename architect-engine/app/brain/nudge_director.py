from __future__ import annotations

from typing import Any, Dict, Optional

from app.core.config import AppConfig


class NudgeDirector:
    """
    The Nudge Director - Behavioral Economics Engine
    
    Implements "Moral Framing" to maximize conversion and profit
    while making users feel good about their decisions.
    
    Uses psychological nudges to:
    - Frame surge pricing as charity (Hero Mode)
    - Frame waiting as environmental virtue (Green Option)
    - Frame premium features as status symbols
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()

    def get_pricing_frame(
        self, *, surge_multiplier: float, context: str, wait_time_minutes: int = 0
    ) -> Dict[str, Any]:
        """
        Get moral framing for pricing to maximize conversion.
        
        Args:
            surge_multiplier: Current surge multiplier (e.g., 1.5 = 1.5x)
            context: Situational context (RAIN, STORM, RUSH_HOUR, NORMAL, etc.)
            wait_time_minutes: Estimated wait time in minutes
        
        Returns:
            {
                "frame_type": "HERO_MODE",
                "ui_message": "Hero Mode: 100% of extra fare goes to the driver...",
                "conversion_boost": 0.15,  # Expected 15% conversion boost
                "psychological_trigger": "charity"
            }
        """
        # Hero Mode: Frame surge as charity during bad weather
        if surge_multiplier > 1.5 and context in ["RAIN", "STORM", "FLOOD"]:
            return {
                "frame_type": "HERO_MODE",
                "ui_message": f"🦸 Hero Mode: 100% of extra fare goes to the driver to keep them on the road during {context.lower()}. You're helping them earn safely.",
                "ui_subtitle": f"Base fare: ₹X | Driver support: ₹{self._calculate_extra_fare(surge_multiplier)}",
                "conversion_boost": 0.15,  # 15% higher conversion
                "psychological_trigger": "charity",
                "cta_button": "Support Driver",
            }

        # Green Option: Frame waiting as environmental virtue
        if wait_time_minutes > 10:
            savings = self._calculate_wait_savings(wait_time_minutes)
            return {
                "frame_type": "GREEN_OPTION",
                "ui_message": f"🌱 Green Option: Wait {wait_time_minutes} mins, Save ₹{savings}, Reduce Congestion.",
                "ui_subtitle": "Eco-friendly choice. Every minute counts for the planet.",
                "conversion_boost": 0.08,  # 8% higher conversion for green option
                "psychological_trigger": "environmental_virtue",
                "cta_button": "Choose Green",
            }

        # Premium Framing: Frame higher tier as status symbol
        if surge_multiplier > 2.0 and context == "RUSH_HOUR":
            return {
                "frame_type": "PRIORITY_ACCESS",
                "ui_message": "⚡ Priority Access: Skip the wait. Arrive in style.",
                "ui_subtitle": "Limited availability. Premium drivers only.",
                "conversion_boost": 0.12,  # 12% higher conversion
                "psychological_trigger": "status_scarcity",
                "cta_button": "Get Priority",
            }

        # Fairness Framing: Frame normal pricing as fair deal
        if surge_multiplier <= 1.2:
            return {
                "frame_type": "FAIR_PRICE",
                "ui_message": "✅ Fair Price Guarantee: No surge. Standard rates.",
                "ui_subtitle": "We keep it simple and honest.",
                "conversion_boost": 0.05,  # 5% higher conversion
                "psychological_trigger": "fairness",
                "cta_button": "Book Now",
            }

        # Default: Neutral framing
        return {
            "frame_type": "STANDARD",
            "ui_message": f"Current rate: {surge_multiplier}x",
            "ui_subtitle": "Based on current demand.",
            "conversion_boost": 0.0,
            "psychological_trigger": "none",
            "cta_button": "Confirm Ride",
        }

    def get_upsell_frame(self, *, base_tier: str, premium_tier: str) -> Dict[str, Any]:
        """
        Get framing for upselling premium tiers.
        
        Uses loss aversion and social proof.
        """
        if base_tier == "ECONOMY" and premium_tier == "COMFORT":
            return {
                "frame_type": "COMFORT_UPGRADE",
                "ui_message": "🛋️ Upgrade to Comfort for just ₹50 more",
                "ui_subtitle": "87% of riders choose Comfort for this route. More space, smoother ride.",
                "conversion_boost": 0.20,  # 20% upsell conversion
                "psychological_trigger": "social_proof_loss_aversion",
                "cta_button": "Upgrade",
            }

        return {
            "frame_type": "STANDARD_UPSELL",
            "ui_message": f"Upgrade to {premium_tier}?",
            "ui_subtitle": "Better experience.",
            "conversion_boost": 0.05,
            "psychological_trigger": "none",
            "cta_button": "Upgrade",
        }

    def get_retention_frame(self, *, user_churn_risk: float) -> Dict[str, Any]:
        """
        Get framing to reduce churn for at-risk users.
        
        Uses reciprocity and personalization.
        """
        if user_churn_risk > 0.7:  # High churn risk
            return {
                "frame_type": "LOYALTY_REWARD",
                "ui_message": "🎁 We value you! Here's ₹100 credit for your next ride.",
                "ui_subtitle": "Thank you for being with us. We appreciate your loyalty.",
                "conversion_boost": 0.25,  # 25% retention boost
                "psychological_trigger": "reciprocity",
                "cta_button": "Claim Reward",
            }

        elif user_churn_risk > 0.4:  # Medium churn risk
            return {
                "frame_type": "PERSONALIZED_OFFER",
                "ui_message": "🌟 Special offer just for you: 20% off your next 3 rides",
                "ui_subtitle": "We noticed you haven't ridden in a while. Come back!",
                "conversion_boost": 0.15,  # 15% retention boost
                "psychological_trigger": "personalization",
                "cta_button": "Activate Offer",
            }

        return {
            "frame_type": "STANDARD_RETENTION",
            "ui_message": "Welcome back!",
            "ui_subtitle": "",
            "conversion_boost": 0.0,
            "psychological_trigger": "none",
            "cta_button": "Book Ride",
        }

    def _calculate_extra_fare(self, surge_multiplier: float) -> int:
        """
        Calculate extra fare amount for display (placeholder).
        """
        base_fare = 100  # Placeholder
        extra = int(base_fare * (surge_multiplier - 1.0))
        return extra

    def _calculate_wait_savings(self, wait_minutes: int) -> int:
        """
        Calculate savings for waiting (placeholder).
        """
        savings_per_minute = 3  # ₹3 per minute
        return wait_minutes * savings_per_minute
