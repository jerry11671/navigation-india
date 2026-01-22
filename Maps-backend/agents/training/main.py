"""
Training Agent - Driver Training & Certification Service

Implements mandatory training requirements per Indian ride-hailing guidelines:
- 40 hours of training every 6 months
- Multi-language support (English, Hindi, Telugu, Tamil, Kannada)
- Quiz system with 10% checkpoints
- Enforcement with reminder/mandatory/lockout periods
"""

import os
from contextlib import asynccontextmanager
from typing import Dict, Any, List, Optional

from fastapi import FastAPI, HTTPException, status, Header, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider
from shared.rbac import extract_role_from_jwt, AdminRole

from agents.training.config import TrainingConfig
from agents.training.models import TRAINING_SCHEMA_SQL
from agents.training.services.training_engine import TrainingEngine
from agents.training.services.content_service import ContentService


# ============================================================================
# Pydantic Models
# ============================================================================

class ChapterProgressRequest(BaseModel):
    chapter_id: int
    time_spent_seconds: int = Field(ge=0)
    completed: bool = False


class QuizSubmitRequest(BaseModel):
    chapter_id: int
    answers: Dict[int, str]  # {question_id: selected_option_id}


class CertificationStatusResponse(BaseModel):
    certification_id: Optional[int] = None
    module_code: Optional[str] = None
    status: str
    cycle_start_date: Optional[str] = None
    cycle_end_date: Optional[str] = None
    days_remaining: Optional[int] = None
    total_progress_percent: float = 0
    total_quiz_score_percent: Optional[float] = None
    enforcement_level: str = "none"
    can_drive: bool = True
    message: Optional[str] = None


class LockoutCheckResponse(BaseModel):
    locked_out: bool
    enforcement_level: str
    progress_percent: float
    days_remaining: Optional[int] = None
    message: str = ""


# ============================================================================
# App Lifecycle
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Training Agent starting up...")
    
    # Initialize database schema
    try:
        provider = get_resource_provider()
        with provider.get_postgres_connection(TrainingConfig.SERVICE_NAME) as conn:
            conn.autocommit = True
            with conn.cursor() as cur:
                cur.execute(TRAINING_SCHEMA_SQL)
            logger.info("Training database schema initialized")
    except Exception as e:
        logger.error(f"Failed to initialize training schema: {e}")
    
    yield
    
    logger.info("Training Agent shutting down...")


app = FastAPI(
    title="Navigate Training Service",
    description="Driver Training & Certification Module",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
_origins = os.getenv("TRAINING_CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins if o.strip()] or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Service instances
_training_engine = TrainingEngine()
_content_service = ContentService()


# ============================================================================
# Auth Helpers
# ============================================================================

def get_driver_id_from_token(authorization: str = Header(None)) -> str:
    """Extract driver ID from JWT token"""
    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header required"
        )
    
    token = authorization.replace("Bearer ", "").strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization token"
        )
    
    # In production, decode JWT and extract driver_id
    # For now, we'll use a simple header-based approach
    # The actual implementation should use shared JWT verification
    try:
        import jwt
        secret = os.getenv("NAVIGATE_JWT_SECRET", "dev-secret")
        payload = jwt.decode(token, secret, algorithms=["HS256"])
        driver_id = payload.get("sub") or payload.get("driver_id") or payload.get("user_id")
        if not driver_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token: no driver ID"
            )
        return str(driver_id)
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired"
        )
    except Exception as e:
        # Fallback for development
        if os.getenv("TRAINING_DEV_MODE", "false").lower() == "true":
            return authorization.replace("Bearer ", "").strip()[:50]
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {str(e)}"
        )


# ============================================================================
# Health Endpoint
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    health = {"status": "healthy", "service": "training", "version": "1.0.0"}
    
    try:
        redis = get_redis()
        redis.ping()
        health["redis"] = "up"
    except Exception:
        health["redis"] = "down"
        health["status"] = "degraded"
    
    try:
        provider = get_resource_provider()
        with provider.get_postgres_connection(TrainingConfig.SERVICE_NAME) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        health["db"] = "up"
    except Exception:
        health["db"] = "down"
        health["status"] = "degraded"
    
    return health


