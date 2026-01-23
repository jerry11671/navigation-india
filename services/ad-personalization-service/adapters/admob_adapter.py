"""
AdMob Adapter for Navigate India
Handles AdMob ad serving, tracking, and revenue reporting
"""
import os
import logging
from typing import Dict, Any, Optional
from datetime import datetime
import httpx
from prometheus_client import Counter, Histogram

logger = logging.getLogger(__name__)

# Prometheus metrics
admob_requests = Counter('admob_requests_total', 'Total AdMob ad requests', ['ad_type', 'platform'])
admob_impressions = Counter('admob_impressions_total', 'Total AdMob ad impressions', ['ad_type', 'platform'])
admob_revenue = Counter('admob_revenue_total', 'Total AdMob revenue in rupees', ['ad_type'])
admob_latency = Histogram('admob_request_duration_seconds', 'AdMob request duration')


class AdMobAdapter:
    """AdMob integration adapter for Navigate India"""
    
    def __init__(self):
        # iOS Customer App
        self.ios_app_id = os.getenv('ADMOB_IOS_APP_ID', 'ca-app-pub-1815914103006405~6497651542')
        self.ios_rewarded_id = os.getenv('ADMOB_IOS_REWARDED_ID', 'ca-app-pub-1815914103006405/8719833667')
        self.ios_interstitial_id = os.getenv('ADMOB_IOS_INTERSTITIAL_ID', 'ca-app-pub-1815914103006405/1943011634')
        self.ios_native_id = os.getenv('ADMOB_IOS_NATIVE_ID', 'ca-app-pub-1815914103006405/7003766622')
        self.ios_banner_id = os.getenv('ADMOB_IOS_BANNER_ID', 'ca-app-pub-1815914103006405/2465416509')
        
        # Android Customer App
        self.android_app_id = os.getenv('ADMOB_ANDROID_APP_ID', 'ca-app-pub-1815914103006405~7583502500')
        self.android_rewarded_id = os.getenv('ADMOB_ANDROID_REWARDED_ID', 'ca-app-pub-1815914103006405/3299986022')
        self.android_interstitial_id = os.getenv('ADMOB_ANDROID_INTERSTITIAL_ID', 'ca-app-pub-1815914103006405/1962853620')
        self.android_native_id = os.getenv('ADMOB_ANDROID_NATIVE_ID', 'ca-app-pub-1815914103006405/3994459904')
        self.android_banner_id = os.getenv('ADMOB_ANDROID_BANNER_ID', 'ca-app-pub-1815914103006405/8360741016')
        
        # Publisher ID
        self.publisher_id = os.getenv('ADMOB_PUBLISHER_ID', 'pub-1815914103006405')
        
        # Performance targets
        self.target_ecpm = int(os.getenv('ADMOB_TARGET_eCPM', '1500'))  # Rupees
        self.min_fill_rate = int(os.getenv('ADMOB_MIN_FILL_RATE', '85'))  # Percentage
        
        self.client = httpx.AsyncClient(timeout=5.0)
        
        logger.info(f"✅ AdMob adapter initialized - Publisher: {self.publisher_id}")
    
    def get_ad_unit_id(self, ad_type: str, platform: str) -> str:
        """Get ad unit ID for specific type and platform"""
        platform_lower = platform.lower()
        ad_type_lower = ad_type.lower()
        
        if platform_lower == 'ios':
            mapping = {
                'rewarded': self.ios_rewarded_id,
                'interstitial': self.ios_interstitial_id,
                'native': self.ios_native_id,
                'banner': self.ios_banner_id,
            }
        elif platform_lower == 'android':
            mapping = {
                'rewarded': self.android_rewarded_id,
                'interstitial': self.android_interstitial_id,
                'native': self.android_native_id,
                'banner': self.android_banner_id,
            }
        else:
            raise ValueError(f"Unknown platform: {platform}")
        
        return mapping.get(ad_type_lower, '')
    
    async def request_ad(
        self,
        ad_type: str,
        platform: str,
        user_id: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Request ad from AdMob
        
        Args:
            ad_type: 'rewarded', 'interstitial', 'native', or 'banner'
            platform: 'ios' or 'android'
            user_id: Navigate user ID
            context: Additional context (location, user preferences, etc.)
        
        Returns:
            Ad response with unit ID and metadata
        """
        admob_requests.labels(ad_type=ad_type, platform=platform).inc()
        
        ad_unit_id = self.get_ad_unit_id(ad_type, platform)
        
        if not ad_unit_id:
            logger.warning(f"⚠️ No ad unit ID for {ad_type} on {platform}")
            return {
                'success': False,
                'error': 'Ad unit not configured',
                'network': 'admob',
            }
        
        # AdMob ads are served client-side, so we just return the ad unit ID
        # Actual ad request happens in the Flutter app
        response = {
            'success': True,
            'network': 'admob',
            'ad_unit_id': ad_unit_id,
            'ad_type': ad_type,
            'platform': platform,
            'timestamp': datetime.utcnow().isoformat(),
            'metadata': {
                'publisher_id': self.publisher_id,
                'user_id': user_id,
                'context': context,
            }
        }
        
        logger.info(f"✅ AdMob ad requested: {ad_type} on {platform}")
        return response
    
    async def track_impression(
        self,
        ad_unit_id: str,
        ad_type: str,
        platform: str,
        user_id: str,
        estimated_revenue: float = None
    ):
        """
        Track ad impression
        
        Args:
            ad_unit_id: AdMob ad unit ID
            ad_type: Ad format
            platform: ios/android
            user_id: User who saw the ad
            estimated_revenue: Estimated revenue in rupees (optional)
        """
        admob_impressions.labels(ad_type=ad_type, platform=platform).inc()
        
        # Estimate revenue if not provided
        if estimated_revenue is None:
            # Average eCPM estimates (in rupees)
            ecpm_estimates = {
                'rewarded': 1500,      # ₹1.50 per view
                'interstitial': 800,   # ₹0.80 per view
                'native': 500,         # ₹0.50 per view
                'banner': 100,         # ₹0.10 per view
            }
            estimated_revenue = ecpm_estimates.get(ad_type.lower(), 100) / 1000
        
        admob_revenue.labels(ad_type=ad_type).inc(estimated_revenue)
        
        logger.info(
            f"📊 AdMob impression tracked: {ad_type} | "
            f"Platform: {platform} | Revenue: ₹{estimated_revenue:.2f}"
        )
    
    async def track_click(self, ad_unit_id: str, user_id: str):
        """Track ad click"""
        logger.info(f"👆 AdMob click tracked: {ad_unit_id} by user {user_id}")
    
    async def get_performance_stats(self) -> Dict[str, Any]:
        """Get AdMob performance statistics"""
        # In production, this would query AdMob reporting API
        # For now, return estimated stats based on metrics
        
        return {
            'network': 'admob',
            'status': 'active',
            'ios_configured': bool(self.ios_app_id),
            'android_configured': bool(self.android_app_id),
            'target_ecpm': self.target_ecpm,
            'min_fill_rate': self.min_fill_rate,
            'ad_units': {
                'ios': {
                    'rewarded': self.ios_rewarded_id,
                    'interstitial': self.ios_interstitial_id,
                    'native': self.ios_native_id,
                    'banner': self.ios_banner_id,
                },
                'android': {
                    'rewarded': self.android_rewarded_id or 'Not configured',
                    'interstitial': self.android_interstitial_id or 'Not configured',
                    'native': self.android_native_id or 'Not configured',
                    'banner': self.android_banner_id or 'Not configured',
                }
            }
        }
    
    async def health_check(self) -> bool:
        """Check if AdMob is properly configured"""
        ios_ok = all([
            self.ios_app_id,
            self.ios_rewarded_id,
            self.ios_interstitial_id,
            self.ios_native_id,
            self.ios_banner_id,
        ])
        
        # Android is optional for now
        return ios_ok
    
    async def close(self):
        """Close HTTP client"""
        await self.client.aclose()
