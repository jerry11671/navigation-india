"""
Promotions Agent - Pushes delta updates to Offer Management dashboard.

This agent:
- Listens to ride completion and bid acceptance events
- Pushes delta updates to Offer Management for real-time dashboard updates
- Handles offer application logic
"""

import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from typing import Dict, Optional, Any
from datetime import datetime

import httpx
from fastapi import FastAPI, HTTPException, status

from domain.interfaces import IRepository, ILogger
from domain.entities import Ride, RideStatus
from shared.factory import ServiceFactory


# ============================================================================
# Configuration
# ============================================================================

OFFER_MANAGEMENT_URL = os.getenv("OFFER_MANAGEMENT_URL", "http://offer-management:8000")
RIDE_COMPLETION_QUEUE = "ride_completion_queue"
BID_ACCEPTANCE_QUEUE = "bid_acceptance_queue"
PROCESSING_INTERVAL = 0.5  # Check every 500ms for low latency


# ============================================================================
# Application State
# ============================================================================

class PromotionsState:
    """Application state for Promotions agent."""
    
    def __init__(self, repo: IRepository, logger: ILogger):
        """
        Initialize state with dependencies.
        
        Args:
            repo: Repository adapter
            logger: Logger adapter
        """
        self.repo = repo
        self.logger = logger
        self.processing_task: Optional[asyncio.Task] = None
        self.http_client: Optional[httpx.AsyncClient] = None


state: Optional[PromotionsState] = None


# ============================================================================
# Event Processing
# ============================================================================

async def process_ride_completion(ride_data: Dict[str, Any]):
    """
    Process ride completion event and apply offers.
    
    Args:
        ride_data: Ride completion data
    """
    if not state:
        return
    
    ride_id = ride_data.get("ride_uuid")
    rider_id = ride_data.get("rider_id")
    driver_id = ride_data.get("driver_id")
    ride_amount = ride_data.get("amount", 0.0)
    
    if not ride_id or not rider_id:
        return
    
    # Get all active offers for rider
    offers = state.repo.get_all_offers(status="LIVE", target="RIDER")
    offers.extend(state.repo.get_all_offers(status="LIVE", target="ALL"))
    
    for offer in offers:
        try:
            # Apply offer via Offer Management API
            async with state.http_client as client:
                response = await client.post(
                    f"{OFFER_MANAGEMENT_URL}/offers/{offer.offer_id}/apply",
                    headers={
                        "X-User-ID": rider_id,
                        "X-User-Type": "rider"
                    },
                    json={
                        "ride_id": ride_id,
                        "ride_amount": ride_amount
                    },
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    state.logger.info(
                        f"Offer {offer.offer_id} applied to ride {ride_id}: "
                        f"₹{response.json().get('discount_amount', 0)} discount"
                    )
        except Exception as e:
            state.logger.error(f"Error applying offer {offer.offer_id}: {e}")


async def process_bid_acceptance(bid_data: Dict[str, Any]):
    """
    Process bid acceptance event and apply driver offers.
    
    Args:
        bid_data: Bid acceptance data
    """
    if not state:
        return
    
    ride_id = bid_data.get("ride_uuid")
    driver_id = bid_data.get("driver_id")
    ride_amount = bid_data.get("amount", 0.0)
    
    if not ride_id or not driver_id:
        return
    
    # Get all active offers for driver
    offers = state.repo.get_all_offers(status="LIVE", target="DRIVER")
    offers.extend(state.repo.get_all_offers(status="LIVE", target="ALL"))
    
    for offer in offers:
        try:
            # Apply offer via Offer Management API
            async with state.http_client as client:
                response = await client.post(
                    f"{OFFER_MANAGEMENT_URL}/offers/{offer.offer_id}/apply",
                    headers={
                        "X-User-ID": driver_id,
                        "X-User-Type": "driver"
                    },
                    json={
                        "ride_id": ride_id,
                        "ride_amount": ride_amount
                    },
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    state.logger.info(
                        f"Offer {offer.offer_id} applied to driver {driver_id} for ride {ride_id}"
                    )
        except Exception as e:
            state.logger.error(f"Error applying driver offer {offer.offer_id}: {e}")


async def event_processor():
    """
    Background task that processes ride completion and bid acceptance events.
    """
    state.logger.info("Promotions event processor started")
    
    while True:
        try:
            # Check ride completion queue
            ride_completion = state.repo.queue_pop(RIDE_COMPLETION_QUEUE, timeout=PROCESSING_INTERVAL)
            if ride_completion:
                await process_ride_completion(ride_completion)
            
            # Check bid acceptance queue
            bid_acceptance = state.repo.queue_pop(BID_ACCEPTANCE_QUEUE, timeout=PROCESSING_INTERVAL)
            if bid_acceptance:
                await process_bid_acceptance(bid_acceptance)
            
        except Exception as e:
            state.logger.error(f"Error in event processor: {e}")
            await asyncio.sleep(1)


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager with dependency injection."""
    global state
    
    service_name = os.getenv("SERVICE_NAME", "promotions")
    deps = ServiceFactory.create_all_dependencies(service_name)
    
    state = PromotionsState(
        repo=deps["repo"],
        logger=deps["logger"]
    )
    
    state.logger.info("Promotions agent starting up...")
    
    if not state.repo.ping():
        raise ConnectionError("Repository connection failed")
    
    # Initialize HTTP client
    state.http_client = httpx.AsyncClient(timeout=10.0)
    
    # Start event processing
    state.processing_task = asyncio.create_task(event_processor())
    
    state.logger.info("Promotions agent online")
    
    yield
    
    # Shutdown
    if state.processing_task:
        state.processing_task.cancel()
        try:
            await state.processing_task
        except asyncio.CancelledError:
            pass
    
    if state.http_client:
        await state.http_client.aclose()
    
    state.logger.info("Promotions agent offline")


app = FastAPI(
    title="Promotions Agent",
    description="Promotions and offer application service",
    version="1.0.0",
    lifespan=lifespan
)

# Prometheus instrumentation
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
setup_prometheus_instrumentation(app, agent_name="promotions")
app.add_middleware(MetricsMiddleware, agent_name="promotions")


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    if not state:
        return {"status": "unhealthy", "service": "promotions"}
    
    try:
        repo_status = "connected" if state.repo.ping() else "disconnected"
    except:
        repo_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "promotions",
        "repository": repo_status
    }

