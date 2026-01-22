from fastapi import APIRouter

from app.api.endpoints import genome, preferences, system, driver_verification, auth_otp

api_router = APIRouter()

api_router.include_router(auth_otp.router, prefix="/identity", tags=["auth-otp"])
api_router.include_router(genome.router, prefix="/identity/genome", tags=["identity-genome"])
api_router.include_router(system.router, tags=["system"])
api_router.include_router(preferences.router, tags=["preferences"])
api_router.include_router(driver_verification.router, prefix="/driver", tags=["driver-verification"])
