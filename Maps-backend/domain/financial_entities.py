"""
Financial Entities - Payment Silos and Master Vault Records.

Defines entities for strict financial privacy and audit trails.
"""

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


class VehicleType(str, Enum):
    """Vehicle type enumeration."""
    SUV = "SUV"
    SEDAN = "SEDAN"
    HATCHBACK = "HATCHBACK"
    AUTO = "AUTO"
    BIKE = "BIKE"


class InsuranceStatus(str, Enum):
    """Insurance compliance status."""
    VERIFIED = "VERIFIED"  # Health + Term insurance valid
    PARTIAL = "PARTIAL"  # Only one insurance valid
    MISSING = "MISSING"  # No valid insurance
    TIMEOUT = "TIMEOUT"  # Check timed out


class CommissionType(str, Enum):
    """Commission calculation type."""
    VEHICLE_BASED = "VEHICLE_BASED"  # Based on vehicle type
    INSURANCE_OVERRIDE = "INSURANCE_OVERRIDE"  # 0% due to insurance compliance
    STANDARD = "STANDARD"  # Default commission


class RiderFinancialSilo(BaseModel):
    """
    Rider Financial Silo - Blind to Driver & Margin.
    
    Shows only what the rider needs to see.
    """
    ride_uuid: str = Field(..., description="Ride UUID")
    rider_id: str = Field(..., description="Rider ID")
    
    # Visible to Rider
    total_fare: float = Field(..., description="Total fare amount")
    safety_fee: float = Field(..., description="Safety fee charged")
    gst: float = Field(..., description="GST amount")
    total_paid: float = Field(..., description="Total amount paid (all inclusive)")
    
    # Hidden from Rider (not included in this model)
    # - Driver's net earnings
    # - Navigate's commission %
    # - 0% driver incentives
    
    created_at: datetime = Field(default_factory=datetime.utcnow)


class DriverFinancialSilo(BaseModel):
    """
    Driver Financial Silo - Blind to Rider & Commission %.
    
    Shows only what the driver needs to see.
    """
    ride_uuid: str = Field(..., description="Ride UUID")
    driver_id: str = Field(..., description="Driver ID")
    
    # Visible to Driver
    your_earnings: float = Field(..., description="Net earnings in INR")
    adjustment_label: Optional[str] = Field(None, description="Adjustment label if any")
    incentive_message: Optional[str] = Field(
        None,
        description="0% commission benefit message if applicable"
    )
    
    # Hidden from Driver (not included in this model)
    # - Rider's total payment
    # - Safety Fee amount
    # - Actual Commission Percentage
    
    created_at: datetime = Field(default_factory=datetime.utcnow)


class MasterVaultRecord(BaseModel):
    """
    Master Vault Audit Record - Full Absolute Truth (Navigate Internal Only).
    
    Contains complete financial reconciliation visible only to Navigate.
    """
    ride_uuid: str = Field(..., description="Ride UUID")
    driver_id: str = Field(..., description="Driver ID")
    rider_id: str = Field(..., description="Rider ID")
    
    # Total Paid by Rider (all inclusive)
    rider_total_paid: float = Field(..., description="Total amount paid by rider (all fees included)")
    base_fare: float = Field(..., description="Base fare amount")
    surge_multiplier: float = Field(..., description="Surge multiplier applied")
    surge_amount: float = Field(..., description="Surge amount added")
    safety_fee: float = Field(..., description="Safety fee charged")
    gst: float = Field(..., description="GST amount")
    
    # Total Earned by Driver (Net)
    driver_net_earnings: float = Field(..., description="Net earnings for driver after commission")
    driver_gross_earnings: float = Field(..., description="Gross earnings before commission")
    commission_deduction: float = Field(..., description="Commission deducted from driver")
    commission_percentage: float = Field(..., description="Exact commission percentage applied (e.g., 10%, 15%, 0%)")
    commission_type: CommissionType = Field(..., description="Type of commission calculation")
    
    # Navigate Revenue (Margin)
    navigate_commission: float = Field(..., description="Navigate commission earned")
    navigate_total_revenue: float = Field(..., description="Total Navigate revenue (commission + safety fee)")
    margin_gap: float = Field(..., description="Gap between Rider Pay and Driver Earn (Navigate margin)")
    
    # Vehicle & Compliance Snapshot
    vehicle_type: VehicleType = Field(..., description="Vehicle type")
    insurance_status: InsuranceStatus = Field(..., description="Insurance compliance status at T-0")
    health_insurance_valid: bool = Field(..., description="Health insurance valid at ride time")
    term_insurance_valid: bool = Field(..., description="Term insurance valid at ride time")
    compliance_snapshot: Dict[str, Any] = Field(..., description="Digital proof of insurance/term policy validity")
    
    # Fee Configuration Used
    safety_fee_config: Dict[str, Any] = Field(..., description="Safety fee configuration used")
    commission_config: Dict[str, Any] = Field(..., description="Commission configuration used")
    
    # Audit Trail
    created_at: datetime = Field(default_factory=datetime.utcnow)
    created_by: Optional[str] = Field(None, description="System or admin ID")
    audit_signature: Optional[str] = Field(None, description="Audit signature for verification")


