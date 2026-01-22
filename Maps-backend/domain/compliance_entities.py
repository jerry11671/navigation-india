"""
Compliance Domain Entities - Audit and compliance tracking.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class ComplianceIssueType(str, Enum):
    """Types of compliance issues."""
    INSURANCE_GAP = "INSURANCE_GAP"
    DOCUMENT_EXPIRED = "DOCUMENT_EXPIRED"
    CAPACITY_EXCEEDED = "CAPACITY_EXCEEDED"
    MISSING_DOCUMENT = "MISSING_DOCUMENT"
    POLICE_VERIFICATION_EXPIRED = "POLICE_VERIFICATION_EXPIRED"


class ComplianceSeverity(str, Enum):
    """Severity levels for compliance issues."""
    NON_BLOCKING_WARNING = "NON_BLOCKING_WARNING"
    BLOCKING = "BLOCKING"
    SUSPENSION_REQUIRED = "SUSPENSION_REQUIRED"


@dataclass
class ComplianceIssue:
    """Compliance issue entity."""
    issue_id: str
    driver_id: str
    issue_type: ComplianceIssueType
    severity: ComplianceSeverity
    description: str
    document_type: Optional[str] = None
    expiry_date: Optional[str] = None
    detected_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    resolved: bool = False
    resolved_at: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "issue_id": self.issue_id,
            "driver_id": self.driver_id,
            "issue_type": self.issue_type.value,
            "severity": self.severity.value,
            "description": self.description,
            "document_type": self.document_type,
            "expiry_date": self.expiry_date,
            "detected_at": self.detected_at,
            "resolved": self.resolved,
            "resolved_at": self.resolved_at,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ComplianceIssue":
        """Create from dictionary."""
        return cls(
            issue_id=data["issue_id"],
            driver_id=data["driver_id"],
            issue_type=ComplianceIssueType(data["issue_type"]),
            severity=ComplianceSeverity(data["severity"]),
            description=data["description"],
            document_type=data.get("document_type"),
            expiry_date=data.get("expiry_date"),
            detected_at=data.get("detected_at", datetime.utcnow().isoformat()),
            resolved=data.get("resolved", False),
            resolved_at=data.get("resolved_at"),
            metadata=data.get("metadata", {})
        )


@dataclass
class AuditResult:
    """Result of a compliance audit."""
    audit_id: str
    audit_date: str
    total_drivers_scanned: int
    issues_found: int
    drivers_suspended: int
    warnings_issued: int
    issues: List[ComplianceIssue] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "audit_id": self.audit_id,
            "audit_date": self.audit_date,
            "total_drivers_scanned": self.total_drivers_scanned,
            "issues_found": self.issues_found,
            "drivers_suspended": self.drivers_suspended,
            "warnings_issued": self.warnings_issued,
            "issues": [issue.to_dict() for issue in self.issues]
        }

