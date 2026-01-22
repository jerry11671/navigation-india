"""
Subscription Agent - The 'Entitlement' Hub.

This agent is the sole owner of Plan Definitions and Entitlement mapping.
Agents query this agent for specific Capabilities instead of checking 'is_premium'.
"""

import asyncio
import os
import json
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any, List
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, status, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from domain.interfaces import IRepository, ILogger
from domain.entitlement_entities import (
    PlanDefinition, UserEntitlements, SubscriptionTier, Capability, FeatureUsage
)
from domain.subscription_entities import Subscription, SubscriptionStatus, SubscriptionTier as SubscriptionBillingTier
from shared.factory import ServiceFactory
from shared.openapi_config import get_openapi_config
from shared.calendar_service import CalendarService
from shared.redis_client import get_redis
from shared.contracts.entitlements import PLAN_MATRIX
from shared.logger import logger
from agents.subscription.api.internal import router as internal_router
from agents.subscription.api.endpoints.cancellation import router as cancellation_router


# ============================================================================
# Default Plan Definitions (Single Source of Truth)
# ============================================================================

_DEFAULT_PLANS_LEGACY = {
    SubscriptionTier.BASIC: PlanDefinition(
        tier=SubscriptionTier.BASIC,
        name="Basic Plan",
        capabilities={
            Capability.CAN_SELECT_LADY_DRIVER.value: False,
            Capability.EXTRA_CABIN_BAG_ALLOWED.value: False,
            Capability.MAX_BOOKING_WINDOW_HOURS.value: 2,
            Capability.ELITE_MATCH.value: False,
            Capability.PRIORITY_SUPPORT.value: False,
            Capability.MULTI_CITY_BOOKING.value: False,
            Capability.CANCELLATION_WAIVER.value: False,
            Capability.SURGE_PRICE_PROTECTION.value: False,
        },
        enabled=True
    ),
    SubscriptionTier.PREMIUM: PlanDefinition(
        tier=SubscriptionTier.PREMIUM,
        name="Premium Plan",
        capabilities={
            Capability.CAN_SELECT_LADY_DRIVER.value: True,
            Capability.EXTRA_CABIN_BAG_ALLOWED.value: True,
            Capability.MAX_BOOKING_WINDOW_HOURS.value: 168,  # 7 days
            Capability.ELITE_MATCH.value: True,
            Capability.PRIORITY_SUPPORT.value: True,
            Capability.MULTI_CITY_BOOKING.value: False,
            Capability.CANCELLATION_WAIVER.value: True,
            Capability.SURGE_PRICE_PROTECTION.value: True,
        },
        enabled=True
    ),
    SubscriptionTier.ENTERPRISE: PlanDefinition(
        tier=SubscriptionTier.ENTERPRISE,
        name="Enterprise Plan",
        capabilities={
            Capability.CAN_SELECT_LADY_DRIVER.value: True,
            Capability.EXTRA_CABIN_BAG_ALLOWED.value: True,
            Capability.MAX_BOOKING_WINDOW_HOURS.value: 720,  # 30 days
            Capability.ELITE_MATCH.value: True,
            Capability.PRIORITY_SUPPORT.value: True,
            Capability.MULTI_CITY_BOOKING.value: True,
            Capability.CANCELLATION_WAIVER.value: True,
            Capability.SURGE_PRICE_PROTECTION.value: True,
        },
        enabled=True
    ),
}

DEFAULT_PLANS = PLAN_MATRIX

# Feature Killswitch (master toggle to disable features across all tiers)
FEATURE_KILLSWITCH: Dict[str, bool] = {
    capability.value: True for capability in Capability
}


# ============================================================================
# Pydantic Models
# ============================================================================

class EntitlementsResponse(BaseModel):
    """User entitlements response."""
    user_id: str
    tier: str
    capabilities: Dict[str, Any]
    valid_until: str
    subscription_id: Optional[str] = None
    is_active: bool = True


class PlanDefinitionResponse(BaseModel):
    """Plan definition response."""
    tier: str
    name: str
    capabilities: Dict[str, Any]
    enabled: bool


class FeatureMatrixResponse(BaseModel):
    """Feature matrix response for admin dashboard."""
    plans: List[PlanDefinitionResponse]
    killswitch: Dict[str, bool]


