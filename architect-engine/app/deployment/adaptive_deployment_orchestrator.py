"""
Adaptive Deployment Orchestrator with Alternative Solution Exploration

When primary deployment fails, explores alternatives instead of aborting:
1. Try different deployment strategy
2. Try different technology version
3. Try partial fix (subset of changes)
4. Try configuration-only change
5. Try gradual rollout with smaller percentage
"""

import asyncio
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional

from app.core.structured_logger import create_logger, LogCategory


class DeploymentStrategy(str, Enum):
    BLUE_GREEN = "BLUE_GREEN"
    CANARY = "CANARY"
    ROLLING = "ROLLING"
    FEATURE_FLAG = "FEATURE_FLAG"
    HOT_RELOAD = "HOT_RELOAD"


class FixType(str, Enum):
    FULL_DEPLOYMENT = "FULL_DEPLOYMENT"
    PARTIAL_FIX = "PARTIAL_FIX"
    CONFIG_ONLY = "CONFIG_ONLY"
    LIBRARY_UPDATE = "LIBRARY_UPDATE"
    ROLLBACK_THEN_FORWARD = "ROLLBACK_THEN_FORWARD"


@dataclass
class DeploymentAttempt:
    """Record of deployment attempt"""
    attempt_number: int
    strategy: DeploymentStrategy
    fix_type: FixType
    version: str
    success: bool
    metrics: Dict[str, Any]
    failure_reason: Optional[str]
    timestamp: float


