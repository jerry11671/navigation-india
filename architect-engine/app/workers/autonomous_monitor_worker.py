"""
24/7 Autonomous Monitoring Worker
Runs continuously, never stops
"""

import asyncio
import signal
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.monitoring.autonomous_monitor_24x7 import AutonomousMonitor24x7
from app.core.config import AppConfig
import redis.asyncio as redis


class AutonomousMonitorWorker:
    """
    24/7 monitoring worker that never stops
    
    Features:
    - Continuous health checks (every 30 seconds)
    - Automatic recovery
    - Self-healing
    - Chairman alerts only for critical issues
    - Runs forever
    """

    def __init__(self):
        self.config = AppConfig.from_env()
        self.running = True

    async def run(self):
        """Main worker loop - runs forever"""
        print("🚀 24/7 Autonomous Monitor: Starting...")
        
        # Connect to Redis
        redis_client = redis.from_url(
            self.config.redis_url or "redis://localhost:6379/0",
            decode_responses=True
        )
        
        # Create monitor
        monitor = AutonomousMonitor24x7(redis_client)
        
        # Register signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        # Run forever
        await monitor.run_forever()

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        print(f"\n🛑 Received signal {signum}, shutting down...")
        self.running = False


async def main():
    """Entry point"""
    worker = AutonomousMonitorWorker()
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