class SafetyFeeConfig(BaseModel):
    """
    Safety Fee Configuration with Guardrails.
    
    Managed via Financial Config screen with min/max bounds.
    """
    default_safety_fee: float = Field(..., description="Default safety fee per ride", ge=0)
    min_safety_fee: float = Field(..., description="Minimum safety fee (fallback)", ge=0)
    max_safety_fee: float = Field(..., description="Maximum safety fee (cap)", ge=0)
    
    def validate(self) -> bool:
        """Validate safety fee configuration."""
        return (
            self.min_safety_fee <= self.default_safety_fee <= self.max_safety_fee
        )
    
    def clamp_fee(self, fee: float) -> float:
        """
        Clamp fee to min/max bounds.
        
        Args:
            fee: Fee amount to clamp
            
        Returns:
            Clamped fee amount
        """
        return max(self.min_safety_fee, min(fee, self.max_safety_fee))


class CommissionConfig(BaseModel):
    """
    Commission Configuration.
    
    Vehicle-based commission rates with insurance override.
    """
    vehicle_rates: Dict[VehicleType, float] = Field(
        ...,
        description="Commission percentage by vehicle type",
        example={"SUV": 15.0, "SEDAN": 10.0, "HATCHBACK": 8.0, "AUTO": 12.0, "BIKE": 5.0}
    )
    insurance_override_enabled: bool = Field(
        True,
        description="Enable 0% commission for insurance compliance"
    )
    standard_commission: float = Field(
        10.0,
        description="Standard commission if vehicle type not found",
        ge=0,
        le=100
    )
    
    def get_commission_rate(
        self,
        vehicle_type: VehicleType,
        insurance_status: InsuranceStatus
    ) -> tuple[float, CommissionType]:
        """
        Get commission rate based on vehicle type and insurance status.
        
        Returns:
            Tuple of (commission_percentage, commission_type)
        """
        if (
            self.insurance_override_enabled and
            insurance_status == InsuranceStatus.VERIFIED
        ):
            return (0.0, CommissionType.INSURANCE_OVERRIDE)
        
        rate = self.vehicle_rates.get(vehicle_type, self.standard_commission)
        return (rate, CommissionType.VEHICLE_BASED)


class FinancialConfig(BaseModel):
    """
    Centralized Financial Configuration.
    
    All financial parameters managed in one place with audit logging.
    """
    safety_fee: SafetyFeeConfig = Field(..., description="Safety fee configuration")
    commission: CommissionConfig = Field(..., description="Commission configuration")
    
    # Audit Trail
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_updated_by: Optional[str] = Field(None, description="Admin ID who last updated")
    version: int = Field(1, description="Configuration version for audit")


class FinancialConfigChangeLog(BaseModel):
    """Audit log for financial configuration changes."""
    change_id: str = Field(..., description="Unique change ID")
    admin_id: str = Field(..., description="Admin who made the change")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    config_type: str = Field(..., description="SAFETY_FEE or COMMISSION")
    old_value: Dict[str, Any] = Field(..., description="Previous configuration")
    new_value: Dict[str, Any] = Field(..., description="New configuration")
    reason: Optional[str] = Field(None, description="Reason for change")

