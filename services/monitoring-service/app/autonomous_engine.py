"""
Autonomous Monitoring Intelligence Engine
100% Autonomous | 100% Agentic | Zero-Touch Operations

Features:
- ML-based anomaly detection (Isolation Forest)
- Predictive alerting (forecasts issues before they happen)
- Autonomous remediation (self-healing)
- Root cause correlation across services
- Pattern learning from historical incidents
- Natural language incident summaries
"""
import asyncio
import asyncpg
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import json
import os
import httpx


class AnomalyDetector:
    """ML-based anomaly detection for metrics"""
    
    def __init__(self):
        self.models = {}  # service -> model
        self.scalers = {}  # service -> scaler
        self.contamination = 0.05  # 5% expected anomalies
    
    def train_model(self, service: str, data: np.ndarray):
        """Train Isolation Forest model for a service"""
        if len(data) < 50:
            return False
        
        scaler = StandardScaler()
        scaled_data = scaler.fit_transform(data)
        
        model = IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=100
        )
        model.fit(scaled_data)
        
        self.models[service] = model
        self.scalers[service] = scaler
        return True
    
    def detect_anomaly(self, service: str, features: np.ndarray) -> Tuple[bool, float]:
        """Detect if current metrics are anomalous"""
        if service not in self.models:
            return False, 0.0
        
        scaler = self.scalers[service]
        model = self.models[service]
        
        scaled_features = scaler.transform(features.reshape(1, -1))
        prediction = model.predict(scaled_features)[0]
        score = model.score_samples(scaled_features)[0]
        
        is_anomaly = prediction == -1
        confidence = abs(score)
        
        return is_anomaly, confidence


class PredictiveAnalyzer:
    """Predict future issues before they happen"""
    
    def __init__(self):
        self.history_window = 60  # minutes
    
    async def predict_capacity_exhaustion(
        self,
        db: asyncpg.Pool,
        service: str,
        metric_name: str
    ) -> Optional[Dict[str, Any]]:
        """Predict when a metric will exceed threshold"""
        
        # Get last 60 minutes of data
        rows = await db.fetch("""
            SELECT 
                EXTRACT(EPOCH FROM timestamp) as time,
                value
            FROM metrics
            WHERE service = $1 
              AND metric_name = $2
              AND timestamp > NOW() - INTERVAL '60 minutes'
            ORDER BY timestamp ASC
        """, service, metric_name)
        
        if len(rows) < 10:
            return None
        
        times = np.array([row['time'] for row in rows])
        values = np.array([row['value'] for row in rows])
        
        # Simple linear regression
        coefficients = np.polyfit(times, values, 1)
        slope = coefficients[0]
        intercept = coefficients[1]
        
        # Predict when metric will hit 90% (for percentage metrics)
        if metric_name.endswith('_percent'):
            threshold = 90.0
            current_value = values[-1]
            
            if slope > 0 and current_value < threshold:
                time_to_threshold = (threshold - current_value) / (slope * 60)  # minutes
                
                if time_to_threshold < 60:  # Alert if < 1 hour
                    return {
                        "service": service,
                        "metric": metric_name,
                        "current_value": float(current_value),
                        "threshold": threshold,
                        "minutes_until_critical": int(time_to_threshold),
                        "trend": "increasing",
                        "action_required": True
                    }
        
        return None
    
    async def forecast_load_spike(
        self,
        db: asyncpg.Pool,
        service: str
    ) -> Optional[Dict[str, Any]]:
        """Predict load spikes based on historical patterns"""
        
        # Get same hour data from last 7 days
        current_hour = datetime.utcnow().hour
        
        rows = await db.fetch("""
            SELECT 
                DATE_TRUNC('hour', timestamp) as hour,
                AVG(value) as avg_requests
            FROM metrics
            WHERE service = $1 
              AND metric_name = 'http_requests_total'
              AND EXTRACT(HOUR FROM timestamp) = $2
              AND timestamp > NOW() - INTERVAL '7 days'
            GROUP BY hour
            ORDER BY hour DESC
        """, service, current_hour)
        
        if len(rows) < 3:
            return None
        
        values = np.array([row['avg_requests'] for row in rows])
        avg = np.mean(values)
        std = np.std(values)
        
        # If historical average is much higher than current
        current_load = values[0] if len(values) > 0 else 0
        expected_spike = avg - current_load
        
        if expected_spike > (2 * std) and expected_spike > 100:
            return {
                "service": service,
                "expected_spike_requests": int(expected_spike),
                "confidence": min(100, int((expected_spike / avg) * 100)),
                "minutes_ahead": 30,
                "recommendation": "pre_scale"
            }
        
        return None


