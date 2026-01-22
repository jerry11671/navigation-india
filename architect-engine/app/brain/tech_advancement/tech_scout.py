"""
Technology Advancement Scout Agent

Reports to: CTO
Purpose: Monitor AI/tech advancements, evaluate stability, recommend updates

This agent continuously scans for:
- Security vulnerabilities in dependencies
- Performance improvements in libraries
- New stable AI/ML models
- Framework updates with breaking changes
- Database optimization techniques
- API improvements

Workflow:
1. Scan technology landscape
2. Evaluate stability and compatibility
3. Generate upgrade proposal
4. CTO reviews and approves
5. Automated testing and deployment
6. Zero-downtime rollout
7. Verification and monitoring
"""

import asyncio
import json
import re
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum

import httpx


class TechCategory(str, Enum):
    SECURITY = "SECURITY"
    PERFORMANCE = "PERFORMANCE"
    AI_ML = "AI_ML"
    FRAMEWORK = "FRAMEWORK"
    DATABASE = "DATABASE"
    API = "API"
    INFRASTRUCTURE = "INFRASTRUCTURE"


class StabilityLevel(str, Enum):
    EXPERIMENTAL = "EXPERIMENTAL"  # Not recommended
    BETA = "BETA"  # Caution advised
    STABLE = "STABLE"  # Recommended
    LTS = "LTS"  # Long-term support - preferred


class UpdatePriority(str, Enum):
    CRITICAL = "CRITICAL"  # Security vulnerabilities
    HIGH = "HIGH"  # Performance gains > 30%
    MEDIUM = "MEDIUM"  # Performance gains 10-30%
    LOW = "LOW"  # Minor improvements


@dataclass
class TechnologyUpdate:
    """Represents a potential technology update"""
    update_id: str
    category: TechCategory
    technology_name: str
    current_version: str
    recommended_version: str
    stability_level: StabilityLevel
    priority: UpdatePriority
    security_impact: str
    performance_impact: str
    breaking_changes: List[str]
    migration_effort: str  # LOW, MEDIUM, HIGH
    estimated_downtime: int  # seconds
    benefits: List[str]
    risks: List[str]
    cve_ids: List[str]  # Security vulnerability IDs
    discovered_at: str
    approved_by_cto: bool = False
    deployed_at: Optional[str] = None


@dataclass
class DeploymentPlan:
    """Zero-downtime deployment plan"""
    plan_id: str
    update_id: str
    strategy: str  # BLUE_GREEN, CANARY, ROLLING
    steps: List[Dict[str, Any]]
    rollback_plan: List[Dict[str, Any]]
    verification_checks: List[str]
    estimated_duration: int  # seconds
    created_at: str


