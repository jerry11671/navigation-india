"""
Wallet Engine with Escrow and Financial Tracking
100% wallet-based payment system - no direct bank transfers
"""
from decimal import Decimal
from typing import Optional, Dict, Any
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, update

logger = logging.getLogger(__name__)


class WalletEngine:
    """
    Wallet engine for customer and driver wallets
    - Customers load money into wallet via UPI/cards
    - Money blocked as escrow during ride
    - Released to driver wallet after completion
    - Drivers redeem to bank account
    - Tracks lifetime earnings per user
    """
    
    def __init__(self):
        self.max_wallet_balance = Decimal("100000")  # ₹1 lakh max
        self.min_load_amount = Decimal("50")
        self.max_load_per_transaction = Decimal("50000")
        self.min_redeem_amount = Decimal("100")
    
    async def create_wallet(
        self,
        user_id: str,
        user_type: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Create new wallet for user (customer or driver)"""
        from app.models.database import Wallet
        
        # Check if wallet exists
        query = select(Wallet).where(Wallet.user_id == user_id)
        result = await db.execute(query)
        existing_wallet = result.scalar_one_or_none()
        
        if existing_wallet:
            return {
                "wallet_id": str(existing_wallet.id),
                "balance": float(existing_wallet.balance),
                "exists": True
            }
        
        # Create new wallet
        wallet = Wallet(
            user_id=user_id,
            user_type=user_type,
            balance=Decimal("0"),
            blocked_amount=Decimal("0")
        )
        
        db.add(wallet)
        await db.commit()
        await db.refresh(wallet)
        
        logger.info(f"Wallet created for {user_type} {user_id}")
        
        return {
            "wallet_id": str(wallet.id),
            "balance": 0.0,
            "exists": False
        }
    
    async def load_money(
        self,
        user_id: str,
        amount: Decimal,
        payment_gateway_txn_id: str,
        payment_method: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Customer loads money into wallet via UPI/card
        This is the ONLY way money enters the system
        """
        from app.models.database import Wallet, WalletTransaction
        
        # Validate amount
        if amount < self.min_load_amount:
            raise ValueError(f"Minimum load amount is ₹{self.min_load_amount}")
        
        if amount > self.max_load_per_transaction:
            raise ValueError(f"Maximum load per transaction is ₹{self.max_load_per_transaction}")
        
        # Get wallet
        query = select(Wallet).where(Wallet.user_id == user_id)
        result = await db.execute(query)
        wallet = result.scalar_one_or_none()
        
        if not wallet:
            raise ValueError("Wallet not found")
        
        if wallet.locked:
            raise ValueError(f"Wallet locked: {wallet.locked_reason}")
        
        # Check wallet limit
        new_balance = wallet.balance + amount
        if new_balance > self.max_wallet_balance:
            raise ValueError(f"Wallet balance cannot exceed ₹{self.max_wallet_balance}")
        
        # Create transaction record
        balance_before = wallet.balance
        balance_after = balance_before + amount
        
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            type='LOAD',
            amount=amount,
            balance_before=balance_before,
            balance_after=balance_after,
            payment_gateway_txn_id=payment_gateway_txn_id,
            status='SUCCESS',
            description=f'Wallet load via {payment_method}',
            metadata={
                'payment_method': payment_method,
                'gateway_txn_id': payment_gateway_txn_id
            }
        )
        
        # Update wallet
        wallet.balance = balance_after
        wallet.lifetime_loaded += amount
        wallet.last_transaction_at = datetime.utcnow()
        
        db.add(transaction)
        await db.commit()
        await db.refresh(wallet)
        
        logger.info(
            f"Loaded ₹{amount} to wallet {wallet.id}. "
            f"New balance: ₹{wallet.balance}"
        )
        
        return {
            "transaction_id": str(transaction.id),
            "amount": float(amount),
            "balance": float(wallet.balance),
            "status": "SUCCESS"
        }
    
    async def block_funds_for_ride(
        self,
        customer_id: str,
        ride_request_id: str,
        amount: Decimal,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Block funds in customer wallet as escrow for ride
        Funds remain blocked until ride completes or cancels
        """
        from app.models.database import Wallet, WalletTransaction
        
        # Get customer wallet
        query = select(Wallet).where(Wallet.user_id == customer_id)
        result = await db.execute(query)
        wallet = result.scalar_one_or_none()
        
        if not wallet:
            raise ValueError("Customer wallet not found")
        
        if wallet.locked:
            raise ValueError("Wallet is locked")
        
        # Check sufficient balance
        available_balance = wallet.balance - wallet.blocked_amount
        if available_balance < amount:
            raise ValueError(
                f"Insufficient balance. Available: ₹{available_balance}, Required: ₹{amount}"
            )
        
        # Create blocking transaction
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            type='BLOCK',
            amount=amount,
            balance_before=wallet.balance,
            balance_after=wallet.balance,
            ride_request_id=ride_request_id,
            status='SUCCESS',
            description=f'Funds blocked for ride {ride_request_id}',
            metadata={'ride_request_id': str(ride_request_id)}
        )
        
        # Update wallet
        wallet.blocked_amount += amount
        wallet.last_transaction_at = datetime.utcnow()
        
        db.add(transaction)
        await db.commit()
        
        logger.info(
            f"Blocked ₹{amount} in wallet {wallet.id} for ride {ride_request_id}. "
            f"Total blocked: ₹{wallet.blocked_amount}"
        )
        
        return {
            "transaction_id": str(transaction.id),
            "blocked_amount": float(amount),
            "available_balance": float(wallet.balance - wallet.blocked_amount),
            "status": "SUCCESS"
        }
    
    async def process_ride_payment(
        self,
        customer_id: str,
        driver_id: str,
        ride_id: str,
        final_fare: Decimal,
        commission_amount: Decimal,
        gst_amount: Decimal,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Process ride payment after completion
        - Unblock funds from customer wallet
        - Deduct fare from customer wallet
        - Credit net earnings to driver wallet
        - Track commission and GST
        - Record lifetime earnings
        """
        from app.models.database import Wallet, WalletTransaction, UserLifetimeEarnings
        
        # Get wallets
        customer_wallet_query = select(Wallet).where(Wallet.user_id == customer_id)
        driver_wallet_query = select(Wallet).where(Wallet.user_id == driver_id)
        
        customer_result = await db.execute(customer_wallet_query)
        driver_result = await db.execute(driver_wallet_query)
        
        customer_wallet = customer_result.scalar_one_or_none()
        driver_wallet = driver_result.scalar_one_or_none()
        
        if not customer_wallet or not driver_wallet:
            raise ValueError("Wallet not found")
        
        # Calculate driver earnings
        driver_earnings = final_fare - commission_amount - gst_amount
        
        # 1. Unblock funds from customer
        customer_wallet.blocked_amount -= final_fare
        
        # 2. Deduct from customer wallet
        customer_balance_before = customer_wallet.balance
        customer_wallet.balance -= final_fare
        customer_wallet.lifetime_spent += final_fare
        customer_wallet.total_commission_paid += commission_amount
        customer_wallet.total_gst_paid += gst_amount
        
        customer_txn = WalletTransaction(
            wallet_id=customer_wallet.id,
            type='RIDE_PAYMENT',
            amount=-final_fare,
            balance_before=customer_balance_before,
            balance_after=customer_wallet.balance,
            ride_id=ride_id,
            status='SUCCESS',
            description=f'Payment for ride {ride_id}',
            metadata={
                'ride_id': str(ride_id),
                'fare': float(final_fare),
                'commission': float(commission_amount),
                'gst': float(gst_amount)
            }
        )
        
        # 3. Credit to driver wallet
        driver_balance_before = driver_wallet.balance
        driver_wallet.balance += driver_earnings
        driver_wallet.lifetime_earned += driver_earnings
        
        driver_txn = WalletTransaction(
            wallet_id=driver_wallet.id,
            type='RIDE_EARNINGS',
            amount=driver_earnings,
            balance_before=driver_balance_before,
            balance_after=driver_wallet.balance,
            ride_id=ride_id,
            status='SUCCESS',
            description=f'Earnings from ride {ride_id}',
            metadata={
                'ride_id': str(ride_id),
                'gross_fare': float(final_fare),
                'commission': float(commission_amount),
                'gst': float(gst_amount),
                'net_earnings': float(driver_earnings)
            }
        )
        
        # 4. Update lifetime earnings tracking
        await self._update_lifetime_earnings(
            customer_id, 'CUSTOMER', final_fare, commission_amount, db
        )
        await self._update_lifetime_earnings(
            driver_id, 'DRIVER', driver_earnings, commission_amount, db
        )
        
        db.add(customer_txn)
        db.add(driver_txn)
        await db.commit()
        
        logger.info(
            f"Ride payment processed: Customer {customer_id} paid ₹{final_fare}, "
            f"Driver {driver_id} received ₹{driver_earnings}"
        )
        
        return {
            "customer_transaction_id": str(customer_txn.id),
            "driver_transaction_id": str(driver_txn.id),
            "fare": float(final_fare),
            "driver_earnings": float(driver_earnings),
            "commission": float(commission_amount),
            "gst": float(gst_amount),
            "customer_balance": float(customer_wallet.balance),
            "driver_balance": float(driver_wallet.balance),
            "status": "SUCCESS"
        }
    
    async def redeem_to_bank(
        self,
        driver_id: str,
        amount: Decimal,
        bank_account_number: str,
        ifsc_code: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Driver redeems wallet balance to bank account
        This is the ONLY way money exits the system
        """
        from app.models.database import Wallet, WalletTransaction
        
        # Validate amount
        if amount < self.min_redeem_amount:
            raise ValueError(f"Minimum redemption amount is ₹{self.min_redeem_amount}")
        
        # Get driver wallet
        query = select(Wallet).where(Wallet.user_id == driver_id)
        result = await db.execute(query)
        wallet = result.scalar_one_or_none()
        
        if not wallet:
            raise ValueError("Wallet not found")
        
        if wallet.locked:
            raise ValueError("Wallet is locked")
        
        if not wallet.bank_account_verified:
            raise ValueError("Bank account not verified")
        
        # Check sufficient balance
        available_balance = wallet.balance - wallet.blocked_amount
        if available_balance < amount:
            raise ValueError(f"Insufficient balance. Available: ₹{available_balance}")
        
        # Create redemption transaction (pending until bank transfer completes)
        balance_before = wallet.balance
        balance_after = balance_before - amount
        
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            type='REDEEM',
            amount=-amount,
            balance_before=balance_before,
            balance_after=balance_after,
            bank_reference=f'{bank_account_number[-4:]}@{ifsc_code}',
            status='PENDING',
            description=f'Redemption to bank account {bank_account_number[-4:]}',
            metadata={
                'bank_account': bank_account_number[-4:],
                'ifsc': ifsc_code,
                'requested_at': datetime.utcnow().isoformat()
            }
        )
        
        # Update wallet
        wallet.balance = balance_after
        wallet.lifetime_redeemed += amount
        wallet.last_transaction_at = datetime.utcnow()
        
        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        
        logger.info(
            f"Redemption initiated: Driver {driver_id}, Amount ₹{amount}, "
            f"Transaction {transaction.id}"
        )
        
        return {
            "transaction_id": str(transaction.id),
            "amount": float(amount),
            "balance": float(wallet.balance),
            "status": "PENDING",
            "message": "Redemption will be processed within 24 hours"
        }
    
    async def refund_blocked_funds(
        self,
        customer_id: str,
        ride_request_id: str,
        amount: Decimal,
        reason: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """
        Refund blocked funds to customer (e.g., ride cancelled)
        """
        from app.models.database import Wallet, WalletTransaction
        
        # Get customer wallet
        query = select(Wallet).where(Wallet.user_id == customer_id)
        result = await db.execute(query)
        wallet = result.scalar_one_or_none()
        
        if not wallet:
            raise ValueError("Wallet not found")
        
        # Unblock funds
        if wallet.blocked_amount < amount:
            raise ValueError("Insufficient blocked amount")
        
        wallet.blocked_amount -= amount
        
        # Create refund transaction
        transaction = WalletTransaction(
            wallet_id=wallet.id,
            type='REFUND',
            amount=Decimal("0"),  # No balance change, just unblock
            balance_before=wallet.balance,
            balance_after=wallet.balance,
            ride_request_id=ride_request_id,
            status='SUCCESS',
            description=f'Refund for {reason}',
            metadata={
                'ride_request_id': str(ride_request_id),
                'reason': reason,
                'unblocked_amount': float(amount)
            }
        )
        
        db.add(transaction)
        await db.commit()
        
        logger.info(
            f"Refunded ₹{amount} to customer {customer_id}. Reason: {reason}"
        )
        
        return {
            "transaction_id": str(transaction.id),
            "refunded_amount": float(amount),
            "available_balance": float(wallet.balance - wallet.blocked_amount),
            "status": "SUCCESS"
        }
    
    async def get_wallet_balance(
        self,
        user_id: str,
        db: AsyncSession
    ) -> Dict[str, Any]:
        """Get wallet balance and stats"""
        from app.models.database import Wallet
        
        query = select(Wallet).where(Wallet.user_id == user_id)
        result = await db.execute(query)
        wallet = result.scalar_one_or_none()
        
        if not wallet:
            raise ValueError("Wallet not found")
        
        available_balance = wallet.balance - wallet.blocked_amount
        
        return {
            "wallet_id": str(wallet.id),
            "balance": float(wallet.balance),
            "blocked_amount": float(wallet.blocked_amount),
            "available_balance": float(available_balance),
            "lifetime_loaded": float(wallet.lifetime_loaded),
            "lifetime_spent": float(wallet.lifetime_spent),
            "lifetime_earned": float(wallet.lifetime_earned),
            "lifetime_redeemed": float(wallet.lifetime_redeemed),
            "user_type": wallet.user_type,
            "kyc_level": wallet.kyc_level,
            "locked": wallet.locked
        }
    
    async def _update_lifetime_earnings(
        self,
        user_id: str,
        user_type: str,
        transaction_amount: Decimal,
        commission_amount: Decimal,
        db: AsyncSession
    ):
        """Track lifetime earnings and commission paid per user"""
        from app.models.database import UserLifetimeEarnings
        
        query = select(UserLifetimeEarnings).where(UserLifetimeEarnings.user_id == user_id)
        result = await db.execute(query)
        earnings = result.scalar_one_or_none()
        
        if not earnings:
            earnings = UserLifetimeEarnings(
                user_id=user_id,
                user_type=user_type,
                total_revenue_generated=Decimal("0"),
                total_commission_earned=Decimal("0"),
                total_rides=0
            )
            db.add(earnings)
        
        # Update totals
        if user_type == 'CUSTOMER':
            earnings.total_revenue_generated += transaction_amount
            earnings.total_commission_earned += commission_amount
        elif user_type == 'DRIVER':
            earnings.total_revenue_generated += (transaction_amount + commission_amount)
            earnings.total_commission_earned += commission_amount
        
        earnings.total_rides += 1
        earnings.last_transaction_at = datetime.utcnow()


# Singleton instance
wallet_engine = WalletEngine()
