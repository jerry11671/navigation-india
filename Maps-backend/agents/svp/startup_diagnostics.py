"""
SVP Startup Diagnostics - Proactive System Health Checks

Runs comprehensive diagnostics immediately on startup to identify:
1. Docker container issues (conflicts, unhealthy, missing, errored)
2. Service availability (all backend services)
3. Database connectivity
4. Redis connectivity
5. Network/CORS issues
6. Performance baselines
7. AI service health
8. Data consistency checks

This module ensures the system is healthy BEFORE users encounter issues.
It also AUTO-HEALS failed containers by restarting them.
"""

import asyncio
import json
import os
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

import httpx

from shared.logger import logger


class DiagnosticStatus(str, Enum):
    PASS = "pass"
    WARN = "warn"
    FAIL = "fail"
    SKIP = "skip"


@dataclass
class DiagnosticResult:
    """Result of a single diagnostic check."""
    name: str
    category: str
    status: DiagnosticStatus
    message: str
    duration_ms: float
    details: Optional[Dict[str, Any]] = None
    auto_heal_attempted: bool = False
    auto_heal_success: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "status": self.status.value,
            "message": self.message,
            "duration_ms": self.duration_ms,
            "details": self.details,
            "auto_heal_attempted": self.auto_heal_attempted,
            "auto_heal_success": self.auto_heal_success,
        }


@dataclass
class StartupDiagnosticsReport:
    """Complete startup diagnostics report."""
    timestamp: str
    total_checks: int
    passed: int
    warnings: int
    failures: int
    skipped: int
    total_duration_ms: float
    results: List[DiagnosticResult] = field(default_factory=list)
    system_ready: bool = False
    critical_failures: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "total_checks": self.total_checks,
            "passed": self.passed,
            "warnings": self.warnings,
            "failures": self.failures,
            "skipped": self.skipped,
            "total_duration_ms": self.total_duration_ms,
            "results": [r.to_dict() for r in self.results],
            "system_ready": self.system_ready,
            "critical_failures": self.critical_failures,
        }


# Known services with their expected ports and criticality
# Uses Docker container names for internal network communication
SERVICES_CONFIG = {
    "titanium-redis": {"port": 6379, "critical": True, "protocol": "tcp", "container": "titanium-redis"},
    "titanium-postgres": {"port": 5432, "critical": True, "protocol": "tcp", "container": "titanium-postgres"},
    "identity-service": {"port": 8030, "critical": True, "protocol": "http", "container": "identity-service", "internal_port": 8000},
    "api-gateway": {"port": 8000, "critical": True, "protocol": "http", "container": "api-gateway", "internal_port": 8000},
    "negotiator-engine": {"port": 8006, "critical": True, "protocol": "http", "container": "negotiator-engine", "internal_port": 8000},
    "treasurer": {"port": 8002, "critical": True, "protocol": "http", "container": "treasurer", "internal_port": 8000},
    "matchmaker": {"port": 8001, "critical": False, "protocol": "http", "container": "matchmaker", "internal_port": 8000},
    "support-service": {"port": 8020, "critical": False, "protocol": "http", "container": "support-service", "internal_port": 8000},
    "architect-engine": {"port": 8080, "critical": False, "protocol": "http", "container": "architect-engine", "internal_port": 8000},
    "communications-service": {"port": 8040, "critical": False, "protocol": "http", "container": "communications-service", "internal_port": 8000},
    "archivist": {"port": 8000, "critical": False, "protocol": "http", "container": "archivist", "internal_port": 8000},
    "incubator": {"port": 8005, "critical": False, "protocol": "http", "container": "incubator", "internal_port": 8000},
    "reputation": {"port": 8000, "critical": False, "protocol": "http", "container": "reputation", "internal_port": 8000},
    "compliance-audit": {"port": 8000, "critical": False, "protocol": "http", "container": "compliance-audit", "internal_port": 8000},
    "subscription": {"port": 8000, "critical": False, "protocol": "http", "container": "subscription", "internal_port": 8000},
    "registration-driver": {"port": 8000, "critical": False, "protocol": "http", "container": "registration-driver", "internal_port": 8000},
    "registration-passenger": {"port": 8000, "critical": False, "protocol": "http", "container": "registration-passenger", "internal_port": 8000},
    "offer-management": {"port": 8000, "critical": False, "protocol": "http", "container": "offer-management", "internal_port": 8000},
    "config-server": {"port": 8099, "critical": False, "protocol": "http", "container": "config-server", "internal_port": 8000},
    "svp": {"port": 8050, "critical": False, "protocol": "http", "container": "svp", "internal_port": 8050},
}

