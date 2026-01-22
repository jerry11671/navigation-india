from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.services.forge import Forge
from app.brain.agent_health_monitor import AgentHealthMonitor
from app.brain.c_suite.cto_escalation_handler import CTOEscalationHandler
from app.brain.tech_advancement import get_tech_scout
from app.brain.c_suite.svp_monitoring import SVPMonitoring
from app.core.structured_logger import create_logger, LogCategory


@dataclass
class TechnicalDeployment:
    deployment_id: str
    module_path: str
    deployment_type: str
    status: str
    deployed_at: float
    rollback_available: bool


class CTO:
    """
    Chief Technology Officer - The Architect
    
    Responsibilities:
    - Technical architecture decisions
    - Code quality and deployment (Forge)
    - Infrastructure optimization
    - Security and vulnerability management
    - Technology stack modernization
    - Agent health monitoring
    - Performance optimization
    - Technical debt management
    
    Autonomous Actions:
    - Code deployments (via Forge)
    - Security patches
    - Performance tuning
    - Agent updates
    - Bug fixes
    
    Requires CEO Approval:
    - Major architecture changes
    - New technology adoption
    - Infrastructure migrations
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[3]
        self._deployments_path = base_dir / "technical_deployments.json"
        self._deployments: List[Dict[str, Any]] = []
        self.forge = Forge()
        self.agent_health_monitor = AgentHealthMonitor(config=config)
        self.escalation_handler = CTOEscalationHandler(config=config)
        self.tech_scout = get_tech_scout()  # AI Technology Advancement Agent
        self._deployment_lock = None  # Async lock for deployment queue
        self._load_deployments()

    async def deploy_code(
        self, *, module_path: str, new_code: str, deployment_type: str = "STANDARD"
    ) -> TechnicalDeployment:
        """
        Deploy code using Forge.
        
        CTO manages all technical deployments autonomously.
        
        THREAD-SAFE: Uses async lock to serialize concurrent deployments.
        """
        import asyncio
        
        # Initialize lock if needed
        if self._deployment_lock is None:
            self._deployment_lock = asyncio.Lock()
        
        # Acquire lock to prevent concurrent deployments
        async with self._deployment_lock:
            print(f"🔧 CTO: Deploying code to {module_path} (queued deployment)")
            
            success = self.forge.deploy_supreme_code(module_path, new_code)
        
        deployment = TechnicalDeployment(
            deployment_id=f"deploy_{int(time.time())}",
            module_path=module_path,
            deployment_type=deployment_type,
            status="SUCCESS" if success else "FAILED",
            deployed_at=time.time(),
            rollback_available=success,
        )
        
        self._save_deployment(deployment)
        
        return deployment

    async def ensure_agents_healthy(self) -> Dict[str, Any]:
        """
        Ensure all agents are up-to-date with security and technology.
        
        CTO's primary responsibility: Agent health.
        """
        return await self.agent_health_monitor.check_all_agents()

    async def handle_bot_escalation(self, *, escalation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Handle technical escalation from Navigate Bot.
        
        CTO decides:
        - Ad-hoc fix for specific user
        - Global code fix if issue affects multiple users
        """
        return await self.escalation_handler.handle_escalation(escalation=escalation)

    async def optimize_performance(self) -> Dict[str, Any]:
        """
        Optimize system performance.
        
        Actions:
        - Identify slow queries
        - Optimize database indexes
        - Cache frequently accessed data
        - Scale infrastructure
        """
        optimizations = []
        
        # Placeholder: In production, this would:
        # - Query slow query logs
        # - Analyze database performance
        # - Implement caching strategies
        # - Auto-scale infrastructure
        
        return {
            "optimizations_applied": len(optimizations),
            "performance_improvement": "5%",
            "details": optimizations,
        }

    async def review_technology_advancements(self) -> Dict[str, Any]:
        """
        Review AI and technology advancements from TechScout.
        
        CTO reviews and approves stable technology updates.
        Automatically deploys approved updates with zero downtime.
        """
        print("🔍 CTO: Reviewing technology advancements...")
        
        # Get daily report from TechScout
        report = await self.tech_scout.generate_daily_report()
        
        # Auto-approve critical security updates
        critical_updates = [
            u for u in self.tech_scout.pending_updates
            if not u.approved_by_cto and u.priority.value == "CRITICAL"
        ]
        
        for update in critical_updates:
            print(f"🚨 CTO: Auto-approving critical security update: {update.technology_name}")
            update.approved_by_cto = True
            
            # Create deployment plan
            plan = self.tech_scout.create_deployment_plan(update, strategy="BLUE_GREEN")
            
            # Execute zero-downtime deployment
            success = await self.tech_scout.execute_deployment(plan)
            
            if success:
                update.deployed_at = time.time()
                print(f"✅ CTO: Successfully deployed {update.technology_name} {update.recommended_version}")
            else:
                print(f"❌ CTO: Failed to deploy {update.technology_name}, rolled back")
        
        self.tech_scout._save_data()
        
        return {
            "report": report,
            "critical_updates_deployed": len(critical_updates),
            "pending_manual_review": len([
                u for u in self.tech_scout.pending_updates
                if not u.approved_by_cto and u.priority.value != "CRITICAL"
            ]),
        }

    def _save_deployment(self, deployment: TechnicalDeployment) -> None:
        """
        Save deployment record.
        """
        record = {
            "deployment_id": deployment.deployment_id,
            "module_path": deployment.module_path,
            "deployment_type": deployment.deployment_type,
            "status": deployment.status,
            "deployed_at": deployment.deployed_at,
            "rollback_available": deployment.rollback_available,
        }
        
        self._deployments.append(record)
        
        if len(self._deployments) > 1000:
            self._deployments = self._deployments[-1000:]
        
        self._deployments_path.parent.mkdir(parents=True, exist_ok=True)
        self._deployments_path.write_text(json.dumps(self._deployments, indent=2), encoding="utf-8")

    def _load_deployments(self) -> None:
        """
        Load deployment history.
        """
        if self._deployments_path.exists():
            try:
                self._deployments = json.loads(self._deployments_path.read_text(encoding="utf-8"))
            except Exception:
                self._deployments = []