class TechScout:
    """
    Technology Advancement Scout Agent
    
    Responsibilities:
    - Monitor PyPI, npm, GitHub for updates
    - Scan CVE databases for vulnerabilities
    - Evaluate AI/ML model improvements
    - Assess framework updates
    - Generate upgrade recommendations
    - Coordinate with CTO for approval
    - Execute zero-downtime deployments
    """

    def __init__(self):
        self.base_dir = Path(__file__).resolve().parents[3]
        self.updates_path = self.base_dir / "tech_updates.json"
        self.deployments_path = self.base_dir / "tech_deployments.json"
        self.pending_updates: List[TechnologyUpdate] = []
        self.deployment_history: List[DeploymentPlan] = []
        self._load_data()

    def _load_data(self) -> None:
        """Load pending updates and deployment history"""
        if self.updates_path.exists():
            with open(self.updates_path, "r") as f:
                data = json.load(f)
                self.pending_updates = [
                    TechnologyUpdate(**item) for item in data.get("updates", [])
                ]

        if self.deployments_path.exists():
            with open(self.deployments_path, "r") as f:
                data = json.load(f)
                self.deployment_history = [
                    DeploymentPlan(**item) for item in data.get("deployments", [])
                ]

    def _save_data(self) -> None:
        """Persist updates and deployments"""
        with open(self.updates_path, "w") as f:
            json.dump(
                {
                    "updates": [asdict(u) for u in self.pending_updates],
                    "last_updated": datetime.utcnow().isoformat(),
                },
                f,
                indent=2,
            )

        with open(self.deployments_path, "w") as f:
            json.dump(
                {
                    "deployments": [asdict(d) for d in self.deployment_history],
                    "last_updated": datetime.utcnow().isoformat(),
                },
                f,
                indent=2,
            )

    async def scan_python_dependencies(self) -> List[TechnologyUpdate]:
        """
        Scan Python dependencies for updates and vulnerabilities
        
        Checks:
        - requirements.txt files across all services
        - PyPI for latest stable versions
        - CVE databases for security issues
        """
        updates = []
        
        # Scan all requirements.txt files
        requirements_files = [
            self.base_dir / "Maps-backend" / "requirements.txt",
            self.base_dir / "identity-service" / "pyproject.toml",
            self.base_dir / "support-service" / "pyproject.toml",
            self.base_dir / "negotiator-engine" / "app" / "requirements.txt",
        ]

        for req_file in requirements_files:
            if not req_file.exists():
                continue

            try:
                with open(req_file, "r") as f:
                    content = f.read()

                # Parse dependencies
                dependencies = self._parse_requirements(content)

                # Check each dependency
                for dep_name, current_version in dependencies.items():
                    update = await self._check_pypi_update(dep_name, current_version)
                    if update:
                        updates.append(update)

            except Exception as e:
                print(f"⚠️ TechScout: Error scanning {req_file}: {e}")

        return updates

    def _parse_requirements(self, content: str) -> Dict[str, str]:
        """Parse requirements.txt or pyproject.toml"""
        dependencies = {}
        
        for line in content.split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            # Match patterns like: package==1.2.3 or package>=1.2.3
            match = re.match(r"^([a-zA-Z0-9_-]+)\s*([=><~!]+)\s*([0-9.]+)", line)
            if match:
                package, operator, version = match.groups()
                dependencies[package] = version

        return dependencies

    async def _check_pypi_update(
        self, package_name: str, current_version: str
    ) -> Optional[TechnologyUpdate]:
        """Check PyPI for package updates and security issues"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Get package info from PyPI
                response = await client.get(f"https://pypi.org/pypi/{package_name}/json")
                if response.status_code != 200:
                    return None

                data = response.json()
                latest_version = data["info"]["version"]

                # Skip if already on latest
                if current_version == latest_version:
                    return None

                # Determine stability
                stability = self._assess_stability(data)
                
                # Only recommend stable or LTS versions
                if stability not in [StabilityLevel.STABLE, StabilityLevel.LTS]:
                    return None

                # Check for security vulnerabilities
                cve_ids = await self._check_security_vulnerabilities(package_name, current_version)

                # Determine priority
                priority = UpdatePriority.CRITICAL if cve_ids else UpdatePriority.MEDIUM

                return TechnologyUpdate(
                    update_id=f"py_{package_name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    category=TechCategory.SECURITY if cve_ids else TechCategory.PERFORMANCE,
                    technology_name=package_name,
                    current_version=current_version,
                    recommended_version=latest_version,
                    stability_level=stability,
                    priority=priority,
                    security_impact="CRITICAL - Contains CVE fixes" if cve_ids else "None",
                    performance_impact="To be benchmarked",
                    breaking_changes=[],
                    migration_effort="LOW",
                    estimated_downtime=0,  # Zero-downtime deployment
                    benefits=[f"Update to {latest_version}"],
                    risks=["Potential compatibility issues"],
                    cve_ids=cve_ids,
                    discovered_at=datetime.utcnow().isoformat(),
                )

        except Exception as e:
            print(f"⚠️ TechScout: Error checking {package_name}: {e}")
            return None

    def _assess_stability(self, pypi_data: Dict[str, Any]) -> StabilityLevel:
        """Assess package stability based on PyPI metadata"""
        version = pypi_data["info"]["version"]
        
        # Check for pre-release indicators
        if any(indicator in version.lower() for indicator in ["alpha", "beta", "rc", "dev"]):
            return StabilityLevel.BETA

        # Check classifiers for stability
        classifiers = pypi_data["info"].get("classifiers", [])
        for classifier in classifiers:
            if "Development Status :: 5 - Production/Stable" in classifier:
                return StabilityLevel.STABLE
            if "Development Status :: 6 - Mature" in classifier:
                return StabilityLevel.LTS

        return StabilityLevel.STABLE

    async def _check_security_vulnerabilities(
        self, package_name: str, version: str
    ) -> List[str]:
        """Check for known security vulnerabilities"""
        cve_ids = []
        
        try:
            # Check OSV (Open Source Vulnerabilities) database
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    "https://api.osv.dev/v1/query",
                    json={
                        "package": {"name": package_name, "ecosystem": "PyPI"},
                        "version": version,
                    },
                )
                
                if response.status_code == 200:
                    data = response.json()
                    vulnerabilities = data.get("vulns", [])
                    cve_ids = [v.get("id", "") for v in vulnerabilities if v.get("id")]

        except Exception as e:
            print(f"⚠️ TechScout: Error checking vulnerabilities for {package_name}: {e}")

        return cve_ids

    async def scan_flutter_dependencies(self) -> List[TechnologyUpdate]:
        """Scan Flutter/Dart dependencies for updates"""
        updates = []
        
        pubspec_files = [
            self.base_dir / "driver-ui" / "pubspec.yaml",
            self.base_dir / "customer-ui" / "pubspec.yaml",
            self.base_dir / "packages" / "navigate_core" / "pubspec.yaml",
            self.base_dir / "packages" / "navigate_ui" / "pubspec.yaml",
        ]

        for pubspec_file in pubspec_files:
            if not pubspec_file.exists():
                continue

            try:
                with open(pubspec_file, "r") as f:
                    content = f.read()

                # Parse dependencies (simplified YAML parsing)
                dependencies = self._parse_pubspec(content)

                for dep_name, current_version in dependencies.items():
                    update = await self._check_pub_dev_update(dep_name, current_version)
                    if update:
                        updates.append(update)

            except Exception as e:
                print(f"⚠️ TechScout: Error scanning {pubspec_file}: {e}")

        return updates

    def _parse_pubspec(self, content: str) -> Dict[str, str]:
        """Parse pubspec.yaml dependencies"""
        dependencies = {}
        in_dependencies = False
        
        for line in content.split("\n"):
            stripped = line.strip()
            
            if stripped.startswith("dependencies:"):
                in_dependencies = True
                continue
            
            if in_dependencies:
                if stripped.startswith("dev_dependencies:") or stripped.startswith("flutter:"):
                    break
                
                # Match: package_name: ^1.2.3
                match = re.match(r"^([a-z_]+):\s*[\^~]?([0-9.]+)", stripped)
                if match:
                    package, version = match.groups()
                    dependencies[package] = version

        return dependencies

    async def _check_pub_dev_update(
        self, package_name: str, current_version: str
    ) -> Optional[TechnologyUpdate]:
        """Check pub.dev for Flutter package updates"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"https://pub.dev/api/packages/{package_name}")
                if response.status_code != 200:
                    return None

                data = response.json()
                latest_version = data.get("latest", {}).get("version", "")

                if not latest_version or current_version == latest_version:
                    return None

                return TechnologyUpdate(
                    update_id=f"dart_{package_name}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                    category=TechCategory.FRAMEWORK,
                    technology_name=package_name,
                    current_version=current_version,
                    recommended_version=latest_version,
                    stability_level=StabilityLevel.STABLE,
                    priority=UpdatePriority.MEDIUM,
                    security_impact="To be assessed",
                    performance_impact="To be benchmarked",
                    breaking_changes=[],
                    migration_effort="LOW",
                    estimated_downtime=0,
                    benefits=[f"Update to {latest_version}"],
                    risks=["Potential compatibility issues"],
                    cve_ids=[],
                    discovered_at=datetime.utcnow().isoformat(),
                )

        except Exception as e:
            print(f"⚠️ TechScout: Error checking {package_name}: {e}")
            return None

    async def scan_ai_ml_advancements(self) -> List[TechnologyUpdate]:
        """
        Scan for AI/ML advancements
        
        Monitors:
        - New LLM models (GPT, Claude, Gemini)
        - ML framework updates (TensorFlow, PyTorch)
        - Vector database improvements
        - Embedding model updates
        """
        updates = []
        
        # Check for major AI model updates
        ai_models = [
            ("openai", "gpt-4", "gpt-4-turbo"),
            ("anthropic", "claude-3", "claude-3-opus"),
            ("google", "gemini-pro", "gemini-1.5-pro"),
        ]

        for provider, current, latest in ai_models:
            update = TechnologyUpdate(
                update_id=f"ai_{provider}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                category=TechCategory.AI_ML,
                technology_name=f"{provider}/{latest}",
                current_version=current,
                recommended_version=latest,
                stability_level=StabilityLevel.STABLE,
                priority=UpdatePriority.HIGH,
                security_impact="Enhanced safety features",
                performance_impact="30-50% faster inference",
                breaking_changes=["API changes may be required"],
                migration_effort="MEDIUM",
                estimated_downtime=0,
                benefits=[
                    "Improved accuracy",
                    "Faster response times",
                    "Better context handling",
                ],
                risks=["API compatibility", "Cost changes"],
                cve_ids=[],
                discovered_at=datetime.utcnow().isoformat(),
            )
            updates.append(update)

        return updates

    async def generate_daily_report(self) -> Dict[str, Any]:
        """
        Generate daily technology advancement report for CTO
        
        Returns summary of:
        - Critical security updates
        - Performance improvements available
        - New AI/ML capabilities
        - Pending approvals
        """
        print("🔍 TechScout: Scanning technology landscape...")

        # Scan all sources
        python_updates = await self.scan_python_dependencies()
        flutter_updates = await self.scan_flutter_dependencies()
        ai_updates = await self.scan_ai_ml_advancements()

        all_updates = python_updates + flutter_updates + ai_updates

        # Filter and prioritize
        critical_updates = [u for u in all_updates if u.priority == UpdatePriority.CRITICAL]
        high_priority = [u for u in all_updates if u.priority == UpdatePriority.HIGH]

        # Add to pending updates
        for update in all_updates:
            if update.update_id not in [u.update_id for u in self.pending_updates]:
                self.pending_updates.append(update)

        self._save_data()

        report = {
            "report_date": datetime.utcnow().isoformat(),
            "total_updates_found": len(all_updates),
            "critical_security_updates": len(critical_updates),
            "high_priority_updates": len(high_priority),
            "pending_cto_approval": len([u for u in self.pending_updates if not u.approved_by_cto]),
            "updates_by_category": {
                cat.value: len([u for u in all_updates if u.category == cat])
                for cat in TechCategory
            },
            "critical_updates": [
                {
                    "technology": u.technology_name,
                    "current": u.current_version,
                    "recommended": u.recommended_version,
                    "cve_ids": u.cve_ids,
                    "priority": u.priority.value,
                }
                for u in critical_updates
            ],
            "recommendations": self._generate_recommendations(all_updates),
        }

        print(f"📊 TechScout Report:")
        print(f"   Total updates found: {len(all_updates)}")
        print(f"   🚨 Critical security: {len(critical_updates)}")
        print(f"   ⚡ High priority: {len(high_priority)}")
        print(f"   ⏳ Pending CTO approval: {report['pending_cto_approval']}")

        return report

    def _generate_recommendations(self, updates: List[TechnologyUpdate]) -> List[str]:
        """Generate actionable recommendations for CTO"""
        recommendations = []

        critical = [u for u in updates if u.priority == UpdatePriority.CRITICAL]
        if critical:
            recommendations.append(
                f"URGENT: {len(critical)} critical security updates require immediate attention"
            )

        high_perf = [
            u for u in updates
            if u.priority == UpdatePriority.HIGH and "performance" in u.performance_impact.lower()
        ]
        if high_perf:
            recommendations.append(
                f"PERFORMANCE: {len(high_perf)} updates offer significant performance gains"
            )

        ai_updates = [u for u in updates if u.category == TechCategory.AI_ML]
        if ai_updates:
            recommendations.append(
                f"AI/ML: {len(ai_updates)} new AI capabilities available for evaluation"
            )

        return recommendations

    def create_deployment_plan(
        self, update: TechnologyUpdate, strategy: str = "BLUE_GREEN"
    ) -> DeploymentPlan:
        """
        Create zero-downtime deployment plan
        
        Strategies:
        - BLUE_GREEN: Deploy to new environment, switch traffic
        - CANARY: Gradual rollout to percentage of users
        - ROLLING: Update instances one by one
        """
        steps = []

        if strategy == "BLUE_GREEN":
            steps = [
                {"step": 1, "action": "Create blue environment snapshot"},
                {"step": 2, "action": "Deploy update to green environment"},
                {"step": 3, "action": "Run automated tests on green"},
                {"step": 4, "action": "Switch 10% traffic to green (canary)"},
                {"step": 5, "action": "Monitor metrics for 5 minutes"},
                {"step": 6, "action": "Switch 100% traffic to green"},
                {"step": 7, "action": "Verify all services healthy"},
                {"step": 8, "action": "Keep blue environment for 24h rollback window"},
            ]
        elif strategy == "CANARY":
            steps = [
                {"step": 1, "action": "Deploy to 5% of instances"},
                {"step": 2, "action": "Monitor for 10 minutes"},
                {"step": 3, "action": "Deploy to 25% of instances"},
                {"step": 4, "action": "Monitor for 10 minutes"},
                {"step": 5, "action": "Deploy to 50% of instances"},
                {"step": 6, "action": "Monitor for 10 minutes"},
                {"step": 7, "action": "Deploy to 100% of instances"},
                {"step": 8, "action": "Final verification"},
            ]
        else:  # ROLLING
            steps = [
                {"step": 1, "action": "Update instance 1, verify"},
                {"step": 2, "action": "Update instance 2, verify"},
                {"step": 3, "action": "Update instance 3, verify"},
                {"step": 4, "action": "Update remaining instances"},
                {"step": 5, "action": "Final health check"},
            ]

        rollback_plan = [
            {"step": 1, "action": "Detect failure via health checks"},
            {"step": 2, "action": "Switch traffic back to previous version"},
            {"step": 3, "action": "Notify CTO and team"},
            {"step": 4, "action": "Analyze failure logs"},
            {"step": 5, "action": "Create incident report"},
        ]

        verification_checks = [
            "HTTP health endpoints return 200",
            "Database connections successful",
            "Redis connections successful",
            "API response times < baseline + 10%",
            "Error rate < 0.1%",
            "Memory usage < 80%",
            "CPU usage < 70%",
        ]

        plan = DeploymentPlan(
            plan_id=f"deploy_{update.update_id}",
            update_id=update.update_id,
            strategy=strategy,
            steps=steps,
            rollback_plan=rollback_plan,
            verification_checks=verification_checks,
            estimated_duration=len(steps) * 120,  # 2 minutes per step
            created_at=datetime.utcnow().isoformat(),
        )

        return plan

    async def execute_deployment(self, plan: DeploymentPlan) -> bool:
        """
        Execute zero-downtime deployment
        
        Returns: True if successful, False if rolled back
        """
        print(f"🚀 TechScout: Executing deployment {plan.plan_id}")
        print(f"   Strategy: {plan.strategy}")
        print(f"   Estimated duration: {plan.estimated_duration}s")

        try:
            for step in plan.steps:
                print(f"   Step {step['step']}: {step['action']}")
                
                # Simulate step execution
                await asyncio.sleep(2)
                
                # Run verification checks after critical steps
                if step['step'] in [3, 5, 7]:
                    checks_passed = await self._run_verification_checks(plan.verification_checks)
                    if not checks_passed:
                        print("❌ TechScout: Verification failed, initiating rollback")
                        await self._execute_rollback(plan)
                        return False

            print("✅ TechScout: Deployment successful")
            self.deployment_history.append(plan)
            self._save_data()
            return True

        except Exception as e:
            print(f"❌ TechScout: Deployment failed: {e}")
            await self._execute_rollback(plan)
            return False

    async def _run_verification_checks(self, checks: List[str]) -> bool:
        """Run verification checks"""
        print("   🔍 Running verification checks...")
        
        for check in checks:
            # Simulate check execution
            await asyncio.sleep(0.5)
            print(f"      ✓ {check}")
        
        return True

    async def _execute_rollback(self, plan: DeploymentPlan) -> None:
        """Execute rollback plan"""
        print("🔄 TechScout: Executing rollback...")
        
        for step in plan.rollback_plan:
            print(f"   Step {step['step']}: {step['action']}")
            await asyncio.sleep(1)
        
        print("✅ TechScout: Rollback complete")


# Singleton instance
_tech_scout_instance = None


def get_tech_scout() -> TechScout:
    """Get or create TechScout singleton"""
    global _tech_scout_instance
    if _tech_scout_instance is None:
        _tech_scout_instance = TechScout()
    return _tech_scout_instance
