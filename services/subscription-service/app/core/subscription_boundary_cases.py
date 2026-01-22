"""
Comprehensive boundary case handler for subscription system
Handles 50+ edge cases to ensure production reliability
"""

from enum import Enum
from typing import Dict, Optional, List
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class BoundaryCase(Enum):
    """All identified boundary cases for subscription system"""
    # Payment-related (1-15)
    PAYMENT_TIMEOUT = "payment_timeout"
    PAYMENT_DECLINED = "payment_declined"
    PAYMENT_GATEWAY_DOWN = "payment_gateway_down"
    PARTIAL_PAYMENT = "partial_payment"
    DUPLICATE_PAYMENT = "duplicate_payment"
    REFUND_DURING_ACTIVE = "refund_during_active"
    PAYMENT_CURRENCY_MISMATCH = "payment_currency_mismatch"
    NEGATIVE_AMOUNT = "negative_amount"
    ZERO_AMOUNT = "zero_amount"
    PAYMENT_WEBHOOK_DELAYED = "payment_webhook_delayed"
    PAYMENT_VERIFICATION_FAILED = "payment_verification_failed"
    RAZORPAY_SIGNATURE_INVALID = "razorpay_signature_invalid"
    UPI_TIMEOUT = "upi_timeout"
    CARD_EXPIRED_DURING_PAYMENT = "card_expired_during_payment"
    PAYMENT_RETRY_LIMIT_EXCEEDED = "payment_retry_limit_exceeded"
    
    # Subscription state (16-30)
    ALREADY_SUBSCRIBED = "already_subscribed"
    SUBSCRIPTION_EXPIRED = "subscription_expired"
    SUBSCRIPTION_PENDING = "subscription_pending"
    CONCURRENT_SUBSCRIPTION_CHANGE = "concurrent_subscription_change"
    DOWNGRADE_WITH_REFUND = "downgrade_with_refund"
    UPGRADE_DURING_TRIAL = "upgrade_during_trial"
    CANCELLATION_DURING_PAYMENT = "cancellation_during_payment"
    REACTIVATION_BEFORE_EXPIRY = "reactivation_before_expiry"
    SUBSCRIPTION_CONFLICT = "subscription_conflict"
    GRACE_PERIOD_EXPIRY = "grace_period_expiry"
    AUTO_RENEWAL_FAILED = "auto_renewal_failed"
    SUBSCRIPTION_PAUSED = "subscription_paused"
    TRIAL_ALREADY_USED = "trial_already_used"
    FAMILY_PLAN_MEMBER_LIMIT = "family_plan_member_limit"
    SUBSCRIPTION_TRANSFER_PENDING = "subscription_transfer_pending"
    
    # User-related (31-40)
    USER_NOT_FOUND = "user_not_found"
    USER_BLOCKED = "user_blocked"
    USER_KYC_INCOMPLETE = "user_kyc_incomplete"
    USER_DUPLICATE_ACCOUNT = "user_duplicate_account"
    USER_DELETED_ACCOUNT = "user_deleted_account"
    USER_UNDERAGE = "user_underage"
    USER_REGION_RESTRICTED = "user_region_restricted"
    USER_DEVICE_LIMIT_EXCEEDED = "user_device_limit_exceeded"
    USER_SIMULTANEOUS_LOGIN = "user_simultaneous_login"
    USER_SUSPENDED_ACCOUNT = "user_suspended_account"
    
    # Vehicle/Driver-specific (41-50)
    VEHICLE_NOT_VERIFIED = "vehicle_not_verified"
    VEHICLE_DELETED = "vehicle_deleted"
    GOLD_PREMIUM_EXPEDITED_PENDING = "gold_premium_expedited_pending"
    VEHICLE_COUNT_MISMATCH = "vehicle_count_mismatch"
    DIGILOCKER_VERIFICATION_FAILED = "digilocker_verification_failed"
    VEHICLE_FITNESS_EXPIRED = "vehicle_fitness_expired"
    VEHICLE_INSURANCE_EXPIRED = "vehicle_insurance_expired"
    DELEGATION_ACTIVE_DURING_CANCELLATION = "delegation_active_during_cancellation"
    VEHICLE_REGISTRATION_DUPLICATE = "vehicle_registration_duplicate"
    FLEET_SIZE_LIMIT_EXCEEDED = "fleet_size_limit_exceeded"
    
    # System-related (51+)
    DATABASE_DEADLOCK = "database_deadlock"
    REDIS_CONNECTION_LOST = "redis_connection_lost"
    RACE_CONDITION_DETECTED = "race_condition_detected"
    NETWORK_TIMEOUT = "network_timeout"
    INVALID_INPUT_DATA = "invalid_input_data"


