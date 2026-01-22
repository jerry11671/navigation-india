"""
Isolated Health Checks - Each agent verifies only its own dependencies.

Agents check only the dependencies they need (e.g., Archivist checks Postgres,
Matchmaker checks Redis).
"""

from typing import Dict, Any, Optional, List
from enum import Enum


class HealthStatus(str, Enum):
    """Health status enumeration."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"


class DependencyHealth:
    """Health status of a dependency."""
    
    def __init__(self, name: str, status: HealthStatus, message: Optional[str] = None):
        """
        Initialize dependency health.
        
        Args:
            name: Dependency name
            status: Health status
            message: Optional status message
        """
        self.name = name
        self.status = status
        self.message = message
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "name": self.name,
            "status": self.status.value,
            "message": self.message
        }


class HealthChecker:
    """
    Health checker for agent dependencies.
    
    Each agent checks only its own dependencies.
    """
    
    def __init__(self, agent_name: str):
        """
        Initialize health checker.
        
        Args:
            agent_name: Agent name
        """
        self.agent_name = agent_name
        self.dependencies: List[DependencyHealth] = []
    
    def check_redis(self, redis_client) -> DependencyHealth:
        """
        Check Redis health.
        
        Args:
            redis_client: Redis client instance
            
        Returns:
            DependencyHealth
        """
        try:
            redis_client.ping()
            return DependencyHealth("redis", HealthStatus.HEALTHY, "Connected")
        except Exception as e:
            return DependencyHealth("redis", HealthStatus.UNHEALTHY, str(e))
    
    def check_postgres(self, postgres_pool) -> DependencyHealth:
        """
        Check PostgreSQL health.
        
        Args:
            postgres_pool: PostgreSQL connection pool
            
        Returns:
            DependencyHealth
        """
        try:
            from shared.resource_provider import get_resource_provider
            provider = get_resource_provider()
            
            with provider.get_postgres_connection(self.agent_name) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT 1")
                cursor.fetchone()
                cursor.close()
            
            return DependencyHealth("postgres", HealthStatus.HEALTHY, "Connected")
        except Exception as e:
            return DependencyHealth("postgres", HealthStatus.UNHEALTHY, str(e))
    
    def check_minio(self, minio_client) -> DependencyHealth:
        """
        Check MinIO health.
        
        Args:
            minio_client: MinIO client instance
            
        Returns:
            DependencyHealth
        """
        try:
            # Try to list buckets
            minio_client.list_buckets()
            return DependencyHealth("minio", HealthStatus.HEALTHY, "Connected")
        except Exception as e:
            return DependencyHealth("minio", HealthStatus.UNHEALTHY, str(e))
    
    def check_external_service(self, service_name: str, url: str, timeout: float = 2.0) -> DependencyHealth:
        """
        Check external service health via HTTP.
        
        Args:
            service_name: Service name
            url: Service URL
            timeout: Request timeout
            
        Returns:
            DependencyHealth
        """
        try:
            import httpx
            response = httpx.get(f"{url}/health", timeout=timeout)
            if response.status_code == 200:
                return DependencyHealth(service_name, HealthStatus.HEALTHY, "Responding")
            else:
                return DependencyHealth(service_name, HealthStatus.UNHEALTHY, f"HTTP {response.status_code}")
        except Exception as e:
            return DependencyHealth(service_name, HealthStatus.UNHEALTHY, str(e))
    
    def get_overall_status(self) -> HealthStatus:
        """
        Get overall health status.
        
        Returns:
            HealthStatus
        """
        if not self.dependencies:
            return HealthStatus.HEALTHY
        
        unhealthy_count = sum(1 for dep in self.dependencies if dep.status == HealthStatus.UNHEALTHY)
        
        if unhealthy_count == 0:
            return HealthStatus.HEALTHY
        elif unhealthy_count < len(self.dependencies):
            return HealthStatus.DEGRADED
        else:
            return HealthStatus.UNHEALTHY
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "agent": self.agent_name,
            "status": self.get_overall_status().value,
            "dependencies": [dep.to_dict() for dep in self.dependencies]
        }


async def check_dependency_health(agent_name: str, deps: Dict[str, Any], logger_instance=None) -> Dict[str, Any]:
    checker = HealthChecker(agent_name)

    if deps.get("repo") is not None:
        try:
            redis_client = deps["repo"].redis_client
        except Exception:
            redis_client = None

        if redis_client is not None:
            checker.dependencies.append(checker.check_redis(redis_client))

    redis_client = deps.get("redis")
    if redis_client is not None:
        checker.dependencies.append(checker.check_redis(redis_client))

    results = checker.to_dict()
    if logger_instance is not None:
        try:
            logger_instance.info(f"Dependency health: {results}")
        except Exception:
            pass
    return results


def get_unhealthy_dependencies(health_results: Dict[str, Any]) -> List[str]:
    deps = health_results.get("dependencies", []) if isinstance(health_results, dict) else []
    unhealthy: List[str] = []
    for dep in deps:
        try:
            if dep.get("status") != HealthStatus.HEALTHY.value:
                unhealthy.append(dep.get("name") or "unknown")
        except Exception:
            continue
    return unhealthy
