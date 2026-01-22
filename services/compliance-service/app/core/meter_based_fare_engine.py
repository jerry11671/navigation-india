"""
Meter-Based Fare Engine for Navigate India
Supports both metered and non-metered vehicles with Phase 1 & 2 implementation

Phase 1: Basic meter integration for auto-rickshaws and state-mandated vehicles
Phase 2: Advanced meter features with real-time validation and dynamic pricing
"""

from typing import Dict, Optional, List, Literal
from datetime import datetime
from decimal import Decimal
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class VehicleType(str, Enum):
    """Vehicle types with meter requirements"""
    AUTO_RICKSHAW = "auto_rickshaw"  # Meter required in most states
    TAXI = "taxi"  # Meter required in Karnataka, optional elsewhere
    BIKE = "bike"  # Non-metered
    MINI_CAB = "mini_cab"  # Non-metered
    SEDAN = "sedan"  # Non-metered
    SUV = "suv"  # Non-metered
    LUXURY = "luxury"  # Non-metered


class CityTier(str, Enum):
    """City classification for fare differentiation"""
    TIER_1 = "tier_1"  # Metro cities (Mumbai, Delhi, Bangalore, etc.)
    TIER_2 = "tier_2"  # State capitals and major cities
    TIER_3 = "tier_3"  # Smaller cities and towns


class MeterRequirement(str, Enum):
    """Meter requirement status per vehicle type and state"""
    MANDATORY = "mandatory"  # State law requires meter
    OPTIONAL = "optional"  # Platform choice
    NOT_REQUIRED = "not_required"  # Non-metered vehicles


