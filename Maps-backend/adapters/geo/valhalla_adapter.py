"""
Valhalla Geospatial Engine Adapter.

Alternative routing engine for high-performance geospatial operations.
"""

import httpx
from typing import Dict, Any
from domain.interfaces import IGeoEngine
from domain.entities import Location


class ValhallaAdapter(IGeoEngine):
    """
    Valhalla adapter for geospatial operations.
    
    High-performance routing engine with async connection pooling.
    """
    
    def __init__(self, base_url: str = "http://valhalla:8002"):
        """
        Initialize Valhalla adapter.
        
        Args:
            base_url: Valhalla service URL
        """
        self.base_url = base_url.rstrip("/")
        # Use async client with connection pooling
        self.client = httpx.AsyncClient(
            timeout=5.0,
            limits=httpx.Limits(max_connections=1000, max_keepalive_connections=100)
        )
        self._latency_cache: Dict[str, float] = {}
    
    async def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate distance using Valhalla.
        
        Args:
            lat1: Origin latitude
            lon1: Origin longitude
            lat2: Destination latitude
            lon2: Destination longitude
            
        Returns:
            Distance in kilometers
        """
        try:
            # Valhalla route service
            url = f"{self.base_url}/route"
            payload = {
                "locations": [
                    {"lat": lat1, "lon": lon1},
                    {"lat": lat2, "lon": lon2}
                ],
                "costing": "auto",
                "directions_options": {"units": "kilometers"}
            }
            
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("trip") and data["trip"].get("summary"):
                distance_km = data["trip"]["summary"].get("length", 0)
                return distance_km
            
            # Fallback to Haversine
            return self._haversine_distance(lat1, lon1, lat2, lon2)
            
        except Exception:
            # Fallback to Haversine on error
            return self._haversine_distance(lat1, lon1, lat2, lon2)
    
    async def calculate_route(
        self,
        origin: Location,
        destination: Location
    ) -> Dict[str, Any]:
        """
        Calculate route using Valhalla.
        
        Args:
            origin: Origin location
            destination: Destination location
            
        Returns:
            Route information
        """
        try:
            url = f"{self.base_url}/route"
            payload = {
                "locations": [
                    {"lat": origin.lat, "lon": origin.lon},
                    {"lat": destination.lat, "lon": destination.lon}
                ],
                "costing": "auto",
                "directions_options": {"units": "kilometers"}
            }
            
            response = await self.client.post(url, json=payload)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("trip"):
                trip = data["trip"]
                summary = trip.get("summary", {})
                return {
                    "distance_km": summary.get("length", 0),
                    "duration_seconds": summary.get("time", 0),
                    "geometry": trip.get("shape", []),
                    "provider": "Valhalla"
                }
            
            raise ValueError("No route found")
            
        except Exception as e:
            raise ValueError(f"Valhalla route calculation failed: {e}")
    
    async def ping(self) -> bool:
        """Check if Valhalla is available."""
        try:
            response = await self.client.get(f"{self.base_url}/status", timeout=2.0)
            return response.status_code == 200
        except:
            return False
    
    async def get_latency(self) -> float:
        """
        Get current latency in milliseconds.
        
        Returns:
            Latency in milliseconds
        """
        import time
        
        try:
            start = time.time()
            await self.client.get(f"{self.base_url}/status", timeout=2.0)
            latency_ms = (time.time() - start) * 1000
            return latency_ms
        except:
            return float('inf')
    
    @staticmethod
    def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calculate Haversine distance as fallback."""
        import math
        
        R = 6371.0  # Earth radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (
            math.sin(delta_lat / 2) ** 2 +
            math.cos(lat1_rad) * math.cos(lat2_rad) *
            math.sin(delta_lon / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        return R * c