class AdaptiveDeploymentOrchestrator:
    """
    Intelligent deployment orchestrator that explores alternatives on failure
    
    Instead of aborting on first failure:
    1. Analyzes why deployment failed
    2. Generates alternative approaches
    3. Tries alternatives in order of likelihood
    4. Learns from successes and failures
    5. Only escalates to Chairman after exhausting alternatives
    """

    def __init__(self):
        self.logger = create_logger("DeploymentOrchestrator", LogCategory.DEPLOYMENT)
        self.max_alternatives = 5
        self.attempt_history: List[DeploymentAttempt] = []

    async def deploy_with_alternatives(
        self,
        deployment_request: Dict[str, Any],
        tech_scout: Any,
        cto: Any,
    ) -> bool:
        """
        Deploy with automatic alternative exploration
        
        Returns: True if any alternative succeeded, False if all failed
        """
        issue = deployment_request.get("issue")
        component = deployment_request.get("component")
        
        self.logger.info(
            "Starting adaptive deployment",
            issue=issue,
            component=component
        )
        
        print(f"🚀 Adaptive Deployment: Fixing {component}")
        print(f"   Issue: {issue}")
        
        # Generate alternative solutions
        alternatives = await self._generate_alternatives(deployment_request, tech_scout)
        
        print(f"   Generated {len(alternatives)} alternative solutions")
        
        # Try each alternative
        for attempt_num, alternative in enumerate(alternatives, 1):
            print(f"\n📍 Attempt {attempt_num}/{len(alternatives)}")
            print(f"   Strategy: {alternative['strategy']}")
            print(f"   Fix type: {alternative['fix_type']}")
            print(f"   Description: {alternative['description']}")
            
            # Execute deployment
            success, metrics, failure_reason = await self._execute_deployment(
                alternative,
                cto
            )
            
            # Record attempt
            attempt = DeploymentAttempt(
                attempt_number=attempt_num,
                strategy=alternative["strategy"],
                fix_type=alternative["fix_type"],
                version=alternative.get("version", "unknown"),
                success=success,
                metrics=metrics,
                failure_reason=failure_reason,
                timestamp=time.time(),
            )
            self.attempt_history.append(attempt)
            
            if success:
                print(f"✅ Alternative {attempt_num} succeeded!")
                
                self.logger.info(
                    "Deployment successful",
                    attempt=attempt_num,
                    strategy=alternative["strategy"],
                    fix_type=alternative["fix_type"]
                )
                
                # Learn from success
                await self._learn_from_success(alternative, component, issue)
                
                return True
            else:
                print(f"❌ Alternative {attempt_num} failed: {failure_reason}")
                
                self.logger.warning(
                    "Deployment attempt failed",
                    attempt=attempt_num,
                    strategy=alternative["strategy"],
                    reason=failure_reason
                )
                
                # Continue to next alternative
                continue
        
        # All alternatives exhausted
        print(f"\n🚨 All {len(alternatives)} alternatives failed")
        
        self.logger.critical(
            "All deployment alternatives exhausted",
            total_attempts=len(alternatives),
            component=component,
            issue=issue
        )
        
        # Escalate to Chairman with full context
        await self._escalate_to_chairman(deployment_request, self.attempt_history)
        
        return False

    async def _generate_alternatives(
        self,
        deployment_request: Dict[str, Any],
        tech_scout: Any,
    ) -> List[Dict[str, Any]]:
        """
        Generate alternative solutions in order of likelihood
        
        Alternatives:
        1. Latest stable technology update (from TechScout)
        2. Previous stable version (rollback to known-good)
        3. Partial fix (subset of changes)
        4. Configuration-only change (no code deployment)
        5. Different deployment strategy
        """
        alternatives = []
        component = deployment_request.get("component")
        issue = deployment_request.get("issue")
        
        # Alternative 1: Latest stable technology update
        tech_update = await self._find_tech_update(component, tech_scout)
        if tech_update:
            alternatives.append({
                "strategy": DeploymentStrategy.BLUE_GREEN,
                "fix_type": FixType.LIBRARY_UPDATE,
                "description": f"Update {tech_update['technology']} to {tech_update['version']}",
                "version": tech_update["version"],
                "technology": tech_update["technology"],
            })
        
        # Alternative 2: Rollback to previous stable version
        alternatives.append({
            "strategy": DeploymentStrategy.BLUE_GREEN,
            "fix_type": FixType.ROLLBACK_THEN_FORWARD,
            "description": "Rollback to last known-good version, then apply minimal fix",
            "version": "previous_stable",
        })
        
        # Alternative 3: Partial fix (less aggressive)
        alternatives.append({
            "strategy": DeploymentStrategy.CANARY,
            "fix_type": FixType.PARTIAL_FIX,
            "description": "Apply partial fix (subset of changes) with canary testing",
            "version": "partial",
            "canary_percentage": 5,
        })
        
        # Alternative 4: Configuration-only change
        alternatives.append({
            "strategy": DeploymentStrategy.HOT_RELOAD,
            "fix_type": FixType.CONFIG_ONLY,
            "description": "Configuration change only (no code deployment)",
            "version": "config_only",
        })
        
        # Alternative 5: Feature flag (gradual rollout)
        alternatives.append({
            "strategy": DeploymentStrategy.FEATURE_FLAG,
            "fix_type": FixType.FULL_DEPLOYMENT,
            "description": "Deploy behind feature flag, enable for 1% users",
            "version": "feature_flagged",
            "rollout_percentage": 1,
        })
        
        return alternatives

    async def _execute_deployment(
        self,
        alternative: Dict[str, Any],
        cto: Any,
    ) -> tuple[bool, Dict[str, Any], Optional[str]]:
        """
        Execute deployment alternative
        
        Returns: (success: bool, metrics: dict, failure_reason: str)
        """
        strategy = alternative["strategy"]
        
        try:
            # Execute based on strategy
            if strategy == DeploymentStrategy.BLUE_GREEN:
                success = await self._deploy_blue_green(alternative, cto)
            elif strategy == DeploymentStrategy.CANARY:
                success = await self._deploy_canary(alternative, cto)
            elif strategy == DeploymentStrategy.ROLLING:
                success = await self._deploy_rolling(alternative, cto)
            elif strategy == DeploymentStrategy.FEATURE_FLAG:
                success = await self._deploy_feature_flag(alternative, cto)
            elif strategy == DeploymentStrategy.HOT_RELOAD:
                success = await self._deploy_hot_reload(alternative, cto)
            else:
                success = False
            
            # Collect metrics
            await asyncio.sleep(60)  # Wait 1 minute
            metrics = await self._collect_metrics()
            
            # Validate metrics
            if success and self._metrics_acceptable(metrics):
                return True, metrics, None
            else:
                failure_reason = self._analyze_failure(metrics)
                return False, metrics, failure_reason
                
        except Exception as e:
            return False, {}, str(e)

    async def _deploy_blue_green(self, alternative: Dict[str, Any], cto: Any) -> bool:
        """Execute blue-green deployment"""
        print("   Executing blue-green deployment...")
        # Placeholder - would integrate with actual blue-green system
        return True

    async def _deploy_canary(self, alternative: Dict[str, Any], cto: Any) -> bool:
        """Execute canary deployment"""
        print(f"   Executing canary deployment ({alternative.get('canary_percentage', 5)}%)...")
        # Placeholder - would integrate with actual canary system
        return True

    async def _deploy_rolling(self, alternative: Dict[str, Any], cto: Any) -> bool:
        """Execute rolling deployment"""
        print("   Executing rolling deployment...")
        # Placeholder
        return True

    async def _deploy_feature_flag(self, alternative: Dict[str, Any], cto: Any) -> bool:
        """Execute feature flag deployment"""
        print(f"   Deploying behind feature flag ({alternative.get('rollout_percentage', 1)}%)...")
        # Placeholder
        return True

    async def _deploy_hot_reload(self, alternative: Dict[str, Any], cto: Any) -> bool:
        """Execute hot-reload deployment"""
        print("   Executing hot-reload deployment...")
        # Placeholder
        return True

    async def _find_tech_update(self, component: str, tech_scout: Any) -> Optional[Dict[str, Any]]:
        """Find relevant technology update from TechScout"""
        if not tech_scout:
            return None
        
        for update in tech_scout.pending_updates:
            if component.lower() in update.technology_name.lower():
                return {
                    "technology": update.technology_name,
                    "version": update.recommended_version,
                    "priority": update.priority.value,
                }
        
        return None

    async def _collect_metrics(self) -> Dict[str, Any]:
        """Collect deployment metrics"""
        # Placeholder - would collect real metrics
        return {
            "error_rate": 0.001,
            "p95_latency": 150,
            "success_rate": 0.999,
            "cpu_usage": 0.45,
        }

    def _metrics_acceptable(self, metrics: Dict[str, Any]) -> bool:
        """Check if metrics are acceptable"""
        return (
            metrics.get("error_rate", 1.0) < 0.01 and
            metrics.get("success_rate", 0.0) > 0.99 and
            metrics.get("cpu_usage", 1.0) < 0.85
        )

    def _analyze_failure(self, metrics: Dict[str, Any]) -> str:
        """Analyze why deployment failed"""
        if metrics.get("error_rate", 0) > 0.01:
            return f"High error rate: {metrics['error_rate']:.2%}"
        elif metrics.get("success_rate", 1.0) < 0.99:
            return f"Low success rate: {metrics['success_rate']:.2%}"
        elif metrics.get("cpu_usage", 0) > 0.85:
            return f"High CPU usage: {metrics['cpu_usage']:.1%}"
        else:
            return "Metrics degraded"

    async def _learn_from_success(
        self,
        alternative: Dict[str, Any],
        component: str,
        issue: str,
    ):
        """
        Learn from successful alternative
        
        Tracks which alternatives work for which issues
        Improves future alternative generation
        """
        learning_key = f"deployment_learning:{component}:{issue}"
        learning_data = {
            "strategy": alternative["strategy"],
            "fix_type": alternative["fix_type"],
            "success_count": 1,
            "last_success": time.time(),
        }
        
        self.logger.info(
            "Learning from successful deployment",
            component=component,
            issue=issue,
            strategy=alternative["strategy"]
        )

    async def _escalate_to_chairman(
        self,
        deployment_request: Dict[str, Any],
        attempt_history: List[DeploymentAttempt],
    ):
        """
        Escalate to Chairman with full context of all attempts
        
        Provides:
        - Original issue
        - All alternatives tried
        - Why each failed
        - Metrics from each attempt
        - Recommended next steps
        """
        escalation = {
            "severity": "CRITICAL",
            "type": "DEPLOYMENT_ALTERNATIVES_EXHAUSTED",
            "component": deployment_request.get("component"),
            "issue": deployment_request.get("issue"),
            "total_attempts": len(attempt_history),
            "attempts": [
                {
                    "attempt": a.attempt_number,
                    "strategy": a.strategy,
                    "fix_type": a.fix_type,
                    "success": a.success,
                    "failure_reason": a.failure_reason,
                }
                for a in attempt_history
            ],
            "recommendation": "Manual investigation required - all automated alternatives failed",
            "timestamp": time.time(),
        }
        
        self.logger.critical(
            "Escalating to Chairman - all alternatives exhausted",
            component=deployment_request.get("component"),
            attempts=len(attempt_history)
        )
        
        print(f"\n🚨 ESCALATION TO CHAIRMAN:")
        print(f"   Component: {deployment_request.get('component')}")
        print(f"   Issue: {deployment_request.get('issue')}")
        print(f"   Attempts made: {len(attempt_history)}")
        print(f"   All automated alternatives failed")
        print(f"   Manual intervention required")
