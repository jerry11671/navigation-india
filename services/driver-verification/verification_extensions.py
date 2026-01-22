"""
Driver Verification Extensions - Compliance Requirements
Police Verification, Medical Certificates, Insurance, State Licenses
"""
from fastapi import UploadFile, HTTPException
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import redis
import json
import uuid
import hashlib


class PoliceVerificationCertificate(BaseModel):
    driver_id: str
    certificate_number: str
    issue_date: str
    valid_until: str
    issuing_authority: str
    state: str
    remarks: Optional[str] = None

class MedicalCertificate(BaseModel):
    driver_id: str
    certificate_number: str
    issue_date: str
    valid_until: str
    doctor_name: str
    medical_center: str
    fitness_status: str  # fit, unfit, conditional

class InsurancePolicy(BaseModel):
    driver_id: str
    policy_number: str
    provider: str
    policy_type: str  # passenger_cover, third_party, comprehensive
    coverage_amount: int  # Must be >= 1500000 (₹15L)
    issue_date: str
    valid_until: str
    vehicle_number: str

class StateLicense(BaseModel):
    driver_id: str
    license_type: str  # aggregator_badge, commercial_permit
    license_number: str
    state: str
    issue_date: str
    valid_until: str
    issuing_authority: str


class VerificationExtensions:
    def __init__(self, redis_client: redis.Redis, storage_base_path: str):
        self.redis = redis_client
        self.storage_path = storage_base_path
        self.min_insurance_coverage = 1500000  # ₹15 lakh
    
    async def submit_police_verification(
        self,
        driver_id: str,
        certificate_file: UploadFile,
        certificate_data: PoliceVerificationCertificate
    ) -> Dict:
        """Submit Police Verification Certificate (PVC)"""
        
        # Validate dates
        issue_date = datetime.fromisoformat(certificate_data.issue_date)
        valid_until = datetime.fromisoformat(certificate_data.valid_until)
        
        if valid_until <= datetime.utcnow():
            raise HTTPException(status_code=400, detail="Certificate has expired")
        
        if valid_until < datetime.utcnow() + timedelta(days=30):
            # Warning: expires soon
            warning = "Certificate expires in less than 30 days"
        else:
            warning = None
        
        # Generate unique ID
        pvc_id = f"PVC{str(uuid.uuid4())[:8].upper()}"
        
        # Store file (in production, upload to GCS/S3)
        file_content = await certificate_file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_url = f"{self.storage_path}/pvc/{driver_id}/{pvc_id}.pdf"
        
        # Create PVC record
        pvc_record = {
            "pvc_id": pvc_id,
            "driver_id": driver_id,
            "certificate_number": certificate_data.certificate_number,
            "issue_date": certificate_data.issue_date,
            "valid_until": certificate_data.valid_until,
            "issuing_authority": certificate_data.issuing_authority,
            "state": certificate_data.state,
            "remarks": certificate_data.remarks,
            "file_url": file_url,
            "file_hash": file_hash,
            "status": "pending_review",  # pending_review, approved, rejected
            "submitted_at": datetime.utcnow().isoformat(),
            "warning": warning
        }
        
        # Store in Redis
        key = f"pvc:{driver_id}"
        self.redis.setex(key, 86400 * 365 * 2, json.dumps(pvc_record))  # 2 years
        
        # Add to pending review queue
        self.redis.sadd("pending_pvc_reviews", driver_id)
        
        # Update driver verification status
        await self._update_driver_verification_status(driver_id, "pvc", "pending")
        
        # Set expiry alert
        days_until_expiry = (valid_until - datetime.utcnow()).days
        if days_until_expiry <= 30:
            self.redis.sadd("expiring_pvc_alerts", driver_id)
        
        return {
            "success": True,
            "pvc_id": pvc_id,
            "status": "pending_review",
            "message": "Police verification certificate submitted for review",
            "warning": warning
        }
    
    async def submit_medical_certificate(
        self,
        driver_id: str,
        certificate_file: UploadFile,
        certificate_data: MedicalCertificate
    ) -> Dict:
        """Submit Medical Fitness Certificate"""
        
        # Validate fitness status
        if certificate_data.fitness_status not in ["fit", "unfit", "conditional"]:
            raise HTTPException(status_code=400, detail="Invalid fitness status")
        
        if certificate_data.fitness_status == "unfit":
            raise HTTPException(status_code=400, detail="Driver marked as medically unfit")
        
        # Validate dates
        valid_until = datetime.fromisoformat(certificate_data.valid_until)
        
        if valid_until <= datetime.utcnow():
            raise HTTPException(status_code=400, detail="Medical certificate expired")
        
        # Medical certificates valid for 1 year only
        if valid_until > datetime.utcnow() + timedelta(days=366):
            raise HTTPException(status_code=400, detail="Medical certificate validity exceeds 1 year")
        
        med_cert_id = f"MED{str(uuid.uuid4())[:8].upper()}"
        
        file_content = await certificate_file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_url = f"{self.storage_path}/medical/{driver_id}/{med_cert_id}.pdf"
        
        med_record = {
            "med_cert_id": med_cert_id,
            "driver_id": driver_id,
            "certificate_number": certificate_data.certificate_number,
            "issue_date": certificate_data.issue_date,
            "valid_until": certificate_data.valid_until,
            "doctor_name": certificate_data.doctor_name,
            "medical_center": certificate_data.medical_center,
            "fitness_status": certificate_data.fitness_status,
            "file_url": file_url,
            "file_hash": file_hash,
            "status": "pending_review",
            "submitted_at": datetime.utcnow().isoformat()
        }
        
        key = f"medical_cert:{driver_id}"
        self.redis.setex(key, 86400 * 365 * 2, json.dumps(med_record))
        
        self.redis.sadd("pending_medical_reviews", driver_id)
        await self._update_driver_verification_status(driver_id, "medical_certificate", "pending")
        
        # Auto-renew alert (30 days before expiry)
        days_until_expiry = (valid_until - datetime.utcnow()).days
        if days_until_expiry <= 30:
            self.redis.sadd("expiring_medical_alerts", driver_id)
        
        return {
            "success": True,
            "med_cert_id": med_cert_id,
            "status": "pending_review",
            "fitness_status": certificate_data.fitness_status,
            "valid_until": certificate_data.valid_until,
            "message": "Medical certificate submitted for review"
        }
    
    async def submit_insurance_policy(
        self,
        driver_id: str,
        policy_file: UploadFile,
        policy_data: InsurancePolicy
    ) -> Dict:
        """Submit Insurance Policy (₹15L passenger coverage mandatory)"""
        
        # Validate coverage amount
        if policy_data.coverage_amount < self.min_insurance_coverage:
            raise HTTPException(
                status_code=400,
                detail=f"Minimum passenger coverage is ₹15,00,000. Provided: ₹{policy_data.coverage_amount:,}"
            )
        
        # Validate dates
        valid_until = datetime.fromisoformat(policy_data.valid_until)
        
        if valid_until <= datetime.utcnow():
            raise HTTPException(status_code=400, detail="Insurance policy expired")
        
        insurance_id = f"INS{str(uuid.uuid4())[:8].upper()}"
        
        file_content = await policy_file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_url = f"{self.storage_path}/insurance/{driver_id}/{insurance_id}.pdf"
        
        insurance_record = {
            "insurance_id": insurance_id,
            "driver_id": driver_id,
            "policy_number": policy_data.policy_number,
            "provider": policy_data.provider,
            "policy_type": policy_data.policy_type,
            "coverage_amount": policy_data.coverage_amount,
            "issue_date": policy_data.issue_date,
            "valid_until": policy_data.valid_until,
            "vehicle_number": policy_data.vehicle_number,
            "file_url": file_url,
            "file_hash": file_hash,
            "status": "pending_review",
            "submitted_at": datetime.utcnow().isoformat(),
            "compliance": "compliant" if policy_data.coverage_amount >= self.min_insurance_coverage else "non_compliant"
        }
        
        key = f"insurance:{driver_id}:{policy_data.vehicle_number}"
        self.redis.setex(key, 86400 * 365 * 2, json.dumps(insurance_record))
        
        self.redis.sadd("pending_insurance_reviews", driver_id)
        await self._update_driver_verification_status(driver_id, "insurance", "pending")
        
        # Critical: Auto-disable driver if insurance expires
        days_until_expiry = (valid_until - datetime.utcnow()).days
        if days_until_expiry <= 30:
            self.redis.sadd("expiring_insurance_alerts", driver_id)
        
        if days_until_expiry <= 7:
            # Critical alert - expires in 7 days
            self.redis.publish(
                "admin_alerts",
                json.dumps({
                    "type": "INSURANCE_EXPIRY_CRITICAL",
                    "driver_id": driver_id,
                    "days_remaining": days_until_expiry,
                    "priority": "high"
                })
            )
        
        return {
            "success": True,
            "insurance_id": insurance_id,
            "status": "pending_review",
            "coverage_amount": policy_data.coverage_amount,
            "valid_until": policy_data.valid_until,
            "compliance": insurance_record["compliance"],
            "message": "Insurance policy submitted for review"
        }
    
    async def submit_state_license(
        self,
        driver_id: str,
        license_file: UploadFile,
        license_data: StateLicense
    ) -> Dict:
        """Submit State-specific License/Badge"""
        
        valid_until = datetime.fromisoformat(license_data.valid_until)
        
        if valid_until <= datetime.utcnow():
            raise HTTPException(status_code=400, detail="License has expired")
        
        license_id = f"LIC{str(uuid.uuid4())[:8].upper()}"
        
        file_content = await license_file.read()
        file_hash = hashlib.sha256(file_content).hexdigest()
        file_url = f"{self.storage_path}/licenses/{driver_id}/{license_id}.pdf"
        
        license_record = {
            "license_id": license_id,
            "driver_id": driver_id,
            "license_type": license_data.license_type,
            "license_number": license_data.license_number,
            "state": license_data.state,
            "issue_date": license_data.issue_date,
            "valid_until": license_data.valid_until,
            "issuing_authority": license_data.issuing_authority,
            "file_url": file_url,
            "file_hash": file_hash,
            "status": "pending_review",
            "submitted_at": datetime.utcnow().isoformat()
        }
        
        key = f"state_license:{driver_id}:{license_data.state}"
        self.redis.setex(key, 86400 * 365 * 2, json.dumps(license_record))
        
        self.redis.sadd("pending_license_reviews", driver_id)
        await self._update_driver_verification_status(driver_id, f"license_{license_data.state}", "pending")
        
        return {
            "success": True,
            "license_id": license_id,
            "status": "pending_review",
            "state": license_data.state,
            "message": "State license submitted for review"
        }
    
    async def check_driver_compliance(self, driver_id: str) -> Dict:
        """
        Check if driver meets all compliance requirements
        Used to enable/disable driver on platform
        """
        compliance = {
            "driver_id": driver_id,
            "compliant": False,
            "can_accept_rides": False,
            "missing_documents": [],
            "expiring_soon": [],
            "checks": {}
        }
        
        # Check PVC
        pvc_data = self.redis.get(f"pvc:{driver_id}")
        if not pvc_data:
            compliance["missing_documents"].append("police_verification_certificate")
            compliance["checks"]["pvc"] = "missing"
        else:
            pvc = json.loads(pvc_data)
            if pvc["status"] != "approved":
                compliance["checks"]["pvc"] = "pending_approval"
            elif datetime.fromisoformat(pvc["valid_until"]) < datetime.utcnow():
                compliance["checks"]["pvc"] = "expired"
                compliance["missing_documents"].append("police_verification_certificate")
            else:
                compliance["checks"]["pvc"] = "valid"
                days_until_expiry = (datetime.fromisoformat(pvc["valid_until"]) - datetime.utcnow()).days
                if days_until_expiry <= 30:
                    compliance["expiring_soon"].append({
                        "document": "pvc",
                        "days_remaining": days_until_expiry
                    })
        
        # Check Medical Certificate
        med_data = self.redis.get(f"medical_cert:{driver_id}")
        if not med_data:
            compliance["missing_documents"].append("medical_certificate")
            compliance["checks"]["medical"] = "missing"
        else:
            med = json.loads(med_data)
            if med["status"] != "approved":
                compliance["checks"]["medical"] = "pending_approval"
            elif datetime.fromisoformat(med["valid_until"]) < datetime.utcnow():
                compliance["checks"]["medical"] = "expired"
                compliance["missing_documents"].append("medical_certificate")
            else:
                compliance["checks"]["medical"] = "valid"
                days_until_expiry = (datetime.fromisoformat(med["valid_until"]) - datetime.utcnow()).days
                if days_until_expiry <= 30:
                    compliance["expiring_soon"].append({
                        "document": "medical_certificate",
                        "days_remaining": days_until_expiry
                    })
        
        # Check Insurance
        # Scan for insurance policies
        insurance_keys = []
        for key in self.redis.scan_iter(f"insurance:{driver_id}:*"):
            insurance_keys.append(key)
        
        if not insurance_keys:
            compliance["missing_documents"].append("insurance_policy")
            compliance["checks"]["insurance"] = "missing"
        else:
            # Check if any valid insurance exists
            valid_insurance = False
            for key in insurance_keys:
                ins_data = self.redis.get(key)
                if ins_data:
                    ins = json.loads(ins_data)
                    if (ins["status"] == "approved" and 
                        datetime.fromisoformat(ins["valid_until"]) > datetime.utcnow() and
                        ins["coverage_amount"] >= self.min_insurance_coverage):
                        valid_insurance = True
                        days_until_expiry = (datetime.fromisoformat(ins["valid_until"]) - datetime.utcnow()).days
                        if days_until_expiry <= 30:
                            compliance["expiring_soon"].append({
                                "document": "insurance_policy",
                                "vehicle": ins["vehicle_number"],
                                "days_remaining": days_until_expiry
                            })
            
            if valid_insurance:
                compliance["checks"]["insurance"] = "valid"
            else:
                compliance["checks"]["insurance"] = "expired_or_invalid"
                compliance["missing_documents"].append("valid_insurance_policy")
        
        # Check Training Completion (would call training service)
        # For now, assume check via Redis
        training_status = self.redis.get(f"training_status:{driver_id}")
        if training_status:
            training = json.loads(training_status)
            if training.get("all_completed"):
                compliance["checks"]["training"] = "completed"
            else:
                compliance["checks"]["training"] = "incomplete"
                compliance["missing_documents"].append("training_modules")
        else:
            compliance["checks"]["training"] = "not_started"
            compliance["missing_documents"].append("training_modules")
        
        # Overall compliance
        compliance["compliant"] = len(compliance["missing_documents"]) == 0
        compliance["can_accept_rides"] = compliance["compliant"]
        
        return compliance
    
    async def _update_driver_verification_status(self, driver_id: str, document_type: str, status: str):
        """Update overall driver verification status"""
        status_key = f"verification_status:{driver_id}"
        status_data = self.redis.get(status_key)
        
        if status_data:
            verification_status = json.loads(status_data)
        else:
            verification_status = {
                "driver_id": driver_id,
                "documents": {}
            }
        
        verification_status["documents"][document_type] = {
            "status": status,
            "updated_at": datetime.utcnow().isoformat()
        }
        
        self.redis.setex(status_key, 86400 * 365, json.dumps(verification_status))
    
    async def approve_document(
        self,
        driver_id: str,
        document_type: str,  # pvc, medical, insurance, license
        document_id: str,
        admin_id: str,
        notes: Optional[str] = None
    ) -> Dict:
        """Admin approval of verification documents"""
        
        # Map document types to Redis keys
        key_map = {
            "pvc": f"pvc:{driver_id}",
            "medical": f"medical_cert:{driver_id}",
            "insurance": f"insurance:{driver_id}:*",  # Need vehicle number
            "license": f"state_license:{driver_id}:*"  # Need state
        }
        
        if document_type not in key_map:
            raise HTTPException(status_code=400, detail="Invalid document type")
        
        # For now, simple implementation - production would search by document_id
        key = key_map[document_type]
        
        if "*" in key:
            # Need to search
            raise HTTPException(status_code=400, detail="Specific document ID required")
        
        doc_data = self.redis.get(key)
        if not doc_data:
            raise HTTPException(status_code=404, detail="Document not found")
        
        doc = json.loads(doc_data)
        doc["status"] = "approved"
        doc["approved_at"] = datetime.utcnow().isoformat()
        doc["approved_by"] = admin_id
        doc["approval_notes"] = notes
        
        self.redis.setex(key, 86400 * 365 * 2, json.dumps(doc))
        
        # Remove from pending review
        pending_sets = {
            "pvc": "pending_pvc_reviews",
            "medical": "pending_medical_reviews",
            "insurance": "pending_insurance_reviews",
            "license": "pending_license_reviews"
        }
        
        self.redis.srem(pending_sets[document_type], driver_id)
        
        # Update verification status
        await self._update_driver_verification_status(driver_id, document_type, "approved")
        
        return {
            "success": True,
            "message": f"{document_type} approved",
            "driver_id": driver_id,
            "document_id": document_id
        }
