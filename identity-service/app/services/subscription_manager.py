"""Subscription management service for multi-vehicle premium subscriptions"""
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.subscription import (
    DriverVehicle,
    VehicleSubscription,
    SubscriptionNotification,
    SubscriptionPaymentHistory,
    SubscriptionTier,
    SubscriptionStatus,
    BillingCycle,
    NotificationType,
)


class SubscriptionManager:
    """Manages vehicle subscriptions with auto-billing and expiration notifications"""

    PREMIUM_MONTHLY_PRICE = Decimal("299.00")  # INR per month
    PREMIUM_QUARTERLY_PRICE = Decimal("799.00")  # INR per quarter (10% discount)
    PREMIUM_YEARLY_PRICE = Decimal("2999.00")  # INR per year (16% discount)

    @staticmethod
    async def add_vehicle_for_driver(
        db: AsyncSession,
        driver_id: str,
        vehicle_id: str,
        plate_number: str,
        vehicle_type: str,
        manufacture_year: Optional[int] = None,
    ) -> DriverVehicle:
        """Add a new vehicle for a driver. Each vehicle starts with FREE tier."""
        vehicle = DriverVehicle(
            driver_id=driver_id,
            vehicle_id=vehicle_id,
            plate_number=plate_number.upper().strip(),
            vehicle_type=vehicle_type,
            manufacture_year=manufacture_year,
            is_active=True,
        )
        db.add(vehicle)

        # Create FREE subscription for the vehicle
        subscription = VehicleSubscription(
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            subscription_tier=SubscriptionTier.FREE.value,
            status=SubscriptionStatus.ACTIVE.value,
            billing_cycle=BillingCycle.MONTHLY.value,
            amount_inr=Decimal("0.00"),
            auto_renew=False,
            started_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(days=36500),  # ~100 years for FREE
        )
        db.add(subscription)

        await db.commit()
        await db.refresh(vehicle)
        return vehicle

    @staticmethod
    async def get_driver_vehicles(
        db: AsyncSession,
        driver_id: str,
        active_only: bool = True,
    ) -> List[DriverVehicle]:
        """Get all vehicles for a driver"""
        query = select(DriverVehicle).where(DriverVehicle.driver_id == driver_id)
        if active_only:
            query = query.where(DriverVehicle.is_active == True)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def upgrade_to_premium(
        db: AsyncSession,
        vehicle_id: str,
        driver_id: str,
        billing_cycle: BillingCycle,
        payment_id: str,
        auto_renew: bool = True,
    ) -> VehicleSubscription:
        """Upgrade a vehicle to PREMIUM subscription"""
        # Cancel any existing active subscription
        await SubscriptionManager._cancel_active_subscriptions(db, vehicle_id)

        # Determine price and duration
        if billing_cycle == BillingCycle.MONTHLY:
            amount = SubscriptionManager.PREMIUM_MONTHLY_PRICE
            duration_days = 30
        elif billing_cycle == BillingCycle.QUARTERLY:
            amount = SubscriptionManager.PREMIUM_QUARTERLY_PRICE
            duration_days = 90
        else:  # YEARLY
            amount = SubscriptionManager.PREMIUM_YEARLY_PRICE
            duration_days = 365

        now = datetime.utcnow()
        expires_at = now + timedelta(days=duration_days)
        next_billing = expires_at if auto_renew else None

        subscription = VehicleSubscription(
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            subscription_tier=SubscriptionTier.PREMIUM.value,
            status=SubscriptionStatus.ACTIVE.value,
            billing_cycle=billing_cycle.value,
            amount_inr=amount,
            auto_renew=auto_renew,
            started_at=now,
            expires_at=expires_at,
            last_payment_id=payment_id,
            last_payment_at=now,
            next_billing_date=next_billing,
        )
        db.add(subscription)

        # Record payment
        payment_record = SubscriptionPaymentHistory(
            subscription_id=subscription.id,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            payment_id=payment_id,
            amount_inr=amount,
            status="SUCCESS",
            billing_period_start=now,
            billing_period_end=expires_at,
            paid_at=now,
        )
        db.add(payment_record)

        await db.commit()
        await db.refresh(subscription)
        return subscription

    @staticmethod
    async def cancel_subscription(
        db: AsyncSession,
        vehicle_id: str,
        driver_id: str,
        reason: Optional[str] = None,
    ) -> bool:
        """
        Cancel auto-renewal for a subscription.
        
        IMPORTANT VALIDATIONS:
        - Subscription remains ACTIVE until expiry date (no refunds)
        - Once paid, driver gets full month/quarter/year regardless of cancellation
        - Only disables auto-renewal for next billing cycle
        - Expiration notification will be sent when subscription actually expires
        """
        query = select(VehicleSubscription).where(
            and_(
                VehicleSubscription.vehicle_id == vehicle_id,
                VehicleSubscription.driver_id == driver_id,
                VehicleSubscription.status == SubscriptionStatus.ACTIVE.value,
            )
        )
        result = await db.execute(query)
        subscription = result.scalar_one_or_none()

        if not subscription:
            return False

        # Validate: Cannot cancel FREE tier (nothing to cancel)
        if subscription.subscription_tier == SubscriptionTier.FREE.value:
            return False

        # Validate: Already cancelled
        if not subscription.auto_renew:
            return False

        # Calculate remaining days
        remaining_days = (subscription.expires_at - datetime.utcnow()).days
        
        # Disable auto-renewal (NO REFUND - subscription stays active)
        subscription.auto_renew = False
        subscription.cancelled_at = datetime.utcnow()
        subscription.cancellation_reason = reason or "User requested cancellation"
        subscription.next_billing_date = None

        # Send cancellation confirmation (NOT expiration warning)
        notification = SubscriptionNotification(
            subscription_id=subscription.id,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            notification_type=NotificationType.CANCELLED.value,
            days_until_expiry=remaining_days,
            message=(
                f"✓ Auto-renewal cancelled. Your premium subscription remains active until "
                f"{subscription.expires_at.strftime('%B %d, %Y')} ({remaining_days} days remaining). \n\n"
                f"NO REFUND: You have full access to premium features for the paid period. \n"
                f"You will receive an expiration notification when your subscription ends."
            ),
            sent_at=datetime.utcnow(),
        )
        db.add(notification)

        await db.commit()
        return True

    @staticmethod
    async def check_vehicle_premium_status(
        db: AsyncSession,
        vehicle_id: str,
    ) -> bool:
        """Check if a vehicle has active premium subscription"""
        query = select(VehicleSubscription).where(
            and_(
                VehicleSubscription.vehicle_id == vehicle_id,
                VehicleSubscription.status == SubscriptionStatus.ACTIVE.value,
                VehicleSubscription.subscription_tier == SubscriptionTier.PREMIUM.value,
                VehicleSubscription.expires_at > datetime.utcnow(),
            )
        )
        result = await db.execute(query)
        subscription = result.scalar_one_or_none()
        return subscription is not None

    @staticmethod
    async def get_expiring_subscriptions(
        db: AsyncSession,
        days_threshold: int = 7,
    ) -> List[VehicleSubscription]:
        """
        Get subscriptions expiring within threshold days.
        
        IMPORTANT: Only returns subscriptions with auto_renew=False.
        Subscriptions with auto_renew=True will be auto-billed, so no notification needed.
        """
        threshold_date = datetime.utcnow() + timedelta(days=days_threshold)
        query = select(VehicleSubscription).where(
            and_(
                VehicleSubscription.status == SubscriptionStatus.ACTIVE.value,
                VehicleSubscription.subscription_tier == SubscriptionTier.PREMIUM.value,
                VehicleSubscription.auto_renew == False,  # Only cancelled subscriptions
                VehicleSubscription.expires_at <= threshold_date,
                VehicleSubscription.expires_at > datetime.utcnow(),
            )
        )
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def send_expiration_notification(
        db: AsyncSession,
        subscription: VehicleSubscription,
        days_until_expiry: int,
    ) -> None:
        """
        Send expiration warning notification.
        
        IMPORTANT: Only sends if auto_renew is FALSE (cancelled by user).
        If auto_renew is TRUE, system will auto-bill and no warning needed.
        """
        # VALIDATION: Only send expiration warnings if auto-renew is cancelled
        if subscription.auto_renew:
            # Auto-renewal is active, no expiration warning needed
            # System will auto-bill before expiry
            return

        # Determine notification type and message based on days remaining
        if days_until_expiry >= 7:
            notif_type = NotificationType.EXPIRY_WARNING_7_DAYS
            message = (
                f"⚠️ Your premium subscription expires in {days_until_expiry} days. \n"
                f"Renew now to continue enjoying premium features like auto-bid!"
            )
        elif days_until_expiry >= 3:
            notif_type = NotificationType.EXPIRY_WARNING_3_DAYS
            message = (
                f"⚠️ Your premium subscription expires in {days_until_expiry} days. \n"
                f"Don't lose access to auto-bid and priority matching!"
            )
        elif days_until_expiry >= 1:
            notif_type = NotificationType.EXPIRY_WARNING_1_DAY
            message = (
                f"🚨 URGENT: Your premium subscription expires in {days_until_expiry} day(s). \n"
                f"Renew now to avoid losing premium features!"
            )
        else:
            notif_type = NotificationType.EXPIRED
            message = (
                "❌ Your premium subscription has expired. \n"
                "Upgrade to regain premium features like auto-bid."
            )

        notification = SubscriptionNotification(
            subscription_id=subscription.id,
            vehicle_id=subscription.vehicle_id,
            driver_id=subscription.driver_id,
            notification_type=notif_type.value,
            days_until_expiry=days_until_expiry,
            message=message,
            sent_at=datetime.utcnow(),
        )
        db.add(notification)

        subscription.notification_sent_at = datetime.utcnow()
        await db.commit()

    @staticmethod
    async def process_expired_subscriptions(db: AsyncSession) -> int:
        """Mark expired subscriptions as EXPIRED status"""
        query = select(VehicleSubscription).where(
            and_(
                VehicleSubscription.status == SubscriptionStatus.ACTIVE.value,
                VehicleSubscription.expires_at <= datetime.utcnow(),
            )
        )
        result = await db.execute(query)
        expired_subs = list(result.scalars().all())

        for sub in expired_subs:
            sub.status = SubscriptionStatus.EXPIRED.value
            
            # Send expiration notification
            notification = SubscriptionNotification(
                subscription_id=sub.id,
                vehicle_id=sub.vehicle_id,
                driver_id=sub.driver_id,
                notification_type=NotificationType.EXPIRED.value,
                days_until_expiry=0,
                message=f"Your premium subscription has expired. Upgrade to continue using premium features like auto-bid.",
                sent_at=datetime.utcnow(),
            )
            db.add(notification)

        await db.commit()
        return len(expired_subs)

    @staticmethod
    async def _cancel_active_subscriptions(db: AsyncSession, vehicle_id: str) -> None:
        """Internal: Cancel any active subscriptions for a vehicle"""
        query = select(VehicleSubscription).where(
            and_(
                VehicleSubscription.vehicle_id == vehicle_id,
                VehicleSubscription.status == SubscriptionStatus.ACTIVE.value,
            )
        )
        result = await db.execute(query)
        active_subs = list(result.scalars().all())

        for sub in active_subs:
            sub.status = SubscriptionStatus.CANCELLED.value
            sub.cancelled_at = datetime.utcnow()
            sub.auto_renew = False
