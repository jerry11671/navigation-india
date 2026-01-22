"""
CLO Integration for Driver Verification

Chief Legal Officer's responsibility for driver verification compliance:
- Monitor MVA (Motor Vehicles Act) compliance
- Ensure no expired documents in active drivers
- Track verification audit trail
- Generate compliance reports
- Auto-suspend non-compliant drivers
"""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx


class DriverVerificationCLO:
    """
    CLO's driver verification compliance monitor.
    
    Responsibilities:
    - Daily compliance scans
    - Expired document detection
    - Automatic suspension enforcement
    - Legal risk assessment
    - Compliance reporting
    """
    
    def __init__(self, *, identity_service_url: str):
        self.identity_service_url = identity_service_url.rstrip("/")
    
    async def daily_compliance_check(self) -> Dict[str, Any]:
        """
        Daily compliance check - CLO's primary responsibility.
        
        Actions:
        1. Scan all documents for expiry
        2. Process expiry queue (reminders + suspensions)
        3. Generate compliance report
        
        Returns:
            Compliance status report
        """
        print("⚖️ CLO: Running daily driver verification compliance check...")
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Scan for expiring documents
            scan_response = await client.post(
                f"{self.identity_service_url}/driver/admin/scan-expiring",
                headers={"X-Admin-Id": "SYSTEM:CLO"},
            )
            scan_result = scan_response.json()
            
            # Process expiry queue
            process_response = await client.post(
                f"{self.identity_service_url}/driver/admin/process-expiry-queue",
                headers={"X-Admin-Id": "SYSTEM:CLO"},
            )
            process_result = process_response.json()
        
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "scan": scan_result,
            "actions": process_result,
            "compliance_status": self._assess_compliance_status(scan_result, process_result),
        }
        
        # Alert if critical issues
        if scan_result.get("expired", 0) > 0:
            print(f"🚨 CLO ALERT: {scan_result['expired']} drivers with EXPIRED documents")
        
        if process_result.get("suspensions_triggered", 0) > 0:
            print(f"🔒 CLO: Suspended {process_result['suspensions_triggered']} drivers for compliance")
        
        return report
    
    def _assess_compliance_status(
        self,
        scan_result: Dict[str, Any],
        process_result: Dict[str, Any],
    ) -> str:
        """
        Assess overall compliance status.
        
        Returns: COMPLIANT | AT_RISK | NON_COMPLIANT
        """
        expired = scan_result.get("expired", 0)
        expiring_soon = scan_result.get("expiring_soon", 0)
        
        if expired > 0:
            return "NON_COMPLIANT"
        elif expiring_soon > 10:
            return "AT_RISK"
        else:
            return "COMPLIANT"
    
    async def check_driver_legal_eligibility(self, driver_id: str) -> Dict[str, Any]:
        """
        Check if driver is legally eligible to operate.
        
        CLO: Real-time compliance gate before driver goes online.
        
        Returns:
            Legal eligibility status with reasons
        """
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{self.identity_service_url}/driver/eligibility/{driver_id}",
            )
            return response.json()
    
    async def generate_compliance_report(
        self,
        *,
        start_date: str,
        end_date: str,
    ) -> Dict[str, Any]:
        """
        Generate comprehensive compliance report.
        
        CLO: Monthly/quarterly compliance reporting for regulators.
        
        Args:
            start_date: YYYY-MM-DD
            end_date: YYYY-MM-DD
        
        Returns:
            Detailed compliance report
        """
        print(f"📊 CLO: Generating compliance report ({start_date} to {end_date})...")
        
        # In production, query identity-service audit tables
        # For now, return structure
        
        return {
            "report_period": {
                "start_date": start_date,
                "end_date": end_date,
            },
            "summary": {
                "total_drivers_verified": 0,
                "active_verified_drivers": 0,
                "suspended_for_expired_docs": 0,
                "pending_verification": 0,
            },
            "document_statistics": {
                "driving_licenses_verified": 0,
                "vehicle_rcs_verified": 0,
                "aadhaar_verified": 0,
                "expired_documents_detected": 0,
                "reminders_sent": 0,
            },
            "compliance_incidents": [],
            "legal_risks": [],
            "recommendations": [
                "Continue daily compliance scans",
                "Monitor expiry trends",
                "Ensure timely driver communication",
            ],
        }
    
    def assess_legal_risk(self, verification_status: Dict[str, Any]) -> Dict[str, Any]:
        """
        Assess legal risk of driver verification status.
        
        CLO: Risk assessment for legal liability.
        
        Returns:
            Risk assessment with mitigation
        """
        if verification_status.get("is_suspended"):
            return {
                "risk_level": "NONE",
                "reason": "Driver is suspended - no legal risk",
            }
        
        if not verification_status.get("can_accept_rides"):
            return {
                "risk_level": "MEDIUM",
                "reason": "Driver verification incomplete",
                "mitigation": "Block ride acceptance until verified",
            }
        
        # Check expiry dates
        next_expiry = verification_status.get("next_expiry_date")
        if next_expiry:
            try:
                expiry_dt = datetime.strptime(next_expiry, "%Y-%m-%d")
                days_until_expiry = (expiry_dt.date() - datetime.utcnow().date()).days
                
                if days_until_expiry < 0:
                    return {
                        "risk_level": "CRITICAL",
                        "reason": f"Document expired {abs(days_until_expiry)} days ago",
                        "mitigation": "IMMEDIATE SUSPENSION REQUIRED",
                    }
                elif days_until_expiry < 7:
                    return {
                        "risk_level": "HIGH",
                        "reason": f"Document expires in {days_until_expiry} days",
                        "mitigation": "Send urgent renewal reminder",
                    }
            except ValueError:
                pass
        
        return {
            "risk_level": "LOW",
            "reason": "All documents verified and valid",
        }