class LiveStatsResponse(BaseModel):
    """Live user stats response."""
    active_subscribers: int
    feature_heatmap: Dict[str, int]
    churn_rate: float
    churn_warning: bool


class CapabilityUpdateRequest(BaseModel):
    """Request to update capability for a plan."""
    tier: str
    capability: str
    value: Any


class KillswitchUpdateRequest(BaseModel):
    """Request to update feature killswitch."""
    capability: str
    enabled: bool


class CancelSubscriptionRequest(BaseModel):
    """Request to cancel subscription gracefully."""
    user_id: str = Field(min_length=1)


# ============================================================================
# Application State
# ============================================================================

class SubscriptionState:
    """Application state for Subscription agent."""
    
    def __init__(self, repo: IRepository, logger_instance: ILogger):
        """
        Initialize state with dependencies.
        
        Args:
            repo: Repository adapter
            logger_instance: Logger instance
        """
        self.repo = repo
        self.logger = logger_instance
        self.plans: Dict[SubscriptionTier, PlanDefinition] = DEFAULT_PLANS.copy()
        self.calendar_service = CalendarService()
        self.active_websockets: Dict[str, WebSocket] = {}
        
        # Load plans from repository if available
        self._load_plans_from_repo()
    
    def _load_plans_from_repo(self):
        """Load plan definitions from repository."""
        try:
            # Try to load custom plans from repo
            for tier in SubscriptionTier:
                plan_key = f"plan:{tier.value}"
                plan_data = self.repo.get_key(plan_key)
                if plan_data:
                    plan_dict = json.loads(plan_data) if isinstance(plan_data, str) else plan_data
                    self.plans[tier] = PlanDefinition.from_dict(plan_dict)
                    self.logger.info(f"Loaded custom plan definition for {tier.value}")
        except Exception as e:
            self.logger.warning(f"Failed to load plans from repository: {e}, using defaults")

    def _map_subscription_tier(self, tier: SubscriptionBillingTier) -> SubscriptionTier:
        if tier == SubscriptionBillingTier.PREMIUM:
            return SubscriptionTier.PREMIUM
        if tier == SubscriptionBillingTier.ELITE:
            return SubscriptionTier.ENTERPRISE
        return SubscriptionTier.BASIC
    
    def get_user_entitlements(self, user_id: str) -> UserEntitlements:
        """
        Get user entitlements based on active subscription.
        
        Returns Basic entitlements if no subscription or agent unreachable (safe-fail).
        
        V3: Identity-Linked Feature Gating for Lady Driver:
        - `can_request_lady_driver` requires: user.gender == 'Female' AND user.is_verified == True
        - This overrides plan capability if user doesn't meet identity requirements
        
        Args:
            user_id: User identifier
            
        Returns:
            UserEntitlements with capabilities
        """
        try:
            # Get active subscription
            subscription = self.repo.get_subscription(user_id)
            
            if not subscription or not subscription.is_active():
                # Safe-fail: Default to Basic
                return self._get_default_entitlements(user_id)
            
            # Get plan definition
            entitlement_tier = self._map_subscription_tier(subscription.tier)
            plan = self.plans.get(entitlement_tier)
            if not plan or not plan.enabled:
                # Fallback to Basic if plan not found
                return self._get_default_entitlements(user_id)
            
            # Apply killswitch
            capabilities = {}
            for cap_key, cap_value in plan.capabilities.items():
                if FEATURE_KILLSWITCH.get(cap_key, True):
                    capabilities[cap_key] = cap_value
                else:
                    # Feature disabled by killswitch
                    capabilities[cap_key] = False if isinstance(cap_value, bool) else 0
            
            # Identity-Linked Feature Gating: Override can_request_lady_driver based on gender + verification
            if Capability.CAN_SELECT_LADY_DRIVER.value in capabilities:
                # Get passenger profile to check gender and verification status
                try:
                    passenger = self.repo.get_passenger(user_id)
                    if passenger:
                        # Logic: IF user.gender == 'Female' AND user.is_verified == True THEN True ELSE False
                        is_female = passenger.gender and passenger.gender.upper() in ["FEMALE", "F"]
                        is_verified = passenger.idv_verified
                        
                        if is_female and is_verified:
                            # User meets identity requirements - allow capability
                            capabilities[Capability.CAN_SELECT_LADY_DRIVER.value] = True
                        else:
                            # User doesn't meet identity requirements - deny capability
                            capabilities[Capability.CAN_SELECT_LADY_DRIVER.value] = False
                            self.logger.info(
                                f"Lady Driver capability denied for user {user_id}: "
                                f"gender={passenger.gender}, verified={is_verified}"
                            )
                    else:
                        # Passenger not found - deny capability (safe-fail)
                        capabilities[Capability.CAN_SELECT_LADY_DRIVER.value] = False
                except Exception as e:
                    # If we can't check passenger profile, deny capability (safe-fail)
                    self.logger.warning(f"Failed to check passenger profile for {user_id}: {e}, denying Lady Driver capability")
                    capabilities[Capability.CAN_SELECT_LADY_DRIVER.value] = False
            
            # Calculate valid_until (prorated if cancelled)
            if subscription.cancel_at_period_end:
                valid_until = subscription.expiry_date
            else:
                valid_until = subscription.expiry_date
            
            return UserEntitlements(
                user_id=user_id,
                tier=entitlement_tier,
                capabilities=capabilities,
                valid_until=valid_until,
                subscription_id=subscription.subscription_id,
                is_active=True
            )
            
        except Exception as e:
            self.logger.error(f"Error getting entitlements for user {user_id}: {e}")
            # Safe-fail: Default to Basic
            return self._get_default_entitlements(user_id)
    
    def _get_default_entitlements(self, user_id: str) -> UserEntitlements:
        """Get default Basic entitlements (safe-fail)."""
        basic_plan = self.plans.get(SubscriptionTier.BASIC)
        if not basic_plan:
            # Ultimate fallback
            return UserEntitlements(
                user_id=user_id,
                tier=SubscriptionTier.BASIC,
                capabilities={},
                valid_until=datetime.utcnow().isoformat(),
                is_active=False
            )
        
        capabilities = {}
        for cap_key, cap_value in basic_plan.capabilities.items():
            if FEATURE_KILLSWITCH.get(cap_key, True):
                capabilities[cap_key] = cap_value
            else:
                capabilities[cap_key] = False if isinstance(cap_value, bool) else 0
        
        return UserEntitlements(
            user_id=user_id,
            tier=SubscriptionTier.BASIC,
            capabilities=capabilities,
            valid_until=datetime.utcnow().isoformat(),
            is_active=False
        )
    
    def track_feature_usage(self, user_id: str, capability: Capability):
        """Track feature usage for heatmap."""
        try:
            usage = FeatureUsage(
                capability=capability,
                user_id=user_id,
                timestamp=datetime.utcnow().isoformat()
            )
            
            # Store in Redis with TTL (24 hours)
            usage_key = f"feature_usage:{capability.value}:{user_id}:{datetime.utcnow().timestamp()}"
            redis = get_redis()
            redis.setex(usage_key, 86400, json.dumps(usage.to_dict()))
            
            # Add to capability set for counting
            capability_set = f"feature_usage:{capability.value}"
            redis.sadd(capability_set, user_id)
            redis.expire(capability_set, 86400)
            
        except Exception as e:
            self.logger.error(f"Error tracking feature usage: {e}")


