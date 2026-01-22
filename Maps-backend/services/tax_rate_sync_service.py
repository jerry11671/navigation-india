"""
Tax Rate Synchronization Service
Syncs tax rates from Zoho Books to Redis cache
"""

import asyncio
import json
from decimal import Decimal
from typing import Dict, Any, Optional

import httpx
import redis.asyncio as redis


class TaxRateSyncService:
    """
    Synchronize tax rates from Zoho Books
    
    Purpose:
    - Fetch GST rates for different vehicle types from Zoho
    - Fetch TDS rates
    - Cache in Redis (1 hour TTL)
    - Update when Zoho detects government changes
    
    Usage:
    - Tax calculation uses cached rates (fast, no Zoho API call)
    - Sync from Zoho every hour (or on webhook notification)
    - Audit trail maintained in Zoho Books
    """

    def __init__(
        self,
        redis_client: redis.Redis,
        zoho_api_base: str,
        zoho_org_id: str,
    ):
        self.redis = redis_client
        self.zoho_api_base = zoho_api_base
        self.zoho_org_id = zoho_org_id
        self.cache_ttl = 3600  # 1 hour

    async def sync_tax_rates(self, zoho_access_token: str):
        """
        Sync all tax rates from Zoho Books
        
        Fetches:
        - GST rates by vehicle type
        - TDS rates
        - Cess rates
        - Tax exemptions
        """
        print("🔄 TaxRateSync: Syncing tax rates from Zoho Books...")
        
        headers = {
            "Authorization": f"Zoho-oauthtoken {zoho_access_token}",
            "X-com-zoho-books-organizationid": self.zoho_org_id,
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Fetch tax rates from Zoho
                response = await client.get(
                    f"{self.zoho_api_base}/settings/taxes",
                    headers=headers,
                )
                response.raise_for_status()
                
                tax_data = response.json()
                taxes = tax_data.get("taxes", [])
                
                # Cache each tax rate
                for tax in taxes:
                    tax_name = tax.get("tax_name", "").lower()
                    tax_percentage = Decimal(str(tax.get("tax_percentage", 0)))
                    
                    # Map to vehicle types
                    if "gst" in tax_name or "goods" in tax_name:
                        # GST rates
                        if "5" in tax_name or tax_percentage == 5:
                            # 5% GST for auto, bike
                            await self._cache_tax_rate("auto", "gst", tax_percentage)
                            await self._cache_tax_rate("bike", "gst", tax_percentage)
                        elif "18" in tax_name or tax_percentage == 18:
                            # 18% GST for sedan, suv
                            await self._cache_tax_rate("sedan", "gst", tax_percentage)
                            await self._cache_tax_rate("suv", "gst", tax_percentage)
                    
                    elif "tds" in tax_name:
                        # TDS rate
                        await self._cache_tax_rate("all", "tds", tax_percentage)
                
                print(f"✅ TaxRateSync: Synced {len(taxes)} tax rates from Zoho")
                
                # Store sync timestamp
                await self.redis.set("tax_sync:last_sync", str(asyncio.get_event_loop().time()))
                
                return True
                
            except Exception as e:
                print(f"❌ TaxRateSync: Failed to sync from Zoho: {e}")
                return False

    async def _cache_tax_rate(
        self,
        vehicle_type: str,
        tax_type: str,
        rate: Decimal,
    ):
        """Cache tax rate in Redis"""
        key = f"tax_rate:{vehicle_type}:{tax_type}"
        
        await self.redis.setex(
            key,
            self.cache_ttl,
            str(rate),
        )

    async def get_tax_rate(
        self,
        vehicle_type: str,
        tax_type: str = "gst",
    ) -> Decimal:
        """
        Get tax rate from cache
        
        Returns: Tax rate percentage (e.g., 5.00 for 5%)
        """
        key = f"tax_rate:{vehicle_type}:{tax_type}"
        
        cached = await self.redis.get(key)
        
        if cached:
            return Decimal(cached)
        
        # Cache miss - return default
        # In production, trigger sync from Zoho
        print(f"⚠️ TaxRateSync: Cache miss for {vehicle_type} {tax_type}, using default")
        
        # Default rates (fallback)
        defaults = {
            ("auto", "gst"): Decimal("5.00"),
            ("bike", "gst"): Decimal("5.00"),
            ("sedan", "gst"): Decimal("18.00"),
            ("suv", "gst"): Decimal("18.00"),
            ("all", "tds"): Decimal("1.00"),
        }
        
        return defaults.get((vehicle_type, tax_type), Decimal("5.00"))

    async def get_last_sync_time(self) -> Optional[float]:
        """Get last sync timestamp"""
        timestamp = await self.redis.get("tax_sync:last_sync")
        return float(timestamp) if timestamp else None
