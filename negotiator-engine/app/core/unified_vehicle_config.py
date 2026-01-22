"""
Unified Vehicle Configuration - Phase 1-5
Single source of truth for all vehicle types, KYC levels, and compliance rules.
"""

from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


class Phase(Enum):
    BASIC = 1       # Bikes, Autos, Basic Cars
    PREMIUM = 2     # Premium Cars, Vans, Buses
    CARGO = 3       # Light, Medium, Heavy Cargo
    RENTAL = 4      # Hourly, Self-Drive, Outstation
    SPECIALIZED = 5 # Emergency, Utility, Construction


class KYCLevel(Enum):
    PHONE_OTP = "phone_otp"
    AADHAAR = "aadhaar"
    AADHAAR_PAN = "aadhaar_pan"
    AADHAAR_PAN_EWAY = "aadhaar_pan_eway"
    AADHAAR_PAN_PERMIT = "aadhaar_pan_permit"
    FULL_KYC = "full_kyc"
    POST_SERVICE = "post_service"


class AuctionType(Enum):
    STANDARD = "standard"
    FIXED = "fixed"


@dataclass
class VehicleConfig:
    vehicle_id: str
    name: str
    phase: Phase
    base_fare: Decimal
    per_km: Decimal
    kyc_level: KYCLevel
    auction_flexibility: Decimal  # 0.0 = fixed, 0.10 = ±10%, etc.
    auction_duration_seconds: int
    driver_docs_required: bool
    driver_purpose_required: bool
    can_driver_reject: bool
    special_conditions: Optional[Dict[str, Any]] = None


# =============================================================================
# VEHICLE TAXONOMY - ALL PHASES
# =============================================================================

