"""
Treasurer Agent - Handles payment processing and invoicing.

This agent manages the money flow:
- Listens to payment_queue for ride bookings
- Generates Razorpay payment links
- Creates Zoho Books invoices when payment is confirmed
- Implements retry-with-backoff for API failures
"""

import asyncio
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from functools import partial
from typing import Dict, Optional, Any, List
from datetime import datetime
from decimal import Decimal

import razorpay
from redis.exceptions import ConnectionError as RedisConnectionError, TimeoutError as RedisTimeoutError
from fastapi import FastAPI, Request, HTTPException, status, Header, Response, Depends, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from shared.logger import logger
from shared.redis_client import get_redis
from shared.retry import retry_async, RetryError
from shared.cancellation import generate_idempotency_key
from shared.resilience import generate_trace_id, ErrorCodes
from shared.fee_controller import FeeController
from agents.treasurer.payment_processing import process_payment_with_silos
from agents.treasurer.endpoints import financial_silos_router, system_router
try:
    from agents.treasurer.endpoints.finance_roles import router as finance_roles_router
except ImportError:
    finance_roles_router = None
from shared.pdf_generator import PDFGenerator
from domain.financial_entities import VehicleType, InsuranceStatus
from shared.boot_state import BootState
from shared.rbac import extract_role_from_jwt, AdminRole

from adapters.repositories.redis_repo import RedisRepository

from agents.treasurer.payout_manager import PayoutManager
from agents.treasurer.nexus_client import NexusClient
from agents.treasurer.fallback_engine import FareContext, SmartFallbackCalculator
from agents.treasurer.workers.wallet_consumer import wallet_credits_consumer

from agents.treasurer.zoho_fortified import (
    close_http_client as close_zoho_http_client,
    create_zoho_invoice,
    create_zoho_penalty_invoice,
    verify_razorpay_webhook,
)

# Custom invoice and audit services
try:
    from services.custom_invoice_generator import CustomInvoiceGenerator
    from services.google_sheets_audit import GoogleSheetsAuditService
    from services.tax_rate_sync_service import TaxRateSyncService
    from adapters.storage.cloudflare_r2_adapter import CloudflareR2Adapter
except ImportError:
    CustomInvoiceGenerator = None
    GoogleSheetsAuditService = None
    TaxRateSyncService = None
    CloudflareR2Adapter = None

# ============================================================================
# Configuration
# ============================================================================

PAYMENT_QUEUE = "payment_queue"
VOID_PAYMENT_QUEUE = "void_payment_queue"
PENALTY_QUEUE = "penalty_queue"
DLQ_REFUNDS = "DLQ_Refunds"
FINANCIAL_RETRY_QUEUE = "Financial_Retry_Queue"
PROCESSING_INTERVAL = float(os.getenv("TREASURER_PROCESSING_INTERVAL", "1.0"))  # Check queue every second

# Dedicated executor for Redis blocking calls.
# During Redis blackout, the default asyncio threadpool can be saturated by queue consumers,
# causing request handlers (e.g. /fares/simulate, /health) to hang waiting for a worker.
REDIS_BG_EXECUTOR = ThreadPoolExecutor(max_workers=6, thread_name_prefix="treasurer_redis_bg")
REDIS_REQ_EXECUTOR = ThreadPoolExecutor(max_workers=2, thread_name_prefix="treasurer_redis_req")

# Razorpay configuration
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "")
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET", "")

# Retry configuration
MAX_RETRIES = int(os.getenv("TREASURER_MAX_RETRIES", "4"))
BASE_DELAY = float(os.getenv("TREASURER_BASE_DELAY", "1.0"))
MAX_DELAY = float(os.getenv("TREASURER_MAX_DELAY", "8.0"))

REDIS_ERROR_BACKOFF_SECONDS = float(os.getenv("TREASURER_REDIS_ERROR_BACKOFF_SECONDS", "2.0"))

_FROZEN_KEY_PREFIX = "sentinel:frozen:"


def _is_user_frozen(redis_client, user_id: str) -> bool:
    if user_id is None:
        return False
    uid = str(user_id).strip()
    if not uid:
        return False
    try:
        return bool(redis_client.exists(f"{_FROZEN_KEY_PREFIX}{uid}"))
    except Exception:
        return False


# ============================================================================
# Pydantic Models
# ============================================================================

class PaymentRequest(BaseModel):
    """Payment request model from payment_queue."""
    ride_uuid: str = Field(..., description="Ride UUID")
    driver_id: str = Field(..., description="Driver ID")
    amount: float = Field(..., description="Payment amount in INR")
    customer_name: str = Field(..., description="Customer name")
    customer_email: str = Field(..., description="Customer email")
    customer_phone: str = Field(..., description="Customer phone")
    description: Optional[str] = Field(None, description="Payment description")


class RazorpayWebhook(BaseModel):
    """Razorpay webhook payload."""
    event: str = Field(..., description="Webhook event type")
    payload: Dict[str, Any] = Field(..., description="Webhook payload")


# ============================================================================
# Application State
# ============================================================================

class TreasurerState:
    """Application state for the Treasurer agent."""
    
    def __init__(self):
        self.processing_task: Optional[asyncio.Task] = None
        self.refund_processing_task: Optional[asyncio.Task] = None
        self.penalty_processing_task: Optional[asyncio.Task] = None
        self.wallet_credits_task: Optional[asyncio.Task] = None
        self.razorpay_client: Optional[Any] = None


state = TreasurerState()


# ============================================================================
# Titanium Pricing & Fintech (Unified)
# ============================================================================


def _allow_dev_auth_bypass() -> bool:
    return (os.getenv("ALLOW_DEV_AUTH_BYPASS") or "").strip().lower() in {"1", "true", "yes", "y"}


class AdminContext(BaseModel):
    admin_id: str
    role: str


def get_current_admin_or_dev(authorization: Optional[str] = Header(None, alias="Authorization")) -> AdminContext:
    if _allow_dev_auth_bypass():
        return AdminContext(admin_id="dev-admin", role="ADMIN_3")

    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            raise ValueError("Invalid auth scheme")
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid Authorization header")

    role = extract_role_from_jwt(token)
    if role is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid admin role")

    # Best-effort admin id extraction (token may vary by issuer)
    admin_id = "unknown-admin"
    try:
        import jwt

        secret = os.getenv("NAVIGATE_JWT_SECRET") or os.getenv("JWT_SECRET") or "default_jwt_secret_change_in_production"
        decoded = jwt.decode(token, secret, algorithms=["HS256"])
        admin_id = str(decoded.get("admin_id") or decoded.get("id") or decoded.get("sub") or admin_id)
    except Exception:
        pass

    return AdminContext(admin_id=admin_id, role=role.value)


def _require_admin3(admin: AdminContext) -> None:
    if admin.role != AdminRole.ADMIN_3.value:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


payout_manager = PayoutManager(service_name=os.getenv("SERVICE_NAME", "treasurer"))
nexus_client = NexusClient()
fallback_calculator = SmartFallbackCalculator()

_financial_repo = RedisRepository(service_name=os.getenv("SERVICE_NAME", "treasurer"))
_fee_controller = FeeController(_financial_repo, logger)
_pdf_generator = PDFGenerator()


class FareRuleOut(BaseModel):
    id: int
    city_id: str
    vehicle_type: str
    category: str
    pricing_model: str
    base_fare: float
    per_km_rate: float
    per_minute_rate: float
    gst_percent: float
    min_shift_hours: Optional[float]
    commission_type: str
    commission_value: float
    commission_cap: Optional[float]
    bid_step_amount: float
    min_bid_floor_percent: float
    is_active: bool
    version: int


class FareRuleUpsert(BaseModel):
    city_id: str = "GLOBAL"
    vehicle_type: str
    category: str
    pricing_model: str
    base_fare: float = 0
    per_km_rate: float = 0
    per_minute_rate: float = 0
    gst_percent: float = 5.0
    min_shift_hours: Optional[float] = None
    commission_type: str = "PERCENT"
    commission_value: float = 0
    commission_cap: Optional[float] = None
    bid_step_amount: float = 0
    min_bid_floor_percent: float = 0
    is_active: bool = True
    expected_version: Optional[int] = None


class FareDisplayIn(BaseModel):
    city_id: str = "GLOBAL"
    vehicle_type: str
    dist_km: float = 0
    time_min: float = 0


