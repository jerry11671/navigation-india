"""
Navigate Custom Error Tracking Service
Replaces Sentry with PostgreSQL-based solution
Integrated with Admin Panel
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import asyncpg
import os
import json


app = FastAPI(title="Navigate Error Tracking Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001", "https://admin.navigateindia.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/monitoring")

db_pool: Optional[asyncpg.Pool] = None


class ErrorReport(BaseModel):
    service: str
    error_type: str
    message: str
    stack_trace: Optional[str] = None
    user_id: Optional[int] = None
    request_data: Optional[Dict[str, Any]] = None
    context: Optional[Dict[str, Any]] = None


class ErrorUpdate(BaseModel):
    status: str  # open, resolved, ignored
    resolved_by: Optional[int] = None


@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(
        DATABASE_URL,
        min_size=5,
        max_size=20
    )


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "error-tracking"}


@app.post("/errors/report")
async def report_error(error: ErrorReport):
    """Report a new error (increments count if duplicate)"""
    
    try:
        async with db_pool.acquire() as conn:
            # Check for critical errors and send FCM alerts
            is_critical = error.error_type in ["CRITICAL", "DatabaseError", "PaymentError"]
            
            error_id = await conn.fetchval("""
                INSERT INTO errors (
                    service, error_type, message, stack_trace,
                    user_id, request_data, context, first_seen, last_seen, count
                ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, 1)
                ON CONFLICT (service, error_type, message) 
                DO UPDATE SET 
                    count = errors.count + 1,
                    last_seen = $10,
                    user_id = COALESCE($11, errors.user_id),
                    stack_trace = COALESCE($12, errors.stack_trace)
                RETURNING id
            """, error.service, error.error_type, error.message, error.stack_trace,
                error.user_id, json.dumps(error.request_data or {}), 
                json.dumps(error.context or {}), datetime.utcnow(), datetime.utcnow(),
                datetime.utcnow(), error.user_id, error.stack_trace)
            
            # Send FCM alert for critical errors
            if is_critical:
                await send_critical_alert(error)
        
        return {
            "success": True,
            "error_id": error_id,
            "is_critical": is_critical
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to report error: {e}")


@app.get("/errors/list")
async def list_errors(
    service: Optional[str] = None,
    status: str = "open",
    limit: int = 100,
    offset: int = 0
):
    """List errors with filters"""
    
    try:
        async with db_pool.acquire() as conn:
            if service:
                rows = await conn.fetch("""
                    SELECT id, service, error_type, message, count, 
                           first_seen, last_seen, status, user_id
                    FROM errors
                    WHERE service = $1 AND status = $2
                    ORDER BY last_seen DESC
                    LIMIT $3 OFFSET $4
                """, service, status, limit, offset)
            else:
                rows = await conn.fetch("""
                    SELECT id, service, error_type, message, count, 
                           first_seen, last_seen, status, user_id
                    FROM errors
                    WHERE status = $1
                    ORDER BY last_seen DESC
                    LIMIT $2 OFFSET $3
                """, status, limit, offset)
        
        return {
            "errors": [
                {
                    "id": row["id"],
                    "service": row["service"],
                    "error_type": row["error_type"],
                    "message": row["message"],
                    "count": row["count"],
                    "first_seen": row["first_seen"].isoformat(),
                    "last_seen": row["last_seen"].isoformat(),
                    "status": row["status"],
                    "user_id": row["user_id"]
                }
                for row in rows
            ]
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to list errors: {e}")


@app.get("/errors/{error_id}")
async def get_error_detail(error_id: int):
    """Get full error details including stack trace"""
    
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT id, service, error_type, message, stack_trace,
                       user_id, request_data, context, count,
                       first_seen, last_seen, status,
                       resolved_by, resolved_at
                FROM errors
                WHERE id = $1
            """, error_id)
        
        if not row:
            raise HTTPException(404, "Error not found")
        
        return {
            "id": row["id"],
            "service": row["service"],
            "error_type": row["error_type"],
            "message": row["message"],
            "stack_trace": row["stack_trace"],
            "user_id": row["user_id"],
            "request_data": row["request_data"],
            "context": row["context"],
            "count": row["count"],
            "first_seen": row["first_seen"].isoformat(),
            "last_seen": row["last_seen"].isoformat(),
            "status": row["status"],
            "resolved_by": row["resolved_by"],
            "resolved_at": row["resolved_at"].isoformat() if row["resolved_at"] else None
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Failed to get error: {e}")


@app.patch("/errors/{error_id}")
async def update_error_status(error_id: int, update: ErrorUpdate):
    """Update error status (resolve, ignore, reopen)"""
    
    if update.status not in ["open", "resolved", "ignored"]:
        raise HTTPException(400, "Invalid status")
    
    try:
        async with db_pool.acquire() as conn:
            if update.status == "resolved":
                await conn.execute("""
                    UPDATE errors 
                    SET status = $1, resolved_by = $2, resolved_at = $3
                    WHERE id = $4
                """, update.status, update.resolved_by, datetime.utcnow(), error_id)
            else:
                await conn.execute("""
                    UPDATE errors 
                    SET status = $1, resolved_by = NULL, resolved_at = NULL
                    WHERE id = $2
                """, update.status, error_id)
        
        return {"success": True}
    except Exception as e:
        raise HTTPException(500, f"Failed to update error: {e}")


@app.get("/errors/summary")
async def get_error_summary():
    """Get error statistics for dashboard"""
    
    try:
        async with db_pool.acquire() as conn:
            total_errors = await conn.fetchval("""
                SELECT COUNT(*) FROM errors WHERE status = 'open'
            """) or 0
            
            critical_errors = await conn.fetchval("""
                SELECT COUNT(*) FROM errors 
                WHERE status = 'open' 
                  AND error_type IN ('CRITICAL', 'DatabaseError', 'PaymentError')
            """) or 0
            
            errors_last_hour = await conn.fetchval("""
                SELECT COUNT(*) FROM errors 
                WHERE last_seen > NOW() - INTERVAL '1 hour'
            """) or 0
            
            top_errors = await conn.fetch("""
                SELECT service, error_type, COUNT(*) as occurrences, SUM(count) as total_count
                FROM errors
                WHERE status = 'open'
                GROUP BY service, error_type
                ORDER BY total_count DESC
                LIMIT 10
            """)
        
        return {
            "total_open_errors": total_errors,
            "critical_errors": critical_errors,
            "errors_last_hour": errors_last_hour,
            "top_errors": [
                {
                    "service": row["service"],
                    "error_type": row["error_type"],
                    "occurrences": row["occurrences"],
                    "total_count": row["total_count"]
                }
                for row in top_errors
            ]
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to get summary: {e}")


async def send_critical_alert(error: ErrorReport):
    """Send FCM push to admins for critical errors"""
    
    try:
        import httpx
        
        fcm_url = os.getenv("FCM_NOTIFICATION_URL", "http://communications-service:8010/notification/push")
        admin_tokens = os.getenv("ADMIN_FCM_TOKENS", "").split(",")
        
        for token in admin_tokens:
            if not token:
                continue
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                await client.post(fcm_url, json={
                    "user_id": "admin",
                    "title": f"🚨 CRITICAL: {error.service}",
                    "message": f"{error.error_type}: {error.message[:100]}",
                    "data": {
                        "error_type": error.error_type,
                        "service": error.service,
                        "priority": "critical"
                    }
                })
    except Exception as e:
        print(f"Failed to send critical alert: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8091)
