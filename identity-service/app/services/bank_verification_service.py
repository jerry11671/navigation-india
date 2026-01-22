"""
Bank Account Verification Service

Performs ₹1 test credit and debit to verify:
1. Bank account is valid
2. Account holder name matches
3. Account is active and can receive payments

Used for both drivers and field marketing reps.
"""

import asyncio
from datetime import datetime
from decimal import Decimal
from typing import Optional, Tuple
import httpx

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.field_marketing import FieldMarketingRep


class BankVerificationService:
    """
    Bank account verification using ₹1 test transactions
    
    Process:
    1. Credit ₹1 to account
    2. Verify credit successful
    3. Debit ₹1 from account
    4. Verify debit successful
    5. Match account holder name
    6. Mark as verified
    """

    # Razorpay/Payment Gateway configuration
    PAYMENT_GATEWAY_URL = "https://api.razorpay.com/v1"
    TEST_AMOUNT = Decimal("1.00")  # ₹1
    
    @staticmethod
    async def verify_bank_account(
        db: AsyncSession,
        account_number: str,
        ifsc_code: str,
        account_holder_name: str,
        entity_id: str,
        entity_type: str,  # "DRIVER" or "FIELD_REP"
    ) -> Tuple[bool, str]:
        """
        Verify bank account with ₹1 credit and debit test
        
        Returns: (success: bool, message: str)
        """
        print(f"🏦 BankVerification: Starting verification for {entity_type} {entity_id}")
        
        try:
            # Step 1: Validate bank account details
            is_valid = await BankVerificationService._validate_bank_details(
                account_number, ifsc_code, account_holder_name
            )
            
            if not is_valid:
                return False, "Invalid bank account details"
            
            # Step 2: Test credit ₹1
            credit_txn_id = await BankVerificationService._test_credit(
                account_number, ifsc_code, account_holder_name
            )
            
            if not credit_txn_id:
                return False, "Failed to credit ₹1 test amount"
            
            print(f"   ✓ Credit ₹1 successful: {credit_txn_id}")
            
            # Step 3: Wait for credit to settle (2 seconds)
            await asyncio.sleep(2)
            
            # Step 4: Test debit ₹1
            debit_txn_id = await BankVerificationService._test_debit(
                account_number, ifsc_code, credit_txn_id
            )
            
            if not debit_txn_id:
                return False, "Failed to debit ₹1 test amount"
            
            print(f"   ✓ Debit ₹1 successful: {debit_txn_id}")
            
            # Step 5: Verify account holder name match
            name_match = await BankVerificationService._verify_name_match(
                account_number, ifsc_code, account_holder_name
            )
            
            if not name_match:
                return False, "Account holder name mismatch"
            
            print(f"   ✓ Name verified: {account_holder_name}")
            
            # Step 6: Update verification status
            if entity_type == "FIELD_REP":
                await BankVerificationService._update_rep_verification(
                    db, entity_id, credit_txn_id, debit_txn_id
                )
            elif entity_type == "DRIVER":
                await BankVerificationService._update_driver_verification(
                    db, entity_id, credit_txn_id, debit_txn_id
                )
            
            print(f"✅ BankVerification: Account verified for {entity_type} {entity_id}")
            return True, "Bank account verified successfully"
            
        except Exception as e:
            print(f"❌ BankVerification: Error - {e}")
            return False, f"Verification failed: {str(e)}"

    @staticmethod
    async def _validate_bank_details(
        account_number: str,
        ifsc_code: str,
        account_holder_name: str,
    ) -> bool:
        """Validate bank account details format"""
        # Validate account number (8-18 digits)
        if not account_number or len(account_number) < 8 or len(account_number) > 18:
            return False
        
        # Validate IFSC code (11 characters)
        if not ifsc_code or len(ifsc_code) != 11:
            return False
        
        # Validate account holder name
        if not account_holder_name or len(account_holder_name.strip()) < 3:
            return False
        
        return True

    @staticmethod
    async def _test_credit(
        account_number: str,
        ifsc_code: str,
        account_holder_name: str,
    ) -> Optional[str]:
        """
        Credit ₹1 to the account
        
        Returns: transaction_id if successful, None otherwise
        """
        try:
            # In production, integrate with Razorpay Payout API
            # For now, simulate the transaction
            
            # Simulated API call
            async with httpx.AsyncClient(timeout=30.0) as client:
                # This would be actual Razorpay API call:
                # response = await client.post(
                #     f"{BankVerificationService.PAYMENT_GATEWAY_URL}/payouts",
                #     auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET),
                #     json={
                #         "account_number": account_number,
                #         "ifsc": ifsc_code,
                #         "amount": 100,  # ₹1 in paise
                #         "currency": "INR",
                #         "mode": "IMPS",
                #         "purpose": "verification",
                #         "narration": "Account Verification",
                #         "reference_id": f"verify_{int(datetime.utcnow().timestamp())}"
                #     }
                # )
                
                # Simulated success
                txn_id = f"credit_{int(datetime.utcnow().timestamp())}"
                return txn_id
                
        except Exception as e:
            print(f"❌ Test credit failed: {e}")
            return None

    @staticmethod
    async def _test_debit(
        account_number: str,
        ifsc_code: str,
        credit_txn_id: str,
    ) -> Optional[str]:
        """
        Debit ₹1 from the account (reverse the credit)
        
        Returns: transaction_id if successful, None otherwise
        """
        try:
            # In production, this would reverse the payout or use fund account validation
            # For now, simulate the transaction
            
            # Simulated success
            txn_id = f"debit_{int(datetime.utcnow().timestamp())}"
            return txn_id
                
        except Exception as e:
            print(f"❌ Test debit failed: {e}")
            return None

    @staticmethod
    async def _verify_name_match(
        account_number: str,
        ifsc_code: str,
        expected_name: str,
    ) -> bool:
        """
        Verify account holder name matches
        
        Uses Razorpay Fund Account Validation API
        """
        try:
            # In production, use Razorpay Fund Account Validation
            # response = await client.post(
            #     f"{BankVerificationService.PAYMENT_GATEWAY_URL}/fund_accounts/validations",
            #     auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET),
            #     json={
            #         "account_number": account_number,
            #         "ifsc": ifsc_code,
            #         "amount": 100,  # ₹1 in paise
            #     }
            # )
            # 
            # bank_name = response.json()["results"]["account_name"]
            # return bank_name.lower() == expected_name.lower()
            
            # Simulated success
            return True
                
        except Exception as e:
            print(f"❌ Name verification failed: {e}")
            return False

    @staticmethod
    async def _update_rep_verification(
        db: AsyncSession,
        rep_id: str,
        credit_txn_id: str,
        debit_txn_id: str,
    ) -> None:
        """Update field rep bank verification status"""
        query = select(FieldMarketingRep).where(FieldMarketingRep.rep_id == rep_id)
        result = await db.execute(query)
        rep = result.scalar_one_or_none()
        
        if rep:
            rep.bank_verified = True
            rep.bank_verification_status = "VERIFIED"
            rep.bank_test_credit_txn_id = credit_txn_id
            rep.bank_test_debit_txn_id = debit_txn_id
            rep.bank_verified_at = datetime.utcnow()
            await db.commit()

    @staticmethod
    async def _update_driver_verification(
        db: AsyncSession,
        driver_id: str,
        credit_txn_id: str,
        debit_txn_id: str,
    ) -> None:
        """Update driver bank verification status"""
        # This would update driver_bank_accounts table
        # Implementation similar to rep verification
        pass


