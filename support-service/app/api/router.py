from fastapi import APIRouter

from app.api.endpoints import chat, claims, stats, system, ticket, tile, tiles, careers, admin_auth

api_router = APIRouter()

api_router.include_router(ticket.router, prefix="/support/ticket", tags=["support-ticket"])
api_router.include_router(stats.router, prefix="/support/stats", tags=["support-stats"])
api_router.include_router(tile.router, prefix="/support/tile", tags=["support-tile"])
api_router.include_router(tiles.router, prefix="/tiles", tags=["tiles"])
api_router.include_router(careers.router, prefix="/careers", tags=["careers"])
api_router.include_router(admin_auth.router, prefix="/admin", tags=["admin-auth"])
api_router.include_router(chat.router, prefix="/chat", tags=["chat"])
api_router.include_router(claims.router, tags=["claims"])
api_router.include_router(system.router, tags=["system"])
