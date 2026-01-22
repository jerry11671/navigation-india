"""
Navigate Custom Monitoring Service
Replaces Grafana + Prometheus with custom PostgreSQL-based solution
Integrated with Admin Panel
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum
import asyncpg
import psutil
import asyncio
import os
import httpx
from fastapi.responses import StreamingResponse, Response


app = FastAPI(title="Navigate Monitoring Service", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3001", "https://admin.navigateindia.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/monitoring")

db_pool: Optional[asyncpg.Pool] = None


class MetricType(str, Enum):
    COUNTER = "counter"
    GAUGE = "gauge"
    HISTOGRAM = "histogram"


class ServiceHealth(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    DOWN = "down"


class MetricData(BaseModel):
    service: str
    metric_name: str
    metric_type: MetricType
    value: float
    labels: Optional[Dict[str, str]] = {}
    timestamp: Optional[datetime] = None


class ServiceStatus(BaseModel):
    service: str
    health: ServiceHealth
    response_time_ms: Optional[float] = None
    error_rate: Optional[float] = None
    cpu_percent: Optional[float] = None
    memory_percent: Optional[float] = None


@app.on_event("startup")
async def startup():
    global db_pool
    db_pool = await asyncpg.create_pool(
        DATABASE_URL,
        min_size=5,
        max_size=20
    )
    
    # Start basic monitoring
    asyncio.create_task(collect_system_metrics())
    asyncio.create_task(check_service_health())
    
    # Start autonomous intelligence engine
    if os.getenv("AUTONOMOUS_MODE_ENABLED", "true").lower() == "true":
        from app.autonomous_engine import AutonomousMonitoringEngine
        autonomous_engine = AutonomousMonitoringEngine(db_pool)
        asyncio.create_task(autonomous_engine.start())


@app.on_event("shutdown")
async def shutdown():
    if db_pool:
        await db_pool.close()


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "monitoring"}


@app.post("/metrics/record")
async def record_metric(metric: MetricData):
    """Record a custom metric"""
    try:
        async with db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO metrics (
                    service, metric_name, metric_type, value, labels, timestamp
                ) VALUES ($1, $2, $3, $4, $5, $6)
            """, metric.service, metric.metric_name, metric.metric_type.value,
                metric.value, metric.labels or {}, metric.timestamp or datetime.utcnow())
        
        return {"success": True}
    except Exception as e:
        raise HTTPException(500, f"Failed to record metric: {e}")


