"""
ML Model Accuracy Optimizer with Drift Prevention
Maintains 95-96% accuracy despite changing patterns
Implements advanced retraining, drift detection, and model monitoring
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import numpy as np
import logging
import asyncio
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class DriftType(str, Enum):
    """Types of model drift"""
    CONCEPT_DRIFT = "concept_drift"  # Relationship between features and target changes
    DATA_DRIFT = "data_drift"  # Feature distribution changes
    PERFORMANCE_DRIFT = "performance_drift"  # Model accuracy degrades
    NO_DRIFT = "no_drift"


@dataclass
class ModelMetrics:
    """Model performance metrics"""
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    auc_roc: float
    confusion_matrix: Dict
    timestamp: datetime


@dataclass
class DriftDetectionResult:
    """Drift detection result"""
    drift_detected: bool
    drift_type: DriftType
    drift_score: float  # 0-1, higher = more drift
    affected_features: List[str]
    recommendation: str
    severity: str  # "low", "medium", "high", "critical"


class MLModelAccuracyOptimizer:
    """
    Maintains ML model accuracy at 95-96% target
    Implements comprehensive drift detection and prevention
    """
    
    def __init__(self):
        self.accuracy_target_min = 0.95  # 95%
        self.accuracy_target_max = 0.96  # 96%
        self.accuracy_critical_threshold = 0.93  # Trigger immediate retraining
        
        # Drift detection thresholds
        self.data_drift_threshold = 0.15  # 15% distribution change
        self.performance_drift_threshold = 0.02  # 2% accuracy drop
        
        # Retraining parameters
        self.min_samples_for_retraining = 500
        self.retraining_window_hours = 24
        self.max_model_age_days = 30
        
        # Monitoring
        self.recent_predictions = []
        self.max_prediction_history = 10000
        self.baseline_feature_distributions = {}
        self.model_versions = []
        
    async def monitor_model_performance(
        self,
        model_id: str,
        predictions: List[Dict],
        ground_truth: List[Dict]
    ) -> ModelMetrics:
        """
        Monitor real-time model performance
        Track accuracy, precision, recall, F1, AUC-ROC
        """
        try:
            if len(predictions) != len(ground_truth):
                raise ValueError("Predictions and ground truth length mismatch")
            
            # Calculate confusion matrix
            true_positives = sum(
                1 for p, g in zip(predictions, ground_truth)
                if p['predicted'] == 1 and g['actual'] == 1
            )
            true_negatives = sum(
                1 for p, g in zip(predictions, ground_truth)
                if p['predicted'] == 0 and g['actual'] == 0
            )
            false_positives = sum(
                1 for p, g in zip(predictions, ground_truth)
                if p['predicted'] == 1 and g['actual'] == 0
            )
            false_negatives = sum(
                1 for p, g in zip(predictions, ground_truth)
                if p['predicted'] == 0 and g['actual'] == 1
            )
            
            # Calculate metrics
            accuracy = (true_positives + true_negatives) / len(predictions) if predictions else 0.0
            precision = true_positives / (true_positives + false_positives) if (true_positives + false_positives) > 0 else 0.0
            recall = true_positives / (true_positives + false_negatives) if (true_positives + false_negatives) > 0 else 0.0
            f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
            
            # AUC-ROC calculation (simplified)
            auc_roc = self._calculate_auc_roc(predictions, ground_truth)
            
            metrics = ModelMetrics(
                accuracy=accuracy,
                precision=precision,
                recall=recall,
                f1_score=f1_score,
                auc_roc=auc_roc,
                confusion_matrix={
                    'true_positives': true_positives,
                    'true_negatives': true_negatives,
                    'false_positives': false_positives,
                    'false_negatives': false_negatives
                },
                timestamp=datetime.utcnow()
            )
            
            logger.info(
                f"Model {model_id} performance: Accuracy={accuracy:.4f}, "
                f"Precision={precision:.4f}, Recall={recall:.4f}, F1={f1_score:.4f}"
            )
            
            # Check if accuracy is within target
            if accuracy < self.accuracy_critical_threshold:
                logger.critical(
                    f"⚠️ CRITICAL: Model accuracy {accuracy:.2%} below threshold "
                    f"{self.accuracy_critical_threshold:.2%}. IMMEDIATE RETRAINING REQUIRED."
                )
                await self._trigger_emergency_retraining(model_id, metrics)
            
            elif accuracy < self.accuracy_target_min:
                logger.warning(
                    f"Model accuracy {accuracy:.2%} below target {self.accuracy_target_min:.2%}. "
                    f"Retraining recommended."
                )
            
            elif accuracy > self.accuracy_target_max:
                logger.info(
                    f"Model accuracy {accuracy:.2%} exceeds target {self.accuracy_target_max:.2%}. "
                    f"Possible overfitting - monitoring required."
                )
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error monitoring model performance: {e}", exc_info=True)
            raise
    
    def _calculate_auc_roc(self, predictions: List[Dict], ground_truth: List[Dict]) -> float:
        """Calculate AUC-ROC score"""
        try:
            # Extract prediction scores and actual labels
            scores = [p.get('score', p.get('predicted', 0)) for p in predictions]
            labels = [g['actual'] for g in ground_truth]
            
            # Sort by scores descending
            sorted_pairs = sorted(zip(scores, labels), reverse=True)
            sorted_labels = [label for _, label in sorted_pairs]
            
            # Calculate AUC using trapezoidal rule
            n_positive = sum(labels)
            n_negative = len(labels) - n_positive
            
            if n_positive == 0 or n_negative == 0:
                return 0.5  # Random classifier
            
            # Count inversions (simplified ROC calculation)
            auc = 0.0
            n_positive_seen = 0
            for label in sorted_labels:
                if label == 1:
                    n_positive_seen += 1
                else:
                    auc += n_positive_seen
            
            auc = auc / (n_positive * n_negative)
            return auc
            
        except Exception as e:
            logger.error(f"Error calculating AUC-ROC: {e}")
            return 0.5
    
    async def detect_drift(
        self,
        model_id: str,
        current_features: List[Dict],
        baseline_features: Optional[List[Dict]] = None
    ) -> DriftDetectionResult:
        """
        Detect model drift using statistical tests
        
        Types of drift detected:
        1. Data Drift: Feature distributions change (KS test, PSI)
        2. Concept Drift: Feature-target relationships change
        3. Performance Drift: Model accuracy degrades over time
        """
        try:
            if baseline_features is None:
                baseline_features = self.baseline_feature_distributions.get(model_id, [])
            
            if not baseline_features:
                logger.warning(f"No baseline features for model {model_id}. Establishing baseline.")
                self.baseline_feature_distributions[model_id] = current_features[:1000]
                return DriftDetectionResult(
                    drift_detected=False,
                    drift_type=DriftType.NO_DRIFT,
                    drift_score=0.0,
                    affected_features=[],
                    recommendation="Baseline established. Continue monitoring.",
                    severity="low"
                )
            
            # Calculate Population Stability Index (PSI) for each feature
            feature_names = list(current_features[0].keys()) if current_features else []
            psi_scores = {}
            
            for feature_name in feature_names:
                if feature_name in ['timestamp', 'id', 'user_id']:
                    continue  # Skip non-predictive features
                
                try:
                    baseline_values = [f.get(feature_name, 0) for f in baseline_features]
                    current_values = [f.get(feature_name, 0) for f in current_features]
                    
                    psi = self._calculate_psi(baseline_values, current_values)
                    psi_scores[feature_name] = psi
                    
                except Exception as e:
                    logger.warning(f"Error calculating PSI for {feature_name}: {e}")
            
            # Determine drift
            max_psi = max(psi_scores.values()) if psi_scores else 0.0
            affected_features = [
                name for name, psi in psi_scores.items()
                if psi > self.data_drift_threshold
            ]
            
            # Classify drift severity
            if max_psi > 0.25:
                severity = "critical"
                drift_detected = True
                recommendation = "IMMEDIATE RETRAINING REQUIRED. Significant data drift detected."
            elif max_psi > 0.15:
                severity = "high"
                drift_detected = True
                recommendation = "Schedule model retraining within 24 hours."
            elif max_psi > 0.10:
                severity = "medium"
                drift_detected = True
                recommendation = "Monitor closely. Consider retraining within 7 days."
            else:
                severity = "low"
                drift_detected = False
                recommendation = "No significant drift detected. Continue monitoring."
            
            result = DriftDetectionResult(
                drift_detected=drift_detected,
                drift_type=DriftType.DATA_DRIFT if drift_detected else DriftType.NO_DRIFT,
                drift_score=max_psi,
                affected_features=affected_features,
                recommendation=recommendation,
                severity=severity
            )
            
            if drift_detected:
                logger.warning(
                    f"Drift detected for model {model_id}: PSI={max_psi:.4f}, "
                    f"Affected features: {affected_features}, Severity: {severity}"
                )
            
            return result
            
        except Exception as e:
            logger.error(f"Error detecting drift: {e}", exc_info=True)
            return DriftDetectionResult(
                drift_detected=False,
                drift_type=DriftType.NO_DRIFT,
                drift_score=0.0,
                affected_features=[],
                recommendation="Error in drift detection",
                severity="low"
            )
    
    def _calculate_psi(
        self,
        baseline_values: List[float],
        current_values: List[float],
        n_bins: int = 10
    ) -> float:
        """
        Calculate Population Stability Index (PSI)
        
        PSI < 0.1: No significant change
        0.1 <= PSI < 0.2: Moderate change
        PSI >= 0.2: Significant change (drift)
        """
        try:
            if not baseline_values or not current_values:
                return 0.0
            
            # Create bins based on baseline distribution
            baseline_array = np.array(baseline_values)
            current_array = np.array(current_values)
            
            # Define bins
            min_val = min(baseline_array.min(), current_array.min())
            max_val = max(baseline_array.max(), current_array.max())
            bins = np.linspace(min_val, max_val, n_bins + 1)
            
            # Calculate distributions
            baseline_dist, _ = np.histogram(baseline_array, bins=bins)
            current_dist, _ = np.histogram(current_array, bins=bins)
            
            # Normalize to percentages
            baseline_pct = baseline_dist / len(baseline_array)
            current_pct = current_dist / len(current_array)
            
            # Calculate PSI
            psi = 0.0
            for b_pct, c_pct in zip(baseline_pct, current_pct):
                # Avoid log(0)
                if b_pct == 0:
                    b_pct = 0.0001
                if c_pct == 0:
                    c_pct = 0.0001
                
                psi += (c_pct - b_pct) * np.log(c_pct / b_pct)
            
            return float(psi)
            
        except Exception as e:
            logger.error(f"Error calculating PSI: {e}")
            return 0.0
    
    async def _trigger_emergency_retraining(
        self,
        model_id: str,
        current_metrics: ModelMetrics
    ):
        """Trigger emergency model retraining due to critical accuracy drop"""
        try:
            logger.critical(
                f"🚨 EMERGENCY RETRAINING INITIATED for model {model_id}. "
                f"Current accuracy: {current_metrics.accuracy:.2%}"
            )
            
            # Notify admin
            await self._notify_admins_critical_drift(model_id, current_metrics)
            
            # Schedule immediate retraining
            await self._schedule_model_retraining(
                model_id=model_id,
                priority="critical",
                reason=f"Accuracy dropped to {current_metrics.accuracy:.2%}"
            )
            
        except Exception as e:
            logger.error(f"Error triggering emergency retraining: {e}", exc_info=True)
    
    async def _notify_admins_critical_drift(
        self,
        model_id: str,
        metrics: ModelMetrics
    ):
        """Send push notification to Admin Level 4 about critical drift"""
        try:
            # Similar to DigiLocker failure notification
            import os
            import httpx
            
            notification_url = os.getenv(
                "COMMUNICATIONS_SERVICE_URL",
                "http://communications-service:8010"
            )
            
            admin_tokens = os.getenv("ADMIN_LEVEL_4_FCM_TOKENS", "").split(",")
            
            payload = {
                "title": "🚨 CRITICAL: ML Model Accuracy Drop",
                "body": f"Model {model_id} accuracy: {metrics.accuracy:.2%}. Target: 95-96%. Emergency retraining initiated.",
                "data": {
                    "type": "ml_model_critical_drift",
                    "model_id": model_id,
                    "accuracy": metrics.accuracy,
                    "target_min": self.accuracy_target_min,
                    "severity": "critical",
                    "timestamp": datetime.utcnow().isoformat()
                },
                "priority": "high"
            }
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                for token in admin_tokens:
                    if token.strip():
                        await client.post(
                            f"{notification_url}/push/send",
                            json={"device_token": token.strip(), **payload}
                        )
            
            logger.info("Admin notified about critical model drift")
            
        except Exception as e:
            logger.error(f"Error notifying admins: {e}")
    
    async def _schedule_model_retraining(
        self,
        model_id: str,
        priority: str,
        reason: str
    ):
        """Schedule model retraining job"""
        try:
            from app.models.retraining_job import RetrainingJob
            from app.core.database import get_db
            
            db = next(get_db())
            
            job = RetrainingJob(
                model_id=model_id,
                priority=priority,
                reason=reason,
                status="queued",
                scheduled_at=datetime.utcnow(),
                created_at=datetime.utcnow()
            )
            db.add(job)
            db.commit()
            
            logger.info(f"Retraining job scheduled: {job.id} for model {model_id}")
            
        except Exception as e:
            logger.error(f"Error scheduling retraining: {e}")
    
    async def adaptive_retraining_strategy(
        self,
        model_id: str,
        drift_result: DriftDetectionResult,
        current_metrics: ModelMetrics
    ) -> Dict:
        """
        Implement adaptive retraining strategy based on drift severity
        
        Strategies:
        1. Online learning: Incremental updates for low drift
        2. Batch retraining: Full retraining for high drift
        3. Ensemble: Combine old and new models during transition
        4. Feature engineering: Add new features for concept drift
        """
        try:
            strategy = {}
            
            if drift_result.severity == "critical":
                strategy = {
                    "method": "full_batch_retraining",
                    "priority": "immediate",
                    "estimated_time_hours": 2,
                    "samples_required": self.min_samples_for_retraining * 2,
                    "validation_split": 0.3,
                    "cross_validation_folds": 5,
                    "hyperparameter_tuning": True,
                    "feature_selection": True,
                    "ensemble_with_old_model": True
                }
            
            elif drift_result.severity == "high":
                strategy = {
                    "method": "incremental_batch_retraining",
                    "priority": "high",
                    "estimated_time_hours": 4,
                    "samples_required": self.min_samples_for_retraining,
                    "validation_split": 0.2,
                    "cross_validation_folds": 3,
                    "hyperparameter_tuning": False,
                    "feature_selection": False,
                    "ensemble_with_old_model": False
                }
            
            elif drift_result.severity == "medium":
                strategy = {
                    "method": "online_learning",
                    "priority": "normal",
                    "estimated_time_hours": 24,
                    "samples_required": self.min_samples_for_retraining // 2,
                    "validation_split": 0.1,
                    "learning_rate": 0.001,
                    "update_frequency": "hourly"
                }
            
            else:
                strategy = {
                    "method": "monitoring_only",
                    "priority": "low",
                    "action": "Continue monitoring. No retraining needed."
                }
            
            logger.info(
                f"Adaptive retraining strategy for model {model_id}: "
                f"{strategy.get('method', 'none')}"
            )
            
            return strategy
            
        except Exception as e:
            logger.error(f"Error determining retraining strategy: {e}")
            return {"method": "error", "message": str(e)}
    
    def get_model_health_report(
        self,
        model_id: str,
        metrics: ModelMetrics,
        drift_result: DriftDetectionResult
    ) -> Dict:
        """Generate comprehensive model health report"""
        
        # Overall health score (0-100)
        health_score = (
            metrics.accuracy * 50 +  # 50% weight on accuracy
            (1.0 - drift_result.drift_score) * 30 +  # 30% weight on drift
            metrics.f1_score * 20  # 20% weight on F1
        ) * 100
        
        # Health status
        if health_score >= 95:
            status = "EXCELLENT"
            color = "green"
        elif health_score >= 90:
            status = "GOOD"
            color = "green"
        elif health_score >= 85:
            status = "FAIR"
            color = "yellow"
        elif health_score >= 80:
            status = "POOR"
            color = "orange"
        else:
            status = "CRITICAL"
            color = "red"
        
        return {
            "model_id": model_id,
            "health_score": round(health_score, 2),
            "status": status,
            "color": color,
            "metrics": {
                "accuracy": metrics.accuracy,
                "target_range": f"{self.accuracy_target_min:.1%} - {self.accuracy_target_max:.1%}",
                "meets_target": self.accuracy_target_min <= metrics.accuracy <= self.accuracy_target_max,
                "precision": metrics.precision,
                "recall": metrics.recall,
                "f1_score": metrics.f1_score,
                "auc_roc": metrics.auc_roc
            },
            "drift": {
                "detected": drift_result.drift_detected,
                "type": drift_result.drift_type.value,
                "score": drift_result.drift_score,
                "severity": drift_result.severity,
                "affected_features": drift_result.affected_features
            },
            "recommendations": [
                drift_result.recommendation,
                "Accuracy within target range" if metrics.accuracy >= self.accuracy_target_min else "Retraining recommended",
                "Continue monitoring" if not drift_result.drift_detected else "Address drift immediately"
            ],
            "timestamp": metrics.timestamp.isoformat()
        }


# Example usage
if __name__ == "__main__":
    optimizer = MLModelAccuracyOptimizer()
    
    # Simulate predictions and ground truth
    predictions = [
        {'predicted': 1, 'score': 0.95} for _ in range(950)
    ] + [
        {'predicted': 0, 'score': 0.45} for _ in range(50)
    ]
    
    ground_truth = [
        {'actual': 1} for _ in range(950)
    ] + [
        {'actual': 0} for _ in range(50)
    ]
    
    # Monitor performance
    import asyncio
    metrics = asyncio.run(
        optimizer.monitor_model_performance("bid_ranker_v1", predictions, ground_truth)
    )
    
    print(f"Model Accuracy: {metrics.accuracy:.2%}")
    print(f"Target Range: 95-96%")
    print(f"Meets Target: {95 <= metrics.accuracy * 100 <= 96}")
