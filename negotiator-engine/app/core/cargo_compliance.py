"""
Cargo Compliance Module - Navigate Platform
Handles documentation requirements, liability declarations, and prohibited items.

Critical for:
- Legal compliance (no smuggling liability)
- GST compliance (E-way bills)
- Insurance claims (proper documentation)
- Dispute resolution (audit trail)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple
import re


class CargoCategory(Enum):
    """Cargo categories with different documentation requirements"""
    GENERAL = "general"                    # Normal goods
    FRAGILE = "fragile"                    # Glass, electronics
    PERISHABLE = "perishable"              # Food, flowers
    PRECIOUS_METALS = "precious_metals"    # Gold, silver, platinum
    JEWELRY = "jewelry"                    # Ornaments, gems
    CASH_CURRENCY = "cash_currency"        # Cash, forex
    ELECTRONICS = "electronics"            # Phones, laptops
    PHARMACEUTICALS = "pharmaceuticals"    # Medicines, drugs
    HAZARDOUS = "hazardous"                # Chemicals, flammables
    DOCUMENTS = "documents"                # Legal papers, certificates
    LIVESTOCK = "livestock"                # Animals
    AGRICULTURAL = "agricultural"          # Farm produce


class ProhibitedItem(Enum):
    """Items that CANNOT be transported"""
    ILLEGAL_DRUGS = "illegal_drugs"
    WEAPONS = "weapons"
    EXPLOSIVES = "explosives"
    COUNTERFEIT_CURRENCY = "counterfeit_currency"
    SMUGGLED_GOODS = "smuggled_goods"
    HUMAN_REMAINS_UNAUTHORIZED = "human_remains_unauthorized"
    RADIOACTIVE_MATERIALS = "radioactive_materials"
    ENDANGERED_SPECIES = "endangered_species"
    STOLEN_PROPERTY = "stolen_property"
    PORNOGRAPHIC_MATERIAL = "pornographic_material"


class DocumentationType(Enum):
    """Types of supporting documents"""
    PURCHASE_INVOICE = "purchase_invoice"
    GST_INVOICE = "gst_invoice"
    E_WAY_BILL = "e_way_bill"
    HALLMARK_CERTIFICATE = "hallmark_certificate"
    PURITY_CERTIFICATE = "purity_certificate"
    INSURANCE_CERTIFICATE = "insurance_certificate"
    POLICE_NOC = "police_noc"
    BANK_WITHDRAWAL_SLIP = "bank_withdrawal_slip"
    SOURCE_OF_FUNDS = "source_of_funds"
    IT_RETURNS = "it_returns"
    WARRANTY_CARD = "warranty_card"
    IMEI_SERIAL = "imei_serial"
    DRUG_LICENSE = "drug_license"
    PRESCRIPTION = "prescription"
    COLD_CHAIN_CERTIFICATE = "cold_chain_certificate"
    MSDS = "msds"  # Material Safety Data Sheet
    TRANSPORT_PERMIT = "transport_permit"
    CUSTOMS_CLEARANCE = "customs_clearance"
    DEATH_CERTIFICATE = "death_certificate"
    VALUATION_CERTIFICATE = "valuation_certificate"


@dataclass
class DocumentRequirement:
    """Single document requirement"""
    doc_type: DocumentationType
    mandatory: bool
    threshold_value: Optional[Decimal] = None  # Required if cargo value exceeds this
    threshold_weight: Optional[Decimal] = None  # Required if weight exceeds this (kg)
    issuing_authority: str = ""
    validity_days: Optional[int] = None
    verification_api: Optional[str] = None  # API to verify document


@dataclass
class CargoDocumentation:
    """Documentation provided for cargo"""
    doc_type: DocumentationType
    doc_number: str
    doc_url: Optional[str] = None  # Uploaded document URL
    issue_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    issuer: Optional[str] = None
    verified: bool = False
    verified_at: Optional[datetime] = None
    verification_method: Optional[str] = None  # manual, api, digilocker


@dataclass
class LiabilityDeclaration:
    """Liability declaration from sender/recipient"""
    declaration_id: str
    booking_id: str
    
    # Declarant info
    declarant_user_id: str
    declarant_role: str  # sender, recipient
    declarant_name: str
    declarant_phone: str
    declarant_aadhaar_last4: Optional[str] = None
    
    # Declaration content
    cargo_contents_declared: str
    estimated_value: Decimal = Decimal("0")
    
    # Checkboxes (all must be True)
    is_legal_cargo: bool = False
    no_prohibited_items: bool = False
    contents_match_declaration: bool = False
    sender_liable_for_contents: bool = False
    recipient_liable_for_contents: bool = False
    driver_not_liable_for_sealed: bool = False
    accept_terms_and_conditions: bool = False
    
    # Metadata
    declaration_timestamp: datetime = field(default_factory=datetime.utcnow)
    declaration_ip: str = ""
    declaration_device_id: str = ""
    digital_signature: Optional[str] = None  # Aadhaar eSign
    
    # Photos
    cargo_photos_before_sealing: List[str] = field(default_factory=list)
    cargo_photos_after_sealing: List[str] = field(default_factory=list)
    
    def is_valid(self) -> Tuple[bool, List[str]]:
        """Check if declaration is complete and valid"""
        errors = []
        
        if not self.cargo_contents_declared or len(self.cargo_contents_declared) < 10:
            errors.append("Cargo contents description too short (min 10 chars)")
        
        if not self.is_legal_cargo:
            errors.append("Must confirm cargo is legal")
        
        if not self.no_prohibited_items:
            errors.append("Must confirm no prohibited items")
        
        if not self.contents_match_declaration:
            errors.append("Must confirm contents match declaration")
        
        if not self.sender_liable_for_contents:
            errors.append("Sender must accept liability for contents")
        
        if not self.driver_not_liable_for_sealed:
            errors.append("Must acknowledge driver not liable for sealed packages")
        
        if not self.accept_terms_and_conditions:
            errors.append("Must accept terms and conditions")
        
        return len(errors) == 0, errors


@dataclass
class CargoInspection:
    """Driver's inspection record at pickup"""
    inspection_id: str
    booking_id: str
    driver_id: str
    inspection_time: datetime
    
    # Inspection results
    package_condition: str  # good, damaged, suspicious
    package_sealed: bool
    seal_intact: bool = True
    
    # Documentation check
    documents_provided: List[DocumentationType] = field(default_factory=list)
    documents_verified: bool = False
    documents_photos: List[str] = field(default_factory=list)
    
    # Cargo photos
    cargo_photos: List[str] = field(default_factory=list)
    
    # Issues found
    issues_found: List[str] = field(default_factory=list)
    
    # Driver decision
    accepted: bool = False
    rejection_reason: Optional[str] = None
    
    # Escalation
    escalated_to_support: bool = False
    support_ticket_id: Optional[str] = None
    
    # Location
    inspection_location: Optional[Tuple[float, float]] = None


