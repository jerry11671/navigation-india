"""
Navigate India - Bid Service
Autonomous bid collection and auction management with real-time WebSocket updates
"""
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging
import asyncio

from app.core.config import config
from app.api import bids, rides, websockets
from app.websocket.connection_manager import manager
from app.core.database import engine, Base

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Navigate Bid Service")
    
    # Create database tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    # Start heartbeat monitor
    asyncio.create_task(manager.heartbeat_monitor())
    
    # Register with service discovery (if enabled)
    if config.ENABLE_SERVICE_REGISTRY:
        try:
            from app.core.service_registry import service_client
            await service_client.register()
            asyncio.create_task(service_client.heartbeat_loop())
            logger.info("Registered with service discovery")
        except Exception as e:
            logger.warning(f"Service registry not available: {e}")
    
    logger.info(f"Bid Service started on {config.SERVICE_HOST}:{config.SERVICE_PORT}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Bid Service")
    
    # Unregister from service discovery
    if config.ENABLE_SERVICE_REGISTRY:
        try:
            from app.core.service_registry import service_client
            await service_client.unregister()
        except Exception:
            pass
    
    logger.info("Bid Service stopped")


# Create FastAPI app
app = FastAPI(
    title="Navigate India - Bid Service",
    description="Autonomous bid collection and auction management with 120fps real-time updates",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routers
app.include_router(bids.router, prefix="/api/v1/bids", tags=["Bids"])
app.include_router(rides.router, prefix="/api/v1/rides", tags=["Rides"])
app.include_router(websockets.router, prefix="/ws", tags=["WebSocket"])


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": "Navigate Bid Service",
        "version": "1.0.0",
        "status": "operational",
        "websocket_stats": manager.get_stats()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        
        db_status = "up"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "down"
    
    stats = manager.get_stats()
    
    if db_status == "up":
        return {
            "status": "healthy",
            "db": db_status,
            "websocket_connections": stats['total_connections'],
            "version": "1.0.0"
        }
    else:
        return {
            "status": "degraded",
            "error": "db_down",
            "version": "1.0.0"
        }, 503


@app.get("/metrics")
async def metrics():
    """Service metrics"""
    return {
        "websocket_stats": manager.get_stats(),
        "config": {
            "max_surge": config.MAX_SURGE_MULTIPLIER,
            "max_commission": config.MAX_COMMISSION_RATE,
            "default_bid_deadline": config.DEFAULT_BID_DEADLINE_SECONDS,
            "ml_enabled": config.ML_MODEL_ENABLED
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=config.SERVICE_HOST,
        port=config.SERVICE_PORT,
        reload=True,
        log_level=config.LOG_LEVEL.lower()
    )