state: Optional[SubscriptionState] = None


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager with dependency injection."""
    global state
    
    service_name = os.getenv("SERVICE_NAME", "subscription")
    deps = ServiceFactory.create_all_dependencies(service_name)
    
    state = SubscriptionState(deps["repo"], deps["logger"])
    app.state.subscription_state = state
    
    state.logger.info("Subscription Agent starting up...")
    
    if not state.repo.ping():
        state.logger.warning("Repository connection failed - using safe-fail defaults")
    
    state.logger.info("Subscription Agent online")
    
    yield
    
    state.logger.info("Subscription Agent offline")


openapi_config = get_openapi_config(
    title="Subscription Agent API",
    version="1.0.0",
    description="""
    ## Subscription Agent - The 'Entitlement' Hub
    
    This agent is the sole owner of Plan Definitions and Entitlement mapping.
    Agents query this agent for specific Capabilities instead of checking 'is_premium'.
    
    ### Key Features:
    - **Plan Definitions**: Single source of truth for tier capabilities
    - **Entitlement Mapping**: Capability-based feature gating
    - **Real-Time Sync**: WebSocket/Redis Pub/Sub for instant updates
    - **Safe-Fail**: Defaults to Basic if agent unreachable
    - **Admin Dashboard**: Feature Matrix, Live Stats, Killswitch
    
    ### Capabilities:
    - `can_select_lady_driver`: Boolean
    - `extra_cabin_bag_allowed`: Boolean
    - `max_booking_window_hours`: Integer (2 for Basic, 168 for Premium, 720 for Enterprise)
    - `elite_match`: Boolean
    - `priority_support`: Boolean
    - `multi_city_booking`: Boolean
    - `cancellation_waiver`: Boolean
    - `surge_price_protection`: Boolean
    """,
    agent_name="subscription"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="subscription")
app.add_middleware(MetricsMiddleware, agent_name="subscription")

app.include_router(internal_router)
app.include_router(cancellation_router)


# ============================================================================
# API Endpoints
# ============================================================================

@app.get(
    "/entitlements/{user_id}",
    response_model=EntitlementsResponse,
    tags=["🎫 Entitlements"],
    summary="Get user entitlements",
    description="""
    ## Get User Entitlements
    
    Returns user entitlements based on active subscription.
    Safe-fail: Returns Basic entitlements if no subscription or agent unreachable.
    
    ### Sample Response (Basic):
    ```json
    {
      "user_id": "user-123",
      "tier": "BASIC",
      "capabilities": {
        "can_select_lady_driver": false,
        "extra_cabin_bag_allowed": false,
        "max_booking_window_hours": 2,
        "elite_match": false,
        "priority_support": false
      },
      "valid_until": "2024-01-31T23:59:59Z",
      "is_active": false
    }
    ```
    
    ### Sample Response (Premium):
    ```json
    {
      "user_id": "user-456",
      "tier": "PREMIUM",
      "capabilities": {
        "can_select_lady_driver": true,
        "extra_cabin_bag_allowed": true,
        "max_booking_window_hours": 168,
        "elite_match": true,
        "priority_support": true
      },
      "valid_until": "2024-01-31T23:59:59Z",
      "subscription_id": "sub-abc123",
      "is_active": true
    }
    ```
    """,
    responses={
        200: {
            "description": "User entitlements",
            "content": {
                "application/json": {
                    "examples": {
                        "basic": {
                            "value": {
                                "user_id": "user-123",
                                "tier": "BASIC",
                                "capabilities": {
                                    "can_select_lady_driver": False,
                                    "extra_cabin_bag_allowed": False,
                                    "max_booking_window_hours": 2
                                },
                                "valid_until": "2024-01-31T23:59:59Z",
                                "is_active": False
                            }
                        },
                        "premium": {
                            "value": {
                                "user_id": "user-456",
                                "tier": "PREMIUM",
                                "capabilities": {
                                    "can_select_lady_driver": True,
                                    "extra_cabin_bag_allowed": True,
                                    "max_booking_window_hours": 168,
                                    "elite_match": True,
                                    "priority_support": True
                                },
                                "valid_until": "2024-01-31T23:59:59Z",
                                "subscription_id": "sub-abc123",
                                "is_active": True
                            }
                        }
                    }
                }
            }
        }
    }
)
async def get_entitlements(user_id: str) -> EntitlementsResponse:
    """
    Get user entitlements.
    
    Safe-fail: Returns Basic entitlements if no subscription or agent unreachable.
    
    Args:
        user_id: User identifier
        
    Returns:
        User entitlements with capabilities
    """
    if not state:
        # Ultimate safe-fail
        return EntitlementsResponse(
            user_id=user_id,
            tier=SubscriptionTier.BASIC.value,
            capabilities={},
            valid_until=datetime.utcnow().isoformat(),
            is_active=False
        )
    
    entitlements = state.get_user_entitlements(user_id)
    
    return EntitlementsResponse(
        user_id=entitlements.user_id,
        tier=entitlements.tier.value,
        capabilities=entitlements.capabilities,
        valid_until=entitlements.valid_until,
        subscription_id=entitlements.subscription_id,
        is_active=entitlements.is_active
    )


@app.get(
    "/admin/feature-matrix",
    response_model=FeatureMatrixResponse,
    tags=["🖥️ Admin Dashboard"],
    summary="Get feature matrix for admin dashboard",
    description="""
    ## Feature Matrix
    
    Returns feature matrix with live toggles for admin dashboard.
    Shows all tiers and their capabilities.
    """
)
async def get_feature_matrix() -> FeatureMatrixResponse:
    """Get feature matrix for admin dashboard."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    plans_response = [
        PlanDefinitionResponse(
            tier=plan.tier.value,
            name=plan.name,
            capabilities=plan.capabilities,
            enabled=plan.enabled
        )
        for plan in state.plans.values()
    ]
    
    return FeatureMatrixResponse(
        plans=plans_response,
        killswitch=FEATURE_KILLSWITCH.copy()
    )


