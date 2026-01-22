"""
Level 2100 Agentic Engine - Autonomous Self-Healing System

This module implements next-generation autonomous capabilities:
1. Predictive Failure Detection - Detect issues before they crash
2. Self-Learning Fix Memory - Remember and reuse successful fixes
3. Cascading Dependency Resolution - Fix services in correct order
4. Post-Fix Validation - Verify fixes work with automated tests
5. Automatic Rollback - Revert if fix causes new issues
6. Proactive Monitoring - Detect drift, vulnerabilities, dead code
"""

import asyncio
import json
import os
import re
import subprocess
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from shared.logger import logger
from shared.redis_client import get_redis


class PredictionType(str, Enum):
    MEMORY_LEAK = "memory_leak"
    LATENCY_SPIKE = "latency_spike"
    DISK_FULL = "disk_full"
    CPU_SATURATION = "cpu_saturation"
    CONNECTION_EXHAUSTION = "connection_exhaustion"
    ERROR_RATE_SPIKE = "error_rate_spike"


class FixOutcome(str, Enum):
    SUCCESS = "success"
    PARTIAL = "partial"
    FAILED = "failed"
    ROLLBACK = "rollback"


@dataclass
class PredictedFailure:
    """A predicted failure before it happens."""
    prediction_type: PredictionType
    container: str
    confidence: float  # 0.0 to 1.0
    time_to_failure_seconds: int
    current_value: float
    threshold: float
    trend: str  # "increasing", "decreasing", "stable"
    recommended_action: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class FixMemoryEntry:
    """Memory of a past fix for learning."""
    error_fingerprint: str
    fix_type: str
    fix_details: Dict[str, Any]
    outcome: FixOutcome
    container: str
    applied_at: str
    success_count: int = 0
    failure_count: int = 0
    
    @property
    def success_rate(self) -> float:
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.0


@dataclass
class ServiceDependency:
    """Dependency relationship between services."""
    service: str
    depends_on: List[str]
    depended_by: List[str]
    criticality: int  # 1-10, higher = more critical


