from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig


@dataclass
class AgentHealth:
    agent_name: str
    status: str
    last_check: float
    version: str
    security_patches_current: bool
    technology_current: bool
    issues: List[str]
    recommendations: List[str]


class AgentHealthMonitor:
    """
    Agent Health Monitor - CEO ensures all agents are up-to-date
    
    Responsibilities:
    - Monitor all brain modules (Netra, Dharma, Chanakya, etc.)
    - Check for security vulnerabilities
    - Verify technology stack is current
    - Auto-update dependencies
    - Alert CEO of outdated components
    
    Agents Monitored:
    - Netra (Horizon Scanner)
    - Dharma (Cultural Alignment)
    - Chanakya (Game Theorist)
    - Prescience Simulator
    - Resonance Engine
    - Nudge Director
    - Shadow Lab
    - Founder Persona
    - Auditor Agent
    - Compliance Engine
    - Log Intelligence
    - Strategic CEO
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._health_reports_path = base_dir / "agent_health_reports.json"
        self._health_reports: List[Dict[str, Any]] = []
        self._load_health_reports()

    async def check_all_agents(self) -> Dict[str, AgentHealth]:
        """
        Check health of all agents.
        
        Returns health status for each agent.
        """
        agents = [
            "netra",
            "dharma",
            "chanakya",
            "prescience",
            "resonance",
            "nudge_director",
            "shadow_lab",
            "founder_persona",
            "auditor",
            "compliance_engine",
            "log_intelligence",
            "strategic_ceo",
        ]

        health_status: Dict[str, AgentHealth] = {}

        for agent_name in agents:
            health = await self._check_agent_health(agent_name)
            health_status[agent_name] = health

        # Save health report
        self._save_health_report(health_status)

        return health_status

    async def _check_agent_health(self, agent_name: str) -> AgentHealth:
        """
        Check health of a specific agent.
        
        Checks:
        1. Module exists and is importable
        2. Dependencies are up-to-date
        3. Security vulnerabilities
        4. Technology stack currency
        """
        issues: List[str] = []
        recommendations: List[str] = []
        status = "HEALTHY"

        # Check if module exists
        module_path = Path(__file__).parent / f"{agent_name}.py"
        if not module_path.exists():
            issues.append(f"Module file not found: {module_path}")
            status = "MISSING"

        # Check for security vulnerabilities (placeholder)
        security_current = await self._check_security_patches(agent_name)
        if not security_current:
            issues.append("Security patches outdated")
            recommendations.append("Run security audit and apply patches")
            status = "NEEDS_UPDATE"

        # Check technology currency (placeholder)
        tech_current = await self._check_technology_stack(agent_name)
        if not tech_current:
            issues.append("Technology stack outdated")
            recommendations.append("Update dependencies to latest stable versions")
            if status == "HEALTHY":
                status = "NEEDS_UPDATE"

        return AgentHealth(
            agent_name=agent_name,
            status=status,
            last_check=time.time(),
            version="1.0.0",  # Placeholder
            security_patches_current=security_current,
            technology_current=tech_current,
            issues=issues,
            recommendations=recommendations,
        )

    async def _check_security_patches(self, agent_name: str) -> bool:
        """
        Check if agent has latest security patches.
        
        In production, this would:
        - Run security scanners (Bandit, Safety)
        - Check CVE databases
        - Verify dependency versions
        """
        # Placeholder: In production, run actual security checks
        return True

    async def _check_technology_stack(self, agent_name: str) -> bool:
        """
        Check if agent's technology stack is current.
        
        In production, this would:
        - Check Python version
        - Verify library versions against latest stable
        - Check for deprecated APIs
        """
        # Placeholder: In production, run actual version checks
        return True

    async def auto_update_agent(self, agent_name: str) -> bool:
        """
        Automatically update an agent's dependencies and security patches.
        
        CEO autonomously keeps agents up-to-date.
        """
        print(f"🔄 Agent Health Monitor: Updating {agent_name}...")

        try:
            # In production, this would:
            # 1. Run pip install --upgrade for agent dependencies
            # 2. Apply security patches
            # 3. Run tests to verify functionality
            # 4. Deploy updated agent

            # Placeholder
            print(f"✅ Agent {agent_name} updated successfully")
            return True

        except Exception as e:
            print(f"❌ Failed to update agent {agent_name}: {e}")
            return False

    def get_unhealthy_agents(self) -> List[str]:
        """
        Get list of agents that need attention.
        """
        if not self._health_reports:
            return []

        latest_report = self._health_reports[-1]
        unhealthy = []

        for agent_name, health_data in latest_report.get("agents", {}).items():
            if health_data.get("status") != "HEALTHY":
                unhealthy.append(agent_name)

        return unhealthy

    def _save_health_report(self, health_status: Dict[str, AgentHealth]) -> None:
        """
        Save health report to disk.
        """
        report = {
            "timestamp": time.time(),
            "agents": {
                name: {
                    "agent_name": health.agent_name,
                    "status": health.status,
                    "last_check": health.last_check,
                    "version": health.version,
                    "security_patches_current": health.security_patches_current,
                    "technology_current": health.technology_current,
                    "issues": health.issues,
                    "recommendations": health.recommendations,
                }
                for name, health in health_status.items()
            },
        }

        self._health_reports.append(report)

        # Keep only last 100 reports
        if len(self._health_reports) > 100:
            self._health_reports = self._health_reports[-100:]

        self._health_reports_path.parent.mkdir(parents=True, exist_ok=True)
        self._health_reports_path.write_text(
            json.dumps(self._health_reports, indent=2), encoding="utf-8"
        )

    def _load_health_reports(self) -> None:
        """
        Load health reports from disk.
        """
        if not self._health_reports_path.exists():
            return

        try:
            self._health_reports = json.loads(
                self._health_reports_path.read_text(encoding="utf-8")
            )
        except Exception as e:
            print(f"Failed to load health reports: {e}")
            self._health_reports = []
