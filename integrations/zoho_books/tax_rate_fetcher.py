"""
Zoho Books API v3 Tax Rate Fetcher
Implements daily caching with stale-while-revalidate strategy
Optimized to call API once per day maximum
"""

import os
import json
import logging
from datetime import datetime, date
from typing import Dict, Optional, List
from pathlib import Path
import httpx
import redis
from decimal import Decimal

logger = logging.getLogger(__name__)


class ZohoBooksTokenExpiredError(Exception):
    """Raised when OAuth token has expired (401 Unauthorized)"""
    pass


class ZohoBooksRateLimitError(Exception):
    """Raised when rate limit is exceeded (429 Too Many Requests)"""
    pass


class ZohoBooksTaxRateFetcher:
    """
    Fetches tax rates from Zoho Books API v3 with daily caching
    
    Caching Strategy: Stale-While-Revalidate
    - Check cache first
    - If data exists and is from today, return immediately (NO API call)
    - If data is stale (from previous day), fetch fresh data
    - Save response with current timestamp
    
    Rate Limiting: Maximum 1 API call per day
    """
    
    def __init__(
        self,
        organization_id: str,
        oauth_token: str,
        api_base_url: str = "https://books.zoho.com/api/v3",
        use_redis: bool = True,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        cache_file_path: Optional[str] = None
    ):
        """
        Initialize Zoho Books Tax Rate Fetcher
        
        Args:
            organization_id: Zoho Books Organization ID (mandatory for all v3 calls)
            oauth_token: OAuth 2.0 access token
            api_base_url: Zoho Books API base URL
            use_redis: Use Redis for caching (True) or JSON file (False)
            redis_host: Redis server host
            redis_port: Redis server port
            cache_file_path: Path to JSON cache file (if not using Redis)
        """
        self.organization_id = organization_id
        self.oauth_token = oauth_token
        self.api_base_url = api_base_url.rstrip('/')
        self.use_redis = use_redis
        
        # Initialize cache backend
        if use_redis:
            try:
                self.redis_client = redis.Redis(
                    host=redis_host,
                    port=redis_port,
                    decode_responses=True
                )
                # Test connection
                self.redis_client.ping()
                logger.info("Redis cache backend initialized")
            except (redis.ConnectionError, redis.TimeoutError) as e:
                logger.warning(f"Redis connection failed: {e}. Falling back to JSON file cache.")
                self.use_redis = False
        
        if not self.use_redis:
            # Fallback to JSON file
            if cache_file_path:
                self.cache_file = Path(cache_file_path)
            else:
                # Default to current directory
                self.cache_file = Path("zoho_books_tax_cache.json")
            
            # Ensure directory exists
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            logger.info(f"JSON file cache backend initialized: {self.cache_file}")
        
        # API endpoint
        self.tax_endpoint = f"{self.api_base_url}/settings/taxes"
    
    def _get_cache_key(self) -> str:
        """Generate cache key for Redis"""
        return f"zoho_books:taxes:{self.organization_id}:{date.today().isoformat()}"
    
    def _read_cache(self) -> Optional[Dict]:
        """
        Read tax data from cache
        Returns None if cache miss or stale data
        """
        try:
            if self.use_redis:
                # Redis cache
                cache_key = self._get_cache_key()
                cached_data = self.redis_client.get(cache_key)
                
                if cached_data:
                    logger.info(f"Cache HIT (Redis): {cache_key}")
                    return json.loads(cached_data)
                else:
                    logger.info(f"Cache MISS (Redis): {cache_key}")
                    return None
            
            else:
                # JSON file cache
                if not self.cache_file.exists():
                    logger.info("Cache MISS: File does not exist")
                    return None
                
                with open(self.cache_file, 'r') as f:
                    cached_data = json.load(f)
                
                # Check if data is from today
                last_fetched = cached_data.get('last_fetched_date')
                today = date.today().isoformat()
                
                if last_fetched == today:
                    logger.info(f"Cache HIT (JSON): Data from {last_fetched}")
                    return cached_data.get('tax_data')
                else:
                    logger.info(f"Cache STALE (JSON): Data from {last_fetched}, today is {today}")
                    return None
        
        except Exception as e:
            logger.error(f"Error reading cache: {e}", exc_info=True)
            return None
    
    def _write_cache(self, tax_data: Dict) -> None:
        """Write tax data to cache with current timestamp"""
        try:
            if self.use_redis:
                # Redis cache with 24-hour TTL
                cache_key = self._get_cache_key()
                self.redis_client.setex(
                    cache_key,
                    86400,  # 24 hours in seconds
                    json.dumps(tax_data)
                )
                logger.info(f"Cache WRITE (Redis): {cache_key}, TTL: 24h")
            
            else:
                # JSON file cache
                cache_data = {
                    'last_fetched_date': date.today().isoformat(),
                    'last_fetched_timestamp': datetime.utcnow().isoformat(),
                    'organization_id': self.organization_id,
                    'tax_data': tax_data
                }
                
                with open(self.cache_file, 'w') as f:
                    json.dump(cache_data, f, indent=2)
                
                logger.info(f"Cache WRITE (JSON): {self.cache_file}")
        
        except Exception as e:
            logger.error(f"Error writing cache: {e}", exc_info=True)
    
    async def fetch_tax_rates(self, force_refresh: bool = False) -> Dict:
        """
        Fetch tax rates from Zoho Books API v3
        
        Daily Caching Logic:
        1. Check cache first
        2. If cache exists and is from today → Return cached data (NO API call)
        3. If cache is stale or missing → Call API, cache response, return data
        
        Args:
            force_refresh: Force API call even if cache is valid
            
        Returns:
            Dictionary containing tax rates and metadata
            
        Raises:
            ZohoBooksTokenExpiredError: OAuth token expired (401)
            ZohoBooksRateLimitError: Rate limit exceeded (429)
            httpx.HTTPError: Other HTTP errors
        """
        
        # Step 1: Check cache (unless force refresh)
        if not force_refresh:
            cached_data = self._read_cache()
            if cached_data is not None:
                logger.info("Returning cached tax rates (NO API call made)")
                return cached_data
        
        # Step 2: Cache miss or force refresh - fetch from API
        logger.info(f"Fetching tax rates from Zoho Books API: {self.tax_endpoint}")
        
        headers = {
            "Authorization": f"Zoho-oauthtoken {self.oauth_token}",
            "Content-Type": "application/json"
        }
        
        params = {
            "organization_id": self.organization_id
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    self.tax_endpoint,
                    headers=headers,
                    params=params
                )
                
                # Handle specific HTTP status codes
                if response.status_code == 401:
                    # Token expired or invalid
                    logger.error("Zoho Books API returned 401 Unauthorized - Token expired")
                    raise ZohoBooksTokenExpiredError(
                        "OAuth token has expired or is invalid. Please refresh the token."
                    )
                
                elif response.status_code == 429:
                    # Rate limit exceeded
                    retry_after = response.headers.get('Retry-After', '3600')
                    logger.error(f"Zoho Books API rate limit exceeded. Retry after: {retry_after}s")
                    raise ZohoBooksRateLimitError(
                        f"Rate limit exceeded. Retry after {retry_after} seconds."
                    )
                
                elif response.status_code == 403:
                    # Forbidden - check organization_id
                    logger.error(
                        f"Zoho Books API returned 403 Forbidden. "
                        f"Check organization_id: {self.organization_id}"
                    )
                    raise httpx.HTTPStatusError(
                        f"Access forbidden. Verify organization_id is correct.",
                        request=response.request,
                        response=response
                    )
                
                # Raise for other HTTP errors
                response.raise_for_status()
                
                # Parse response
                response_data = response.json()
                
                # Zoho Books v3 response format:
                # {
                #   "code": 0,
                #   "message": "success",
                #   "taxes": [ ... ]
                # }
                
                if response_data.get('code') == 0:
                    tax_data = {
                        'taxes': response_data.get('taxes', []),
                        'fetched_at': datetime.utcnow().isoformat(),
                        'organization_id': self.organization_id,
                        'api_version': 'v3',
                        'total_taxes': len(response_data.get('taxes', []))
                    }
                    
                    # Step 3: Cache the response
                    self._write_cache(tax_data)
                    
                    logger.info(
                        f"Successfully fetched {tax_data['total_taxes']} tax rates from Zoho Books"
                    )
                    
                    return tax_data
                
                else:
                    # API returned error code
                    error_message = response_data.get('message', 'Unknown error')
                    logger.error(f"Zoho Books API error: {error_message}")
                    raise ValueError(f"API error: {error_message}")
        
        except httpx.TimeoutException:
            logger.error("Zoho Books API request timeout (30s)")
            raise
        
        except httpx.HTTPError as e:
            logger.error(f"HTTP error fetching tax rates: {e}", exc_info=True)
            raise
        
        except Exception as e:
            logger.error(f"Unexpected error fetching tax rates: {e}", exc_info=True)
            raise
    
    def get_tax_by_name(self, tax_name: str, fetch_if_needed: bool = True) -> Optional[Dict]:
        """
        Get specific tax by name from cache
        
        Args:
            tax_name: Name of the tax (e.g., "GST 18%", "IGST", etc.)
            fetch_if_needed: Fetch from API if cache is empty
            
        Returns:
            Tax details dictionary or None if not found
        """
        import asyncio
        
        cached_data = self._read_cache()
        
        if cached_data is None and fetch_if_needed:
            # Fetch from API
            cached_data = asyncio.run(self.fetch_tax_rates())
        
        if cached_data is None:
            return None
        
        # Search for tax by name
        for tax in cached_data.get('taxes', []):
            if tax.get('tax_name', '').lower() == tax_name.lower():
                return tax
        
        return None
    
    def get_all_taxes(self, fetch_if_needed: bool = True) -> List[Dict]:
        """
        Get all taxes from cache
        
        Args:
            fetch_if_needed: Fetch from API if cache is empty
            
        Returns:
            List of tax dictionaries
        """
        import asyncio
        
        cached_data = self._read_cache()
        
        if cached_data is None and fetch_if_needed:
            # Fetch from API
            cached_data = asyncio.run(self.fetch_tax_rates())
        
        if cached_data is None:
            return []
        
        return cached_data.get('taxes', [])
    
    def clear_cache(self) -> None:
        """Clear the tax rate cache (force refresh on next fetch)"""
        try:
            if self.use_redis:
                cache_key = self._get_cache_key()
                self.redis_client.delete(cache_key)
                logger.info(f"Redis cache cleared: {cache_key}")
            else:
                if self.cache_file.exists():
                    self.cache_file.unlink()
                    logger.info(f"JSON cache file deleted: {self.cache_file}")
        
        except Exception as e:
            logger.error(f"Error clearing cache: {e}", exc_info=True)