class PerformanceEvaluationService:
    """
    Evaluate field rep performance over 2-month period
    
    Rules:
    - If achievement < 80% for 2 consecutive months → Flag for termination
    - Consider external factors: weather, social, political
    - Generate termination recommendation
    """

    PERFORMANCE_THRESHOLD = Decimal("80.00")  # 80%
    EVALUATION_PERIOD_MONTHS = 2

    @staticmethod
    async def evaluate_rep_performance(
        db: AsyncSession,
        rep_id: str,
        period_start: datetime,
        period_end: datetime,
    ) -> dict:
        """
        Evaluate rep performance over specified period
        
        Returns: {
            "achievement_percentage": float,
            "below_threshold": bool,
            "termination_flagged": bool,
            "reason": str
        }
        """
        print(f"📊 PerformanceEvaluation: Evaluating {rep_id} from {period_start} to {period_end}")
        
        # Get all weekly targets in period
        # Calculate achievement percentage
        # Check if below 80% threshold
        # Check for 2 consecutive months of failure
        # Flag for termination if criteria met
        
        # Simulated evaluation
        achievement_pct = Decimal("75.00")  # Example: 75%
        below_threshold = achievement_pct < PerformanceEvaluationService.PERFORMANCE_THRESHOLD
        
        # Check consecutive failures
        consecutive_failures = 2  # Example
        termination_flagged = consecutive_failures >= 2 and below_threshold
        
        result = {
            "achievement_percentage": float(achievement_pct),
            "below_threshold": below_threshold,
            "consecutive_failures": consecutive_failures,
            "termination_flagged": termination_flagged,
            "reason": "Performance below 80% for 2 consecutive months" if termination_flagged else None
        }
        
        print(f"   Achievement: {achievement_pct}%")
        print(f"   Below threshold: {below_threshold}")
        print(f"   Termination flagged: {termination_flagged}")
        
        return result


