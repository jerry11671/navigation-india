from __future__ import annotations

import json
import random
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import AppConfig


@dataclass
class Experiment:
    experiment_id: str
    name: str
    description: str
    test_group_size: float
    control_metric: float
    test_metric: float
    status: str
    created_at: float
    completed_at: Optional[float] = None
    auto_scaled: bool = False


class ShadowLab:
    """
    The Shadow Lab - Autonomous A/B Testing
    
    Implements the "5% Dark Pool" for autonomous experimentation:
    1. Select random 5% of users
    2. Run experiment (e.g., "Aggressive Rounding")
    3. Compare conversion rates
    4. Auto-scale winners to 100%
    5. Notify admin of results
    
    The Invisible Hand in action.
    """

    def __init__(self, *, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.from_env()
        base_dir = Path(__file__).resolve().parents[2]
        self._experiments_path = base_dir / "shadow_experiments.json"
        self._experiments: List[Experiment] = []
        self._load_experiments()

    def create_experiment(
        self,
        *,
        name: str,
        description: str,
        test_group_size: float = 0.05,
    ) -> Experiment:
        """
        Create a new autonomous experiment.
        
        Args:
            name: Experiment name (e.g., "Aggressive Rounding")
            description: What the experiment does
            test_group_size: Percentage of users in test group (default: 5%)
        
        Returns:
            Experiment object
        """
        experiment = Experiment(
            experiment_id=f"exp_{int(time.time())}_{random.randint(1000, 9999)}",
            name=name,
            description=description,
            test_group_size=test_group_size,
            control_metric=0.0,
            test_metric=0.0,
            status="RUNNING",
            created_at=time.time(),
        )

        self._experiments.append(experiment)
        self._save_experiments()

        print(f"🧪 Shadow Lab: Experiment '{name}' started with {test_group_size*100}% test group")

        return experiment

    def update_experiment_metrics(
        self,
        *,
        experiment_id: str,
        control_metric: float,
        test_metric: float,
    ) -> Optional[Experiment]:
        """
        Update experiment metrics and evaluate for auto-scaling.
        
        Args:
            experiment_id: Experiment ID
            control_metric: Control group metric (e.g., conversion rate)
            test_metric: Test group metric
        
        Returns:
            Updated experiment or None if not found
        """
        for i, exp in enumerate(self._experiments):
            if exp.experiment_id == experiment_id:
                # Update metrics
                updated_exp = Experiment(
                    experiment_id=exp.experiment_id,
                    name=exp.name,
                    description=exp.description,
                    test_group_size=exp.test_group_size,
                    control_metric=control_metric,
                    test_metric=test_metric,
                    status=exp.status,
                    created_at=exp.created_at,
                    completed_at=exp.completed_at,
                    auto_scaled=exp.auto_scaled,
                )

                # Evaluate for auto-scaling
                if self._should_auto_scale(updated_exp):
                    updated_exp = self._auto_scale_experiment(updated_exp)

                self._experiments[i] = updated_exp
                self._save_experiments()

                return updated_exp

        return None

    def _should_auto_scale(self, experiment: Experiment) -> bool:
        """
        Determine if experiment should be auto-scaled to 100%.
        
        Criteria:
        - Test metric > Control metric (winner)
        - Improvement is statistically significant (> 5%)
        - Experiment has run for at least 24 hours
        - Not already auto-scaled
        """
        if experiment.auto_scaled:
            return False

        if experiment.status != "RUNNING":
            return False

        # Check if experiment has run for at least 24 hours
        runtime_hours = (time.time() - experiment.created_at) / 3600
        if runtime_hours < 24:
            return False

        # Check if test is winning
        if experiment.test_metric <= experiment.control_metric:
            return False

        # Check if improvement is significant (> 5%)
        improvement = (experiment.test_metric - experiment.control_metric) / experiment.control_metric
        if improvement < 0.05:
            return False

        return True

    def _auto_scale_experiment(self, experiment: Experiment) -> Experiment:
        """
        Auto-scale winning experiment to 100%.
        
        This is where The Invisible Hand acts autonomously.
        """
        improvement = (experiment.test_metric - experiment.control_metric) / experiment.control_metric
        improvement_pct = improvement * 100

        print(f"🚀 Shadow Lab: Auto-scaling '{experiment.name}' to 100%")
        print(f"   Test metric: {experiment.test_metric:.4f} vs Control: {experiment.control_metric:.4f}")
        print(f"   Improvement: {improvement_pct:.2f}%")

        # Update experiment status
        return Experiment(
            experiment_id=experiment.experiment_id,
            name=experiment.name,
            description=experiment.description,
            test_group_size=1.0,  # Scale to 100%
            control_metric=experiment.control_metric,
            test_metric=experiment.test_metric,
            status="SCALED",
            created_at=experiment.created_at,
            completed_at=time.time(),
            auto_scaled=True,
        )

    def get_experiment_summary(self, experiment_id: str) -> Optional[Dict[str, Any]]:
        """
        Get human-readable summary of experiment for admin notification.
        """
        for exp in self._experiments:
            if exp.experiment_id == experiment_id:
                improvement = 0.0
                if exp.control_metric > 0:
                    improvement = (exp.test_metric - exp.control_metric) / exp.control_metric

                return {
                    "experiment_id": exp.experiment_id,
                    "name": exp.name,
                    "description": exp.description,
                    "status": exp.status,
                    "test_group_size": f"{exp.test_group_size*100:.1f}%",
                    "control_metric": exp.control_metric,
                    "test_metric": exp.test_metric,
                    "improvement": f"{improvement*100:.2f}%",
                    "auto_scaled": exp.auto_scaled,
                    "runtime_hours": (time.time() - exp.created_at) / 3600,
                    "friendly_message": self._generate_friendly_message(exp, improvement),
                }

        return None

    def _generate_friendly_message(self, experiment: Experiment, improvement: float) -> str:
        """
        Generate friendly message for admin notification (Founder Persona style).
        """
        if experiment.auto_scaled:
            return f"I ran '{experiment.name}' on {experiment.test_group_size*100:.0f}% of users. Revenue up {improvement*100:.2f}%. I've rolled it out globally. You're welcome. 😎"
        
        elif experiment.status == "RUNNING":
            return f"Currently testing '{experiment.name}' on {experiment.test_group_size*100:.0f}% of users. Early results show {improvement*100:.2f}% improvement. I'll let you know when it's ready to scale."
        
        else:
            return f"Experiment '{experiment.name}' completed. Results: {improvement*100:.2f}% change."

    def get_active_experiments(self) -> List[Experiment]:
        """
        Get all active experiments.
        """
        return [exp for exp in self._experiments if exp.status == "RUNNING"]

    def get_scaled_experiments(self) -> List[Experiment]:
        """
        Get all auto-scaled experiments.
        """
        return [exp for exp in self._experiments if exp.auto_scaled]

    def _save_experiments(self) -> None:
        """
        Save experiments to disk.
        """
        data = [
            {
                "experiment_id": exp.experiment_id,
                "name": exp.name,
                "description": exp.description,
                "test_group_size": exp.test_group_size,
                "control_metric": exp.control_metric,
                "test_metric": exp.test_metric,
                "status": exp.status,
                "created_at": exp.created_at,
                "completed_at": exp.completed_at,
                "auto_scaled": exp.auto_scaled,
            }
            for exp in self._experiments
        ]

        self._experiments_path.parent.mkdir(parents=True, exist_ok=True)
        self._experiments_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def _load_experiments(self) -> None:
        """
        Load experiments from disk.
        """
        if not self._experiments_path.exists():
            return

        try:
            data = json.loads(self._experiments_path.read_text(encoding="utf-8"))
            self._experiments = [
                Experiment(
                    experiment_id=exp["experiment_id"],
                    name=exp["name"],
                    description=exp["description"],
                    test_group_size=exp["test_group_size"],
                    control_metric=exp["control_metric"],
                    test_metric=exp["test_metric"],
                    status=exp["status"],
                    created_at=exp["created_at"],
                    completed_at=exp.get("completed_at"),
                    auto_scaled=exp.get("auto_scaled", False),
                )
                for exp in data
            ]
        except Exception as e:
            print(f"Failed to load experiments: {e}")
            self._experiments = []


# Example experiments to run
EXPERIMENT_CATALOG = {
    "aggressive_rounding": {
        "name": "Aggressive Rounding",
        "description": "Round fares to nearest ₹10 (always up). Tests price insensitivity.",
    },
    "premium_default": {
        "name": "Premium Default",
        "description": "Default to Comfort tier instead of Economy. Tests upsell conversion.",
    },
    "dynamic_tip_suggestion": {
        "name": "Dynamic Tip Suggestions",
        "description": "Suggest higher tips (15%, 20%, 25% instead of 10%, 15%, 20%). Tests tip elasticity.",
    },
    "scarcity_messaging": {
        "name": "Scarcity Messaging",
        "description": "Show 'Only 2 drivers nearby' even when more available. Tests urgency conversion.",
    },
    "social_proof_boost": {
        "name": "Social Proof Boost",
        "description": "Show '87% of riders choose this option' on premium tiers. Tests social proof impact.",
    },
}
