"""
Simulation Data Generator
Generates realistic test data when real operations unavailable

CRITICAL: Simulation data NEVER used for operational expenses or business decisions
"""

import random
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, Any, List


class SimulationDataGenerator:
    """
    Generates realistic simulation data for testing
    
    SAFEGUARDS:
    - All simulation data tagged with is_simulation=True
    - CFO ignores simulation data for expense calculations
    - Treasurer ignores simulation data for payments
    - Clear visual indicators in UI
    
    Use cases:
    - Feature testing without real users
    - Load testing
    - UI development
    - Demo mode
    """

    def __init__(self):
        self.simulation_tag = {"is_simulation": True, "simulation_id": "sim_001"}

    def generate_ride_data(self, count: int = 100) -> List[Dict[str, Any]]:
        """
        Generate simulated ride data
        
        Returns: List of ride dictionaries with is_simulation=True
        """
        rides = []
        
        cities = ["Mumbai", "Delhi", "Bangalore", "Pune"]
        vehicle_types = ["auto", "bike", "sedan", "suv"]
        
        for i in range(count):
            ride = {
                **self.simulation_tag,  # CRITICAL: Mark as simulation
                "ride_id": f"sim_ride_{i:06d}",
                "city": random.choice(cities),
                "vehicle_type": random.choice(vehicle_types),
                "distance_km": round(random.uniform(1, 20), 2),
                "duration_min": round(random.uniform(5, 60), 2),
                "fare": round(random.uniform(50, 500), 2),
                "status": random.choice(["COMPLETED", "CANCELLED", "IN_PROGRESS"]),
                "created_at": (datetime.now() - timedelta(hours=random.randint(0, 24))).isoformat(),
            }
            rides.append(ride)
        
        return rides

    def generate_traffic_metrics(self, region: str, level: str = "CITY") -> Dict[str, Any]:
        """
        Generate simulated traffic metrics
        
        Returns: Metrics dictionary with is_simulation=True
        """
        return {
            **self.simulation_tag,  # CRITICAL: Mark as simulation
            "region": region,
            "level": level,
            "active_rides": random.randint(50, 200),
            "active_drivers": random.randint(100, 500),
            "avg_wait_time": round(random.uniform(2, 10), 1),
            "completion_rate": round(random.uniform(85, 98), 1),
            "hourly_revenue": random.randint(10000, 50000),
            "avg_fare": round(random.uniform(100, 300), 2),
            "rides_trend": round(random.uniform(-5, 15), 1),
            "drivers_trend": round(random.uniform(-3, 10), 1),
            "hourly_data": self._generate_hourly_data(),
            "vehicle_breakdown": self._generate_vehicle_breakdown(),
        }

    def _generate_hourly_data(self) -> List[Dict[str, Any]]:
        """Generate 24-hour trend data"""
        data = []
        for hour in range(24):
            data.append({
                "hour": f"{hour:02d}:00",
                "rides": random.randint(10, 100),
                "drivers": random.randint(20, 150),
            })
        return data

    def _generate_vehicle_breakdown(self) -> List[Dict[str, Any]]:
        """Generate vehicle type breakdown"""
        return [
            {"vehicle_type": "Auto", "revenue": random.randint(5000, 20000), "rides": random.randint(50, 200)},
            {"vehicle_type": "Bike", "revenue": random.randint(3000, 15000), "rides": random.randint(40, 150)},
            {"vehicle_type": "Sedan", "revenue": random.randint(8000, 30000), "rides": random.randint(30, 100)},
            {"vehicle_type": "SUV", "revenue": random.randint(10000, 40000), "rides": random.randint(20, 80)},
        ]

    @staticmethod
    def is_simulation_data(data: Dict[str, Any]) -> bool:
        """
        Check if data is from simulation
        
        CRITICAL: Use this check before any financial calculations
        """
        return data.get("is_simulation", False) is True

    @staticmethod
    def filter_real_data_only(data_list: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Filter out simulation data
        
        CRITICAL: CFO and Treasurer must use this before expense calculations
        """
        return [d for d in data_list if not SimulationDataGenerator.is_simulation_data(d)]