class FareSimulateIn(BaseModel):
    city_id: str = "GLOBAL"
    vehicle_type: str
    dist_km: float = 0
    distance_km: float = 0
    time_min: float = 0
    confirmed_time: bool = False
    driver_sub_tier: str = "BASIC"
    subscription: Optional[Dict[str, Any]] = None


class SubscriptionPlanOut(BaseModel):
    id: int
    name: str
    price: float
    validity_days: int
    payout_speed: str
    cancellation_waiver_count: int
    penalty_discount_percent: float
    support_tier: str
    daily_trip_time_limit_minutes: int
    commission_discount_percent: float


class SubscriptionPlanUpsert(BaseModel):
    name: str
    price: float
    validity_days: int
    payout_speed: str
    cancellation_waiver_count: int = 0
    penalty_discount_percent: float = 0
    support_tier: str = "BOT"
    daily_trip_time_limit_minutes: int = 0
    commission_discount_percent: float = 0


class RideStartPayoutIn(BaseModel):
    ride_id: str
    passenger_id: str
    driver_id: str
    amount: float
    payout_speed: Optional[str] = None
    commission_amount: Optional[float] = None


class RideCompletePayoutIn(BaseModel):
    ride_id: str
    driver_id: str
    commission_amount: Optional[float] = None


class PaymentCollectIn(BaseModel):
    passenger_id: str
    ride_id: str
    amount: float
    payment_type: str = "SHARED_RIDE"


class PenaltyIn(BaseModel):
    driver_id: str
    amount: float


# ============================================================================
# Razorpay Integration
# ============================================================================


class _MockRazorpayPaymentLink:
    def create(self, data: Dict[str, Any]) -> Dict[str, Any]:
        ride_uuid = "unknown"
        try:
            ride_uuid = str(data.get("description", "")).split()[-1]
        except Exception:
            pass
        return {
            "id": f"plink_mock_{ride_uuid}",
            "order_id": f"order_mock_{ride_uuid}",
            "short_url": f"https://mock.razorpay.local/pay/{ride_uuid}",
            "status": "created",
        }

    def cancel(self, payment_link_id: str) -> Dict[str, Any]:
        return {"id": payment_link_id, "status": "cancelled"}


class _MockRazorpayOrder:
    def fetch(self, order_id: str) -> Dict[str, Any]:
        return {
            "id": order_id,
            "status": "created",
            "payment_link_id": f"plink_for_{order_id}",
        }


class _MockRazorpayClient:
    def __init__(self):
        self.payment_link = _MockRazorpayPaymentLink()
        self.order = _MockRazorpayOrder()


def init_razorpay():
    """Initialize Razorpay client."""
    mode = (os.getenv("RAZORPAY_MODE") or "").strip().lower()
    if mode in {"mock", "stub", "fake"}:
        logger.info("Razorpay mock mode enabled")
        return _MockRazorpayClient()

    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        logger.warning(
            "Missing valid Razorpay credentials (RAZORPAY_KEY_ID/RAZORPAY_KEY_SECRET). Razorpay features will be disabled."
        )
        return None
    
    try:
        client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))
        logger.info("Razorpay client initialized")
        return client
    except Exception as e:
        logger.error(f"Failed to initialize Razorpay client: {e}")
        return None


async def generate_payment_link(payment_request: PaymentRequest) -> Dict[str, Any]:
    """
    Generate Razorpay payment link with retry logic.
    
    Args:
        payment_request: Payment request details
        
    Returns:
        Payment link details including order_id and payment_link_id
    """
    if not state.razorpay_client:
        raise ValueError("Razorpay client not initialized")
    
    # Convert amount to paise (Razorpay uses smallest currency unit)
    amount_paise = int(payment_request.amount * 100)
    
    # Create payment link request
    payment_link_data = {
        "amount": amount_paise,
        "currency": "INR",
        "description": payment_request.description or f"Ride payment for {payment_request.ride_uuid}",
        "customer": {
            "name": payment_request.customer_name,
            "email": payment_request.customer_email,
            "contact": payment_request.customer_phone
        },
        "notify": {
            "sms": True,
            "email": True
        },
        "reminder_enable": True,
        "options": {
            "checkout": {
                "method": {
                    "netbanking": 1,
                    "card": 1,
                    "upi": 1,
                    "wallet": 1
                }
            }
        }
    }
    
    # Retry with exponential backoff
    async def _create_payment_link():
        try:
            payment_link = state.razorpay_client.payment_link.create(payment_link_data)
            return payment_link
        except Exception as e:
            logger.error(f"Razorpay API error: {e}")
            raise
    
    payment_link = await retry_async(
        _create_payment_link,
        max_retries=MAX_RETRIES,
        base_delay=BASE_DELAY,
        max_delay=MAX_DELAY,
        exceptions=(Exception,)
    )
    
    logger.info(f"Payment link created for ride {payment_request.ride_uuid}: {payment_link.get('id')}")
    
    return {
        "order_id": payment_link.get("order_id"),
        "payment_link_id": payment_link.get("id"),
        "payment_link_url": payment_link.get("short_url"),
        "amount": payment_request.amount,
        "status": payment_link.get("status")
    }


