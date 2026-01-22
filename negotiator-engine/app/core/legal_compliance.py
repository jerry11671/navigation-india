"""
Legal Compliance & Terms System - Level 2100

Features:
- Terms & Conditions management
- Privacy Policy management
- Scroll-to-agree enforcement
- Version tracking
- First-time app compliance flow
- Terms may change notice
- SVP/SRE monitoring system
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4


class DocumentType(str, Enum):
    TERMS_AND_CONDITIONS = "terms_and_conditions"
    PRIVACY_POLICY = "privacy_policy"
    REFUND_POLICY = "refund_policy"
    CANCELLATION_POLICY = "cancellation_policy"
    DRIVER_AGREEMENT = "driver_agreement"
    CARGO_LIABILITY = "cargo_liability"
    SAFETY_GUIDELINES = "safety_guidelines"
    COMMUNITY_GUIDELINES = "community_guidelines"
    DATA_PROCESSING = "data_processing"
    COOKIE_POLICY = "cookie_policy"


class UserType(str, Enum):
    CUSTOMER = "customer"
    DRIVER = "driver"
    ADMIN = "admin"


class ConsentStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class LegalDocument:
    document_id: str
    document_type: DocumentType
    version: str
    title: str
    content: str
    summary: str
    
    effective_date: datetime
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    is_active: bool = True
    is_mandatory: bool = True
    
    applicable_to: List[UserType] = field(default_factory=lambda: [UserType.CUSTOMER, UserType.DRIVER])
    
    min_scroll_percentage: int = 100  # Must scroll to bottom
    min_read_time_seconds: int = 30   # Minimum time before accepting
    
    changes_summary: Optional[str] = None  # What changed from previous version


@dataclass
class UserConsent:
    consent_id: str
    user_id: str
    user_type: UserType
    
    document_id: str
    document_type: DocumentType
    document_version: str
    
    status: ConsentStatus
    
    scroll_percentage: int = 0
    time_spent_seconds: int = 0
    
    accepted_at: Optional[datetime] = None
    ip_address: Optional[str] = None
    device_info: Optional[str] = None
    
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class FirstTimeComplianceCheck:
    user_id: str
    user_type: UserType
    
    required_documents: List[str]
    accepted_documents: List[str]
    pending_documents: List[str]
    
    is_complete: bool = False
    completed_at: Optional[datetime] = None
    
    can_proceed: bool = False


# Current document versions
CURRENT_VERSIONS = {
    DocumentType.TERMS_AND_CONDITIONS: "3.2.0",
    DocumentType.PRIVACY_POLICY: "2.1.0",
    DocumentType.REFUND_POLICY: "1.5.0",
    DocumentType.CANCELLATION_POLICY: "2.0.0",
    DocumentType.DRIVER_AGREEMENT: "4.0.0",
    DocumentType.CARGO_LIABILITY: "1.2.0",
    DocumentType.SAFETY_GUIDELINES: "1.1.0",
}


class LegalComplianceEngine:
    """
    Legal Compliance Management System
    
    Key Features:
    - Scroll-to-agree enforcement (must scroll to bottom)
    - Minimum read time before accepting
    - Version tracking with change notifications
    - First-time app usage compliance flow
    - Terms may change at any time notice
    """
    
    def __init__(self, db_client=None, notification_service=None):
        self.db = db_client
        self.notifications = notification_service
        
        # In-memory stores
        self._documents: Dict[str, LegalDocument] = {}
        self._consents: Dict[str, List[UserConsent]] = {}  # user_id -> consents
        
        # Initialize default documents
        self._init_default_documents()
    
    def _init_default_documents(self):
        """Initialize default legal documents"""
        
        # Terms and Conditions
        self._documents["terms_v3.2.0"] = LegalDocument(
            document_id="terms_v3.2.0",
            document_type=DocumentType.TERMS_AND_CONDITIONS,
            version="3.2.0",
            title="Terms and Conditions",
            summary="Navigate platform usage terms",
            content=self._get_terms_content(),
            effective_date=datetime(2026, 1, 1),
            min_scroll_percentage=100,
            min_read_time_seconds=60,
            changes_summary="Updated cancellation policy and driver penalty terms",
        )
        
        # Privacy Policy
        self._documents["privacy_v2.1.0"] = LegalDocument(
            document_id="privacy_v2.1.0",
            document_type=DocumentType.PRIVACY_POLICY,
            version="2.1.0",
            title="Privacy Policy",
            summary="How we collect, use, and protect your data",
            content=self._get_privacy_content(),
            effective_date=datetime(2026, 1, 1),
            min_scroll_percentage=100,
            min_read_time_seconds=45,
        )
        
        # Cancellation Policy
        self._documents["cancel_v2.0.0"] = LegalDocument(
            document_id="cancel_v2.0.0",
            document_type=DocumentType.CANCELLATION_POLICY,
            version="2.0.0",
            title="Cancellation Policy",
            summary="Booking cancellation terms and charges",
            content=self._get_cancellation_content(),
            effective_date=datetime(2026, 1, 1),
            min_scroll_percentage=100,
            min_read_time_seconds=30,
        )
        
        # Driver Agreement
        self._documents["driver_v4.0.0"] = LegalDocument(
            document_id="driver_v4.0.0",
            document_type=DocumentType.DRIVER_AGREEMENT,
            version="4.0.0",
            title="Driver Partner Agreement",
            summary="Terms for driver partners including penalties and compliance",
            content=self._get_driver_agreement_content(),
            effective_date=datetime(2026, 1, 1),
            applicable_to=[UserType.DRIVER],
            min_scroll_percentage=100,
            min_read_time_seconds=120,
            changes_summary="Updated penalty structure and 30-day clearance terms",
        )
    
    def _get_terms_content(self) -> str:
        return """