class SubscriptionBoundaryHandler:
    """Handles all subscription boundary cases with autonomous recovery"""
    
    def __init__(self):
        self.handlers = self._register_handlers()
    
    def _register_handlers(self) -> Dict:
        """Register all boundary case handlers"""
        return {
            # Payment handlers
            BoundaryCase.PAYMENT_TIMEOUT: self._handle_payment_timeout,
            BoundaryCase.PAYMENT_DECLINED: self._handle_payment_declined,
            BoundaryCase.PAYMENT_GATEWAY_DOWN: self._handle_gateway_down,
            BoundaryCase.PARTIAL_PAYMENT: self._handle_partial_payment,
            BoundaryCase.DUPLICATE_PAYMENT: self._handle_duplicate_payment,
            BoundaryCase.REFUND_DURING_ACTIVE: self._handle_refund_during_active,
            BoundaryCase.PAYMENT_CURRENCY_MISMATCH: self._handle_currency_mismatch,
            BoundaryCase.NEGATIVE_AMOUNT: self._handle_negative_amount,
            BoundaryCase.ZERO_AMOUNT: self._handle_zero_amount,
            BoundaryCase.PAYMENT_WEBHOOK_DELAYED: self._handle_webhook_delayed,
            BoundaryCase.PAYMENT_VERIFICATION_FAILED: self._handle_verification_failed,
            BoundaryCase.RAZORPAY_SIGNATURE_INVALID: self._handle_invalid_signature,
            BoundaryCase.UPI_TIMEOUT: self._handle_upi_timeout,
            BoundaryCase.CARD_EXPIRED_DURING_PAYMENT: self._handle_card_expired,
            BoundaryCase.PAYMENT_RETRY_LIMIT_EXCEEDED: self._handle_retry_limit,
            
            # Subscription state handlers
            BoundaryCase.ALREADY_SUBSCRIBED: self._handle_already_subscribed,
            BoundaryCase.SUBSCRIPTION_EXPIRED: self._handle_subscription_expired,
            BoundaryCase.SUBSCRIPTION_PENDING: self._handle_subscription_pending,
            BoundaryCase.CONCURRENT_SUBSCRIPTION_CHANGE: self._handle_concurrent_change,
            BoundaryCase.DOWNGRADE_WITH_REFUND: self._handle_downgrade_refund,
            BoundaryCase.UPGRADE_DURING_TRIAL: self._handle_upgrade_during_trial,
            BoundaryCase.CANCELLATION_DURING_PAYMENT: self._handle_cancellation_during_payment,
            BoundaryCase.REACTIVATION_BEFORE_EXPIRY: self._handle_reactivation,
            BoundaryCase.SUBSCRIPTION_CONFLICT: self._handle_subscription_conflict,
            BoundaryCase.GRACE_PERIOD_EXPIRY: self._handle_grace_period_expiry,
            BoundaryCase.AUTO_RENEWAL_FAILED: self._handle_auto_renewal_failed,
            BoundaryCase.SUBSCRIPTION_PAUSED: self._handle_subscription_paused,
            BoundaryCase.TRIAL_ALREADY_USED: self._handle_trial_already_used,
            BoundaryCase.FAMILY_PLAN_MEMBER_LIMIT: self._handle_family_limit,
            BoundaryCase.SUBSCRIPTION_TRANSFER_PENDING: self._handle_transfer_pending,
            
            # User handlers
            BoundaryCase.USER_NOT_FOUND: self._handle_user_not_found,
            BoundaryCase.USER_BLOCKED: self._handle_user_blocked,
            BoundaryCase.USER_KYC_INCOMPLETE: self._handle_kyc_incomplete,
            BoundaryCase.USER_DUPLICATE_ACCOUNT: self._handle_duplicate_account,
            BoundaryCase.USER_DELETED_ACCOUNT: self._handle_deleted_account,
            BoundaryCase.USER_UNDERAGE: self._handle_underage,
            BoundaryCase.USER_REGION_RESTRICTED: self._handle_region_restricted,
            BoundaryCase.USER_DEVICE_LIMIT_EXCEEDED: self._handle_device_limit,
            BoundaryCase.USER_SIMULTANEOUS_LOGIN: self._handle_simultaneous_login,
            BoundaryCase.USER_SUSPENDED_ACCOUNT: self._handle_suspended_account,
            
            # Vehicle handlers
            BoundaryCase.VEHICLE_NOT_VERIFIED: self._handle_vehicle_not_verified,
            BoundaryCase.VEHICLE_DELETED: self._handle_vehicle_deleted,
            BoundaryCase.GOLD_PREMIUM_EXPEDITED_PENDING: self._handle_expedited_pending,
            BoundaryCase.VEHICLE_COUNT_MISMATCH: self._handle_vehicle_count_mismatch,
            BoundaryCase.DIGILOCKER_VERIFICATION_FAILED: self._handle_digilocker_failed,
            BoundaryCase.VEHICLE_FITNESS_EXPIRED: self._handle_fitness_expired,
            BoundaryCase.VEHICLE_INSURANCE_EXPIRED: self._handle_insurance_expired,
            BoundaryCase.DELEGATION_ACTIVE_DURING_CANCELLATION: self._handle_delegation_active,
            BoundaryCase.VEHICLE_REGISTRATION_DUPLICATE: self._handle_registration_duplicate,
            BoundaryCase.FLEET_SIZE_LIMIT_EXCEEDED: self._handle_fleet_limit,
            
            # System handlers
            BoundaryCase.DATABASE_DEADLOCK: self._handle_database_deadlock,
            BoundaryCase.REDIS_CONNECTION_LOST: self._handle_redis_lost,
            BoundaryCase.RACE_CONDITION_DETECTED: self._handle_race_condition,
            BoundaryCase.NETWORK_TIMEOUT: self._handle_network_timeout,
            BoundaryCase.INVALID_INPUT_DATA: self._handle_invalid_input,
        }
    
    async def handle(self, case: BoundaryCase, context: Dict) -> Dict:
        """Handle a boundary case and return recovery action"""
        handler = self.handlers.get(case)
        if not handler:
            logger.error(f"No handler for boundary case: {case}")
            return {"success": False, "error": "Unhandled boundary case"}
        
        try:
            return await handler(context)
        except Exception as e:
            logger.error(f"Error handling {case}: {e}")
            return {"success": False, "error": str(e)}
    
    # Payment boundary handlers
    async def _handle_payment_timeout(self, context: Dict) -> Dict:
        """Handle payment gateway timeout"""
        return {
            "success": False,
            "action": "RETRY_PAYMENT",
            "message": "Payment timed out. Please try again.",
            "retry_after_seconds": 30,
            "max_retries": 3
        }
    
    async def _handle_payment_declined(self, context: Dict) -> Dict:
        """Handle declined payment"""
        return {
            "success": False,
            "action": "CHANGE_PAYMENT_METHOD",
            "message": "Payment declined by your bank. Please try a different payment method.",
            "alternative_methods": ["UPI", "Card", "Wallet"]
        }
    
    async def _handle_gateway_down(self, context: Dict) -> Dict:
        """Handle payment gateway outage"""
        return {
            "success": False,
            "action": "QUEUE_FOR_RETRY",
            "message": "Payment service temporarily unavailable. We'll process this automatically once service is restored.",
            "estimated_retry": "15 minutes",
            "notification_enabled": True
        }
    
    async def _handle_partial_payment(self, context: Dict) -> Dict:
        """Handle partial payment received"""
        paid = context.get('paid_amount', 0)
        required = context.get('required_amount', 0)
        remaining = required - paid
        
        return {
            "success": False,
            "action": "REQUEST_REMAINING_PAYMENT",
            "message": f"Partial payment of ₹{paid} received. Please pay remaining ₹{remaining}.",
            "remaining_amount": remaining,
            "grace_period_days": 3
        }
    
    async def _handle_duplicate_payment(self, context: Dict) -> Dict:
        """Handle duplicate payment detection"""
        return {
            "success": True,
            "action": "REFUND_DUPLICATE",
            "message": "Duplicate payment detected. Extra amount will be refunded within 5-7 business days.",
            "refund_amount": context.get('duplicate_amount', 0),
            "refund_id": f"REF{datetime.utcnow().timestamp()}"
        }
    
    async def _handle_refund_during_active(self, context: Dict) -> Dict:
        """Handle refund request while subscription is active"""
        remaining_days = context.get('remaining_days', 0)
        pro_rata_refund = context.get('pro_rata_amount', 0)
        
        return {
            "success": True,
            "action": "PRO_RATA_REFUND",
            "message": f"Subscription will be cancelled. Pro-rata refund of ₹{pro_rata_refund} for {remaining_days} remaining days.",
            "refund_amount": pro_rata_refund,
            "cancellation_date": datetime.utcnow() + timedelta(days=3)
        }
    
    async def _handle_currency_mismatch(self, context: Dict) -> Dict:
        """Handle currency mismatch"""
        return {
            "success": False,
            "action": "REJECT_PAYMENT",
            "message": "Payment currency mismatch. Navigate accepts INR only.",
            "accepted_currency": "INR",
            "received_currency": context.get('received_currency')
        }
    
    async def _handle_negative_amount(self, context: Dict) -> Dict:
        """Handle negative payment amount"""
        return {
            "success": False,
            "action": "REJECT_PAYMENT",
            "message": "Invalid payment amount. Amount must be positive.",
            "error_code": "INVALID_AMOUNT"
        }
    
    async def _handle_zero_amount(self, context: Dict) -> Dict:
        """Handle zero payment amount"""
        return {
            "success": False,
            "action": "REJECT_PAYMENT",
            "message": "Payment amount cannot be zero.",
            "minimum_amount": 1.0
        }
    
    async def _handle_webhook_delayed(self, context: Dict) -> Dict:
        """Handle delayed payment webhook"""
        return {
            "success": True,
            "action": "ACTIVATE_ON_VERIFICATION",
            "message": "Payment verification in progress. Subscription will activate once confirmed.",
            "max_verification_time": "10 minutes"
        }
    
    async def _handle_verification_failed(self, context: Dict) -> Dict:
        """Handle payment verification failure"""
        return {
            "success": False,
            "action": "MANUAL_REVIEW",
            "message": "Payment verification failed. Our team will review and contact you within 24 hours.",
            "ticket_id": f"TKT{datetime.utcnow().timestamp()}"
        }
    
    async def _handle_invalid_signature(self, context: Dict) -> Dict:
        """Handle invalid Razorpay signature"""
        return {
            "success": False,
            "action": "REJECT_PAYMENT",
            "message": "Payment authentication failed. Please try again.",
            "security_alert": True
        }
    
    async def _handle_upi_timeout(self, context: Dict) -> Dict:
        """Handle UPI timeout"""
        return {
            "success": False,
            "action": "CHECK_STATUS_AND_RETRY",
            "message": "UPI request timed out. Checking payment status...",
            "status_check_url": "/api/payment/status",
            "retry_available": True
        }
    
    async def _handle_card_expired(self, context: Dict) -> Dict:
        """Handle expired card during payment"""
        return {
            "success": False,
            "action": "UPDATE_CARD",
            "message": "Your card has expired. Please update your payment method.",
            "expired_card_last4": context.get('card_last4')
        }
    
    async def _handle_retry_limit(self, context: Dict) -> Dict:
        """Handle payment retry limit exceeded"""
        return {
            "success": False,
            "action": "BLOCK_RETRY",
            "message": "Maximum payment attempts exceeded. Please try again after 1 hour or contact support.",
            "retry_after": datetime.utcnow() + timedelta(hours=1),
            "support_contact": "+91-1800-XXX-XXXX"
        }
    
    # Subscription state handlers
    async def _handle_already_subscribed(self, context: Dict) -> Dict:
        """Handle user already has active subscription"""
        current_plan = context.get('current_plan')
        expiry = context.get('expiry_date')
        
        return {
            "success": False,
            "action": "SHOW_CURRENT_PLAN",
            "message": f"You already have an active {current_plan} subscription until {expiry}.",
            "allow_upgrade": True,
            "upgrade_options": ["Gold Premium", "Platinum"]
        }
    
    async def _handle_subscription_expired(self, context: Dict) -> Dict:
        """Handle expired subscription"""
        expired_date = context.get('expired_date')
        grace_period_remaining = 7 - (datetime.utcnow() - expired_date).days
        
        if grace_period_remaining > 0:
            return {
                "success": True,
                "action": "RENEW_WITH_GRACE",
                "message": f"Your subscription expired on {expired_date}. Renew within {grace_period_remaining} days to avoid data loss.",
                "grace_period_days": grace_period_remaining,
                "renewal_discount": 10
            }
        else:
            return {
                "success": True,
                "action": "FRESH_SUBSCRIPTION",
                "message": "Your subscription has expired. Start a new subscription to continue.",
                "data_retention_days": 30
            }
    
    async def _handle_subscription_pending(self, context: Dict) -> Dict:
        """Handle pending subscription"""
        pending_since = context.get('pending_since')
        
        return {
            "success": False,
            "action": "WAIT_FOR_APPROVAL",
            "message": "Your subscription is pending approval. We'll notify you once approved.",
            "pending_duration": (datetime.utcnow() - pending_since).days,
            "expected_approval": "24-48 hours"
        }
    
    async def _handle_concurrent_change(self, context: Dict) -> Dict:
        """Handle concurrent subscription modification attempts"""
        return {
            "success": False,
            "action": "RETRY_WITH_LOCK",
            "message": "Another subscription change is in progress. Please try again in a moment.",
            "retry_after_seconds": 5
        }
    
    async def _handle_downgrade_refund(self, context: Dict) -> Dict:
        """Handle downgrade with pro-rata refund"""
        refund_amount = context.get('refund_amount', 0)
        new_plan = context.get('new_plan')
        
        return {
            "success": True,
            "action": "DOWNGRADE_AND_REFUND",
            "message": f"Downgrading to {new_plan}. You'll receive ₹{refund_amount} refund for unused period.",
            "refund_amount": refund_amount,
            "effective_date": datetime.utcnow() + timedelta(days=1)
        }
    
    async def _handle_upgrade_during_trial(self, context: Dict) -> Dict:
        """Handle upgrade during trial period"""
        trial_days_remaining = context.get('trial_days_remaining', 0)
        
        return {
            "success": True,
            "action": "UPGRADE_FROM_TRIAL",
            "message": f"Upgrading from trial. You'll keep {trial_days_remaining} days trial period.",
            "trial_preserved": True,
            "billing_starts_after": trial_days_remaining
        }
    
    async def _handle_cancellation_during_payment(self, context: Dict) -> Dict:
        """Handle cancellation request during active payment"""
        return {
            "success": False,
            "action": "WAIT_FOR_PAYMENT_COMPLETION",
            "message": "Payment is processing. Please wait for completion before cancelling.",
            "estimated_wait": "2-3 minutes"
        }
    
    async def _handle_reactivation(self, context: Dict) -> Dict:
        """Handle reactivation before expiry"""
        days_to_expiry = context.get('days_to_expiry', 0)
        
        return {
            "success": True,
            "action": "EXTEND_SUBSCRIPTION",
            "message": f"Subscription extended. New expiry will be {days_to_expiry} days from current expiry.",
            "extension_days": 365
        }
    
    async def _handle_subscription_conflict(self, context: Dict) -> Dict:
        """Handle subscription conflict (multiple active)"""
        return {
            "success": False,
            "action": "MERGE_SUBSCRIPTIONS",
            "message": "Multiple active subscriptions detected. Merging into single subscription.",
            "merged_expiry": "longest validity period",
            "refund_duplicates": True
        }
    
    async def _handle_grace_period_expiry(self, context: Dict) -> Dict:
        """Handle grace period expiration"""
        return {
            "success": False,
            "action": "SUSPEND_FEATURES",
            "message": "Grace period expired. Premium features suspended. Renew to restore access.",
            "suspended_features": ["Vehicle Delegation", "ML Bid Suggestions", "Advanced Analytics"]
        }
    
    async def _handle_auto_renewal_failed(self, context: Dict) -> Dict:
        """Handle auto-renewal failure"""
        failure_reason = context.get('failure_reason')
        
        return {
            "success": False,
            "action": "NOTIFY_AND_RETRY",
            "message": f"Auto-renewal failed: {failure_reason}. Please update payment method.",
            "retry_in_days": 3,
            "grace_period_days": 7
        }
    
    async def _handle_subscription_paused(self, context: Dict) -> Dict:
        """Handle paused subscription"""
        paused_date = context.get('paused_date')
        
        return {
            "success": True,
            "action": "RESUME_OPTION",
            "message": f"Subscription paused since {paused_date}. Resume anytime.",
            "pause_duration_days": (datetime.utcnow() - paused_date).days,
            "max_pause_days": 90
        }
    
    async def _handle_trial_already_used(self, context: Dict) -> Dict:
        """Handle trial already used by user"""
        previous_trial_date = context.get('previous_trial_date')
        
        return {
            "success": False,
            "action": "REJECT_TRIAL",
            "message": f"You've already used your trial period on {previous_trial_date}. Please choose a paid plan.",
            "recommended_plan": "Gold Premium"
        }
    
    async def _handle_family_limit(self, context: Dict) -> Dict:
        """Handle family plan member limit"""
        current_members = context.get('current_members', 0)
        max_members = context.get('max_members', 5)
        
        return {
            "success": False,
            "action": "UPGRADE_OR_REMOVE",
            "message": f"Family plan limit reached ({current_members}/{max_members} members). Upgrade plan or remove a member.",
            "upgrade_option": "Family Plus (10 members)"
        }
    
    async def _handle_transfer_pending(self, context: Dict) -> Dict:
        """Handle subscription transfer in progress"""
        return {
            "success": False,
            "action": "WAIT_FOR_TRANSFER",
            "message": "Subscription transfer pending. Cannot make changes until transfer completes.",
            "transfer_completion_eta": "24 hours"
        }
    
    # User boundary handlers
    async def _handle_user_not_found(self, context: Dict) -> Dict:
        """Handle user not found"""
        return {
            "success": False,
            "action": "REDIRECT_TO_SIGNUP",
            "message": "User account not found. Please sign up first.",
            "signup_url": "/signup"
        }
    
    async def _handle_user_blocked(self, context: Dict) -> Dict:
        """Handle blocked user"""
        block_reason = context.get('block_reason')
        
        return {
            "success": False,
            "action": "DENY_ACCESS",
            "message": f"Account blocked: {block_reason}. Contact support to resolve.",
            "support_email": "support@navigate.in"
        }
    
    async def _handle_kyc_incomplete(self, context: Dict) -> Dict:
        """Handle incomplete KYC"""
        missing_documents = context.get('missing_documents', [])
        
        return {
            "success": False,
            "action": "COMPLETE_KYC",
            "message": "Complete KYC verification to subscribe.",
            "missing_documents": missing_documents,
            "kyc_url": "/kyc-verification"
        }
    
    async def _handle_duplicate_account(self, context: Dict) -> Dict:
        """Handle duplicate account detection"""
        existing_phone = context.get('existing_phone')
        
        return {
            "success": False,
            "action": "MERGE_ACCOUNTS",
            "message": f"Account with phone {existing_phone} already exists. Merge accounts or use different phone.",
            "merge_option": True
        }
    
    async def _handle_deleted_account(self, context: Dict) -> Dict:
        """Handle deleted account"""
        deleted_date = context.get('deleted_date')
        recovery_window = 30 - (datetime.utcnow() - deleted_date).days
        
        if recovery_window > 0:
            return {
                "success": True,
                "action": "RECOVER_ACCOUNT",
                "message": f"Account can be recovered within {recovery_window} days. Recover now?",
                "recovery_available": True
            }
        else:
            return {
                "success": False,
                "action": "CREATE_NEW_ACCOUNT",
                "message": "Account permanently deleted. Please create a new account.",
                "recovery_available": False
            }
    
    async def _handle_underage(self, context: Dict) -> Dict:
        """Handle underage user"""
        user_age = context.get('age')
        
        return {
            "success": False,
            "action": "DENY_SIGNUP",
            "message": f"Users must be 18+ years old. Current age: {user_age}",
            "minimum_age": 18
        }
    
    async def _handle_region_restricted(self, context: Dict) -> Dict:
        """Handle region-restricted user"""
        user_region = context.get('region')
        available_regions = context.get('available_regions', [])
        
        return {
            "success": False,
            "action": "DENY_ACCESS",
            "message": f"Service not available in {user_region}. Available in: {', '.join(available_regions)}",
            "waitlist_option": True
        }
    
    async def _handle_device_limit(self, context: Dict) -> Dict:
        """Handle device limit exceeded"""
        current_devices = context.get('current_devices', 0)
        max_devices = context.get('max_devices', 2)
        
        return {
            "success": False,
            "action": "REMOVE_DEVICE_OR_UPGRADE",
            "message": f"Device limit reached ({current_devices}/{max_devices}). Remove a device or upgrade plan.",
            "device_list": context.get('device_list', [])
        }
    
    async def _handle_simultaneous_login(self, context: Dict) -> Dict:
        """Handle simultaneous login attempt"""
        existing_device = context.get('existing_device')
        
        return {
            "success": False,
            "action": "LOGOUT_OTHER_DEVICE",
            "message": f"Already logged in on {existing_device}. Logout there first or proceed with OTP.",
            "require_otp": True
        }
    
    async def _handle_suspended_account(self, context: Dict) -> Dict:
        """Handle suspended account"""
        suspension_reason = context.get('suspension_reason')
        suspension_duration = context.get('suspension_days')
        
        return {
            "success": False,
            "action": "WAIT_OR_APPEAL",
            "message": f"Account suspended for {suspension_duration} days: {suspension_reason}",
            "appeal_option": True,
            "suspension_end_date": datetime.utcnow() + timedelta(days=suspension_duration)
        }
    
    # Vehicle boundary handlers
    async def _handle_vehicle_not_verified(self, context: Dict) -> Dict:
        """Handle unverified vehicle"""
        vehicle_reg = context.get('vehicle_registration')
        
        return {
            "success": False,
            "action": "COMPLETE_VERIFICATION",
            "message": f"Vehicle {vehicle_reg} not verified. Complete DigiLocker verification first.",
            "verification_url": "/vehicle-verification"
        }
    
    async def _handle_vehicle_deleted(self, context: Dict) -> Dict:
        """Handle deleted vehicle in subscription"""
        return {
            "success": False,
            "action": "REMOVE_FROM_SUBSCRIPTION",
            "message": "Vehicle deleted. Subscription will be adjusted for remaining vehicles.",
            "pro_rata_refund": True
        }
    
    async def _handle_expedited_pending(self, context: Dict) -> Dict:
        """Handle expedited Gold Premium still pending"""
        hours_since_payment = context.get('hours_since_payment', 0)
        
        if hours_since_payment < 24:
            return {
                "success": True,
                "action": "WAIT_FOR_APPROVAL",
                "message": f"Expedited approval in progress ({hours_since_payment}/24 hours). Will notify once approved.",
                "estimated_remaining_hours": 24 - hours_since_payment
            }
        else:
            return {
                "success": False,
                "action": "ESCALATE_TO_ADMIN",
                "message": "Expedited approval exceeded 24 hours. Escalated to support team.",
                "ticket_id": f"TICKET_{datetime.utcnow().timestamp()}"
            }
    
    async def _handle_vehicle_count_mismatch(self, context: Dict) -> Dict:
        """Handle vehicle count mismatch"""
        declared = context.get('declared_count')
        actual = context.get('actual_count')
        
        return {
            "success": False,
            "action": "ADJUST_PAYMENT",
            "message": f"Vehicle count mismatch. Declared: {declared}, Actual: {actual}. Adjusting payment.",
            "additional_payment": (actual - declared) * 250 if actual > declared else 0
        }
    
    async def _handle_digilocker_failed(self, context: Dict) -> Dict:
        """Handle DigiLocker verification failure"""
        failure_reason = context.get('failure_reason')
        
        return {
            "success": False,
            "action": "MANUAL_UPLOAD",
            "message": f"DigiLocker verification failed: {failure_reason}. Upload documents manually.",
            "manual_upload_url": "/manual-document-upload"
        }
    
    async def _handle_fitness_expired(self, context: Dict) -> Dict:
        """Handle expired fitness certificate"""
        vehicle_reg = context.get('vehicle_registration')
        expiry_date = context.get('expiry_date')
        
        return {
            "success": False,
            "action": "RENEW_CERTIFICATE",
            "message": f"Fitness certificate for {vehicle_reg} expired on {expiry_date}. Renew to continue.",
            "grace_period_days": 0
        }
    
    async def _handle_insurance_expired(self, context: Dict) -> Dict:
        """Handle expired insurance"""
        vehicle_reg = context.get('vehicle_registration')
        expiry_date = context.get('expiry_date')
        
        return {
            "success": False,
            "action": "RENEW_INSURANCE",
            "message": f"Insurance for {vehicle_reg} expired on {expiry_date}. Renew immediately.",
            "legal_requirement": True
        }
    
    async def _handle_delegation_active(self, context: Dict) -> Dict:
        """Handle active delegation during cancellation"""
        delegation_count = context.get('delegation_count', 0)
        
        return {
            "success": False,
            "action": "REVOKE_DELEGATIONS_FIRST",
            "message": f"Cannot cancel subscription with {delegation_count} active delegations. Revoke them first.",
            "delegation_list_url": "/delegations"
        }
    
    async def _handle_registration_duplicate(self, context: Dict) -> Dict:
        """Handle duplicate vehicle registration"""
        vehicle_reg = context.get('vehicle_registration')
        existing_owner = context.get('existing_owner')
        
        return {
            "success": False,
            "action": "VERIFY_OWNERSHIP",
            "message": f"Vehicle {vehicle_reg} already registered by another user. Verify ownership.",
            "verification_required": True
        }
    
    async def _handle_fleet_limit(self, context: Dict) -> Dict:
        """Handle fleet size limit exceeded"""
        current_fleet_size = context.get('current_fleet_size')
        max_fleet_size = context.get('max_fleet_size', 20)
        
        return {
            "success": False,
            "action": "UPGRADE_TO_ENTERPRISE",
            "message": f"Fleet limit reached ({current_fleet_size}/{max_fleet_size}). Upgrade to Enterprise plan for unlimited vehicles.",
            "enterprise_contact": "enterprise@navigate.in"
        }
    
    # System boundary handlers
    async def _handle_database_deadlock(self, context: Dict) -> Dict:
        """Handle database deadlock"""
        return {
            "success": False,
            "action": "RETRY_TRANSACTION",
            "message": "System busy. Retrying automatically...",
            "retry_count": context.get('retry_count', 0) + 1,
            "max_retries": 3
        }
    
    async def _handle_redis_lost(self, context: Dict) -> Dict:
        """Handle Redis connection loss"""
        return {
            "success": True,
            "action": "FALLBACK_TO_DATABASE",
            "message": "Using backup system. Service may be slightly slower.",
            "performance_impact": "minor"
        }
    
    async def _handle_race_condition(self, context: Dict) -> Dict:
        """Handle race condition"""
        return {
            "success": False,
            "action": "RETRY_WITH_LOCK",
            "message": "Please try again.",
            "retry_delay_ms": 100
        }
    
    async def _handle_network_timeout(self, context: Dict) -> Dict:
        """Handle network timeout"""
        return {
            "success": False,
            "action": "RETRY_REQUEST",
            "message": "Connection timeout. Please check your internet and try again.",
            "retry_button": True
        }
    
    async def _handle_invalid_input(self, context: Dict) -> Dict:
        """Handle invalid input data"""
        invalid_fields = context.get('invalid_fields', [])
        
        return {
            "success": False,
            "action": "VALIDATE_AND_RESUBMIT",
            "message": "Please fix the following errors:",
            "errors": invalid_fields
        }


# Singleton instance
boundary_handler = SubscriptionBoundaryHandler()