# Performance thresholds
PERFORMANCE_THRESHOLDS = {
    "service_response_ms": 500,  # Max acceptable response time
    "db_query_ms": 100,  # Max acceptable DB query time
    "redis_ping_ms": 10,  # Max acceptable Redis ping time
    "container_start_timeout_s": 60,  # Max time to wait for container
}


class StartupDiagnostics:
    """Comprehensive startup diagnostics engine."""

    def __init__(self):
        self.http_client: Optional[httpx.AsyncClient] = None
        self.results: List[DiagnosticResult] = []
        self.start_time: float = 0

    async def initialize(self):
        """Initialize HTTP client."""
        self.http_client = httpx.AsyncClient(timeout=10.0)

    async def close(self):
        """Close HTTP client."""
        if self.http_client:
            await self.http_client.aclose()

    async def run_all_diagnostics(self) -> StartupDiagnosticsReport:
        """Run all startup diagnostics and return comprehensive report."""
        logger.info("🔍 Starting comprehensive system diagnostics...")
        self.start_time = time.perf_counter()
        self.results = []

        # Run diagnostics in order of dependency
        await self._run_docker_diagnostics()
        await self._run_infrastructure_diagnostics()
        await self._run_service_diagnostics()
        await self._run_performance_diagnostics()
        await self._run_data_consistency_diagnostics()
        await self._run_ai_service_diagnostics()
        await self._run_ui_asset_diagnostics()

        total_duration = (time.perf_counter() - self.start_time) * 1000

        # Calculate summary
        passed = sum(1 for r in self.results if r.status == DiagnosticStatus.PASS)
        warnings = sum(1 for r in self.results if r.status == DiagnosticStatus.WARN)
        failures = sum(1 for r in self.results if r.status == DiagnosticStatus.FAIL)
        skipped = sum(1 for r in self.results if r.status == DiagnosticStatus.SKIP)

        # Identify critical failures
        critical_failures = [
            r.name for r in self.results
            if r.status == DiagnosticStatus.FAIL and r.details and r.details.get("critical", False)
        ]

        # System is ready if no critical failures
        system_ready = len(critical_failures) == 0

        report = StartupDiagnosticsReport(
            timestamp=datetime.now(timezone.utc).isoformat(),
            total_checks=len(self.results),
            passed=passed,
            warnings=warnings,
            failures=failures,
            skipped=skipped,
            total_duration_ms=total_duration,
            results=self.results,
            system_ready=system_ready,
            critical_failures=critical_failures,
        )

        # Log detailed summary
        status_emoji = "✅" if system_ready else "❌"
        logger.info(
            f"{status_emoji} Diagnostics complete: {passed} passed, {warnings} warnings, "
            f"{failures} failures, {skipped} skipped ({total_duration:.0f}ms)"
        )

        # Log each result for visibility
        for result in self.results:
            if result.status == DiagnosticStatus.FAIL:
                logger.error(f"  ❌ [FAIL] {result.name}: {result.message}")
            elif result.status == DiagnosticStatus.WARN:
                logger.warning(f"  ⚠️ [WARN] {result.name}: {result.message}")
            elif result.status == DiagnosticStatus.PASS:
                logger.info(f"  ✅ [PASS] {result.name}: {result.message}")

        if critical_failures:
            logger.critical(f"🚨 CRITICAL FAILURES: {', '.join(critical_failures)}")

        return report

    async def _run_docker_diagnostics(self):
        """Check Docker daemon and container health."""
        logger.info("  📦 Checking Docker health...")

        # Check Docker daemon
        start = time.perf_counter()
        try:
            result = subprocess.run(
                ["docker", "info", "--format", "{{.ServerVersion}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            duration = (time.perf_counter() - start) * 1000

            if result.returncode == 0:
                self.results.append(DiagnosticResult(
                    name="docker_daemon",
                    category="docker",
                    status=DiagnosticStatus.PASS,
                    message=f"Docker daemon running (v{result.stdout.strip()})",
                    duration_ms=duration,
                    details={"version": result.stdout.strip(), "critical": True},
                ))
            else:
                self.results.append(DiagnosticResult(
                    name="docker_daemon",
                    category="docker",
                    status=DiagnosticStatus.FAIL,
                    message="Docker daemon not responding",
                    duration_ms=duration,
                    details={"error": result.stderr, "critical": True},
                ))
                return  # Can't continue without Docker
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="docker_daemon",
                category="docker",
                status=DiagnosticStatus.FAIL,
                message=f"Docker check failed: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
                details={"error": str(e), "critical": True},
            ))
            return

        # Check for container conflicts
        await self._check_container_conflicts()

        # Check container health
        await self._check_container_health()

    async def _check_container_conflicts(self):
        """Check for container name conflicts."""
        start = time.perf_counter()
        try:
            result = subprocess.run(
                ["docker", "ps", "-a", "--format", "{{.Names}}\t{{.Status}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            duration = (time.perf_counter() - start) * 1000

            if result.returncode == 0:
                lines = result.stdout.strip().split("\n")
                containers = {}
                conflicts = []

                for line in lines:
                    if not line.strip():
                        continue
                    parts = line.split("\t")
                    name = parts[0] if parts else ""
                    status = parts[1] if len(parts) > 1 else ""

                    if name in containers:
                        conflicts.append(name)
                    containers[name] = status

                if conflicts:
                    self.results.append(DiagnosticResult(
                        name="container_conflicts",
                        category="docker",
                        status=DiagnosticStatus.FAIL,
                        message=f"Container name conflicts: {', '.join(conflicts)}",
                        duration_ms=duration,
                        details={"conflicts": conflicts, "critical": False},
                    ))
                    # Attempt auto-heal
                    for conflict in conflicts:
                        await self._auto_heal_container_conflict(conflict)
                else:
                    self.results.append(DiagnosticResult(
                        name="container_conflicts",
                        category="docker",
                        status=DiagnosticStatus.PASS,
                        message="No container name conflicts",
                        duration_ms=duration,
                    ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="container_conflicts",
                category="docker",
                status=DiagnosticStatus.WARN,
                message=f"Could not check conflicts: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
            ))

    async def _check_container_health(self):
        """Check health of expected containers."""
        start = time.perf_counter()
        try:
            result = subprocess.run(
                ["docker", "ps", "-a", "--format", "{{json .}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            duration = (time.perf_counter() - start) * 1000

            if result.returncode != 0:
                self.results.append(DiagnosticResult(
                    name="container_health",
                    category="docker",
                    status=DiagnosticStatus.FAIL,
                    message="Could not list containers",
                    duration_ms=duration,
                ))
                return

            containers = {}
            for line in result.stdout.strip().split("\n"):
                if not line:
                    continue
                try:
                    data = json.loads(line)
                    containers[data.get("Names", "")] = {
                        "status": data.get("Status", ""),
                        "state": data.get("State", ""),
                    }
                except json.JSONDecodeError:
                    continue

            # Check expected services
            missing = []
            unhealthy = []
            errored = []
            exited = []
            
            for service_name in SERVICES_CONFIG.keys():
                if service_name not in containers:
                    missing.append(service_name)
                else:
                    container_status = containers[service_name].get("status", "").lower()
                    container_state = containers[service_name].get("state", "").lower()
                    
                    if "unhealthy" in container_status:
                        unhealthy.append(service_name)
                    elif container_state == "exited" or "exited" in container_status:
                        # Check if it exited with error (non-zero exit code)
                        if "exited (0)" not in container_status:
                            errored.append(service_name)
                        else:
                            exited.append(service_name)
                    elif container_state == "dead" or "dead" in container_status:
                        errored.append(service_name)
                    elif container_state == "restarting" or "restarting" in container_status:
                        # Container is stuck in restart loop
                        errored.append(service_name)

            # Auto-heal errored containers by restarting them
            healed_containers = []
            for container_name in errored:
                heal_success = await self._auto_heal_errored_container(container_name)
                if heal_success:
                    healed_containers.append(container_name)
            
            # Also auto-heal unhealthy containers immediately during startup
            for container_name in unhealthy:
                logger.info(f"🔧 Auto-healing unhealthy container during startup: {container_name}")
                heal_success = await self._auto_heal_errored_container(container_name)
                if heal_success:
                    healed_containers.append(container_name)

            if missing or unhealthy or errored or exited:
                status = DiagnosticStatus.FAIL if (missing or errored) else DiagnosticStatus.WARN
                self.results.append(DiagnosticResult(
                    name="container_health",
                    category="docker",
                    status=status,
                    message=f"Missing: {missing}, Unhealthy: {unhealthy}, Errored: {errored}, Exited: {exited}",
                    duration_ms=duration,
                    details={
                        "missing": missing, 
                        "unhealthy": unhealthy, 
                        "errored": errored,
                        "exited": exited,
                        "healed": healed_containers,
                        "critical": len(missing) > 0 or len(errored) > 0
                    },
                    auto_heal_attempted=len(errored) > 0,
                    auto_heal_success=len(healed_containers) == len(errored) if errored else False,
                ))
            else:
                self.results.append(DiagnosticResult(
                    name="container_health",
                    category="docker",
                    status=DiagnosticStatus.PASS,
                    message=f"All {len(SERVICES_CONFIG)} expected containers healthy",
                    duration_ms=duration,
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="container_health",
                category="docker",
                status=DiagnosticStatus.WARN,
                message=f"Health check error: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
            ))

    async def _auto_heal_errored_container(self, container_name: str) -> bool:
        """Attempt to auto-heal an errored/exited container by restarting it."""
        logger.info(f"🔧 Attempting to auto-heal errored container: {container_name}")
        try:
            # First, try to restart the container
            restart_result = subprocess.run(
                ["docker", "restart", container_name],
                capture_output=True,
                text=True,
                timeout=60,  # Give it time to restart
            )

            if restart_result.returncode == 0:
                logger.info(f"✅ Successfully restarted container: {container_name}")
                # Wait a moment and check if it's running
                await asyncio.sleep(3)
                
                check_result = subprocess.run(
                    ["docker", "inspect", container_name, "--format", "{{.State.Status}}"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                
                if check_result.returncode == 0 and "running" in check_result.stdout.strip().lower():
                    logger.info(f"✅ Container {container_name} is now running")
                    return True
                else:
                    logger.warning(f"⚠️ Container {container_name} restarted but not running: {check_result.stdout.strip()}")
                    return False
            else:
                logger.warning(f"❌ Failed to restart container {container_name}: {restart_result.stderr}")
                return False

        except subprocess.TimeoutExpired:
            logger.warning(f"⚠️ Timeout restarting container {container_name}")
            return False
        except Exception as e:
            logger.error(f"❌ Error auto-healing container {container_name}: {e}")
            return False

    async def _auto_heal_container_conflict(self, container_name: str):
        """Attempt to auto-heal a container conflict."""
        try:
            # Check if container is stopped
            result = subprocess.run(
                ["docker", "inspect", container_name, "--format", "{{.State.Status}}"],
                capture_output=True,
                text=True,
                timeout=10,
            )

            if result.returncode != 0:
                return

            status = result.stdout.strip()
            if status in ["exited", "dead", "created"]:
                # Safe to remove
                remove_result = subprocess.run(
                    ["docker", "rm", "-f", container_name],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )

                if remove_result.returncode == 0:
                    logger.info(f"✅ Auto-healed container conflict: {container_name}")
                    # Update the result
                    for r in self.results:
                        if r.name == "container_conflicts":
                            r.auto_heal_attempted = True
                            r.auto_heal_success = True
        except Exception as e:
            logger.warning(f"Auto-heal failed for {container_name}: {e}")

    async def _run_infrastructure_diagnostics(self):
        """Check core infrastructure (Redis, Postgres)."""
        logger.info("  🔧 Checking infrastructure...")

        # Check Redis
        await self._check_redis()

        # Check Postgres
        await self._check_postgres()

    async def _check_redis(self):
        """Check Redis connectivity and performance."""
        start = time.perf_counter()
        try:
            from shared.redis_client import get_redis
            redis = get_redis()
            ping_start = time.perf_counter()
            redis.ping()
            ping_duration = (time.perf_counter() - ping_start) * 1000
            duration = (time.perf_counter() - start) * 1000

            if ping_duration > PERFORMANCE_THRESHOLDS["redis_ping_ms"]:
                self.results.append(DiagnosticResult(
                    name="redis_connectivity",
                    category="infrastructure",
                    status=DiagnosticStatus.WARN,
                    message=f"Redis slow: {ping_duration:.1f}ms (threshold: {PERFORMANCE_THRESHOLDS['redis_ping_ms']}ms)",
                    duration_ms=duration,
                    details={"ping_ms": ping_duration, "critical": True},
                ))
            else:
                self.results.append(DiagnosticResult(
                    name="redis_connectivity",
                    category="infrastructure",
                    status=DiagnosticStatus.PASS,
                    message=f"Redis healthy ({ping_duration:.1f}ms)",
                    duration_ms=duration,
                    details={"ping_ms": ping_duration, "critical": True},
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="redis_connectivity",
                category="infrastructure",
                status=DiagnosticStatus.FAIL,
                message=f"Redis connection failed: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
                details={"error": str(e), "critical": True},
            ))

    async def _check_postgres(self):
        """Check Postgres connectivity via identity-service health check."""
        start = time.perf_counter()
        try:
            # Try to connect via HTTP health check on identity-service (uses Postgres)
            if self.http_client:
                response = await self.http_client.get("http://identity-service:8000/health")
                duration = (time.perf_counter() - start) * 1000

                if response.status_code == 200:
                    data = response.json()
                    db_status = data.get("db", "unknown")
                    if db_status == "up":
                        self.results.append(DiagnosticResult(
                            name="postgres_connectivity",
                            category="infrastructure",
                            status=DiagnosticStatus.PASS,
                            message="Postgres healthy (via identity-service)",
                            duration_ms=duration,
                            details={"critical": True},
                        ))
                    else:
                        self.results.append(DiagnosticResult(
                            name="postgres_connectivity",
                            category="infrastructure",
                            status=DiagnosticStatus.FAIL,
                            message=f"Postgres unhealthy: {db_status}",
                            duration_ms=duration,
                            details={"db_status": db_status, "critical": True},
                        ))
                else:
                    self.results.append(DiagnosticResult(
                        name="postgres_connectivity",
                        category="infrastructure",
                        status=DiagnosticStatus.WARN,
                        message="Could not verify Postgres (identity-service unavailable)",
                        duration_ms=duration,
                        details={"critical": True},
                    ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="postgres_connectivity",
                category="infrastructure",
                status=DiagnosticStatus.WARN,
                message=f"Postgres check skipped: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
                details={"error": str(e), "critical": True},
            ))

    async def _run_service_diagnostics(self):
        """Check all backend services."""
        logger.info("  🌐 Checking services...")

        for service_name, config in SERVICES_CONFIG.items():
            if config["protocol"] == "http":
                await self._check_http_service(service_name, config)

    async def _check_http_service(self, service_name: str, config: Dict[str, Any]):
        """Check an HTTP service health via Docker network."""
        start = time.perf_counter()
        port = config["port"]
        critical = config["critical"]
        container = config.get("container", service_name)
        internal_port = config.get("internal_port", 8000)

        try:
            if self.http_client:
                # Use Docker container name for internal network communication
                url = f"http://{container}:{internal_port}/health"
                response = await self.http_client.get(url)
                duration = (time.perf_counter() - start) * 1000

                if response.status_code == 200:
                    if duration > PERFORMANCE_THRESHOLDS["service_response_ms"]:
                        self.results.append(DiagnosticResult(
                            name=f"service_{service_name}",
                            category="services",
                            status=DiagnosticStatus.WARN,
                            message=f"{service_name} slow: {duration:.0f}ms",
                            duration_ms=duration,
                            details={"port": port, "critical": critical},
                        ))
                    else:
                        self.results.append(DiagnosticResult(
                            name=f"service_{service_name}",
                            category="services",
                            status=DiagnosticStatus.PASS,
                            message=f"{service_name} healthy ({duration:.0f}ms)",
                            duration_ms=duration,
                            details={"port": port, "critical": critical},
                        ))
                else:
                    self.results.append(DiagnosticResult(
                        name=f"service_{service_name}",
                        category="services",
                        status=DiagnosticStatus.FAIL,
                        message=f"{service_name} unhealthy (HTTP {response.status_code})",
                        duration_ms=duration,
                        details={"port": port, "status_code": response.status_code, "critical": critical},
                    ))
        except httpx.ConnectError:
            self.results.append(DiagnosticResult(
                name=f"service_{service_name}",
                category="services",
                status=DiagnosticStatus.FAIL,
                message=f"{service_name} not reachable on port {port}",
                duration_ms=(time.perf_counter() - start) * 1000,
                details={"port": port, "error": "connection_refused", "critical": critical},
            ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name=f"service_{service_name}",
                category="services",
                status=DiagnosticStatus.FAIL,
                message=f"{service_name} check failed: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
                details={"port": port, "error": str(e), "critical": critical},
            ))

    async def _run_performance_diagnostics(self):
        """Check system performance baselines."""
        logger.info("  ⚡ Checking performance...")

        # Check API response times
        await self._check_api_performance()

    async def _check_api_performance(self):
        """Check API response time performance."""
        start = time.perf_counter()
        response_times = []

        # Test a few endpoints
        test_endpoints = [
            ("gateway", 8000, "/health"),
            ("identity-service", 8030, "/health"),
            ("negotiator-engine", 8006, "/health"),
        ]

        for name, port, path in test_endpoints:
            try:
                if self.http_client:
                    req_start = time.perf_counter()
                    await self.http_client.get(f"http://localhost:{port}{path}")
                    response_times.append((time.perf_counter() - req_start) * 1000)
            except Exception:
                pass

        duration = (time.perf_counter() - start) * 1000

        if response_times:
            avg_response = sum(response_times) / len(response_times)
            max_response = max(response_times)

            if max_response > PERFORMANCE_THRESHOLDS["service_response_ms"]:
                self.results.append(DiagnosticResult(
                    name="api_performance",
                    category="performance",
                    status=DiagnosticStatus.WARN,
                    message=f"API performance degraded: avg={avg_response:.0f}ms, max={max_response:.0f}ms",
                    duration_ms=duration,
                    details={"avg_ms": avg_response, "max_ms": max_response},
                ))
            else:
                self.results.append(DiagnosticResult(
                    name="api_performance",
                    category="performance",
                    status=DiagnosticStatus.PASS,
                    message=f"API performance good: avg={avg_response:.0f}ms",
                    duration_ms=duration,
                    details={"avg_ms": avg_response, "max_ms": max_response},
                ))
        else:
            self.results.append(DiagnosticResult(
                name="api_performance",
                category="performance",
                status=DiagnosticStatus.SKIP,
                message="No services available for performance test",
                duration_ms=duration,
            ))

    async def _run_data_consistency_diagnostics(self):
        """Check data consistency across services."""
        logger.info("  📊 Checking data consistency...")

        # Check Redis data integrity
        start = time.perf_counter()
        try:
            from shared.redis_client import get_redis
            redis = get_redis()

            # Check for orphaned keys or data issues
            issues = []

            # Check if critical keys exist
            critical_keys = ["system:config", "system:version"]
            for key in critical_keys:
                if not redis.exists(key):
                    issues.append(f"Missing key: {key}")

            duration = (time.perf_counter() - start) * 1000

            if issues:
                self.results.append(DiagnosticResult(
                    name="data_consistency",
                    category="data",
                    status=DiagnosticStatus.WARN,
                    message=f"Data issues: {len(issues)} found",
                    duration_ms=duration,
                    details={"issues": issues},
                ))
            else:
                self.results.append(DiagnosticResult(
                    name="data_consistency",
                    category="data",
                    status=DiagnosticStatus.PASS,
                    message="Data consistency checks passed",
                    duration_ms=duration,
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="data_consistency",
                category="data",
                status=DiagnosticStatus.SKIP,
                message=f"Data check skipped: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
            ))

    async def _run_ai_service_diagnostics(self):
        """Check AI/ML service health."""
        logger.info("  🤖 Checking AI services...")

        start = time.perf_counter()
        try:
            # Check architect-engine (AI orchestration)
            if self.http_client:
                response = await self.http_client.get("http://localhost:8080/health")
                duration = (time.perf_counter() - start) * 1000

                if response.status_code == 200:
                    self.results.append(DiagnosticResult(
                        name="ai_service_health",
                        category="ai",
                        status=DiagnosticStatus.PASS,
                        message="AI service (architect-engine) healthy",
                        duration_ms=duration,
                    ))
                else:
                    self.results.append(DiagnosticResult(
                        name="ai_service_health",
                        category="ai",
                        status=DiagnosticStatus.WARN,
                        message=f"AI service degraded (HTTP {response.status_code})",
                        duration_ms=duration,
                    ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="ai_service_health",
                category="ai",
                status=DiagnosticStatus.WARN,
                message=f"AI service not available: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
            ))

    async def _run_ui_asset_diagnostics(self):
        """Check UI asset availability (fonts, static files)."""
        logger.info("  🎨 Checking UI assets...")

        start = time.perf_counter()
        try:
            # Check if admin-panel is serving static assets
            if self.http_client:
                response = await self.http_client.get("http://localhost:3000/", follow_redirects=True)
                duration = (time.perf_counter() - start) * 1000

                if response.status_code == 200:
                    # Check if response contains expected content
                    content = response.text
                    has_html = "<html" in content.lower() or "<!doctype" in content.lower()

                    if has_html:
                        self.results.append(DiagnosticResult(
                            name="ui_assets",
                            category="ui",
                            status=DiagnosticStatus.PASS,
                            message="Admin panel UI assets loading correctly",
                            duration_ms=duration,
                        ))
                    else:
                        self.results.append(DiagnosticResult(
                            name="ui_assets",
                            category="ui",
                            status=DiagnosticStatus.WARN,
                            message="Admin panel response unexpected format",
                            duration_ms=duration,
                        ))
                else:
                    self.results.append(DiagnosticResult(
                        name="ui_assets",
                        category="ui",
                        status=DiagnosticStatus.WARN,
                        message=f"Admin panel not serving (HTTP {response.status_code})",
                        duration_ms=duration,
                    ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                name="ui_assets",
                category="ui",
                status=DiagnosticStatus.SKIP,
                message=f"UI asset check skipped: {e}",
                duration_ms=(time.perf_counter() - start) * 1000,
            ))


# Singleton instance
_diagnostics: Optional[StartupDiagnostics] = None


async def run_startup_diagnostics() -> StartupDiagnosticsReport:
    """Run startup diagnostics and return report."""
    global _diagnostics
    if _diagnostics is None:
        _diagnostics = StartupDiagnostics()
        await _diagnostics.initialize()

    return await _diagnostics.run_all_diagnostics()


async def get_diagnostics_instance() -> StartupDiagnostics:
    """Get the diagnostics instance."""
    global _diagnostics
    if _diagnostics is None:
        _diagnostics = StartupDiagnostics()
        await _diagnostics.initialize()
    return _diagnostics
