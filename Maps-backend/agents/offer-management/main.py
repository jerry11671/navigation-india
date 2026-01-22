"""
Offer Management Agent - Centralized offer management system.

This agent:
- Manages offers with constraint engine and discount logic
- Tracks real-time metrics (redemption, burn rate, ROI)
- Implements budget cap killswitch
- Enforces overlap protection
- Handles timezone integrity (UTC storage, IST display)
"""

import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any, List
from datetime import datetime, timedelta
import pytz

from fastapi import FastAPI, HTTPException, status, Header, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator, ValidationInfo
import time

from domain.interfaces import IRepository, ILogger
from domain.offer_entities import (
    Offer, OfferStatus, OfferTarget, DiscountType, DiscountLogic,
    OfferConstraint, FrequencyType, OfferMetrics, OfferRedemption
)
from shared.factory import ServiceFactory
from shared.openapi_config import get_openapi_config


# ============================================================================
# Pydantic Models
# ============================================================================

class DiscountLogicInput(BaseModel):
    """Discount logic input model."""
    discount_type: str = Field(..., description="PERCENTAGE, FLAT_AMOUNT, or MAX_OF_BOTH")
    percentage: Optional[float] = Field(None, ge=0, le=100, description="Percentage discount")
    flat_amount: Optional[float] = Field(None, ge=0, description="Flat amount discount")
    max_discount_cap: Optional[float] = Field(None, ge=0, description="Maximum discount per ride")
    
    @field_validator('discount_type')
    @classmethod
    def validate_discount_type(cls, v, info: ValidationInfo):
        """Validate discount type."""
        if v not in ["PERCENTAGE", "FLAT_AMOUNT", "MAX_OF_BOTH"]:
            raise ValueError("discount_type must be PERCENTAGE, FLAT_AMOUNT, or MAX_OF_BOTH")
        return v


class OfferConstraintInput(BaseModel):
    """Offer constraint input model."""
    frequency_type: Optional[str] = Field(None, description="FIRST_X_RIDES or EVERY_X_RIDES")
    frequency_value: Optional[int] = Field(None, ge=1, description="X value for frequency")
    start_date: str = Field(..., description="Start date (ISO format, UTC)")
    end_date: Optional[str] = Field(None, description="End date (ISO format, UTC)")
    target_user_id: Optional[str] = Field(None, description="Specific user ID or None for ALL")
    is_private: bool = Field(False, description="Private offer flag")


class OfferCreate(BaseModel):
    """Offer creation model."""
    label: str = Field(..., min_length=1, max_length=100)
    target: str = Field(..., description="RIDER, DRIVER, or ALL")
    discount_logic: DiscountLogicInput
    constraint: OfferConstraintInput
    budget_cap: Optional[float] = Field(None, ge=0, description="Budget cap for killswitch")


class OfferToggle(BaseModel):
    """Offer toggle model."""
    status: str = Field(..., description="LIVE or STOPPED")


class OfferResponse(BaseModel):
    """Offer response model."""
    offer_id: str
    label: str
    target: str
    status: str
    start_date: Optional[str]
    end_date: Optional[str]
    redemption_count: int
    burn_rate: float
    attributed_revenue: float
    roi: float
    new_user_percentage: float
    returning_user_percentage: float
    budget_cap: Optional[float]
    is_active: bool


# ============================================================================
# Timezone Utilities
# ============================================================================

IST = pytz.timezone('Asia/Kolkata')
UTC = pytz.UTC


def utc_to_ist(utc_datetime_str: str) -> str:
    """Convert UTC datetime string to IST string."""
    try:
        dt = datetime.fromisoformat(utc_datetime_str.replace('Z', '+00:00'))
        if dt.tzinfo is None:
            dt = UTC.localize(dt)
        ist_dt = dt.astimezone(IST)
        return ist_dt.isoformat()
    except Exception:
        return utc_datetime_str


def ist_to_utc(ist_datetime_str: str) -> str:
    """Convert IST datetime string to UTC string."""
    try:
        dt = datetime.fromisoformat(ist_datetime_str)
        if dt.tzinfo is None:
            dt = IST.localize(dt)
        utc_dt = dt.astimezone(UTC)
        return utc_dt.isoformat()
    except Exception:
        return ist_datetime_str


# ============================================================================
# Constraint Engine
# ============================================================================

