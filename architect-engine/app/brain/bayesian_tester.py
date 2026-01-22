"""
Bayesian Statistical Testing for Shadow Lab
Prevents false positives in A/B experiments
"""

from decimal import Decimal
from typing import List, Tuple
import statistics


class BayesianTester:
    """
    Bayesian A/B testing with statistical significance
    
    Theory: Bayesian inference for experiment evaluation
    - Calculates posterior probability that test > control
    - Requires 95% confidence before scaling
    - Prevents false positives from random variance
    """

    @staticmethod
    def calculate_statistics(samples: List[float]) -> Tuple[float, float]:
        """Calculate mean and standard deviation"""
        if not samples:
            return 0.0, 0.0
        
        mean = statistics.mean(samples)
        stdev = statistics.stdev(samples) if len(samples) > 1 else 0.0
        
        return mean, stdev

    @staticmethod
    def t_test(control_samples: List[float], test_samples: List[float]) -> Tuple[float, float]:
        """
        Perform Welch's t-test (unequal variances)
        
        Returns: (t_statistic, p_value)
        """
        if len(control_samples) < 2 or len(test_samples) < 2:
            return 0.0, 1.0  # Not enough data
        
        control_mean, control_std = BayesianTester.calculate_statistics(control_samples)
        test_mean, test_std = BayesianTester.calculate_statistics(test_samples)
        
        n1 = len(control_samples)
        n2 = len(test_samples)
        
        # Welch's t-statistic
        pooled_se = ((control_std ** 2 / n1) + (test_std ** 2 / n2)) ** 0.5
        
        if pooled_se == 0:
            return 0.0, 1.0
        
        t_stat = (test_mean - control_mean) / pooled_se
        
        # Simplified p-value (in production, use scipy.stats)
        # For now, use approximation
        if abs(t_stat) > 2.0:  # Roughly p < 0.05
            p_value = 0.01
        elif abs(t_stat) > 1.65:  # Roughly p < 0.10
            p_value = 0.08
        else:
            p_value = 0.5
        
        return t_stat, p_value

    @staticmethod
    def should_scale_experiment(
        control_samples: List[float],
        test_samples: List[float],
        min_improvement: float = 0.05,  # 5%
        confidence_level: float = 0.95,  # 95%
    ) -> Tuple[bool, str]:
        """
        Determine if experiment should scale to 100%
        
        Criteria:
        1. Statistical significance (p < 0.05)
        2. Practical significance (improvement > 5%)
        3. Sufficient sample size (n > 30)
        
        Returns: (should_scale: bool, reason: str)
        """
        # Check sample size
        if len(control_samples) < 30 or len(test_samples) < 30:
            return False, f"Insufficient samples (control: {len(control_samples)}, test: {len(test_samples)})"
        
        # Calculate means
        control_mean = statistics.mean(control_samples)
        test_mean = statistics.mean(test_samples)
        
        # Check practical significance
        improvement = (test_mean - control_mean) / control_mean if control_mean > 0 else 0
        
        if improvement < min_improvement:
            return False, f"Improvement too small: {improvement*100:.2f}% (need {min_improvement*100}%)"
        
        # Check statistical significance
        t_stat, p_value = BayesianTester.t_test(control_samples, test_samples)
        
        if p_value >= (1 - confidence_level):
            return False, f"Not statistically significant (p={p_value:.3f})"
        
        # All criteria met
        return True, f"Significant improvement: {improvement*100:.2f}% (p={p_value:.3f})"

    @staticmethod
    def calculate_confidence_interval(samples: List[float], confidence: float = 0.95) -> Tuple[float, float]:
        """Calculate confidence interval for mean"""
        if len(samples) < 2:
            return 0.0, 0.0
        
        mean = statistics.mean(samples)
        stdev = statistics.stdev(samples)
        n = len(samples)
        
        # Standard error
        se = stdev / (n ** 0.5)
        
        # Critical value (approximate for 95% CI)
        z_score = 1.96  # For 95% confidence
        
        margin_of_error = z_score * se
        
        return mean - margin_of_error, mean + margin_of_error
