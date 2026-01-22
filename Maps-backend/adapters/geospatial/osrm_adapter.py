"""
OSRM (Open Source Routing Machine) Adapter.

Self-hosted routing and distance calculation service.
"""

import httpx
from typing import Dict, Any
from domain.interfaces import IGeospatialService
from domain.entities import Location


class OSRMAdapter(IGeospatialService):
    """
    OSRM adapter for geospatial operations.
    
    Uses self-hosted OSRM instance for routing and distance calculations.
    """
    
    def __init__(self, base_url: str = "http://osrm:5000"):
        """
        Initialize OSRM adapter.
        
        Args:
            base_url: OSRM service URL
        """
        self.base_url = base_url.rstrip("/")
        self.client = httpx.AsyncClient(timeout=5.0)
    
    async def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate distance between two points using OSRM.
        
        Args:
            lat1: Origin latitude
            lon1: Origin longitude
            lat2: Destination latitude
            lon2: Destination longitude
            
        Returns:
            Distance in kilometers
        """
        try:
            import asyncio
            
            # OSRM route service
            url = f"{self.base_url}/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"
            params = {"overview": "false", "geometries": "geojson"}
            
            response = asyncio.run(self.client.get(url, params=params))
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("code") == "Ok" and data.get("routes"):
                # Distance is in meters, convert to km
                distance_m = data["routes"][0]["distance"]
                return distance_m / 1000.0
            
            # Fallback to Haversine if OSRM fails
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
        Calculate route between origin and destination using OSRM.
        
        Args:
            origin: Origin location
            destination: Destination location
            
        Returns:
            Route information including distance, duration, and geometry
        """
        try:
            url = f"{self.base_url}/route/v1/driving/{origin.lon},{origin.lat};{destination.lon},{destination.lat}"
            params = {"overview": "full", "geometries": "geojson"}
            
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get("code") == "Ok" and data.get("routes"):
                route = data["routes"][0]
                return {
                    "distance_km": route["distance"] / 1000.0,
                    "duration_seconds": route["duration"],
                    "geometry": route.get("geometry", {}),
                    "provider": "OSRM"
                }
            
            raise ValueError("No route found")
            
        except Exception as e:
            raise ValueError(f"OSRM route calculation failed: {e}")
    
    def ping(self) -> bool:
        """
        Check if OSRM service is available.
        
        Returns:
            True if available, False otherwise
        """
        try:
            import asyncio
            response = asyncio.run(self.client.get(f"{self.base_url}/health"))
            return response.status_code == 200
        except:
            return False
    
    @staticmethod
    def _haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calculate Haversine distance as fallback.
        
        Args:
            lat1: Origin latitude
            lon1: Origin longitude
            lat2: Destination latitude
            lon2: Destination longitude
            
        Returns:
            Distance in kilometers
        """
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

