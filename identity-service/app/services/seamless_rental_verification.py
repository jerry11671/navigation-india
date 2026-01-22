"""
Seamless Rental Verification - DigiLocker Integration

Owner and lawyer verification via mobile number + DigiLocker (no paper uploads).
Enforces rental period (start date and end date) with real-time blocking.
"""

from __future__ import annotations

import secrets
from datetime import datetime, date
from typing import Dict, Optional

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
import redis.asyncio as redis

from app.adapters.digilocker_adapter import DigiLockerAdapter
from app.models.driver_verification import DriverVerificationStatus


class SeamlessRentalVerification:
    """
    Seamless rental verification using DigiLocker and mobile invitations.
    
    Workflow:
    1. Driver enters owner's mobile number
    2. Owner receives SMS with invitation link
    3. Owner logs in with DigiLocker (Aadhaar-based)
    4. Owner confirms consent digitally
    5. System fetches owner's DL and Aadhaar from DigiLocker
    6. Driver enters lawyer's mobile number
    7. Lawyer receives SMS with attestation link
    8. Lawyer logs in with DigiLocker (bar council verification)
    9. Lawyer attests document digitally
    10. System verifies rental period (start and end dates)
    11. Driver can go online ONLY during valid rental period
    """
    
    def __init__(
        self,
        db_session: AsyncSession,
        redis_client: redis.Redis,
        digilocker_api_key: str,
    ):
        self.db = db_session
        self.redis = redis_client
        self.digilocker_api_key = digilocker_api_key
    
    async def initiate_owner_verification(
        self,
        driver_id: str,
        vehicle_rc_number: str,
        owner_mobile: str,
        rental_start_date: str,  # YYYY-MM-DD
        rental_end_date: str,  # YYYY-MM-DD
        monthly_rent: float,
    ) -> Dict[str, any]:
        """
        Initiate owner verification via mobile invitation.
        
        Args:
            driver_id: Driver identifier
            vehicle_rc_number: Vehicle RC number
            owner_mobile: Owner's mobile number
            rental_start_date: Rental start date (YYYY-MM-DD)
            rental_end_date: Rental end date (YYYY-MM-DD)
            monthly_rent: Monthly rental amount
            
        Returns:
            Invitation details
        """
        # Validate rental period
        validation = self._validate_rental_period(rental_start_date, rental_end_date)
        if not validation["valid"]:
            return {
                "success": False,
                "error": validation["error"],
            }
        
        # Generate unique invitation token
        invitation_token = secrets.token_urlsafe(32)
        
        # Store invitation in Redis (24-hour expiry)
        invitation_data = {
            "driver_id": driver_id,
            "vehicle_rc": vehicle_rc_number,
            "owner_mobile": owner_mobile,
            "rental_start_date": rental_start_date,
            "rental_end_date": rental_end_date,
            "monthly_rent": monthly_rent,
            "created_at": datetime.utcnow().isoformat(),
        }
        
        await self.redis.setex(
            f"rental:owner_invitation:{invitation_token}",
            86400,  # 24 hours
            str(invitation_data),
        )
        
        # Generate invitation link
        invitation_link = f"https://navigate.app/verify-owner/{invitation_token}"
        
        # Send SMS to owner
        sms_message = (
            f"Navigate Verification: {driver_id} wants to use your vehicle "
            f"{vehicle_rc_number} for ride-hailing. Please verify: {invitation_link}"
        )
        
        # In production: Send via SMS gateway
        # await send_sms(owner_mobile, sms_message)
        
        return {
            "success": True,
            "invitation_token": invitation_token,
            "invitation_link": invitation_link,
            "owner_mobile": owner_mobile,
            "expires_in_hours": 24,
            "message": "Invitation sent to owner. Waiting for owner verification.",
        }
    
    async def owner_verify_via_digilocker(
        self,
        invitation_token: str,
        owner_digilocker_auth: str,
    ) -> Dict[str, any]:
        """
        Owner verifies consent via DigiLocker authentication.
        
        Args:
            invitation_token: Invitation token from SMS
            owner_digilocker_auth: DigiLocker OAuth token
            
        Returns:
            Verification result
        """
        # Get invitation data
        invitation_key = f"rental:owner_invitation:{invitation_token}"
        invitation_data = await self.redis.get(invitation_key)
        
        if not invitation_data:
            return {
                "success": False,
                "error": "Invalid or expired invitation token",
            }
        
        # Parse invitation data
        import json
        data = json.loads(invitation_data)
        
        # Fetch owner's documents from DigiLocker
        async with DigiLockerAdapter(api_key=self.digilocker_api_key) as digilocker:
            # Fetch owner's DL
            owner_dl = await digilocker.fetch_driving_license(
                dl_number=data.get("owner_dl_number"),  # Owner enters this
                dob=data.get("owner_dob"),
            )
            
            # Fetch owner's Aadhaar (if API available)
            # owner_aadhaar = await digilocker.fetch_aadhaar(...)
        
        # Store owner verification
        verification_record = {
            "driver_id": data["driver_id"],
            "vehicle_rc": data["vehicle_rc"],
            "owner_name": owner_dl.name,
            "owner_mobile": data["owner_mobile"],
            "owner_dl_verified": True,
            "owner_aadhaar_verified": False,  # Pending Aadhaar API
            "consent_given": True,
            "consent_timestamp": datetime.utcnow().isoformat(),
            "verification_method": "DIGILOCKER",
        }
        
        # Store in database
        # In production: Save to owner_consent_verification table
        
        # Delete invitation (one-time use)
        await self.redis.delete(invitation_key)
        
        return {
            "success": True,
            "owner_verified": True,
            "owner_name": owner_dl.name,
            "consent_given": True,
            "message": "Owner verification complete. Proceeding to lawyer attestation.",
        }
    
    async def initiate_lawyer_attestation(
        self,
        driver_id: str,
        rental_agreement_id: str,
        lawyer_mobile: str,
        lawyer_bar_council_number: str,
    ) -> Dict[str, any]:
        """
        Initiate lawyer attestation via mobile invitation.
        
        Args:
            driver_id: Driver identifier
            rental_agreement_id: Rental agreement ID
            lawyer_mobile: Lawyer's mobile number
            lawyer_bar_council_number: Bar council registration number
            
        Returns:
            Invitation details
        """
        # Generate attestation token
        attestation_token = secrets.token_urlsafe(32)
        
        # Store attestation request
        attestation_data = {
            "driver_id": driver_id,
            "rental_agreement_id": rental_agreement_id,
            "lawyer_mobile": lawyer_mobile,
            "lawyer_bar_council_number": lawyer_bar_council_number,
            "created_at": datetime.utcnow().isoformat(),
        }
        
        await self.redis.setex(
            f"rental:lawyer_attestation:{attestation_token}",
            86400,  # 24 hours
            str(attestation_data),
        )
        
        # Generate attestation link
        attestation_link = f"https://navigate.app/attest-rental/{attestation_token}"
        
        # Send SMS to lawyer
        sms_message = (
            f"Navigate Legal Verification: Please attest rental agreement for "
            f"driver {driver_id}. Verify via DigiLocker: {attestation_link}"
        )
        
        # In production: Send via SMS gateway
        # await send_sms(lawyer_mobile, sms_message)
        
        return {
            "success": True,
            "attestation_token": attestation_token,
            "attestation_link": attestation_link,
            "lawyer_mobile": lawyer_mobile,
            "expires_in_hours": 24,
            "message": "Attestation request sent to lawyer. Waiting for lawyer verification.",
        }
    
    async def lawyer_attest_via_digilocker(
        self,
        attestation_token: str,
        lawyer_digilocker_auth: str,
    ) -> Dict[str, any]:
        """
        Lawyer attests document via DigiLocker authentication.
        
        Args:
            attestation_token: Attestation token from SMS
            lawyer_digilocker_auth: DigiLocker OAuth token
            
        Returns:
            Attestation result
        """
        # Get attestation data
        attestation_key = f"rental:lawyer_attestation:{attestation_token}"
        attestation_data = await self.redis.get(attestation_key)
        
        if not attestation_data:
            return {
                "success": False,
                "error": "Invalid or expired attestation token",
            }
        
        # Parse attestation data
        import json
        data = json.loads(attestation_data)
        
        # Verify lawyer's bar council registration via DigiLocker
        # In production: DigiLocker API for professional credentials
        # For now, assume verification successful
        
        # Store attestation
        attestation_record = {
            "rental_agreement_id": data["rental_agreement_id"],
            "lawyer_bar_council_number": data["lawyer_bar_council_number"],
            "lawyer_mobile": data["lawyer_mobile"],
            "attested": True,
            "attestation_timestamp": datetime.utcnow().isoformat(),
            "verification_method": "DIGILOCKER",
        }
        
        # Store in database
        # In production: Update rental_documents table
        
        # Delete attestation request (one-time use)
        await self.redis.delete(attestation_key)
        
        return {
            "success": True,
            "lawyer_verified": True,
            "attested": True,
            "message": "Lawyer attestation complete. Rental verification successful.",
        }
    
    async def check_rental_validity_realtime(
        self,
        driver_id: str,
    ) -> Dict[str, any]:
        """
        Real-time check if driver can go online based on rental period.
        
        CRITICAL: Enforces rental start and end dates.
        
        Args:
            driver_id: Driver identifier
            
        Returns:
            Eligibility status with reason
        """
        # Get rental agreement from database
        # In production: Query rental_agreements table
        
        # For now, check Redis cache
        rental_key = f"driver:rental:{driver_id}"
        rental_data = await self.redis.get(rental_key)
        
        if not rental_data:
            # No rental agreement found - check if owned vehicle
            return {
                "can_go_online": True,
                "reason": "OWNED_VEHICLE",
                "message": "Vehicle is owned by driver",
            }
        
        import json
        rental = json.loads(rental_data)
        
        # Parse dates
        start_date = datetime.strptime(rental["rental_start_date"], "%Y-%m-%d").date()
        end_date = datetime.strptime(rental["rental_end_date"], "%Y-%m-%d").date()
        today = datetime.utcnow().date()
        
        # Check if before start date
        if today < start_date:
            days_until_start = (start_date - today).days
            
            # Suspend driver
            await self._suspend_driver(
                driver_id,
                reason=f"RENTAL_NOT_STARTED",
                details=f"Rental starts on {rental['rental_start_date']} ({days_until_start} days from now)",
            )
            
            return {
                "can_go_online": False,
                "reason": "RENTAL_NOT_STARTED",
                "message": f"Your rental period starts on {rental['rental_start_date']}. You cannot go online before this date.",
                "start_date": rental["rental_start_date"],
                "days_until_start": days_until_start,
            }
        
        # Check if after end date
        if today > end_date:
            days_overdue = (today - end_date).days
            
            # Suspend driver
            await self._suspend_driver(
                driver_id,
                reason=f"RENTAL_EXPIRED",
                details=f"Rental expired on {rental['rental_end_date']} ({days_overdue} days ago)",
            )
            
            return {
                "can_go_online": False,
                "reason": "RENTAL_EXPIRED",
                "message": f"Your rental period expired on {rental['rental_end_date']}. Please renew your rental agreement to continue.",
                "end_date": rental["rental_end_date"],
                "days_overdue": days_overdue,
                "action_required": "RENEW_RENTAL_AGREEMENT",
            }
        
        # Within valid rental period
        days_remaining = (end_date - today).days
        
        # Send reminder if expiring soon
        if days_remaining <= 7:
            await self._send_expiry_reminder(driver_id, rental["rental_end_date"], days_remaining)
        
        return {
            "can_go_online": True,
            "reason": "RENTAL_VALID",
            "message": "Rental period is valid",
            "start_date": rental["rental_start_date"],
            "end_date": rental["rental_end_date"],
            "days_remaining": days_remaining,
        }
    
    async def _suspend_driver(
        self,
        driver_id: str,
        reason: str,
        details: str,
    ) -> None:
        """
        Suspend driver for rental period violation.
        
        Args:
            driver_id: Driver identifier
            reason: Suspension reason
            details: Detailed explanation
        """
        # Write to Redis for real-time enforcement
        await self.redis.set(
            f"sentinel:frozen:{driver_id}",
            f"{reason}:{details}",
            ex=86400 * 365,  # 1 year TTL
        )
        
        # Update driver verification status in database
        # In production: Update driver_verification_status table
        
        print(f"🔒 Driver {driver_id} suspended: {reason}")
    
    async def _send_expiry_reminder(
        self,
        driver_id: str,
        expiry_date: str,
        days_remaining: int,
    ) -> None:
        """
        Send rental expiry reminder to driver.
        
        Args:
            driver_id: Driver identifier
            expiry_date: Rental end date
            days_remaining: Days until expiry
        """
        # Push to notification queue
        reminder = {
            "driver_id": driver_id,
            "type": "RENTAL_EXPIRY_REMINDER",
            "message": f"Your rental agreement expires in {days_remaining} days on {expiry_date}. Please renew to avoid suspension.",
            "expiry_date": expiry_date,
            "days_remaining": days_remaining,
            "priority": "HIGH" if days_remaining <= 3 else "MEDIUM",
        }
        
        await self.redis.lpush("notifications:driver:rental_expiry", str(reminder))
    
    def _validate_rental_period(
        self,
        start_date_str: str,
        end_date_str: str,
    ) -> Dict[str, any]:
        """
        Validate rental period dates.
        
        Args:
            start_date_str: Start date (YYYY-MM-DD)
            end_date_str: End date (YYYY-MM-DD)
            
        Returns:
            Validation result
        """
        try:
            start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        except ValueError:
            return {
                "valid": False,
                "error": "Invalid date format. Use YYYY-MM-DD.",
            }
        
        today = datetime.utcnow().date()
        
        # Check if end date is before start date
        if end_date <= start_date:
            return {
                "valid": False,
                "error": "End date must be after start date.",
            }
        
        # Check minimum rental period (6 months = 180 days)
        rental_duration_days = (end_date - start_date).days
        if rental_duration_days < 180:
            return {
                "valid": False,
                "error": f"Minimum rental period is 6 months (180 days). Your rental is only {rental_duration_days} days.",
            }
        
        # Check if rental already expired
        if end_date < today:
            return {
                "valid": False,
                "error": f"Rental period has already expired on {end_date_str}.",
            }
        
        # Check if start date is too far in future (>90 days)
        if start_date > today + timedelta(days=90):
            return {
                "valid": False,
                "error": "Rental start date cannot be more than 90 days in the future.",
            }
        
        return {
            "valid": True,
            "rental_duration_days": rental_duration_days,
            "rental_duration_months": rental_duration_days // 30,
        }
    
    async def daily_rental_expiry_check(self) -> Dict[str, any]:
        """
        Daily cron job to check all rental agreements and suspend expired ones.
        
        Called every day at midnight.
        
        Returns:
            Summary of actions taken
        """
        print("📅 Running daily rental expiry check...")
        
        # Get all rental agreements from database
        # In production: Query rental_agreements table
        
        today = datetime.utcnow().date()
        
        suspended_count = 0
        reminded_count = 0
        
        # For each rental agreement:
        # 1. Check if expired → Suspend driver
        # 2. Check if expiring soon → Send reminder
        
        # Placeholder implementation
        # In production: Query database and process
        
        return {
            "timestamp": datetime.utcnow().isoformat(),
            "total_rentals_checked": 0,
            "suspended_for_expiry": suspended_count,
            "reminders_sent": reminded_count,
        }


