"""
Real-time Offer Management Engine
Dynamic promo codes with ride requirements, cashback, and auto-expiry
"""
from decimal import Decimal
from typing import Optional, List, Dict, Any
import logging
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update

logger = logging.getLogger(__name__)


class OfferEngine:
    """
    Real-time offer management with:
    - Promo codes with ride requirements
    - Cashback calculation and crediting
    - Auto-expiry when limit reached
    - Consecutive ride tracking
    - Seamless real-time updates
    
    Examples:
    - "ASDCVB" - 5% cashback to wallet for 3 rides in 5 days
    - "NEWUSER20" - 4% cashback for next 5 consecutive rides
    - Total offer value capped at ₹2,00,000
    """
    
    async def create_offer(
        self,
        code: str,
        title: str,
        cashback_percentage: Decimal,
        required_rides: int,
        completion_days: Optional[int],
        total_cap: Decimal,
        consecutive: bool,
        target_user_type: str,
        valid_days: int,
        min_ride_value: Decimal,
        max_cashback_per_ride: Decimal,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Create new promotional offer"""
        from app.models.database import PromoOffer
        
        # Check if code exists
        query = select(PromoOffer).where(PromoOffer.code == code.upper())
        result = await db.execute(query)
        existing = result.scalar_one_or_none()
        
        if existing:
            raise ValueError(f"Promo code {code} already exists")
        
        valid_from = datetime.utcnow()
        valid_until = valid_from + timedelta(days=valid_days)
        
        offer = PromoOffer(
            code=code.upper(),
            title=title,
            offer_type='CASHBACK_PERCENTAGE',
            cashback_percentage=cashback_percentage,
            required_rides_count=required_rides,
            required_consecutive=consecutive,
            completion_days=completion_days,
            total_offer_cap=total_cap,
            total_redeemed=Decimal("0"),
            min_ride_value=min_ride_value,
            max_cashback_per_ride=max_cashback_per_ride,
            valid_from=valid_from,
            valid_until=valid_until,
            is_active=True,
            is_expired=False,
            target_user_type=target_user_type,
            metadata={
                'created_by': 'admin',
                'consecutive': consecutive
            }
        )
        
        db.add(offer)
        await db.commit()
        await db.refresh(offer)
        
        logger.info(
            f"Offer created: {code}, {cashback_percentage}% cashback, "
            f"{required_rides} rides, cap ₹{total_cap}"
        )
        
        return {
            "offer_id": str(offer.id),
            "code": offer.code,
            "cashback_percentage": float(cashback_percentage),
            "required_rides": required_rides,
            "total_cap": float(total_cap),
            "status": "ACTIVE"
        }
    
    async def apply_promo_code(
        self,
        user_id: str,
        promo_code: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Apply promo code to user account
        Validates eligibility and creates tracking record
        """
        from app.models.database import PromoOffer, UserPromoUsage
        
        # Get promo offer
        query = select(PromoOffer).where(
            and_(
                PromoOffer.code == promo_code.upper(),
                PromoOffer.is_active == True,
                PromoOffer.is_expired == False
            )
        )
        result = await db.execute(query)
        offer = result.scalar_one_or_none()
        
        if not offer:
            raise ValueError(f"Invalid or expired promo code: {promo_code}")
        
        # Check if offer is valid
        now = datetime.utcnow()
        if now < offer.valid_from or now > offer.valid_until:
            raise ValueError("Promo code has expired")
        
        # Check if offer cap reached
        if offer.total_redeemed >= offer.total_offer_cap:
            # Auto-expire offer
            offer.is_expired = True
            offer.is_active = False
            await db.commit()
            raise ValueError("Offer limit reached. Promo code expired.")
        
        # Check user eligibility
        usage_query = select(UserPromoUsage).where(
            and_(
                UserPromoUsage.user_id == user_id,
                UserPromoUsage.promo_id == offer.id
            )
        )
        result = await db.execute(usage_query)
        existing_usage = result.scalar_one_or_none()
        
        if existing_usage and existing_usage.status == 'COMPLETED':
            raise ValueError("You have already used this promo code")
        
        if existing_usage and existing_usage.status == 'ACTIVE':
            raise ValueError("Promo code already applied to your account")
        
        # Calculate expiry
        expires_at = None
        if offer.completion_days:
            expires_at = now + timedelta(days=offer.completion_days)
        
        # Create usage record
        usage = UserPromoUsage(
            user_id=user_id,
            promo_id=offer.id,
            activated_at=now,
            expires_at=expires_at,
            rides_completed=0,
            rides_required=offer.required_rides_count,
            consecutive_streak=0,
            status='ACTIVE',
            metadata={
                'code': offer.code,
                'cashback_pct': float(offer.cashback_percentage),
                'consecutive_required': offer.required_consecutive
            }
        )
        
        db.add(usage)
        await db.commit()
        await db.refresh(usage)
        
        logger.info(
            f"Promo code {promo_code} applied to user {user_id}. "
            f"Requires {offer.required_rides_count} rides"
        )
        
        return {
            "promo_usage_id": str(usage.id),
            "code": offer.code,
            "title": offer.title,
            "cashback_percentage": float(offer.cashback_percentage),
            "rides_required": offer.required_rides_count,
            "rides_completed": 0,
            "expires_at": expires_at.isoformat() if expires_at else None,
            "status": "ACTIVE"
        }
    
    async def process_ride_for_offers(
        self,
        user_id: str,
        ride_id: str,
        ride_fare: Decimal,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """
        Process completed ride for active promo offers
        - Check all active offers for user
        - Validate ride requirements
        - Calculate and credit cashback
        - Update offer progress
        - Auto-complete or expire as needed
        """
        from app.models.database import (
            PromoOffer, UserPromoUsage, CashbackTransaction,
            Wallet, WalletTransaction
        )
        
        cashback_results = []
        
        # Get all active promo usages for user
        query = select(UserPromoUsage).where(
            and_(
                UserPromoUsage.user_id == user_id,
                UserPromoUsage.status == 'ACTIVE'
            )
        )
        result = await db.execute(query)
        active_usages = result.scalars().all()
        
        for usage in active_usages:
            # Get offer details
            offer_query = select(PromoOffer).where(PromoOffer.id == usage.promo_id)
            offer_result = await db.execute(offer_query)
            offer = offer_result.scalar_one_or_none()
            
            if not offer or not offer.is_active:
                continue
            
            # Check if expired
            if usage.expires_at and datetime.utcnow() > usage.expires_at:
                usage.status = 'EXPIRED'
                usage.expired_at = datetime.utcnow()
                continue
            
            # Check minimum ride value
            if ride_fare < offer.min_ride_value:
                logger.info(
                    f"Ride fare ₹{ride_fare} below minimum ₹{offer.min_ride_value} "
                    f"for offer {offer.code}"
                )
                
                # If consecutive required, break streak
                if offer.required_consecutive:
                    usage.consecutive_streak = 0
                
                continue
            
            # Check consecutive requirement
            if offer.required_consecutive:
                # Check if last ride was recent (within 48 hours)
                if usage.last_ride_at:
                    hours_since_last = (datetime.utcnow() - usage.last_ride_at).total_seconds() / 3600
                    if hours_since_last > 48:
                        # Streak broken
                        usage.consecutive_streak = 0
                        usage.rides_completed = 0
                        logger.info(f"Consecutive streak broken for user {user_id}")
                        continue
                
                usage.consecutive_streak += 1
            
            # Calculate cashback
            cashback_amount = (ride_fare * offer.cashback_percentage / 100)
            cashback_amount = min(cashback_amount, offer.max_cashback_per_ride)
            
            # Check if offer cap reached
            potential_total = offer.total_redeemed + cashback_amount
            if potential_total > offer.total_offer_cap:
                # Calculate remaining amount
                remaining = offer.total_offer_cap - offer.total_redeemed
                if remaining > 0:
                    cashback_amount = remaining
                else:
                    # Cap reached, expire offer
                    offer.is_expired = True
                    offer.is_active = False
                    usage.status = 'EXPIRED'
                    logger.warning(f"Offer {offer.code} cap reached, expired")
                    continue
            
            # Create cashback transaction
            cashback_txn = CashbackTransaction(
                user_id=user_id,
                promo_id=offer.id,
                user_promo_usage_id=usage.id,
                ride_id=ride_id,
                ride_fare=ride_fare,
                cashback_percentage=offer.cashback_percentage,
                cashback_amount=cashback_amount,
                status='PENDING',
                metadata={
                    'offer_code': offer.code,
                    'ride_number': usage.rides_completed + 1
                }
            )
            
            db.add(cashback_txn)
            
            # Credit cashback to wallet
            wallet_query = select(Wallet).where(Wallet.user_id == user_id)
            wallet_result = await db.execute(wallet_query)
            wallet = wallet_result.scalar_one_or_none()
            
            if wallet:
                balance_before = wallet.balance
                wallet.balance += cashback_amount
                wallet.last_transaction_at = datetime.utcnow()
                
                # Create wallet transaction
                wallet_txn = WalletTransaction(
                    wallet_id=wallet.id,
                    type='CASHBACK',
                    amount=cashback_amount,
                    balance_before=balance_before,
                    balance_after=wallet.balance,
                    ride_id=ride_id,
                    status='SUCCESS',
                    description=f'Cashback from {offer.code}',
                    metadata={
                        'promo_code': offer.code,
                        'cashback_pct': float(offer.cashback_percentage)
                    }
                )
                
                db.add(wallet_txn)
                
                cashback_txn.wallet_transaction_id = wallet_txn.id
                cashback_txn.status = 'CREDITED'
                cashback_txn.credited_at = datetime.utcnow()
            
            # Update usage stats
            usage.rides_completed += 1
            usage.total_cashback_earned += cashback_amount
            usage.last_ride_at = datetime.utcnow()
            
            # Add ride to history
            ride_ids = usage.ride_ids or []
            ride_ids.append(str(ride_id))
            usage.ride_ids = ride_ids
            
            # Update offer total
            offer.total_redeemed += cashback_amount
            
            # Check if completed
            if usage.rides_completed >= usage.rides_required:
                usage.status = 'COMPLETED'
                usage.completed_at = datetime.utcnow()
                logger.info(
                    f"Promo {offer.code} completed by user {user_id}. "
                    f"Total cashback: ₹{usage.total_cashback_earned}"
                )
            
            await db.commit()
            
            cashback_results.append({
                "promo_code": offer.code,
                "cashback_amount": float(cashback_amount),
                "rides_completed": usage.rides_completed,
                "rides_required": usage.rides_required,
                "status": usage.status,
                "total_cashback": float(usage.total_cashback_earned)
            })
            
            logger.info(
                f"Cashback credited: User {user_id}, Offer {offer.code}, "
                f"Amount ₹{cashback_amount}"
            )
        
        await db.commit()
        
        return cashback_results
    
    async def get_active_offers_for_user(
        self,
        user_id: str,
        user_type: str,
        db: AsyncSession
    ) -> List[Dict[str, Any]]:
        """Get all active offers applicable to user"""
        from app.models.database import PromoOffer, UserPromoUsage
        
        # Get available offers
        query = select(PromoOffer).where(
            and_(
                PromoOffer.is_active == True,
                PromoOffer.is_expired == False,
                PromoOffer.target_user_type == user_type,
                PromoOffer.valid_until > datetime.utcnow()
            )
        )
        result = await db.execute(query)
        offers = result.scalars().all()
        
        offer_list = []
        for offer in offers:
            # Check if user has used this offer
            usage_query = select(UserPromoUsage).where(
                and_(
                    UserPromoUsage.user_id == user_id,
                    UserPromoUsage.promo_id == offer.id
                )
            )
            usage_result = await db.execute(usage_query)
            usage = usage_result.scalar_one_or_none()
            
            user_status = "AVAILABLE"
            progress = None
            
            if usage:
                if usage.status == 'COMPLETED':
                    user_status = "USED"
                elif usage.status == 'ACTIVE':
                    user_status = "IN_PROGRESS"
                    progress = {
                        "rides_completed": usage.rides_completed,
                        "rides_required": usage.rides_required,
                        "cashback_earned": float(usage.total_cashback_earned),
                        "expires_at": usage.expires_at.isoformat() if usage.expires_at else None
                    }
                elif usage.status == 'EXPIRED':
                    continue
            
            # Check if offer cap reached
            remaining_cap = float(offer.total_offer_cap - offer.total_redeemed)
            if remaining_cap <= 0:
                # Mark as expired
                offer.is_expired = True
                offer.is_active = False
                continue
            
            offer_list.append({
                "offer_id": str(offer.id),
                "code": offer.code,
                "title": offer.title,
                "description": offer.description,
                "cashback_percentage": float(offer.cashback_percentage),
                "required_rides": offer.required_rides_count,
                "required_consecutive": offer.required_consecutive,
                "completion_days": offer.completion_days,
                "min_ride_value": float(offer.min_ride_value),
                "max_cashback_per_ride": float(offer.max_cashback_per_ride),
                "total_cap": float(offer.total_offer_cap),
                "remaining_cap": remaining_cap,
                "valid_until": offer.valid_until.isoformat(),
                "user_status": user_status,
                "progress": progress
            })
        
        await db.commit()
        
        return offer_list


# Singleton instance
offer_engine = OfferEngine()
