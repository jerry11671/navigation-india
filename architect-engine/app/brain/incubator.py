from __future__ import annotations

import json
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig
from app.brain.netra import Netra, CompetitorProfile
from app.brain.dharma import Dharma
from app.brain.chanakya import Chanakya
from app.brain.strategic_ceo import StrategicCEO
from app.brain.compliance_engine import ComplianceEngine
from app.brain.agent_health_monitor import AgentHealthMonitor


class TaskCategory(str, Enum):
    EMPIRE_BUILDER = "EMPIRE_BUILDER"
    FINANCIAL_OPTIMIZATION = "FINANCIAL_OPTIMIZATION"
    POLITICAL_ENGINEERING = "POLITICAL_ENGINEERING"
    INFRASTRUCTURE_HAWK = "INFRASTRUCTURE_HAWK"


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    ANALYZING = "ANALYZING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    APPROVED = "APPROVED"
    EXECUTING = "EXECUTING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


@dataclass
class IncubatorTask:
    task_id: str
    title: str
    category: TaskCategory
    description: str
    status: TaskStatus
    priority: int
    estimated_value_usd: float
    risk_level: str
    created_at: float
    updated_at: float
    analysis: Optional[Dict[str, Any]] = None
    approval_request: Optional[Dict[str, Any]] = None
    execution_log: Optional[List[Dict[str, Any]]] = None