def check_offer_constraints(offer: Offer, user_id: str, user_type: str, repo: IRepository) -> tuple[bool, str]:
    """
    Check if user can redeem offer based on constraints.
    
    Returns:
        Tuple of (can_redeem, reason)
    """
    # Check target
    if offer.target != OfferTarget.ALL:
        if offer.target == OfferTarget.RIDER and user_type != "rider":
            return False, "Offer is for riders only"
        if offer.target == OfferTarget.DRIVER and user_type != "driver":
            return False, "Offer is for drivers only"
    
    # Check private offer
    if offer.constraint and offer.constraint.is_private:
        if offer.constraint.target_user_id != user_id:
            return False, "Offer is private and not available for this user"
    
    # Check date range
    if offer.constraint:
        now = datetime.utcnow()
        start = datetime.fromisoformat(offer.constraint.start_date.replace('Z', '+00:00'))
        if start > now:
            return False, "Offer has not started yet"
        
        if offer.constraint.end_date:
            end = datetime.fromisoformat(offer.constraint.end_date.replace('Z', '+00:00'))
            if end < now:
                return False, "Offer has expired"
    
    # Check frequency constraints
    if offer.constraint and offer.constraint.frequency_type and offer.constraint.frequency_value:
        redemption_count = repo.get_user_redemption_count(offer.offer_id, user_id)
        
        if offer.constraint.frequency_type == FrequencyType.FIRST_X_RIDES:
            if redemption_count >= offer.constraint.frequency_value:
                return False, f"Offer limited to first {offer.constraint.frequency_value} rides"
        
        if offer.constraint.frequency_type == FrequencyType.EVERY_X_RIDES:
            if redemption_count % offer.constraint.frequency_value != 0:
                return False, f"Offer available every {offer.constraint.frequency_value} rides"
    
    return True, "OK"


# ============================================================================
# Overlap Protection
# ============================================================================

def check_overlap(offer: Offer, repo: IRepository) -> tuple[bool, Optional[str]]:
    """
    Check if offer overlaps with existing general offers.
    
    Returns:
        Tuple of (has_overlap, conflicting_offer_id)
    """
    # Only check for general (non-private) offers
    if offer.constraint and offer.constraint.is_private:
        return False, None
    
    # Get all active general offers for same target
    existing_offers = repo.get_all_offers(status=OfferStatus.LIVE.value, target=offer.target.value)
    
    for existing in existing_offers:
        # Skip self
        if existing.offer_id == offer.offer_id:
            continue
        
        # Skip private offers
        if existing.constraint and existing.constraint.is_private:
            continue
        
        # Check date overlap
        if offer.constraint and existing.constraint:
            offer_start = datetime.fromisoformat(offer.constraint.start_date.replace('Z', '+00:00'))
            offer_end = datetime.fromisoformat(offer.constraint.end_date.replace('Z', '+00:00')) if offer.constraint.end_date else None
            
            existing_start = datetime.fromisoformat(existing.constraint.start_date.replace('Z', '+00:00'))
            existing_end = datetime.fromisoformat(existing.constraint.end_date.replace('Z', '+00:00')) if existing.constraint.end_date else None
            
            # Check overlap
            if offer_end and existing_end:
                if not (offer_end < existing_start or offer_start > existing_end):
                    return True, existing.offer_id
            elif offer_end:
                if offer_start <= existing_start <= offer_end:
                    return True, existing.offer_id
            elif existing_end:
                if existing_start <= offer_start <= existing_end:
                    return True, existing.offer_id
            else:
                # Both have no end date - overlap
                return True, existing.offer_id
    
    return False, None


# ============================================================================
# Budget Cap Monitoring
# ============================================================================

async def monitor_budget_caps(repo: IRepository, logger: ILogger):
    """
    Background task to monitor budget caps and auto-stop offers.
    """
    while True:
        try:
            # Get all live offers
            offers = repo.get_all_offers(status=OfferStatus.LIVE.value)
            
            for offer in offers:
                if offer.check_budget_cap():
                    # Auto-stop offer
                    offer.status = OfferStatus.STOPPED
                    offer.updated_at = datetime.utcnow().isoformat()
                    repo.save_offer(offer)
                    
                    logger.critical(
                        f"Offer {offer.label} reached Budget Cap (₹{offer.budget_cap}). Auto-Stopped."
                    )
                    
                    # Alert Supervisor
                    repo.queue_push("supervisor_alerts", {
                        "event_type": "OFFER_BUDGET_CAP_EXCEEDED",
                        "offer_id": offer.offer_id,
                        "offer_label": offer.label,
                        "budget_cap": offer.budget_cap,
                        "burn_rate": offer.metrics.burn_rate,
                        "timestamp": datetime.utcnow().isoformat()
                    })
            
            # Check every 5 minutes
            await asyncio.sleep(300)
            
        except Exception as e:
            logger.error(f"Error in budget cap monitoring: {e}")
            await asyncio.sleep(60)