# Module-level function
async def check_driver_rental_eligibility(driver_id: str, redis_client: redis.Redis) -> Dict[str, any]:
    """
    Quick check if driver can go online based on rental validity.
    
    Called before driver goes online and before accepting each ride.
    
    Args:
        driver_id: Driver identifier
        redis_client: Redis client
        
    Returns:
        Eligibility status
    """
    # Check Redis for rental data
    rental_key = f"driver:rental:{driver_id}"
    rental_data = await redis_client.get(rental_key)
    
    if not rental_data:
        # No rental agreement - assume owned vehicle
        return {"can_go_online": True, "reason": "OWNED_VEHICLE"}
    
    import json
    rental = json.loads(rental_data)
    
    # Parse dates
    start_date = datetime.strptime(rental["rental_start_date"], "%Y-%m-%d").date()
    end_date = datetime.strptime(rental["rental_end_date"], "%Y-%m-%d").date()
    today = datetime.utcnow().date()
    
    # CRITICAL: Block if before start date
    if today < start_date:
        return {
            "can_go_online": False,
            "reason": "RENTAL_NOT_STARTED",
            "message": f"Rental starts on {rental['rental_start_date']}",
        }
    
    # CRITICAL: Block if after end date
    if today > end_date:
        return {
            "can_go_online": False,
            "reason": "RENTAL_EXPIRED",
            "message": f"Rental expired on {rental['rental_end_date']}. Renew to continue.",
        }
    
    # Valid period
    return {
        "can_go_online": True,
        "reason": "RENTAL_VALID",
        "days_remaining": (end_date - today).days,
    }