class Incubator:
    """
    Level 5/6 CEO Task Queue - Autonomous Empire Building
    
    The Architect picks one task per week, simulates it, and asks Admin Level 4:
    "I have prepared the 'Fuel Hedging' strategy. Potential savings: $40k. Execute?"
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._queue_path = base_dir / "incubator_queue.json"
        self._tasks: Dict[str, IncubatorTask] = {}
        
        # Bharat Protocol components
        self.netra = Netra(config=config)
        self.dharma = Dharma(config=config)
        self.chanakya = Chanakya(config=config)
        
        # Level 2100 CEO components
        self.strategic_ceo = StrategicCEO(config=config)
        self.compliance_engine = ComplianceEngine(config=config)
        self.agent_health_monitor = AgentHealthMonitor(config=config)
        
        self._load_queue()

    def initialize_default_tasks(self) -> None:
        """
        Initialize the 15 CEO-level autonomous tasks.
        """
        default_tasks = [
            # Category A: Empire Builder (Expansion)
            {
                "task_id": "ghost_fleet",
                "title": "Ghost Fleet Spin-off",
                "category": TaskCategory.EMPIRE_BUILDER,
                "description": "Detect that 40% of trunk space in sedan rides is empty. Negotiate API integration with Amazon Flex/local couriers to fill trunks with packages during passenger trips.",
                "priority": 8,
                "estimated_value_usd": 120000.0,
                "risk_level": "MEDIUM",
            },
            {
                "task_id": "real_estate_arbitrage",
                "title": "Real Estate Arbitrage",
                "category": TaskCategory.EMPIRE_BUILDER,
                "description": "Analyze drop-off heatmaps to identify 'High Traffic, Low Rent' zones. Auto-generate a lease proposal for a 'Dark Kitchen' or 'Driver Rest Stop' in that coordinate.",
                "priority": 7,
                "estimated_value_usd": 80000.0,
                "risk_level": "HIGH",
            },
            {
                "task_id": "rural_franchise",
                "title": "Rural Franchise Protocol",
                "category": TaskCategory.EMPIRE_BUILDER,
                "description": "Detect search traffic for 'Taxi' in a small town (e.g., Denton) where we don't operate. Create a localized Facebook Ad campaign seeking a 'City Manager' franchisee to run a Navigate node there.",
                "priority": 6,
                "estimated_value_usd": 50000.0,
                "risk_level": "MEDIUM",
            },
            {
                "task_id": "competitor_acquisition",
                "title": "Competitor Acquisition",
                "category": TaskCategory.EMPIRE_BUILDER,
                "description": "Monitor local courier companies with declining web traffic. Draft a 'Letter of Intent' to buy their customer list for pennies on the dollar.",
                "priority": 5,
                "estimated_value_usd": 30000.0,
                "risk_level": "LOW",
            },
            {
                "task_id": "event_prediction",
                "title": "Event Prediction & Pre-booking",
                "category": TaskCategory.EMPIRE_BUILDER,
                "description": "Scrape Ticketmaster API. Detect a 'Taylor Swift Concert' in 3 months. Pre-book 'Bus Partnerships' to shuttle fans, locking out competitors.",
                "priority": 9,
                "estimated_value_usd": 200000.0,
                "risk_level": "LOW",
            },
            # Category B: Financial Optimization
            {
                "task_id": "algorithmic_hedging",
                "title": "Algorithmic Fuel Hedging",
                "category": TaskCategory.FINANCIAL_OPTIMIZATION,
                "description": "Detect rising fuel prices. Buy 'Fuel Futures' (or bulk pre-paid gas cards) for the fleet to lock in lower opex for 6 months.",
                "priority": 10,
                "estimated_value_usd": 40000.0,
                "risk_level": "MEDIUM",
            },
            {
                "task_id": "insurance_negotiation",
                "title": "Dynamic Insurance Negotiation",
                "category": TaskCategory.FINANCIAL_OPTIMIZATION,
                "description": "Analyze fleet telemetry showing accident rates dropped 10%. Email the Insurance Carrier (Allstate/Geico) demanding a 5% premium reduction or we switch vendors.",
                "priority": 7,
                "estimated_value_usd": 25000.0,
                "risk_level": "LOW",
            },
            {
                "task_id": "credit_line_arbitrage",
                "title": "Credit Line Arbitrage",
                "category": TaskCategory.FINANCIAL_OPTIMIZATION,
                "description": "Monitor interest rates. Move idle cash from the 'Payout Wallet' (0% yield) to a 'Money Market Sweep' (4% yield) every night at 11:59 PM, withdrawing it at 6:00 AM.",
                "priority": 8,
                "estimated_value_usd": 15000.0,
                "risk_level": "LOW",
            },
            {
                "task_id": "tax_domicile_scouting",
                "title": "Tax Domicile Scouting",
                "category": TaskCategory.FINANCIAL_OPTIMIZATION,
                "description": "Monitor state tax legislation. If Texas proposes a 'Gig Tax,' simulate the cost of moving the legal HQ to Delaware vs. Wyoming.",
                "priority": 6,
                "estimated_value_usd": 100000.0,
                "risk_level": "HIGH",
            },
            # Category C: Political & Social Engineering
            {
                "task_id": "lobbying_automation",
                "title": "Lobbying Automation",
                "category": TaskCategory.POLITICAL_ENGINEERING,
                "description": "Detect an 'Anti-Gig Bill' filed in the City Council. Auto-email the top 500 highest-rated local drivers: 'City Hall wants to cut your earnings. Click here to send a pre-written email to your Councilman.'",
                "priority": 9,
                "estimated_value_usd": 500000.0,
                "risk_level": "HIGH",
            },
            {
                "task_id": "goodwill_offset",
                "title": "Goodwill Offset",
                "category": TaskCategory.POLITICAL_ENGINEERING,
                "description": "Detect a negative viral tweet about a driver. Immediately donate $1,000 to a local charity in that city and issue a press release about 'Community Commitment' to bury the bad news.",
                "priority": 7,
                "estimated_value_usd": 10000.0,
                "risk_level": "LOW",
            },
            {
                "task_id": "talent_headhunting",
                "title": "Talent Headhunting",
                "category": TaskCategory.POLITICAL_ENGINEERING,
                "description": "Scrape GitHub for developers contributing to open-source mapping tools. Send automated recruitment emails offering 'Level 3 Architect' roles.",
                "priority": 5,
                "estimated_value_usd": 0.0,
                "risk_level": "LOW",
            },
            # Category D: Infrastructure Hawk
            {
                "task_id": "supply_chain_preordering",
                "title": "Supply Chain Pre-Ordering",
                "category": TaskCategory.INFRASTRUCTURE_HAWK,
                "description": "Predict a heatwave in July. Bulk order 'Navigate Branded Water Bottles' in May (when cheap) to distribute to drivers in July (when morale is low).",
                "priority": 4,
                "estimated_value_usd": 5000.0,
                "risk_level": "LOW",
            },
            {
                "task_id": "cyber_defense_drill",
                "title": "Cyber-Defense Drill",
                "category": TaskCategory.INFRASTRUCTURE_HAWK,
                "description": "Hire a 'White Hat' hacker on Upwork to attempt to breach the Driver App. Auto-patch the vulnerabilities found.",
                "priority": 10,
                "estimated_value_usd": 0.0,
                "risk_level": "MEDIUM",
            },
            {
                "task_id": "cloud_cost_mercenary",
                "title": "Cloud Cost Mercenary",
                "category": TaskCategory.INFRASTRUCTURE_HAWK,
                "description": "Detect AWS costs rising. Spin up a parallel environment on DigitalOcean, test performance, and threaten to migrate if AWS doesn't give a 'Retention Discount.'",
                "priority": 6,
                "estimated_value_usd": 60000.0,
                "risk_level": "MEDIUM",
            },
        ]

        now = time.time()
        for task_data in default_tasks:
            task = IncubatorTask(
                task_id=task_data["task_id"],
                title=task_data["title"],
                category=task_data["category"],
                description=task_data["description"],
                status=TaskStatus.PENDING,
                priority=task_data["priority"],
                estimated_value_usd=task_data["estimated_value_usd"],
                risk_level=task_data["risk_level"],
                created_at=now,
                updated_at=now,
                execution_log=[],
            )
            self._tasks[task.task_id] = task

        self._save_queue()

    def get_next_task(self) -> Optional[IncubatorTask]:
        """
        Get the highest-priority pending task.
        """
        pending = [t for t in self._tasks.values() if t.status == TaskStatus.PENDING]
        if not pending:
            return None
        pending.sort(key=lambda t: t.priority, reverse=True)
        return pending[0]

    def update_task_status(
        self, *, task_id: str, status: TaskStatus, analysis: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Update task status and optionally attach analysis results.
        """
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self._tasks[task_id]
        self._tasks[task_id] = IncubatorTask(
            task_id=task.task_id,
            title=task.title,
            category=task.category,
            description=task.description,
            status=status,
            priority=task.priority,
            estimated_value_usd=task.estimated_value_usd,
            risk_level=task.risk_level,
            created_at=task.created_at,
            updated_at=time.time(),
            analysis=analysis or task.analysis,
            approval_request=task.approval_request,
            execution_log=task.execution_log,
        )
        self._save_queue()

    def request_approval(
        self, *, task_id: str, analysis: Dict[str, Any], estimated_savings: float
    ) -> Dict[str, Any]:
        """
        Generate an approval request for Admin Level 4.
        """
        if task_id not in self._tasks:
            raise ValueError(f"Task {task_id} not found")

        task = self._tasks[task_id]
        approval_request = {
            "task_id": task_id,
            "title": task.title,
            "category": task.category.value,
            "estimated_savings_usd": estimated_savings,
            "risk_level": task.risk_level,
            "analysis_summary": analysis.get("summary", ""),
            "requested_at": time.time(),
        }

        self._tasks[task_id] = IncubatorTask(
            task_id=task.task_id,
            title=task.title,
            category=task.category,
            description=task.description,
            status=TaskStatus.AWAITING_APPROVAL,
            priority=task.priority,
            estimated_value_usd=task.estimated_value_usd,
            risk_level=task.risk_level,
            created_at=task.created_at,
            updated_at=time.time(),
            analysis=analysis,
            approval_request=approval_request,
            execution_log=task.execution_log,
        )
        self._save_queue()
        return approval_request

    def get_all_tasks(self) -> List[IncubatorTask]:
        """
        Get all tasks in the queue.
        """
        return list(self._tasks.values())

    def get_task(self, task_id: str) -> Optional[IncubatorTask]:
        """
        Get a specific task by ID.
        """
        return self._tasks.get(task_id)

    def analyze_market_dynamics(self) -> Dict[str, Any]:
        """
        The CEO Loop - Analyze market using Bharat Protocol (Netra + Dharma + Chanakya).
        
        Workflow:
        1. Netra scans for new competitors
        2. Chanakya analyzes each competitor and recommends strategy
        3. Dharma validates that recommendations align with cultural values
        4. Returns comprehensive market intelligence report
        """
        report = {
            "timestamp": time.time(),
            "new_competitors": [],
            "strategic_recommendations": [],
            "cultural_alerts": [],
            "market_summary": "",
        }

        # Step 1: Netra - Detect new competitors
        print("🔍 Analyzing market dynamics with Bharat Protocol...")
        new_competitors = self.netra.scan_play_store()
        
        for competitor in new_competitors:
            report["new_competitors"].append({
                "name": competitor.name,
                "rank": competitor.rank,
                "rating": competitor.rating,
                "detected_at": competitor.detected_at,
            })
            
            # Step 2: Chanakya - Analyze and recommend strategy
            recommendation = self.chanakya.analyze_new_competitor(competitor=competitor)
            report["strategic_recommendations"].append({
                "competitor": competitor.name,
                "strategy": recommendation.strategy,
                "reasoning": recommendation.reasoning,
                "estimated_impact": recommendation.estimated_impact,
                "risk_level": recommendation.risk_level,
                "actions": recommendation.actions,
            })
            
            # Step 3: Dharma - Validate strategy aligns with cultural values
            validation = self.dharma.validate_decision({
                "type": "competitive_strategy",
                "competitor": competitor.name,
                "strategy": recommendation.strategy,
            })
            
            if not validation["approved"]:
                report["cultural_alerts"].append({
                    "competitor": competitor.name,
                    "alert": validation["reason"],
                    "alternative": validation["alternative"],
                })
            
            # Mark as known competitor
            self.netra.mark_as_known(competitor_name=competitor.name, profile=competitor)

        # Generate market summary
        if new_competitors:
            report["market_summary"] = f"Detected {len(new_competitors)} new competitors. Chanakya has analyzed each and provided strategic recommendations."
        else:
            report["market_summary"] = "No new competitors detected. Market is stable."

        return report

    def execute_with_chairman_approval(
        self, *, task_id: str, estimated_cost: float, roi_projection: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Execute a task that requires business funds.
        
        Level 2100 Rule: CEO NEVER spends money without chairman approval.
        """
        task = self.get_task(task_id)
        if not task:
            return {"ok": False, "error": "Task not found"}

        # Request chairman approval
        approval_request = self.strategic_ceo.request_chairman_approval(
            request_type="INCUBATOR_TASK",
            amount=estimated_cost,
            purpose=f"{task.title}: {task.description}",
            roi_projection=roi_projection,
            risk_assessment=task.risk_level,
        )

        return {
            "ok": True,
            "status": "AWAITING_CHAIRMAN_APPROVAL",
            "task_id": task_id,
            "approval_request_id": approval_request.request_id,
            "message": f"Funding request submitted to chairman. Amount: ₹{estimated_cost:,.0f}",
        }

    def handle_political_event(self, *, political_event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Handle political events with neutrality filter.
        
        CEO ignores politics unless strict regulatory compliance required.
        """
        filtered = self.strategic_ceo.filter_political_noise(political_event=political_event)
        
        if filtered is None:
            return {
                "action": "IGNORED",
                "reasoning": "Political event filtered out. CEO maintains political neutrality.",
            }
        
        # Regulatory compliance required
        if filtered["action"] == "COMPLIANCE_REVIEW":
            # Trigger autonomous compliance engine
            regulation = {
                "name": political_event.get("regulation_name", "Unknown Regulation"),
                "requirement": political_event.get("requirement", ""),
                "severity": "HIGH",
            }
            
            rule = self.compliance_engine.review_regulation(regulation=regulation)
            
            if rule and rule.auto_fixable:
                # Auto-deploy compliance fix
                fix = self.compliance_engine.auto_fix_compliance(rule_id=rule.rule_id)
                
                if fix and fix.deployed:
                    return {
                        "action": "AUTO_COMPLIANCE_DEPLOYED",
                        "regulation": rule.regulation_name,
                        "fix_description": fix.fix_description,
                        "file_path": fix.file_path,
                        "deployed_at": fix.deployed_at,
                        "message": "Compliance fix auto-deployed. Chairman notified.",
                    }
            
            return {
                "action": "COMPLIANCE_REVIEW_REQUIRED",
                "regulation": rule.regulation_name if rule else "Unknown",
                "message": "Compliance issue requires manual review.",
            }
        
        return filtered

    async def ensure_agents_healthy(self) -> Dict[str, Any]:
        """
        CEO ensures all agents are up-to-date with technology and security.
        
        Level 2100 Responsibility: Maintain agent health autonomously.
        """
        print("🏥 CEO: Running agent health check...")
        
        health_status = await self.agent_health_monitor.check_all_agents()
        
        unhealthy_agents = [
            name for name, health in health_status.items()
            if health.status != "HEALTHY"
        ]
        
        if unhealthy_agents:
            print(f"⚠️ CEO: {len(unhealthy_agents)} agents need attention")
            
            # Auto-update unhealthy agents
            for agent_name in unhealthy_agents:
                health = health_status[agent_name]
                
                if health.status == "NEEDS_UPDATE":
                    print(f"🔄 CEO: Auto-updating {agent_name}...")
                    success = await self.agent_health_monitor.auto_update_agent(agent_name)
                    
                    if success:
                        print(f"✅ CEO: {agent_name} updated successfully")
                    else:
                        print(f"❌ CEO: Failed to update {agent_name}. Manual intervention required.")
        
        else:
            print("✅ CEO: All agents healthy and up-to-date")
        
        return {
            "total_agents": len(health_status),
            "healthy": len([h for h in health_status.values() if h.status == "HEALTHY"]),
            "unhealthy": len(unhealthy_agents),
            "unhealthy_agents": unhealthy_agents,
            "health_status": {
                name: {
                    "status": health.status,
                    "security_current": health.security_patches_current,
                    "technology_current": health.technology_current,
                    "issues": health.issues,
                    "recommendations": health.recommendations,
                }
                for name, health in health_status.items()
            },
        }

    def _load_queue(self) -> None:
        """
        Load task queue from disk.
        """
        if not self._queue_path.exists():
            return

        try:
            data = json.loads(self._queue_path.read_text(encoding="utf-8"))
            for task_id, task_data in data.items():
                self._tasks[task_id] = IncubatorTask(
                    task_id=task_data["task_id"],
                    title=task_data["title"],
                    category=TaskCategory(task_data["category"]),
                    description=task_data["description"],
                    status=TaskStatus(task_data["status"]),
                    priority=task_data["priority"],
                    estimated_value_usd=task_data["estimated_value_usd"],
                    risk_level=task_data["risk_level"],
                    created_at=task_data["created_at"],
                    updated_at=task_data["updated_at"],
                    analysis=task_data.get("analysis"),
                    approval_request=task_data.get("approval_request"),
                    execution_log=task_data.get("execution_log", []),
                )
        except Exception as e:
            print(f"Failed to load incubator queue: {e}")

    def _save_queue(self) -> None:
        """
        Save task queue to disk.
        """
        data: Dict[str, Any] = {}
        for task_id, task in self._tasks.items():
            data[task_id] = {
                "task_id": task.task_id,
                "title": task.title,
                "category": task.category.value,
                "description": task.description,
                "status": task.status.value,
                "priority": task.priority,
                "estimated_value_usd": task.estimated_value_usd,
                "risk_level": task.risk_level,
                "created_at": task.created_at,
                "updated_at": task.updated_at,
                "analysis": task.analysis,
                "approval_request": task.approval_request,
                "execution_log": task.execution_log,
            }

        self._queue_path.parent.mkdir(parents=True, exist_ok=True)
        self._queue_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