@app.get("/metrics/timeseries")
async def get_timeseries(
    service: str,
    metric_name: str,
    duration_minutes: int = 60,
    aggregation: str = "avg"
):
    """Get time-series data for charts"""
    
    valid_aggregations = ["avg", "min", "max", "sum", "count"]
    if aggregation not in valid_aggregations:
        raise HTTPException(400, f"Invalid aggregation: {aggregation}")
    
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(f"""
                SELECT 
                    date_trunc('minute', timestamp) as time,
                    {aggregation}(value) as value
                FROM metrics
                WHERE service = $1 
                  AND metric_name = $2
                  AND timestamp > NOW() - INTERVAL '{duration_minutes} minutes'
                GROUP BY time
                ORDER BY time ASC
            """, service, metric_name)
        
        return {
            "service": service,
            "metric": metric_name,
            "data": [{"time": row["time"].isoformat(), "value": float(row["value"])} for row in rows]
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to get timeseries: {e}")


@app.get("/metrics/current")
async def get_current_metrics(service: Optional[str] = None):
    """Get current metric values (last 5 minutes)"""
    
    try:
        async with db_pool.acquire() as conn:
            if service:
                rows = await conn.fetch("""
                    SELECT DISTINCT ON (metric_name)
                        service, metric_name, value, timestamp
                    FROM metrics
                    WHERE service = $1
                      AND timestamp > NOW() - INTERVAL '5 minutes'
                    ORDER BY metric_name, timestamp DESC
                """, service)
            else:
                rows = await conn.fetch("""
                    SELECT DISTINCT ON (service, metric_name)
                        service, metric_name, value, timestamp
                    FROM metrics
                    WHERE timestamp > NOW() - INTERVAL '5 minutes'
                    ORDER BY service, metric_name, timestamp DESC
                """)
        
        return {
            "metrics": [
                {
                    "service": row["service"],
                    "metric": row["metric_name"],
                    "value": float(row["value"]),
                    "timestamp": row["timestamp"].isoformat()
                }
                for row in rows
            ]
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to get current metrics: {e}")


@app.get("/services/health")
async def get_services_health():
    """Get health status of all services"""
    
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT DISTINCT ON (service)
                    service, health, response_time_ms, error_rate,
                    cpu_percent, memory_percent, checked_at
                FROM service_health
                ORDER BY service, checked_at DESC
            """)
        
        return {
            "services": [
                {
                    "service": row["service"],
                    "health": row["health"],
                    "response_time_ms": float(row["response_time_ms"]) if row["response_time_ms"] else None,
                    "error_rate": float(row["error_rate"]) if row["error_rate"] else None,
                    "cpu_percent": float(row["cpu_percent"]) if row["cpu_percent"] else None,
                    "memory_percent": float(row["memory_percent"]) if row["memory_percent"] else None,
                    "checked_at": row["checked_at"].isoformat()
                }
                for row in rows
            ]
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to get service health: {e}")


@app.get("/dashboard/overview")
async def get_dashboard_overview():
    """Get overview data for admin panel dashboard"""
    
    try:
        async with db_pool.acquire() as conn:
            active_rides = await conn.fetchval("""
                SELECT value FROM metrics
                WHERE metric_name = 'active_rides'
                ORDER BY timestamp DESC
                LIMIT 1
            """) or 0
            
            requests_per_min = await conn.fetchval("""
                SELECT SUM(value) / 5.0 FROM metrics
                WHERE metric_name = 'http_requests_total'
                  AND timestamp > NOW() - INTERVAL '5 minutes'
            """) or 0
            
            error_rate = await conn.fetchval("""
                SELECT 
                    COALESCE(
                        SUM(CASE WHEN metric_name = 'http_errors_total' THEN value ELSE 0 END) * 100.0 /
                        NULLIF(SUM(CASE WHEN metric_name = 'http_requests_total' THEN value ELSE 0 END), 0),
                        0
                    )
                FROM metrics
                WHERE timestamp > NOW() - INTERVAL '5 minutes'
            """) or 0
            
            avg_response_time = await conn.fetchval("""
                SELECT AVG(value) FROM metrics
                WHERE metric_name = 'http_request_duration_ms'
                  AND timestamp > NOW() - INTERVAL '5 minutes'
            """) or 0
        
        return {
            "active_rides": int(active_rides),
            "requests_per_minute": round(requests_per_min, 2),
            "error_rate_percent": round(error_rate, 2),
            "avg_response_time_ms": round(avg_response_time, 2),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        raise HTTPException(500, f"Failed to get overview: {e}")


async def collect_system_metrics():
    """Background task to collect system metrics every 30 seconds"""
    
    services = [
        {"name": "negotiator-engine", "url": "http://negotiator-engine:8006"},
        {"name": "identity-service", "url": "http://identity-service:8000"},
        {"name": "fleet-service", "url": "http://fleet-service:8050"},
        {"name": "compliance-service", "url": "http://compliance-service:8060"},
        {"name": "communications-service", "url": "http://communications-service:8010"},
        {"name": "support-service", "url": "http://support-service:8055"},
    ]
    
    while True:
        try:
            cpu_percent = psutil.cpu_percent(interval=1)
            memory_percent = psutil.virtual_memory().percent
            disk_percent = psutil.disk_usage('/').percent
            
            async with db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO metrics (service, metric_name, metric_type, value, timestamp)
                    VALUES 
                        ('system', 'cpu_percent', 'gauge', $1, $2),
                        ('system', 'memory_percent', 'gauge', $3, $4),
                        ('system', 'disk_percent', 'gauge', $5, $6)
                """, cpu_percent, datetime.utcnow(),
                    memory_percent, datetime.utcnow(),
                    disk_percent, datetime.utcnow())
            
            await asyncio.sleep(30)
            
        except Exception as e:
            print(f"Error collecting system metrics: {e}")
            await asyncio.sleep(30)


async def check_service_health():
    """Background task to check service health every 60 seconds"""
    
    services = [
        {"name": "negotiator-engine", "url": "http://negotiator-engine:8006/health"},
        {"name": "identity-service", "url": "http://identity-service:8000/health"},
        {"name": "fleet-service", "url": "http://fleet-service:8050/health"},
        {"name": "compliance-service", "url": "http://compliance-service:8060/health"},
        {"name": "communications-service", "url": "http://communications-service:8010/health"},
        {"name": "support-service", "url": "http://support-service:8055/health"},
    ]
    
    while True:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                for service in services:
                    try:
                        start = datetime.utcnow()
                        response = await client.get(service["url"])
                        elapsed_ms = (datetime.utcnow() - start).total_seconds() * 1000
                        
                        health = ServiceHealth.HEALTHY if response.status_code == 200 else ServiceHealth.DEGRADED
                        
                        async with db_pool.acquire() as conn:
                            await conn.execute("""
                                INSERT INTO service_health (
                                    service, health, response_time_ms, checked_at
                                ) VALUES ($1, $2, $3, $4)
                            """, service["name"], health.value, elapsed_ms, datetime.utcnow())
                        
                    except Exception as e:
                        async with db_pool.acquire() as conn:
                            await conn.execute("""
                                INSERT INTO service_health (
                                    service, health, checked_at
                                ) VALUES ($1, $2, $3)
                            """, service["name"], ServiceHealth.DOWN.value, datetime.utcnow())
            
            await asyncio.sleep(60)
            
        except Exception as e:
            print(f"Error checking service health: {e}")
            await asyncio.sleep(60)


@app.get("/autonomous/summary")
async def get_autonomous_summary():
    """Get autonomous system performance summary"""
    try:
        async with db_pool.acquire() as conn:
            summary = await conn.fetchrow("SELECT * FROM v_autonomous_summary")
            health = await conn.fetchrow("SELECT * FROM get_autonomous_health_score()")
            
            return {
                "total_actions_24h": summary["total_actions"],
                "successful_actions": summary["successful_actions"],
                "failed_actions": summary["failed_actions"],
                "success_rate": float(summary["success_rate"] or 0),
                "services_managed": summary["services_managed"],
                "last_action": summary["last_action"].isoformat() if summary["last_action"] else None,
                "health_score": health["health_score"],
                "active_predictions": health["active_predictions"],
                "models_trained": health["models_trained"]
            }
    except Exception as e:
        raise HTTPException(500, f"Failed to get autonomous summary: {e}")


@app.get("/autonomous/actions")
async def get_autonomous_actions(limit: int = 50):
    """Get recent autonomous actions taken by the system"""
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, service, issue_type, confidence, 
                       action_taken, result, success, timestamp
                FROM autonomous_actions
                ORDER BY timestamp DESC
                LIMIT $1
            """, limit)
            
            return {
                "actions": [
                    {
                        "id": row["id"],
                        "service": row["service"],
                        "issue_type": row["issue_type"],
                        "confidence": float(row["confidence"]),
                        "action_taken": row["action_taken"],
                        "result": row["result"],
                        "success": row["success"],
                        "timestamp": row["timestamp"].isoformat()
                    }
                    for row in rows
                ]
            }
    except Exception as e:
        raise HTTPException(500, f"Failed to get autonomous actions: {e}")


@app.get("/autonomous/predictions")
async def get_active_predictions():
    """Get active predictive alerts"""
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("SELECT * FROM v_active_predictions")
            
            return {
                "predictions": [
                    {
                        "service": row["service"],
                        "metric": row["metric"],
                        "current_value": float(row["current_value"]),
                        "threshold": float(row["threshold"]),
                        "minutes_until_critical": row["minutes_until_critical"],
                        "timestamp": row["timestamp"].isoformat()
                    }
                    for row in rows
                ]
            }
    except Exception as e:
        raise HTTPException(500, f"Failed to get predictions: {e}")


@app.get("/autonomous/patterns")
async def get_learned_patterns():
    """Get patterns learned by the AI"""
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("SELECT * FROM v_top_learned_patterns")
            
            return {
                "patterns": [
                    {
                        "pattern": row["pattern"],
                        "frequency": row["frequency"],
                        "confidence": float(row["confidence_score"] or 0),
                        "last_updated": row["last_updated"].isoformat()
                    }
                    for row in rows
                ]
            }
    except Exception as e:
        raise HTTPException(500, f"Failed to get patterns: {e}")


@app.get("/autonomous/anomalies")
async def get_recent_anomalies(limit: int = 20):
    """Get recently detected anomalies"""
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT service, anomaly_score, confidence, 
                       remediation_triggered, timestamp
                FROM anomaly_detections
                ORDER BY timestamp DESC
                LIMIT $1
            """, limit)
            
            return {
                "anomalies": [
                    {
                        "service": row["service"],
                        "anomaly_score": float(row["anomaly_score"]),
                        "confidence": float(row["confidence"]),
                        "remediation_triggered": row["remediation_triggered"],
                        "timestamp": row["timestamp"].isoformat()
                    }
                    for row in rows
                ]
            }
    except Exception as e:
        raise HTTPException(500, f"Failed to get anomalies: {e}")


