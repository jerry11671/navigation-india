from __future__ import annotations

from fastapi import APIRouter

from app.api.endpoints.intent import router as intent_router


router = APIRouter(prefix="/bid", tags=["bid"])
router.include_router(intent_router)