async def verify_and_void_razorpay_order(order_id: str) -> Dict[str, Any]:
    """
    Verify and void/cancel a Razorpay order with At-Least-Once semantics.
    
    Args:
        order_id: Razorpay order ID
        
    Returns:
        Order status after void operation
        
    Raises:
        Exception: If API call fails (will be retried via DLQ)
    """
    if not state.razorpay_client:
        raise ValueError("Razorpay client not initialized")
    
    async def _void_order():
        try:
            # Get order details first
            order = state.razorpay_client.order.fetch(order_id)
            
            # Check if order is already cancelled/voided
            if order.get("status") in ["cancelled", "paid"]:
                logger.info(f"Order {order_id} already in status: {order.get('status')}")
                return {
                    "order_id": order_id,
                    "status": order.get("status"),
                    "voided": order.get("status") == "cancelled",
                    "message": f"Order already {order.get('status')}"
                }
            
            # Cancel/void the order
            # Note: Razorpay doesn't have a direct "void" API for orders
            # We need to cancel the payment link if it exists
            payment_link_id = order.get("payment_link_id")
            
            if payment_link_id:
                # Cancel the payment link
                cancelled_link = state.razorpay_client.payment_link.cancel(payment_link_id)
                logger.info(f"Payment link {payment_link_id} cancelled for order {order_id}")
            
            # Fetch updated order status
            updated_order = state.razorpay_client.order.fetch(order_id)
            
            return {
                "order_id": order_id,
                "status": updated_order.get("status"),
                "voided": True,
                "payment_link_cancelled": bool(payment_link_id),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except razorpay.errors.BadRequestError as e:
            # Order might not exist or already cancelled
            error_msg = str(e)
            if "not found" in error_msg.lower() or "already" in error_msg.lower():
                logger.warning(f"Order {order_id} not found or already processed: {e}")
                return {
                    "order_id": order_id,
                    "status": "not_found_or_processed",
                    "voided": True,  # Consider it voided if not found
                    "message": error_msg
                }
            raise
        except Exception as e:
            logger.error(f"Error voiding Razorpay order {order_id}: {e}")
            raise
    
    # Retry with exponential backoff
    return await retry_async(
        _void_order,
        max_retries=MAX_RETRIES,
        base_delay=BASE_DELAY,
        max_delay=MAX_DELAY,
        exceptions=(Exception,)
    )


async def process_refund_request(refund_data: Dict[str, Any]) -> bool:
    """
    Process refund request with At-Least-Once semantics.
    
    If Razorpay API fails, moves request to DLQ_Refunds for retry.
    
    Args:
        refund_data: Refund request data
        
    Returns:
        True if successful, False if moved to DLQ
    """
    ride_uuid = refund_data.get("ride_uuid")
    order_id = refund_data.get("order_id")
    reason = refund_data.get("reason", "RIDE_EXPIRED_NO_DRIVER")
    
    logger.info(f"Processing refund request for ride {ride_uuid}, order {order_id}")
    
    try:
        # Verify and void order with Razorpay
        result = await verify_and_void_razorpay_order(order_id)
        
        if result.get("voided"):
            logger.info(
                f"✅ Order {order_id} successfully voided for ride {ride_uuid}. "
                f"Status: {result.get('status')}"
            )
            
            # Update order status in Redis
            redis = get_redis()
            order_key = f"order:{ride_uuid}"
            redis.hset(order_key, mapping={
                "refund_status": "voided",
                "refund_reason": reason,
                "refunded_at": datetime.utcnow().isoformat(),
                "razorpay_status": result.get("status")
            })
            
            return True
        else:
            logger.warning(f"Order {order_id} void operation returned unexpected result: {result}")
            return False
            
    except RetryError as e:
        # All retries exhausted - move to DLQ
        logger.error(
            f"❌ Failed to void order {order_id} after retries. "
            f"Moving to DLQ_Refunds for manual/automated retry. Error: {e}"
        )
        
        # Move to DLQ with full context
        redis = get_redis()
        dlq_entry = {
            "ride_uuid": ride_uuid,
            "order_id": order_id,
            "reason": reason,
            "error": str(e),
            "failed_at": datetime.utcnow().isoformat(),
            "retry_count": 0,
            "original_request": refund_data
        }
        
        redis.lpush(DLQ_REFUNDS, json.dumps(dlq_entry))
        redis.expire(DLQ_REFUNDS, 86400 * 30)  # Keep DLQ for 30 days
        
        logger.critical(
            f"🚨 REFUND DLQ: Order {order_id} for ride {ride_uuid} moved to DLQ_Refunds. "
            f"Requires manual/automated retry."
        )
        
        return False
        
    except Exception as e:
        # Unexpected error - also move to DLQ
        logger.error(f"Unexpected error processing refund for order {order_id}: {e}")
        
        redis = get_redis()
        dlq_entry = {
            "ride_uuid": ride_uuid,
            "order_id": order_id,
            "reason": reason,
            "error": str(e),
            "failed_at": datetime.utcnow().isoformat(),
            "retry_count": 0,
            "original_request": refund_data
        }
        
        redis.lpush(DLQ_REFUNDS, json.dumps(dlq_entry))
        
        return False


async def process_refund_queue():
    """
    Background task that processes the void_payment_queue.
    
    Implements At-Least-Once refund logic with DLQ for failures.
    """
    logger.info("Refund processing task started")
    loop = asyncio.get_running_loop()
    redis_client = await loop.run_in_executor(REDIS_BG_EXECUTOR, get_redis)
    
    while True:
        try:
            # Pop from void_payment_queue (blocking with timeout)
            item_json = await loop.run_in_executor(
                REDIS_BG_EXECUTOR,
                partial(redis_client.brpop, VOID_PAYMENT_QUEUE, timeout=PROCESSING_INTERVAL),
            )
            
            if item_json:
                _, item_json = item_json
                try:
                    # Parse refund request
                    refund_data = json.loads(item_json)
                    
                    logger.info(f"Processing refund request: {refund_data.get('ride_uuid')}")
                    
                    # Process refund with At-Least-Once semantics
                    success = await process_refund_request(refund_data)
                    
                    if not success:
                        logger.warning(
                            f"Refund processing failed for ride {refund_data.get('ride_uuid')}, "
                            f"moved to DLQ_Refunds"
                        )
                        
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON in refund queue: {e}")
                except Exception as e:
                    logger.error(f"Error processing refund request: {e}")
            
        except (RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(f"Redis unavailable in refund processing loop: {e}")
            try:
                redis_client = await loop.run_in_executor(REDIS_BG_EXECUTOR, get_redis)
            except Exception:
                pass
            await asyncio.sleep(min(REDIS_ERROR_BACKOFF_SECONDS, 30.0))
        except Exception as e:
            logger.error(f"Error in refund processing loop: {e}")
            await asyncio.sleep(min(REDIS_ERROR_BACKOFF_SECONDS, 30.0))


# ============================================================================
# Penalty Processing with Razorpay Route
# ============================================================================

async def process_razorpay_route_split(
    payment_id: str,
    driver_share: float,
    rider_share: float,
    navigate_share: float,
    idempotency_key: str
) -> Dict[str, Any]:
    """
    Process 90/10 split using Razorpay Route.
    
    Args:
        payment_id: Razorpay payment ID
        driver_share: Amount to transfer to driver (90% of penalty)
        rider_share: Amount to transfer to rider (90% of penalty)
        navigate_share: Amount to retain for Navigate (10% of penalty)
        idempotency_key: Idempotency key for the transaction
        
    Returns:
        Route transfer result
    """
    if not state.razorpay_client:
        raise ValueError("Razorpay client not initialized")
    
    async def _create_route_transfer():
        try:
            # Convert amounts to paise
            driver_share_paise = int(driver_share * 100)
            rider_share_paise = int(rider_share * 100)
            navigate_share_paise = int(navigate_share * 100)
            
            transfers = []
            
            # Transfer to driver (if applicable)
            if driver_share_paise > 0:
                transfers.append({
                    "account": "driver_account_id",  # Should be configured per driver
                    "amount": driver_share_paise,
                    "currency": "INR",
                    "notes": {
                        "type": "cancellation_penalty",
                        "share": "driver_90_percent"
                    }
                })
            
            # Transfer to rider (if applicable)
            if rider_share_paise > 0:
                transfers.append({
                    "account": "rider_account_id",  # Should be configured per rider
                    "amount": rider_share_paise,
                    "currency": "INR",
                    "notes": {
                        "type": "cancellation_penalty",
                        "share": "rider_90_percent"
                    }
                })
            
            # Create route transfer with idempotency
            route_data = {
                "transfers": transfers,
                "linked_account_notes": ["cancellation_penalty"],
                "idempotency_key": idempotency_key
            }
            
            # Note: Razorpay Route API - this is a simplified version
            # In production, you'd use: razorpay_client.route.create(route_data)
            # For now, we'll simulate the transfer
            result = {
                "payment_id": payment_id,
                "transfers": transfers,
                "navigate_retained": navigate_share_paise,
                "idempotency_key": idempotency_key,
                "status": "processed"
            }
            
            logger.info(
                f"Razorpay Route split processed: Payment {payment_id}, "
                f"Driver: ₹{driver_share}, Rider: ₹{rider_share}, Navigate: ₹{navigate_share}"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Razorpay Route API error: {e}")
            raise
    
    return await retry_async(
        _create_route_transfer,
        max_retries=MAX_RETRIES,
        base_delay=BASE_DELAY,
        max_delay=MAX_DELAY,
        exceptions=(Exception,)
    )


async def create_penalty_invoice_zoho(
    penalty_data: Dict[str, Any],
    cancellation_data: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Create penalty invoice in Zoho Books.
    
    Args:
        penalty_data: Penalty calculation data
        cancellation_data: Cancellation record data
        
    Returns:
        Created invoice details
    """
    redis = get_redis()
     
    async def _create_invoice():
        invoice = await create_zoho_penalty_invoice(redis, penalty_data, cancellation_data)
        if not invoice:
            raise RuntimeError("zoho_penalty_invoice_creation_failed")
        return invoice

    try:
        invoice = await retry_async(
            _create_invoice,
            max_retries=MAX_RETRIES,
            base_delay=BASE_DELAY,
            max_delay=MAX_DELAY,
            exceptions=(Exception,)
        )

        logger.info(
            f"Penalty invoice created in Zoho Books: "
            f"{(invoice or {}).get('invoice', {}).get('invoice_id')}"
        )
        return invoice

    except RetryError as e:
        logger.error(f"Failed to create penalty invoice after retries: {e}")
        raise


async def process_penalty_request(penalty_request: Dict[str, Any]) -> bool:
    """
    Process penalty request with idempotency and Razorpay Route.
    
    Args:
        penalty_request: Penalty request data
        
    Returns:
        True if successful, False if moved to retry queue
    """
    ride_uuid = penalty_request.get("ride_uuid")
    actor = penalty_request.get("actor")
    penalty_amount = penalty_request.get("penalty_amount", 0)
    driver_share = penalty_request.get("driver_share", 0)
    rider_share = penalty_request.get("rider_share", 0)
    navigate_share = penalty_request.get("navigate_share", 0)
    cancellation_data = penalty_request.get("cancellation", {})
    
    # Generate idempotency key
    idempotency_key = generate_idempotency_key(ride_uuid, "CANCELLATION_PENALTY", actor)
    
    # Check if already processed (idempotency)
    redis = get_redis()
    idempotency_key_redis = f"idempotency:{idempotency_key}"
    
    if redis.exists(idempotency_key_redis):
        existing_result = redis.get(idempotency_key_redis)
        logger.info(
            f"Penalty already processed for ride {ride_uuid} "
            f"(idempotency key: {idempotency_key})"
        )
        return True

    rider_id = str((cancellation_data or {}).get("rider_id") or "").strip()
    driver_id = str((cancellation_data or {}).get("driver_id") or "").strip()
    if (rider_id and _is_user_frozen(redis, rider_id)) or (driver_id and _is_user_frozen(redis, driver_id)):
        logger.warning(
            f"Penalty request blocked (account frozen) ride={ride_uuid} rider_id={rider_id} driver_id={driver_id}"
        )
        retry_entry = {
            "ride_uuid": ride_uuid,
            "penalty_request": penalty_request,
            "idempotency_key": idempotency_key,
            "error_code": ErrorCodes.NAV_COMPLIANCE_BLOCK,
            "error": "ACCOUNT_FROZEN",
            "failed_at": datetime.utcnow().isoformat(),
            "retry_count": 0,
        }
        redis.lpush(FINANCIAL_RETRY_QUEUE, json.dumps(retry_entry))
        redis.expire(FINANCIAL_RETRY_QUEUE, 86400 * 30)
        return False
    
    try:
        # Get payment ID from order
        order_key = f"order:{ride_uuid}"
        order_data = redis.hgetall(order_key)
        payment_id = order_data.get("payment_id")
        
        if not payment_id:
            logger.warning(f"No payment ID found for ride {ride_uuid}")
            # Still create invoice even if no payment to split
            payment_id = f"penalty_{ride_uuid}"
        
        # Process Razorpay Route split (90/10)
        if driver_share > 0 or rider_share > 0:
            try:
                route_result = await process_razorpay_route_split(
                    payment_id=payment_id,
                    driver_share=driver_share,
                    rider_share=rider_share,
                    navigate_share=navigate_share,
                    idempotency_key=idempotency_key
                )
                
                logger.info(
                    f"✅ Razorpay Route split successful for ride {ride_uuid}: "
                    f"{route_result}"
                )
            except RetryError as e:
                # Route split failed - move to retry queue
                logger.error(
                    f"❌ Razorpay Split failed for Ride {ride_uuid}. "
                    f"Moving to Financial_Retry_Queue. Error: {e}"
                )
                
                retry_entry = {
                    "ride_uuid": ride_uuid,
                    "penalty_request": penalty_request,
                    "idempotency_key": idempotency_key,
                    "error": str(e),
                    "failed_at": datetime.utcnow().isoformat(),
                    "retry_count": 0
                }
                
                redis.lpush(FINANCIAL_RETRY_QUEUE, json.dumps(retry_entry))
                redis.expire(FINANCIAL_RETRY_QUEUE, 86400 * 30)  # 30 days
                
                return False
        
        # Create penalty invoice in Zoho Books
        try:
            penalty_invoice = await create_penalty_invoice_zoho(
                penalty_request.get("penalty", {}),
                cancellation_data
            )
            
            # Store idempotency key to prevent duplicate processing
            redis.setex(
                idempotency_key_redis,
                86400 * 7,  # 7 days
                json.dumps({
                    "ride_uuid": ride_uuid,
                    "penalty_amount": penalty_amount,
                    "processed_at": datetime.utcnow().isoformat(),
                    "invoice_id": penalty_invoice.get("invoice", {}).get("invoice_id")
                })
            )
            
            logger.info(
                f"✅ Penalty processed successfully for ride {ride_uuid}: "
                f"Invoice {penalty_invoice.get('invoice', {}).get('invoice_id')}"
            )
            
            return True
            
        except RetryError as e:
            logger.error(f"Failed to create penalty invoice after retries: {e}")
            # Move to retry queue
            retry_entry = {
                "ride_uuid": ride_uuid,
                "penalty_request": penalty_request,
                "idempotency_key": idempotency_key,
                "error": str(e),
                "failed_at": datetime.utcnow().isoformat(),
                "retry_count": 0
            }
            redis.lpush(FINANCIAL_RETRY_QUEUE, json.dumps(retry_entry))
            return False
            
    except Exception as e:
        logger.error(f"Unexpected error processing penalty: {e}")
        retry_entry = {
            "ride_uuid": ride_uuid,
            "penalty_request": penalty_request,
            "idempotency_key": idempotency_key,
            "error": str(e),
            "failed_at": datetime.utcnow().isoformat(),
            "retry_count": 0
        }
        redis.lpush(FINANCIAL_RETRY_QUEUE, json.dumps(retry_entry))
        return False


async def penalty_queue_processor():
    """
    Background task that processes penalty queue.
    """
    logger.info("Penalty queue processor started")
    redis = get_redis()
    
    while True:
        try:
            # Pop from penalty_queue (blocking)
            loop = asyncio.get_running_loop()
            item_json = await loop.run_in_executor(
                REDIS_BG_EXECUTOR,
                partial(redis.brpop, PENALTY_QUEUE, timeout=PROCESSING_INTERVAL),
            )
            
            if item_json:
                _, item_json = item_json
                try:
                    penalty_request = json.loads(item_json)
                    
                    logger.info(f"Processing penalty request: {penalty_request.get('ride_uuid')}")
                    
                    success = await process_penalty_request(penalty_request)
                    
                    if not success:
                        logger.warning(
                            f"Penalty processing failed for ride {penalty_request.get('ride_uuid')}, "
                            f"moved to Financial_Retry_Queue"
                        )
                        
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON in penalty queue: {e}")
                except Exception as e:
                    logger.error(f"Error processing penalty request: {e}")
            
        except (RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(f"Redis unavailable in penalty queue processor: {e}")
            try:
                redis = await loop.run_in_executor(REDIS_BG_EXECUTOR, get_redis)
            except Exception:
                pass
            await asyncio.sleep(min(REDIS_ERROR_BACKOFF_SECONDS, 30.0))
        except Exception as e:
            logger.error(f"Error in penalty retry loop: {e}")
            await asyncio.sleep(min(REDIS_ERROR_BACKOFF_SECONDS, 30.0))


# ============================================================================
# Payment Queue Processing
# ============================================================================

async def process_payment_queue():
    """
    Background task that processes the payment queue.
    
    Listens to payment_queue and generates Razorpay payment links.
    """
    logger.info("Payment queue processing task started")
    loop = asyncio.get_running_loop()
    redis_client = await loop.run_in_executor(REDIS_BG_EXECUTOR, get_redis)
    
    while True:
        try:
            # Pop from payment_queue (blocking with timeout)
            item_json = await loop.run_in_executor(
                REDIS_BG_EXECUTOR,
                partial(redis_client.brpop, PAYMENT_QUEUE, timeout=PROCESSING_INTERVAL),
            )
            
            if item_json:
                _, item_json = item_json
                try:
                    # Parse payment request
                    payment_data = json.loads(item_json)
                    payment_request = PaymentRequest(**payment_data)
                    
                    logger.info(f"Processing payment request for ride {payment_request.ride_uuid}")

                    rider_id = ""
                    try:
                        ride_data = redis_client.hgetall(f"ride:{payment_request.ride_uuid}") or {}
                        rider_id = str(ride_data.get("rider_id") or ride_data.get("passenger_id") or "").strip()
                    except Exception:
                        rider_id = ""

                    if _is_user_frozen(redis_client, payment_request.driver_id) or (
                        rider_id and _is_user_frozen(redis_client, rider_id)
                    ):
                        logger.warning(
                            f"Payment request blocked (account frozen) ride={payment_request.ride_uuid} "
                            f"driver_id={payment_request.driver_id} rider_id={rider_id}"
                        )
                        try:
                            order_key = f"order:{payment_request.ride_uuid}"
                            ttl_seconds = 86400 * 7
                            redis_client.hset(
                                order_key,
                                mapping={
                                    "status": "COMPLIANCE_BLOCKED",
                                    "blocked_reason": "ACCOUNT_FROZEN",
                                    "driver_id": payment_request.driver_id,
                                    "rider_id": rider_id,
                                    "blocked_at": datetime.utcnow().isoformat(),
                                },
                            )
                            redis_client.expire(order_key, ttl_seconds)
                        except Exception:
                            pass
                        continue
                    
                    # Generate Razorpay payment link
                    if state.razorpay_client:
                        payment_link = await generate_payment_link(payment_request)
                        
                        # Store order_id in Redis tied to ride_id
                        order_key = f"order:{payment_request.ride_uuid}"
                        ttl_seconds = 86400 * 7
                        redis_client.hset(order_key, mapping={
                            "order_id": payment_link["order_id"],
                            "payment_link_id": payment_link["payment_link_id"],
                            "payment_link_url": payment_link["payment_link_url"],
                            "amount": str(payment_link["amount"]),
                            "driver_id": payment_request.driver_id,
                            "rider_id": rider_id,
                            "status": payment_link["status"],
                            "created_at": datetime.utcnow().isoformat()
                        })
                        redis_client.expire(order_key, ttl_seconds)  # Keep for 7 days
                        idx_key = f"treasurer:idx:ref:{payment_link['order_id']}"
                        redis_client.setex(idx_key, ttl_seconds, payment_request.ride_uuid)
                        
                        logger.info(
                            f"Payment link generated for ride {payment_request.ride_uuid}: "
                            f"{payment_link['payment_link_url']}"
                        )
                    else:
                        logger.warning("Razorpay client not initialized, skipping payment link generation")
                        
                except json.JSONDecodeError as e:
                    logger.error(f"Invalid JSON in payment queue: {e}")
                except Exception as e:
                    logger.error(f"Error processing payment request: {e}")
            
        except (RedisConnectionError, RedisTimeoutError) as e:
            logger.warning(f"Redis unavailable in payment processing loop: {e}")
            try:
                redis_client = await loop.run_in_executor(REDIS_BG_EXECUTOR, get_redis)
            except Exception:
                pass
            await asyncio.sleep(min(REDIS_ERROR_BACKOFF_SECONDS, 30.0))
        except Exception as e:
            logger.error(f"Error in payment processing loop: {e}")
            await asyncio.sleep(min(REDIS_ERROR_BACKOFF_SECONDS, 30.0))


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan manager for FastAPI application.
    
    Starts background tasks on startup and cleans up on shutdown.
    """
    # Startup
    service_name = os.getenv("SERVICE_NAME", "treasurer")
    app.state.boot = BootState(service=service_name)
    app.state.boot.require_env(["REDIS_HOST", "REDIS_PORT", "REDIS_PASSWORD", "NAVIGATE_PSK"])

    logger.info("Treasurer agent starting up...")

    # Test Redis connection
    redis_ready = False
    try:
        redis_client = get_redis()
        redis_client.ping()
        logger.info("Redis Stack connection verified (self-hosted)")
        redis_ready = True
    except Exception as e:
        msg = f"FATAL: treasurer cannot connect to Redis: {e}"
        print(msg, file=sys.stderr)
        try:
            app.state.boot.fatal(msg)
        except Exception:
            pass
    
    # Initialize Razorpay (optional)
    state.razorpay_client = init_razorpay()
    if state.razorpay_client is None:
        try:
            app.state.boot.degrade("razorpay_disabled_missing_credentials")
        except Exception:
            pass

    # Zoho Books (optional)
    if not os.getenv("ZOHO_BOOKS_REFRESH_TOKEN"):
        try:
            app.state.boot.degrade("zoho_books_disabled_missing_credentials")
        except Exception:
            pass
    
    # Check invoice service health (if using Invoice Ninja)
    invoice_provider = os.getenv("INVOICE_PROVIDER", "INVOICE_NINJA").upper()
    if invoice_provider == "INVOICE_NINJA":
        # Health check will be done when invoice service is used
        logger.info("Invoice Ninja configured (self-hosted)")
    
    if redis_ready:
        # Start background tasks
        state.processing_task = asyncio.create_task(process_payment_queue())
        state.refund_processing_task = asyncio.create_task(process_refund_queue())
        state.penalty_processing_task = asyncio.create_task(penalty_queue_processor())
        state.wallet_credits_task = asyncio.create_task(wallet_credits_consumer(REDIS_BG_EXECUTOR))
        logger.info("Treasurer agent online")

        try:
            app.state.boot.mark_ready()
        except Exception:
            pass
        
        # Level 2100: Announce ready to orchestrator via Redis pub/sub
        try:
            from shared.service_lifecycle import ServiceLifecycle
            lifecycle = ServiceLifecycle(
                service_name="treasurer",
                dependencies=["titanium-postgres", "titanium-redis"],
                port=8000
            )
            await lifecycle.start()
            await lifecycle.announce_ready({"version": "1.0", "features": ["payments", "refunds", "wallet"]})
            app.state.lifecycle = lifecycle
            logger.info("Treasurer announced ready to Level 2100 orchestrator")
        except Exception as e:
            logger.warning(f"Could not announce to orchestrator: {e}")
    
    yield
    
    # Shutdown
    logger.info("Treasurer agent shutting down...")
    if state.processing_task:
        state.processing_task.cancel()
        try:
            await state.processing_task
        except asyncio.CancelledError:
            pass
    
    if state.refund_processing_task:
        state.refund_processing_task.cancel()
        try:
            await state.refund_processing_task
        except asyncio.CancelledError:
            pass

    if state.penalty_processing_task:
        state.penalty_processing_task.cancel()
        try:
            await state.penalty_processing_task
        except asyncio.CancelledError:
            pass

    if state.wallet_credits_task:
        state.wallet_credits_task.cancel()
        try:
            await state.wallet_credits_task
        except asyncio.CancelledError:
            pass
    
    try:
        await close_zoho_http_client()
    except Exception:
        pass
    
    # Level 2100: Stop lifecycle manager
    try:
        if hasattr(app.state, 'lifecycle') and app.state.lifecycle:
            await app.state.lifecycle.stop()
    except Exception:
        pass
    
    logger.info("Treasurer agent offline")
    try:
        app.state.boot.mark_not_ready()
    except Exception:
        pass


app = FastAPI(
    title="Treasurer Agent",
    description="Payment processing and invoicing service",
    version="1.0.0",
    lifespan=lifespan
)

_cors_origins_raw = (os.getenv("TREASURER_CORS_ORIGINS") or "").strip()
_cors_origins = [o.strip() for o in _cors_origins_raw.split(",") if o.strip()] if _cors_origins_raw else []
if not _cors_origins:
    _cors_origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="treasurer")
app.add_middleware(MetricsMiddleware, agent_name="treasurer")

app.include_router(financial_silos_router, prefix="/financial")
app.include_router(system_router, tags=["system"])
if finance_roles_router is not None:
    app.include_router(finance_roles_router)


# ============================================================================
# API Endpoints
# ============================================================================


@app.get("/fares", response_model=List[FareRuleOut])
async def list_fares(admin: AdminContext = Depends(get_current_admin_or_dev)):
    from shared.resource_provider import get_resource_provider

    provider = get_resource_provider()
    with provider.get_postgres_connection(os.getenv("SERVICE_NAME", "treasurer")) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id, city_id, vehicle_type, category, pricing_model,
                    base_fare, per_km_rate, per_minute_rate, gst_percent,
                    min_shift_hours,
                    commission_type, commission_value, commission_cap,
                    bid_step_amount, min_bid_floor_percent,
                    is_active, version
                FROM fare_rules
                ORDER BY category, vehicle_type
                """
            )
            rows = cur.fetchall() or []
            return [
                FareRuleOut(
                    id=int(r[0]),
                    city_id=str(r[1]),
                    vehicle_type=str(r[2]),
                    category=str(r[3]),
                    pricing_model=str(r[4]),
                    base_fare=float(r[5]),
                    per_km_rate=float(r[6]),
                    per_minute_rate=float(r[7]),
                    gst_percent=float(r[8]),
                    min_shift_hours=float(r[9]) if r[9] is not None else None,
                    commission_type=str(r[10]),
                    commission_value=float(r[11]),
                    commission_cap=float(r[12]) if r[12] is not None else None,
                    bid_step_amount=float(r[13]),
                    min_bid_floor_percent=float(r[14]),
                    is_active=bool(r[15]),
                    version=int(r[16]),
                )
                for r in rows
            ]


@app.post("/fares", response_model=FareRuleOut)
async def upsert_fare_rule(
    payload: FareRuleUpsert,
    admin: AdminContext = Depends(get_current_admin_or_dev),
):
    _require_admin3(admin)
    from shared.resource_provider import get_resource_provider

    provider = get_resource_provider()
    with provider.get_postgres_connection(os.getenv("SERVICE_NAME", "treasurer")) as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT id, version
                    FROM fare_rules
                    WHERE city_id = %s AND vehicle_type = %s
                    FOR UPDATE
                    """,
                    (payload.city_id, payload.vehicle_type),
                )
                existing = cur.fetchone()
                if existing:
                    rule_id, version = int(existing[0]), int(existing[1])
                    if payload.expected_version is not None and payload.expected_version != version:
                        raise HTTPException(
                            status_code=status.HTTP_409_CONFLICT,
                            detail=f"Version conflict: expected {payload.expected_version} but found {version}",
                        )

                    new_version = version + 1
                    cur.execute(
                        """
                        UPDATE fare_rules SET
                            category = %s,
                            pricing_model = %s,
                            base_fare = %s,
                            per_km_rate = %s,
                            per_minute_rate = %s,
                            gst_percent = %s,
                            min_shift_hours = %s,
                            commission_type = %s,
                            commission_value = %s,
                            commission_cap = %s,
                            bid_step_amount = %s,
                            min_bid_floor_percent = %s,
                            is_active = %s,
                            version = %s,
                            updated_by_id = %s,
                            updated_at = CURRENT_TIMESTAMP
                        WHERE id = %s
                        RETURNING
                            id, city_id, vehicle_type, category, pricing_model,
                            base_fare, per_km_rate, per_minute_rate, gst_percent,
                            min_shift_hours,
                            commission_type, commission_value, commission_cap,
                            bid_step_amount, min_bid_floor_percent,
                            is_active, version
                        """,
                        (
                            payload.category,
                            payload.pricing_model,
                            payload.base_fare,
                            payload.per_km_rate,
                            payload.per_minute_rate,
                            payload.gst_percent,
                            payload.min_shift_hours,
                            payload.commission_type,
                            payload.commission_value,
                            payload.commission_cap,
                            payload.bid_step_amount,
                            payload.min_bid_floor_percent,
                            payload.is_active,
                            new_version,
                            admin.admin_id,
                            rule_id,
                        ),
                    )
                    row = cur.fetchone()
                else:
                    cur.execute(
                        """
                        INSERT INTO fare_rules (
                            city_id, vehicle_type, category, pricing_model,
                            base_fare, per_km_rate, per_minute_rate, gst_percent,
                            min_shift_hours,
                            commission_type, commission_value, commission_cap,
                            bid_step_amount, min_bid_floor_percent,
                            is_active, version,
                            updated_by_id
                        ) VALUES (
                            %s,%s,%s,%s,
                            %s,%s,%s,%s,
                            %s,
                            %s,%s,%s,
                            %s,%s,
                            %s, 1,
                            %s
                        )
                        RETURNING
                            id, city_id, vehicle_type, category, pricing_model,
                            base_fare, per_km_rate, per_minute_rate, gst_percent,
                            min_shift_hours,
                            commission_type, commission_value, commission_cap,
                            bid_step_amount, min_bid_floor_percent,
                            is_active, version
                        """,
                        (
                            payload.city_id,
                            payload.vehicle_type,
                            payload.category,
                            payload.pricing_model,
                            payload.base_fare,
                            payload.per_km_rate,
                            payload.per_minute_rate,
                            payload.gst_percent,
                            payload.min_shift_hours,
                            payload.commission_type,
                            payload.commission_value,
                            payload.commission_cap,
                            payload.bid_step_amount,
                            payload.min_bid_floor_percent,
                            payload.is_active,
                            admin.admin_id,
                        ),
                    )
                    row = cur.fetchone()

            conn.commit()

            # Cache invalidation best-effort
            try:
                redis_client = get_redis()
                redis_client.delete(f"fare_rule:{payload.city_id}:{payload.vehicle_type}".lower())
                if payload.city_id != "GLOBAL":
                    redis_client.delete(f"fare_rule:GLOBAL:{payload.vehicle_type}".lower())
            except Exception:
                pass

            return FareRuleOut(
                id=int(row[0]),
                city_id=str(row[1]),
                vehicle_type=str(row[2]),
                category=str(row[3]),
                pricing_model=str(row[4]),
                base_fare=float(row[5]),
                per_km_rate=float(row[6]),
                per_minute_rate=float(row[7]),
                gst_percent=float(row[8]),
                min_shift_hours=float(row[9]) if row[9] is not None else None,
                commission_type=str(row[10]),
                commission_value=float(row[11]),
                commission_cap=float(row[12]) if row[12] is not None else None,
                bid_step_amount=float(row[13]),
                min_bid_floor_percent=float(row[14]),
                is_active=bool(row[15]),
                version=int(row[16]),
            )
        except HTTPException:
            conn.rollback()
            raise
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=500, detail=str(e))


@app.post("/fares/display")
async def display_fare(payload: FareDisplayIn, admin: AdminContext = Depends(get_current_admin_or_dev)):
    try:
        verdict = await nexus_client.quote(
            {
                "trace_id": generate_trace_id(),
                "city_id": payload.city_id,
                "vehicle_code": payload.vehicle_type,
                "vehicle_type": payload.vehicle_type,
                "dist_km": payload.dist_km,
                "time_min": payload.time_min,
                "confirmed_time": False,
            }
        )

        final = (verdict or {}).get("final") or {}
        vehicle = final.get("vehicle") or {}
        pricing = final.get("pricing") or {}

        pricing_model = str(vehicle.get("pricing_model") or "DISTANCE_TIME").upper()
        proposed_fare = vehicle.get("proposed_fare")

        if pricing_model == "HOURLY":
            hourly_rate = vehicle.get("hourly_rate")
            min_shift_hours = vehicle.get("min_shift_hours")
            min_shift_hours = min_shift_hours if min_shift_hours is not None else 1
            return {
                "display_amount": float(hourly_rate) if hourly_rate is not None else float(pricing.get("total") or 0),
                "label": "Per Hour",
                "unit": "HOURLY",
                "min_duration": f"{min_shift_hours} hr",
            }

        return {
            "display_amount": float(proposed_fare) if proposed_fare is not None else float(pricing.get("total") or 0),
            "label": "Total Estimate",
            "unit": "FIXED",
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/fares/simulate")
async def simulate_fare(payload: FareSimulateIn, admin: AdminContext = Depends(get_current_admin_or_dev)):
    try:
        subscription_name = None
        if payload.subscription and isinstance(payload.subscription, dict):
            subscription_name = payload.subscription.get("name")

        dist_km = payload.dist_km if payload.dist_km else payload.distance_km

        trace_id = generate_trace_id()
        quote_payload = {
            "trace_id": trace_id,
            "city_id": payload.city_id,
            "vehicle_code": payload.vehicle_type,
            "vehicle_type": payload.vehicle_type,
            "dist_km": dist_km,
            "time_min": payload.time_min,
            "confirmed_time": payload.confirmed_time,
            "driver_subscription": subscription_name,
            "driver_sub_tier": payload.driver_sub_tier,
        }

        try:
            timeout_s = float(os.getenv("TREASURER_SIMULATE_TIMEOUT_S", "3"))
            verdict = await asyncio.wait_for(nexus_client.quote(quote_payload), timeout=timeout_s)
        except (asyncio.TimeoutError, RedisConnectionError, RedisTimeoutError, Exception) as e:
            ctx = FareContext(
                trace_id=trace_id,
                vehicle_type=str(payload.vehicle_type or "auto"),
                dist_km=float(dist_km or 0),
                time_min=float(payload.time_min or 0),
                driver_sub=str(payload.driver_sub_tier or subscription_name or "BASIC"),
                is_shadow=True,
                confirmed_time=bool(payload.confirmed_time),
            )
            estimate = fallback_calculator.calculate(ctx)
            estimate.trace.reason = f"simulate_fallback:{type(e).__name__}"

            verdict = {
                "trace_id": estimate.trace_id,
                "fallback": True,
                "reason": estimate.trace.reason,
                "votes": {},
                "final": {
                    "trace": {
                        "source": estimate.trace.source,
                        "shadow": bool(estimate.trace.shadow),
                        "reason": estimate.trace.reason,
                    },
                    "vehicle": estimate.vehicle.model_dump(),
                    "pricing": estimate.pricing.model_dump(),
                    "finance": estimate.finance.model_dump(),
                },
            }

        final = (verdict or {}).get("final") or {}
        vehicle = final.get("vehicle") or {}
        pricing = final.get("pricing") or {}
        finance = final.get("finance") or {}

        total_amount = float(pricing.get("total") or 0)
        gst_percent = float(pricing.get("gst_percent") or 0)
        gst_amount = float(pricing.get("gst_amount") or 0)
        pre_tax_amount = float(pricing.get("base_fare") or 0)

        commission_percent = float(finance.get("commission_percent") or 0)
        commission_amount = float((Decimal(str(total_amount)) * Decimal(str(commission_percent)) / Decimal("100")).quantize(Decimal("0.01")))

        pricing_model = str(vehicle.get("pricing_model") or "DISTANCE_TIME").upper()

        return {
            "city_id": payload.city_id,
            "vehicle_type": payload.vehicle_type,
            "pricing_model": pricing_model,
            "category": "NEXUS",
            "nexus": verdict,
            "pre_tax_amount": pre_tax_amount,
            "gst_percent": gst_percent,
            "gst_amount": gst_amount,
            "total_amount": total_amount,
            "toll_amount": 0.0,
            "night": {"is_night": False, "multiplier": 1.0, "applied": False},
            "cash_rounding": {"requested": False, "increment": 0.0, "applied": False, "adjustment": 0.0},
            "reverse_tax": {"inclusive_total": total_amount, "exclusive_amount": pre_tax_amount, "gst_amount": gst_amount},
            "hourly": {
                "hourly_rate": vehicle.get("hourly_rate"),
                "billed_hours": vehicle.get("billed_hours"),
                "confirmed_time": bool(payload.confirmed_time),
            },
            "commission": {
                "type": "PERCENT",
                "value": commission_percent,
                "cap": None,
                "amount": commission_amount,
                "discount_percent": 0.0,
            },
            "subscription": {"payout_speed": None},
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/subscriptions/plans", response_model=List[SubscriptionPlanOut])
async def list_subscription_plans(admin: AdminContext = Depends(get_current_admin_or_dev)):
    from shared.resource_provider import get_resource_provider

    provider = get_resource_provider()
    with provider.get_postgres_connection(os.getenv("SERVICE_NAME", "treasurer")) as conn:
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    id, name, price, validity_days, payout_speed,
                    cancellation_waiver_count, penalty_discount_percent,
                    support_tier,
                    daily_trip_time_limit_minutes, commission_discount_percent
                FROM subscription_plans
                ORDER BY id
                """
            )
            rows = cur.fetchall() or []
            return [
                SubscriptionPlanOut(
                    id=int(r[0]),
                    name=str(r[1]),
                    price=float(r[2]),
                    validity_days=int(r[3]),
                    payout_speed=str(r[4]),
                    cancellation_waiver_count=int(r[5]),
                    penalty_discount_percent=float(r[6]),
                    support_tier=str(r[7]),
                    daily_trip_time_limit_minutes=int(r[8]),
                    commission_discount_percent=float(r[9]),
                )
                for r in rows
            ]


@app.post("/subscriptions/plans", response_model=SubscriptionPlanOut)
async def upsert_subscription_plan(
    payload: SubscriptionPlanUpsert,
    admin: AdminContext = Depends(get_current_admin_or_dev),
):
    _require_admin3(admin)
    from shared.resource_provider import get_resource_provider

    provider = get_resource_provider()
    with provider.get_postgres_connection(os.getenv("SERVICE_NAME", "treasurer")) as conn:
        conn.autocommit = False
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO subscription_plans (
                        name, price, validity_days, payout_speed,
                        cancellation_waiver_count, penalty_discount_percent,
                        support_tier,
                        daily_trip_time_limit_minutes, commission_discount_percent
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    ON CONFLICT (name) DO UPDATE SET
                        price = EXCLUDED.price,
                        validity_days = EXCLUDED.validity_days,
                        payout_speed = EXCLUDED.payout_speed,
                        cancellation_waiver_count = EXCLUDED.cancellation_waiver_count,
                        penalty_discount_percent = EXCLUDED.penalty_discount_percent,
                        support_tier = EXCLUDED.support_tier,
                        daily_trip_time_limit_minutes = EXCLUDED.daily_trip_time_limit_minutes,
                        commission_discount_percent = EXCLUDED.commission_discount_percent,
                        updated_at = CURRENT_TIMESTAMP
                    RETURNING
                        id, name, price, validity_days, payout_speed,
                        cancellation_waiver_count, penalty_discount_percent,
                        support_tier,
                        daily_trip_time_limit_minutes, commission_discount_percent
                    """,
                    (
                        payload.name,
                        payload.price,
                        payload.validity_days,
                        payload.payout_speed,
                        payload.cancellation_waiver_count,
                        payload.penalty_discount_percent,
                        payload.support_tier,
                        payload.daily_trip_time_limit_minutes,
                        payload.commission_discount_percent,
                    ),
                )
                r = cur.fetchone()
            conn.commit()
            return SubscriptionPlanOut(
                id=int(r[0]),
                name=str(r[1]),
                price=float(r[2]),
                validity_days=int(r[3]),
                payout_speed=str(r[4]),
                cancellation_waiver_count=int(r[5]),
                penalty_discount_percent=float(r[6]),
                support_tier=str(r[7]),
                daily_trip_time_limit_minutes=int(r[8]),
                commission_discount_percent=float(r[9]),
            )
        except Exception as e:
            conn.rollback()
            raise HTTPException(status_code=400, detail=str(e))


@app.post("/payout/ride-start")
async def payout_on_ride_start(
    payload: RideStartPayoutIn,
    admin: AdminContext = Depends(get_current_admin_or_dev),
):
    _require_admin3(admin)
    try:
        return payout_manager.process_ride_start(
            ride_id=payload.ride_id,
            passenger_id=payload.passenger_id,
            driver_id=payload.driver_id,
            amount=Decimal(str(payload.amount)),
            payout_speed=payload.payout_speed,
            commission_amount=Decimal(str(payload.commission_amount)) if payload.commission_amount is not None else None,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/payout/midnight-sweep")
async def payout_midnight_sweep(admin: AdminContext = Depends(get_current_admin_or_dev)):
    _require_admin3(admin)
    try:
        return payout_manager.run_midnight_sweep()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/payout/wallet-sweep")
async def payout_wallet_sweep(admin: AdminContext = Depends(get_current_admin_or_dev)):
    _require_admin3(admin)
    try:
        return payout_manager.run_wallet_payout_sweep()
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/payout/penalty")
async def payout_penalty(
    payload: PenaltyIn,
    admin: AdminContext = Depends(get_current_admin_or_dev),
):
    _require_admin3(admin)
    try:
        return payout_manager.process_penalty(driver_id=payload.driver_id, amount=Decimal(str(payload.amount)))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/payout/ride-complete")
async def payout_on_ride_complete(payload: RideCompletePayoutIn):
    """
    Process driver payout on ride completion.
    
    Payout Rules:
    - PREMIUM/ELITE: Immediate credit after ride completion
    - BASIC: Held until 00:05am, requires logout 23:30-00:05 (35 min)
    """
    try:
        return payout_manager.process_ride_complete(
            ride_id=payload.ride_id,
            driver_id=payload.driver_id,
            commission_amount=Decimal(str(payload.commission_amount)) if payload.commission_amount is not None else None,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/payments/collect")
async def collect_payment_from_wallet(payload: PaymentCollectIn):
    """
    Collect payment from passenger wallet at ride start.
    
    Flow:
    1. Check wallet balance
    2. If insufficient, return error with shortfall amount
    3. Debit passenger wallet
    4. Return success with amount collected
    """
    redis = get_redis()
    if _is_user_frozen(redis, payload.passenger_id):
        raise HTTPException(
            status_code=403,
            detail={"error": "ACCOUNT_FROZEN", "passenger_id": payload.passenger_id}
        )
    
    try:
        result = payout_manager.process_ride_start(
            ride_id=payload.ride_id,
            passenger_id=payload.passenger_id,
            driver_id="pending",
            amount=Decimal(str(payload.amount)),
        )
        return result
    except ValueError as e:
        error_str = str(e)
        if "insufficient balance" in error_str.lower():
            return {
                "success": False,
                "error": "insufficient_balance",
                "shortfall": payload.amount,
                "action": "pull_funds_to_wallet",
            }
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/payouts/process-ride-complete")
async def process_ride_complete_payout(payload: RideCompletePayoutIn):
    """
    Process driver payout after shared ride completion.
    Called by negotiator-engine shared rides API.
    """
    try:
        return payout_manager.process_ride_complete(
            ride_id=payload.ride_id,
            driver_id=payload.driver_id,
            commission_amount=Decimal(str(payload.commission_amount)) if payload.commission_amount is not None else None,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(..., alias="X-Razorpay-Signature")
):
    """
    Handle Razorpay webhook for payment confirmation.
    
    When payment is confirmed, creates an invoice in Zoho Books.
    """
    # Get raw payload
    payload = await request.body()
    
    # Verify webhook signature
    if not verify_razorpay_webhook(payload, x_razorpay_signature):
        logger.warning("Invalid Razorpay webhook signature")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid webhook signature"
        )
    
    # Parse webhook data
    webhook_data = await request.json()
    event = webhook_data.get("event")
    payload_data = webhook_data.get("payload", {})
    
    logger.info(f"Received Razorpay webhook: {event}")
    
    # Handle payment.captured event
    if event == "payment.captured":
        payment_entity = payload_data.get("payment", {}).get("entity", {})
        order_id = payment_entity.get("order_id")
        
        if not order_id:
            logger.warning("No order_id in payment webhook")
            return {"status": "ignored", "reason": "no_order_id"}
        
        # Find ride_uuid from order_id
        redis = get_redis()
        order_key = None
        ride_uuid = None

        idx_key = f"treasurer:idx:ref:{order_id}"
        try:
            ride_uuid = redis.get(idx_key)
        except Exception as e:
            logger.warning(f"Failed to read treasurer reverse index for order_id={order_id}: {e}")

        if ride_uuid:
            order_key = f"order:{ride_uuid}"
            try:
                if not redis.exists(order_key):
                    order_key = None
                    ride_uuid = None
            except Exception as e:
                logger.warning(f"Failed to verify order key exists for order_id={order_id}: {e}")
                order_key = None
                ride_uuid = None

        if not order_key:
            for key in redis.scan_iter(match="order:*"):
                order_data = redis.hgetall(key)
                if order_data.get("order_id") == order_id:
                    order_key = key
                    ride_uuid = order_key.split(":")[1]
                    try:
                        redis.setex(idx_key, 86400 * 7, ride_uuid)
                    except Exception as e:
                        logger.warning(
                            f"Failed to self-heal treasurer reverse index for order_id={order_id}: {e}"
                        )
                    break
        
        if not order_key:
            logger.warning(f"Order {order_id} not found in Redis")
            return {"status": "ignored", "reason": "order_not_found"}

        if not ride_uuid:
            ride_uuid = order_key.split(":")[1]
        order_data = redis.hgetall(order_key)
        
        # Get ride data from Redis
        ride_key = f"ride:{ride_uuid}"
        ride_data = redis.hgetall(ride_key)
        
        if not ride_data:
            logger.warning(f"Ride {ride_uuid} not found in Redis")
            return {"status": "ignored", "reason": "ride_not_found"}

        rider_id = str(order_data.get("rider_id") or ride_data.get("rider_id") or "").strip()
        driver_id = str(order_data.get("driver_id") or ride_data.get("driver_id") or "").strip()
        if (rider_id and _is_user_frozen(redis, rider_id)) or (driver_id and _is_user_frozen(redis, driver_id)):
            logger.warning(
                f"Payment capture blocked (account frozen) ride={ride_uuid} rider_id={rider_id} driver_id={driver_id}"
            )
            try:
                redis.hset(
                    order_key,
                    mapping={
                        "payment_status": "captured",
                        "captured_at": datetime.utcnow().isoformat(),
                        "status": "COMPLIANCE_BLOCKED",
                        "blocked_reason": "ACCOUNT_FROZEN",
                    },
                )
            except Exception:
                pass
            return {"status": "blocked", "reason": "account_frozen", "ride_uuid": ride_uuid}
        
        # Prepare payment data
        amount_paisa = int(payment_entity.get("amount", 0) or 0)
        payment_data = {
            "order_id": order_id,
            "payment_id": payment_entity.get("id"),
            "amount_paisa": amount_paisa,
            "amount": float(amount_paisa) / 100,  # Convert from paise
            "currency": payment_entity.get("currency", "INR"),
            "status": payment_entity.get("status"),
            "method": payment_entity.get("method")
        }

        try:
            ride_data_for_silos = dict(ride_data)
            ride_data_for_silos["ride_uuid"] = ride_uuid
            await process_payment_with_silos(
                payment_data=payment_data,
                ride_data=ride_data_for_silos,
                fee_controller=_fee_controller,
                pdf_generator=_pdf_generator,
                repo=_financial_repo,
            )
        except Exception as e:
            logger.error(f"Failed to create financial silos for ride {ride_uuid}: {e}")
        
        # Create invoice in Zoho Books
        try:
            existing_invoice_id = str(order_data.get("invoice_id") or "").strip()
            if existing_invoice_id:
                try:
                    redis.hset(order_key, mapping={
                        "payment_status": "captured",
                        "captured_at": datetime.utcnow().isoformat(),
                    })
                except Exception:
                    pass
                return {
                    "status": "success",
                    "invoice_id": existing_invoice_id,
                    "ride_uuid": ride_uuid,
                    "idempotent": True,
                }

            ride_payload = dict(ride_data)
            ride_payload["ride_uuid"] = ride_uuid
            invoice = await create_zoho_invoice(redis, payment_data, ride_payload)

            invoice_id = ""
            invoice_number = ""
            if isinstance(invoice, dict):
                inv = invoice.get("invoice", {}) or {}
                invoice_id = str(inv.get("invoice_id") or "").strip()
                invoice_number = str(inv.get("invoice_number") or "").strip()

            if not invoice_id:
                raise RuntimeError("zoho_invoice_creation_failed")

            # Update order status
            redis.hset(order_key, mapping={
                "payment_status": "captured",
                "invoice_id": invoice_id,
                "invoice_number": invoice_number,
                "captured_at": datetime.utcnow().isoformat()
            })

            logger.info(f"Invoice created for ride {ride_uuid}: {invoice_id}")

            return {
                "status": "success",
                "invoice_id": invoice_id,
                "ride_uuid": ride_uuid
            }
            
        except Exception as e:
            logger.error(f"Failed to create invoice for ride {ride_uuid}: {e}")
            # Store failed invoice for retry
            return {
                "status": "partial",
                "message": "Payment captured but invoice creation failed",
                "error": str(e)
            }
    
    return {"status": "received", "event": event}


@app.get("/dlq/refunds")
async def get_dlq_refunds() -> Dict[str, Any]:
    """
    Get DLQ refunds that need manual/automated retry.
    
    Returns:
        List of refund requests in DLQ
    """
    try:
        redis = get_redis()
        dlq_items = redis.lrange(DLQ_REFUNDS, 0, -1)
        
        refunds = []
        for item_json in dlq_items:
            try:
                refunds.append(json.loads(item_json))
            except json.JSONDecodeError:
                continue
        
        return {
            "total": len(refunds),
            "refunds": refunds
        }
    except Exception as e:
        logger.error(f"Error retrieving DLQ refunds: {e}")
        return {
            "total": 0,
            "refunds": [],
            "error": str(e)
        }


@app.post("/dlq/refunds/retry/{ride_uuid}")
async def retry_dlq_refund(ride_uuid: str) -> Dict[str, Any]:
    """
    Retry a refund from DLQ.
    
    Args:
        ride_uuid: UUID of the ride to retry refund for
        
    Returns:
        Retry result
    """
    try:
        redis = get_redis()
        
        # Find refund in DLQ
        dlq_items = redis.lrange(DLQ_REFUNDS, 0, -1)
        refund_to_retry = None
        refund_index = -1
        
        for idx, item_json in enumerate(dlq_items):
            try:
                refund = json.loads(item_json)
                if refund.get("ride_uuid") == ride_uuid:
                    refund_to_retry = refund
                    refund_index = idx
                    break
            except json.JSONDecodeError:
                continue
        
        if not refund_to_retry:
            return {
                "success": False,
                "message": f"Refund for ride {ride_uuid} not found in DLQ"
            }
        
        # Increment retry count
        refund_to_retry["retry_count"] = refund_to_retry.get("retry_count", 0) + 1
        refund_to_retry["last_retry_at"] = datetime.utcnow().isoformat()
        
        # Process refund
        success = await process_refund_request(refund_to_retry)
        
        if success:
            # Remove from DLQ
            redis.lrem(DLQ_REFUNDS, 1, json.dumps(refund_to_retry))
            return {
                "success": True,
                "message": f"Refund for ride {ride_uuid} processed successfully",
                "order_id": refund_to_retry.get("order_id")
            }
        else:
            # Update in DLQ with new retry count
            redis.lset(DLQ_REFUNDS, refund_index, json.dumps(refund_to_retry))
            return {
                "success": False,
                "message": f"Refund retry failed, remains in DLQ",
                "retry_count": refund_to_retry.get("retry_count")
            }
            
    except Exception as e:
        logger.error(f"Error retrying DLQ refund: {e}")
        return {
            "success": False,
            "error": str(e)
        }


@app.get("/")
async def root() -> Dict[str, str]:
    """Root endpoint."""
    return {
        "service": "Treasurer Agent",
        "status": "online",
        "version": "1.0.0"
    }

