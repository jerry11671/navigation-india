"""
Wallet API Endpoints
User wallet management with escrow and financial tracking
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import datetime
import logging

from app.core.database import get_db
from app.core.wallet_engine import wallet_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/wallet", tags=["Wallet"])


# Request/Response Models
class WalletBalanceResponse(BaseModel):
    user_id: str
    balance: float
    blocked_amount: float
    available_balance: float
    wallet_limit: float
    kyc_completed: bool


class LoadWalletRequest(BaseModel):
    user_id: str
    amount: float = Field(..., gt=0)
    payment_gateway_transaction_id: str
    payment_method: str


class WithdrawRequest(BaseModel):
    user_id: str
    amount: float = Field(..., gt=0)
    bank_account_id: str


class EscrowRequest(BaseModel):
    ride_request_id: str
    customer_id: str
    estimated_fare: float
    service_fee: float


class EscrowReleaseRequest(BaseModel):
    ride_id: str
    ride_request_id: str
    final_fare: float
    driver_id: str
    driver_earnings: float
    platform_commission: float
    gst_amount: float


class TransactionResponse(BaseModel):
    transaction_id: str
    type: str
    amount: float
    balance_before: float
    balance_after: float
    status: str
    timestamp: str
    description: str


@router.get("/balance/{user_id}", response_model=WalletBalanceResponse)
async def get_wallet_balance(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get user wallet balance
    
    Returns:
    - Total balance
    - Blocked amount (in escrow)
    - Available balance
    - Wallet limit
    - KYC status
    """
    try:
        wallet_info = await wallet_engine.get_wallet_balance(user_id, db)
        return wallet_info
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error fetching wallet balance: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch wallet balance"
        )


@router.post("/load", response_model=TransactionResponse)
async def load_wallet(
    request: LoadWalletRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Load money into wallet
    
    - Validates payment gateway transaction
    - Credits amount to wallet
    - Updates lifetime loaded stats
    - Creates wallet transaction record
    """
    try:
        result = await wallet_engine.load_wallet(
            user_id=request.user_id,
            amount=Decimal(str(request.amount)),
            payment_gateway_txn_id=request.payment_gateway_transaction_id,
            payment_method=request.payment_method,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error loading wallet: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load wallet"
        )


@router.post("/withdraw", response_model=TransactionResponse)
async def withdraw_from_wallet(
    request: WithdrawRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Withdraw money from wallet to bank account
    
    - Requires KYC completion
    - Validates sufficient balance
    - Initiates bank transfer
    - Creates withdrawal transaction
    """
    try:
        result = await wallet_engine.withdraw_to_bank(
            user_id=request.user_id,
            amount=Decimal(str(request.amount)),
            bank_account_id=request.bank_account_id,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error withdrawing from wallet: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to withdraw from wallet"
        )


@router.post("/escrow/block")
async def block_escrow(
    request: EscrowRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Block escrow amount for ride
    
    - Validates sufficient balance
    - Blocks estimated fare + service fee
    - Prevents customer from spending blocked amount
    - Returns escrow ID for tracking
    """
    try:
        result = await wallet_engine.block_escrow(
            ride_request_id=request.ride_request_id,
            customer_id=request.customer_id,
            estimated_fare=Decimal(str(request.estimated_fare)),
            service_fee=Decimal(str(request.service_fee)),
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error blocking escrow: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to block escrow"
        )


@router.post("/escrow/release")
async def release_escrow(
    request: EscrowReleaseRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Release escrow and settle ride payment
    
    - Deducts final fare from customer wallet
    - Credits driver earnings to driver wallet
    - Records platform commission and GST
    - Unblocks excess escrow amount
    - Creates all transaction records
    """
    try:
        result = await wallet_engine.release_escrow(
            ride_id=request.ride_id,
            ride_request_id=request.ride_request_id,
            final_fare=Decimal(str(request.final_fare)),
            driver_id=request.driver_id,
            driver_earnings=Decimal(str(request.driver_earnings)),
            platform_commission=Decimal(str(request.platform_commission)),
            gst_amount=Decimal(str(request.gst_amount)),
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error releasing escrow: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to release escrow"
        )


@router.post("/escrow/refund")
async def refund_escrow(
    ride_request_id: str,
    customer_id: str,
    refund_reason: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Refund blocked escrow (ride cancelled)
    
    - Unblocks escrow amount
    - Makes funds available to customer
    - Records refund transaction
    """
    try:
        result = await wallet_engine.refund_escrow(
            ride_request_id=ride_request_id,
            customer_id=customer_id,
            refund_reason=refund_reason,
            db=db
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error refunding escrow: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to refund escrow"
        )


@router.get("/transactions/{user_id}", response_model=List[TransactionResponse])
async def get_transaction_history(
    user_id: str,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """
    Get user wallet transaction history
    
    - Returns paginated transaction list
    - Includes all transaction types
    - Ordered by most recent first
    """
    try:
        transactions = await wallet_engine.get_transaction_history(
            user_id=user_id,
            limit=limit,
            offset=offset,
            db=db
        )
        return transactions
    except Exception as e:
        logger.error(f"Error fetching transaction history: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch transaction history"
        )


@router.get("/lifetime-stats/{user_id}")
async def get_lifetime_stats(
    user_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get lifetime financial statistics
    
    Returns:
    - Total money loaded
    - Total money spent
    - Total money earned (for drivers)
    - Total cashback redeemed
    - Total commission paid
    - Total GST paid
    """
    try:
        stats = await wallet_engine.get_lifetime_stats(user_id, db)
        return stats
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Error fetching lifetime stats: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch lifetime statistics"
        )