@app.get(
    "/admin/live-stats",
    response_model=LiveStatsResponse,
    tags=["🖥️ Admin Dashboard"],
    summary="Get live user stats",
    description="""
    ## Live User Stats
    
    Returns real-time statistics:
    - Active Subscribers count
    - Feature Heatmap (usage in last hour)
    - Churn Rate and Warning (>5% in last hour)
    """
)
async def get_live_stats() -> LiveStatsResponse:
    """Get live user stats."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    try:
        redis = get_redis()
        
        # Count active subscribers
        active_subscribers = 0
        for tier in SubscriptionTier:
            status_key = f"subscription:status:{SubscriptionStatus.ACTIVE.value}"
            count = redis.scard(status_key) if redis.exists(status_key) else 0
            active_subscribers += count
        
        # Feature heatmap (usage in last hour)
        feature_heatmap = {}
        one_hour_ago = datetime.utcnow() - timedelta(hours=1)
        
        for capability in Capability:
            capability_set = f"feature_usage:{capability.value}"
            if redis.exists(capability_set):
                # Count unique users in last hour
                count = redis.scard(capability_set)
                feature_heatmap[capability.value] = count
            else:
                feature_heatmap[capability.value] = 0
        
        # Churn rate (cancellations in last hour)
        current_hour = datetime.utcnow().strftime("%Y-%m-%d-%H")
        cancellation_set = f"cancellations:hour:{current_hour}"
        
        cancellations_this_hour = 0
        if redis.exists(cancellation_set):
            cancellations_this_hour = redis.scard(cancellation_set)
        
        # Calculate churn rate (cancellations / active subscribers)
        if active_subscribers > 0:
            churn_rate = cancellations_this_hour / active_subscribers
        else:
            churn_rate = 0.0
        
        # Churn warning if > 5% in last hour
        churn_warning = churn_rate > 0.05
        
        if churn_warning:
            state.logger.warning(
                f"CHURN WARNING: {churn_rate*100:.2f}% churn rate in last hour "
                f"({cancellations_this_hour} cancellations / {active_subscribers} active)"
            )
        
        return LiveStatsResponse(
            active_subscribers=active_subscribers,
            feature_heatmap=feature_heatmap,
            churn_rate=churn_rate,
            churn_warning=churn_warning
        )
        
    except Exception as e:
        state.logger.error(f"Error getting live stats: {e}")
        raise HTTPException(status_code=500, detail=f"Error getting stats: {e}")


@app.post(
    "/admin/update-capability",
    tags=["🖥️ Admin Dashboard"],
    summary="Update capability for a plan (Live Toggle)",
    description="""
    ## Update Capability
    
    Updates a capability for a specific plan tier.
    Changes take effect immediately via real-time sync.
    
    Example: Move 'Lady Driver' from Premium to Basic by setting:
    ```json
    {
      "tier": "BASIC",
      "capability": "can_select_lady_driver",
      "value": true
    }
    ```
    """
)
async def update_capability(request: CapabilityUpdateRequest) -> Dict[str, Any]:
    """Update capability for a plan."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    try:
        tier = SubscriptionTier(request.tier)
        if tier not in state.plans:
            raise HTTPException(status_code=404, detail=f"Plan {request.tier} not found")
        
        plan = state.plans[tier]
        plan.capabilities[request.capability] = request.value
        
        # Save to repository
        plan_key = f"plan:{tier.value}"
        state.repo.set_key(plan_key, json.dumps(plan.to_dict()))
        
        # Broadcast update via Redis Pub/Sub
        redis = get_redis()
        update_message = {
            "type": "capability_update",
            "tier": tier.value,
            "capability": request.capability,
            "value": request.value,
            "timestamp": datetime.utcnow().isoformat()
        }
        redis.publish("subscription_updates", json.dumps(update_message))
        
        state.logger.info(
            f"Capability {request.capability} updated for {tier.value}: {request.value}"
        )
        
        return {
            "success": True,
            "message": f"Capability {request.capability} updated for {request.tier}",
            "plan": plan.to_dict()
        }
        
    except Exception as e:
        state.logger.error(f"Error updating capability: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating capability: {e}")


