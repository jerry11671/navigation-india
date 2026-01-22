"""
Dynamic Commission Engine

Performance-based commission calculation with real-time adjustments.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional, Tuple


@dataclass
class DriverPerformanceMetrics:
    """Driver performance metrics for commission calculation."""
    acceptance_rate: float = 0.0  # 0.0 to 1.0
    rating: float = 0.0  # 0.0 to 5.0
    online_time_percent: float = 0.0  # 0.0 to 1.0 (utilization)
    cancellation_rate: float = 0.0  # 0.0 to 1.0
    complaints_per_100_rides: float = 0.0
    completed_rides_count: int = 0


@dataclass
class CommissionResult:
    """Result of dynamic commission calculation."""
    base_commission_percent: float
    final_commission_percent: float
    commission_amount_inr: float
    driver_payout_inr: float
    bonuses_applied: Dict[str, float]
    penalties_applied: Dict[str, float]
    total_adjustment_percent: float


class DynamicCommissionEngine:
    """
    Performance-based dynamic commission engine.
    
    Formula:
        final_commission = base_commission * (1 - bonuses) * (1 + penalties)
    
    Bonuses (reduce commission):
    - High acceptance rate: up to -20%
    - High rating: up to -15%
    - High utilization: up to -10%
    
    Penalties (increase commission):
    - High cancellation rate: +0.5% per 1%
    - Customer complaints: +2% per complaint per 100 rides
    """
    
    def __init__(
        self,
        base_commission_percent: float = 15.0,
        min_commission_percent: float = 0.0,
        max_commission_percent: float = 25.0,
    ):
        self.base_commission_percent = Decimal(str(base_commission_percent))
        self.min_commission_percent = Decimal(str(min_commission_percent))
        self.max_commission_percent = Decimal(str(max_commission_percent))
    
    def calculate_commission(
        self,
        gross_earnings_inr: float,
        metrics: DriverPerformanceMetrics,
        driver_tier: str = "BASIC",
    ) -> CommissionResult:
        """
        Calculate dynamic commission based on performance.
        
        Args:
            gross_earnings_inr: Driver's gross earnings
            metrics: Performance metrics
            driver_tier: Driver tier (BASIC/SILVER/GOLD)
            
        Returns:
            CommissionResult with breakdown
        """
        gross = Decimal(str(max(0.0, gross_earnings_inr)))
        
        # Base commission by tier
        if driver_tier.upper() == "GOLD":
            base_comm = Decimal("0.00")  # Gold drivers: 0% base
        elif driver_tier.upper() == "SILVER":
            base_comm = Decimal("10.00")
        else:
            base_comm = self.base_commission_percent
        
        # Calculate bonuses (reduce commission)
        bonuses = {}
        total_bonus = Decimal("0")
        
        # Acceptance rate bonus
        acceptance_bonus = self._calculate_acceptance_bonus(metrics.acceptance_rate)
        if acceptance_bonus > 0:
            bonuses["acceptance_rate"] = float(acceptance_bonus)
            total_bonus += acceptance_bonus
        
        # Rating bonus
        rating_bonus = self._calculate_rating_bonus(metrics.rating)
        if rating_bonus > 0:
            bonuses["rating"] = float(rating_bonus)
            total_bonus += rating_bonus
        
        # Utilization bonus
        utilization_bonus = self._calculate_utilization_bonus(metrics.online_time_percent)
        if utilization_bonus > 0:
            bonuses["utilization"] = float(utilization_bonus)
            total_bonus += utilization_bonus
        
        # Calculate penalties (increase commission)
        penalties = {}
        total_penalty = Decimal("0")
        
        # Cancellation penalty
        cancellation_penalty = self._calculate_cancellation_penalty(metrics.cancellation_rate)
        if cancellation_penalty > 0:
            penalties["cancellation"] = float(cancellation_penalty)
            total_penalty += cancellation_penalty
        
        # Complaint penalty
        complaint_penalty = self._calculate_complaint_penalty(metrics.complaints_per_100_rides)
        if complaint_penalty > 0:
            penalties["complaints"] = float(complaint_penalty)
            total_penalty += complaint_penalty
        
        # Apply adjustments
        commission_pct = base_comm * (Decimal("1") - total_bonus) * (Decimal("1") + total_penalty)
        
        # Clamp to bounds
        commission_pct = max(self.min_commission_percent, 
                            min(commission_pct, self.max_commission_percent))
        
        # Calculate amounts
        commission_amount = (gross * commission_pct) / Decimal("100")
        driver_payout = gross - commission_amount
        
        total_adjustment = commission_pct - base_comm
        
        return CommissionResult(
            base_commission_percent=float(base_comm),
            final_commission_percent=float(commission_pct.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            commission_amount_inr=float(commission_amount.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            driver_payout_inr=float(driver_payout.quantize(Decimal("0.01"), ROUND_HALF_UP)),
            bonuses_applied=bonuses,
            penalties_applied=penalties,
            total_adjustment_percent=float(total_adjustment.quantize(Decimal("0.01"), ROUND_HALF_UP)),
        )
    
    def _calculate_acceptance_bonus(self, acceptance_rate: float) -> Decimal:
        """Calculate acceptance rate bonus (0% to 20% commission reduction)."""
        rate = min(1.0, max(0.0, acceptance_rate))
        
        if rate >= 0.95:
            return Decimal("0.20")  # 20% reduction
        elif rate >= 0.90:
            return Decimal("0.15")
        elif rate >= 0.85:
            return Decimal("0.10")
        elif rate >= 0.80:
            return Decimal("0.05")
        else:
            return Decimal("0.00")
    
    def _calculate_rating_bonus(self, rating: float) -> Decimal:
        """Calculate rating bonus (0% to 15% commission reduction)."""
        rating = min(5.0, max(0.0, rating))
        
        if rating >= 4.9:
            return Decimal("0.15")  # 15% reduction
        elif rating >= 4.7:
            return Decimal("0.10")
        elif rating >= 4.5:
            return Decimal("0.05")
        else:
            return Decimal("0.00")
    
    def _calculate_utilization_bonus(self, online_time_percent: float) -> Decimal:
        """Calculate utilization bonus (0% to 10% commission reduction)."""
        util = min(1.0, max(0.0, online_time_percent))
        
        if util >= 0.80:
            return Decimal("0.10")  # 10% reduction
        elif util >= 0.60:
            return Decimal("0.05")
        else:
            return Decimal("0.00")
    
    def _calculate_cancellation_penalty(self, cancellation_rate: float) -> Decimal:
        """Calculate cancellation penalty (+0.5% per 1% cancellation)."""
        rate = min(1.0, max(0.0, cancellation_rate))
        
        # +0.5% commission per 1% cancellation rate
        penalty = Decimal(str(rate)) * Decimal("0.50")
        
        return penalty
    
    def _calculate_complaint_penalty(self, complaints_per_100: float) -> Decimal:
        """Calculate complaint penalty (+2% per complaint per 100 rides)."""
        complaints = max(0.0, complaints_per_100)
        
        # +2% commission per complaint per 100 rides
        penalty = Decimal(str(complaints)) * Decimal("0.02")
        
        return penalty


# Module-level instance
_commission_engine = DynamicCommissionEngine()


def calculate_dynamic_commission(
    gross_earnings_inr: float,
    acceptance_rate: float = 0.0,
    rating: float = 0.0,
    online_time_percent: float = 0.0,
    cancellation_rate: float = 0.0,
    complaints_per_100_rides: float = 0.0,
    completed_rides_count: int = 0,
    driver_tier: str = "BASIC",
) -> CommissionResult:
    """
    Module-level function for dynamic commission calculation.
    
    Returns:
        CommissionResult with performance-based adjustments
    """
    metrics = DriverPerformanceMetrics(
        acceptance_rate=acceptance_rate,
        rating=rating,
        online_time_percent=online_time_percent,
        cancellation_rate=cancellation_rate,
        complaints_per_100_rides=complaints_per_100_rides,
        completed_rides_count=completed_rides_count,
    )
    
    return _commission_engine.calculate_commission(
        gross_earnings_inr=gross_earnings_inr,
        metrics=metrics,
        driver_tier=driver_tier,
    )