NAVIGATE TECHNOLOGIES PVT LTD
TERMS AND CONDITIONS
Version 3.2.0 | Effective: January 1, 2026

IMPORTANT: PLEASE READ THESE TERMS CAREFULLY BEFORE USING THE NAVIGATE PLATFORM.

1. ACCEPTANCE OF TERMS
By accessing or using the Navigate platform ("Service"), you agree to be bound by these Terms and Conditions. If you do not agree, do not use the Service.

2. TERMS MAY CHANGE
Navigate reserves the right to modify these terms at any time without prior notice. Continued use of the Service after changes constitutes acceptance of the modified terms. We recommend reviewing these terms periodically.

3. SERVICE DESCRIPTION
Navigate provides a technology platform connecting riders with driver partners for transportation and logistics services across five vehicle phases.

4. USER RESPONSIBILITIES
- Provide accurate information during registration
- Maintain account security
- Comply with all applicable laws
- Not engage in illegal activities during rides
- Accept liability for cargo contents

5. PAYMENT TERMS
- All payments are processed through approved payment gateways (UPI, Razorpay)
- Cash payments are NOT accepted
- Prices include applicable taxes (SGST, CGST, IGST)
- Platform fee of 5% applies to all bookings

6. CANCELLATION POLICY
- 10% cancellation charge for valid reasons (driver delay, emergency)
- 100% charge for change of mind or no longer needed
- Driver receives compensation as per policy
- See Cancellation Policy for full details

7. REFUND POLICY
- Refunds are rare and require Level 4 admin approval
- Processing time: 7-14 business days if approved
- Navigate reserves the right to reject refund requests

8. LIABILITY
- Navigate is not liable for driver actions
- Users are responsible for cargo contents
- Maximum liability limited to booking amount

9. DISPUTE RESOLUTION
- Disputes will be resolved through arbitration
- Jurisdiction: Bangalore, Karnataka, India

10. TERMINATION
Navigate may terminate accounts for policy violations without notice.

By clicking "I Agree", you confirm that you have read, understood, and agree to these Terms and Conditions.
"""
    
    def _get_privacy_content(self) -> str:
        return """
