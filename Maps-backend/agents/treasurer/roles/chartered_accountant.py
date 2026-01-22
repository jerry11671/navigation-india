"""
Chartered Accountant (CA) - Tax Filing & Audit Preparation
Responsibilities: Tax calculations, TDS deductions, audit trail maintenance, tax return filing
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider


class CharteredAccountant:
    """
    Chartered Accountant - Tax compliance and audit preparation.
    
    Responsibilities:
    - TDS (Tax Deducted at Source) calculations and deductions
    - Income tax return preparation
    - Audit trail maintenance
    - Tax optimization strategies
    - Reconciliation of financial records
    """
    
    def __init__(self, service_name: str = "treasurer"):
        self.service_name = service_name
        self.redis = get_redis()
        self.provider = get_resource_provider()
        self.TDS_RATE = Decimal("0.01")  # 1% TDS on driver payouts
    
    def calculate_tds(self, amount: Decimal) -> Decimal:
        """
        Calculate TDS (1% on driver payouts as per Indian tax law).
        
        Args:
            amount: Gross payout amount
            
        Returns:
            TDS amount to be deducted
        """
        tds = (amount * self.TDS_RATE).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return tds
    
    def prepare_tds_return(self, quarter: int, year: int) -> Dict[str, Any]:
        """
        Prepare TDS return (Form 26Q) for the specified quarter.
        
        Args:
            quarter: Quarter number (1-4)
            year: Financial year
            
        Returns:
            TDS return data ready for filing
        """
        with self.provider.get_postgres_connection(self.service_name) as conn:
            with conn.cursor() as cur:
                # Get all payouts for the quarter
                cur.execute("""
                    SELECT 
                        beneficiary_id,
                        SUM(amount) as total_payout,
                        COUNT(*) as transaction_count
                    FROM payout_ledger
                    WHERE status = 'COMPLETED'
                    AND created_at >= DATE_TRUNC('quarter', CURRENT_DATE)
                    AND created_at < DATE_TRUNC('quarter', CURRENT_DATE) + INTERVAL '3 months'
                    GROUP BY beneficiary_id
                """)
                
                rows = cur.fetchall()
                
                deductees = []
                total_tds = Decimal("0")
                
                for row in rows:
                    beneficiary_id = row[0]
                    total_payout = Decimal(str(row[1] or 0))
                    transaction_count = int(row[2] or 0)
                    
                    tds_amount = self.calculate_tds(total_payout)
                    total_tds += tds_amount
                    
                    deductees.append({
                        "beneficiary_id": beneficiary_id,
                        "pan": "PLACEHOLDER_PAN",  # To be fetched from driver records
                        "total_payout": float(total_payout),
                        "tds_deducted": float(tds_amount),
                        "transaction_count": transaction_count,
                    })
                
                return {
                    "form_type": "26Q",
                    "quarter": quarter,
                    "financial_year": f"{year}-{year+1}",
                    "tan": "PLACEHOLDER_TAN",  # Tax Deduction Account Number
                    "summary": {
                        "total_deductees": len(deductees),
                        "total_payout": float(sum(Decimal(str(d["total_payout"])) for d in deductees)),
                        "total_tds": float(total_tds),
                    },
                    "deductees": deductees,
                    "filing_deadline": self._get_tds_filing_deadline(quarter, year),
                    "status": "DRAFT",
                    "generated_at": datetime.utcnow().isoformat(),
                }
    
    def _get_tds_filing_deadline(self, quarter: int, year: int) -> str:
        """
        Calculate TDS filing deadline (31st of month following quarter end).
        """
        quarter_end_months = {1: 6, 2: 9, 3: 12, 4: 3}  # Q1=Apr-Jun, Q2=Jul-Sep, etc.
        deadline_month = quarter_end_months[quarter]
        deadline_year = year if deadline_month != 3 else year + 1
        
        # 31st of month following quarter end
        deadline = datetime(deadline_year, (deadline_month % 12) + 1, 31 if (deadline_month % 12) + 1 in [1,3,5,7,8,10,12] else 30)
        return deadline.isoformat()
    
    def reconcile_accounts(self, month: str, year: int) -> Dict[str, Any]:
        """
        Reconcile all financial accounts for the month.
        
        Args:
            month: Month name
            year: Year
            
        Returns:
            Reconciliation report with discrepancies
        """
        with self.provider.get_postgres_connection(self.service_name) as conn:
            with conn.cursor() as cur:
                # Check wallet balance vs transactions
                cur.execute("""
                    SELECT 
                        w.user_id,
                        w.balance,
                        COALESCE(SUM(wt.amount), 0) as calculated_balance
                    FROM wallets w
                    LEFT JOIN wallet_transactions wt ON wt.wallet_id = w.id
                    GROUP BY w.id, w.user_id, w.balance
                    HAVING w.balance != COALESCE(SUM(wt.amount), 0)
                """)
                
                discrepancies = []
                for row in cur.fetchall():
                    discrepancies.append({
                        "user_id": row[0],
                        "wallet_balance": float(row[1]),
                        "calculated_balance": float(row[2]),
                        "difference": float(row[1]) - float(row[2]),
                    })
                
                return {
                    "period": f"{month} {year}",
                    "reconciliation_type": "WALLET_BALANCES",
                    "discrepancies_found": len(discrepancies),
                    "discrepancies": discrepancies,
                    "status": "CLEAN" if len(discrepancies) == 0 else "REQUIRES_REVIEW",
                    "generated_at": datetime.utcnow().isoformat(),
                }
