"""
Payment, Refund & Driver Penalty System - Level 2100

Features:
- Payment failure handling
- Refund system (Level 4 admin approval required)
- Driver penalty/deduction system
- 30 business days penalty clearance
- Compliance-based deductions
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4


class PaymentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    FAILED = "failed"
    REFUND_REQUESTED = "refund_requested"
    REFUND_PENDING_APPROVAL = "refund_pending_approval"
    REFUND_APPROVED = "refund_approved"
    REFUND_REJECTED = "refund_rejected"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"


class PaymentMethod(str, Enum):
    UPI = "upi"
    RAZORPAY = "razorpay"
    WALLET = "wallet"
    CARD = "card"
    NET_BANKING = "net_banking"


class RefundReason(str, Enum):
    BOOKING_CANCELLED = "booking_cancelled"
    SERVICE_NOT_PROVIDED = "service_not_provided"
    OVERCHARGED = "overcharged"
    DUPLICATE_PAYMENT = "duplicate_payment"
    DRIVER_MISCONDUCT = "driver_misconduct"
    SYSTEM_ERROR = "system_error"
    OTHER = "other"


class PenaltyType(str, Enum):
    CANCELLATION = "cancellation"
    MISBEHAVIOR = "misbehavior"
    ILLEGAL_ACTIVITY = "illegal_activity"
    DROPPING_RIDER_MIDWAY = "dropping_rider_midway"
    ROUTE_DEVIATION = "route_deviation"
    OVERCHARGING = "overcharging"
    DOCUMENT_FRAUD = "document_fraud"
    SAFETY_VIOLATION = "safety_violation"
    COMPLIANCE_VIOLATION = "compliance_violation"
    DAMAGE_TO_PROPERTY = "damage_to_property"
    HARASSMENT = "harassment"
    INTOXICATION = "intoxication"


class PenaltyStatus(str, Enum):
    PENDING = "pending"
    NOTIFIED = "notified"
    ACKNOWLEDGED = "acknowledged"
    PAYMENT_PENDING = "payment_pending"
    PAID = "paid"
    OVERDUE = "overdue"
    LEGAL_ACTION = "legal_action"
    WAIVED = "waived"
    DISPUTED = "disputed"


class AdminLevel(int, Enum):
    LEVEL_1 = 1  # Basic support
    LEVEL_2 = 2  # Senior support
    LEVEL_3 = 3  # Manager
    LEVEL_4 = 4  # Director (can approve refunds)
    LEVEL_5 = 5  # VP/C-level


# Penalty amounts by type (in INR)
PENALTY_AMOUNTS = {
    PenaltyType.CANCELLATION: Decimal("100"),
    PenaltyType.MISBEHAVIOR: Decimal("500"),
    PenaltyType.ILLEGAL_ACTIVITY: Decimal("10000"),
    PenaltyType.DROPPING_RIDER_MIDWAY: Decimal("2000"),
    PenaltyType.ROUTE_DEVIATION: Decimal("200"),
    PenaltyType.OVERCHARGING: Decimal("500"),
    PenaltyType.DOCUMENT_FRAUD: Decimal("5000"),
    PenaltyType.SAFETY_VIOLATION: Decimal("1000"),
    PenaltyType.COMPLIANCE_VIOLATION: Decimal("500"),
    PenaltyType.DAMAGE_TO_PROPERTY: Decimal("5000"),
    PenaltyType.HARASSMENT: Decimal("5000"),
    PenaltyType.INTOXICATION: Decimal("3000"),
}

PENALTY_CLEARANCE_DAYS = 30  # Business days


@dataclass
class Payment:
    payment_id: str
    booking_id: str
    user_id: str
    amount: Decimal
    method: PaymentMethod
    status: PaymentStatus
    
    transaction_id: Optional[str] = None
    gateway_response: Optional[Dict] = None
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    failure_reason: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class RefundRequest:
    refund_id: str
    payment_id: str
    booking_id: str
    user_id: str
    
    amount: Decimal
    reason: RefundReason
    description: str
    
    status: PaymentStatus
    
    requested_at: datetime = field(default_factory=datetime.utcnow)
    requested_by: str = ""
    
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    admin_level_required: AdminLevel = AdminLevel.LEVEL_4
    
    approval_notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    
    refunded_at: Optional[datetime] = None
    refund_transaction_id: Optional[str] = None


@dataclass
class DriverPenalty:
    penalty_id: str
    driver_id: str
    booking_id: Optional[str]
    
    penalty_type: PenaltyType
    amount: Decimal
    description: str
    
    status: PenaltyStatus
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    due_date: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(days=30))
    
    notified_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    paid_at: Optional[datetime] = None
    
    evidence: List[str] = field(default_factory=list)
    
    dispute_reason: Optional[str] = None
    dispute_status: Optional[str] = None
    
    legal_case_id: Optional[str] = None
    
    def is_overdue(self) -> bool:
        return (
            self.status in [PenaltyStatus.PENDING, PenaltyStatus.NOTIFIED, 
                           PenaltyStatus.ACKNOWLEDGED, PenaltyStatus.PAYMENT_PENDING]
            and datetime.utcnow() > self.due_date
        )
    
    def days_until_due(self) -> int:
        if self.status in [PenaltyStatus.PAID, PenaltyStatus.WAIVED]:
            return 0
        delta = self.due_date - datetime.utcnow()
        return max(0, delta.days)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "penalty_id": self.penalty_id,
            "driver_id": self.driver_id,
            "booking_id": self.booking_id,
            "penalty_type": self.penalty_type.value,
            "amount": float(self.amount),
            "description": self.description,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "due_date": self.due_date.isoformat(),
            "days_until_due": self.days_until_due(),
            "is_overdue": self.is_overdue(),
        }


class PaymentRefundEngine:
    """
    Payment and Refund Management System
    
    Key Rules:
    - Refunds are RARE and require Level 4 admin approval
    - Navigate can deduct amounts from driver for compliance violations
    - Drivers have 30 business days to clear penalties
    - Unpaid penalties lead to legal action
    """
    
    def __init__(self, notification_service=None, db_client=None):
        self.notifications = notification_service
        self.db = db_client
        
        # In-memory stores
        self._payments: Dict[str, Payment] = {}
        self._refunds: Dict[str, RefundRequest] = {}
        self._penalties: Dict[str, DriverPenalty] = {}
    
    # =========================================================================
    # PAYMENT HANDLING
    # =========================================================================
    
    async def create_payment(
        self,
        booking_id: str,
        user_id: str,
        amount: Decimal,
        method: PaymentMethod,
    ) -> Payment:
        """Create a new payment"""
        payment = Payment(
            payment_id=f"PAY{uuid4().hex[:10].upper()}",
            booking_id=booking_id,
            user_id=user_id,
            amount=amount,
            method=method,
            status=PaymentStatus.PENDING,
        )
        
        self._payments[payment.payment_id] = payment
        return payment
    
    async def process_payment(self, payment_id: str) -> Payment:
        """Process payment through gateway"""
        payment = self._payments.get(payment_id)
        if not payment:
            raise ValueError("Payment not found")
        
        payment.status = PaymentStatus.PROCESSING
        payment.updated_at = datetime.utcnow()
        
        # TODO: Integrate with Razorpay/UPI gateway
        # Simulating success for now
        payment.status = PaymentStatus.SUCCESS
        payment.transaction_id = f"TXN{uuid4().hex[:12].upper()}"
        
        return payment
    
    async def handle_payment_failure(
        self,
        payment_id: str,
        failure_reason: str,
        gateway_response: Optional[Dict] = None,
    ) -> Payment:
        """Handle payment failure"""
        payment = self._payments.get(payment_id)
        if not payment:
            raise ValueError("Payment not found")
        
        payment.status = PaymentStatus.FAILED
        payment.failure_reason = failure_reason
        payment.gateway_response = gateway_response
        payment.retry_count += 1
        payment.updated_at = datetime.utcnow()
        
        # Notify user
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=payment.user_id,
                    user_type="customer",
                    notification_type="payment_failed",
                    title="Payment Failed",
                    body=f"Your payment of ₹{payment.amount} failed. Please try again.",
                    priority="critical",
                    action_data={
                        "payment_id": payment_id,
                        "can_retry": payment.retry_count < payment.max_retries,
                    },
                )
            )
        
        return payment
    
    async def retry_payment(self, payment_id: str) -> Payment:
        """Retry failed payment"""
        payment = self._payments.get(payment_id)
        if not payment:
            raise ValueError("Payment not found")
        
        if payment.retry_count >= payment.max_retries:
            raise ValueError("Maximum retries exceeded")
        
        return await self.process_payment(payment_id)
    
    # =========================================================================
    # REFUND HANDLING (Level 4 Admin Required)
    # =========================================================================
    
    async def request_refund(
        self,
        payment_id: str,
        reason: RefundReason,
        description: str,
        requested_by: str,
        amount: Optional[Decimal] = None,
    ) -> RefundRequest:
        """
        Request a refund.
        
        IMPORTANT: Refunds are practically impossible and very rare.
        Requires Level 4 admin approval.
        """
        payment = self._payments.get(payment_id)
        if not payment:
            raise ValueError("Payment not found")
        
        if payment.status != PaymentStatus.SUCCESS:
            raise ValueError("Can only refund successful payments")
        
        refund_amount = amount or payment.amount
        
        refund = RefundRequest(
            refund_id=f"REF{uuid4().hex[:10].upper()}",
            payment_id=payment_id,
            booking_id=payment.booking_id,
            user_id=payment.user_id,
            amount=refund_amount,
            reason=reason,
            description=description,
            status=PaymentStatus.REFUND_PENDING_APPROVAL,
            requested_by=requested_by,
            admin_level_required=AdminLevel.LEVEL_4,
        )
        
        self._refunds[refund.refund_id] = refund
        
        # Update payment status
        payment.status = PaymentStatus.REFUND_REQUESTED
        
        # Notify Level 4+ admins
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id="admin_level_4",
                    user_type="admin",
                    notification_type="refund_request",
                    title="Refund Request - Level 4 Approval Required",
                    body=f"Refund of ₹{refund_amount} requested for {reason.value}",
                    priority="high",
                    action_data={"refund_id": refund.refund_id},
                )
            )
        
        return refund
    
    async def approve_refund(
        self,
        refund_id: str,
        admin_id: str,
        admin_level: AdminLevel,
        notes: str,
    ) -> RefundRequest:
        """
        Approve refund request.
        
        ONLY Level 4+ admins can approve refunds.
        """
        refund = self._refunds.get(refund_id)
        if not refund:
            raise ValueError("Refund request not found")
        
        if admin_level.value < refund.admin_level_required.value:
            raise PermissionError(
                f"Level {refund.admin_level_required.value} admin required. "
                f"You are Level {admin_level.value}."
            )
        
        refund.status = PaymentStatus.REFUND_APPROVED
        refund.reviewed_by = admin_id
        refund.reviewed_at = datetime.utcnow()
        refund.approval_notes = notes
        
        # Process refund
        await self._process_refund(refund)
        
        return refund
    
    async def reject_refund(
        self,
        refund_id: str,
        admin_id: str,
        admin_level: AdminLevel,
        rejection_reason: str,
    ) -> RefundRequest:
        """Reject refund request"""
        refund = self._refunds.get(refund_id)
        if not refund:
            raise ValueError("Refund request not found")
        
        refund.status = PaymentStatus.REFUND_REJECTED
        refund.reviewed_by = admin_id
        refund.reviewed_at = datetime.utcnow()
        refund.rejection_reason = rejection_reason
        
        # Notify user
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=refund.user_id,
                    user_type="customer",
                    notification_type="refund_rejected",
                    title="Refund Request Rejected",
                    body=f"Your refund request was rejected: {rejection_reason}",
                    priority="medium",
                )
            )
        
        return refund
    
    async def _process_refund(self, refund: RefundRequest):
        """Process approved refund"""
        # TODO: Integrate with payment gateway for actual refund
        refund.status = PaymentStatus.REFUNDED
        refund.refunded_at = datetime.utcnow()
        refund.refund_transaction_id = f"REFTXN{uuid4().hex[:10].upper()}"
        
        # Update original payment
        payment = self._payments.get(refund.payment_id)
        if payment:
            if refund.amount >= payment.amount:
                payment.status = PaymentStatus.REFUNDED
            else:
                payment.status = PaymentStatus.PARTIALLY_REFUNDED
        
        # Notify user
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=refund.user_id,
                    user_type="customer",
                    notification_type="refund_processed",
                    title="Refund Processed",
                    body=f"₹{refund.amount} has been refunded to your account.",
                    priority="medium",
                )
            )
    
    # =========================================================================
    # DRIVER PENALTY SYSTEM
    # =========================================================================
    
    async def create_penalty(
        self,
        driver_id: str,
        penalty_type: PenaltyType,
        description: str,
        booking_id: Optional[str] = None,
        custom_amount: Optional[Decimal] = None,
        evidence: Optional[List[str]] = None,
    ) -> DriverPenalty:
        """
        Create a penalty for driver.
        
        Navigate can deduct any amount as per compliance for:
        - Misbehavior
        - Dropping rider midway
        - Illegal activity during ride
        - Not following compliance
        
        Driver has 30 business days to clear penalties.
        Failure to pay leads to legal action.
        """
        amount = custom_amount or PENALTY_AMOUNTS.get(penalty_type, Decimal("500"))
        
        # Calculate due date (30 business days)
        due_date = self._calculate_business_days(datetime.utcnow(), PENALTY_CLEARANCE_DAYS)
        
        penalty = DriverPenalty(
            penalty_id=f"PEN{uuid4().hex[:10].upper()}",
            driver_id=driver_id,
            booking_id=booking_id,
            penalty_type=penalty_type,
            amount=amount,
            description=description,
            status=PenaltyStatus.PENDING,
            due_date=due_date,
            evidence=evidence or [],
        )
        
        self._penalties[penalty.penalty_id] = penalty
        
        # Notify driver
        await self._notify_driver_penalty(penalty)
        
        return penalty
    
    async def _notify_driver_penalty(self, penalty: DriverPenalty):
        """Notify driver about penalty"""
        penalty.status = PenaltyStatus.NOTIFIED
        penalty.notified_at = datetime.utcnow()
        
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=penalty.driver_id,
                    user_type="driver",
                    notification_type="penalty_issued",
                    title="⚠️ Penalty Issued",
                    body=(
                        f"A penalty of ₹{penalty.amount} has been issued for "
                        f"{penalty.penalty_type.value}. "
                        f"Clear within {penalty.days_until_due()} days to avoid legal action."
                    ),
                    priority="critical",
                    action_data=penalty.to_dict(),
                )
            )
    
    async def acknowledge_penalty(self, penalty_id: str, driver_id: str) -> DriverPenalty:
        """Driver acknowledges penalty"""
        penalty = self._penalties.get(penalty_id)
        if not penalty or penalty.driver_id != driver_id:
            raise ValueError("Penalty not found")
        
        penalty.status = PenaltyStatus.ACKNOWLEDGED
        penalty.acknowledged_at = datetime.utcnow()
        
        return penalty
    
    async def pay_penalty(
        self,
        penalty_id: str,
        driver_id: str,
        payment_method: PaymentMethod,
    ) -> DriverPenalty:
        """Driver pays penalty"""
        penalty = self._penalties.get(penalty_id)
        if not penalty or penalty.driver_id != driver_id:
            raise ValueError("Penalty not found")
        
        # TODO: Process payment
        penalty.status = PenaltyStatus.PAID
        penalty.paid_at = datetime.utcnow()
        
        # Notify driver
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=driver_id,
                    user_type="driver",
                    notification_type="penalty_paid",
                    title="Penalty Cleared",
                    body=f"Your penalty of ₹{penalty.amount} has been cleared.",
                    priority="low",
                )
            )
        
        return penalty
    
    async def dispute_penalty(
        self,
        penalty_id: str,
        driver_id: str,
        dispute_reason: str,
    ) -> DriverPenalty:
        """Driver disputes penalty"""
        penalty = self._penalties.get(penalty_id)
        if not penalty or penalty.driver_id != driver_id:
            raise ValueError("Penalty not found")
        
        penalty.status = PenaltyStatus.DISPUTED
        penalty.dispute_reason = dispute_reason
        penalty.dispute_status = "under_review"
        
        # Notify admin
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id="admin",
                    user_type="admin",
                    notification_type="penalty_disputed",
                    title="Penalty Disputed",
                    body=f"Driver {driver_id} disputed penalty {penalty_id}",
                    priority="high",
                )
            )
        
        return penalty
    
    async def check_overdue_penalties(self) -> List[DriverPenalty]:
        """Check for overdue penalties and initiate legal action"""
        overdue = []
        
        for penalty in self._penalties.values():
            if penalty.is_overdue() and penalty.status != PenaltyStatus.LEGAL_ACTION:
                penalty.status = PenaltyStatus.OVERDUE
                overdue.append(penalty)
                
                # Notify driver about overdue
                if self.notifications:
                    await self.notifications.send(
                        self.notifications.create_notification(
                            user_id=penalty.driver_id,
                            user_type="driver",
                            notification_type="penalty_overdue",
                            title="🚨 PENALTY OVERDUE - LEGAL ACTION PENDING",
                            body=(
                                f"Your penalty of ₹{penalty.amount} is overdue. "
                                "Pay immediately to avoid legal proceedings."
                            ),
                            priority="critical",
                        )
                    )
        
        return overdue
    
    async def initiate_legal_action(self, penalty_id: str) -> DriverPenalty:
        """Initiate legal action for unpaid penalty"""
        penalty = self._penalties.get(penalty_id)
        if not penalty:
            raise ValueError("Penalty not found")
        
        penalty.status = PenaltyStatus.LEGAL_ACTION
        penalty.legal_case_id = f"LEGAL{uuid4().hex[:8].upper()}"
        
        # Notify driver
        if self.notifications:
            await self.notifications.send(
                self.notifications.create_notification(
                    user_id=penalty.driver_id,
                    user_type="driver",
                    notification_type="legal_action",
                    title="⚖️ LEGAL ACTION INITIATED",
                    body=(
                        f"Legal proceedings initiated for unpaid penalty of ₹{penalty.amount}. "
                        f"Case ID: {penalty.legal_case_id}"
                    ),
                    priority="critical",
                )
            )
        
        return penalty
    
    async def get_driver_penalties(
        self,
        driver_id: str,
        status: Optional[PenaltyStatus] = None,
    ) -> List[DriverPenalty]:
        """Get all penalties for a driver"""
        penalties = [
            p for p in self._penalties.values()
            if p.driver_id == driver_id
            and (status is None or p.status == status)
        ]
        return sorted(penalties, key=lambda p: p.created_at, reverse=True)
    
    async def get_total_pending_penalties(self, driver_id: str) -> Decimal:
        """Get total pending penalty amount for driver"""
        pending_statuses = [
            PenaltyStatus.PENDING,
            PenaltyStatus.NOTIFIED,
            PenaltyStatus.ACKNOWLEDGED,
            PenaltyStatus.PAYMENT_PENDING,
            PenaltyStatus.OVERDUE,
        ]
        
        total = Decimal("0")
        for penalty in self._penalties.values():
            if penalty.driver_id == driver_id and penalty.status in pending_statuses:
                total += penalty.amount
        
        return total
    
    def _calculate_business_days(self, start_date: datetime, days: int) -> datetime:
        """Calculate date after N business days"""
        current = start_date
        remaining = days
        
        while remaining > 0:
            current += timedelta(days=1)
            # Skip weekends (Saturday=5, Sunday=6)
            if current.weekday() < 5:
                remaining -= 1
        
        return current