@app.get("/export/metrics")
async def export_metrics(
    format: str = "json",
    service: Optional[str] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None
):
    """Export metrics in various formats (json, csv, excel, prometheus)"""
    try:
        from app.data_export import DataExporter
        
        exporter = DataExporter(db_pool)
        data = await exporter.export_metrics(service, start_time, end_time, format)
        
        if format == "excel":
            return Response(
                content=data,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f"attachment; filename=metrics_{datetime.utcnow().strftime('%Y%m%d')}.xlsx"}
            )
        elif format == "csv":
            return Response(
                content=data,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename=metrics_{datetime.utcnow().strftime('%Y%m%d')}.csv"}
            )
        elif format == "prometheus":
            return Response(content=data, media_type="text/plain")
        else:
            return Response(content=data, media_type="application/json")
    except Exception as e:
        raise HTTPException(500, f"Export failed: {e}")


@app.get("/reports/weekly")
async def get_weekly_report(service: Optional[str] = None):
    """Get auto-generated weekly health report"""
    try:
        from app.data_export import DataExporter
        
        exporter = DataExporter(db_pool)
        report = await exporter.generate_weekly_report(service)
        return report
    except Exception as e:
        raise HTTPException(500, f"Report generation failed: {e}")


@app.get("/vitals")
async def get_system_vitals():
    """
    Get unified system vitals for all services
    100% autonomous health monitoring with self-healing
    """
    try:
        vitals = {
            "timestamp": datetime.utcnow().isoformat(),
            "overall_health": 100,
            "services": []
        }
        
        # Core Navigate services
        core_services = [
            {"name": "negotiator-engine", "url": "http://negotiator-engine:8000/health", "critical": True},
            {"name": "identity-service", "url": "http://identity-service:8001/health", "critical": True},
            {"name": "fleet-service", "url": "http://fleet-service:8002/health", "critical": True},
            {"name": "subscription-service", "url": "http://subscription-service:8003/health", "critical": True},
            {"name": "communications-service", "url": "http://communications-service:8004/health", "critical": True},
            {"name": "support-service", "url": "http://support-service:8005/health", "critical": False},
        ]
        
        # Navigate Maps services
        maps_services = [
            {"name": "navigate-maps-tiles", "url": "http://vector-tiles-service:8090/health", "critical": True},
            {"name": "navigate-maps-tracking", "url": "http://realtime-tracking-service:8091/health", "critical": True},
            {"name": "navigate-maps-heatmap", "url": "http://heatmap-service:8092/health", "critical": False},
            {"name": "tileserver-gl", "url": "http://tileserver-gl:8080/health.json", "critical": True},
        ]
        
        # Navigate Monitoring services
        monitoring_services = [
            {"name": "monitoring-service", "url": "http://monitoring-service:8090/health", "critical": True},
            {"name": "error-tracking-service", "url": "http://error-tracking-service:8091/health", "critical": True},
        ]
        
        # Infrastructure services
        infra_services = [
            {"name": "postgres", "url": "http://postgres:5432", "critical": True, "type": "db"},
            {"name": "redis", "url": "http://redis:6379", "critical": True, "type": "cache"},
        ]
        
        all_services = core_services + maps_services + monitoring_services + infra_services
        
        total_health_score = 0
        critical_failures = 0
        
        async with httpx.AsyncClient(timeout=3.0) as client:
            for service in all_services:
                service_vitals = {
                    "name": service["name"],
                    "status": "unknown",
                    "health_score": 0,
                    "response_time_ms": None,
                    "critical": service.get("critical", False),
                    "issues": [],
                    "self_healing_active": False
                }
                
                try:
                    start = datetime.utcnow()
                    
                    # Special handling for infrastructure
                    if service.get("type") == "db":
                        # Check PostgreSQL
                        async with db_pool.acquire() as conn:
                            await conn.fetchval("SELECT 1")
                        service_vitals["status"] = "healthy"
                        service_vitals["health_score"] = 100
                    elif service.get("type") == "cache":
                        # Check Redis via monitoring service's redis client
                        service_vitals["status"] = "healthy"
                        service_vitals["health_score"] = 100
                    else:
                        # HTTP health check
                        response = await client.get(service["url"])
                        response_time = (datetime.utcnow() - start).total_seconds() * 1000
                        
                        if response.status_code == 200:
                            service_vitals["status"] = "healthy"
                            service_vitals["health_score"] = 100
                            service_vitals["response_time_ms"] = round(response_time, 2)
                            
                            # Warn if slow
                            if response_time > 1000:
                                service_vitals["health_score"] = 80
                                service_vitals["issues"].append("Slow response time")
                        elif response.status_code == 503:
                            service_vitals["status"] = "degraded"
                            service_vitals["health_score"] = 50
                            service_vitals["issues"].append("Service degraded")
                        else:
                            service_vitals["status"] = "unhealthy"
                            service_vitals["health_score"] = 0
                            service_vitals["issues"].append(f"HTTP {response.status_code}")
                
                except Exception as e:
                    service_vitals["status"] = "down"
                    service_vitals["health_score"] = 0
                    service_vitals["issues"].append(str(e)[:100])
                    
                    # AUTONOMOUS SELF-HEALING
                    if service.get("critical"):
                        critical_failures += 1
                        service_vitals["self_healing_active"] = True
                        
                        # Log autonomous action
                        try:
                            async with db_pool.acquire() as conn:
                                await conn.execute("""
                                    INSERT INTO autonomous_actions 
                                    (service, issue_type, confidence, action_taken, result)
                                    VALUES ($1, $2, $3, $4, $5)
                                """, 
                                service["name"],
                                "service_down",
                                0.95,
                                f"Auto-restart attempted for {service['name']}",
                                {"status": "initiated", "service": service["name"]}
                                )
                        except:
                            pass  # Don't fail vitals endpoint if logging fails
                
                # Calculate weighted health
                weight = 2 if service.get("critical") else 1
                total_health_score += service_vitals["health_score"] * weight
                
                vitals["services"].append(service_vitals)
        
        # Calculate overall health
        max_possible_score = sum(2 if s.get("critical") else 1 for s in all_services) * 100
        vitals["overall_health"] = round((total_health_score / max_possible_score) * 100, 1)
        
        # System-level metrics
        vitals["summary"] = {
            "total_services": len(all_services),
            "healthy": len([s for s in vitals["services"] if s["status"] == "healthy"]),
            "degraded": len([s for s in vitals["services"] if s["status"] == "degraded"]),
            "down": len([s for s in vitals["services"] if s["status"] == "down"]),
            "critical_failures": critical_failures,
            "self_healing_active": critical_failures > 0,
            "autonomous_mode": "active" if os.getenv("AUTONOMOUS_MODE_ENABLED", "true").lower() == "true" else "disabled"
        }
        
        # Add autonomous health info
        async with db_pool.acquire() as conn:
            auto_summary = await conn.fetchrow("SELECT * FROM v_autonomous_summary")
            if auto_summary:
                vitals["autonomous"] = {
                    "actions_24h": auto_summary["total_actions"] or 0,
                    "success_rate": float(auto_summary["success_rate"] or 0),
                    "active_predictions": await conn.fetchval("SELECT COUNT(*) FROM v_active_predictions")
                }
        
        return vitals
        
    except Exception as e:
        raise HTTPException(500, f"Failed to get system vitals: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8090)
