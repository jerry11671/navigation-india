"""
Geographic utilities for extracting location hierarchy from coordinates.

Provides functions to extract state, city, and neighborhood from coordinates
for use in geographic metrics.
"""

from typing import Dict, Optional, Tuple
import os


# ============================================================================
# Geographic Data (Can be replaced with external geocoding service)
# ============================================================================

# Sample geographic boundaries (in production, use a geocoding service)
CITY_BOUNDARIES = {
    "California": {
        "San Francisco": {
            "bounds": {"lat_min": 37.7, "lat_max": 37.8, "lon_min": -122.5, "lon_max": -122.4},
            "neighborhoods": {
                "Mission District": {"lat": 37.7599, "lon": -122.4148},
                "Downtown": {"lat": 37.7749, "lon": -122.4194},
                "SOMA": {"lat": 37.7749, "lon": -122.4094},
                "Financial District": {"lat": 37.7946, "lon": -122.3998},
                "Castro": {"lat": 37.7609, "lon": -122.4350}
            }
        },
        "Los Angeles": {
            "bounds": {"lat_min": 34.0, "lat_max": 34.1, "lon_min": -118.3, "lon_max": -118.2},
            "neighborhoods": {
                "Hollywood": {"lat": 34.0928, "lon": -118.3287},
                "Downtown LA": {"lat": 34.0522, "lon": -118.2437},
                "Beverly Hills": {"lat": 34.0736, "lon": -118.4004},
                "Santa Monica": {"lat": 34.0195, "lon": -118.4912},
                "Venice": {"lat": 34.0522, "lon": -118.4695}
            }
        },
        "San Diego": {
            "bounds": {"lat_min": 32.7, "lat_max": 32.8, "lon_min": -117.2, "lon_max": -117.1},
            "neighborhoods": {
                "Downtown": {"lat": 32.7157, "lon": -117.1611},
                "La Jolla": {"lat": 32.8328, "lon": -117.2713},
                "Gaslamp Quarter": {"lat": 32.7100, "lon": -117.1600}
            }
        }
    },
    "New York": {
        "New York City": {
            "bounds": {"lat_min": 40.7, "lat_max": 40.8, "lon_min": -74.0, "lon_max": -73.9},
            "neighborhoods": {
                "Manhattan": {"lat": 40.7831, "lon": -73.9712},
                "Brooklyn": {"lat": 40.6782, "lon": -73.9442},
                "Queens": {"lat": 40.7282, "lon": -73.7949},
                "Bronx": {"lat": 40.8448, "lon": -73.8648}
            }
        }
    },
    "Texas": {
        "Austin": {
            "bounds": {"lat_min": 30.2, "lat_max": 30.3, "lon_min": -97.8, "lon_max": -97.7},
            "neighborhoods": {
                "Downtown": {"lat": 30.2672, "lon": -97.7431},
                "South Austin": {"lat": 30.2500, "lon": -97.7500}
            }
        },
        "Dallas": {
            "bounds": {"lat_min": 32.7, "lat_max": 32.8, "lon_min": -96.8, "lon_max": -96.7},
            "neighborhoods": {
                "Downtown": {"lat": 32.7767, "lon": -96.7970},
                "Uptown": {"lat": 32.8014, "lon": -96.7970}
            }
        }
    }
}


# ============================================================================
# Geographic Extraction Functions
# ============================================================================

def get_location_hierarchy(lat: float, lon: float) -> Dict[str, str]:
    """
    Extract state, city, and neighborhood from coordinates.
    
    In production, this should use a geocoding service (e.g., Google Maps API,
    OpenStreetMap Nominatim, or a local geocoding database).
    
    Args:
        lat: Latitude
        lon: Longitude
        
    Returns:
        Dictionary with 'state', 'city', and 'neighborhood' keys
    """
    # Simple boundary check (in production, use proper geocoding)
    for state, cities in CITY_BOUNDARIES.items():
        for city, data in cities.items():
            bounds = data["bounds"]
            if (bounds["lat_min"] <= lat <= bounds["lat_max"] and
                bounds["lon_min"] <= lon <= bounds["lon_max"]):
                
                # Find nearest neighborhood
                neighborhood = find_nearest_neighborhood(
                    lat, lon, data["neighborhoods"]
                )
                
                return {
                    "state": state,
                    "city": city,
                    "neighborhood": neighborhood
                }
    
    # Default fallback
    return {
        "state": "Unknown",
        "city": "Unknown",
        "neighborhood": "Unknown"
    }


def find_nearest_neighborhood(
    lat: float,
    lon: float,
    neighborhoods: Dict[str, Dict[str, float]]
) -> str:
    """
    Find the nearest neighborhood to given coordinates.
    
    Args:
        lat: Latitude
        lon: Longitude
        neighborhoods: Dictionary of neighborhood coordinates
        
    Returns:
        Nearest neighborhood name
    """
    min_distance = float('inf')
    nearest = "Unknown"
    
    for name, coords in neighborhoods.items():
        # Simple Euclidean distance (in production, use Haversine)
        distance = ((lat - coords["lat"]) ** 2 + (lon - coords["lon"]) ** 2) ** 0.5
        if distance < min_distance:
            min_distance = distance
            nearest = name
    
    return nearest


def get_hour_of_day(timestamp: Optional[str] = None) -> float:
    """
    Get hour of day as float for booking timestamp metric.
    
    Args:
        timestamp: ISO format timestamp string (optional, defaults to now)
        
    Returns:
        Hour of day as float (0.0-23.99, e.g., 8.5 = 8:30 AM)
    """
    from datetime import datetime
    
    if timestamp:
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    else:
        dt = datetime.utcnow()
    
    hour = dt.hour
    minute = dt.minute
    second = dt.second
    
    # Convert to float hour (e.g., 8:30:00 = 8.5)
    return hour + (minute / 60.0) + (second / 3600.0)


# ============================================================================
# Integration Helper
# ============================================================================

def record_geographic_metrics(
    pickup_lat: float,
    pickup_lon: float,
    status: str,
    booking_timestamp: Optional[str] = None
):
    """
    Helper function to record all geographic metrics for a ride request.
    
    Args:
        pickup_lat: Pickup latitude
        pickup_lon: Pickup longitude
        status: Ride status (e.g., 'OPEN', 'BOOKED', 'CANCELLED')
        booking_timestamp: Optional booking timestamp for rush hour analysis
    """
    from shared.metrics import MetricsFactory
    
    # Extract location hierarchy
    location = get_location_hierarchy(pickup_lat, pickup_lon)
    
    # Record ride request
    MetricsFactory.record_ride_request(
        state=location["state"],
        city=location["city"],
        neighborhood=location["neighborhood"],
        status=status
    )
    
    # Record booking timestamp if provided
    if booking_timestamp and status == "BOOKED":
        hour_of_day = get_hour_of_day(booking_timestamp)
        MetricsFactory.record_booking_timestamp(
            state=location["state"],
            city=location["city"],
            neighborhood=location["neighborhood"],
            hour_of_day=hour_of_day
        )