class AutonomousRemediator:
    """Self-healing automation engine"""
    
    def __init__(self):
        self.remediation_history = defaultdict(list)
        self.max_retries = 3
        self.cooldown_minutes = 15
    
    async def execute_remediation(
        self,
        service: str,
        issue_type: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute autonomous remediation action"""
        
        # Check cooldown
        if not self._check_cooldown(service, issue_type):
            return {
                "success": False,
                "reason": "cooldown_active",
                "message": f"Remediation for {issue_type} recently executed"
            }
        
        # Select remediation strategy
        action = self._select_action(issue_type, context)
        
        if not action:
            return {
                "success": False,
                "reason": "no_action_available"
            }
        
        # Execute action
        result = await self._execute_action(service, action, context)
        
        # Record history
        self.remediation_history[f"{service}:{issue_type}"].append({
            "timestamp": datetime.utcnow(),
            "action": action,
            "result": result
        })
        
        return result
    
    def _check_cooldown(self, service: str, issue_type: str) -> bool:
        """Check if enough time has passed since last remediation"""
        key = f"{service}:{issue_type}"
        history = self.remediation_history.get(key, [])
        
        if not history:
            return True
        
        last_attempt = history[-1]["timestamp"]
        elapsed = (datetime.utcnow() - last_attempt).total_seconds() / 60
        
        return elapsed > self.cooldown_minutes
    
    def _select_action(self, issue_type: str, context: Dict[str, Any]) -> Optional[str]:
        """Select best remediation action for issue type"""
        
        actions = {
            "high_cpu": "restart_service",
            "high_memory": "clear_cache",
            "service_down": "restart_service",
            "database_connections_exhausted": "kill_idle_connections",
            "high_error_rate": "rollback_deployment",
            "capacity_warning": "scale_up",
            "disk_full": "cleanup_old_data"
        }
        
        return actions.get(issue_type)
    
    async def _execute_action(
        self,
        service: str,
        action: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute the remediation action"""
        
        actions = {
            "restart_service": self._restart_service,
            "clear_cache": self._clear_cache,
            "kill_idle_connections": self._kill_idle_connections,
            "scale_up": self._scale_up,
            "cleanup_old_data": self._cleanup_old_data
        }
        
        handler = actions.get(action)
        if not handler:
            return {"success": False, "reason": "unknown_action"}
        
        try:
            return await handler(service, context)
        except Exception as e:
            return {
                "success": False,
                "reason": "execution_failed",
                "error": str(e)
            }
    
    async def _restart_service(self, service: str, context: Dict) -> Dict:
        """Restart a service via Docker API"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Graceful restart via docker-compose
                restart_url = os.getenv(
                    "DOCKER_COMPOSE_API",
                    "http://localhost:8080/services/restart"
                )
                response = await client.post(restart_url, json={
                    "service": service,
                    "graceful": True
                })
                
                return {
                    "success": response.status_code == 200,
                    "action": "restart_service",
                    "service": service,
                    "message": "Service restarted successfully"
                }
        except Exception as e:
            return {
                "success": False,
                "action": "restart_service",
                "error": str(e)
            }
    
    async def _clear_cache(self, service: str, context: Dict) -> Dict:
        """Clear Redis cache for service"""
        try:
            import aioredis
            redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
            redis = await aioredis.from_url(redis_url)
            
            # Clear service-specific cache keys
            pattern = f"{service}:*"
            cursor = 0
            deleted = 0
            
            while True:
                cursor, keys = await redis.scan(cursor, match=pattern, count=100)
                if keys:
                    deleted += await redis.delete(*keys)
                if cursor == 0:
                    break
            
            await redis.close()
            
            return {
                "success": True,
                "action": "clear_cache",
                "service": service,
                "keys_deleted": deleted
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _kill_idle_connections(self, service: str, context: Dict) -> Dict:
        """Kill idle database connections"""
        try:
            db_url = context.get("database_url")
            if not db_url:
                return {"success": False, "reason": "no_database_url"}
            
            conn = await asyncpg.connect(db_url)
            result = await conn.execute("""
                SELECT pg_terminate_backend(pid)
                FROM pg_stat_activity
                WHERE state = 'idle'
                  AND state_change < NOW() - INTERVAL '10 minutes'
                  AND pid != pg_backend_pid()
            """)
            await conn.close()
            
            return {
                "success": True,
                "action": "kill_idle_connections",
                "connections_killed": result
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _scale_up(self, service: str, context: Dict) -> Dict:
        """Scale up service replicas"""
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                scale_url = os.getenv(
                    "DOCKER_COMPOSE_API",
                    "http://localhost:8080/services/scale"
                )
                response = await client.post(scale_url, json={
                    "service": service,
                    "replicas": context.get("target_replicas", 2)
                })
                
                return {
                    "success": response.status_code == 200,
                    "action": "scale_up",
                    "service": service
                }
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _cleanup_old_data(self, service: str, context: Dict) -> Dict:
        """Cleanup old data to free disk space"""
        try:
            db_url = context.get("database_url")
            if not db_url:
                return {"success": False, "reason": "no_database_url"}
            
            conn = await asyncpg.connect(db_url)
            
            # Clean metrics older than 30 days
            deleted = await conn.execute("""
                DELETE FROM metrics 
                WHERE timestamp < NOW() - INTERVAL '30 days'
            """)
            
            # Clean logs older than 7 days
            await conn.execute("""
                DELETE FROM application_logs 
                WHERE timestamp < NOW() - INTERVAL '7 days'
            """)
            
            await conn.close()
            
            return {
                "success": True,
                "action": "cleanup_old_data",
                "records_deleted": deleted
            }
        except Exception as e:
            return {"success": False, "error": str(e)}


class RootCauseAnalyzer:
    """Correlate errors and incidents across services to find root causes"""
    
    async def analyze_incident(
        self,
        db: asyncpg.Pool,
        primary_error: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Find correlated errors and determine root cause"""
        
        service = primary_error["service"]
        timestamp = primary_error.get("timestamp", datetime.utcnow())
        
        # Look for errors in the 5 minutes before this error
        time_window = 5  # minutes
        
        # Get all errors in time window
        correlated_errors = await db.fetch("""
            SELECT service, error_type, message, COUNT(*) as occurrences
            FROM errors
            WHERE last_seen BETWEEN $1 AND $2
              AND service != $3
            GROUP BY service, error_type, message
            ORDER BY occurrences DESC
            LIMIT 10
        """, timestamp - timedelta(minutes=time_window), timestamp, service)
        
        # Get service health at time of error
        service_health = await db.fetch("""
            SELECT service, health, response_time_ms
            FROM service_health
            WHERE checked_at BETWEEN $1 AND $2
              AND health != 'healthy'
        """, timestamp - timedelta(minutes=time_window), timestamp)
        
        # Analyze patterns
        root_cause = self._determine_root_cause(
            primary_error,
            correlated_errors,
            service_health
        )
        
        return {
            "primary_error": primary_error,
            "correlated_errors": [dict(row) for row in correlated_errors],
            "unhealthy_services": [dict(row) for row in service_health],
            "root_cause": root_cause,
            "confidence": root_cause.get("confidence", 0)
        }
    
    def _determine_root_cause(
        self,
        primary: Dict,
        correlated: List,
        health: List
    ) -> Dict[str, Any]:
        """Use heuristics to determine most likely root cause"""
        
        # Database errors often cascade
        if any("Database" in row["error_type"] for row in correlated):
            return {
                "cause": "database_failure",
                "description": "Database connectivity or performance issue",
                "confidence": 85,
                "affected_services": [row["service"] for row in correlated]
            }
        
        # Service down cascades
        if any(row["health"] == "down" for row in health):
            down_service = next(row["service"] for row in health if row["health"] == "down")
            return {
                "cause": "service_dependency_failure",
                "description": f"Service {down_service} is down, causing cascade failures",
                "confidence": 90,
                "primary_failure": down_service
            }
        
        # High response time indicates performance issue
        if any(row.get("response_time_ms", 0) > 5000 for row in health):
            slow_service = next(row["service"] for row in health if row.get("response_time_ms", 0) > 5000)
            return {
                "cause": "performance_degradation",
                "description": f"Service {slow_service} experiencing high latency",
                "confidence": 75,
                "slow_service": slow_service
            }
        
        # Default: isolated error
        return {
            "cause": "isolated_error",
            "description": "Error appears to be isolated to this service",
            "confidence": 60
        }


class IncidentSummarizer:
    """Generate natural language summaries of incidents"""
    
    def generate_summary(self, incident_data: Dict[str, Any]) -> str:
        """Create human-readable incident summary"""
        
        root_cause = incident_data.get("root_cause", {})
        primary = incident_data.get("primary_error", {})
        correlated = incident_data.get("correlated_errors", [])
        
        cause_type = root_cause.get("cause", "unknown")
        confidence = root_cause.get("confidence", 0)
        
        # Generate summary based on cause type
        templates = {
            "database_failure": (
                f"🔴 Database connectivity issue detected affecting {primary.get('service')} "
                f"and {len(correlated)} other services. "
                f"Recommendation: Check database connection pool and query performance."
            ),
            "service_dependency_failure": (
                f"🔴 Cascade failure detected. {root_cause.get('primary_failure')} is down, "
                f"causing failures in {primary.get('service')}. "
                f"Autonomous remediation: Attempting service restart."
            ),
            "performance_degradation": (
                f"⚠️ Performance degradation in {root_cause.get('slow_service')} "
                f"(response time > 5s) is causing timeout errors in {primary.get('service')}. "
                f"Recommendation: Scale up or investigate slow queries."
            ),
            "isolated_error": (
                f"ℹ️ Isolated error in {primary.get('service')}: {primary.get('error_type')}. "
                f"No cascade detected. Monitoring for recurrence."
            )
        }
        
        summary = templates.get(cause_type, "Incident detected. Analyzing...")
        summary += f"\n\nConfidence: {confidence}%"
        
        return summary


class AutonomousMonitoringEngine:
    """Main orchestrator for autonomous monitoring intelligence"""
    
    def __init__(self, db_pool: asyncpg.Pool):
        self.db = db_pool
        self.anomaly_detector = AnomalyDetector()
        self.predictor = PredictiveAnalyzer()
        self.remediator = AutonomousRemediator()
        self.rca_analyzer = RootCauseAnalyzer()
        self.summarizer = IncidentSummarizer()
        self.running = False
    
    async def start(self):
        """Start autonomous monitoring loops"""
        self.running = True
        
        # Start parallel monitoring tasks
        await asyncio.gather(
            self._anomaly_detection_loop(),
            self._predictive_analysis_loop(),
            self._pattern_learning_loop(),
            return_exceptions=True
        )
    
    async def stop(self):
        """Stop autonomous monitoring"""
        self.running = False
    
    async def _anomaly_detection_loop(self):
        """Continuously detect anomalies in metrics"""
        while self.running:
            try:
                services = ["negotiator-engine", "identity-service", "fleet-service",
                           "compliance-service", "communications-service", "support-service"]
                
                for service in services:
                    # Get recent metrics
                    rows = await self.db.fetch("""
                        SELECT 
                            AVG(CASE WHEN metric_name = 'cpu_percent' THEN value END) as cpu,
                            AVG(CASE WHEN metric_name = 'memory_percent' THEN value END) as memory,
                            AVG(CASE WHEN metric_name = 'http_request_duration_ms' THEN value END) as latency,
                            COUNT(CASE WHEN metric_name = 'http_errors_total' THEN 1 END) as errors
                        FROM metrics
                        WHERE service = $1
                          AND timestamp > NOW() - INTERVAL '5 minutes'
                    """, service)
                    
                    if not rows or not rows[0]['cpu']:
                        continue
                    
                    features = np.array([
                        rows[0]['cpu'] or 0,
                        rows[0]['memory'] or 0,
                        rows[0]['latency'] or 0,
                        rows[0]['errors'] or 0
                    ])
                    
                    # Train model if needed (use historical data)
                    if service not in self.anomaly_detector.models:
                        training_data = await self._get_training_data(service)
                        if training_data is not None:
                            self.anomaly_detector.train_model(service, training_data)
                    
                    # Detect anomaly
                    is_anomaly, confidence = self.anomaly_detector.detect_anomaly(service, features)
                    
                    if is_anomaly and confidence > 0.5:
                        await self._handle_anomaly(service, features, confidence)
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                print(f"Anomaly detection loop error: {e}")
                await asyncio.sleep(60)
    
    async def _predictive_analysis_loop(self):
        """Predict and prevent future issues"""
        while self.running:
            try:
                services = ["negotiator-engine", "identity-service", "fleet-service"]
                
                for service in services:
                    # Predict capacity exhaustion
                    for metric in ["cpu_percent", "memory_percent", "disk_percent"]:
                        prediction = await self.predictor.predict_capacity_exhaustion(
                            self.db, service, metric
                        )
                        
                        if prediction and prediction.get("action_required"):
                            await self._handle_predictive_alert(prediction)
                    
                    # Forecast load spikes
                    spike_forecast = await self.predictor.forecast_load_spike(self.db, service)
                    if spike_forecast:
                        await self._handle_load_forecast(spike_forecast)
                
                await asyncio.sleep(300)  # Check every 5 minutes
                
            except Exception as e:
                print(f"Predictive analysis loop error: {e}")
                await asyncio.sleep(300)
    
    async def _pattern_learning_loop(self):
        """Learn from historical incidents to improve future response"""
        while self.running:
            try:
                # Analyze resolved incidents for patterns
                incidents = await self.db.fetch("""
                    SELECT id, service, error_type, message, context
                    FROM errors
                    WHERE status = 'resolved'
                      AND resolved_at > NOW() - INTERVAL '7 days'
                    LIMIT 100
                """)
                
                # Build pattern database (simple frequency analysis)
                patterns = defaultdict(int)
                for incident in incidents:
                    key = f"{incident['service']}:{incident['error_type']}"
                    patterns[key] += 1
                
                # Store learned patterns
                for pattern, frequency in patterns.items():
                    if frequency > 5:  # Recurring pattern
                        await self._store_learned_pattern(pattern, frequency)
                
                await asyncio.sleep(3600)  # Learn every hour
                
            except Exception as e:
                print(f"Pattern learning loop error: {e}")
                await asyncio.sleep(3600)
    
    async def _get_training_data(self, service: str) -> Optional[np.ndarray]:
        """Get historical metrics for model training"""
        rows = await self.db.fetch("""
            SELECT 
                AVG(CASE WHEN metric_name = 'cpu_percent' THEN value END) as cpu,
                AVG(CASE WHEN metric_name = 'memory_percent' THEN value END) as memory,
                AVG(CASE WHEN metric_name = 'http_request_duration_ms' THEN value END) as latency,
                COUNT(CASE WHEN metric_name = 'http_errors_total' THEN 1 END) as errors
            FROM metrics
            WHERE service = $1
              AND timestamp > NOW() - INTERVAL '7 days'
            GROUP BY DATE_TRUNC('hour', timestamp)
        """, service)
        
        if len(rows) < 50:
            return None
        
        data = np.array([
            [row['cpu'] or 0, row['memory'] or 0, row['latency'] or 0, row['errors'] or 0]
            for row in rows
        ])
        
        return data
    
    async def _handle_anomaly(self, service: str, features: np.ndarray, confidence: float):
        """Handle detected anomaly"""
        
        # Determine issue type
        cpu, memory, latency, errors = features
        
        if cpu > 80:
            issue_type = "high_cpu"
        elif memory > 80:
            issue_type = "high_memory"
        elif errors > 10:
            issue_type = "high_error_rate"
        elif latency > 1000:
            issue_type = "high_latency"
        else:
            issue_type = "anomaly_detected"
        
        # Execute autonomous remediation
        result = await self.remediator.execute_remediation(
            service, issue_type, {"features": features.tolist()}
        )
        
        # Log incident
        await self.db.execute("""
            INSERT INTO autonomous_actions (
                service, issue_type, confidence, action_taken, result, timestamp
            ) VALUES ($1, $2, $3, $4, $5, $6)
        """, service, issue_type, confidence, 
            result.get("action"), json.dumps(result), datetime.utcnow())
        
        # Send notification if remediation failed
        if not result.get("success"):
            await self._send_critical_alert(service, issue_type, result)
    
    async def _handle_predictive_alert(self, prediction: Dict):
        """Handle predictive capacity warning"""
        
        service = prediction["service"]
        minutes_left = prediction["minutes_until_critical"]
        
        # Proactive remediation
        if minutes_left < 30:
            await self.remediator.execute_remediation(
                service, "capacity_warning", prediction
            )
        
        # Log prediction
        await self.db.execute("""
            INSERT INTO predictive_alerts (
                service, metric, current_value, threshold,
                minutes_until_critical, timestamp
            ) VALUES ($1, $2, $3, $4, $5, $6)
        """, service, prediction["metric"], prediction["current_value"],
            prediction["threshold"], minutes_left, datetime.utcnow())
    
    async def _handle_load_forecast(self, forecast: Dict):
        """Handle predicted load spike"""
        
        service = forecast["service"]
        expected_spike = forecast["expected_spike_requests"]
        
        if forecast.get("recommendation") == "pre_scale":
            # Pre-emptively scale up
            await self.remediator.execute_remediation(
                service, "capacity_warning", {"target_replicas": 2}
            )
    
    async def _store_learned_pattern(self, pattern: str, frequency: int):
        """Store learned incident pattern"""
        await self.db.execute("""
            INSERT INTO learned_patterns (pattern, frequency, last_updated)
            VALUES ($1, $2, $3)
            ON CONFLICT (pattern) DO UPDATE
            SET frequency = $2, last_updated = $3
        """, pattern, frequency, datetime.utcnow())
    
    async def _send_critical_alert(self, service: str, issue: str, context: Dict):
        """Send FCM alert for critical issues that couldn't be auto-remediated"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                fcm_url = os.getenv(
                    "FCM_NOTIFICATION_URL",
                    "http://communications-service:8010/notification/push"
                )
                
                admin_tokens = os.getenv("ADMIN_FCM_TOKENS", "").split(",")
                
                for token in admin_tokens:
                    if token:
                        await client.post(fcm_url, json={
                            "user_id": "admin",
                            "title": f"🤖 Autonomous Action Failed: {service}",
                            "message": f"{issue} - Manual intervention required",
                            "data": context
                        })
        except Exception as e:
            print(f"Failed to send alert: {e}")
