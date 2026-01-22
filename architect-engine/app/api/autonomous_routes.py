"""
API routes for Autonomous Orchestrator

Endpoints:
- GET /autonomous/status - Get orchestrator status
- POST /autonomous/feature - Request a new feature
- POST /autonomous/error - Report an error for auto-fix
- GET /autonomous/features/pending - List pending features
- GET /autonomous/features/deployed - List deployed features
- POST /autonomous/market/scan - Trigger market scan
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Any, Dict, List, Optional

from app.workers.autonomous_orchestrator import (
    get_orchestrator,
    AutonomousEvent,
    EventType,
)


router = APIRouter(prefix="/autonomous", tags=["autonomous"])


class FeatureRequest(BaseModel):
    name: str = Field(..., description="Feature name")
    description: str = Field(..., description="Feature description")
    priority: int = Field(default=5, ge=1, le=10, description="Priority (1=highest)")
    effort: str = Field(default="medium", description="Estimated effort: small/medium/large")
    files_to_create: List[str] = Field(default_factory=list)
    files_to_modify: List[str] = Field(default_factory=list)


class ErrorReport(BaseModel):
    error_type: str = Field(..., description="Type of error")
    file_path: Optional[str] = Field(None, description="File where error occurred")
    stack_trace: Optional[str] = Field(None, description="Stack trace")
    service: str = Field(..., description="Service that reported the error")
    severity: str = Field(default="HIGH", description="Severity: LOW/MEDIUM/HIGH/CRITICAL")


class MarketScanRequest(BaseModel):
    force: bool = Field(default=False, description="Force scan even if recently scanned")


@router.get("/status")
async def get_status() -> Dict[str, Any]:
    """Get autonomous orchestrator status."""
    try:
        orchestrator = await get_orchestrator()
        return {
            "status": "running",
            **orchestrator.get_status(),
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
        }


@router.post("/feature")
async def request_feature(
    request: FeatureRequest,
    background_tasks: BackgroundTasks,
) -> Dict[str, Any]:
    """Request a new feature to be developed autonomously."""
    try:
        orchestrator = await get_orchestrator()
        
        event = AutonomousEvent(
            event_type=EventType.FEATURE_REQUEST,
            source="api",
            payload={
                "name": request.name,
                "description": request.description,
                "priority": request.priority,
                "effort": request.effort,
                "files_to_create": request.files_to_create,
                "files_to_modify": request.files_to_modify,
            },
            priority=request.priority,
        )
        
        await orchestrator.publish_event(event)
        
        return {
            "status": "queued",
            "message": f"Feature '{request.name}' queued for development",
            "priority": request.priority,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/error")
async def report_error(request: ErrorReport) -> Dict[str, Any]:
    """Report an error for potential auto-fix."""
    try:
        orchestrator = await get_orchestrator()
        
        event = AutonomousEvent(
            event_type=EventType.ERROR_DETECTED,
            source=request.service,
            payload={
                "error_type": request.error_type,
                "file_path": request.file_path,
                "stack_trace": request.stack_trace,
                "severity": request.severity,
            },
            priority=2 if request.severity == "CRITICAL" else 4,
        )
        
        await orchestrator.publish_event(event)
        
        return {
            "status": "received",
            "message": "Error reported for analysis",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/features/pending")
async def get_pending_features() -> Dict[str, Any]:
    """Get list of pending features."""
    try:
        orchestrator = await get_orchestrator()
        
        features = [
            {
                "feature_id": f.feature_id,
                "name": f.name,
                "description": f.description,
                "source": f.source,
                "priority": f.priority,
                "status": f.status,
            }
            for f in orchestrator._pending_features
        ]
        
        return {
            "count": len(features),
            "features": features,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/features/deployed")
async def get_deployed_features() -> Dict[str, Any]:
    """Get list of deployed features."""
    try:
        orchestrator = await get_orchestrator()
        
        features = [
            {
                "feature_id": f.feature_id,
                "name": f.name,
                "description": f.description,
                "source": f.source,
            }
            for f in orchestrator._deployed_features
        ]
        
        return {
            "count": len(features),
            "features": features,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/market/scan")
async def trigger_market_scan(
    request: MarketScanRequest,
    background_tasks: BackgroundTasks,
) -> Dict[str, Any]:
    """Trigger a market scan for trends and anomalies."""
    try:
        orchestrator = await get_orchestrator()
        
        if request.force:
            orchestrator._last_market_scan = 0
        
        # Run scan in background
        async def run_scan():
            report = await orchestrator.horizon_scanner.scan_market_anomalies()
            orchestrator._last_market_scan = report["timestamp"]
        
        background_tasks.add_task(run_scan)
        
        return {
            "status": "scanning",
            "message": "Market scan initiated",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/autofix/trigger")
async def trigger_autofix(background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Manually trigger the auto-fix cycle."""
    try:
        orchestrator = await get_orchestrator()
        
        async def run_autofix():
            result = await orchestrator.auto_coder.autonomous_fix_cycle()
            print(f"Auto-fix result: {result}")
        
        background_tasks.add_task(run_autofix)
        
        return {
            "status": "running",
            "message": "Auto-fix cycle initiated",
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
