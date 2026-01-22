"""
Unified API Gateway
Single entry point for all Navigate services
"""

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="Navigate Unified API Gateway",
    version="1.0.0",
    description="Single entry point for all Navigate services"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Service routing configuration
SERVICE_ROUTES = {
    "rides": "http://negotiator-engine:8000",
    "bids": "http://negotiator-engine:8000",
    "auctions": "http://negotiator-engine:8000",
    "payments": "http://treasurer:8000",
    "wallet": "http://treasurer:8000",
    "fares": "http://treasurer:8000",
    "identity": "http://identity-service:8030",
    "driver": "http://identity-service:8030",
    "vehicles": "http://identity-service:8030",
    "support": "http://support-service:8020",
    "tickets": "http://support-service:8020",
    "admin": "http://architect-engine:8000",
    "god": "http://architect-engine:8000",
}


@app.get("/health")
async def health():
    """Gateway health check"""
    return {"status": "healthy", "service": "api-gateway", "version": "1.0.0"}


@app.api_route("/api/v1/{service}/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def route_request(service: str, path: str, request: Request):
    """
    Route requests to appropriate service
    
    Examples:
    - /api/v1/rides/create → negotiator-engine
    - /api/v1/payments/process → treasurer
    - /api/v1/identity/verify → identity-service
    """
    # Get target service
    target_base = SERVICE_ROUTES.get(service)
    
    if not target_base:
        return JSONResponse(
            {"error": f"Unknown service: {service}"},
            status_code=404
        )
    
    # Build target URL
    target_url = f"{target_base}/api/v1/{service}/{path}"
    
    # Forward request
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.request(
                method=request.method,
                url=target_url,
                headers={k: v for k, v in request.headers.items() if k.lower() not in ['host', 'content-length']},
                content=await request.body(),
                params=request.query_params,
            )
            
            return Response(
                content=response.content,
                status_code=response.status_code,
                headers=dict(response.headers),
            )
            
        except httpx.TimeoutException:
            return JSONResponse(
                {"error": "Service timeout"},
                status_code=504
            )
        except httpx.ConnectError:
            return JSONResponse(
                {"error": f"Service unavailable: {service}"},
                status_code=503
            )
        except Exception as e:
            return JSONResponse(
                {"error": str(e)},
                status_code=500
            )


@app.get("/api/v1/services")
async def list_services():
    """List all available services"""
    return {
        "services": list(SERVICE_ROUTES.keys()),
        "gateway_version": "1.0.0",
    }