# ============================================================================
# Certification Endpoints
# ============================================================================

@app.get("/training/status", response_model=CertificationStatusResponse)
async def get_certification_status(
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Get driver's current training certification status"""
    try:
        result = _training_engine.get_or_create_certification(driver_id)
        return CertificationStatusResponse(**result)
    except Exception as e:
        logger.error(f"Error getting certification status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/training/lockout-check", response_model=LockoutCheckResponse)
async def check_lockout(
    driver_id: str = Depends(get_driver_id_from_token)
):
    """
    Check if driver is locked out from operating.
    Called when driver tries to go online.
    """
    try:
        result = _training_engine.check_driver_lockout(driver_id)
        return LockoutCheckResponse(**result)
    except Exception as e:
        logger.error(f"Error checking lockout: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Content Endpoints
# ============================================================================

@app.get("/training/module")
async def get_module_overview(
    language: str = Query("en", regex="^(en|hi|te|ta|kn)$"),
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Get training module overview with all chapters"""
    try:
        return _content_service.get_module_overview(language)
    except Exception as e:
        logger.error(f"Error getting module overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/training/chapter/{chapter_id}")
async def get_chapter_content(
    chapter_id: int,
    language: str = Query("en", regex="^(en|hi|te|ta|kn)$"),
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Get full content for a specific chapter"""
    try:
        result = _content_service.get_chapter_content(chapter_id, language)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chapter content: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/training/progress")
async def get_driver_progress(
    language: str = Query("en", regex="^(en|hi|te|ta|kn)$"),
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Get driver's progress on all chapters"""
    try:
        result = _content_service.get_driver_progress(driver_id, language)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting driver progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/training/languages")
async def get_available_languages():
    """Get list of supported languages"""
    return _content_service.get_available_languages()


# ============================================================================
# Progress Tracking Endpoints
# ============================================================================

@app.post("/training/progress")
async def record_chapter_progress(
    request: ChapterProgressRequest,
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Record progress on a chapter"""
    try:
        # Validate minimum time spent to prevent speed-scrolling
        if request.completed and request.time_spent_seconds < TrainingConfig.MIN_CHAPTER_TIME_SECONDS:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum time of {TrainingConfig.MIN_CHAPTER_TIME_SECONDS} seconds required to complete a chapter"
            )
        
        result = _training_engine.record_chapter_progress(
            driver_id=driver_id,
            chapter_id=request.chapter_id,
            time_spent_seconds=request.time_spent_seconds,
            completed=request.completed,
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error recording progress: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Quiz Endpoints
# ============================================================================

@app.get("/training/quiz/{chapter_id}")
async def get_chapter_quiz(
    chapter_id: int,
    language: str = Query("en", regex="^(en|hi|te|ta|kn)$"),
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Get quiz questions for a chapter"""
    try:
        result = _training_engine.get_chapter_quiz(chapter_id, language)
        if not result.get("questions"):
            raise HTTPException(status_code=404, detail="No quiz found for this chapter")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting quiz: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/training/quiz/submit")
async def submit_quiz(
    request: QuizSubmitRequest,
    driver_id: str = Depends(get_driver_id_from_token)
):
    """Submit quiz answers and get score"""
    try:
        result = _training_engine.submit_quiz_answers(
            driver_id=driver_id,
            chapter_id=request.chapter_id,
            answers=request.answers,
        )
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error submitting quiz: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Prometheus Metrics
# ============================================================================

try:
    from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware
    setup_prometheus_instrumentation(app, agent_name="training")
    app.add_middleware(MetricsMiddleware, agent_name="training")
except ImportError:
    pass


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("TRAINING_PORT", "8040")))