NAVIGATE TECHNOLOGIES PVT LTD
PRIVACY POLICY
Version 2.1.0 | Effective: January 1, 2026

1. INFORMATION WE COLLECT
- Personal information (name, phone, email)
- Location data during rides
- Payment information
- Device information
- Usage data

2. HOW WE USE YOUR DATA
- To provide transportation services
- To process payments
- To improve our services
- For safety and security
- To comply with legal requirements

3. DATA SHARING
We may share data with:
- Driver partners (limited info for service delivery)
- Payment processors
- Law enforcement (when required)
- Service providers

4. DATA RETENTION
- Active account data: Duration of account
- Ride history: 7 years (legal requirement)
- Payment data: As per RBI guidelines

5. YOUR RIGHTS
- Access your data
- Request correction
- Request deletion (subject to legal requirements)
- Opt-out of marketing

6. SECURITY
We implement industry-standard security measures to protect your data.

7. COOKIES
We use cookies for functionality and analytics.

8. CHANGES TO POLICY
We may update this policy. Check periodically for changes.

9. CONTACT
privacy@navigate.in

By clicking "I Agree", you consent to our data practices as described in this Privacy Policy.
"""
    
    def _get_cancellation_content(self) -> str:
        return """
NAVIGATE TECHNOLOGIES PVT LTD
CANCELLATION POLICY
Version 2.0.0 | Effective: January 1, 2026

1. CUSTOMER CANCELLATION

1.1 Valid Reasons (10% Charge)
- Driver delay beyond 15 minutes
- Emergency situation
- Wrong pickup location entered
- Vehicle issue
- Driver behavior concern

1.2 Full Charge (100%)
- Change of mind
- No longer needed
- Found alternative transport
- No valid reason provided

2. DRIVER COMPENSATION
- For 10% cancellation: Driver receives 9% (after tax)
- For 100% cancellation: Driver receives 10%

3. DRIVER CANCELLATION
- Drivers may cancel only for valid reasons
- Repeated cancellations result in penalties
- Account suspension for excessive cancellations

4. REFUND PROCESSING
- Refunds (if approved) processed within 7-14 business days
- Refunds require Level 4 admin approval
- Refunds are rare and not guaranteed

5. NO-SHOW POLICY
- Customer no-show: Full fare charged
- Driver no-show: Full refund + compensation

By using Navigate, you agree to this Cancellation Policy.
"""
    
    def _get_driver_agreement_content(self) -> str:
        return """
NAVIGATE TECHNOLOGIES PVT LTD
DRIVER PARTNER AGREEMENT
Version 4.0.0 | Effective: January 1, 2026

IMPORTANT: THIS AGREEMENT CONTAINS PENALTY CLAUSES. READ CAREFULLY.

1. PARTNERSHIP TERMS
You are an independent contractor, not an employee of Navigate.

2. COMPLIANCE REQUIREMENTS
- Valid driving license
- Vehicle registration and insurance
- Background verification
- Periodic document updates

3. SERVICE STANDARDS
- Professional behavior at all times
- Follow designated routes
- Complete rides as booked
- Maintain vehicle cleanliness and safety

4. PENALTY STRUCTURE

Navigate reserves the right to deduct penalties from your account for:

| Violation | Penalty Amount |
|-----------|----------------|
| Cancellation | ₹100 |
| Misbehavior | ₹500 |
| Dropping rider midway | ₹2,000 |
| Route deviation | ₹200 |
| Overcharging | ₹500 |
| Safety violation | ₹1,000 |
| Illegal activity | ₹10,000 |
| Document fraud | ₹5,000 |
| Harassment | ₹5,000 |
| Intoxication | ₹3,000 |

5. PENALTY CLEARANCE
- You have 30 BUSINESS DAYS to clear any penalty
- Failure to pay results in:
  * Account suspension
  * Legal action
  * Credit score impact
  * Police complaint (for serious violations)