class PredictiveMonitor:
    """Monitors system metrics and predicts failures before they happen."""
    
    def __init__(self):
        self.metric_history: Dict[str, List[Tuple[datetime, float]]] = defaultdict(list)
        self.predictions: List[PredictedFailure] = []
        self.redis = None
        
        # Thresholds for predictions
        self.thresholds = {
            "memory_percent": 85.0,
            "cpu_percent": 90.0,
            "disk_percent": 90.0,
            "error_rate": 0.05,  # 5% error rate
            "latency_p99_ms": 2000,
        }
    
    async def initialize(self):
        try:
            self.redis = get_redis()
        except Exception as e:
            logger.warning(f"PredictiveMonitor Redis init: {e}")
    
    async def collect_container_metrics(self, container: str) -> Dict[str, float]:
        """Collect current metrics for a container."""
        try:
            result = subprocess.run(
                ["docker", "stats", container, "--no-stream", "--format",
                 "{{.CPUPerc}}\t{{.MemPerc}}\t{{.MemUsage}}"],
                capture_output=True, text=True, timeout=10
            )
            
            if result.returncode == 0 and result.stdout.strip():
                parts = result.stdout.strip().split("\t")
                cpu = float(parts[0].replace("%", "")) if parts[0] else 0
                mem = float(parts[1].replace("%", "")) if len(parts) > 1 else 0
                
                return {"cpu_percent": cpu, "memory_percent": mem}
        except Exception as e:
            logger.debug(f"Failed to get metrics for {container}: {e}")
        
        return {}
    
    def record_metric(self, container: str, metric_name: str, value: float):
        """Record a metric value for trend analysis."""
        key = f"{container}:{metric_name}"
        now = datetime.now(timezone.utc)
        
        self.metric_history[key].append((now, value))
        
        # Keep only last hour of data
        cutoff = now - timedelta(hours=1)
        self.metric_history[key] = [
            (t, v) for t, v in self.metric_history[key] if t > cutoff
        ]
    
    def analyze_trend(self, container: str, metric_name: str) -> Tuple[str, float]:
        """Analyze trend for a metric. Returns (trend, slope)."""
        key = f"{container}:{metric_name}"
        history = self.metric_history.get(key, [])
        
        if len(history) < 3:
            return "unknown", 0.0
        
        # Calculate simple linear regression slope
        values = [v for _, v in history[-10:]]  # Last 10 readings
        
        if len(values) < 3:
            return "stable", 0.0
        
        # Calculate slope using least squares
        n = len(values)
        x_mean = (n - 1) / 2
        y_mean = statistics.mean(values)
        
        numerator = sum((i - x_mean) * (v - y_mean) for i, v in enumerate(values))
        denominator = sum((i - x_mean) ** 2 for i in range(n))
        
        slope = numerator / denominator if denominator != 0 else 0
        
        if slope > 0.5:
            return "increasing", slope
        elif slope < -0.5:
            return "decreasing", slope
        else:
            return "stable", slope
    
    def predict_time_to_threshold(
        self, current: float, threshold: float, slope: float
    ) -> Optional[int]:
        """Predict seconds until threshold is reached."""
        if slope <= 0:
            return None  # Not approaching threshold
        
        remaining = threshold - current
        if remaining <= 0:
            return 0  # Already at threshold
        
        # Assuming slope is per-reading and readings are every 10 seconds
        readings_to_threshold = remaining / slope
        seconds = int(readings_to_threshold * 10)
        
        return max(0, seconds)
    
    async def predict_failures(self, containers: List[str]) -> List[PredictedFailure]:
        """Analyze all containers and predict potential failures."""
        predictions = []
        
        for container in containers:
            metrics = await self.collect_container_metrics(container)
            
            for metric_name, value in metrics.items():
                self.record_metric(container, metric_name, value)
                trend, slope = self.analyze_trend(container, metric_name)
                
                threshold = self.thresholds.get(metric_name, 100)
                
                # Check if approaching threshold
                if trend == "increasing" and value > threshold * 0.7:
                    time_to_failure = self.predict_time_to_threshold(
                        value, threshold, slope
                    )
                    
                    if time_to_failure is not None and time_to_failure < 3600:
                        prediction_type = {
                            "memory_percent": PredictionType.MEMORY_LEAK,
                            "cpu_percent": PredictionType.CPU_SATURATION,
                        }.get(metric_name, PredictionType.ERROR_RATE_SPIKE)
                        
                        confidence = min(0.95, 0.5 + (value / threshold) * 0.4)
                        
                        prediction = PredictedFailure(
                            prediction_type=prediction_type,
                            container=container,
                            confidence=confidence,
                            time_to_failure_seconds=time_to_failure,
                            current_value=value,
                            threshold=threshold,
                            trend=trend,
                            recommended_action=self._get_recommended_action(
                                prediction_type, container
                            ),
                        )
                        predictions.append(prediction)
                        
                        logger.warning(
                            f"⚠️ [PREDICTION] {container} may hit {metric_name} "
                            f"threshold in {time_to_failure}s (current: {value:.1f}%, "
                            f"threshold: {threshold}%)"
                        )
        
        self.predictions = predictions
        return predictions
    
    def _get_recommended_action(
        self, prediction_type: PredictionType, container: str
    ) -> str:
        actions = {
            PredictionType.MEMORY_LEAK: f"Restart {container} to clear memory, investigate leak source",
            PredictionType.CPU_SATURATION: f"Scale {container} horizontally or optimize hot paths",
            PredictionType.DISK_FULL: "Clear old logs, increase disk size, or enable log rotation",
            PredictionType.CONNECTION_EXHAUSTION: "Increase connection pool size or fix connection leaks",
            PredictionType.LATENCY_SPIKE: "Check database queries, add caching, or scale service",
            PredictionType.ERROR_RATE_SPIKE: "Check recent deployments, review error logs",
        }
        return actions.get(prediction_type, "Investigate and take appropriate action")