@app.post(
    "/admin/killswitch",
    tags=["🖥️ Admin Dashboard"],
    summary="Master killswitch to disable a feature across all tiers",
    description="""
    ## Feature Killswitch
    
    Instantly disables a feature across all tiers if it causes a BAU break.
    This is the master toggle for emergency feature disabling.
    """
)
async def update_killswitch(request: KillswitchUpdateRequest) -> Dict[str, Any]:
    """Update feature killswitch."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    try:
        FEATURE_KILLSWITCH[request.capability] = request.enabled
        
        # Save to repository
        killswitch_key = "feature_killswitch"
        state.repo.set_key(killswitch_key, json.dumps(FEATURE_KILLSWITCH))
        
        # Broadcast update via Redis Pub/Sub
        redis = get_redis()
        update_message = {
            "type": "killswitch_update",
            "capability": request.capability,
            "enabled": request.enabled,
            "timestamp": datetime.utcnow().isoformat()
        }
        redis.publish("subscription_updates", json.dumps(update_message))
        
        state.logger.critical(
            f"Killswitch updated for {request.capability}: {'ENABLED' if request.enabled else 'DISABLED'}"
        )
        
        return {
            "success": True,
            "message": f"Killswitch for {request.capability} {'enabled' if request.enabled else 'disabled'}",
            "killswitch": FEATURE_KILLSWITCH.copy()
        }
        
    except Exception as e:
        state.logger.error(f"Error updating killswitch: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating killswitch: {e}")


@app.post(
    "/track-usage/{user_id}/{capability}",
    tags=["📊 Analytics"],
    summary="Track feature usage for heatmap",
    description="""
    ## Track Feature Usage
    
    Tracks when a user uses a premium feature for the heatmap.
    Called by other agents when a user accesses a premium feature.
    """
)
async def track_usage(user_id: str, capability: str) -> Dict[str, Any]:
    """Track feature usage."""
    if not state:
        raise HTTPException(status_code=500, detail="Service not initialized")
    
    try:
        cap = Capability(capability)
        state.track_feature_usage(user_id, cap)
        
        return {
            "success": True,
            "message": f"Usage tracked for {capability}"
        }
        
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid capability: {capability}")
    except Exception as e:
        state.logger.error(f"Error tracking usage: {e}")
        raise HTTPException(status_code=500, detail=f"Error tracking usage: {e}")


@app.websocket("/ws/entitlements/{user_id}")
async def websocket_entitlements(websocket: WebSocket, user_id: str):
    """
    WebSocket endpoint for real-time entitlement updates.
    
    Pushes subscription changes instantly to user's phone.
    """
    await websocket.accept()
    state.active_websockets[user_id] = websocket
    
    try:
        # Send initial entitlements
        entitlements = state.get_user_entitlements(user_id)
        await websocket.send_json(entitlements.to_dict())
        
        # Subscribe to Redis Pub/Sub for updates
        redis = get_redis()
        pubsub = redis.pubsub()
        pubsub.subscribe("subscription_updates")
        
        # Listen for updates
        while True:
            message = pubsub.get_message(timeout=1.0)
            if message and message["type"] == "message":
                try:
                    update = json.loads(message["data"])
                    # Send update to user
                    await websocket.send_json(update)
                except Exception as e:
                    state.logger.error(f"Error processing WebSocket update: {e}")
            
            # Keep connection alive
            await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        state.logger.info(f"WebSocket disconnected for user {user_id}")
    except Exception as e:
        state.logger.error(f"WebSocket error for user {user_id}: {e}")
    finally:
        if user_id in state.active_websockets:
            del state.active_websockets[user_id]
        pubsub.close()


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "subscription"}
    
    try:
        repo_status = "connected" if state.repo.ping() else "disconnected"
    except:
        repo_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "subscription",
        "repository": repo_status,
        "plans_loaded": len(state.plans)
    }
