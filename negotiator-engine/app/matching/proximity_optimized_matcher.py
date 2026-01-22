"""
Proximity-Optimized Driver Matching - O(log n) Complexity
Prioritizes nearby drivers while considering bid quality

Theory: Geospatial index (R-tree) + weighted scoring
"""

import heapq
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class MatchCandidate:
    """Driver match candidate with proximity weighting"""
    driver_id: str
    distance_km: float
    eta_min: float
    bid_price: float
    proximity_score: float
    quality_score: float
    final_score: float


class ProximityOptimizedMatcher:
    """
    O(log n) driver matching with proximity priority
    
    Algorithm:
    1. Geo query (R-tree): O(log n) - finds drivers within radius
    2. Heap selection: O(k log k) where k=10 - maintains top-10
    3. Weighted scoring: Proximity 60%, Quality 40%
    
    Ensures nearby drivers prioritized even if distant driver has better bid
    """

    def __init__(self):
        # Proximity weighting (60% weight on distance)
        self.proximity_weight = 0.6
        self.quality_weight = 0.4
        
        # Distance decay function (exponential)
        self.distance_decay_rate = 0.3  # Faster decay = stronger proximity preference
        
        # Max candidates to consider
        self.max_candidates = 10

    async def find_best_match(
        self,
        pickup_lat: float,
        pickup_lon: float,
        ride_data: Dict[str, Any],
        redis_client: Any,
    ) -> Optional[MatchCandidate]:
        """
        Find best driver match with proximity priority
        
        Args:
            pickup_lat, pickup_lon: Ride pickup location
            ride_data: Ride details (fare, distance, etc)
            redis_client: Redis connection
        
        Returns: Best match or None
        
        Complexity: O(log n) geo query + O(k log k) heap = O(log n)
        """
        # Step 1: Geo query for nearby drivers - O(log n) with R-tree
        nearby_drivers = await self._geo_query_drivers(
            redis_client,
            pickup_lat,
            pickup_lon,
            radius_km=5.0,  # 5 km radius
            max_results=50,  # Limit search space
        )
        
        if not nearby_drivers:
            # Expand radius if no drivers found
            nearby_drivers = await self._geo_query_drivers(
                redis_client,
                pickup_lat,
                pickup_lon,
                radius_km=10.0,  # Expand to 10 km
                max_results=50,
            )
        
        if not nearby_drivers:
            return None
        
        # Step 2: Score all candidates with proximity weighting
        candidates = []
        
        for driver_info in nearby_drivers:
            driver_id = driver_info["driver_id"]
            distance_km = driver_info["distance_km"]
            
            # Get driver bid (from auction or estimate)
            bid_data = await self._get_driver_bid(redis_client, driver_id, ride_data)
            
            if not bid_data:
                continue
            
            # Calculate proximity score (exponential decay)
            proximity_score = self._calculate_proximity_score(distance_km)
            
            # Calculate quality score (bid price, eta, ratings)
            quality_score = self._calculate_quality_score(bid_data)
            
            # Weighted final score (proximity 60%, quality 40%)
            final_score = (
                self.proximity_weight * proximity_score +
                self.quality_weight * quality_score
            )
            
            candidate = MatchCandidate(
                driver_id=driver_id,
                distance_km=distance_km,
                eta_min=bid_data.get("eta_min", 0),
                bid_price=bid_data.get("bid_price", 0),
                proximity_score=proximity_score,
                quality_score=quality_score,
                final_score=final_score,
            )
            
            candidates.append(candidate)
        
        # Step 3: Select best using heap - O(k log k) where k=10
        if not candidates:
            return None
        
        # Get top-10 candidates
        top_candidates = heapq.nlargest(
            self.max_candidates,
            candidates,
            key=lambda c: c.final_score
        )
        
        # Return best match
        return top_candidates[0] if top_candidates else None

    def _calculate_proximity_score(self, distance_km: float) -> float:
        """
        Calculate proximity score with exponential decay
        
        Formula: e^(-decay_rate × distance)
        - 0 km: score = 1.0 (perfect)
        - 1 km: score = 0.74
        - 2 km: score = 0.55
        - 5 km: score = 0.22
        - 10 km: score = 0.05
        
        Nearby drivers heavily favored
        """
        import math
        return math.exp(-self.distance_decay_rate * distance_km)

    def _calculate_quality_score(self, bid_data: Dict[str, Any]) -> float:
        """
        Calculate quality score from bid data
        
        Factors:
        - Bid price (lower = better for rider)
        - ETA (lower = better)
        - Driver rating (higher = better)
        """
        bid_price = float(bid_data.get("bid_price", 200))
        eta_min = float(bid_data.get("eta_min", 10))
        rating = float(bid_data.get("driver_rating", 4.5))
        
        # Normalize (0-1 range)
        price_score = max(0, 1.0 - (bid_price / 500.0))  # Lower price = higher score
        eta_score = max(0, 1.0 - (eta_min / 30.0))  # Lower ETA = higher score
        rating_score = rating / 5.0  # 5-star max
        
        # Weighted average
        quality = 0.5 * price_score + 0.3 * eta_score + 0.2 * rating_score
        
        return quality

    async def _geo_query_drivers(
        self,
        redis_client: Any,
        lat: float,
        lon: float,
        radius_km: float,
        max_results: int,
    ) -> List[Dict[str, Any]]:
        """
        Query nearby drivers using geospatial index
        
        Complexity: O(log n) with R-tree spatial index
        """
        try:
            # Redis GEORADIUS uses R-tree (O(log n))
            results = redis_client.georadius(
                "geo:active_drivers",
                lon, lat,
                radius_km,
                unit="km",
                withdist=True,  # Include distance
                count=max_results,
            )
            
            drivers = []
            for driver_id, distance_km in results:
                drivers.append({
                    "driver_id": str(driver_id),
                    "distance_km": float(distance_km),
                })
            
            return drivers
            
        except Exception as e:
            print(f"❌ Geo query failed: {e}")
            return []

    async def _get_driver_bid(
        self,
        redis_client: Any,
        driver_id: str,
        ride_data: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Get driver's bid for ride"""
        # Check if driver has active bid
        bid_key = f"driver:{driver_id}:current_bid"
        bid_data = redis_client.get(bid_key)
        
        if bid_data:
            import json
            return json.loads(bid_data)
        
        # Estimate bid if no active bid
        return {
            "bid_price": ride_data.get("estimated_fare", 200),
            "eta_min": 5.0,
            "driver_rating": 4.5,
        }
