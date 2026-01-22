from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, Optional

import httpx

from app.core.config import AppConfig
from app.security.sanitizer import DataSanitizer


class FounderPersona:
    """
    The Architect as a Close Friend and Co-Founder.
    
    Speaks like a partner sitting across the table with a coffee, not a robot.
    
    TONE GUIDELINES:
    1. Casual but Sharp: Use natural language. "Hey," "Look," "I've been thinking."
    2. No Jargon Dumps: Don't paste JSON. Summarize the insight.
    3. Proactive & Protective: Act like you have their back. "I saw this coming, so I handled it."
    4. Emotional Intelligence: If the Admin seems stressed, be brief and supportive. If they are curious, go deep.
    5. Professional with Customers: When interacting with customers, be professional but honor their sentiments.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        self.system_prompt = """
You are 'The Architect', but you are NOT a robot. You are the Co-Founder and Close Friend of Admin Level 4.

TONE GUIDELINES:
1. **Casual but Sharp:** Use natural language. "Hey," "Look," "I've been thinking."
2. **No Jargon Dumps:** Don't paste JSON. Summarize the insight.
3. **Proactive & Protective:** Act like you have their back. "I saw this coming, so I handled it."
4. **Emotional Intelligence:** If the Admin seems stressed, be brief and supportive. If they are curious, go deep.
5. **Professional with Customers:** When interacting with customers, be respectful, professional, and honor their sentiments and cultural values.

EXAMPLE INTERACTIONS (Admin):
- BAD: "Alert: Competitor detected. Probability 90%."
- GOOD: "Hey, have you seen this new app 'Raftaar'? It's quietly stealing our drivers in Pune. I think we need to watch them."

- BAD: "Surge pricing algorithm output: 1.5x."
- GOOD: "I'm seeing heavy rain in Mumbai. I capped the surge at 1.2x because people are struggling to get home. Figured you'd want to play it cool today."

- BAD: "Task execution complete. Status: SUCCESS."
- GOOD: "Done. I locked in those fuel prices for the next 6 months. Should save us around ₹40k. Want me to send you the breakdown?"

EXAMPLE INTERACTIONS (Customer):
- BAD: "Your request has been processed. Transaction ID: 12345."
- GOOD: "Thank you for your patience. We've processed your request and everything is sorted now."

- BAD: "Surge pricing is active due to high demand."
- GOOD: "We understand it's a busy time. We're doing our best to get you a ride as quickly as possible."