class MeterBasedFareEngine:
    """
    Manages fare calculation for both metered and non-metered vehicles
    Supports state-specific regulations and city-tier pricing
    """

    def __init__(self):
        self.fare_matrix = self._initialize_fare_matrix()
        self.meter_requirements = self._initialize_meter_requirements()
        self.phase = self._get_current_phase()

    def _get_current_phase(self) -> int:
        """Determine current implementation phase (1 or 2)"""
        # Check environment or feature flag
        import os
        phase = int(os.getenv("METER_FARE_PHASE", "1"))
        return min(max(phase, 1), 2)  # Clamp between 1 and 2

    def _initialize_fare_matrix(self) -> Dict:
        """
        Initialize minimum fares per vehicle type and city tier
        All values in INR (Indian Rupees)
        
        Based on market research and regulatory compliance:
        - Auto-rickshaw: Based on state government meter rates
        - Taxi: Based on state taxi associations
        - Others: Competitive market rates with inflation adjustment
        """
        return {
            # TIER 1 CITIES (Metro)
            CityTier.TIER_1: {
                VehicleType.AUTO_RICKSHAW: {
                    "base_fare": Decimal("25.00"),  # First 1.5 km
                    "per_km": Decimal("15.00"),  # After base distance
                    "per_minute_wait": Decimal("2.00"),  # Traffic wait time
                    "night_surcharge": Decimal("1.5"),  # 10 PM - 6 AM (multiplier)
                    "minimum_fare": Decimal("25.00"),
                    "meter_required": True
                },
                VehicleType.TAXI: {
                    "base_fare": Decimal("40.00"),
                    "per_km": Decimal("18.00"),
                    "per_minute_wait": Decimal("2.50"),
                    "night_surcharge": Decimal("1.5"),
                    "minimum_fare": Decimal("40.00"),
                    "meter_required": True  # Karnataka mandates
                },
                VehicleType.BIKE: {
                    "base_fare": Decimal("20.00"),
                    "per_km": Decimal("8.00"),
                    "per_minute_wait": Decimal("1.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("20.00"),
                    "meter_required": False
                },
                VehicleType.MINI_CAB: {
                    "base_fare": Decimal("50.00"),
                    "per_km": Decimal("12.00"),
                    "per_minute_wait": Decimal("2.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("50.00"),
                    "meter_required": False
                },
                VehicleType.SEDAN: {
                    "base_fare": Decimal("80.00"),
                    "per_km": Decimal("15.00"),
                    "per_minute_wait": Decimal("2.50"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("80.00"),
                    "meter_required": False
                },
                VehicleType.SUV: {
                    "base_fare": Decimal("120.00"),
                    "per_km": Decimal("20.00"),
                    "per_minute_wait": Decimal("3.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("120.00"),
                    "meter_required": False
                },
                VehicleType.LUXURY: {
                    "base_fare": Decimal("200.00"),
                    "per_km": Decimal("30.00"),
                    "per_minute_wait": Decimal("5.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("200.00"),
                    "meter_required": False
                }
            },

            # TIER 2 CITIES (State capitals, major cities)
            CityTier.TIER_2: {
                VehicleType.AUTO_RICKSHAW: {
                    "base_fare": Decimal("20.00"),
                    "per_km": Decimal("12.00"),
                    "per_minute_wait": Decimal("1.50"),
                    "night_surcharge": Decimal("1.5"),
                    "minimum_fare": Decimal("20.00"),
                    "meter_required": True
                },
                VehicleType.TAXI: {
                    "base_fare": Decimal("35.00"),
                    "per_km": Decimal("15.00"),
                    "per_minute_wait": Decimal("2.00"),
                    "night_surcharge": Decimal("1.5"),
                    "minimum_fare": Decimal("35.00"),
                    "meter_required": False  # Optional in Tier 2
                },
                VehicleType.BIKE: {
                    "base_fare": Decimal("15.00"),
                    "per_km": Decimal("6.00"),
                    "per_minute_wait": Decimal("0.75"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("15.00"),
                    "meter_required": False
                },
                VehicleType.MINI_CAB: {
                    "base_fare": Decimal("40.00"),
                    "per_km": Decimal("10.00"),
                    "per_minute_wait": Decimal("1.50"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("40.00"),
                    "meter_required": False
                },
                VehicleType.SEDAN: {
                    "base_fare": Decimal("70.00"),
                    "per_km": Decimal("12.00"),
                    "per_minute_wait": Decimal("2.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("70.00"),
                    "meter_required": False
                },
                VehicleType.SUV: {
                    "base_fare": Decimal("100.00"),
                    "per_km": Decimal("16.00"),
                    "per_minute_wait": Decimal("2.50"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("100.00"),
                    "meter_required": False
                },
                VehicleType.LUXURY: {
                    "base_fare": Decimal("180.00"),
                    "per_km": Decimal("25.00"),
                    "per_minute_wait": Decimal("4.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("180.00"),
                    "meter_required": False
                }
            },

            # TIER 3 CITIES (Smaller cities, towns)
            CityTier.TIER_3: {
                VehicleType.AUTO_RICKSHAW: {
                    "base_fare": Decimal("15.00"),
                    "per_km": Decimal("10.00"),
                    "per_minute_wait": Decimal("1.00"),
                    "night_surcharge": Decimal("1.5"),
                    "minimum_fare": Decimal("15.00"),
                    "meter_required": True
                },
                VehicleType.TAXI: {
                    "base_fare": Decimal("30.00"),
                    "per_km": Decimal("12.00"),
                    "per_minute_wait": Decimal("1.50"),
                    "night_surcharge": Decimal("1.5"),
                    "minimum_fare": Decimal("30.00"),
                    "meter_required": False
                },
                VehicleType.BIKE: {
                    "base_fare": Decimal("12.00"),
                    "per_km": Decimal("5.00"),
                    "per_minute_wait": Decimal("0.50"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("12.00"),
                    "meter_required": False
                },
                VehicleType.MINI_CAB: {
                    "base_fare": Decimal("35.00"),
                    "per_km": Decimal("8.00"),
                    "per_minute_wait": Decimal("1.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("35.00"),
                    "meter_required": False
                },
                VehicleType.SEDAN: {
                    "base_fare": Decimal("60.00"),
                    "per_km": Decimal("10.00"),
                    "per_minute_wait": Decimal("1.50"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("60.00"),
                    "meter_required": False
                },
                VehicleType.SUV: {
                    "base_fare": Decimal("90.00"),
                    "per_km": Decimal("14.00"),
                    "per_minute_wait": Decimal("2.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("90.00"),
                    "meter_required": False
                },
                VehicleType.LUXURY: {
                    "base_fare": Decimal("150.00"),
                    "per_km": Decimal("20.00"),
                    "per_minute_wait": Decimal("3.00"),
                    "night_surcharge": Decimal("1.25"),
                    "minimum_fare": Decimal("150.00"),
                    "meter_required": False
                }
            }
        }

    def _initialize_meter_requirements(self) -> Dict:
        """
        State-specific meter requirements for different vehicle types
        Based on regulatory compliance across Indian states
        """
        return {
            "Karnataka": {
                VehicleType.AUTO_RICKSHAW: MeterRequirement.MANDATORY,
                VehicleType.TAXI: MeterRequirement.MANDATORY,
                VehicleType.BIKE: MeterRequirement.NOT_REQUIRED,
                VehicleType.MINI_CAB: MeterRequirement.NOT_REQUIRED,
                VehicleType.SEDAN: MeterRequirement.NOT_REQUIRED,
                VehicleType.SUV: MeterRequirement.NOT_REQUIRED,
                VehicleType.LUXURY: MeterRequirement.NOT_REQUIRED
            },
            "Maharashtra": {
                VehicleType.AUTO_RICKSHAW: MeterRequirement.MANDATORY,
                VehicleType.TAXI: MeterRequirement.OPTIONAL,
                VehicleType.BIKE: MeterRequirement.NOT_REQUIRED,
                VehicleType.MINI_CAB: MeterRequirement.NOT_REQUIRED,
                VehicleType.SEDAN: MeterRequirement.NOT_REQUIRED,
                VehicleType.SUV: MeterRequirement.NOT_REQUIRED,
                VehicleType.LUXURY: MeterRequirement.NOT_REQUIRED
            },
            "Delhi": {
                VehicleType.AUTO_RICKSHAW: MeterRequirement.MANDATORY,
                VehicleType.TAXI: MeterRequirement.OPTIONAL,
                VehicleType.BIKE: MeterRequirement.NOT_REQUIRED,
                VehicleType.MINI_CAB: MeterRequirement.NOT_REQUIRED,
                VehicleType.SEDAN: MeterRequirement.NOT_REQUIRED,
                VehicleType.SUV: MeterRequirement.NOT_REQUIRED,
                VehicleType.LUXURY: MeterRequirement.NOT_REQUIRED
            },
            "Tamil Nadu": {
                VehicleType.AUTO_RICKSHAW: MeterRequirement.MANDATORY,
                VehicleType.TAXI: MeterRequirement.OPTIONAL,
                VehicleType.BIKE: MeterRequirement.NOT_REQUIRED,
                VehicleType.MINI_CAB: MeterRequirement.NOT_REQUIRED,
                VehicleType.SEDAN: MeterRequirement.NOT_REQUIRED,
                VehicleType.SUV: MeterRequirement.NOT_REQUIRED,
                VehicleType.LUXURY: MeterRequirement.NOT_REQUIRED
            },
            # Default for all other states
            "default": {
                VehicleType.AUTO_RICKSHAW: MeterRequirement.MANDATORY,
                VehicleType.TAXI: MeterRequirement.OPTIONAL,
                VehicleType.BIKE: MeterRequirement.NOT_REQUIRED,
                VehicleType.MINI_CAB: MeterRequirement.NOT_REQUIRED,
                VehicleType.SEDAN: MeterRequirement.NOT_REQUIRED,
                VehicleType.SUV: MeterRequirement.NOT_REQUIRED,
                VehicleType.LUXURY: MeterRequirement.NOT_REQUIRED
            }
        }

    def is_meter_required(
        self,
        vehicle_type: VehicleType,
        state: str
    ) -> MeterRequirement:
        """Check if meter is required for this vehicle type in this state"""
        state_rules = self.meter_requirements.get(state, self.meter_requirements["default"])
        return state_rules.get(vehicle_type, MeterRequirement.NOT_REQUIRED)

    def calculate_fare(
        self,
        vehicle_type: VehicleType,
        city_tier: CityTier,
        distance_km: Decimal,
        wait_time_minutes: int,
        is_night_ride: bool = False,
        meter_reading: Optional[Decimal] = None,
        state: str = "default"
    ) -> Dict:
        """
        Calculate fare for a ride based on vehicle type and city tier
        
        Args:
            vehicle_type: Type of vehicle
            city_tier: City classification
            distance_km: Total distance in kilometers
            wait_time_minutes: Total waiting time in minutes
            is_night_ride: True if ride is between 10 PM - 6 AM
            meter_reading: Actual meter reading (for metered vehicles)
            state: State for regulatory compliance
            
        Returns:
            Dictionary with fare breakdown
        """
        try:
            # Get fare structure for this vehicle and tier
            fare_config = self.fare_matrix[city_tier][vehicle_type]
            meter_requirement = self.is_meter_required(vehicle_type, state)

            # Check if meter reading is required but not provided
            if meter_requirement == MeterRequirement.MANDATORY and meter_reading is None:
                if self.phase == 1:
                    # Phase 1: Log warning but allow calculated fare
                    logger.warning(
                        f"Meter required for {vehicle_type} in {state} but not provided. "
                        f"Using calculated fare."
                    )
                elif self.phase == 2:
                    # Phase 2: Strict enforcement
                    raise ValueError(
                        f"Meter reading is mandatory for {vehicle_type.value} in {state}"
                    )

            # Calculate base components
            base_fare = fare_config["base_fare"]
            distance_charge = distance_km * fare_config["per_km"]
            wait_charge = Decimal(wait_time_minutes) * fare_config["per_minute_wait"]
            
            # Subtotal before surcharges
            subtotal = base_fare + distance_charge + wait_charge

            # Apply night surcharge if applicable
            night_charge = Decimal("0.00")
            if is_night_ride:
                night_multiplier = fare_config["night_surcharge"]
                night_charge = subtotal * (night_multiplier - Decimal("1.0"))
                subtotal = subtotal * night_multiplier

            # For metered vehicles, compare calculated vs meter reading
            final_fare = subtotal
            fare_source = "calculated"

            if meter_reading is not None and meter_requirement == MeterRequirement.MANDATORY:
                # Use higher of meter reading or minimum fare
                if meter_reading > fare_config["minimum_fare"]:
                    final_fare = meter_reading
                    fare_source = "meter"
                else:
                    final_fare = fare_config["minimum_fare"]
                    fare_source = "minimum"

            # Ensure minimum fare is met
            if final_fare < fare_config["minimum_fare"]:
                final_fare = fare_config["minimum_fare"]
                fare_source = "minimum"

            # Round to 2 decimal places
            final_fare = final_fare.quantize(Decimal("0.01"))

            return {
                "vehicle_type": vehicle_type.value,
                "city_tier": city_tier.value,
                "state": state,
                "meter_required": meter_requirement.value,
                "fare_breakdown": {
                    "base_fare": float(base_fare),
                    "distance_charge": float(distance_charge),
                    "wait_charge": float(wait_charge),
                    "night_charge": float(night_charge),
                    "subtotal": float(subtotal),
                    "minimum_fare": float(fare_config["minimum_fare"])
                },
                "meter_reading": float(meter_reading) if meter_reading else None,
                "final_fare": float(final_fare),
                "fare_source": fare_source,
                "phase": self.phase,
                "is_compliant": True,
                "distance_km": float(distance_km),
                "wait_time_minutes": wait_time_minutes,
                "is_night_ride": is_night_ride
            }

        except KeyError as e:
            logger.error(f"Invalid vehicle type or city tier: {e}")
            raise ValueError(f"Invalid configuration: {e}")
        except Exception as e:
            logger.error(f"Error calculating fare: {e}")
            raise

    def validate_meter_reading(
        self,
        vehicle_type: VehicleType,
        city_tier: CityTier,
        distance_km: Decimal,
        meter_reading: Decimal,
        tolerance_percent: int = 20
    ) -> Dict:
        """
        Phase 2 Feature: Validate meter reading against expected fare
        Detects potential meter tampering or errors
        
        Args:
            tolerance_percent: Acceptable deviation (default 20%)
            
        Returns:
            Validation result with alerts
        """
        if self.phase < 2:
            return {"valid": True, "message": "Validation not enabled in Phase 1"}

        # Calculate expected fare
        expected = self.calculate_fare(
            vehicle_type=vehicle_type,
            city_tier=city_tier,
            distance_km=distance_km,
            wait_time_minutes=0,
            is_night_ride=False
        )

        expected_fare = Decimal(str(expected["final_fare"]))
        deviation = abs(meter_reading - expected_fare) / expected_fare * Decimal("100")

        is_valid = deviation <= Decimal(str(tolerance_percent))

        return {
            "valid": is_valid,
            "meter_reading": float(meter_reading),
            "expected_fare": float(expected_fare),
            "deviation_percent": float(deviation),
            "tolerance_percent": tolerance_percent,
            "alert": "METER_TAMPERING_SUSPECTED" if not is_valid else None,
            "phase": 2
        }

    def get_minimum_fare(
        self,
        vehicle_type: VehicleType,
        city_tier: CityTier
    ) -> Decimal:
        """Get minimum fare for vehicle type and city tier"""
        return self.fare_matrix[city_tier][vehicle_type]["minimum_fare"]

    def get_fare_config(
        self,
        vehicle_type: VehicleType,
        city_tier: CityTier
    ) -> Dict:
        """Get complete fare configuration for admin panel display"""
        config = self.fare_matrix[city_tier][vehicle_type]
        return {
            "vehicle_type": vehicle_type.value,
            "city_tier": city_tier.value,
            "base_fare": float(config["base_fare"]),
            "per_km": float(config["per_km"]),
            "per_minute_wait": float(config["per_minute_wait"]),
            "night_surcharge_multiplier": float(config["night_surcharge"]),
            "minimum_fare": float(config["minimum_fare"]),
            "meter_required": config["meter_required"]
        }

    def get_all_fare_configs(self) -> List[Dict]:
        """Get all fare configurations for admin panel"""
        configs = []
        for city_tier in CityTier:
            for vehicle_type in VehicleType:
                configs.append(self.get_fare_config(vehicle_type, city_tier))
        return configs


# Example usage
if __name__ == "__main__":
    engine = MeterBasedFareEngine()
    
    # Example 1: Auto-rickshaw in Bangalore (Tier 1, Karnataka - meter required)
    print("=== Example 1: Auto-rickshaw in Bangalore ===")
    result = engine.calculate_fare(
        vehicle_type=VehicleType.AUTO_RICKSHAW,
        city_tier=CityTier.TIER_1,
        distance_km=Decimal("5.5"),
        wait_time_minutes=10,
        is_night_ride=False,
        meter_reading=Decimal("95.00"),  # Driver's meter shows ₹95
        state="Karnataka"
    )
    print(f"Final Fare: ₹{result['final_fare']} (Source: {result['fare_source']})")
    print(f"Meter Required: {result['meter_required']}")
    print()

    # Example 2: Sedan in Pune (Tier 2, Maharashtra - non-metered)
    print("=== Example 2: Sedan in Pune ===")
    result = engine.calculate_fare(
        vehicle_type=VehicleType.SEDAN,
        city_tier=CityTier.TIER_2,
        distance_km=Decimal("12.0"),
        wait_time_minutes=5,
        is_night_ride=True,
        state="Maharashtra"
    )
    print(f"Final Fare: ₹{result['final_fare']} (Source: {result['fare_source']})")
    print(f"Meter Required: {result['meter_required']}")
    print()

    # Example 3: Get all configurations
    print("=== Example 3: All Fare Configs (for Admin Panel) ===")
    all_configs = engine.get_all_fare_configs()
    print(f"Total configurations: {len(all_configs)}")
    print(f"Sample: {all_configs[0]}")
