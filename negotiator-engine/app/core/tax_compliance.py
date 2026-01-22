"""
Tax Compliance Module - Navigate Platform
Handles GST (SGST, CGST, IGST), TDS, and tax slab management.

Integrates with:
- Zoho Tax Oracle for real-time tax rates
- GST Portal for E-way bill verification
- Income Tax for TDS compliance
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class TaxType(Enum):
    """Types of taxes applicable"""
    CGST = "cgst"  # Central GST
    SGST = "sgst"  # State GST
    IGST = "igst"  # Integrated GST (interstate)
    TDS = "tds"    # Tax Deducted at Source
    TCS = "tcs"    # Tax Collected at Source


class ServiceCategory(Enum):
    """Service categories with different GST rates"""
    PASSENGER_TRANSPORT_AC = "passenger_transport_ac"
    PASSENGER_TRANSPORT_NON_AC = "passenger_transport_non_ac"
    GOODS_TRANSPORT_GTA_ITC = "goods_transport_gta_itc"
    GOODS_TRANSPORT_GTA_NO_ITC = "goods_transport_gta_no_itc"
    COURIER_SERVICE = "courier_service"
    RENTAL_SELF_DRIVE = "rental_self_drive"
    RENTAL_CHAUFFEUR = "rental_chauffeur"
    AMBULANCE_SERVICE = "ambulance_service"
    TOWING_SERVICE = "towing_service"
    CRANE_JCB_SERVICE = "crane_jcb_service"


@dataclass
class TaxSlab:
    """Tax slab configuration"""
    category: ServiceCategory
    hsn_sac_code: str
    cgst_percent: Decimal
    sgst_percent: Decimal
    igst_percent: Decimal
    effective_from: datetime
    effective_to: Optional[datetime] = None
    exemption_conditions: List[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class TaxBreakdown:
    """Detailed tax breakdown for an invoice"""
    base_amount: Decimal
    
    # GST components
    cgst_percent: Decimal = Decimal("0")
    cgst_amount: Decimal = Decimal("0")
    sgst_percent: Decimal = Decimal("0")
    sgst_amount: Decimal = Decimal("0")
    igst_percent: Decimal = Decimal("0")
    igst_amount: Decimal = Decimal("0")
    
    # Total GST
    total_gst_percent: Decimal = Decimal("0")
    total_gst_amount: Decimal = Decimal("0")
    
    # TDS (for driver payouts)
    tds_percent: Decimal = Decimal("0")
    tds_amount: Decimal = Decimal("0")
    
    # Final amounts
    total_with_tax: Decimal = Decimal("0")
    net_after_tds: Decimal = Decimal("0")
    
    # Metadata
    hsn_sac_code: str = ""
    is_interstate: bool = False
    is_exempt: bool = False
    exemption_reason: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "base_amount": float(self.base_amount),
            "cgst_percent": float(self.cgst_percent),
            "cgst_amount": float(self.cgst_amount),
            "sgst_percent": float(self.sgst_percent),
            "sgst_amount": float(self.sgst_amount),
            "igst_percent": float(self.igst_percent),
            "igst_amount": float(self.igst_amount),
            "total_gst_percent": float(self.total_gst_percent),
            "total_gst_amount": float(self.total_gst_amount),
            "tds_percent": float(self.tds_percent),
            "tds_amount": float(self.tds_amount),
            "total_with_tax": float(self.total_with_tax),
            "net_after_tds": float(self.net_after_tds),
            "hsn_sac_code": self.hsn_sac_code,
            "is_interstate": self.is_interstate,
            "is_exempt": self.is_exempt,
            "exemption_reason": self.exemption_reason,
        }


# =============================================================================
# DEFAULT TAX SLABS (as of 2024)
# =============================================================================

DEFAULT_TAX_SLABS: Dict[ServiceCategory, TaxSlab] = {
    ServiceCategory.PASSENGER_TRANSPORT_AC: TaxSlab(
        category=ServiceCategory.PASSENGER_TRANSPORT_AC,
        hsn_sac_code="996411",
        cgst_percent=Decimal("2.5"),
        sgst_percent=Decimal("2.5"),
        igst_percent=Decimal("5"),
        effective_from=datetime(2017, 7, 1),
        notes="Passenger transport by motor cab (AC)",
    ),
    ServiceCategory.PASSENGER_TRANSPORT_NON_AC: TaxSlab(
        category=ServiceCategory.PASSENGER_TRANSPORT_NON_AC,
        hsn_sac_code="996411",
        cgst_percent=Decimal("2.5"),
        sgst_percent=Decimal("2.5"),
        igst_percent=Decimal("5"),
        effective_from=datetime(2017, 7, 1),
        notes="Passenger transport by motor cab (Non-AC) - same rate as AC post-2019",
    ),
    ServiceCategory.GOODS_TRANSPORT_GTA_ITC: TaxSlab(
        category=ServiceCategory.GOODS_TRANSPORT_GTA_ITC,
        hsn_sac_code="996511",
        cgst_percent=Decimal("6"),
        sgst_percent=Decimal("6"),
        igst_percent=Decimal("12"),
        effective_from=datetime(2017, 7, 1),
        notes="GTA with ITC - higher rate but can claim input tax credit",
    ),
    ServiceCategory.GOODS_TRANSPORT_GTA_NO_ITC: TaxSlab(
        category=ServiceCategory.GOODS_TRANSPORT_GTA_NO_ITC,
        hsn_sac_code="996511",
        cgst_percent=Decimal("2.5"),
        sgst_percent=Decimal("2.5"),
        igst_percent=Decimal("5"),
        effective_from=datetime(2017, 7, 1),
        notes="GTA without ITC - lower rate, no input tax credit",
    ),
    ServiceCategory.COURIER_SERVICE: TaxSlab(
        category=ServiceCategory.COURIER_SERVICE,
        hsn_sac_code="996812",
        cgst_percent=Decimal("9"),
        sgst_percent=Decimal("9"),
        igst_percent=Decimal("18"),
        effective_from=datetime(2017, 7, 1),
        notes="Courier and postal services",
    ),
    ServiceCategory.RENTAL_SELF_DRIVE: TaxSlab(
        category=ServiceCategory.RENTAL_SELF_DRIVE,
        hsn_sac_code="997311",
        cgst_percent=Decimal("9"),
        sgst_percent=Decimal("9"),
        igst_percent=Decimal("18"),
        effective_from=datetime(2017, 7, 1),
        notes="Rental of motor vehicles without operator",
    ),
    ServiceCategory.RENTAL_CHAUFFEUR: TaxSlab(
        category=ServiceCategory.RENTAL_CHAUFFEUR,
        hsn_sac_code="996411",
        cgst_percent=Decimal("2.5"),
        sgst_percent=Decimal("2.5"),
        igst_percent=Decimal("5"),
        effective_from=datetime(2017, 7, 1),
        notes="Rental with chauffeur - treated as passenger transport",
    ),
    ServiceCategory.AMBULANCE_SERVICE: TaxSlab(
        category=ServiceCategory.AMBULANCE_SERVICE,
        hsn_sac_code="999311",
        cgst_percent=Decimal("0"),
        sgst_percent=Decimal("0"),
        igst_percent=Decimal("0"),
        effective_from=datetime(2017, 7, 1),
        exemption_conditions=["Medical emergency transport"],
        notes="Ambulance services are exempt from GST",
    ),
    ServiceCategory.TOWING_SERVICE: TaxSlab(
        category=ServiceCategory.TOWING_SERVICE,
        hsn_sac_code="998714",
        cgst_percent=Decimal("9"),
        sgst_percent=Decimal("9"),
        igst_percent=Decimal("18"),
        effective_from=datetime(2017, 7, 1),
        notes="Towing and roadside assistance",
    ),
    ServiceCategory.CRANE_JCB_SERVICE: TaxSlab(
        category=ServiceCategory.CRANE_JCB_SERVICE,
        hsn_sac_code="997319",
        cgst_percent=Decimal("9"),
        sgst_percent=Decimal("9"),
        igst_percent=Decimal("18"),
        effective_from=datetime(2017, 7, 1),
        notes="Crane, JCB, excavator rental with operator",
    ),
}


# =============================================================================
# STATE CODES FOR GST
# =============================================================================

STATE_CODES: Dict[str, str] = {
    "andhra_pradesh": "37",
    "arunachal_pradesh": "12",
    "assam": "18",
    "bihar": "10",
    "chhattisgarh": "22",
    "goa": "30",
    "gujarat": "24",
    "haryana": "06",
    "himachal_pradesh": "02",
    "jharkhand": "20",
    "karnataka": "29",
    "kerala": "32",
    "madhya_pradesh": "23",
    "maharashtra": "27",
    "manipur": "14",
    "meghalaya": "17",
    "mizoram": "15",
    "nagaland": "13",
    "odisha": "21",
    "punjab": "03",
    "rajasthan": "08",
    "sikkim": "11",
    "tamil_nadu": "33",
    "telangana": "36",
    "tripura": "16",
    "uttar_pradesh": "09",
    "uttarakhand": "05",
    "west_bengal": "19",
    "delhi": "07",
    "jammu_kashmir": "01",
    "ladakh": "38",
    "chandigarh": "04",
    "puducherry": "34",
    "andaman_nicobar": "35",
    "dadra_nagar_haveli": "26",
    "daman_diu": "25",
    "lakshadweep": "31",
}


class TaxComplianceEngine:
    """
    Tax Compliance Engine
    
    Responsibilities:
    1. Calculate GST (SGST/CGST/IGST) based on service type and location
    2. Determine TDS for driver payouts
    3. Integrate with Zoho Tax Oracle for rate updates
    4. Generate tax-compliant invoice data
    """
    
    # TDS threshold under Section 194O (e-commerce)
    TDS_THRESHOLD_ANNUAL = Decimal("500000")  # ₹5 lakh annual
    TDS_RATE = Decimal("1")  # 1% TDS
    
    def __init__(self, zoho_client=None, redis_client=None):
        self.zoho = zoho_client
        self.redis = redis_client
        self._tax_slabs = DEFAULT_TAX_SLABS.copy()
        self._last_sync: Optional[datetime] = None
    
    # =========================================================================
    # TAX SLAB MANAGEMENT
    # =========================================================================
    
    async def sync_tax_slabs_from_zoho(self) -> bool:
        """Sync tax slabs from Zoho Tax Oracle"""
        if not self.zoho:
            return False
        
        try:
            # Fetch latest tax rates from Zoho
            rates = await self.zoho.get_tax_rates()
            
            for rate in rates:
                category_str = rate.get("category")
                try:
                    category = ServiceCategory(category_str)
                except ValueError:
                    continue
                
                self._tax_slabs[category] = TaxSlab(
                    category=category,
                    hsn_sac_code=rate.get("hsn_sac_code", ""),
                    cgst_percent=Decimal(str(rate.get("cgst_percent", 0))),
                    sgst_percent=Decimal(str(rate.get("sgst_percent", 0))),
                    igst_percent=Decimal(str(rate.get("igst_percent", 0))),
                    effective_from=datetime.fromisoformat(rate.get("effective_from")),
                    effective_to=datetime.fromisoformat(rate["effective_to"]) if rate.get("effective_to") else None,
                    exemption_conditions=rate.get("exemption_conditions", []),
                    notes=rate.get("notes", ""),
                )
            
            self._last_sync = datetime.utcnow()
            
            # Cache in Redis
            if self.redis:
                await self.redis.setex(
                    "tax_slabs:last_sync",
                    3600,  # 1 hour cache
                    self._last_sync.isoformat(),
                )
            
            return True
        except Exception as e:
            print(f"Failed to sync tax slabs: {e}")
            return False
    
    def get_tax_slab(self, category: ServiceCategory) -> TaxSlab:
        """Get tax slab for a service category"""
        return self._tax_slabs.get(category, self._tax_slabs[ServiceCategory.PASSENGER_TRANSPORT_AC])
    
    # =========================================================================
    # SERVICE CATEGORY MAPPING
    # =========================================================================
    
    def get_service_category(
        self,
        vehicle_phase: int,
        vehicle_id: str,
        is_self_drive: bool = False,
        is_ac: bool = True,
        gta_with_itc: bool = False,
    ) -> ServiceCategory:
        """Map vehicle to service category for tax purposes"""
        
        # Phase 1-2: Passenger transport
        if vehicle_phase in [1, 2]:
            if is_self_drive:
                return ServiceCategory.RENTAL_SELF_DRIVE
            return ServiceCategory.PASSENGER_TRANSPORT_AC if is_ac else ServiceCategory.PASSENGER_TRANSPORT_NON_AC
        
        # Phase 3: Cargo/Goods transport
        if vehicle_phase == 3:
            # Small cargo (bike, auto) - courier rate
            if vehicle_id in ["P3-001", "P3-002"]:
                return ServiceCategory.COURIER_SERVICE
            # GTA for trucks
            return ServiceCategory.GOODS_TRANSPORT_GTA_ITC if gta_with_itc else ServiceCategory.GOODS_TRANSPORT_GTA_NO_ITC
        
        # Phase 4: Rentals
        if vehicle_phase == 4:
            if is_self_drive or vehicle_id in ["P4-004", "P4-005", "P4-006"]:
                return ServiceCategory.RENTAL_SELF_DRIVE
            return ServiceCategory.RENTAL_CHAUFFEUR
        
        # Phase 5: Specialized
        if vehicle_phase == 5:
            if vehicle_id in ["P5-001", "P5-002"]:  # Ambulance
                return ServiceCategory.AMBULANCE_SERVICE
            if vehicle_id in ["P5-004"]:  # Tow truck
                return ServiceCategory.TOWING_SERVICE
            if vehicle_id in ["P5-005", "P5-008", "P5-009", "P5-010", "P5-011"]:  # Crane, JCB, etc.
                return ServiceCategory.CRANE_JCB_SERVICE
            return ServiceCategory.TOWING_SERVICE  # Default for other specialized
        
        return ServiceCategory.PASSENGER_TRANSPORT_AC
    
    # =========================================================================
    # TAX CALCULATION
    # =========================================================================
    
    def calculate_tax(
        self,
        base_amount: Decimal,
        category: ServiceCategory,
        pickup_state: str,
        drop_state: str,
        driver_annual_earnings: Optional[Decimal] = None,
    ) -> TaxBreakdown:
        """
        Calculate complete tax breakdown.
        
        Args:
            base_amount: Pre-tax amount
            category: Service category
            pickup_state: State code or name for pickup
            drop_state: State code or name for drop
            driver_annual_earnings: For TDS calculation
        
        Returns:
            TaxBreakdown with all components
        """
        slab = self.get_tax_slab(category)
        
        # Normalize state names
        pickup_state_norm = pickup_state.lower().replace(" ", "_")
        drop_state_norm = drop_state.lower().replace(" ", "_")
        
        # Determine if interstate
        is_interstate = pickup_state_norm != drop_state_norm
        
        breakdown = TaxBreakdown(
            base_amount=base_amount,
            hsn_sac_code=slab.hsn_sac_code,
            is_interstate=is_interstate,
        )
        
        # Check exemptions
        if slab.cgst_percent == 0 and slab.sgst_percent == 0 and slab.igst_percent == 0:
            breakdown.is_exempt = True
            breakdown.exemption_reason = slab.notes or "Service exempt from GST"
            breakdown.total_with_tax = base_amount
            breakdown.net_after_tds = base_amount
            return breakdown
        
        # Calculate GST
        if is_interstate:
            # IGST for interstate
            breakdown.igst_percent = slab.igst_percent
            breakdown.igst_amount = (base_amount * slab.igst_percent / Decimal("100")).quantize(
                Decimal("0.01"), ROUND_HALF_UP
            )
            breakdown.total_gst_percent = slab.igst_percent
            breakdown.total_gst_amount = breakdown.igst_amount
        else:
            # CGST + SGST for intrastate
            breakdown.cgst_percent = slab.cgst_percent
            breakdown.cgst_amount = (base_amount * slab.cgst_percent / Decimal("100")).quantize(
                Decimal("0.01"), ROUND_HALF_UP
            )
            breakdown.sgst_percent = slab.sgst_percent
            breakdown.sgst_amount = (base_amount * slab.sgst_percent / Decimal("100")).quantize(
                Decimal("0.01"), ROUND_HALF_UP
            )
            breakdown.total_gst_percent = slab.cgst_percent + slab.sgst_percent
            breakdown.total_gst_amount = breakdown.cgst_amount + breakdown.sgst_amount
        
        breakdown.total_with_tax = base_amount + breakdown.total_gst_amount
        
        # Calculate TDS for driver payout
        if driver_annual_earnings and driver_annual_earnings >= self.TDS_THRESHOLD_ANNUAL:
            breakdown.tds_percent = self.TDS_RATE
            breakdown.tds_amount = (base_amount * self.TDS_RATE / Decimal("100")).quantize(
                Decimal("0.01"), ROUND_HALF_UP
            )
        
        breakdown.net_after_tds = base_amount - breakdown.tds_amount
        
        return breakdown
    
    def calculate_driver_payout(
        self,
        gross_earnings: Decimal,
        commission_percent: Decimal,
        driver_annual_earnings: Decimal,
    ) -> Dict[str, Decimal]:
        """
        Calculate driver payout after commission and TDS.
        
        Returns:
            Dict with gross, commission, tds, net amounts
        """
        commission = (gross_earnings * commission_percent / Decimal("100")).quantize(
            Decimal("0.01"), ROUND_HALF_UP
        )
        
        after_commission = gross_earnings - commission
        
        # TDS if annual earnings exceed threshold
        tds = Decimal("0")
        if driver_annual_earnings >= self.TDS_THRESHOLD_ANNUAL:
            tds = (after_commission * self.TDS_RATE / Decimal("100")).quantize(
                Decimal("0.01"), ROUND_HALF_UP
            )
        
        net_payout = after_commission - tds
        
        return {
            "gross_earnings": gross_earnings,
            "commission_percent": commission_percent,
            "commission_amount": commission,
            "after_commission": after_commission,
            "tds_applicable": driver_annual_earnings >= self.TDS_THRESHOLD_ANNUAL,
            "tds_percent": self.TDS_RATE if driver_annual_earnings >= self.TDS_THRESHOLD_ANNUAL else Decimal("0"),
            "tds_amount": tds,
            "net_payout": net_payout,
        }
    
    # =========================================================================
    # INVOICE GENERATION
    # =========================================================================
    
    def generate_invoice_data(
        self,
        booking_id: str,
        customer_name: str,
        customer_gstin: Optional[str],
        service_description: str,
        tax_breakdown: TaxBreakdown,
        platform_gstin: str,
        platform_name: str,
        invoice_date: datetime,
    ) -> Dict[str, Any]:
        """
        Generate GST-compliant invoice data.
        
        This data can be used to generate PDF invoice or send to accounting system.
        """
        invoice_number = f"NAV/{invoice_date.strftime('%Y%m')}/{booking_id[-8:]}"
        
        return {
            "invoice_number": invoice_number,
            "invoice_date": invoice_date.isoformat(),
            "place_of_supply": "As per booking",
            
            # Seller (Platform)
            "seller": {
                "name": platform_name,
                "gstin": platform_gstin,
                "address": "Platform registered address",
            },
            
            # Buyer (Customer)
            "buyer": {
                "name": customer_name,
                "gstin": customer_gstin,
                "address": "As per booking",
            },
            
            # Line items
            "items": [
                {
                    "description": service_description,
                    "hsn_sac": tax_breakdown.hsn_sac_code,
                    "quantity": 1,
                    "unit": "Trip",
                    "rate": float(tax_breakdown.base_amount),
                    "taxable_value": float(tax_breakdown.base_amount),
                    "cgst_rate": float(tax_breakdown.cgst_percent),
                    "cgst_amount": float(tax_breakdown.cgst_amount),
                    "sgst_rate": float(tax_breakdown.sgst_percent),
                    "sgst_amount": float(tax_breakdown.sgst_amount),
                    "igst_rate": float(tax_breakdown.igst_percent),
                    "igst_amount": float(tax_breakdown.igst_amount),
                    "total": float(tax_breakdown.total_with_tax),
                }
            ],
            
            # Totals
            "totals": {
                "taxable_value": float(tax_breakdown.base_amount),
                "cgst": float(tax_breakdown.cgst_amount),
                "sgst": float(tax_breakdown.sgst_amount),
                "igst": float(tax_breakdown.igst_amount),
                "total_tax": float(tax_breakdown.total_gst_amount),
                "grand_total": float(tax_breakdown.total_with_tax),
                "amount_in_words": self._amount_to_words(tax_breakdown.total_with_tax),
            },
            
            # Tax summary
            "tax_summary": {
                "is_interstate": tax_breakdown.is_interstate,
                "is_exempt": tax_breakdown.is_exempt,
                "exemption_reason": tax_breakdown.exemption_reason,
            },
            
            # Compliance
            "compliance": {
                "reverse_charge": False,
                "e_invoice_required": tax_breakdown.total_with_tax >= Decimal("50000"),
            },
        }
    
    def _amount_to_words(self, amount: Decimal) -> str:
        """Convert amount to words (simplified)"""
        rupees = int(amount)
        paise = int((amount - rupees) * 100)
        
        # Simplified - in production use a proper library
        if paise > 0:
            return f"Rupees {rupees} and {paise} Paise Only"
        return f"Rupees {rupees} Only"
    
    # =========================================================================
    # E-WAY BILL INTEGRATION
    # =========================================================================
    
    def is_eway_required(
        self,
        cargo_value: Decimal,
        pickup_state: str,
        drop_state: str,
    ) -> Tuple[bool, str]:
        """
        Check if E-way bill is required.
        
        Returns:
            (is_required, reason)
        """
        # Interstate: Required for >₹50,000
        if pickup_state.lower() != drop_state.lower():
            if cargo_value >= Decimal("50000"):
                return True, "Interstate transport of goods >₹50,000 requires E-way bill"
            return False, "Interstate but value <₹50,000"
        
        # Intrastate: State-specific thresholds
        # Most states: ₹50,000 or ₹1,00,000
        state_thresholds = {
            "karnataka": Decimal("50000"),
            "maharashtra": Decimal("50000"),
            "tamil_nadu": Decimal("50000"),
            "delhi": Decimal("50000"),
            "gujarat": Decimal("50000"),
            "kerala": Decimal("50000"),
            "west_bengal": Decimal("50000"),
            # Some states have higher thresholds
            "rajasthan": Decimal("100000"),
            "uttar_pradesh": Decimal("100000"),
        }
        
        state_norm = pickup_state.lower().replace(" ", "_")
        threshold = state_thresholds.get(state_norm, Decimal("50000"))
        
        if cargo_value >= threshold:
            return True, f"Intrastate transport in {pickup_state} >₹{threshold} requires E-way bill"
        
        return False, f"Value below {pickup_state} threshold of ₹{threshold}"
