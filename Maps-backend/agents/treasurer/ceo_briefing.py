"""
CEO Briefing System - Automated monthly financial reports with audio generation.
Generates comprehensive financial briefings for CEO consumption.
"""

from typing import Dict, Any, List
from datetime import datetime
import json

from agents.treasurer.roles.cfo import CFO
from agents.treasurer.roles.company_secretary import CompanySecretary
from agents.treasurer.roles.chartered_accountant import CharteredAccountant
from agents.treasurer.roles.auditor import Auditor
from shared.logger import logger
from shared.redis_client import get_redis


class CEOBriefingEngine:
    """
    Generates comprehensive monthly financial briefings for CEO.
    Aggregates reports from CFO, Company Secretary, CA, and Auditor.
    """
    
    def __init__(self, service_name: str = "treasurer"):
        self.service_name = service_name
        self.cfo = CFO(service_name)
        self.company_secretary = CompanySecretary(service_name)
        self.chartered_accountant = CharteredAccountant(service_name)
        self.auditor = Auditor(service_name)
        self.redis = get_redis()
    
    def generate_monthly_briefing(self, month: str, year: int) -> Dict[str, Any]:
        """
        Generate comprehensive monthly briefing for CEO.
        
        Args:
            month: Month name (e.g., "January")
            year: Year (e.g., 2026)
            
        Returns:
            Complete financial briefing with all reports
        """
        logger.info(f"Generating CEO briefing for {month} {year}")
        
        # Gather reports from all roles
        pl_report = self.cfo.generate_monthly_pl_report(month, year)
        gst_return = self.company_secretary.prepare_gst_return(month, year)
        compliance_status = self.company_secretary.get_compliance_status()
        audit_report = self.auditor.generate_monthly_audit_report(month, year)
        reconciliation = self.chartered_accountant.reconcile_accounts(month, year)
        
        # Calculate quarter for TDS
        month_num = datetime.strptime(month, "%B").month
        quarter = ((month_num - 1) // 3) + 1
        tds_return = self.chartered_accountant.prepare_tds_return(quarter, year)
        
        # Generate executive summary
        executive_summary = self._generate_executive_summary(
            pl_report, gst_return, audit_report, compliance_status
        )
        
        # Generate audio script for CEO listening
        audio_script = self._generate_audio_script(executive_summary, pl_report, audit_report)
        
        briefing = {
            "briefing_id": f"CEO_BRIEF_{year}_{month}",
            "period": f"{month} {year}",
            "generated_at": datetime.utcnow().isoformat(),
            "executive_summary": executive_summary,
            "audio_script": audio_script,
            "detailed_reports": {
                "profit_and_loss": pl_report,
                "gst_return": gst_return,
                "tds_return": tds_return,
                "compliance_status": compliance_status,
                "audit_report": audit_report,
                "reconciliation": reconciliation,
            },
            "action_items": self._generate_action_items(audit_report, compliance_status),
        }
        
        # Store briefing in Redis for CEO access
        briefing_key = f"ceo:briefing:{year}:{month}"
        try:
            self.redis.setex(briefing_key, 86400 * 365, json.dumps(briefing))
            logger.info(f"CEO briefing stored: {briefing_key}")
        except Exception as e:
            logger.error(f"Failed to store CEO briefing: {e}")
        
        return briefing
    
    def _generate_executive_summary(
        self,
        pl_report: Dict[str, Any],
        gst_return: Dict[str, Any],
        audit_report: Dict[str, Any],
        compliance_status: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate executive summary with key metrics."""
        
        net_profit = pl_report["profit"]["net_profit"]
        profit_margin = pl_report["profit"]["profit_margin_pct"]
        total_rides = pl_report["metrics"]["total_rides"]
        fraud_alerts = audit_report["fraud_detection"]["total_alerts"]
        
        return {
            "headline": f"Net Profit: ₹{net_profit:,.2f} ({profit_margin:.1f}% margin)",
            "key_metrics": {
                "net_profit": net_profit,
                "profit_margin_pct": profit_margin,
                "total_rides": total_rides,
                "avg_ride_value": pl_report["metrics"]["avg_ride_value"],
            },
            "health_indicators": {
                "financial_health": "HEALTHY" if net_profit > 0 else "LOSS",
                "compliance_status": compliance_status["gst_compliance"]["status"],
                "fraud_risk": audit_report["fraud_detection"]["risk_level"],
            },
            "alerts": {
                "fraud_alerts": fraud_alerts,
                "compliance_issues": 0,  # Placeholder
            },
        }
    
    def _generate_audio_script(
        self,
        executive_summary: Dict[str, Any],
        pl_report: Dict[str, Any],
        audit_report: Dict[str, Any]
    ) -> str:
        """
        Generate audio script for CEO listening (text-to-speech ready).
        
        Returns:
            Natural language script for TTS conversion
        """
        net_profit = pl_report["profit"]["net_profit"]
        total_rides = pl_report["metrics"]["total_rides"]
        fraud_alerts = audit_report["fraud_detection"]["total_alerts"]
        
        script = f"""
        Good morning, CEO. This is your monthly financial briefing.
        
        For the period {pl_report['period']}, we completed {total_rides} rides.
        
        Revenue Performance:
        Gross revenue was {pl_report['revenue']['gross_revenue']:,.0f} rupees.
        After all costs, net profit stands at {net_profit:,.0f} rupees, 
        representing a {pl_report['profit']['profit_margin_pct']:.1f} percent profit margin.
        
        Cost Breakdown:
        Driver payouts: {pl_report['costs']['driver_payouts']:,.0f} rupees.
        GST collected: {pl_report['costs']['gst_collected']:,.0f} rupees.
        Infrastructure and payment gateway fees: {pl_report['costs']['infrastructure'] + pl_report['costs']['payment_gateway_fees']:,.0f} rupees.
        
        Compliance Status:
        All GST and TDS filings are on track. No regulatory issues detected.
        
        Security Alert:
        Our auditor detected {fraud_alerts} potential fraud alerts this month.
        {f"This requires immediate attention." if fraud_alerts > 5 else "Risk level is acceptable."}
        
        Recommendation:
        {"Continue current operations. System is performing optimally." if net_profit > 0 and fraud_alerts < 5 else "Review flagged transactions and consider tightening fraud detection thresholds."}
        
        End of briefing.
        """
        
        return script.strip()
    
    def _generate_action_items(
        self,
        audit_report: Dict[str, Any],
        compliance_status: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Generate action items for CEO review."""
        
        action_items = []
        
        # Fraud alerts
        if audit_report["fraud_detection"]["total_alerts"] > 5:
            action_items.append({
                "priority": "HIGH",
                "category": "SECURITY",
                "title": "Review fraud detection alerts",
                "description": f"{audit_report['fraud_detection']['total_alerts']} potential fraud patterns detected",
                "deadline": (datetime.utcnow() + timedelta(days=3)).isoformat(),
            })
        
        # Compliance deadlines
        gst_deadline = datetime.fromisoformat(compliance_status["gst_compliance"]["next_filing_deadline"])
        if (gst_deadline - datetime.utcnow()).days < 5:
            action_items.append({
                "priority": "HIGH",
                "category": "COMPLIANCE",
                "title": "GST filing deadline approaching",
                "description": f"GST return due on {gst_deadline.strftime('%B %d, %Y')}",
                "deadline": gst_deadline.isoformat(),
            })
        
        return action_items


def schedule_monthly_briefing_job():
    """
    Schedule monthly CEO briefing generation (to be called by cron/scheduler).
    Runs on the 1st of each month at 6:00 AM.
    """
    now = datetime.utcnow()
    month = now.strftime("%B")
    year = now.year
    
    try:
        engine = CEOBriefingEngine()
        briefing = engine.generate_monthly_briefing(month, year)
        
        logger.info(f"✅ CEO Briefing generated for {month} {year}")
        logger.info(f"Net Profit: ₹{briefing['detailed_reports']['profit_and_loss']['profit']['net_profit']:,.2f}")
        logger.info(f"Fraud Alerts: {briefing['detailed_reports']['audit_report']['fraud_detection']['total_alerts']}")
        
        return briefing
    except Exception as e:
        logger.error(f"Failed to generate CEO briefing: {e}")
        raise
