"""
Haversine Adapter - Pure Python distance calculation.

Fallback geospatial service using Haversine formula.
"""

import math
from typing import Dict, Any
from domain.interfaces import IGeospatialService
from domain.entities import Location


class HaversineAdapter(IGeospatialService):
    """
    Haversine adapter for geospatial operations.
    
    Pure Python implementation using Haversine formula.
    No external dependencies required.
    """
    
    def __init__(self):
        """Initialize Haversine adapter."""
        self.R = 6371.0  # Earth radius in km
    
    def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate distance between two points using Haversine formula.
        
        Args:
            lat1: Origin latitude
            lon1: Origin longitude
            lat2: Destination latitude
            lon2: Destination longitude
            
        Returns:
            Distance in kilometers
        """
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
        
        return self.R * c
    
    async def calculate_route(
        self,
        origin: Location,
        destination: Location
    ) -> Dict[str, Any]:
        """
        Calculate route between origin and destination.
        
        Note: Haversine only provides distance, not full routing.
        
        Args:
            origin: Origin location
            destination: Destination location
            
        Returns:
            Route information with distance only
        """
        distance_km = await self.calculate_distance(
            origin.lat, origin.lon,
            destination.lat, destination.lon
        )
        
        # Estimate duration (assuming average speed of 30 km/h in city)
        duration_seconds = (distance_km / 30.0) * 3600
        
        return {
            "distance_km": distance_km,
            "duration_seconds": duration_seconds,
            "geometry": None,
            "provider": "Haversine"
        }
    
    def ping(self) -> bool:
        """
        Check if service is available (always true for Haversine).
        
        Returns:
            True (always available)
        """
        return True

