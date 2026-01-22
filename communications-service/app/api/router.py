from fastapi import APIRouter
 
from app.api.endpoints import internal
from app.api.endpoints import inbox
from app.api.endpoints import system
from app.api.endpoints import webhooks
from app.api.endpoints import admin_webhooks
 
api_router = APIRouter()
 
api_router.include_router(inbox.router, tags=["inbox"])
api_router.include_router(internal.router, tags=["internal"])
api_router.include_router(system.router, tags=["system"])
api_router.include_router(webhooks.router, tags=["webhooks"])
api_router.include_router(admin_webhooks.router, tags=["admin-webhooks"])