# Example usage
async def example_usage():
    """Example of how to use the ZohoBooksTaxRateFetcher"""
    
    # Configuration (from environment variables in production)
    organization_id = os.getenv("ZOHO_ORGANIZATION_ID", "YOUR_ORG_ID")
    oauth_token = os.getenv("ZOHO_OAUTH_TOKEN", "YOUR_OAUTH_TOKEN")
    
    # Initialize fetcher with Redis cache
    fetcher = ZohoBooksTaxRateFetcher(
        organization_id=organization_id,
        oauth_token=oauth_token,
        use_redis=True,
        redis_host="localhost",
        redis_port=6379
    )
    
    # Or initialize with JSON file cache
    # fetcher = ZohoBooksTaxRateFetcher(
    #     organization_id=organization_id,
    #     oauth_token=oauth_token,
    #     use_redis=False,
    #     cache_file_path="./cache/zoho_tax_rates.json"
    # )
    
    try:
        # First call - will fetch from API and cache
        print("=== First Call (API fetch expected) ===")
        tax_data = await fetcher.fetch_tax_rates()
        print(f"Total taxes: {tax_data['total_taxes']}")
        print(f"Fetched at: {tax_data['fetched_at']}")
        
        # Second call on same day - will return from cache (NO API call)
        print("\n=== Second Call (Cache hit expected) ===")
        tax_data_cached = await fetcher.fetch_tax_rates()
        print(f"Total taxes: {tax_data_cached['total_taxes']}")
        print("No API call was made - data returned from cache")
        
        # Get specific tax by name
        print("\n=== Get Specific Tax ===")
        gst_18 = fetcher.get_tax_by_name("GST 18%")
        if gst_18:
            print(f"Tax Name: {gst_18.get('tax_name')}")
            print(f"Tax Rate: {gst_18.get('tax_percentage')}%")
        
        # Get all taxes
        print("\n=== All Taxes ===")
        all_taxes = fetcher.get_all_taxes()
        for tax in all_taxes[:3]:  # Show first 3
            print(f"- {tax.get('tax_name')}: {tax.get('tax_percentage')}%")
    
    except ZohoBooksTokenExpiredError as e:
        print(f"ERROR: Token expired - {e}")
        print("Action required: Refresh OAuth token")
    
    except ZohoBooksRateLimitError as e:
        print(f"ERROR: Rate limit exceeded - {e}")
        print("Action required: Wait before retrying")
    
    except Exception as e:
        print(f"ERROR: {e}")


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_usage())
