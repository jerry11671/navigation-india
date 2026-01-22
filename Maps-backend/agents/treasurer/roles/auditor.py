"""
Auditor - Independent Verification & Fraud Detection
Responsibilities: Transaction verification, fraud detection, audit trail validation, anomaly detection
"""

from decimal import Decimal
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from shared.logger import logger
from shared.redis_client import get_redis
from shared.resource_provider import get_resource_provider


class Auditor:
    """
    Auditor - Independent verification and fraud detection.
    
    Responsibilities:
    - Transaction verification and validation
    - Fraud pattern detection
    - Audit trail completeness checks
    - Anomaly detection (unusual transactions)
    - Monthly audit reports for CEO
    """
    
    def __init__(self, service_name: str = "treasurer"):
        self.service_name = service_name
        self.redis = get_redis()
        self.provider = get_resource_provider()
    
    def run_fraud_detection_scan(self) -> Dict[str, Any]:
        """
        Run fraud detection algorithms on recent transactions.
        
        Returns:
            Fraud detection report with flagged transactions
        """
        with self.provider.get_postgres_connection(self.service_name) as conn:
            with conn.cursor() as cur:
                # Check for duplicate transactions (same reference_id)
                cur.execute("""
                    SELECT reference_id, COUNT(*) as duplicate_count
                    FROM wallet_transactions
                    WHERE created_at >= CURRENT_DATE - INTERVAL '7 days'
                    GROUP BY reference_id
                    HAVING COUNT(*) > 1
                """)
                
                duplicate_refs = [{"reference_id": row[0], "count": row[1]} for row in cur.fetchall()]
                
                # Check for unusually large transactions (>10x median)
                cur.execute("""
                    WITH stats AS (
                        SELECT PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY amount) as median_amount
                        FROM wallet_transactions
                        WHERE created_at >= CURRENT_DATE - INTERVAL '30 days'
                    )
                    SELECT wt.id, wt.user_id, wt.amount, wt.reference_id
                    FROM wallet_transactions wt, stats
                    WHERE wt.amount > stats.median_amount * 10
                    AND wt.created_at >= CURRENT_DATE - INTERVAL '7 days'
                """)
                
                large_transactions = [
                    {
                        "transaction_id": row[0],
                        "user_id": row[1],
                        "amount": float(row[2]),
                        "reference_id": row[3],
                    }
                    for row in cur.fetchall()
                ]
                
                # Check for rapid successive transactions (velocity check)
                cur.execute("""
                    SELECT user_id, COUNT(*) as transaction_count
                    FROM wallet_transactions
                    WHERE created_at >= NOW() - INTERVAL '1 hour'
                    GROUP BY user_id
                    HAVING COUNT(*) > 10
                """)
                
                velocity_alerts = [{"user_id": row[0], "count": row[1]} for row in cur.fetchall()]
                
                total_alerts = len(duplicate_refs) + len(large_transactions) + len(velocity_alerts)
                
                return {
                    "scan_type": "FRAUD_DETECTION",
                    "scan_period": "Last 7 days",
                    "total_alerts": total_alerts,
                    "alerts": {
                        "duplicate_transactions": duplicate_refs,
                        "unusually_large_transactions": large_transactions,
                        "velocity_alerts": velocity_alerts,
                    },
                    "risk_level": "HIGH" if total_alerts > 5 else "MEDIUM" if total_alerts > 0 else "LOW",
                    "generated_at": datetime.utcnow().isoformat(),
                }
    
    def verify_audit_trail(self, ride_uuid: str) -> Dict[str, Any]:
        """
        Verify complete audit trail for a specific ride.
        
        Args:
            ride_uuid: Ride UUID to audit
            
        Returns:
            Audit trail verification report
        """
        checks = {
            "master_vault_exists": False,
            "rider_silo_exists": False,
            "driver_silo_exists": False,
            "escrow_record_exists": False,
            "payout_record_exists": False,
            "invoice_exists": False,
        }
        
        # Check Redis for silos
        try:
            checks["master_vault_exists"] = bool(self.redis.exists(f"master_vault:{ride_uuid}"))
            checks["rider_silo_exists"] = bool(self.redis.exists(f"financial_silo:rider:{ride_uuid}"))
            checks["driver_silo_exists"] = bool(self.redis.exists(f"financial_silo:driver:{ride_uuid}"))
        except Exception as e:
            logger.error(f"Redis audit check failed: {e}")
        
        # Check Postgres for escrow and payout
        with self.provider.get_postgres_connection(self.service_name) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM escrow_transactions WHERE ride_id = %s", (ride_uuid,))
                checks["escrow_record_exists"] = cur.fetchone()[0] > 0
                
                cur.execute("SELECT COUNT(*) FROM payout_ledger WHERE idempotency_key LIKE %s", (f"%{ride_uuid}%",))
                checks["payout_record_exists"] = cur.fetchone()[0] > 0
        
        # Check for invoice
        try:
            order_data = self.redis.hgetall(f"order:{ride_uuid}")
            checks["invoice_exists"] = bool(order_data.get("invoice_id"))
        except Exception:
            pass
        
        completeness_score = sum(1 for v in checks.values() if v) / len(checks) * 100
        
        return {
            "ride_uuid": ride_uuid,
            "audit_checks": checks,
            "completeness_score": round(completeness_score, 2),
            "status": "COMPLETE" if completeness_score == 100 else "INCOMPLETE",
            "generated_at": datetime.utcnow().isoformat(),
        }
    
    def generate_monthly_audit_report(self, month: str, year: int) -> Dict[str, Any]:
        """
        Generate comprehensive monthly audit report for CEO review.
        
        Args:
            month: Month name
            year: Year
            
        Returns:
            Monthly audit report
        """
        fraud_scan = self.run_fraud_detection_scan()
        
        with self.provider.get_postgres_connection(self.service_name) as conn:
            with conn.cursor() as cur:
                # Get transaction volume metrics
                cur.execute("""
                    SELECT 
                        COUNT(*) as total_transactions,
                        SUM(amount) as total_volume
                    FROM wallet_transactions
                    WHERE created_at >= DATE_TRUNC('month', CURRENT_DATE)
                    AND created_at < DATE_TRUNC('month', CURRENT_DATE) + INTERVAL '1 month'
                """)
                
                row = cur.fetchone()
                total_transactions = int(row[0] or 0)
                total_volume = float(row[1] or 0)
                
                return {
                    "report_type": "MONTHLY_AUDIT",
                    "period": f"{month} {year}",
                    "transaction_metrics": {
                        "total_transactions": total_transactions,
                        "total_volume": round(total_volume, 2),
                    },
                    "fraud_detection": fraud_scan,
                    "audit_opinion": "CLEAN" if fraud_scan["total_alerts"] == 0 else "REQUIRES_REVIEW",
                    "recommendations": self._generate_recommendations(fraud_scan),
                    "generated_at": datetime.utcnow().isoformat(),
                }
    
    def _generate_recommendations(self, fraud_scan: Dict[str, Any]) -> List[str]:
        """Generate audit recommendations based on fraud scan results."""
        recommendations = []
        
        if fraud_scan["total_alerts"] > 5:
            recommendations.append("HIGH_ALERT: Implement additional fraud detection rules")
        
        if len(fraud_scan["alerts"]["duplicate_transactions"]) > 0:
            recommendations.append("Review duplicate transaction handling logic")
        
        if len(fraud_scan["alerts"]["unusually_large_transactions"]) > 0:
            recommendations.append("Implement manual approval for transactions >10x median")
        
        if len(fraud_scan["alerts"]["velocity_alerts"]) > 0:
            recommendations.append("Add rate limiting for wallet transactions")
        
        if not recommendations:
            recommendations.append("No critical issues detected. Continue monitoring.")
        
        return recommendations
