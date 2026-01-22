"""
Automated Chaos Engineering
Fixes Gap #6: No chaos engineering in production

Continuously tests system resilience by injecting controlled failures
"""

import random
import asyncio
import docker
import psutil
from typing import List, Dict
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class ChaosEngineer:
    """
    Automated chaos engineering to test system resilience
    Injects failures in production to verify self-healing works
    """
    
    def __init__(self):
        self.docker_client = docker.from_env()
        self.experiment_history: List[Dict] = []
        self.safe_mode = True  # Start in safe mode
    
    async def continuous_chaos(self):
        """Run chaos experiments continuously"""
        while True:
            try:
                if self.safe_mode:
                    # Run during off-peak hours only
                    if not await self._is_off_peak():
                        await asyncio.sleep(3600)  # Check every hour
                        continue
                
                # Select random experiment
                experiment = self._select_experiment()
                
                # Run experiment
                result = await self._run_experiment(experiment)
                
                # Record result
                self.experiment_history.append(result)
                
                # Analyze if system recovered
                if not result['recovered']:
                    # System failed to recover
                    await self._alert_chaos_failure(result)
                    
                    # Increase safety period
                    await asyncio.sleep(86400)  # Wait 24h
                else:
                    # System recovered successfully
                    logger.info(f"Chaos experiment passed: {experiment['name']}")
                    await asyncio.sleep(3600)  # Next experiment in 1h
                
            except Exception as e:
                logger.error(f"Chaos experiment error: {e}")
                await asyncio.sleep(3600)
    
    def _select_experiment(self) -> Dict:
        """Select chaos experiment to run"""
        experiments = [
            {
                'name': 'random_pod_kill',
                'description': 'Kill random service pod',
                'impact': 'low',
                'duration': 0  # Instant
            },
            {
                'name': 'network_latency',
                'description': 'Inject 100ms network latency',
                'impact': 'medium',
                'duration': 300  # 5 minutes
            },
            {
                'name': 'cpu_stress',
                'description': 'Stress CPU to 90%',
                'impact': 'medium',
                'duration': 300
            },
            {
                'name': 'memory_stress',
                'description': 'Fill memory to 90%',
                'impact': 'high',
                'duration': 180  # 3 minutes
            },
            {
                'name': 'disk_io_stress',
                'description': 'Saturate disk I/O',
                'impact': 'medium',
                'duration': 300
            },
            {
                'name': 'packet_loss',
                'description': 'Drop 10% of packets',
                'impact': 'medium',
                'duration': 300
            },
            {
                'name': 'dns_failure',
                'description': 'Make DNS lookups fail',
                'impact': 'high',
                'duration': 60  # 1 minute
            },
            {
                'name': 'redis_restart',
                'description': 'Restart Redis',
                'impact': 'high',
                'duration': 0
            },
            {
                'name': 'database_slowdown',
                'description': 'Slow down database queries',
                'impact': 'high',
                'duration': 300
            }
        ]
        
        # Filter by safe mode
        if self.safe_mode:
            experiments = [e for e in experiments if e['impact'] in ['low', 'medium']]
        
        return random.choice(experiments)
    
    async def _run_experiment(self, experiment: Dict) -> Dict:
        """Execute chaos experiment"""
        logger.warning(f"Starting chaos experiment: {experiment['name']}")
        
        start_time = datetime.now()
        
        # Record baseline metrics
        baseline = await self._capture_metrics()
        
        # Inject failure
        cleanup_func = await self._inject_failure(experiment)
        
        # Wait for duration
        if experiment['duration'] > 0:
            await asyncio.sleep(experiment['duration'])
        
        # Cleanup (stop failure injection)
        if cleanup_func:
            await cleanup_func()
        
        # Wait for system to recover
        recovery_start = datetime.now()
        recovered = await self._wait_for_recovery(baseline, timeout=300)
        recovery_time = (datetime.now() - recovery_start).total_seconds()
        
        # Capture final metrics
        final_metrics = await self._capture_metrics()
        
        result = {
            'experiment': experiment,
            'start_time': start_time.isoformat(),
            'duration': experiment['duration'],
            'recovered': recovered,
            'recovery_time': recovery_time,
            'baseline_metrics': baseline,
            'final_metrics': final_metrics,
            'impact': self._calculate_impact(baseline, final_metrics)
        }
        
        return result
    
    async def _inject_failure(self, experiment: Dict):
        """Inject the specific failure"""
        name = experiment['name']
        
        if name == 'random_pod_kill':
            return await self._kill_random_pod()
        
        elif name == 'network_latency':
            return await self._inject_network_latency(100)  # 100ms
        
        elif name == 'cpu_stress':
            return await self._stress_cpu(90)  # 90%
        
        elif name == 'memory_stress':
            return await self._stress_memory(90)
        
        elif name == 'disk_io_stress':
            return await self._stress_disk_io()
        
        elif name == 'packet_loss':
            return await self._inject_packet_loss(10)  # 10%
        
        elif name == 'dns_failure':
            return await self._inject_dns_failure()
        
        elif name == 'redis_restart':
            return await self._restart_redis()
        
        elif name == 'database_slowdown':
            return await self._slow_database()
        
        return None
    
    async def _kill_random_pod(self):
        """Kill a random non-critical pod"""
        # Get all service containers
        containers = self.docker_client.containers.list(
            filters={'label': 'critical!=true'}
        )
        
        if not containers:
            return None
        
        # Select random container
        target = random.choice(containers)
        logger.info(f"Killing container: {target.name}")
        
        target.kill()
        
        # Cleanup function (none needed, pod will auto-restart)
        return None
    
    async def _inject_network_latency(self, latency_ms: int):
        """Inject network latency using tc"""
        # Add latency to network interface
        import subprocess
        
        subprocess.run([
            'tc', 'qdisc', 'add', 'dev', 'eth0',
            'root', 'netem', 'delay', f'{latency_ms}ms'
        ])
        
        # Cleanup function
        async def cleanup():
            subprocess.run(['tc', 'qdisc', 'del', 'dev', 'eth0', 'root'])
        
        return cleanup
    
    async def _stress_cpu(self, target_percent: int):
        """Stress CPU to target percentage"""
        import subprocess
        
        # Start stress-ng
        process = subprocess.Popen([
            'stress-ng', '--cpu', '4', '--cpu-load', str(target_percent)
        ])
        
        async def cleanup():
            process.terminate()
        
        return cleanup
    
    async def _stress_memory(self, target_percent: int):
        """Fill memory to target percentage"""
        # Calculate target memory in bytes
        total_memory = psutil.virtual_memory().total
        target_bytes = int(total_memory * target_percent / 100)
        
        # Allocate memory
        memory_hog = bytearray(target_bytes)
        
        async def cleanup():
            del memory_hog
        
        return cleanup
    
    async def _stress_disk_io(self):
        """Saturate disk I/O"""
        import subprocess
        
        process = subprocess.Popen([
            'dd', 'if=/dev/zero', 'of=/tmp/stress.tmp',
            'bs=1M', 'count=1000'
        ])
        
        async def cleanup():
            process.terminate()
            import os
            os.remove('/tmp/stress.tmp')
        
        return cleanup
    
    async def _inject_packet_loss(self, loss_percent: int):
        """Drop percentage of network packets"""
        import subprocess
        
        subprocess.run([
            'tc', 'qdisc', 'add', 'dev', 'eth0',
            'root', 'netem', 'loss', f'{loss_percent}%'
        ])
        
        async def cleanup():
            subprocess.run(['tc', 'qdisc', 'del', 'dev', 'eth0', 'root'])
        
        return cleanup
    
    async def _inject_dns_failure(self):
        """Make DNS lookups fail"""
        # Backup resolv.conf
        import shutil
        shutil.copy('/etc/resolv.conf', '/etc/resolv.conf.bak')
        
        # Point DNS to invalid server
        with open('/etc/resolv.conf', 'w') as f:
            f.write('nameserver 192.0.2.1\n')  # Non-existent IP
        
        async def cleanup():
            shutil.move('/etc/resolv.conf.bak', '/etc/resolv.conf')
        
        return cleanup
    
    async def _restart_redis(self):
        """Restart Redis container"""
        container = self.docker_client.containers.get('navigate-redis')
        container.restart()
        return None
    
    async def _slow_database(self):
        """Inject latency into database queries"""
        # In PostgreSQL, set statement_timeout
        import subprocess
        
        subprocess.run([
            'psql', '-c',
            "ALTER SYSTEM SET statement_timeout = '5000';"  # 5 seconds
        ])
        
        async def cleanup():
            subprocess.run([
                'psql', '-c',
                "ALTER SYSTEM RESET statement_timeout;"
            ])
        
        return cleanup
    
    async def _capture_metrics(self) -> Dict:
        """Capture current system metrics"""
        return {
            'cpu_usage': psutil.cpu_percent(),
            'memory_usage': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'timestamp': datetime.now().isoformat()
        }
    
    async def _wait_for_recovery(self, baseline: Dict, timeout: int = 300) -> bool:
        """Wait for system to recover to baseline"""
        start = datetime.now()
        
        while (datetime.now() - start).total_seconds() < timeout:
            current = await self._capture_metrics()
            
            # Check if recovered
            if await self._is_healthy(current, baseline):
                return True
            
            await asyncio.sleep(10)
        
        return False
    
    async def _is_healthy(self, current: Dict, baseline: Dict) -> bool:
        """Check if system is healthy compared to baseline"""
        # Allow 20% variance from baseline
        cpu_ok = abs(current['cpu_usage'] - baseline['cpu_usage']) < 20
        memory_ok = abs(current['memory_usage'] - baseline['memory_usage']) < 20
        
        return cpu_ok and memory_ok
    
    def _calculate_impact(self, baseline: Dict, final: Dict) -> str:
        """Calculate impact of experiment"""
        cpu_delta = abs(final['cpu_usage'] - baseline['cpu_usage'])
        memory_delta = abs(final['memory_usage'] - baseline['memory_usage'])
        
        if cpu_delta > 50 or memory_delta > 50:
            return 'high'
        elif cpu_delta > 20 or memory_delta > 20:
            return 'medium'
        else:
            return 'low'
    
    async def _is_off_peak(self) -> bool:
        """Check if current time is off-peak"""
        current_hour = datetime.now().hour
        
        # Off-peak: 2 AM - 6 AM
        return 2 <= current_hour < 6
    
    async def _alert_chaos_failure(self, result: Dict):
        """Alert team that chaos experiment revealed a weakness"""
        message = f"""
🚨 CHAOS EXPERIMENT FAILURE

Experiment: {result['experiment']['name']}
Description: {result['experiment']['description']}
Impact: {result['impact']}

System DID NOT recover within timeout!
Recovery Time: {result['recovery_time']}s

This indicates a critical weakness in system resilience.
Immediate investigation required!

Baseline: {result['baseline_metrics']}
Final: {result['final_metrics']}
"""
        
        import httpx
        async with httpx.AsyncClient() as client:
            await client.post(
                'https://hooks.slack.com/services/YOUR/WEBHOOK/URL',
                json={'text': message}
            )


# Start chaos engineering
if __name__ == "__main__":
    engineer = ChaosEngineer()
    asyncio.run(engineer.continuous_chaos())