# =============================================================================
# DOCUMENTATION REQUIREMENTS BY CATEGORY
# =============================================================================

DOCUMENTATION_REQUIREMENTS: Dict[CargoCategory, List[DocumentRequirement]] = {
    CargoCategory.GENERAL: [
        DocumentRequirement(
            doc_type=DocumentationType.E_WAY_BILL,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="GST Portal",
            verification_api="gst_eway_verify",
        ),
    ],
    
    CargoCategory.PRECIOUS_METALS: [
        DocumentRequirement(
            doc_type=DocumentationType.PURCHASE_INVOICE,
            mandatory=True,
            issuing_authority="Seller",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.GST_INVOICE,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="Seller",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.HALLMARK_CERTIFICATE,
            mandatory=True,
            issuing_authority="BIS (Bureau of Indian Standards)",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.PURITY_CERTIFICATE,
            mandatory=False,
            issuing_authority="Assay Office",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.E_WAY_BILL,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="GST Portal",
            verification_api="gst_eway_verify",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.INSURANCE_CERTIFICATE,
            mandatory=False,
            threshold_value=Decimal("100000"),
            issuing_authority="Insurance Company",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.POLICE_NOC,
            mandatory=False,
            threshold_weight=Decimal("1.0"),  # >1kg gold requires police NOC
            issuing_authority="Local Police Station",
        ),
    ],
    
    CargoCategory.JEWELRY: [
        DocumentRequirement(
            doc_type=DocumentationType.PURCHASE_INVOICE,
            mandatory=True,
            issuing_authority="Seller",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.VALUATION_CERTIFICATE,
            mandatory=False,
            threshold_value=Decimal("100000"),
            issuing_authority="Certified Valuer",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.HALLMARK_CERTIFICATE,
            mandatory=True,
            issuing_authority="BIS",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.INSURANCE_CERTIFICATE,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="Insurance Company",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.E_WAY_BILL,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="GST Portal",
        ),
    ],
    
    CargoCategory.CASH_CURRENCY: [
        DocumentRequirement(
            doc_type=DocumentationType.BANK_WITHDRAWAL_SLIP,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="Bank",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.SOURCE_OF_FUNDS,
            mandatory=False,
            threshold_value=Decimal("200000"),
            issuing_authority="Self Declaration / CA Certificate",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.IT_RETURNS,
            mandatory=False,
            threshold_value=Decimal("1000000"),
            issuing_authority="Income Tax Department",
        ),
    ],
    
    CargoCategory.ELECTRONICS: [
        DocumentRequirement(
            doc_type=DocumentationType.PURCHASE_INVOICE,
            mandatory=True,
            issuing_authority="Seller",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.WARRANTY_CARD,
            mandatory=False,
            issuing_authority="Manufacturer",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.IMEI_SERIAL,
            mandatory=True,
            issuing_authority="Manufacturer",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.E_WAY_BILL,
            mandatory=False,
            threshold_value=Decimal("50000"),
            issuing_authority="GST Portal",
        ),
    ],
    
    CargoCategory.PHARMACEUTICALS: [
        DocumentRequirement(
            doc_type=DocumentationType.DRUG_LICENSE,
            mandatory=True,
            issuing_authority="State Drug Controller",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.PRESCRIPTION,
            mandatory=True,  # For Schedule H drugs
            issuing_authority="Registered Medical Practitioner",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.COLD_CHAIN_CERTIFICATE,
            mandatory=False,  # For temperature-sensitive
            issuing_authority="Transporter",
        ),
    ],
    
    CargoCategory.HAZARDOUS: [
        DocumentRequirement(
            doc_type=DocumentationType.MSDS,
            mandatory=True,
            issuing_authority="Manufacturer",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.TRANSPORT_PERMIT,
            mandatory=True,
            issuing_authority="Pollution Control Board / RTO",
        ),
        DocumentRequirement(
            doc_type=DocumentationType.INSURANCE_CERTIFICATE,
            mandatory=True,
            issuing_authority="Insurance Company",
        ),
    ],
}