async def broadcast_delta_updates(state):
    """
    Background task to broadcast price/ETA updates.
    Placeholder implementation to fix NameError crash.
    """
    try:
        while True:
            # Logic to be implemented later.
            # Sleep to keep the loop running without consuming CPU.
            await asyncio.sleep(10)
    except asyncio.CancelledError:
        pass


# ============================================================================
# Application State
# ============================================================================

class OfferManagementState:
    """Application state for Offer Management agent."""
    
    def __init__(self, repo: IRepository, logger: ILogger):
        """
        Initialize state with dependencies.
        
        Args:
            repo: Repository adapter
            logger: Logger adapter
        """
        self.repo = repo
        self.logger = logger
        self.budget_monitor_task: Optional[asyncio.Task] = None
        self.delta_broadcaster_task: Optional[asyncio.Task] = None
        self.websocket_connections: List[WebSocket] = []
        self.pending_updates: Dict[str, Dict[str, Any]] = {}
        self.update_lock = asyncio.Lock()


state: Optional[OfferManagementState] = None


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager with dependency injection."""
    global state
    
    service_name = os.getenv("SERVICE_NAME", "offer-management")
    deps = ServiceFactory.create_all_dependencies(service_name)
    
    state = OfferManagementState(
        repo=deps["repo"],
        logger=deps["logger"]
    )
    
    state.logger.info("Offer Management agent starting up...")
    
    if not state.repo.ping():
        raise ConnectionError("Repository connection failed")
    
    # Start budget cap monitoring
    state.budget_monitor_task = asyncio.create_task(monitor_budget_caps(state.repo, state.logger))
    
    # Start delta update broadcaster
    state.delta_broadcaster_task = asyncio.create_task(broadcast_delta_updates(state))
    
    state.logger.info("Offer Management agent online")
    
    yield
    
    # Shutdown
    if state.budget_monitor_task:
        state.budget_monitor_task.cancel()
        try:
            await state.budget_monitor_task
        except asyncio.CancelledError:
            pass
    
    if state.delta_broadcaster_task:
        state.delta_broadcaster_task.cancel()
        try:
            await state.delta_broadcaster_task
        except asyncio.CancelledError:
            pass
    
    # Close all WebSocket connections
    for ws in state.websocket_connections:
        try:
            await ws.close()
        except:
            pass
    
    state.logger.info("Offer Management agent offline")


openapi_config = get_openapi_config(
    title="Offer Management Agent API",
    version="1.0.0",
    description="""
    ## Offer Management Agent - Centralized Offer Management
    
    This agent manages offers with constraint engine, discount logic, and real-time metrics.
    
    ### Key Features:
    - **Constraint Engine**: Frequency, date range, and user targeting
    - **Multi-Condition Discount Logic**: Percentage, flat amount, or max of both
    - **Budget Cap Killswitch**: Auto-stops offers when budget exceeded
    - **Overlap Protection**: Prevents stacked discounts
    - **Real-Time Metrics**: WebSocket streaming for live dashboard updates
    
    ### Business Logic:
    - **Discount Calculation**: 
      - PERCENTAGE: `discount = ride_amount × (percentage / 100)`
      - FLAT_AMOUNT: `discount = flat_amount`
      - MAX_OF_BOTH: `discount = max(percentage_discount, flat_amount)`
      - Cap applied if `max_discount_cap` set
    - **Budget Cap Killswitch**: 
      - Monitors burn rate every 5 minutes
      - Auto-stops offer when `burn_rate >= budget_cap`
      - Sends Supervisor alert
    - **Overlap Protection**: 
      - Only one general (non-private) offer active at a time
      - Private offers can overlap
      - Validation on creation and activation
    """,
    agent_name="offer-management"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="offer-management")
app.add_middleware(MetricsMiddleware, agent_name="offer-management")

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev servers
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================================
# API Endpoints
# ============================================================================

@app.post("/offers", status_code=status.HTTP_201_CREATED)
async def create_offer(
    offer_data: OfferCreate,
    x_admin_id: str = Header(..., alias="X-Admin-ID")
) -> Dict[str, Any]:
    """
    Create a new offer.
    
    Args:
        offer_data: Offer creation data
        x_admin_id: Admin ID from header
        
    Returns:
        Created offer
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    # Convert IST dates to UTC
    constraint_data = offer_data.constraint.dict()
    if constraint_data["start_date"]:
        constraint_data["start_date"] = ist_to_utc(constraint_data["start_date"])
    if constraint_data["end_date"]:
        constraint_data["end_date"] = ist_to_utc(constraint_data["end_date"])
    
    # Create offer
    offer = Offer(
        offer_id=str(uuid.uuid4()),
        label=offer_data.label,
        target=OfferTarget(offer_data.target),
        status=OfferStatus.DRAFT,
        discount_logic=DiscountLogic(
            discount_type=DiscountType(offer_data.discount_logic.discount_type),
            percentage=offer_data.discount_logic.percentage,
            flat_amount=offer_data.discount_logic.flat_amount,
            max_discount_cap=offer_data.discount_logic.max_discount_cap
        ),
        constraint=OfferConstraint(
            frequency_type=FrequencyType(constraint_data["frequency_type"]) if constraint_data.get("frequency_type") else None,
            frequency_value=constraint_data.get("frequency_value"),
            start_date=constraint_data["start_date"],
            end_date=constraint_data.get("end_date"),
            target_user_id=constraint_data.get("target_user_id"),
            is_private=constraint_data.get("is_private", False)
        ),
        budget_cap=offer_data.budget_cap,
        created_by=x_admin_id
    )
    
    # Check overlap protection (only for general offers)
    if not offer.constraint.is_private:
        has_overlap, conflicting_id = check_overlap(offer, state.repo)
        if has_overlap:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Offer overlaps with existing general offer {conflicting_id}. Only one general offer can be active at a time."
            )
    
    state.repo.save_offer(offer)
    state.logger.info(f"Offer {offer.label} created by Admin {x_admin_id}")
    
    return offer.to_dict()