6. DEDUCTION RIGHTS
Navigate can deduct any amount as per compliance from your earnings or wallet for:
- Misbehavior with customers
- Dropping rider/cargo midway
- Illegal activity during ride
- Non-compliance with platform rules
- Damage to customer property
- Any violation of this agreement

7. DISPUTE PROCESS
- You may dispute penalties within 7 days
- Disputes reviewed within 14 days
- Navigate's decision is final

8. TERMINATION
- Navigate may terminate partnership immediately for serious violations
- Outstanding penalties remain payable after termination

9. LEGAL ACTION
Unpaid penalties after 30 days will result in:
- Legal notice
- Civil suit for recovery
- Criminal complaint (if applicable)

By clicking "I Agree", you acknowledge that you have read, understood, and agree to all terms including the penalty structure and Navigate's right to deduct amounts from your account.
"""
    
    # =========================================================================
    # CONSENT MANAGEMENT
    # =========================================================================
    
    async def get_required_documents(self, user_type: UserType) -> List[LegalDocument]:
        """Get all required documents for a user type"""
        return [
            doc for doc in self._documents.values()
            if doc.is_active and doc.is_mandatory and user_type in doc.applicable_to
        ]
    
    async def check_first_time_compliance(
        self,
        user_id: str,
        user_type: UserType,
    ) -> FirstTimeComplianceCheck:
        """Check if user has completed first-time compliance"""
        required_docs = await self.get_required_documents(user_type)
        user_consents = self._consents.get(user_id, [])
        
        accepted_doc_ids = [
            c.document_id for c in user_consents
            if c.status == ConsentStatus.ACCEPTED
        ]
        
        required_ids = [doc.document_id for doc in required_docs]
        pending_ids = [did for did in required_ids if did not in accepted_doc_ids]
        
        is_complete = len(pending_ids) == 0
        
        return FirstTimeComplianceCheck(
            user_id=user_id,
            user_type=user_type,
            required_documents=required_ids,
            accepted_documents=accepted_doc_ids,
            pending_documents=pending_ids,
            is_complete=is_complete,
            completed_at=datetime.utcnow() if is_complete else None,
            can_proceed=is_complete,
        )
    
    async def record_scroll_progress(
        self,
        user_id: str,
        document_id: str,
        scroll_percentage: int,
        time_spent_seconds: int,
    ) -> Dict[str, Any]:
        """Record user's scroll progress on a document"""
        doc = self._documents.get(document_id)
        if not doc:
            return {"error": "Document not found"}
        
        can_accept = (
            scroll_percentage >= doc.min_scroll_percentage and
            time_spent_seconds >= doc.min_read_time_seconds
        )
        
        return {
            "document_id": document_id,
            "scroll_percentage": scroll_percentage,
            "time_spent_seconds": time_spent_seconds,
            "min_scroll_required": doc.min_scroll_percentage,
            "min_time_required": doc.min_read_time_seconds,
            "can_accept": can_accept,
            "message": "Scroll to bottom and read for at least {} seconds".format(
                doc.min_read_time_seconds
            ) if not can_accept else "You can now accept",
        }
    
    async def accept_document(
        self,
        user_id: str,
        user_type: UserType,
        document_id: str,
        scroll_percentage: int,
        time_spent_seconds: int,
        ip_address: Optional[str] = None,
        device_info: Optional[str] = None,
    ) -> UserConsent:
        """Accept a legal document"""
        doc = self._documents.get(document_id)
        if not doc:
            raise ValueError("Document not found")
        
        # Validate scroll and time requirements
        if scroll_percentage < doc.min_scroll_percentage:
            raise ValueError(
                f"Must scroll to {doc.min_scroll_percentage}% of document. "
                f"Current: {scroll_percentage}%"
            )
        
        if time_spent_seconds < doc.min_read_time_seconds:
            raise ValueError(
                f"Must spend at least {doc.min_read_time_seconds} seconds reading. "
                f"Current: {time_spent_seconds}s"
            )
        
        consent = UserConsent(
            consent_id=f"CON{uuid4().hex[:10].upper()}",
            user_id=user_id,
            user_type=user_type,
            document_id=document_id,
            document_type=doc.document_type,
            document_version=doc.version,
            status=ConsentStatus.ACCEPTED,
            scroll_percentage=scroll_percentage,
            time_spent_seconds=time_spent_seconds,
            accepted_at=datetime.utcnow(),
            ip_address=ip_address,
            device_info=device_info,
        )
        
        if user_id not in self._consents:
            self._consents[user_id] = []
        self._consents[user_id].append(consent)
        
        return consent
    
    async def check_terms_updates(
        self,
        user_id: str,
        user_type: UserType,
    ) -> List[LegalDocument]:
        """Check if user needs to accept updated terms"""
        required_docs = await self.get_required_documents(user_type)
        user_consents = self._consents.get(user_id, [])
        
        updates_needed = []
        
        for doc in required_docs:
            # Find user's consent for this document type
            user_consent = next(
                (c for c in user_consents 
                 if c.document_type == doc.document_type and c.status == ConsentStatus.ACCEPTED),
                None
            )
            
            if not user_consent:
                updates_needed.append(doc)
            elif user_consent.document_version != doc.version:
                # New version available
                updates_needed.append(doc)
        
        return updates_needed
    
    async def get_document(self, document_id: str) -> Optional[LegalDocument]:
        """Get a specific document"""
        return self._documents.get(document_id)
    
    async def get_user_consents(self, user_id: str) -> List[UserConsent]:
        """Get all consents for a user"""
        return self._consents.get(user_id, [])


