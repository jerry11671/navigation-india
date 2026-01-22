"""
Entitlement Client - Safe-fail client for querying SubscriptionAgent.

Provides capability-based feature gating with automatic fallback to Basic.
"""

import httpx
from typing import Optional, Dict, Any
from datetime import datetime

from domain.entitlement_entities import UserEntitlements, SubscriptionTier, Capability
from shared.logger import logger


class EntitlementClient:
    """
    Client for querying SubscriptionAgent for entitlements.
    
    Implements safe-fail pattern: Defaults to Basic if agent unreachable.
    """
    
    def __init__(self, subscription_agent_url: str = "http://subscription:8000"):
        """
        Initialize EntitlementClient.
        
        Args:
            subscription_agent_url: URL of SubscriptionAgent service
        """
        self.subscription_agent_url = subscription_agent_url
        self.client = httpx.AsyncClient(timeout=2.0)  # 2 second timeout for safe-fail
    
    async def get_entitlements(self, user_id: str) -> UserEntitlements:
        """
        Get user entitlements from SubscriptionAgent.
        
        Safe-fail: Returns Basic entitlements if agent unreachable.
        
        Args:
            user_id: User identifier
            
        Returns:
            UserEntitlements (Basic if agent unreachable)
        """
        try:
            response = await self.client.get(
                f"{self.subscription_agent_url}/entitlements/{user_id}"
            )
            
            if response.status_code == 200:
                data = response.json()
                return UserEntitlements.from_dict(data)
            else:
                logger.warning(
                    f"SubscriptionAgent returned {response.status_code} for user {user_id}, "
                    "falling back to Basic"
                )
                return self._get_default_entitlements(user_id)
                
        except (httpx.TimeoutException, httpx.ConnectError) as e:
            logger.warning(
                f"SubscriptionAgent unreachable for user {user_id}: {e}, "
                "falling back to Basic (safe-fail)"
            )
            return self._get_default_entitlements(user_id)
        except Exception as e:
            logger.error(f"Error getting entitlements for user {user_id}: {e}")
            return self._get_default_entitlements(user_id)
    
    def _get_default_entitlements(self, user_id: str) -> UserEntitlements:
        """Get default Basic entitlements (safe-fail)."""
        return UserEntitlements(
            user_id=user_id,
            tier=SubscriptionTier.BASIC,
            capabilities={
                Capability.CAN_SELECT_LADY_DRIVER.value: False,
                Capability.EXTRA_CABIN_BAG_ALLOWED.value: False,
                Capability.MAX_BOOKING_WINDOW_HOURS.value: 2,
                Capability.ELITE_MATCH.value: False,
                Capability.PRIORITY_SUPPORT.value: False,
            },
            valid_until=datetime.utcnow().isoformat(),
            is_active=False
        )
    
    async def has_capability(self, user_id: str, capability: Capability) -> bool:
        """
        Check if user has a specific capability.
        
        Safe-fail: Returns False if agent unreachable.
        
        Args:
            user_id: User identifier
            capability: Capability to check
            
        Returns:
            True if user has capability, False otherwise
        """
        entitlements = await self.get_entitlements(user_id)
        return entitlements.has_capability(capability)
    
    async def get_capability_value(
        self,
        user_id: str,
        capability: Capability,
        default: Any = None
    ) -> Any:
        """
        Get capability value (for numeric capabilities).
        
        Safe-fail: Returns default if agent unreachable.
        
        Args:
            user_id: User identifier
            capability: Capability to get
            default: Default value if not found
            
        Returns:
            Capability value or default
        """
        entitlements = await self.get_entitlements(user_id)
        return entitlements.get_capability_value(capability, default)
    
    async def track_usage(self, user_id: str, capability: Capability):
        """
        Track feature usage for heatmap.
        
        Non-blocking: Fails silently if agent unreachable.
        
        Args:
            user_id: User identifier
            capability: Capability that was used
        """
        try:
            await self.client.post(
                f"{self.subscription_agent_url}/track-usage/{user_id}/{capability.value}",
                timeout=1.0
            )
        except Exception as e:
            logger.debug(f"Failed to track usage (non-critical): {e}")
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