@app.get("/offers", response_model=List[OfferResponse])
async def get_all_offers() -> List[OfferResponse]:
    """Get all offers with metrics."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    offers = state.repo.get_all_offers()
    
    result = []
    for offer in offers:
        # Convert UTC dates to IST for display
        start_date = utc_to_ist(offer.constraint.start_date) if offer.constraint else None
        end_date = utc_to_ist(offer.constraint.end_date) if offer.constraint and offer.constraint.end_date else None
        
        result.append(OfferResponse(
            offer_id=offer.offer_id,
            label=offer.label,
            target=offer.target.value,
            status=offer.status.value,
            start_date=start_date,
            end_date=end_date,
            redemption_count=offer.metrics.redemption_count,
            burn_rate=offer.metrics.burn_rate,
            attributed_revenue=offer.metrics.attributed_revenue,
            roi=offer.metrics.roi,
            new_user_percentage=offer.metrics.new_user_percentage,
            returning_user_percentage=offer.metrics.returning_user_percentage,
            budget_cap=offer.budget_cap,
            is_active=offer.is_active()
        ))
    
    return result


@app.get("/offers/{offer_id}", response_model=OfferResponse)
async def get_offer(offer_id: str) -> OfferResponse:
    """Get offer by ID."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    offer = state.repo.get_offer(offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    start_date = utc_to_ist(offer.constraint.start_date) if offer.constraint else None
    end_date = utc_to_ist(offer.constraint.end_date) if offer.constraint and offer.constraint.end_date else None
    
    return OfferResponse(
        offer_id=offer.offer_id,
        label=offer.label,
        target=offer.target.value,
        status=offer.status.value,
        start_date=start_date,
        end_date=end_date,
        redemption_count=offer.metrics.redemption_count,
        burn_rate=offer.metrics.burn_rate,
        attributed_revenue=offer.metrics.attributed_revenue,
        roi=offer.metrics.roi,
        new_user_percentage=offer.metrics.new_user_percentage,
        returning_user_percentage=offer.metrics.returning_user_percentage,
        budget_cap=offer.budget_cap,
        is_active=offer.is_active()
    )