# =========================================================================
# SVP/SRE MONITORING SYSTEM
# =========================================================================

class AlertSeverity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class DeviationType(str, Enum):
    FLOW_DEVIATION = "flow_deviation"
    PERFORMANCE_DEGRADATION = "performance_degradation"
    ERROR_SPIKE = "error_spike"
    SECURITY_ANOMALY = "security_anomaly"
    COMPLIANCE_VIOLATION = "compliance_violation"
    PAYMENT_ANOMALY = "payment_anomaly"
    SLA_BREACH = "sla_breach"


@dataclass
class SystemAlert:
    alert_id: str
    severity: AlertSeverity
    deviation_type: DeviationType
    
    title: str
    description: str
    
    affected_service: str
    affected_endpoint: Optional[str] = None
    
    metric_name: Optional[str] = None
    expected_value: Optional[float] = None
    actual_value: Optional[float] = None
    threshold: Optional[float] = None
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    
    acknowledged_by: Optional[str] = None
    resolution_notes: Optional[str] = None
    
    auto_remediation_attempted: bool = False
    auto_remediation_success: bool = False


@dataclass
class FlowStandard:
    flow_id: str
    flow_name: str
    description: str
    
    expected_steps: List[str]
    max_duration_seconds: int
    
    success_rate_threshold: float = 0.95
    error_rate_threshold: float = 0.05
    latency_p99_threshold_ms: int = 5000


