"""
Pro-Rata Subscription Billing Engine with Fixed 7th Billing Date
Handles subscription upgrades, downgrades, and partial month charges
"""

from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, date, timedelta
from typing import Dict, Optional, Tuple
from enum import Enum
import calendar
import logging

logger = logging.getLogger(__name__)


class SubscriptionAction(str, Enum):
    """Types of subscription changes"""
    UPGRADE = "upgrade"  # Moving to higher tier
    DOWNGRADE = "downgrade"  # Moving to lower tier
    NEW = "new"  # New subscription
    RENEWAL = "renewal"  # Auto-renewal


class BillingEngine:
    """
    Handles pro-rata billing calculations with fixed 7th billing date
    
    Business Rules:
    1. Billing date is always 7th of each month
    2. Upgrades: Charge pro-rata for old plan + full new plan, credit difference
    3. Downgrades: No refund, use current plan until end of cycle, then bill new plan
    4. Partial months: Calculate daily rate and charge for actual days
    5. Credits: Applied to next billing cycle
    """

    BILLING_DAY = 7  # Fixed 7th of every month

    def __init__(self):
        self.plan_prices = self._initialize_plan_prices()

    def _initialize_plan_prices(self) -> Dict:
        """Monthly subscription prices in INR"""
        return {
            # Driver Plans
            "driver_free": Decimal("0.00"),
            "driver_gold_premium": Decimal("250.00"),  # Per vehicle per year / 12
            "driver_platinum": Decimal("500.00"),  # Per vehicle per year / 12
            
            # Customer Plans
            "customer_basic": Decimal("0.00"),
            "customer_navigate_plus": Decimal("199.00"),
            "customer_navigate_premium": Decimal("499.00"),
            
            # Family Plans
            "customer_family": Decimal("699.00")
        }

    def get_next_billing_date(self, from_date: Optional[date] = None) -> date:
        """
        Calculate next billing date (7th of month)
        If today is after 7th, next billing is 7th of next month
        """
        ref_date = from_date or date.today()
        
        if ref_date.day < self.BILLING_DAY:
            # Before 7th this month, billing is 7th this month
            return date(ref_date.year, ref_date.month, self.BILLING_DAY)
        else:
            # After 7th, billing is 7th next month
            if ref_date.month == 12:
                return date(ref_date.year + 1, 1, self.BILLING_DAY)
            else:
                return date(ref_date.year, ref_date.month + 1, self.BILLING_DAY)

    def calculate_days_in_billing_cycle(self, start_date: date, end_date: date) -> int:
        """Calculate number of days in billing cycle"""
        return (end_date - start_date).days

    def calculate_daily_rate(self, plan_id: str) -> Decimal:
        """Calculate daily rate for a plan (monthly price / 30)"""
        monthly_price = self.plan_prices.get(plan_id, Decimal("0.00"))
        return (monthly_price / Decimal("30")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def calculate_prorata_charge(
        self,
        plan_id: str,
        start_date: date,
        end_date: date
    ) -> Decimal:
        """Calculate pro-rata charge for partial month"""
        daily_rate = self.calculate_daily_rate(plan_id)
        days = self.calculate_days_in_billing_cycle(start_date, end_date)
        
        prorata_amount = daily_rate * Decimal(days)
        return prorata_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def handle_upgrade(
        self,
        old_plan_id: str,
        new_plan_id: str,
        upgrade_date: date,
        current_billing_end: date
    ) -> Dict:
        """
        Handle subscription upgrade with credit system
        
        Process:
        1. Calculate remaining value of old plan
        2. Charge full price of new plan from next billing date
        3. Credit the remaining old plan value to new subscription
        4. Apply credit to reduce first payment of new plan
        
        Example:
        - User has Plus (₹199) subscription
        - 12 days into billing cycle (18 days remaining)
        - Upgrades to Premium (₹499)
        - Old plan remaining value: ₹199/30 * 18 = ₹119.40
        - New plan full charge: ₹499
        - Net charge: ₹499 - ₹119.40 = ₹379.60
        """
        try:
            # Calculate remaining days in current cycle
            remaining_days = self.calculate_days_in_billing_cycle(upgrade_date, current_billing_end)
            
            # Calculate credit from old plan (unused portion)
            old_daily_rate = self.calculate_daily_rate(old_plan_id)
            credit_amount = old_daily_rate * Decimal(remaining_days)
            credit_amount = credit_amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            # Full price of new plan
            new_plan_monthly = self.plan_prices[new_plan_id]

            # Calculate net charge (new plan - credit)
            net_charge = new_plan_monthly - credit_amount
            net_charge = max(net_charge, Decimal("0.00"))  # Never negative

            # Next billing date remains the same
            next_billing_date = current_billing_end

            logger.info(
                f"Upgrade: {old_plan_id} → {new_plan_id}, "
                f"Credit: ₹{credit_amount}, Net charge: ₹{net_charge}"
            )

            return {
                "action": SubscriptionAction.UPGRADE.value,
                "old_plan": old_plan_id,
                "new_plan": new_plan_id,
                "upgrade_date": upgrade_date.isoformat(),
                "charges": {
                    "old_plan_monthly": float(self.plan_prices[old_plan_id]),
                    "old_plan_credit": float(credit_amount),
                    "remaining_days": remaining_days,
                    "new_plan_monthly": float(new_plan_monthly),
                    "net_charge": float(net_charge)
                },
                "billing": {
                    "immediate_charge": float(net_charge),
                    "next_billing_date": next_billing_date.isoformat(),
                    "next_billing_amount": float(new_plan_monthly)
                },
                "activation": "immediate",
                "message": f"Upgraded to {new_plan_id}. Credit of ₹{credit_amount} applied. Net charge: ₹{net_charge}"
            }

        except Exception as e:
            logger.error(f"Error handling upgrade: {e}", exc_info=True)
            raise

    def handle_downgrade(
        self,
        old_plan_id: str,
        new_plan_id: str,
        downgrade_date: date,
        current_billing_end: date
    ) -> Dict:
        """
        Handle subscription downgrade with deferred activation
        
        Business Rule: NO REFUNDS on downgrades
        Process:
        1. User continues with current plan until end of billing cycle
        2. New lower plan activates on next billing date
        3. User is charged lower amount starting next billing cycle
        4. Immediate notification sent explaining when downgrade takes effect
        
        Example:
        - User has Premium (₹499) subscription
        - Downgrades to Plus (₹199) on 15th
        - Current cycle ends on 7th next month
        - Premium continues until 7th
        - Plus starts on 7th, charged ₹199
        - NO REFUND for remaining Premium days
        """
        try:
            # Calculate remaining days in current cycle
            remaining_days = self.calculate_days_in_billing_cycle(downgrade_date, current_billing_end)

            # Old plan continues, no refund
            old_plan_monthly = self.plan_prices[old_plan_id]
            new_plan_monthly = self.plan_prices[new_plan_id]

            # Downgrade takes effect on next billing date
            effective_date = current_billing_end
            next_billing_date = self.get_next_billing_date(effective_date)

            logger.info(
                f"Downgrade: {old_plan_id} → {new_plan_id}, "
                f"Effective: {effective_date}, No refund"
            )

            return {
                "action": SubscriptionAction.DOWNGRADE.value,
                "old_plan": old_plan_id,
                "new_plan": new_plan_id,
                "downgrade_requested_date": downgrade_date.isoformat(),
                "charges": {
                    "old_plan_monthly": float(old_plan_monthly),
                    "new_plan_monthly": float(new_plan_monthly),
                    "refund": 0.00,
                    "remaining_days_on_old_plan": remaining_days
                },
                "billing": {
                    "immediate_charge": 0.00,
                    "downgrade_effective_date": effective_date.isoformat(),
                    "next_billing_date": next_billing_date.isoformat(),
                    "next_billing_amount": float(new_plan_monthly)
                },
                "activation": "deferred",
                "message": (
                    f"Downgrade scheduled. You will continue to enjoy {old_plan_id} "
                    f"until {effective_date.strftime('%B %d, %Y')}. "
                    f"Starting {effective_date.strftime('%B %d')}, you will be billed "
                    f"₹{new_plan_monthly}/month for {new_plan_id}. No refund for current cycle."
                ),
                "notification": {
                    "title": "Subscription Downgrade Scheduled",
                    "body": f"Your {new_plan_id} will start on {effective_date.strftime('%B %d, %Y')}. Keep enjoying {old_plan_id} until then!",
                    "send_immediately": True,
                    "send_reminder_on": (effective_date - timedelta(days=1)).isoformat()  # Reminder 1 day before
                }
            }

        except Exception as e:
            logger.error(f"Error handling downgrade: {e}", exc_info=True)
            raise

    def handle_new_subscription(
        self,
        plan_id: str,
        start_date: Optional[date] = None
    ) -> Dict:
        """
        Handle new subscription with partial month charge
        
        Process:
        1. Calculate days from today to next 7th
        2. Charge pro-rata for partial month
        3. Full monthly charge from next billing cycle
        
        Example:
        - User subscribes on 20th to Plus (₹199)
        - Days until 7th next month: 17 days
        - Partial charge: ₹199/30 * 17 = ₹112.97
        - Next billing on 7th: ₹199
        """
        try:
            start = start_date or date.today()
            next_billing = self.get_next_billing_date(start)
            
            # Calculate days in partial month
            partial_days = self.calculate_days_in_billing_cycle(start, next_billing)
            
            # Calculate pro-rata charge
            partial_charge = self.calculate_prorata_charge(plan_id, start, next_billing)
            
            # Full monthly charge
            monthly_charge = self.plan_prices[plan_id]

            logger.info(
                f"New subscription: {plan_id}, "
                f"Start: {start}, Partial charge: ₹{partial_charge}"
            )

            return {
                "action": SubscriptionAction.NEW.value,
                "plan": plan_id,
                "start_date": start.isoformat(),
                "charges": {
                    "monthly_price": float(monthly_charge),
                    "partial_days": partial_days,
                    "partial_charge": float(partial_charge),
                    "daily_rate": float(self.calculate_daily_rate(plan_id))
                },
                "billing": {
                    "immediate_charge": float(partial_charge),
                    "first_billing_date": next_billing.isoformat(),
                    "first_full_charge": float(monthly_charge),
                    "billing_day": self.BILLING_DAY
                },
                "activation": "immediate",
                "message": f"Welcome! Partial charge for {partial_days} days: ₹{partial_charge}. Next billing on {next_billing.strftime('%B %d')}: ₹{monthly_charge}"
            }

        except Exception as e:
            logger.error(f"Error handling new subscription: {e}", exc_info=True)
            raise

    def validate_subscription_change(
        self,
        old_plan_id: str,
        new_plan_id: str
    ) -> Tuple[bool, str]:
        """Validate if subscription change is allowed"""
        
        # Check if plans exist
        if old_plan_id not in self.plan_prices:
            return False, f"Invalid old plan: {old_plan_id}"
        
        if new_plan_id not in self.plan_prices:
            return False, f"Invalid new plan: {new_plan_id}"
        
        # Cannot change to same plan
        if old_plan_id == new_plan_id:
            return False, "Cannot change to the same plan"
        
        # Cannot downgrade free plans
        if "free" in old_plan_id and "free" in new_plan_id:
            return False, "Cannot change between free plans"
        
        return True, "Valid change"

    def get_plan_tier(self, plan_id: str) -> int:
        """Get plan tier for comparison (higher number = better plan)"""
        tier_map = {
            "driver_free": 0,
            "driver_gold_premium": 1,
            "driver_platinum": 2,
            "customer_basic": 0,
            "customer_navigate_plus": 1,
            "customer_navigate_premium": 2,
            "customer_family": 3
        }
        return tier_map.get(plan_id, 0)


# Example usage
if __name__ == "__main__":
    engine = BillingEngine()
    
    print("=== Example 1: New Subscription (Partial Month) ===")
    result = engine.handle_new_subscription(
        plan_id="customer_navigate_plus",
        start_date=date(2026, 1, 20)  # Starting on 20th
    )
    print(f"Immediate charge: ₹{result['billing']['immediate_charge']}")
    print(f"Next billing: {result['billing']['first_billing_date']}")
    print()

    print("=== Example 2: Upgrade (with Credit) ===")
    result = engine.handle_upgrade(
        old_plan_id="customer_navigate_plus",
        new_plan_id="customer_navigate_premium",
        upgrade_date=date(2026, 1, 20),
        current_billing_end=date(2026, 2, 7)
    )
    print(f"Credit from old plan: ₹{result['charges']['old_plan_credit']}")
    print(f"Net charge: ₹{result['billing']['immediate_charge']}")
    print()

    print("=== Example 3: Downgrade (Deferred Activation) ===")
    result = engine.handle_downgrade(
        old_plan_id="customer_navigate_premium",
        new_plan_id="customer_navigate_plus",
        downgrade_date=date(2026, 1, 20),
        current_billing_end=date(2026, 2, 7)
    )
    print(f"Effective date: {result['billing']['downgrade_effective_date']}")
    print(f"Message: {result['message']}")
    print()