@app.patch("/offers/{offer_id}/toggle", status_code=status.HTTP_200_OK)
async def toggle_offer(
    offer_id: str,
    toggle_data: OfferToggle,
    x_admin_id: str = Header(..., alias="X-Admin-ID")
) -> Dict[str, Any]:
    """
    Toggle offer status (LIVE/STOPPED).
    
    Args:
        offer_id: Offer ID
        toggle_data: Toggle data with status
        x_admin_id: Admin ID from header
        
    Returns:
        Updated offer
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    offer = state.repo.get_offer(offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    new_status = OfferStatus(toggle_data.status)
    
    # Check if trying to activate - verify no overlap
    if new_status == OfferStatus.LIVE and not offer.constraint.is_private:
        has_overlap, conflicting_id = check_overlap(offer, state.repo)
        if has_overlap:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Cannot activate offer - overlaps with existing general offer {conflicting_id}"
            )
    
    # Check budget cap before activating
    if new_status == OfferStatus.LIVE and offer.check_budget_cap():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot activate offer - budget cap (₹{offer.budget_cap}) already exceeded"
        )
    
    old_status = offer.status
    offer.status = new_status
    offer.updated_at = datetime.utcnow().isoformat()
    state.repo.save_offer(offer)
    
    state.logger.info(
        f"Offer {offer.label} toggled {new_status.value} by Admin {x_admin_id} "
        f"(previous: {old_status.value})"
    )
    
    return offer.to_dict()


@app.post("/offers/{offer_id}/apply", status_code=status.HTTP_200_OK)
async def apply_offer(
    offer_id: str,
    user_id: str = Header(..., alias="X-User-ID"),
    user_type: str = Header(..., alias="X-User-Type"),
    ride_id: Optional[str] = None,
    ride_amount: float = 0.0
) -> Dict[str, Any]:
    """
    Apply offer to a ride (called by Matchmaker/Treasurer).
    
    Args:
        offer_id: Offer ID
        user_id: User ID from header
        user_type: User type (rider/driver) from header
        ride_id: Ride ID (optional)
        ride_amount: Original ride amount
        
    Returns:
        Discount amount and updated metrics
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    offer = state.repo.get_offer(offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    # Check if offer is active
    if not offer.is_active():
        raise HTTPException(status_code=400, detail="Offer is not active")
    
    # Check constraints
    can_redeem, reason = check_offer_constraints(offer, user_id, user_type, state.repo)
    if not can_redeem:
        raise HTTPException(status_code=400, detail=reason)
    
    # Calculate discount
    if not offer.discount_logic:
        raise HTTPException(status_code=400, detail="Offer has no discount logic")
    
    discount_amount = offer.discount_logic.calculate_discount(ride_amount)
    
    # Check if this would exceed budget cap
    if offer.budget_cap:
        if offer.metrics.burn_rate + discount_amount > offer.budget_cap:
            raise HTTPException(
                status_code=400,
                detail=f"Applying offer would exceed budget cap (₹{offer.budget_cap})"
            )
    
    # Check if user is new (simplified - check if first redemption)
    redemptions = state.repo.get_redemptions(user_id=user_id)
    is_new_user = len(redemptions) == 0
    
    # Create redemption record
    redemption = OfferRedemption(
        redemption_id=str(uuid.uuid4()),
        offer_id=offer_id,
        user_id=user_id,
        user_type=user_type,
        ride_id=ride_id,
        discount_amount=discount_amount,
        ride_amount=ride_amount,
        is_new_user=is_new_user
    )
    
    state.repo.save_redemption(redemption)
    
    # Update offer metrics
    offer.metrics.redemption_count += 1
    offer.metrics.burn_rate += discount_amount
    offer.metrics.attributed_revenue += ride_amount
    if is_new_user:
        offer.metrics.new_user_count += 1
    else:
        offer.metrics.returning_user_count += 1
    
    offer.updated_at = datetime.utcnow().isoformat()
    state.repo.save_offer(offer)
    
    # Push delta update to dashboard
    start_time = time.time()
    await push_delta_update(
        state,
        offer_id,
        "burn_increment",
        discount_amount,
        {
            "redemption_count": offer.metrics.redemption_count,
            "user_id": user_id,
            "is_new_user": is_new_user
        }
    )
    await push_delta_update(
        state,
        offer_id,
        "revenue_increment",
        ride_amount,
        {"user_id": user_id}
    )
    client_latency = int((time.time() - start_time) * 1000)
    state.logger.info(
        f"Dashboard push: Offer {offer_id} - Burn increment: ₹{discount_amount} - "
        f"ClientLatency: {client_latency}ms"
    )
    
    return {
        "discount_amount": discount_amount,
        "final_amount": ride_amount - discount_amount,
        "metrics": offer.metrics.to_dict()
    }


@app.websocket("/ws/live-metrics")
async def websocket_live_metrics(websocket: WebSocket):
    """
    WebSocket endpoint for live metrics streaming.
    
    Clients connect to receive real-time delta updates.
    """
    if not state:
        await websocket.close(code=1011, reason="Service not initialized")
        return
    
    await websocket.accept()
    state.websocket_connections.append(websocket)
    state.logger.info(f"WebSocket client connected. Total connections: {len(state.websocket_connections)}")
    
    try:
        # Send initial state
        offers = state.repo.get_all_offers()
        initial_state = {
            "type": "initial_state",
            "timestamp": datetime.utcnow().isoformat(),
            "offers": [offer.to_dict() for offer in offers]
        }
        await websocket.send_json(initial_state)
        
        # Keep connection alive and handle pings
        while True:
            try:
                # Wait for ping or timeout
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                # Send keepalive
                await websocket.send_json({"type": "keepalive", "timestamp": datetime.utcnow().isoformat()})
            except WebSocketDisconnect:
                break
                
    except Exception as e:
        state.logger.error(f"WebSocket error: {e}")
    finally:
        if websocket in state.websocket_connections:
            state.websocket_connections.remove(websocket)
        state.logger.info(f"WebSocket client disconnected. Total connections: {len(state.websocket_connections)}")


@app.post("/offers/{offer_id}/reconcile", status_code=status.HTTP_200_OK)
async def reconcile_offer(
    offer_id: str,
    redemption_id: str,
    reason: str = "RIDE_CANCELLED"
) -> Dict[str, Any]:
    """
    Reconcile offer redemption (rollback discount).
    
    Called when a ride is cancelled to reverse the discount.
    
    Args:
        offer_id: Offer ID
        redemption_id: Redemption ID to reverse
        reason: Reason for reconciliation
        
    Returns:
        Reconciliation result
    """
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    offer = state.repo.get_offer(offer_id)
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")
    
    # Get redemption
    redemptions = state.repo.get_redemptions(offer_id=offer_id)
    redemption = next((r for r in redemptions if r.redemption_id == redemption_id), None)
    
    if not redemption:
        raise HTTPException(status_code=404, detail="Redemption not found")
    
    # Rollback metrics
    offer.metrics.redemption_count = max(0, offer.metrics.redemption_count - 1)
    offer.metrics.burn_rate = max(0, offer.metrics.burn_rate - redemption.discount_amount)
    offer.metrics.attributed_revenue = max(0, offer.metrics.attributed_revenue - redemption.ride_amount)
    
    if redemption.is_new_user:
        offer.metrics.new_user_count = max(0, offer.metrics.new_user_count - 1)
    else:
        offer.metrics.returning_user_count = max(0, offer.metrics.returning_user_count - 1)
    
    offer.updated_at = datetime.utcnow().isoformat()
    state.repo.save_offer(offer)
    
    # Push reconciliation delta (negative value for rollback)
    await push_delta_update(
        state,
        offer_id,
        "reconciliation",
        -redemption.discount_amount,
        {
            "redemption_id": redemption_id,
            "reason": reason,
            "type": "rollback"
        }
    )
    
    state.logger.info(
        f"Offer {offer_id} reconciled: ₹{redemption.discount_amount} rolled back "
        f"(reason: {reason})"
    )
    
    return {
        "success": True,
        "reconciled_amount": redemption.discount_amount,
        "metrics": offer.metrics.to_dict()
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "offer-management"}
    
    try:
        repo_status = "connected" if state.repo.ping() else "disconnected"
    except:
        repo_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "offer-management",
        "repository": repo_status,
        "websocket_connections": len(state.websocket_connections) if state else 0
    }
