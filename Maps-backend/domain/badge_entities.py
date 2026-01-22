"""
Badge and Compliance Entities for Driver Verification System.

Defines badge lifecycle, document expiry tracking, and compliance status.
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum


class BadgeStatus(str, Enum):
    """Badge status enumeration."""
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    SUSPENDED = "SUSPENDED"
    PENDING = "PENDING"


class DocumentType(str, Enum):
    """Driver document types."""
    LICENSE = "LICENSE"
    RC = "RC"  # Registration Certificate
    INSURANCE = "INSURANCE"
    PAN = "PAN"
    AADHAAR = "AADHAAR"
    FITNESS = "FITNESS"
    PUC = "PUC"  # Pollution Under Control
    POLICE_VERIFICATION = "POLICE_VERIFICATION"
    HEALTH_INSURANCE = "HEALTH_INSURANCE"
    TERM_INSURANCE = "TERM_INSURANCE"


class DocumentStatus(str, Enum):
    """Document status enumeration."""
    VALID = "VALID"
    EXPIRING_SOON = "EXPIRING_SOON"  # 30 days out
    CRITICAL = "CRITICAL"  # 7 days out
    EXPIRED = "EXPIRED"
    MISSING = "MISSING"


class DriverComplianceStatus(str, Enum):
    """Driver compliance status enumeration."""
    ACTIVE = "ACTIVE"
    SUSPENDED_COMPLIANCE = "SUSPENDED_COMPLIANCE"
    PENDING_VERIFICATION = "PENDING_VERIFICATION"
    EXPIRED_BADGE = "EXPIRED_BADGE"


class DocumentRecord(BaseModel):
    """
    Document record with expiry tracking.
    
    Stores document metadata including expiry dates for compliance monitoring.
    """
    document_type: DocumentType = Field(..., description="Type of document")
    document_id: str = Field(..., description="Document ID number (e.g., License number)")
    file_path: str = Field(..., description="Path to stored document file")
    issue_date: Optional[str] = Field(None, description="Document issue date (ISO format)")
    expiry_date: str = Field(..., description="Document expiry date (ISO format)")
    uploaded_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Upload timestamp")
    verified_at: Optional[str] = Field(None, description="Verification timestamp")
    verified_by: Optional[str] = Field(None, description="Agent/Admin who verified")
    status: DocumentStatus = Field(default=DocumentStatus.VALID, description="Current document status")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_type": "LICENSE",
                "document_id": "DL-1234567890",
                "file_path": "/documents/driver-123/license.pdf",
                "issue_date": "2023-01-15T00:00:00Z",
                "expiry_date": "2028-01-15T00:00:00Z",
                "uploaded_at": "2024-01-10T10:30:00Z",
                "verified_at": "2024-01-10T11:00:00Z",
                "verified_by": "compliance-audit",
                "status": "VALID"
            }
        }


class DriverBadge(BaseModel):
    """
    Verified Driver Badge with 1-year trust lifecycle.
    
    Generated automatically when all mandatory documents are verified.
    """
    driver_id: str = Field(..., description="Driver identifier")
    badge_id: str = Field(..., description="Unique badge identifier")
    issue_date: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Badge issue date (ISO format)")
    expiry_date: str = Field(..., description="Badge expiry date (ISO format) - IssueDate + 365 days")
    status: BadgeStatus = Field(default=BadgeStatus.ACTIVE, description="Badge status")
    verified_documents: List[DocumentType] = Field(default_factory=list, description="List of verified document types")
    generated_by: str = Field(default="compliance-audit", description="Agent that generated the badge")
    generated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat(), description="Badge generation timestamp")
    
    class Config:
        json_schema_extra = {
            "example": {
                "driver_id": "driver-123",
                "badge_id": "badge-abc-xyz",
                "issue_date": "2024-01-15T10:00:00Z",
                "expiry_date": "2025-01-15T10:00:00Z",
                "status": "ACTIVE",
                "verified_documents": ["LICENSE", "RC", "INSURANCE", "PAN", "AADHAAR"],
                "generated_by": "compliance-audit",
                "generated_at": "2024-01-15T10:00:00Z"
            }
        }
    
    @classmethod
    def create_new(cls, driver_id: str, verified_documents: List[DocumentType], generated_by: str = "compliance-audit") -> "DriverBadge":
        """
        Create a new badge with automatic expiry date (IssueDate + 365 days).
        
        Args:
            driver_id: Driver identifier
            verified_documents: List of verified document types
            generated_by: Agent that generated the badge
            
        Returns:
            New DriverBadge instance
        """
        import uuid
        
        issue_date = datetime.utcnow()
        expiry_date = issue_date + timedelta(days=365)  # 1-year trust rule
        
        return cls(
            driver_id=driver_id,
            badge_id=f"badge-{uuid.uuid4().hex[:12]}",
            issue_date=issue_date.isoformat(),
            expiry_date=expiry_date.isoformat(),
            status=BadgeStatus.ACTIVE,
            verified_documents=verified_documents,
            generated_by=generated_by,
            generated_at=issue_date.isoformat()
        )


class DocumentExpiryWarning(BaseModel):
    """
    Document expiry warning for driver dashboard.
    
    Generated based on days until expiry.
    """
    document_type: DocumentType = Field(..., description="Document type")
    document_id: str = Field(..., description="Document ID")
    expiry_date: str = Field(..., description="Expiry date (ISO format)")
    days_until_expiry: int = Field(..., description="Days until expiry")
    warning_level: str = Field(..., description="Warning level: 'EXPIRING_SOON' (30 days) or 'CRITICAL' (7 days)")
    message: str = Field(..., description="Warning message for driver")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_type": "LICENSE",
                "document_id": "DL-1234567890",
                "expiry_date": "2024-02-15T00:00:00Z",
                "days_until_expiry": 25,
                "warning_level": "EXPIRING_SOON",
                "message": "Your License is expiring in 25 days. Please renew to continue driving."
            }
        }


class DriverComplianceStatusResponse(BaseModel):
    """
    Driver compliance status response with document expiry and badge validity.
    
    Used by /driver/status endpoint.
    """
    driver_id: str = Field(..., description="Driver identifier")
    compliance_status: DriverComplianceStatus = Field(..., description="Overall compliance status")
    badge: Optional[DriverBadge] = Field(None, description="Driver badge information")
    documents: List[DocumentRecord] = Field(default_factory=list, description="All driver documents")
    expiry_warnings: List[DocumentExpiryWarning] = Field(default_factory=list, description="Active expiry warnings")
    blocked_endpoints: List[str] = Field(default_factory=list, description="Blocked endpoints if suspended")
    action_required: Optional[str] = Field(None, description="Action item for driver if blocked")
    audit_trail: List[Dict[str, Any]] = Field(default_factory=list, description="Badge generation and verification audit trail")
    
    class Config:
        json_schema_extra = {
            "example": {
                "driver_id": "driver-123",
                "compliance_status": "ACTIVE",
                "badge": {
                    "badge_id": "badge-abc-xyz",
                    "issue_date": "2024-01-15T10:00:00Z",
                    "expiry_date": "2025-01-15T10:00:00Z",
                    "status": "ACTIVE"
                },
                "documents": [],
                "expiry_warnings": [],
                "blocked_endpoints": [],
                "action_required": None,
                "audit_trail": [
                    {
                        "event": "BADGE_GENERATED",
                        "timestamp": "2024-01-15T10:00:00Z",
                        "agent": "compliance-audit",
                        "details": "All mandatory documents verified"
                    }
                ]
            }
        }