# =============================================================================
# PROHIBITED ITEMS DETECTION
# =============================================================================

PROHIBITED_KEYWORDS = [
    # Drugs
    "cocaine", "heroin", "marijuana", "cannabis", "ganja", "charas", "opium",
    "mdma", "ecstasy", "lsd", "meth", "amphetamine", "narcotic",
    
    # Weapons
    "gun", "pistol", "rifle", "ammunition", "bullet", "explosive", "bomb",
    "grenade", "knife", "sword", "dagger",
    
    # Counterfeit
    "fake currency", "counterfeit", "duplicate notes",
    
    # Others
    "smuggled", "contraband", "illegal", "stolen", "radioactive", "uranium",
    "plutonium", "endangered species", "ivory", "tiger", "rhino horn",
]


class CargoComplianceEngine:
    """
    Cargo Compliance Engine
    
    Responsibilities:
    1. Determine required documentation based on cargo category and value
    2. Validate provided documentation
    3. Detect prohibited items
    4. Manage liability declarations
    5. Handle driver inspections
    """
    
    def __init__(self, redis_client=None, gst_api=None, digilocker=None):
        self.redis = redis_client
        self.gst_api = gst_api
        self.digilocker = digilocker
    
    # =========================================================================
    # DOCUMENTATION REQUIREMENTS
    # =========================================================================
    
    def get_required_documents(
        self,
        category: CargoCategory,
        value: Decimal,
        weight_kg: Optional[Decimal] = None,
        is_interstate: bool = False,
    ) -> List[DocumentRequirement]:
        """Get list of required documents for cargo"""
        requirements = DOCUMENTATION_REQUIREMENTS.get(category, [])
        required = []
        
        for req in requirements:
            # Check if mandatory
            if req.mandatory:
                required.append(req)
                continue
            
            # Check value threshold
            if req.threshold_value and value >= req.threshold_value:
                required.append(req)
                continue
            
            # Check weight threshold
            if req.threshold_weight and weight_kg and weight_kg >= req.threshold_weight:
                required.append(req)
                continue
        
        # E-way bill always required for interstate >₹50,000
        if is_interstate and value >= Decimal("50000"):
            eway_req = DocumentRequirement(
                doc_type=DocumentationType.E_WAY_BILL,
                mandatory=True,
                issuing_authority="GST Portal",
                verification_api="gst_eway_verify",
            )
            if not any(r.doc_type == DocumentationType.E_WAY_BILL for r in required):
                required.append(eway_req)
        
        return required
    
    def validate_documentation(
        self,
        required: List[DocumentRequirement],
        provided: List[CargoDocumentation],
    ) -> Tuple[bool, List[str], List[str]]:
        """
        Validate provided documentation against requirements.
        
        Returns:
            (is_valid, missing_docs, warnings)
        """
        missing = []
        warnings = []
        provided_types = {doc.doc_type for doc in provided}
        
        for req in required:
            if req.mandatory and req.doc_type not in provided_types:
                missing.append(f"{req.doc_type.value} from {req.issuing_authority}")
            elif req.doc_type not in provided_types:
                warnings.append(f"Recommended: {req.doc_type.value}")
        
        # Check document validity
        for doc in provided:
            if doc.expiry_date and doc.expiry_date < datetime.utcnow():
                missing.append(f"{doc.doc_type.value} has expired")
        
        return len(missing) == 0, missing, warnings
    
    async def verify_eway_bill(self, eway_number: str) -> Dict[str, Any]:
        """Verify E-way bill against GST portal"""
        # Validate format (12 digits)
        if not re.match(r"^\d{12}$", eway_number):
            return {
                "valid": False,
                "error": "Invalid E-way bill format. Must be 12 digits.",
            }
        
        if not self.gst_api:
            return {
                "valid": False,
                "error": "GST API not configured",
                "manual_verification_required": True,
            }
        
        try:
            result = await self.gst_api.verify_eway_bill(eway_number)
            return {
                "valid": result.get("status") == "ACTIVE",
                "expiry_date": result.get("valid_upto"),
                "vehicle_number": result.get("vehicle_no"),
                "from_gstin": result.get("from_gstin"),
                "to_gstin": result.get("to_gstin"),
                "total_value": result.get("total_value"),
            }
        except Exception as e:
            return {
                "valid": False,
                "error": str(e),
                "manual_verification_required": True,
            }
    
    # =========================================================================
    # PROHIBITED ITEMS DETECTION
    # =========================================================================
    
    def detect_prohibited_items(self, description: str) -> Tuple[bool, List[str]]:
        """
        Detect potential prohibited items in cargo description.
        
        Returns:
            (is_suspicious, detected_keywords)
        """
        description_lower = description.lower()
        detected = []
        
        for keyword in PROHIBITED_KEYWORDS:
            if keyword in description_lower:
                detected.append(keyword)
        
        return len(detected) > 0, detected
    
    def categorize_cargo(self, description: str, value: Decimal) -> CargoCategory:
        """Auto-categorize cargo based on description"""
        desc_lower = description.lower()
        
        # Precious metals
        if any(word in desc_lower for word in ["gold", "silver", "platinum", "bullion"]):
            return CargoCategory.PRECIOUS_METALS
        
        # Jewelry
        if any(word in desc_lower for word in ["jewelry", "jewellery", "ornament", "necklace", "ring", "bracelet", "diamond"]):
            return CargoCategory.JEWELRY
        
        # Cash
        if any(word in desc_lower for word in ["cash", "currency", "money", "notes"]):
            return CargoCategory.CASH_CURRENCY
        
        # Electronics
        if any(word in desc_lower for word in ["phone", "mobile", "laptop", "computer", "tablet", "camera", "tv", "television"]):
            return CargoCategory.ELECTRONICS
        
        # Pharmaceuticals
        if any(word in desc_lower for word in ["medicine", "drug", "pharmaceutical", "tablet", "injection", "syrup"]):
            return CargoCategory.PHARMACEUTICALS
        
        # Hazardous
        if any(word in desc_lower for word in ["chemical", "acid", "flammable", "gas", "petroleum", "paint"]):
            return CargoCategory.HAZARDOUS
        
        # Perishable
        if any(word in desc_lower for word in ["food", "fruit", "vegetable", "flower", "cake", "ice cream"]):
            return CargoCategory.PERISHABLE
        
        # Fragile
        if any(word in desc_lower for word in ["glass", "ceramic", "mirror", "artwork", "antique"]):
            return CargoCategory.FRAGILE
        
        # Documents
        if any(word in desc_lower for word in ["document", "certificate", "passport", "paper", "file"]):
            return CargoCategory.DOCUMENTS
        
        return CargoCategory.GENERAL
    
    # =========================================================================
    # LIABILITY DECLARATIONS
    # =========================================================================
    
    async def create_liability_declaration(
        self,
        booking_id: str,
        user_id: str,
        role: str,
        name: str,
        phone: str,
        cargo_contents: str,
        estimated_value: Decimal,
        ip_address: str,
        device_id: str,
    ) -> LiabilityDeclaration:
        """Create a new liability declaration (unsigned)"""
        import uuid
        
        declaration = LiabilityDeclaration(
            declaration_id=f"LBD{uuid.uuid4().hex[:12].upper()}",
            booking_id=booking_id,
            declarant_user_id=user_id,
            declarant_role=role,
            declarant_name=name,
            declarant_phone=phone,
            cargo_contents_declared=cargo_contents,
            estimated_value=estimated_value,
            declaration_ip=ip_address,
            declaration_device_id=device_id,
        )
        
        return declaration
    
    async def sign_liability_declaration(
        self,
        declaration: LiabilityDeclaration,
        checkboxes: Dict[str, bool],
        cargo_photos: List[str],
        aadhaar_esign: Optional[str] = None,
    ) -> Tuple[bool, LiabilityDeclaration, List[str]]:
        """
        Sign liability declaration with all checkboxes.
        
        Returns:
            (success, updated_declaration, errors)
        """
        # Update checkboxes
        declaration.is_legal_cargo = checkboxes.get("is_legal_cargo", False)
        declaration.no_prohibited_items = checkboxes.get("no_prohibited_items", False)
        declaration.contents_match_declaration = checkboxes.get("contents_match_declaration", False)
        declaration.sender_liable_for_contents = checkboxes.get("sender_liable_for_contents", False)
        declaration.recipient_liable_for_contents = checkboxes.get("recipient_liable_for_contents", False)
        declaration.driver_not_liable_for_sealed = checkboxes.get("driver_not_liable_for_sealed", False)
        declaration.accept_terms_and_conditions = checkboxes.get("accept_terms_and_conditions", False)
        
        # Add photos
        declaration.cargo_photos_before_sealing = cargo_photos
        
        # Add digital signature if provided
        if aadhaar_esign:
            declaration.digital_signature = aadhaar_esign
        
        # Validate
        is_valid, errors = declaration.is_valid()
        
        if is_valid:
            declaration.declaration_timestamp = datetime.utcnow()
            
            # Store in Redis/DB
            if self.redis:
                await self.redis.setex(
                    f"liability:{declaration.declaration_id}",
                    86400 * 365,  # 1 year retention
                    declaration.__dict__,
                )
        
        return is_valid, declaration, errors
    
    # =========================================================================
    # DRIVER INSPECTION
    # =========================================================================
    
    async def create_inspection(
        self,
        booking_id: str,
        driver_id: str,
        location: Tuple[float, float],
    ) -> CargoInspection:
        """Create new inspection record"""
        import uuid
        
        return CargoInspection(
            inspection_id=f"INS{uuid.uuid4().hex[:12].upper()}",
            booking_id=booking_id,
            driver_id=driver_id,
            inspection_time=datetime.utcnow(),
            package_condition="pending",
            package_sealed=False,
            inspection_location=location,
        )
    
    async def complete_inspection(
        self,
        inspection: CargoInspection,
        condition: str,
        is_sealed: bool,
        documents_provided: List[DocumentationType],
        cargo_photos: List[str],
        issues: List[str],
        accepted: bool,
        rejection_reason: Optional[str] = None,
    ) -> CargoInspection:
        """Complete driver inspection"""
        inspection.package_condition = condition
        inspection.package_sealed = is_sealed
        inspection.documents_provided = documents_provided
        inspection.cargo_photos = cargo_photos
        inspection.issues_found = issues
        inspection.accepted = accepted
        inspection.rejection_reason = rejection_reason
        
        # Auto-escalate if suspicious
        if condition == "suspicious" or "suspicious" in " ".join(issues).lower():
            inspection.escalated_to_support = True
            # TODO: Create support ticket
        
        # Store
        if self.redis:
            await self.redis.setex(
                f"inspection:{inspection.inspection_id}",
                86400 * 365,
                inspection.__dict__,
            )
        
        return inspection
    
    # =========================================================================
    # COMPLIANCE CHECK
    # =========================================================================
    
    async def full_compliance_check(
        self,
        cargo_description: str,
        cargo_value: Decimal,
        cargo_weight_kg: Optional[Decimal],
        pickup_state: str,
        drop_state: str,
        provided_documents: List[CargoDocumentation],
        liability_declaration: Optional[LiabilityDeclaration],
    ) -> Dict[str, Any]:
        """
        Perform full compliance check for cargo booking.
        
        Returns comprehensive compliance status.
        """
        result = {
            "compliant": True,
            "category": None,
            "blocking_issues": [],
            "warnings": [],
            "required_documents": [],
            "missing_documents": [],
            "prohibited_detected": False,
            "prohibited_keywords": [],
            "liability_valid": False,
            "eway_required": False,
            "eway_verified": False,
        }
        
        # 1. Detect prohibited items
        is_suspicious, keywords = self.detect_prohibited_items(cargo_description)
        if is_suspicious:
            result["compliant"] = False
            result["prohibited_detected"] = True
            result["prohibited_keywords"] = keywords
            result["blocking_issues"].append(
                f"Prohibited items detected: {', '.join(keywords)}. Booking blocked."
            )
            return result
        
        # 2. Categorize cargo
        category = self.categorize_cargo(cargo_description, cargo_value)
        result["category"] = category.value
        
        # 3. Get required documents
        is_interstate = pickup_state.lower() != drop_state.lower()
        required = self.get_required_documents(
            category=category,
            value=cargo_value,
            weight_kg=cargo_weight_kg,
            is_interstate=is_interstate,
        )
        result["required_documents"] = [r.doc_type.value for r in required]
        
        # 4. Validate documentation
        docs_valid, missing, warnings = self.validate_documentation(required, provided_documents)
        result["missing_documents"] = missing
        result["warnings"].extend(warnings)
        
        if not docs_valid:
            result["compliant"] = False
            result["blocking_issues"].extend([f"Missing document: {m}" for m in missing])
        
        # 5. Check E-way bill
        if is_interstate and cargo_value >= Decimal("50000"):
            result["eway_required"] = True
            eway_doc = next(
                (d for d in provided_documents if d.doc_type == DocumentationType.E_WAY_BILL),
                None
            )
            if eway_doc:
                eway_result = await self.verify_eway_bill(eway_doc.doc_number)
                result["eway_verified"] = eway_result.get("valid", False)
                if not result["eway_verified"]:
                    result["compliant"] = False
                    result["blocking_issues"].append(
                        f"E-way bill verification failed: {eway_result.get('error', 'Unknown error')}"
                    )
            else:
                result["compliant"] = False
                result["blocking_issues"].append("E-way bill required for interstate cargo >₹50,000")
        
        # 6. Validate liability declaration
        if liability_declaration:
            is_valid, errors = liability_declaration.is_valid()
            result["liability_valid"] = is_valid
            if not is_valid:
                result["compliant"] = False
                result["blocking_issues"].extend([f"Liability declaration: {e}" for e in errors])
        else:
            result["compliant"] = False
            result["blocking_issues"].append("Liability declaration required for cargo booking")
        
        # 7. Special category warnings
        if category == CargoCategory.PRECIOUS_METALS:
            result["warnings"].append(
                "Precious metals: Ensure hallmark certificate and purchase invoice are ready for inspection"
            )
        elif category == CargoCategory.CASH_CURRENCY:
            result["warnings"].append(
                "Cash transport: Driver may request source documentation. Keep bank slips ready."
            )
        elif category == CargoCategory.PHARMACEUTICALS:
            result["warnings"].append(
                "Pharmaceuticals: Prescription required for Schedule H drugs"
            )
        
        return result