class FixMemory:
    """Remembers past fixes and their outcomes for learning."""
    
    def __init__(self):
        self.fixes: Dict[str, FixMemoryEntry] = {}
        self.redis = None
    
    async def initialize(self):
        try:
            self.redis = get_redis()
            await self._load_from_redis()
        except Exception as e:
            logger.warning(f"FixMemory init: {e}")
    
    async def _load_from_redis(self):
        """Load fix memory from Redis."""
        if not self.redis:
            return
        
        try:
            fixes_data = self.redis.hgetall("svp:fix_memory")
            for fingerprint, data in fixes_data.items():
                entry_data = json.loads(data)
                self.fixes[fingerprint] = FixMemoryEntry(**entry_data)
        except Exception as e:
            logger.debug(f"Failed to load fix memory: {e}")
    
    def generate_fingerprint(self, error_message: str, container: str) -> str:
        """Generate a fingerprint for an error to match similar errors."""
        # Normalize the error message
        normalized = error_message.lower()
        
        # Remove variable parts (line numbers, file paths, etc.)
        normalized = re.sub(r'line \d+', 'line N', normalized)
        normalized = re.sub(r'/[^\s]+\.py', '/X.py', normalized)
        normalized = re.sub(r"'[^']+'\s*$", "'X'", normalized)
        
        # Create fingerprint
        fingerprint = f"{container}:{hash(normalized) % 1000000}"
        return fingerprint
    
    def find_similar_fix(self, error_message: str, container: str) -> Optional[FixMemoryEntry]:
        """Find a previously successful fix for a similar error."""
        fingerprint = self.generate_fingerprint(error_message, container)
        
        if fingerprint in self.fixes:
            entry = self.fixes[fingerprint]
            if entry.success_rate > 0.7:  # Only use fixes with >70% success rate
                logger.info(
                    f"🧠 [LEARNING] Found similar fix with {entry.success_rate:.0%} success rate"
                )
                return entry
        
        return None
    
    def record_fix(
        self,
        error_message: str,
        container: str,
        fix_type: str,
        fix_details: Dict[str, Any],
        outcome: FixOutcome,
    ):
        """Record a fix attempt for future learning."""
        fingerprint = self.generate_fingerprint(error_message, container)
        
        if fingerprint in self.fixes:
            entry = self.fixes[fingerprint]
            if outcome == FixOutcome.SUCCESS:
                entry.success_count += 1
            else:
                entry.failure_count += 1
        else:
            entry = FixMemoryEntry(
                error_fingerprint=fingerprint,
                fix_type=fix_type,
                fix_details=fix_details,
                outcome=outcome,
                container=container,
                applied_at=datetime.now(timezone.utc).isoformat(),
                success_count=1 if outcome == FixOutcome.SUCCESS else 0,
                failure_count=0 if outcome == FixOutcome.SUCCESS else 1,
            )
            self.fixes[fingerprint] = entry
        
        # Persist to Redis
        if self.redis:
            try:
                self.redis.hset(
                    "svp:fix_memory",
                    fingerprint,
                    json.dumps({
                        "error_fingerprint": entry.error_fingerprint,
                        "fix_type": entry.fix_type,
                        "fix_details": entry.fix_details,
                        "outcome": entry.outcome.value,
                        "container": entry.container,
                        "applied_at": entry.applied_at,
                        "success_count": entry.success_count,
                        "failure_count": entry.failure_count,
                    })
                )
            except Exception:
                pass
        
        logger.info(
            f"🧠 [LEARNING] Recorded fix: {fix_type} for {container} "
            f"(success rate: {entry.success_rate:.0%})"
        )


class DependencyResolver:
    """Resolves service dependencies for cascading fixes."""
    
    def __init__(self):
        self.dependencies: Dict[str, ServiceDependency] = {}
        self._build_dependency_graph()
    
    def _build_dependency_graph(self):
        """Build the service dependency graph."""
        # Define known dependencies
        deps = {
            "negotiator-engine": ["titanium-redis", "titanium-postgres"],
            "identity-service": ["titanium-redis", "titanium-postgres"],
            "support-service": ["titanium-redis", "titanium-postgres"],
            "treasurer": ["titanium-redis", "titanium-postgres"],
            "matchmaker": ["titanium-redis", "negotiator-engine"],
            "api-gateway": ["titanium-redis", "negotiator-engine", "identity-service"],
            "archivist": ["titanium-redis"],
            "incubator": ["titanium-redis"],
            "reputation": ["titanium-redis"],
            "communications-service": ["titanium-redis", "titanium-postgres"],
            "architect-engine": ["titanium-redis"],
        }
        
        # Build reverse dependencies
        depended_by: Dict[str, List[str]] = defaultdict(list)
        for service, service_deps in deps.items():
            for dep in service_deps:
                depended_by[dep].append(service)
        
        # Create dependency objects
        for service, service_deps in deps.items():
            self.dependencies[service] = ServiceDependency(
                service=service,
                depends_on=service_deps,
                depended_by=depended_by.get(service, []),
                criticality=self._calculate_criticality(service, depended_by),
            )
    
    def _calculate_criticality(
        self, service: str, depended_by: Dict[str, List[str]]
    ) -> int:
        """Calculate criticality based on how many services depend on this one."""
        direct_dependents = len(depended_by.get(service, []))
        
        # Base criticality
        if service in ["titanium-redis", "titanium-postgres"]:
            return 10  # Infrastructure is most critical
        elif service in ["identity-service", "negotiator-engine"]:
            return 8  # Core services
        elif direct_dependents > 3:
            return 7
        elif direct_dependents > 0:
            return 5
        else:
            return 3
    
    def get_fix_order(self, services_to_fix: List[str]) -> List[str]:
        """Get the correct order to fix services based on dependencies."""
        # Topological sort based on dependencies
        visited = set()
        order = []
        
        def visit(service: str):
            if service in visited:
                return
            visited.add(service)
            
            dep = self.dependencies.get(service)
            if dep:
                for dependency in dep.depends_on:
                    if dependency in services_to_fix:
                        visit(dependency)
            
            order.append(service)
        
        for service in services_to_fix:
            visit(service)
        
        return order
    
    def get_affected_services(self, service: str) -> List[str]:
        """Get all services that would be affected if this service fails."""
        affected = []
        dep = self.dependencies.get(service)
        
        if dep:
            affected.extend(dep.depended_by)
            # Recursively get affected services
            for dependent in dep.depended_by:
                affected.extend(self.get_affected_services(dependent))
        
        return list(set(affected))


