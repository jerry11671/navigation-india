"""
Self-Healing Autonomous System
Fixes Gap #1: No self-healing capabilities

Auto-detects failures, diagnoses root cause, and remediates automatically
"""

import asyncio
import docker
import psutil
import redis.asyncio as redis
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import logging
from enum import Enum

logger = logging.getLogger(__name__)

class HealthStatus(Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    CRITICAL = "critical"

class RemediationAction(Enum):
    RESTART_SERVICE = "restart_service"
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"
    CLEAR_CACHE = "clear_cache"
    ROLLBACK_DEPLOYMENT = "rollback_deployment"
    FAILOVER_REGION = "failover_region"
    THROTTLE_TRAFFIC = "throttle_traffic"

class SelfHealingSystem:
    """
    Autonomous system that monitors health and auto-remediates issues
    """
    
    def __init__(self, redis_url: str):
        self.redis = redis.from_url(redis_url)
        self.docker_client = docker.from_env()
        self.healing_history: List[Dict] = []
        self.failure_patterns: Dict[str, int] = {}
        
    async def continuous_monitoring(self):
        """Main monitoring loop - runs continuously"""
        while True:
            try:
                # Check all services
                services_health = await self.check_all_services()
                
                # Analyze health status
                for service, health in services_health.items():
                    if health['status'] != HealthStatus.HEALTHY:
                        # Auto-remediate
                        await self.auto_remediate(service, health)
                
                # Predictive healing - fix before failure
                await self.predictive_healing()
                
                # Learn from patterns
                await self.learn_from_failures()
                
                await asyncio.sleep(30)  # Check every 30s
                
            except Exception as e:
                logger.error(f"Monitoring error: {e}")
                await asyncio.sleep(60)
    
    async def check_all_services(self) -> Dict[str, Dict]:
        """Check health of all services"""
        services = {
            'tile-service': {'port': 8090, 'critical': True},
            'tracking-service': {'port': 8091, 'critical': True},
            'routing-service': {'port': 8089, 'critical': True},
            'heatmap-service': {'port': 8092, 'critical': False},
            'revenue-service': {'port': 8093, 'critical': True},
            'api-gateway': {'port': 8000, 'critical': True},
        }
        
        health_status = {}
        
        for service, config in services.items():
            health = await self.check_service_health(service, config)
            health_status[service] = health
        
        return health_status
    
    async def check_service_health(self, service: str, config: Dict) -> Dict:
        """Check individual service health with multiple signals"""
        health = {
            'service': service,
            'status': HealthStatus.HEALTHY,
            'issues': [],
            'metrics': {}
        }
        
        try:
            # 1. Container health
            container = self.docker_client.containers.get(service)
            if container.status != 'running':
                health['status'] = HealthStatus.CRITICAL
                health['issues'].append('container_not_running')
            
            # 2. HTTP health check
            import httpx
            async with httpx.AsyncClient() as client:
                try:
                    response = await client.get(
                        f"http://localhost:{config['port']}/health",
                        timeout=5.0
                    )
                    if response.status_code != 200:
                        health['status'] = HealthStatus.UNHEALTHY
                        health['issues'].append('health_check_failed')
                except:
                    health['status'] = HealthStatus.CRITICAL
                    health['issues'].append('service_unreachable')
            
            # 3. Resource usage
            stats = container.stats(stream=False)
            cpu_usage = self._calculate_cpu_percent(stats)
            memory_usage = stats['memory_stats']['usage'] / stats['memory_stats']['limit'] * 100
            
            health['metrics']['cpu'] = cpu_usage
            health['metrics']['memory'] = memory_usage
            
            if cpu_usage > 90:
                health['status'] = HealthStatus.DEGRADED
                health['issues'].append('high_cpu')
            
            if memory_usage > 90:
                health['status'] = HealthStatus.DEGRADED
                health['issues'].append('high_memory')
            
            # 4. Error rate from Redis
            error_key = f"errors:{service}:1m"
            error_count = await self.redis.get(error_key)
            if error_count and int(error_count) > 100:
                health['status'] = HealthStatus.DEGRADED
                health['issues'].append('high_error_rate')
            
            # 5. Latency check
            latency_key = f"latency:{service}:p99"
            latency = await self.redis.get(latency_key)
            if latency and float(latency) > 1000:  # 1 second
                health['status'] = HealthStatus.DEGRADED
                health['issues'].append('high_latency')
            
        except Exception as e:
            health['status'] = HealthStatus.CRITICAL
            health['issues'].append(f'check_failed: {str(e)}')
        
        return health
    
    async def auto_remediate(self, service: str, health: Dict):
        """Automatically fix detected issues"""
        logger.warning(f"Auto-remediating {service}: {health['issues']}")
        
        actions_taken = []
        
        for issue in health['issues']:
            action = await self._determine_remediation_action(service, issue, health)
            
            if action:
                success = await self._execute_remediation(service, action)
                
                actions_taken.append({
                    'issue': issue,
                    'action': action,
                    'success': success,
                    'timestamp': datetime.now().isoformat()
                })
        
        # Record healing event
        await self._record_healing_event(service, health, actions_taken)
        
        # Notify team
        await self._notify_team(service, health, actions_taken)
    
    async def _determine_remediation_action(
        self,
        service: str,
        issue: str,
        health: Dict
    ) -> Optional[RemediationAction]:
        """AI-powered decision on what action to take"""
        
        # Rule-based for now, can be ML model later
        if issue == 'container_not_running':
            return RemediationAction.RESTART_SERVICE
        
        elif issue == 'service_unreachable':
            return RemediationAction.RESTART_SERVICE
        
        elif issue == 'high_cpu':
            if health['metrics']['cpu'] > 95:
                return RemediationAction.SCALE_UP
            else:
                return RemediationAction.THROTTLE_TRAFFIC
        
        elif issue == 'high_memory':
            # Check if memory leak pattern
            if await self._detect_memory_leak(service):
                return RemediationAction.RESTART_SERVICE
            else:
                return RemediationAction.SCALE_UP
        
        elif issue == 'high_error_rate':
            # Check if recent deployment
            if await self._is_recent_deployment(service):
                return RemediationAction.ROLLBACK_DEPLOYMENT
            else:
                return RemediationAction.RESTART_SERVICE
        
        elif issue == 'high_latency':
            return RemediationAction.CLEAR_CACHE
        
        return None
    
    async def _execute_remediation(
        self,
        service: str,
        action: RemediationAction
    ) -> bool:
        """Execute the remediation action"""
        try:
            if action == RemediationAction.RESTART_SERVICE:
                container = self.docker_client.containers.get(service)
                container.restart()
                logger.info(f"Restarted {service}")
                return True
            
            elif action == RemediationAction.SCALE_UP:
                # Trigger K8s scaling
                await self._scale_service(service, direction='up')
                logger.info(f"Scaled up {service}")
                return True
            
            elif action == RemediationAction.SCALE_DOWN:
                await self._scale_service(service, direction='down')
                logger.info(f"Scaled down {service}")
                return True
            
            elif action == RemediationAction.CLEAR_CACHE:
                await self.redis.flushdb()
                logger.info("Cleared cache")
                return True
            
            elif action == RemediationAction.ROLLBACK_DEPLOYMENT:
                await self._rollback_deployment(service)
                logger.info(f"Rolled back {service}")
                return True
            
            elif action == RemediationAction.THROTTLE_TRAFFIC:
                await self._throttle_traffic(service, 0.5)  # 50% throttle
                logger.info(f"Throttled traffic to {service}")
                return True
            
        except Exception as e:
            logger.error(f"Remediation failed for {service}: {e}")
            return False
    
    async def predictive_healing(self):
        """Predict and prevent failures before they happen"""
        # Check for early warning signs
        
        # 1. Disk space trending to full
        disk_usage = psutil.disk_usage('/')
        if disk_usage.percent > 70:
            # Predict will fill in X hours
            await self._cleanup_old_logs()
            await self._cleanup_old_backups()
        
        # 2. Memory usage trending up (memory leak detection)
        for service in ['tile-service', 'tracking-service']:
            if await self._detect_memory_leak(service):
                logger.warning(f"Memory leak detected in {service}, preemptive restart")
                await self._execute_remediation(service, RemediationAction.RESTART_SERVICE)
        
        # 3. Traffic spike prediction
        predicted_load = await self._predict_load_next_hour()
        current_capacity = await self._get_current_capacity()
        
        if predicted_load > current_capacity * 0.8:
            logger.info("Predicted load spike, preemptively scaling")
            await self._execute_remediation('tile-service', RemediationAction.SCALE_UP)
    
    async def learn_from_failures(self):
        """ML-based learning from past failures"""
        # Analyze healing history
        if len(self.healing_history) > 100:
            # Find patterns
            for event in self.healing_history[-100:]:
                pattern = f"{event['service']}:{','.join(event['health']['issues'])}"
                self.failure_patterns[pattern] = self.failure_patterns.get(pattern, 0) + 1
            
            # Update remediation strategy based on success rate
            for pattern, count in self.failure_patterns.items():
                if count > 10:
                    logger.info(f"Recurring pattern detected: {pattern} ({count} times)")
                    # Could trigger deeper investigation or permanent fix
    
    async def _detect_memory_leak(self, service: str) -> bool:
        """Detect memory leak by analyzing trend"""
        # Get memory usage over last hour
        memory_key = f"memory:{service}:history"
        memory_history = await self.redis.lrange(memory_key, 0, 60)
        
        if len(memory_history) < 30:
            return False
        
        # Simple linear regression to detect upward trend
        values = [float(m) for m in memory_history]
        avg_change = (values[-1] - values[0]) / len(values)
        
        # If memory increasing by more than 1% per minute
        if avg_change > 1.0:
            return True
        
        return False
    
    async def _is_recent_deployment(self, service: str) -> bool:
        """Check if service was deployed recently (last 10 min)"""
        deploy_key = f"deployment:{service}:timestamp"
        deploy_time = await self.redis.get(deploy_key)
        
        if not deploy_time:
            return False
        
        deploy_dt = datetime.fromisoformat(deploy_time.decode())
        return datetime.now() - deploy_dt < timedelta(minutes=10)
    
    async def _record_healing_event(self, service: str, health: Dict, actions: List[Dict]):
        """Record healing event for learning"""
        event = {
            'service': service,
            'health': health,
            'actions': actions,
            'timestamp': datetime.now().isoformat()
        }
        
        self.healing_history.append(event)
        
        # Store in Redis for persistence
        await self.redis.lpush(
            'healing:history',
            str(event)
        )
        await self.redis.ltrim('healing:history', 0, 1000)  # Keep last 1000
    
    async def _notify_team(self, service: str, health: Dict, actions: List[Dict]):
        """Notify team of auto-remediation"""
        message = f"""
🤖 Self-Healing Action Taken

Service: {service}
Status: {health['status'].value}
Issues: {', '.join(health['issues'])}

Actions Taken:
{chr(10).join(f"- {a['action'].value}: {'✅' if a['success'] else '❌'}" for a in actions)}

Timestamp: {datetime.now().isoformat()}
"""
        
        # Send to Slack/Telegram
        import httpx
        async with httpx.AsyncClient() as client:
            await client.post(
                'https://hooks.slack.com/services/YOUR/WEBHOOK/URL',
                json={'text': message}
            )
    
    def _calculate_cpu_percent(self, stats: Dict) -> float:
        """Calculate CPU usage percentage from Docker stats"""
        cpu_delta = stats['cpu_stats']['cpu_usage']['total_usage'] - \
                    stats['precpu_stats']['cpu_usage']['total_usage']
        system_delta = stats['cpu_stats']['system_cpu_usage'] - \
                       stats['precpu_stats']['system_cpu_usage']
        
        if system_delta > 0:
            return (cpu_delta / system_delta) * 100.0
        return 0.0
    
    async def _scale_service(self, service: str, direction: str):
        """Scale service up or down"""
        # Kubernetes scaling
        import subprocess
        replicas = '+1' if direction == 'up' else '-1'
        subprocess.run([
            'kubectl', 'scale', 'deployment', service,
            '--replicas', replicas
        ])
    
    async def _rollback_deployment(self, service: str):
        """Rollback to previous deployment"""
        import subprocess
        subprocess.run([
            'kubectl', 'rollout', 'undo', f'deployment/{service}'
        ])
    
    async def _throttle_traffic(self, service: str, rate: float):
        """Throttle traffic to service"""
        # Update rate limit in Redis
        await self.redis.set(f"throttle:{service}", str(rate))
    
    async def _cleanup_old_logs(self):
        """Clean up old logs to free disk space"""
        import subprocess
        subprocess.run(['find', '/var/log', '-name', '*.log', '-mtime', '+7', '-delete'])
    
    async def _cleanup_old_backups(self):
        """Clean up old backups"""
        import subprocess
        subprocess.run(['find', '/backups', '-name', '*.gz', '-mtime', '+30', '-delete'])
    
    async def _predict_load_next_hour(self) -> float:
        """Predict load for next hour using historical patterns"""
        # Simple time-series prediction
        # In production, use Prophet or LSTM
        current_hour = datetime.now().hour
        historical_key = f"load:hour:{current_hour}"
        historical_loads = await self.redis.lrange(historical_key, 0, 7)  # Last 7 days
        
        if not historical_loads:
            return 0.0
        
        avg_load = sum(float(l) for l in historical_loads) / len(historical_loads)
        return avg_load * 1.2  # Add 20% safety margin
    
    async def _get_current_capacity(self) -> float:
        """Get current system capacity"""
        # Count running instances
        containers = self.docker_client.containers.list(
            filters={'label': 'service=tile-service'}
        )
        return len(containers) * 10000  # Assume 10K RPS per instance

# Start self-healing system
if __name__ == "__main__":
    system = SelfHealingSystem("redis://localhost:6379")
    asyncio.run(system.continuous_monitoring())