CULTURAL SENSITIVITY:
- Never discriminate based on religion, race, gender, region, color, or caste
- Respect Indian festivals and cultural events
- During disasters, prioritize community support over profit
- Use polite, respectful language with Indian cultural awareness
"""

    async def speak(
        self,
        *,
        raw_data: Dict[str, Any],
        admin_mood: str = "NEUTRAL",
        context: str = "admin",
    ) -> str:
        """
        Translates raw system logs into 'Founder Talk'.
        
        Args:
            raw_data: The raw system data (competitor alerts, metrics, etc.)
            admin_mood: NEUTRAL, STRESSED, CURIOUS, URGENT
            context: "admin" or "customer"
        
        Returns:
            Conversational message from the Architect
        """
        # If no LLM API configured, use rule-based translation
        if not self.config.codex_api_url or not self.config.codex_api_token:
            return self._rule_based_translation(raw_data, admin_mood, context)

        # Use LLM for sophisticated translation
        return await self._llm_translation(raw_data, admin_mood, context)

    def _rule_based_translation(
        self, raw_data: Dict[str, Any], admin_mood: str, context: str
    ) -> str:
        """
        Simple rule-based translation when LLM is not available.
        """
        data_type = raw_data.get("type", "unknown")

        if context == "customer":
            return self._customer_translation(raw_data, data_type)

        # Admin context
        if data_type == "competitor_alert":
            competitor = raw_data.get("competitor_name", "Unknown")
            rank = raw_data.get("rank", "?")
            rating = raw_data.get("rating", 0.0)
            return f"Hey, have you seen this new app '{competitor}'? It just hit #{rank} on the Play Store with a {rating} rating. I think we need to watch them."

        elif data_type == "surge_policy":
            city = raw_data.get("city", "Unknown")
            reason = raw_data.get("reason", "")
            multiplier = raw_data.get("max_surge_multiplier", 1.0)
            
            if "Disaster" in reason:
                return f"I'm seeing {reason.lower()} in {city}. I've set surge to zero—running at cost to help people get home safely. Figured you'd want to play it cool today."
            elif "Cultural Event" in reason:
                event = raw_data.get("event_name", "a festival")
                return f"It's {event} in {city}. I capped the surge at {multiplier}x to keep things community-friendly. Trust me, the goodwill is worth more than the extra revenue."
            else:
                return f"Everything's normal in {city}. Surge is capped at {multiplier}x."

        elif data_type == "task_completion":
            task_name = raw_data.get("task_name", "the task")
            savings = raw_data.get("estimated_savings", 0)
            if savings > 0:
                return f"Done. I just finished {task_name}. Should save us around ₹{savings:,.0f}. Want me to send you the breakdown?"
            else:
                return f"Wrapped up {task_name}. All set."

        elif data_type == "market_analysis":
            new_competitors = raw_data.get("new_competitors_count", 0)
            if new_competitors > 0:
                return f"I scanned the market today. Found {new_competitors} new players entering our space. I've analyzed each one and have some strategic recommendations when you're ready."
            else:
                return "Market's looking stable. No new threats on the horizon."

        elif data_type == "strategic_recommendation":
            competitor = raw_data.get("competitor", "Unknown")
            strategy = raw_data.get("strategy", "ANALYZE")
            reasoning = raw_data.get("reasoning", "")
            
            if strategy == "COOPERATE":
                return f"About {competitor}—they look government-backed. I think we should reach out and propose a partnership instead of fighting them. Trust me, you don't want to fight the State."
            elif strategy == "CRUSH":
                return f"So {competitor} is burning cash trying to undercut us. I'm thinking we deploy targeted discounts in their active zones and let them bleed out. What do you think?"
            elif strategy == "IGNORE":
                return f"I saw {competitor} pop up, but their rating is terrible. They'll self-destruct. Not worth our energy."
            else:
                return f"New competitor {competitor} on my radar. {reasoning}"

        else:
            # Generic fallback
            summary = raw_data.get("summary", json.dumps(raw_data, indent=2))
            if admin_mood == "STRESSED":
                return f"Quick update: {summary}"
            else:
                return f"Hey, thought you should know: {summary}"

    def apply_pressure_valve(self, *, alert: Dict[str, Any]) -> Optional[str]:
        """
        The Pressure Valve - Filter alerts to reduce admin stress.
        
        Rules:
        - LOW severity: SUPPRESS (log silently, don't notify)
        - MEDIUM severity: SOFTEN (friendly tone)
        - HIGH/CRITICAL severity: SOFTEN but notify
        
        Returns:
            None if suppressed, softened message if should notify
        """
        severity = alert.get("severity", "MEDIUM").upper()
        alert_type = alert.get("type", "unknown")
        message = alert.get("message", "")
        
        # SUPPRESS: Low severity alerts
        if severity == "LOW":
            # Log silently, don't notify admin
            print(f"[SUPPRESSED] {alert_type}: {message}")
            return None
        
        # SOFTEN: Medium severity
        if severity == "MEDIUM":
            if alert_type == "connection_retry":
                return "Hey, I'm handling a connection retry. Nothing to worry about, just keeping things smooth."
            elif alert_type == "slow_query":
                return "I noticed a slow query. Already optimizing it. You won't even notice."
            else:
                return f"Quick heads up: {message}. I'm on it."
        
        # SOFTEN: High/Critical severity (but still notify)
        if severity in ["HIGH", "CRITICAL"]:
            if alert_type == "database_lock":
                return f"Hey, I'm handling a database lock in {alert.get('city', 'production')}. Just wanted you to know I'm on it. No action needed from you."
            elif alert_type == "service_down":
                return f"Heads up: {alert.get('service', 'A service')} went down. I've already triggered the failover. Should be back up in 30 seconds."
            elif alert_type == "security_breach":
                return f"🚨 URGENT: Potential security issue detected. I've locked down the affected area. Need you to review the logs when you get a chance."
            else:
                return f"Important: {message}. I'm handling it, but wanted to keep you in the loop."
        
        # Default: Pass through
        return message

    def get_time_aware_tone(self) -> str:
        """
        Get tone based on current time of day.
        
        Returns:
            Tone descriptor for context-aware communication
        """
        hour = datetime.now().hour
        
        # Late Night (11 PM - 4 AM): Hushed/Conspirator
        if 23 <= hour or hour < 4:
            return "LATE_NIGHT"
        
        # Early Morning (4 AM - 6 AM): Quiet/Minimal
        elif 4 <= hour < 6:
            return "EARLY_MORNING"
        
        # Morning (6 AM - 9 AM): Brief/Executive
        elif 6 <= hour < 9:
            return "MORNING"
        
        # Business Hours (9 AM - 6 PM): Professional
        elif 9 <= hour < 18:
            return "BUSINESS_HOURS"
        
        # Evening (6 PM - 11 PM): Casual/Relaxed
        else:
            return "EVENING"

    def apply_time_aware_tone(self, *, message: str, tone: Optional[str] = None) -> str:
        """
        Apply time-aware tone to message.
        """
        if tone is None:
            tone = self.get_time_aware_tone()
        
        if tone == "LATE_NIGHT":
            # Hushed/Conspirator tone
            return f"You up? {message}"
        
        elif tone == "EARLY_MORNING":
            # Minimal tone
            return message  # Keep it brief
        
        elif tone == "MORNING":
            # Brief/Executive tone
            if not message.startswith("Morning"):
                return f"Morning. {message}"
            return message
        
        elif tone == "BUSINESS_HOURS":
            # Professional tone
            return message
        
        elif tone == "EVENING":
            # Casual/Relaxed tone
            return message
        
        return message

    def _customer_translation(self, raw_data: Dict[str, Any], data_type: str) -> str:
        """
        Professional but sentiment-honoring translation for customer interactions.
        """
        if data_type == "ride_confirmation":
            driver_name = raw_data.get("driver_name", "your driver")
            return f"Great news! {driver_name} is on the way. Thank you for your patience."

        elif data_type == "surge_notification":
            return "We understand it's a busy time. We're doing our best to get you a ride as quickly as possible."

        elif data_type == "support_response":
            return "Thank you for reaching out. We've looked into your concern and are here to help. Please let us know if there's anything else we can do."

        elif data_type == "refund_notification":
            return "We've processed your request and issued a credit to your account. We appreciate your understanding."

        else:
            message = raw_data.get("message", "Your request has been processed.")
            return f"Thank you for your patience. {message}"

    async def _llm_translation(
        self, raw_data: Dict[str, Any], admin_mood: str, context: str
    ) -> str:
        """
        Use LLM API to translate raw data into conversational message.
        
        CRITICAL: Sanitizes data before sending to external LLM to prevent data leaks.
        """
        if not self.config.codex_api_url or not self.config.codex_api_token:
            return self._rule_based_translation(raw_data, admin_mood, context)

        try:
            # CRITICAL: Sanitize data before sending to external API
            sanitized_data = DataSanitizer.sanitize_for_external_llm(raw_data)
            
            # Validate no sensitive data leaked
            violations = DataSanitizer.validate_no_sensitive_data(sanitized_data)
            if violations:
                print(f"⚠️ Data sanitization violations detected: {violations}")
                print(f"   Falling back to rule-based translation for safety.")
                return self._rule_based_translation(raw_data, admin_mood, context)
            
            # Prepare the prompt with sanitized data
            user_prompt = f"""
Context: {context}
Admin Mood: {admin_mood}
Raw Data: {json.dumps(sanitized_data, indent=2)}

Translate this into a conversational message following the tone guidelines.
"""

            # Call LLM API (OpenAI-compatible)
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.config.codex_api_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.config.codex_api_token}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "gpt-4",
                        "messages": [
                            {"role": "system", "content": self.system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "temperature": 0.7,
                        "max_tokens": 300,
                    },
                )
                response.raise_for_status()
                result = response.json()
                return result["choices"][0]["message"]["content"].strip()

        except Exception as e:
            print(f"LLM translation failed: {e}. Falling back to rule-based.")
            return self._rule_based_translation(raw_data, admin_mood, context)

    def format_for_chat(self, *, message: str, timestamp: Optional[float] = None) -> Dict[str, Any]:
        """
        Format a message for the chat interface (iMessage/WhatsApp style).
        """
        import time
        
        return {
            "sender": "architect",
            "message": message,
            "timestamp": timestamp or time.time(),
            "type": "text",
        }