VEHICLES: Dict[str, VehicleConfig] = {
    # -------------------------------------------------------------------------
    # PHASE 1: BASIC TRANSPORT
    # -------------------------------------------------------------------------
    "P1-001": VehicleConfig(
        vehicle_id="P1-001",
        name="Bike",
        phase=Phase.BASIC,
        base_fare=Decimal("20"),
        per_km=Decimal("5"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=60,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P1-002": VehicleConfig(
        vehicle_id="P1-002",
        name="Auto",
        phase=Phase.BASIC,
        base_fare=Decimal("30"),
        per_km=Decimal("8"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=60,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P1-003": VehicleConfig(
        vehicle_id="P1-003",
        name="Mini (Hatchback)",
        phase=Phase.BASIC,
        base_fare=Decimal("50"),
        per_km=Decimal("10"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=60,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P1-004": VehicleConfig(
        vehicle_id="P1-004",
        name="Sedan",
        phase=Phase.BASIC,
        base_fare=Decimal("70"),
        per_km=Decimal("12"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=60,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P1-005": VehicleConfig(
        vehicle_id="P1-005",
        name="SUV",
        phase=Phase.BASIC,
        base_fare=Decimal("100"),
        per_km=Decimal("15"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=60,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P1-006": VehicleConfig(
        vehicle_id="P1-006",
        name="E-Rickshaw",
        phase=Phase.BASIC,
        base_fare=Decimal("25"),
        per_km=Decimal("6"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=60,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    
    # -------------------------------------------------------------------------
    # PHASE 2: PREMIUM TRANSPORT
    # -------------------------------------------------------------------------
    "P2-001": VehicleConfig(
        vehicle_id="P2-001",
        name="Premium Sedan",
        phase=Phase.PREMIUM,
        base_fare=Decimal("150"),
        per_km=Decimal("18"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P2-002": VehicleConfig(
        vehicle_id="P2-002",
        name="Luxury SUV",
        phase=Phase.PREMIUM,
        base_fare=Decimal("250"),
        per_km=Decimal("25"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P2-003": VehicleConfig(
        vehicle_id="P2-003",
        name="Executive",
        phase=Phase.PREMIUM,
        base_fare=Decimal("400"),
        per_km=Decimal("35"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P2-004": VehicleConfig(
        vehicle_id="P2-004",
        name="Limousine",
        phase=Phase.PREMIUM,
        base_fare=Decimal("1000"),
        per_km=Decimal("50"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"advance_booking_hours": 24},
    ),
    "P2-005": VehicleConfig(
        vehicle_id="P2-005",
        name="Tempo Traveller",
        phase=Phase.PREMIUM,
        base_fare=Decimal("300"),
        per_km=Decimal("20"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P2-006": VehicleConfig(
        vehicle_id="P2-006",
        name="Mini Bus",
        phase=Phase.PREMIUM,
        base_fare=Decimal("500"),
        per_km=Decimal("25"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P2-007": VehicleConfig(
        vehicle_id="P2-007",
        name="Luxury Van",
        phase=Phase.PREMIUM,
        base_fare=Decimal("400"),
        per_km=Decimal("28"),
        kyc_level=KYCLevel.PHONE_OTP,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
    ),
    "P2-008": VehicleConfig(
        vehicle_id="P2-008",
        name="Standard Bus",
        phase=Phase.PREMIUM,
        base_fare=Decimal("800"),
        per_km=Decimal("30"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"advance_booking_days": 3},
    ),
    "P2-009": VehicleConfig(
        vehicle_id="P2-009",
        name="AC Bus",
        phase=Phase.PREMIUM,
        base_fare=Decimal("1200"),
        per_km=Decimal("40"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"advance_booking_days": 3},
    ),
    "P2-010": VehicleConfig(
        vehicle_id="P2-010",
        name="Volvo/Luxury Bus",
        phase=Phase.PREMIUM,
        base_fare=Decimal("2000"),
        per_km=Decimal("50"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"advance_booking_days": 3},
    ),
    "P2-011": VehicleConfig(
        vehicle_id="P2-011",
        name="Sleeper Bus",
        phase=Phase.PREMIUM,
        base_fare=Decimal("1500"),
        per_km=Decimal("45"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=120,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"min_distance_km": 300},
    ),
    
    # -------------------------------------------------------------------------
    # PHASE 3: CARGO/GOODS TRANSPORT
    # -------------------------------------------------------------------------
    "P3-001": VehicleConfig(
        vehicle_id="P3-001",
        name="Cargo Auto",
        phase=Phase.CARGO,
        base_fare=Decimal("50"),
        per_km=Decimal("8"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-002": VehicleConfig(
        vehicle_id="P3-002",
        name="Cargo Bike",
        phase=Phase.CARGO,
        base_fare=Decimal("30"),
        per_km=Decimal("5"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-003": VehicleConfig(
        vehicle_id="P3-003",
        name="Delivery Van",
        phase=Phase.CARGO,
        base_fare=Decimal("80"),
        per_km=Decimal("10"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-004": VehicleConfig(
        vehicle_id="P3-004",
        name="Mini Truck (Tata Ace)",
        phase=Phase.CARGO,
        base_fare=Decimal("100"),
        per_km=Decimal("12"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-005": VehicleConfig(
        vehicle_id="P3-005",
        name="Pickup Truck",
        phase=Phase.CARGO,
        base_fare=Decimal("150"),
        per_km=Decimal("15"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-006": VehicleConfig(
        vehicle_id="P3-006",
        name="Closed Body Truck",
        phase=Phase.CARGO,
        base_fare=Decimal("200"),
        per_km=Decimal("18"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-007": VehicleConfig(
        vehicle_id="P3-007",
        name="LCV (3.5 Ton)",
        phase=Phase.CARGO,
        base_fare=Decimal("300"),
        per_km=Decimal("20"),
        kyc_level=KYCLevel.AADHAAR_PAN_EWAY,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"eway_threshold": 50000},
    ),
    "P3-008": VehicleConfig(
        vehicle_id="P3-008",
        name="M&HCV (10 Ton)",
        phase=Phase.CARGO,
        base_fare=Decimal("500"),
        per_km=Decimal("25"),
        kyc_level=KYCLevel.AADHAAR_PAN_EWAY,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"eway_threshold": 50000},
    ),
    "P3-009": VehicleConfig(
        vehicle_id="P3-009",
        name="Container Truck (20 Ton)",
        phase=Phase.CARGO,
        base_fare=Decimal("800"),
        per_km=Decimal("35"),
        kyc_level=KYCLevel.AADHAAR_PAN_EWAY,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"eway_threshold": 50000},
    ),
    "P3-010": VehicleConfig(
        vehicle_id="P3-010",
        name="Trailer Truck (40 Ton)",
        phase=Phase.CARGO,
        base_fare=Decimal("1000"),
        per_km=Decimal("40"),
        kyc_level=KYCLevel.AADHAAR_PAN_EWAY,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"eway_threshold": 50000},
    ),
    "P3-011": VehicleConfig(
        vehicle_id="P3-011",
        name="Tractor",
        phase=Phase.CARGO,
        base_fare=Decimal("200"),
        per_km=Decimal("15"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P3-012": VehicleConfig(
        vehicle_id="P3-012",
        name="Tractor + Trolley",
        phase=Phase.CARGO,
        base_fare=Decimal("300"),
        per_km=Decimal("18"),
        kyc_level=KYCLevel.AADHAAR,
        auction_flexibility=Decimal("0.15"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    
    # -------------------------------------------------------------------------
    # PHASE 4: RENTALS
    # -------------------------------------------------------------------------
    "P4-001": VehicleConfig(
        vehicle_id="P4-001",
        name="Sedan Hourly",
        phase=Phase.RENTAL,
        base_fare=Decimal("250"),  # per hour
        per_km=Decimal("10"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=300,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_hours": 4, "free_km_per_hour": 10},
    ),
    "P4-002": VehicleConfig(
        vehicle_id="P4-002",
        name="SUV Hourly",
        phase=Phase.RENTAL,
        base_fare=Decimal("400"),  # per hour
        per_km=Decimal("15"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=300,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_hours": 4, "free_km_per_hour": 10},
    ),
    "P4-003": VehicleConfig(
        vehicle_id="P4-003",
        name="Tempo Traveller Hourly",
        phase=Phase.RENTAL,
        base_fare=Decimal("600"),  # per hour
        per_km=Decimal("20"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=300,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_hours": 8, "free_km_per_hour": 15},
    ),
    "P4-004": VehicleConfig(
        vehicle_id="P4-004",
        name="Self-Drive Hatchback",
        phase=Phase.RENTAL,
        base_fare=Decimal("1500"),  # per day
        per_km=Decimal("8"),
        kyc_level=KYCLevel.FULL_KYC,
        auction_flexibility=Decimal("0"),  # FIXED - no auction
        auction_duration_seconds=0,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={
            "min_age": 21,
            "indian_citizen_only": True,
            "dl_required": True,
            "security_deposit": 5000,
            "free_km_per_day": 100,
        },
    ),
    "P4-005": VehicleConfig(
        vehicle_id="P4-005",
        name="Self-Drive Sedan",
        phase=Phase.RENTAL,
        base_fare=Decimal("2500"),  # per day
        per_km=Decimal("10"),
        kyc_level=KYCLevel.FULL_KYC,
        auction_flexibility=Decimal("0"),  # FIXED - no auction
        auction_duration_seconds=0,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={
            "min_age": 21,
            "indian_citizen_only": True,
            "dl_required": True,
            "security_deposit": 10000,
            "free_km_per_day": 150,
        },
    ),
    "P4-006": VehicleConfig(
        vehicle_id="P4-006",
        name="Self-Drive SUV",
        phase=Phase.RENTAL,
        base_fare=Decimal("4000"),  # per day
        per_km=Decimal("15"),
        kyc_level=KYCLevel.FULL_KYC,
        auction_flexibility=Decimal("0"),  # FIXED - no auction
        auction_duration_seconds=0,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={
            "min_age": 21,
            "indian_citizen_only": True,
            "dl_required": True,
            "security_deposit": 15000,
            "free_km_per_day": 200,
        },
    ),
    "P4-007": VehicleConfig(
        vehicle_id="P4-007",
        name="Outstation Sedan",
        phase=Phase.RENTAL,
        base_fare=Decimal("2000"),
        per_km=Decimal("12"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=300,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_km_per_day": 250, "driver_allowance_per_day": 400},
    ),
    "P4-008": VehicleConfig(
        vehicle_id="P4-008",
        name="Outstation SUV",
        phase=Phase.RENTAL,
        base_fare=Decimal("3500"),
        per_km=Decimal("18"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=300,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_km_per_day": 250, "driver_allowance_per_day": 500},
    ),
    "P4-009": VehicleConfig(
        vehicle_id="P4-009",
        name="Outstation Tempo Traveller",
        phase=Phase.RENTAL,
        base_fare=Decimal("5000"),
        per_km=Decimal("25"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.10"),
        auction_duration_seconds=300,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_km_per_day": 250, "driver_allowance_per_day": 600},
    ),
    
    # -------------------------------------------------------------------------
    # PHASE 5: SPECIALIZED SERVICES
    # -------------------------------------------------------------------------
    "P5-001": VehicleConfig(
        vehicle_id="P5-001",
        name="Ambulance Basic",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("500"),
        per_km=Decimal("20"),
        kyc_level=KYCLevel.POST_SERVICE,  # Life first, verify later
        auction_flexibility=Decimal("0"),  # FIXED - no auction for emergency
        auction_duration_seconds=0,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"response_time_minutes": 15, "auto_assign": True},
    ),
    "P5-002": VehicleConfig(
        vehicle_id="P5-002",
        name="Ambulance ICU",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("1500"),
        per_km=Decimal("40"),
        kyc_level=KYCLevel.POST_SERVICE,
        auction_flexibility=Decimal("0"),
        auction_duration_seconds=0,
        driver_docs_required=False,
        driver_purpose_required=False,
        can_driver_reject=False,
        special_conditions={"response_time_minutes": 20, "auto_assign": True},
    ),
    "P5-003": VehicleConfig(
        vehicle_id="P5-003",
        name="Hearse Van",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("2000"),
        per_km=Decimal("25"),
        kyc_level=KYCLevel.POST_SERVICE,
        auction_flexibility=Decimal("0"),
        auction_duration_seconds=0,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=False,
        special_conditions={"death_certificate_required": True},
    ),
    "P5-004": VehicleConfig(
        vehicle_id="P5-004",
        name="Tow Truck",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("800"),
        per_km=Decimal("50"),  # per tow km after 10km free
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.12"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"free_tow_km": 10},
    ),
    "P5-005": VehicleConfig(
        vehicle_id="P5-005",
        name="Crane Truck",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("2000"),  # per hour
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.12"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_hours": 2},
    ),
    "P5-006": VehicleConfig(
        vehicle_id="P5-006",
        name="Water Tanker",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("1500"),  # per trip
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.12"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
    ),
    "P5-007": VehicleConfig(
        vehicle_id="P5-007",
        name="Septic Tanker",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("2500"),  # per trip
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.12"),
        auction_duration_seconds=180,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"authorized_disposal_site_required": True},
    ),
    "P5-008": VehicleConfig(
        vehicle_id="P5-008",
        name="JCB/Excavator",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("1500"),  # per hour
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN_PERMIT,
        auction_flexibility=Decimal("0.20"),
        auction_duration_seconds=600,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"site_permit_required": True, "min_hours": 4},
    ),
    "P5-009": VehicleConfig(
        vehicle_id="P5-009",
        name="Concrete Mixer",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("2000"),  # per hour
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN_PERMIT,
        auction_flexibility=Decimal("0.20"),
        auction_duration_seconds=600,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"site_permit_required": True, "min_hours": 4},
    ),
    "P5-010": VehicleConfig(
        vehicle_id="P5-010",
        name="Tipper Truck",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("1000"),  # per hour
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN,
        auction_flexibility=Decimal("0.20"),
        auction_duration_seconds=600,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"min_hours": 2},
    ),
    "P5-011": VehicleConfig(
        vehicle_id="P5-011",
        name="Roller/Compactor",
        phase=Phase.SPECIALIZED,
        base_fare=Decimal("1200"),  # per hour
        per_km=Decimal("0"),
        kyc_level=KYCLevel.AADHAAR_PAN_PERMIT,
        auction_flexibility=Decimal("0.20"),
        auction_duration_seconds=600,
        driver_docs_required=True,
        driver_purpose_required=True,
        can_driver_reject=True,
        special_conditions={"site_permit_required": True, "min_hours": 4},
    ),
}


# =============================================================================
# KYC LEVEL REQUIREMENTS
# =============================================================================

KYC_REQUIREMENTS: Dict[KYCLevel, Dict[str, Any]] = {
    KYCLevel.PHONE_OTP: {
        "checks": ["phone_otp"],
        "description": "Basic verification for everyday rides",
        "blocking": True,
    },
    KYCLevel.AADHAAR: {
        "checks": ["phone_otp", "digilocker_aadhaar"],
        "description": "Identity verification for premium/group transport",
        "blocking": True,
    },
    KYCLevel.AADHAAR_PAN: {
        "checks": ["phone_otp", "digilocker_aadhaar", "digilocker_pan"],
        "description": "Tax compliance for cargo/rentals",
        "blocking": True,
    },
    KYCLevel.AADHAAR_PAN_EWAY: {
        "checks": ["phone_otp", "digilocker_aadhaar", "digilocker_pan"],
        "conditional_checks": [("e_way_bill", "cargo_value > 50000")],
        "description": "Heavy cargo with GST compliance",
        "blocking": True,
    },
    KYCLevel.AADHAAR_PAN_PERMIT: {
        "checks": ["phone_otp", "digilocker_aadhaar", "digilocker_pan", "site_permit"],
        "description": "Construction with permit verification",
        "blocking": True,
    },
    KYCLevel.FULL_KYC: {
        "checks": [
            "phone_otp",
            "digilocker_aadhaar",
            "digilocker_pan",
            "digilocker_dl",
            "face_match",
        ],
        "validations": [
            ("age", ">=", 21),
            ("citizenship", "==", "INDIAN"),
            ("dl_valid", "==", True),
        ],
        "description": "Self-drive with full identity + driving verification",
        "blocking": True,
    },
    KYCLevel.POST_SERVICE: {
        "checks": ["phone_otp"],
        "collect_after_service": ["digilocker_aadhaar"],
        "description": "Emergency - life first, verify later",
        "blocking": False,  # Don't block emergency for KYC
    },
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_vehicle(vehicle_id: str) -> Optional[VehicleConfig]:
    """Get vehicle configuration by ID."""
    return VEHICLES.get(vehicle_id)


def get_phase(vehicle_id: str) -> Optional[Phase]:
    """Extract phase from vehicle ID."""
    vehicle = get_vehicle(vehicle_id)
    return vehicle.phase if vehicle else None


def get_kyc_level(vehicle_id: str) -> Optional[KYCLevel]:
    """Get KYC level for a vehicle."""
    vehicle = get_vehicle(vehicle_id)
    return vehicle.kyc_level if vehicle else None


def get_kyc_requirements(kyc_level: KYCLevel) -> Dict[str, Any]:
    """Get KYC requirements for a level."""
    return KYC_REQUIREMENTS.get(kyc_level, {})


def is_auction_enabled(vehicle_id: str) -> bool:
    """Check if auction is enabled for a vehicle."""
    vehicle = get_vehicle(vehicle_id)
    return vehicle.auction_flexibility > 0 if vehicle else False


def get_auction_bounds(vehicle_id: str, base_fare: Decimal) -> tuple:
    """Get min/max bid bounds for a vehicle."""
    vehicle = get_vehicle(vehicle_id)
    if not vehicle or vehicle.auction_flexibility == 0:
        return (base_fare, base_fare)
    
    min_bid = base_fare * (1 - vehicle.auction_flexibility)
    max_bid = base_fare * (1 + vehicle.auction_flexibility)
    return (min_bid, max_bid)


def requires_driver_docs(vehicle_id: str) -> bool:
    """Check if driver must verify documents."""
    vehicle = get_vehicle(vehicle_id)
    return vehicle.driver_docs_required if vehicle else False


def requires_driver_purpose(vehicle_id: str) -> bool:
    """Check if driver must acknowledge purpose."""
    vehicle = get_vehicle(vehicle_id)
    return vehicle.driver_purpose_required if vehicle else False


def can_driver_reject(vehicle_id: str) -> bool:
    """Check if driver can reject booking."""
    vehicle = get_vehicle(vehicle_id)
    return vehicle.can_driver_reject if vehicle else False


def get_vehicles_by_phase(phase: Phase) -> List[VehicleConfig]:
    """Get all vehicles in a phase."""
    return [v for v in VEHICLES.values() if v.phase == phase]


def get_all_vehicle_ids() -> List[str]:
    """Get all vehicle IDs."""
    return list(VEHICLES.keys())
