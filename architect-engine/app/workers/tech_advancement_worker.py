"""
Technology Advancement Background Worker

Runs continuously to:
1. Scan for technology updates every 6 hours
2. Report to CTO
3. Auto-deploy critical security updates
4. Monitor deployment health
"""

import asyncio
import signal
import sys
from datetime import datetime
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.brain.c_suite.cto import CTO
from app.core.config import AppConfig


class TechAdvancementWorker:
    """Background worker for continuous technology monitoring"""

    def __init__(self):
        self.config = AppConfig.from_env()
        self.cto = CTO(config=self.config)
        self.running = True
        self.scan_interval = 6 * 3600  # 6 hours

    async def run(self):
        """Main worker loop"""
        print("🚀 TechAdvancementWorker: Starting...")
        print(f"   Scan interval: {self.scan_interval / 3600} hours")

        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        while self.running:
            try:
                print(f"\n{'='*60}")
                print(f"🔍 TechAdvancementWorker: Starting scan at {datetime.utcnow().isoformat()}")
                print(f"{'='*60}\n")

                # CTO reviews technology advancements
                result = await self.cto.review_technology_advancements()

                print(f"\n📊 Scan Results:")
                print(f"   Critical updates deployed: {result['critical_updates_deployed']}")
                print(f"   Pending manual review: {result['pending_manual_review']}")
                print(f"   Total updates found: {result['report']['total_updates_found']}")

                # Wait for next scan
                print(f"\n⏰ Next scan in {self.scan_interval / 3600} hours...")
                await asyncio.sleep(self.scan_interval)

            except Exception as e:
                print(f"❌ TechAdvancementWorker: Error during scan: {e}")
                # Wait 5 minutes before retry on error
                await asyncio.sleep(300)

        print("🛑 TechAdvancementWorker: Shutting down...")

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully"""
        print(f"\n🛑 TechAdvancementWorker: Received signal {signum}, shutting down...")
        self.running = False


async def main():
    """Entry point"""
    worker = TechAdvancementWorker()
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