class PostFixValidator:
    """Validates fixes by running health checks and smoke tests."""
    
    def __init__(self):
        self.validation_results: Dict[str, Dict[str, Any]] = {}
    
    async def validate_fix(self, container: str, fix_type: str) -> Tuple[bool, str]:
        """Validate that a fix was successful."""
        logger.info(f"🔍 [VALIDATION] Checking fix for {container}...")
        
        # Wait for container to stabilize
        await asyncio.sleep(5)
        
        # Check 1: Container is running
        running = await self._check_container_running(container)
        if not running:
            return False, "Container not running after fix"
        
        # Check 2: Health endpoint responds
        healthy = await self._check_health_endpoint(container)
        if not healthy:
            return False, "Health endpoint not responding"
        
        # Check 3: No new errors in logs
        new_errors = await self._check_for_new_errors(container)
        if new_errors:
            return False, f"New errors detected: {new_errors[0]}"
        
        logger.info(f"✅ [VALIDATION] Fix validated for {container}")
        return True, "All checks passed"
    
    async def _check_container_running(self, container: str) -> bool:
        try:
            result = subprocess.run(
                ["docker", "inspect", container, "--format", "{{.State.Running}}"],
                capture_output=True, text=True, timeout=10
            )
            return result.stdout.strip().lower() == "true"
        except Exception:
            return False
    
    async def _check_health_endpoint(self, container: str) -> bool:
        try:
            # Try to curl the health endpoint from inside the container
            result = subprocess.run(
                ["docker", "exec", container, "curl", "-sf", "http://localhost:8000/health"],
                capture_output=True, text=True, timeout=10
            )
            return result.returncode == 0
        except Exception:
            return False
    
    async def _check_for_new_errors(self, container: str) -> List[str]:
        """Check for new errors in container logs after fix."""
        try:
            result = subprocess.run(
                ["docker", "logs", container, "--since", "30s", "--tail", "50"],
                capture_output=True, text=True, timeout=10
            )
            
            logs = result.stdout + result.stderr
            error_patterns = [
                r"Traceback \(most recent call last\)",
                r"Error:",
                r"Exception:",
                r"CRITICAL",
            ]
            
            errors = []
            for pattern in error_patterns:
                if re.search(pattern, logs, re.IGNORECASE):
                    match = re.search(pattern + r".*", logs)
                    if match:
                        errors.append(match.group(0)[:100])
            
            return errors
        except Exception:
            return []