class SVPSREMonitoringEngine:
    """
    Senior Vice President / Site Reliability Engineering Monitoring System
    
    Tracks:
    - Flow deviations from expected behavior
    - Performance anomalies
    - Error spikes
    - Compliance violations
    - Security anomalies
    
    Alerts SVP/SRE team for immediate action.
    """
    
    # Standard flows to monitor
    STANDARD_FLOWS = {
        "booking_creation": FlowStandard(
            flow_id="booking_creation",
            flow_name="Booking Creation Flow",
            description="Customer creates a booking",
            expected_steps=[
                "vehicle_selection",
                "fare_estimation",
                "kyc_verification",
                "payment_initiation",
                "booking_confirmation",
                "driver_search",
            ],
            max_duration_seconds=120,
        ),
        "driver_assignment": FlowStandard(
            flow_id="driver_assignment",
            flow_name="Driver Assignment Flow",
            description="Driver is assigned to booking",
            expected_steps=[
                "driver_notification",
                "driver_acceptance",
                "assignment_confirmation",
                "eta_calculation",
                "customer_notification",
            ],
            max_duration_seconds=300,
        ),
        "payment_processing": FlowStandard(
            flow_id="payment_processing",
            flow_name="Payment Processing Flow",
            description="Payment is processed",
            expected_steps=[
                "payment_initiation",
                "gateway_request",
                "gateway_response",
                "payment_confirmation",
                "receipt_generation",
            ],
            max_duration_seconds=60,
        ),
        "sos_handling": FlowStandard(
            flow_id="sos_handling",
            flow_name="SOS Emergency Flow",
            description="SOS alert is handled",
            expected_steps=[
                "sos_triggered",
                "support_notified",
                "support_acknowledged",
                "action_taken",
                "resolution",
            ],
            max_duration_seconds=180,
        ),
    }
    
    def __init__(self, notification_service=None, db_client=None):
        self.notifications = notification_service
        self.db = db_client
        
        # In-memory stores
        self._alerts: Dict[str, SystemAlert] = {}
        self._flow_executions: Dict[str, List[Dict]] = {}
        self._metrics: Dict[str, List[Dict]] = {}
    
    async def track_flow_step(
        self,
        flow_id: str,
        execution_id: str,
        step_name: str,
        status: str,
        duration_ms: int,
        metadata: Optional[Dict] = None,
    ):
        """Track a step in a flow execution"""
        if execution_id not in self._flow_executions:
            self._flow_executions[execution_id] = []
        
        self._flow_executions[execution_id].append({
            "flow_id": flow_id,
            "step_name": step_name,
            "status": status,
            "duration_ms": duration_ms,
            "timestamp": datetime.utcnow().isoformat(),
            "metadata": metadata,
        })
        
        # Check for deviations
        await self._check_flow_deviation(flow_id, execution_id)
    
    async def _check_flow_deviation(self, flow_id: str, execution_id: str):
        """Check if flow execution deviates from standard"""
        standard = self.STANDARD_FLOWS.get(flow_id)
        if not standard:
            return
        
        execution = self._flow_executions.get(execution_id, [])
        
        # Check step order
        executed_steps = [s["step_name"] for s in execution]
        expected_steps = standard.expected_steps[:len(executed_steps)]
        
        if executed_steps != expected_steps:
            await self._create_alert(
                severity=AlertSeverity.HIGH,
                deviation_type=DeviationType.FLOW_DEVIATION,
                title=f"Flow Deviation: {standard.flow_name}",
                description=f"Expected steps: {expected_steps}, Got: {executed_steps}",
                affected_service=flow_id,
            )
        
        # Check for errors
        errors = [s for s in execution if s["status"] == "error"]
        if errors:
            await self._create_alert(
                severity=AlertSeverity.CRITICAL,
                deviation_type=DeviationType.ERROR_SPIKE,
                title=f"Error in Flow: {standard.flow_name}",
                description=f"Error at step: {errors[-1]['step_name']}",
                affected_service=flow_id,
            )
        
        # Check duration
        total_duration = sum(s["duration_ms"] for s in execution)
        if total_duration > standard.max_duration_seconds * 1000:
            await self._create_alert(
                severity=AlertSeverity.MEDIUM,
                deviation_type=DeviationType.PERFORMANCE_DEGRADATION,
                title=f"Slow Flow: {standard.flow_name}",
                description=f"Duration: {total_duration}ms, Threshold: {standard.max_duration_seconds * 1000}ms",
                affected_service=flow_id,
                expected_value=standard.max_duration_seconds * 1000,
                actual_value=total_duration,
            )
    
    async def record_metric(
        self,
        metric_name: str,
        value: float,
        service: str,
        endpoint: Optional[str] = None,
    ):
        """Record a metric value"""
        if metric_name not in self._metrics:
            self._metrics[metric_name] = []
        
        self._metrics[metric_name].append({
            "value": value,
            "service": service,
            "endpoint": endpoint,
            "timestamp": datetime.utcnow().isoformat(),
        })
        
        # Keep only last 1000 values
        self._metrics[metric_name] = self._metrics[metric_name][-1000:]
    
    async def _create_alert(
        self,
        severity: AlertSeverity,
        deviation_type: DeviationType,
        title: str,
        description: str,
        affected_service: str,
        affected_endpoint: Optional[str] = None,
        expected_value: Optional[float] = None,
        actual_value: Optional[float] = None,
    ) -> SystemAlert:
        """Create a system alert"""
        alert = SystemAlert(
            alert_id=f"ALT{uuid4().hex[:10].upper()}",
            severity=severity,
            deviation_type=deviation_type,
            title=title,
            description=description,
            affected_service=affected_service,
            affected_endpoint=affected_endpoint,
            expected_value=expected_value,
            actual_value=actual_value,
        )
        
        self._alerts[alert.alert_id] = alert
        
        # Notify SVP/SRE team
        await self._notify_sre_team(alert)
        
        return alert
    
    async def _notify_sre_team(self, alert: SystemAlert):
        """Notify SRE team about alert"""
        if self.notifications:
            priority_map = {
                AlertSeverity.CRITICAL: "critical",
                AlertSeverity.HIGH: "high",
                AlertSeverity.MEDIUM: "medium",
                AlertSeverity.LOW: "low",
                AlertSeverity.INFO: "info",
            }
            
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id="sre_team",
                    user_type="admin",
                    notification_type="system_alert",
                    title=f"🚨 [{alert.severity.value.upper()}] {alert.title}",
                    body=alert.description,
                    priority=priority_map.get(alert.severity, "medium"),
                    action_data={
                        "alert_id": alert.alert_id,
                        "deviation_type": alert.deviation_type.value,
                        "affected_service": alert.affected_service,
                    },
                )
            )
    
    async def acknowledge_alert(
        self,
        alert_id: str,
        acknowledged_by: str,
    ) -> SystemAlert:
        """Acknowledge an alert"""
        alert = self._alerts.get(alert_id)
        if not alert:
            raise ValueError("Alert not found")
        
        alert.acknowledged_at = datetime.utcnow()
        alert.acknowledged_by = acknowledged_by
        
        return alert
    
    async def resolve_alert(
        self,
        alert_id: str,
        resolution_notes: str,
    ) -> SystemAlert:
        """Resolve an alert"""
        alert = self._alerts.get(alert_id)
        if not alert:
            raise ValueError("Alert not found")
        
        alert.resolved_at = datetime.utcnow()
        alert.resolution_notes = resolution_notes
        
        return alert
    
    async def get_active_alerts(
        self,
        severity: Optional[AlertSeverity] = None,
    ) -> List[SystemAlert]:
        """Get all active (unresolved) alerts"""
        alerts = [
            a for a in self._alerts.values()
            if a.resolved_at is None
            and (severity is None or a.severity == severity)
        ]
        return sorted(alerts, key=lambda a: a.created_at, reverse=True)
    
    async def get_flow_health(self, flow_id: str) -> Dict[str, Any]:
        """Get health metrics for a flow"""
        standard = self.STANDARD_FLOWS.get(flow_id)
        if not standard:
            return {"error": "Flow not found"}
        
        # Calculate metrics from recent executions
        recent_executions = [
            e for e in self._flow_executions.values()
            if e and e[0].get("flow_id") == flow_id
        ][-100:]  # Last 100 executions
        
        if not recent_executions:
            return {
                "flow_id": flow_id,
                "flow_name": standard.flow_name,
                "status": "no_data",
                "executions": 0,
            }
        
        success_count = sum(
            1 for e in recent_executions
            if all(s["status"] == "success" for s in e)
        )
        
        success_rate = success_count / len(recent_executions)
        
        return {
            "flow_id": flow_id,
            "flow_name": standard.flow_name,
            "status": "healthy" if success_rate >= standard.success_rate_threshold else "degraded",
            "executions": len(recent_executions),
            "success_rate": success_rate,
            "success_rate_threshold": standard.success_rate_threshold,
        }