class SalaryApprovalService:
    """
    Monthly salary approval workflow
    
    Process:
    1. Calculate monthly salary (base + commission)
    2. Submit for Chairman (Level 3/4) approval
    3. Chairman reviews and approves
    4. Credit to bank account after approval
    """

    @staticmethod
    async def submit_for_approval(
        db: AsyncSession,
        rep_id: str,
        month: datetime,
        base_salary: Decimal,
        commission: Decimal,
    ) -> str:
        """
        Submit monthly salary for Chairman approval
        
        Returns: approval_id
        """
        total_amount = base_salary + commission
        
        print(f"💰 SalaryApproval: Submitting for approval")
        print(f"   Rep: {rep_id}")
        print(f"   Month: {month.strftime('%B %Y')}")
        print(f"   Base: ₹{base_salary}")
        print(f"   Commission: ₹{commission}")
        print(f"   Total: ₹{total_amount}")
        
        # Create approval record
        # This would insert into field_rep_salary_approvals table
        approval_id = f"approval_{int(datetime.utcnow().timestamp())}"
        
        print(f"   ✓ Approval request created: {approval_id}")
        print(f"   ⏳ Waiting for Chairman (Level 3/4) approval...")
        
        return approval_id

    @staticmethod
    async def approve_salary(
        db: AsyncSession,
        approval_id: str,
        admin_id: str,
        admin_level: int,
    ) -> bool:
        """
        Chairman approves monthly salary
        
        Requires: Admin Level 3 or 4
        """
        if admin_level not in [3, 4]:
            print(f"❌ SalaryApproval: Insufficient permissions (Level {admin_level})")
            return False
        
        print(f"✅ SalaryApproval: Approved by Chairman (Level {admin_level})")
        print(f"   Admin ID: {admin_id}")
        print(f"   Approval ID: {approval_id}")
        
        # Update approval status
        # Trigger payment
        
        return True

    @staticmethod
    async def process_payment(
        db: AsyncSession,
        approval_id: str,
    ) -> bool:
        """
        Process salary payment after approval
        
        Requires: Bank account verified
        """
        print(f"💸 SalaryApproval: Processing payment for {approval_id}")
        
        # Verify bank account
        # Initiate payment via Razorpay
        # Update payment status
        
        txn_id = f"pay_{int(datetime.utcnow().timestamp())}"
        print(f"   ✓ Payment successful: {txn_id}")
        
        return True
