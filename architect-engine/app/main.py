from __future__ import annotations

from fastapi import FastAPI

from app.api.alerts import router as alerts_router
from app.api.god_mode import router as god_mode_router
from app.api.incubator_routes import router as incubator_router
from app.api.bharat_routes import router as bharat_router
from app.api.architect_routes import router as architect_router
from app.api.streams import router as streams_router
from app.api.multimodal import router as multimodal_router
from app.api.ceo_routes import router as ceo_router
from app.api.c_suite_routes import router as c_suite_router
from app.api.auto_coder_routes import router as auto_coder_router
from app.api.navigate_bot_routes import router as navigate_bot_router
from app.api.marketing_plan_routes import router as marketing_plan_router
from app.api.autonomous_routes import router as autonomous_router

app = FastAPI(title="architect-engine")

app.include_router(god_mode_router)
app.include_router(alerts_router)
app.include_router(incubator_router)
app.include_router(bharat_router)
app.include_router(architect_router)
app.include_router(streams_router)
app.include_router(multimodal_router)
app.include_router(ceo_router)
app.include_router(c_suite_router)
app.include_router(auto_coder_router)
app.include_router(navigate_bot_router)
app.include_router(marketing_plan_router)
app.include_router(autonomous_router)


@app.get("/health")
def health() -> dict:
    return {"ok": True}