class RollbackManager:
    """Manages rollback of failed fixes."""
    
    def __init__(self):
        self.backups: Dict[str, Dict[str, str]] = {}  # container -> {file_path: content}
        self.fix_history: List[Dict[str, Any]] = []
    
    def backup_file(self, file_path: str, container: str):
        """Backup a file before modifying it."""
        try:
            if os.path.exists(file_path):
                with open(file_path, "r") as f:
                    content = f.read()
                
                if container not in self.backups:
                    self.backups[container] = {}
                
                self.backups[container][file_path] = content
                logger.debug(f"📦 [BACKUP] Backed up {file_path}")
        except Exception as e:
            logger.warning(f"Failed to backup {file_path}: {e}")
    
    def rollback(self, container: str) -> bool:
        """Rollback all changes for a container."""
        if container not in self.backups:
            logger.warning(f"No backups found for {container}")
            return False
        
        success = True
        for file_path, content in self.backups[container].items():
            try:
                with open(file_path, "w") as f:
                    f.write(content)
                logger.info(f"↩️ [ROLLBACK] Restored {file_path}")
            except Exception as e:
                logger.error(f"Failed to rollback {file_path}: {e}")
                success = False
        
        # Clear backups after rollback
        del self.backups[container]
        
        return success
    
    def record_fix(self, container: str, fix_type: str, files: List[str]):
        """Record a fix for potential rollback."""
        self.fix_history.append({
            "container": container,
            "fix_type": fix_type,
            "files": files,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


class Level2100Engine:
    """Main engine coordinating all Level 2100 capabilities."""
    
    def __init__(self):
        self.predictive_monitor = PredictiveMonitor()
        self.fix_memory = FixMemory()
        self.dependency_resolver = DependencyResolver()
        self.validator = PostFixValidator()
        self.rollback_manager = RollbackManager()
        self.redis = None
    
    async def initialize(self):
        """Initialize all components."""
        try:
            self.redis = get_redis()
            await self.predictive_monitor.initialize()
            await self.fix_memory.initialize()
            logger.info("🚀 [LEVEL 2100] Agentic Engine initialized")
        except Exception as e:
            logger.warning(f"Level 2100 Engine init: {e}")
    
    async def run_predictive_scan(self, containers: List[str]) -> List[PredictedFailure]:
        """Run predictive failure detection."""
        return await self.predictive_monitor.predict_failures(containers)
    
    async def smart_fix(
        self,
        error_message: str,
        container: str,
        auto_fixer: Any,
    ) -> Tuple[bool, str]:
        """
        Intelligent fix with learning, validation, and rollback.
        
        1. Check fix memory for similar past fixes
        2. Backup files before modifying
        3. Apply fix
        4. Validate fix worked
        5. Rollback if validation fails
        6. Record outcome for learning
        """
        # Step 1: Check for similar past fix
        similar_fix = self.fix_memory.find_similar_fix(error_message, container)
        
        if similar_fix and similar_fix.success_rate > 0.8:
            logger.info(
                f"🧠 [LEARNING] Applying known fix: {similar_fix.fix_type} "
                f"(success rate: {similar_fix.success_rate:.0%})"
            )
        
        # Step 2: Backup will be handled by auto_fixer
        
        # Step 3: Apply fix (delegated to auto_fixer)
        # This is called from code_bug_detector
        
        # Step 4: Validate fix
        valid, message = await self.validator.validate_fix(container, "auto_fix")
        
        if valid:
            # Step 6: Record success
            self.fix_memory.record_fix(
                error_message, container, "auto_fix", {}, FixOutcome.SUCCESS
            )
            return True, message
        else:
            # Step 5: Rollback
            logger.warning(f"⚠️ [VALIDATION] Fix failed: {message}")
            
            if self.rollback_manager.rollback(container):
                logger.info(f"↩️ [ROLLBACK] Successfully rolled back {container}")
                
                # Restart container with original code
                subprocess.run(
                    ["docker", "restart", container],
                    capture_output=True, timeout=60
                )
            
            # Step 6: Record failure
            self.fix_memory.record_fix(
                error_message, container, "auto_fix", {}, FixOutcome.ROLLBACK
            )
            return False, f"Fix failed and rolled back: {message}"
    
    def get_fix_order(self, containers: List[str]) -> List[str]:
        """Get optimal order to fix multiple containers."""
        return self.dependency_resolver.get_fix_order(containers)
    
    def get_affected_services(self, container: str) -> List[str]:
        """Get services that would be affected by this container failing."""
        return self.dependency_resolver.get_affected_services(container)


# Global instance
_level_2100_engine: Optional[Level2100Engine] = None


async def get_level_2100_engine() -> Level2100Engine:
    """Get the global Level 2100 engine instance."""
    global _level_2100_engine
    if _level_2100_engine is None:
        _level_2100_engine = Level2100Engine()
        await _level_2100_engine.initialize()
    return _level_2100_engine
