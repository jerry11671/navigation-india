"""
DigiLocker Vehicle Fitness Validation
Validates vehicle documents (RC, Fitness, Insurance) via DigiLocker API
CRITICAL: Even expedited Gold Premium requests must pass fitness validation
"""
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime, timedelta
import httpx

logger = logging.getLogger(__name__)


class DigiLockerValidator:
    """
    DigiLocker integration for vehicle document validation
    
    Documents validated:
    - RC Book (Registration Certificate)
    - Fitness Certificate
    - Insurance Policy
    
    IMPORTANT: No vehicle can be approved without valid fitness certificate,
    regardless of payment (including ₹2,500 expedite fee)
    """
    
    def __init__(self, api_url: str, api_key: str):
        self.api_url = api_url
        self.api_key = api_key
        self.timeout = 30.0
    
    async def validate_vehicle_documents(
        self,
        vehicle_registration: str,
        digilocker_consent_token: str,
        owner_id: str
    ) -> Dict[str, Any]:
        """
        Validate all required vehicle documents via DigiLocker
        
        Returns validation result with:
        - RC validation status
        - Fitness certificate validation
        - Insurance validation
        - Expiry dates
        - Document metadata
        
        REJECT vehicle if:
        - Fitness certificate missing
        - Fitness certificate expired
        - RC not found or invalid
        - Insurance expired
        """
        validation_result = {
            "valid": False,
            "rc_validated": False,
            "fitness_validated": False,
            "insurance_validated": False,
            "errors": [],
            "warnings": [],
            "documents": {}
        }
        
        # Validate RC Book
        rc_result = await self._validate_rc_book(
            vehicle_registration,
            digilocker_consent_token,
            owner_id
        )
        
        if rc_result["valid"]:
            validation_result["rc_validated"] = True
            validation_result["documents"]["rc_book"] = rc_result["document"]
        else:
            validation_result["errors"].append(f"RC validation failed: {rc_result['error']}")
        
        # CRITICAL: Validate Fitness Certificate
        fitness_result = await self._validate_fitness_certificate(
            vehicle_registration,
            digilocker_consent_token
        )
        
        if fitness_result["valid"]:
            validation_result["fitness_validated"] = True
            validation_result["documents"]["fitness_certificate"] = fitness_result["document"]
        else:
            validation_result["errors"].append(
                f"FITNESS VALIDATION FAILED: {fitness_result['error']} - "
                "Vehicle cannot be approved without valid fitness certificate"
            )
        
        # Validate Insurance
        insurance_result = await self._validate_insurance(
            vehicle_registration,
            digilocker_consent_token
        )
        
        if insurance_result["valid"]:
            validation_result["insurance_validated"] = True
            validation_result["documents"]["insurance"] = insurance_result["document"]
        else:
            validation_result["errors"].append(f"Insurance validation failed: {insurance_result['error']}")
        
        # Overall validation: ALL must pass
        validation_result["valid"] = (
            validation_result["rc_validated"] and
            validation_result["fitness_validated"] and
            validation_result["insurance_validated"]
        )
        
        if not validation_result["valid"]:
            logger.warning(
                f"Vehicle {vehicle_registration} failed DigiLocker validation. "
                f"Errors: {validation_result['errors']}"
            )
        
        return validation_result
    
    async def _validate_rc_book(
        self,
        vehicle_registration: str,
        consent_token: str,
        owner_id: str
    ) -> Dict[str, Any]:
        """Validate RC Book via DigiLocker"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_url}/api/v1/documents/rc",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "registration_number": vehicle_registration,
                        "consent_token": consent_token,
                        "owner_id": owner_id
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Validate RC data
                    if data.get("status") == "VALID":
                        return {
                            "valid": True,
                            "document": {
                                "registration_number": data.get("registration_number"),
                                "owner_name": data.get("owner_name"),
                                "vehicle_class": data.get("vehicle_class"),
                                "fuel_type": data.get("fuel_type"),
                                "manufacturer": data.get("manufacturer"),
                                "model": data.get("model"),
                                "registration_date": data.get("registration_date"),
                                "validated_at": datetime.utcnow().isoformat(),
                                "digilocker_verified": True
                            }
                        }
                    else:
                        return {
                            "valid": False,
                            "error": data.get("error", "RC validation failed")
                        }
                else:
                    return {
                        "valid": False,
                        "error": f"DigiLocker API error: {response.status_code}"
                    }
        
        except Exception as e:
            logger.error(f"RC validation error: {e}")
            return {
                "valid": False,
                "error": f"Exception during RC validation: {str(e)}"
            }
    
    async def _validate_fitness_certificate(
        self,
        vehicle_registration: str,
        consent_token: str
    ) -> Dict[str, Any]:
        """
        CRITICAL: Validate Fitness Certificate
        
        Reject if:
        - No fitness certificate found
        - Certificate expired
        - Certificate invalid
        
        This check cannot be bypassed, even for expedited Gold Premium
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_url}/api/v1/documents/fitness",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "registration_number": vehicle_registration,
                        "consent_token": consent_token
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get("status") == "VALID":
                        # Check expiry
                        expiry_date_str = data.get("expiry_date")
                        if not expiry_date_str:
                            return {
                                "valid": False,
                                "error": "Fitness certificate has no expiry date"
                            }
                        
                        expiry_date = datetime.fromisoformat(expiry_date_str.replace('Z', '+00:00'))
                        
                        if expiry_date < datetime.utcnow():
                            return {
                                "valid": False,
                                "error": f"Fitness certificate EXPIRED on {expiry_date.date()}"
                            }
                        
                        # Check if expiring soon (30 days)
                        days_until_expiry = (expiry_date - datetime.utcnow()).days
                        warning = None
                        if days_until_expiry <= 30:
                            warning = f"Fitness certificate expires in {days_until_expiry} days"
                        
                        return {
                            "valid": True,
                            "warning": warning,
                            "document": {
                                "certificate_number": data.get("certificate_number"),
                                "issue_date": data.get("issue_date"),
                                "expiry_date": expiry_date_str,
                                "days_until_expiry": days_until_expiry,
                                "issuing_authority": data.get("issuing_authority"),
                                "vehicle_class": data.get("vehicle_class"),
                                "validated_at": datetime.utcnow().isoformat(),
                                "digilocker_verified": True
                            }
                        }
                    
                    elif data.get("status") == "NOT_FOUND":
                        return {
                            "valid": False,
                            "error": "NO FITNESS CERTIFICATE FOUND in DigiLocker. "
                                   "Vehicle cannot be approved without fitness certificate."
                        }
                    else:
                        return {
                            "valid": False,
                            "error": data.get("error", "Fitness certificate validation failed")
                        }
                
                elif response.status_code == 404:
                    return {
                        "valid": False,
                        "error": "NO FITNESS CERTIFICATE FOUND. Required for vehicle approval."
                    }
                else:
                    return {
                        "valid": False,
                        "error": f"DigiLocker API error: {response.status_code}"
                    }
        
        except Exception as e:
            logger.error(f"Fitness validation error: {e}")
            return {
                "valid": False,
                "error": f"Exception during fitness validation: {str(e)}"
            }
    
    async def _validate_insurance(
        self,
        vehicle_registration: str,
        consent_token: str
    ) -> Dict[str, Any]:
        """Validate Insurance Policy via DigiLocker"""
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.api_url}/api/v1/documents/insurance",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "registration_number": vehicle_registration,
                        "consent_token": consent_token
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get("status") == "VALID":
                        # Check expiry
                        expiry_date_str = data.get("expiry_date")
                        if not expiry_date_str:
                            return {
                                "valid": False,
                                "error": "Insurance policy has no expiry date"
                            }
                        
                        expiry_date = datetime.fromisoformat(expiry_date_str.replace('Z', '+00:00'))
                        
                        if expiry_date < datetime.utcnow():
                            return {
                                "valid": False,
                                "error": f"Insurance EXPIRED on {expiry_date.date()}"
                            }
                        
                        # Check if expiring soon (15 days)
                        days_until_expiry = (expiry_date - datetime.utcnow()).days
                        warning = None
                        if days_until_expiry <= 15:
                            warning = f"Insurance expires in {days_until_expiry} days"
                        
                        return {
                            "valid": True,
                            "warning": warning,
                            "document": {
                                "policy_number": data.get("policy_number"),
                                "insurer_name": data.get("insurer_name"),
                                "policy_type": data.get("policy_type"),
                                "coverage_amount": data.get("coverage_amount"),
                                "issue_date": data.get("issue_date"),
                                "expiry_date": expiry_date_str,
                                "days_until_expiry": days_until_expiry,
                                "validated_at": datetime.utcnow().isoformat(),
                                "digilocker_verified": True
                            }
                        }
                    else:
                        return {
                            "valid": False,
                            "error": data.get("error", "Insurance validation failed")
                        }
                else:
                    return {
                        "valid": False,
                        "error": f"DigiLocker API error: {response.status_code}"
                    }
        
        except Exception as e:
            logger.error(f"Insurance validation error: {e}")
            return {
                "valid": False,
                "error": f"Exception during insurance validation: {str(e)}"
            }
    
    async def purge_expired_documents(
        self,
        vehicle_id: str,
        db
    ) -> Dict[str, Any]:
        """
        Purge unnecessary and expired document copies
        Keeps only:
        - Latest validated DigiLocker metadata
        - Current fitness certificate reference
        - Current insurance reference
        
        Removes:
        - Expired document copies
        - Duplicate uploads
        - Unnecessary scanned copies (DigiLocker is source of truth)
        """
        from app.models.database import Vehicle
        from sqlalchemy import select
        
        query = select(Vehicle).where(Vehicle.id == vehicle_id)
        result = await db.execute(query)
        vehicle = result.scalar_one_or_none()
        
        if not vehicle:
            return {"success": False, "error": "Vehicle not found"}
        
        purged_count = 0
        metadata = vehicle.metadata or {}
        
        # Remove expired document references
        if "documents" in metadata:
            docs = metadata["documents"]
            
            # Check fitness expiry
            if "fitness_certificate" in docs:
                fitness = docs["fitness_certificate"]
                if "expiry_date" in fitness:
                    expiry = datetime.fromisoformat(fitness["expiry_date"].replace('Z', '+00:00'))
                    if expiry < datetime.utcnow():
                        del docs["fitness_certificate"]
                        purged_count += 1
                        logger.info(f"Purged expired fitness certificate for vehicle {vehicle_id}")
            
            # Check insurance expiry
            if "insurance" in docs:
                insurance = docs["insurance"]
                if "expiry_date" in insurance:
                    expiry = datetime.fromisoformat(insurance["expiry_date"].replace('Z', '+00:00'))
                    if expiry < datetime.utcnow():
                        del docs["insurance"]
                        purged_count += 1
                        logger.info(f"Purged expired insurance for vehicle {vehicle_id}")
            
            # Remove old uploaded copies (keep only DigiLocker references)
            if "uploaded_copies" in docs:
                del docs["uploaded_copies"]
                purged_count += 1
            
            vehicle.metadata = metadata
        
        await db.commit()
        
        return {
            "success": True,
            "purged_count": purged_count,
            "message": f"Purged {purged_count} unnecessary/expired documents"
        }


# Initialize with environment variables
def get_digilocker_validator():
    """Get DigiLocker validator instance with config from environment"""
    import os
    
    api_url = os.getenv("DIGILOCKER_API_URL", "https://api.digilocker.gov.in")
    api_key = os.getenv("DIGILOCKER_API_KEY")
    
    if not api_key:
        logger.warning("DIGILOCKER_API_KEY not configured. Validation will fail.")
    
    return DigiLockerValidator(api_url, api_key)
