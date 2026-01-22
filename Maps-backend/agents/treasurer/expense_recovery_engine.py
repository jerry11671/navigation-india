"""
CFO Expense Recovery Engine
Prioritizes expense recovery before profit collection
"""

import asyncio
from decimal import Decimal
from typing import Dict, Any
import redis.asyncio as redis


class ExpenseRecoveryEngine:
    """
    CFO's expense-first revenue allocation strategy
    
    Priority Order:
    1. Driver payout (80% of gross fare)
    2. Platform expense recovery (actual costs)
    3. Profit (only after expenses covered)
    
    Ensures platform sustainability by recovering costs first
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client

    async def allocate_revenue(
        self,
        ride_id: str,
        gross_fare: Decimal,
        driver_earnings: Decimal,
        ride_data: Dict[str, Any],
    ) -> Dict[str, Decimal]:
        """
        Allocate ride revenue with expense-first strategy
        
        Returns: {
            "driver_payout": Decimal,
            "expense_recovery": Decimal,
            "profit": Decimal,
            "expense_recovery_rate": float
        }
        """
        # Calculate actual platform expenses for this ride
        platform_expenses = await self.calculate_ride_expenses(ride_data)
        
        # Available for platform after driver payout
        available_for_platform = gross_fare - driver_earnings
        
        # Priority 1: Recover expenses (up to available amount)
        expense_recovery = min(platform_expenses, available_for_platform)
        
        # Priority 2: Profit (only after expenses recovered)
        profit = available_for_platform - expense_recovery
        
        # Track expense recovery
        recovery_rate = float(expense_recovery / platform_expenses) if platform_expenses > 0 else 1.0
        
        # Store allocation
        allocation = {
            "driver_payout": driver_earnings,
            "expense_recovery": expense_recovery,
            "profit": profit,
            "expense_recovery_rate": recovery_rate,
            "total_expenses": platform_expenses,
        }
        
        # Track in Redis for CFO reporting
        await self._track_expense_recovery(ride_id, allocation)
        
        # Alert if recovery rate low
        if recovery_rate < 0.8:
            await self._alert_cfo_low_recovery(ride_id, recovery_rate)
        
        return allocation

    async def calculate_ride_expenses(self, ride_data: Dict[str, Any]) -> Decimal:
        """
        Calculate actual platform expenses for ride
        
        Includes:
        - Razorpay fee (0.6% for UPI, 1.5% for cards)
        - Redis operations (~10 commands per ride)
        - Database queries (~5 queries per ride)
        - Storage (invoice PDF)
        - API calls (maps, notifications)
        - Processing (compute time)
        """
        gross_fare = Decimal(str(ride_data.get("total_fare", 0)))
        payment_method = ride_data.get("payment_method", "UPI")
        
        # Razorpay fee (biggest expense)
        if payment_method == "UPI":
            razorpay_fee = gross_fare * Decimal("0.006")  # 0.6%
        else:
            razorpay_fee = gross_fare * Decimal("0.015")  # 1.5%
        
        # Infrastructure costs (per ride)
        redis_cost = Decimal("0.0001")  # ~10 commands
        database_cost = Decimal("0.0005")  # ~5 queries
        storage_cost = Decimal("0.0001")  # Invoice PDF
        processing_cost = Decimal("0.001")  # Compute
        
        # Total expenses
        total_expenses = (
            razorpay_fee +
            redis_cost +
            database_cost +
            storage_cost +
            processing_cost
        )
        
        return total_expenses

    async def _track_expense_recovery(self, ride_id: str, allocation: Dict[str, Any]):
        """Track expense recovery in Redis for CFO reporting"""
        # Daily aggregates
        await self.redis.hincrby("daily:expenses:total", "amount", int(allocation["total_expenses"] * 100))
        await self.redis.hincrby("daily:expenses:recovered", "amount", int(allocation["expense_recovery"] * 100))
        await self.redis.hincrby("daily:profit", "amount", int(allocation["profit"] * 100))
        
        # Set TTL (2 days)
        await self.redis.expire("daily:expenses:total", 172800)
        await self.redis.expire("daily:expenses:recovered", 172800)
        await self.redis.expire("daily:profit", 172800)

    async def _alert_cfo_low_recovery(self, ride_id: str, recovery_rate: float):
        """Alert CFO if expense recovery is low"""
        alert = {
            "severity": "WARNING",
            "type": "LOW_EXPENSE_RECOVERY",
            "ride_id": ride_id,
            "recovery_rate": recovery_rate,
            "message": f"Expense recovery only {recovery_rate:.1%} for ride {ride_id}",
            "timestamp": time.time(),
        }
        
        await self.redis.lpush("cfo_alerts", json.dumps(alert))

    async def get_daily_expense_summary(self) -> Dict[str, Any]:
        """
        Get daily expense recovery summary for CFO
        
        Returns:
            - Total expenses incurred
            - Total expenses recovered
            - Recovery rate
            - Profit after expenses
        """
        total_expenses = int(await self.redis.hget("daily:expenses:total", "amount") or 0) / 100
        recovered = int(await self.redis.hget("daily:expenses:recovered", "amount") or 0) / 100
        profit = int(await self.redis.hget("daily:profit", "amount") or 0) / 100
        
        recovery_rate = recovered / total_expenses if total_expenses > 0 else 0
        
        return {
            "total_expenses": Decimal(str(total_expenses)),
            "expenses_recovered": Decimal(str(recovered)),
            "recovery_rate": recovery_rate,
            "profit_after_expenses": Decimal(str(profit)),
            "unrecovered_expenses": Decimal(str(total_expenses - recovered)),
        }
