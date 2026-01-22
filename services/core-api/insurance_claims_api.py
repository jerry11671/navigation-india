"""
Insurance Claims Management System
3-Portal Architecture: Customer/Driver Mobile → Admin Dashboard → Vendor Portal
"""
from fastapi import APIRouter, HTTPException, Depends, Header, UploadFile, File
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
import redis
import json
import secrets
import jwt
import os
from enum import Enum

router = APIRouter(prefix="/api/insurance", tags=["Insurance Claims"])

JWT_SECRET = os.getenv("JWT_SECRET", "change_me_in_production")
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")
redis_client = redis.from_url(REDIS_URL, decode_responses=True)


# ============================================================================
# ENUMS & MODELS
# ============================================================================

class ClaimStatus(str, Enum):
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    INFO_REQUESTED = "info_requested"
    APPROVED = "approved"
    REJECTED = "rejected"
    SETTLED = "settled"

class ClaimType(str, Enum):
    ACCIDENT = "accident"
    INJURY = "injury"
    VEHICLE_DAMAGE = "vehicle_damage"
    THIRD_PARTY = "third_party"
    THEFT = "theft"

class InsuranceClaimCreate(BaseModel):
    policy_number: str = Field(..., description="Insurance policy number")
    claim_type: ClaimType
    incident_date: str = Field(..., description="ISO format date")
    incident_time: str
    location: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    description: str = Field(..., min_length=50, description="Detailed description of incident")
    estimated_damage_amount: float = Field(..., ge=0)
    police_fir_number: Optional[str] = None
    witness_name: Optional[str] = None
    witness_contact: Optional[str] = None

class ClaimDocumentUpload(BaseModel):
    claim_id: str
    document_type: str = Field(..., description="accident_photos, medical_bills, fir_copy, etc.")
    document_url: str  # After upload to storage

class VendorResponse(BaseModel):
    claim_id: str
    vendor_id: str
    action: str = Field(..., description="approve, reject, request_info")
    settlement_amount: Optional[float] = None
    reason: Optional[str] = None
    additional_documents_required: Optional[List[str]] = None

class VendorLogin(BaseModel):
    username: str
    password: str


# ============================================================================
# AUTHENTICATION
# ============================================================================

async def verify_user_token(authorization: str = Header(...)) -> Dict:
    """Verify JWT token for customer/driver"""
    try:
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return payload
    except:
        raise HTTPException(status_code=401, detail="Invalid token")

async def verify_admin_token(authorization: str = Header(...)) -> str:
    """Verify JWT token for admin"""
    try:
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        if payload.get("role") not in ["admin", "super_admin"]:
            raise HTTPException(status_code=403, detail="Admin access required")
        return payload.get("user_id")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def verify_vendor_token(authorization: str = Header(...)) -> str:
    """Verify JWT token for insurance vendor"""
    try:
        token = authorization.replace("Bearer ", "")
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        if payload.get("role") != "insurance_vendor":
            raise HTTPException(status_code=403, detail="Vendor access required")
        return payload.get("vendor_id")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid vendor token")


# ============================================================================
# CUSTOMER/DRIVER ENDPOINTS (Mobile App)
# ============================================================================

@router.post("/claims/create")
async def create_claim(claim: InsuranceClaimCreate, user: Dict = Depends(verify_user_token)):
    """
    Create new insurance claim (from mobile app)
    Called by customer or driver after accident/incident
    """
    claim_id = f"CLM{secrets.token_hex(6).upper()}"
    
    claim_data = {
        "claim_id": claim_id,
        "user_id": user.get("user_id"),
        "user_type": user.get("role"),  # customer or driver
        "policy_number": claim.policy_number,
        "claim_type": claim.claim_type,
        "incident_date": claim.incident_date,
        "incident_time": claim.incident_time,
        "location": claim.location,
        "latitude": claim.latitude,
        "longitude": claim.longitude,
        "description": claim.description,
        "estimated_damage_amount": claim.estimated_damage_amount,
        "police_fir_number": claim.police_fir_number,
        "witness_name": claim.witness_name,
        "witness_contact": claim.witness_contact,
        "status": ClaimStatus.PENDING,
        "documents": [],
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
        "assigned_vendor_id": None,
        "settlement_amount": None,
        "admin_notes": "",
        "vendor_notes": ""
    }
    
    # Store in Redis
    redis_client.setex(
        f"insurance_claim:{claim_id}",
        86400 * 365,  # 1 year retention
        json.dumps(claim_data)
    )
    
    # Add to user's claims list
    redis_client.lpush(f"user_claims:{user.get('user_id')}", claim_id)
    
    # Add to pending claims queue for admin
    redis_client.lpush("insurance_claims:pending", claim_id)
    
    # Audit log
    _log_claim_action(claim_id, user.get("user_id"), "created", "Claim created by user")
    
    return {
        "success": True,
        "claim_id": claim_id,
        "message": "Claim submitted successfully. You will be notified of updates.",
        "status": ClaimStatus.PENDING
    }


@router.post("/claims/{claim_id}/upload-document")
async def upload_claim_document(
    claim_id: str,
    document: ClaimDocumentUpload,
    user: Dict = Depends(verify_user_token)
):
    """Upload supporting documents for claim"""
    claim_data = redis_client.get(f"insurance_claim:{claim_id}")
    if not claim_data:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    claim = json.loads(claim_data)
    
    # Verify ownership
    if claim["user_id"] != user.get("user_id"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Add document
    claim["documents"].append({
        "document_type": document.document_type,
        "document_url": document.document_url,
        "uploaded_at": datetime.utcnow().isoformat()
    })
    
    claim["updated_at"] = datetime.utcnow().isoformat()
    
    redis_client.setex(
        f"insurance_claim:{claim_id}",
        86400 * 365,
        json.dumps(claim)
    )
    
    _log_claim_action(claim_id, user.get("user_id"), "document_uploaded", f"Document: {document.document_type}")
    
    return {
        "success": True,
        "message": "Document uploaded successfully",
        "total_documents": len(claim["documents"])
    }


@router.get("/claims/my-claims")
async def get_my_claims(user: Dict = Depends(verify_user_token)):
    """Get all claims for logged-in user"""
    user_id = user.get("user_id")
    claim_ids = redis_client.lrange(f"user_claims:{user_id}", 0, -1)
    
    claims = []
    for claim_id in claim_ids:
        claim_data = redis_client.get(f"insurance_claim:{claim_id}")
        if claim_data:
            claims.append(json.loads(claim_data))
    
    return {
        "claims": claims,
        "total": len(claims)
    }


@router.get("/claims/{claim_id}")
async def get_claim_details(claim_id: str, user: Dict = Depends(verify_user_token)):
    """Get detailed claim information"""
    claim_data = redis_client.get(f"insurance_claim:{claim_id}")
    if not claim_data:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    claim = json.loads(claim_data)
    
    # Verify ownership
    if claim["user_id"] != user.get("user_id"):
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get activity log
    activity_log = _get_claim_activity_log(claim_id)
    
    return {
        "claim": claim,
        "activity_log": activity_log
    }


# ============================================================================
# ADMIN ENDPOINTS (Admin Dashboard)
# ============================================================================

@router.get("/admin/claims/all")
async def get_all_claims_admin(
    status: Optional[str] = None,
    limit: int = 50,
    admin_id: str = Depends(verify_admin_token)
):
    """Get all claims for admin review"""
    if status:
        claim_ids = redis_client.lrange(f"insurance_claims:{status}", 0, limit - 1)
    else:
        # Get all pending + under_review
        pending = redis_client.lrange("insurance_claims:pending", 0, limit // 2)
        under_review = redis_client.lrange("insurance_claims:under_review", 0, limit // 2)
        claim_ids = pending + under_review
    
    claims = []
    for claim_id in claim_ids:
        claim_data = redis_client.get(f"insurance_claim:{claim_id}")
        if claim_data:
            claims.append(json.loads(claim_data))
    
    return {
        "claims": claims,
        "total": len(claims)
    }


@router.post("/admin/claims/{claim_id}/assign-vendor")
async def assign_vendor_to_claim(
    claim_id: str,
    vendor_id: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Assign claim to insurance vendor for review"""
    claim_data = redis_client.get(f"insurance_claim:{claim_id}")
    if not claim_data:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    claim = json.loads(claim_data)
    claim["assigned_vendor_id"] = vendor_id
    claim["status"] = ClaimStatus.UNDER_REVIEW
    claim["updated_at"] = datetime.utcnow().isoformat()
    
    redis_client.setex(
        f"insurance_claim:{claim_id}",
        86400 * 365,
        json.dumps(claim)
    )
    
    # Move to under_review queue
    redis_client.lrem("insurance_claims:pending", 0, claim_id)
    redis_client.lpush("insurance_claims:under_review", claim_id)
    
    # Add to vendor's queue
    redis_client.lpush(f"vendor_claims:{vendor_id}", claim_id)
    
    _log_claim_action(claim_id, admin_id, "assigned_to_vendor", f"Assigned to vendor: {vendor_id}")
    
    return {
        "success": True,
        "message": f"Claim assigned to vendor {vendor_id}"
    }


@router.post("/admin/claims/{claim_id}/add-note")
async def add_admin_note(
    claim_id: str,
    note: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Add admin note to claim"""
    claim_data = redis_client.get(f"insurance_claim:{claim_id}")
    if not claim_data:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    claim = json.loads(claim_data)
    claim["admin_notes"] = claim["admin_notes"] + f"\n[{datetime.utcnow().isoformat()}] {note}"
    claim["updated_at"] = datetime.utcnow().isoformat()
    
    redis_client.setex(
        f"insurance_claim:{claim_id}",
        86400 * 365,
        json.dumps(claim)
    )
    
    _log_claim_action(claim_id, admin_id, "note_added", "Admin added note")
    
    return {"success": True, "message": "Note added"}


@router.get("/admin/claims/statistics")
async def get_claims_statistics(admin_id: str = Depends(verify_admin_token)):
    """Get claims statistics dashboard"""
    pending_count = redis_client.llen("insurance_claims:pending")
    under_review_count = redis_client.llen("insurance_claims:under_review")
    approved_count = redis_client.llen("insurance_claims:approved")
    rejected_count = redis_client.llen("insurance_claims:rejected")
    settled_count = redis_client.llen("insurance_claims:settled")
    
    return {
        "statistics": {
            "pending": pending_count,
            "under_review": under_review_count,
            "approved": approved_count,
            "rejected": rejected_count,
            "settled": settled_count,
            "total": pending_count + under_review_count + approved_count + rejected_count + settled_count
        }
    }


# ============================================================================
# VENDOR ENDPOINTS (Insurance Vendor Portal)
# ============================================================================

@router.post("/vendor/login")
async def vendor_login(credentials: VendorLogin):
    """
    Insurance vendor login (separate authentication)
    Vendors are pre-registered by admin
    """
    vendor_data = redis_client.get(f"insurance_vendor:{credentials.username}")
    if not vendor_data:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    vendor = json.loads(vendor_data)
    
    # Simple password check (in production, use bcrypt)
    if vendor["password"] != credentials.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not vendor.get("active", True):
        raise HTTPException(status_code=403, detail="Vendor account disabled")
    
    # Generate JWT token
    token_payload = {
        "vendor_id": vendor["vendor_id"],
        "vendor_name": vendor["vendor_name"],
        "role": "insurance_vendor",
        "exp": int(datetime.utcnow().timestamp()) + 28800  # 8 hours
    }
    
    token = jwt.encode(token_payload, JWT_SECRET, algorithm="HS256")
    
    return {
        "success": True,
        "token": token,
        "vendor": {
            "vendor_id": vendor["vendor_id"],
            "vendor_name": vendor["vendor_name"],
            "email": vendor["email"]
        }
    }


@router.get("/vendor/claims/assigned")
async def get_assigned_claims_vendor(vendor_id: str = Depends(verify_vendor_token)):
    """Get all claims assigned to this vendor"""
    claim_ids = redis_client.lrange(f"vendor_claims:{vendor_id}", 0, -1)
    
    claims = []
    for claim_id in claim_ids:
        claim_data = redis_client.get(f"insurance_claim:{claim_id}")
        if claim_data:
            claim = json.loads(claim_data)
            # Filter sensitive admin notes
            claim["admin_notes"] = "[Admin notes hidden from vendor]"
            claims.append(claim)
    
    return {
        "claims": claims,
        "total": len(claims)
    }


@router.post("/vendor/claims/{claim_id}/respond")
async def vendor_respond_to_claim(
    claim_id: str,
    response: VendorResponse,
    vendor_id: str = Depends(verify_vendor_token)
):
    """
    Vendor responds to claim (approve/reject/request info)
    """
    claim_data = redis_client.get(f"insurance_claim:{claim_id}")
    if not claim_data:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    claim = json.loads(claim_data)
    
    # Verify assignment
    if claim["assigned_vendor_id"] != vendor_id:
        raise HTTPException(status_code=403, detail="Claim not assigned to you")
    
    # Process vendor action
    if response.action == "approve":
        claim["status"] = ClaimStatus.APPROVED
        claim["settlement_amount"] = response.settlement_amount
        redis_client.lrem("insurance_claims:under_review", 0, claim_id)
        redis_client.lpush("insurance_claims:approved", claim_id)
        action_desc = f"Approved with settlement: ₹{response.settlement_amount}"
    
    elif response.action == "reject":
        claim["status"] = ClaimStatus.REJECTED
        claim["rejection_reason"] = response.reason
        redis_client.lrem("insurance_claims:under_review", 0, claim_id)
        redis_client.lpush("insurance_claims:rejected", claim_id)
        action_desc = f"Rejected: {response.reason}"
    
    elif response.action == "request_info":
        claim["status"] = ClaimStatus.INFO_REQUESTED
        claim["requested_documents"] = response.additional_documents_required
        action_desc = f"Requested additional info: {', '.join(response.additional_documents_required)}"
    
    else:
        raise HTTPException(status_code=400, detail="Invalid action")
    
    claim["vendor_notes"] = claim.get("vendor_notes", "") + f"\n[{datetime.utcnow().isoformat()}] {response.reason or action_desc}"
    claim["updated_at"] = datetime.utcnow().isoformat()
    
    redis_client.setex(
        f"insurance_claim:{claim_id}",
        86400 * 365,
        json.dumps(claim)
    )
    
    _log_claim_action(claim_id, vendor_id, response.action, action_desc)
    
    # Notify user via notification service (TODO: integrate)
    
    return {
        "success": True,
        "message": f"Claim {response.action}d successfully",
        "claim_status": claim["status"]
    }


@router.get("/vendor/statistics")
async def get_vendor_statistics(vendor_id: str = Depends(verify_vendor_token)):
    """Get statistics for vendor dashboard"""
    claim_ids = redis_client.lrange(f"vendor_claims:{vendor_id}", 0, -1)
    
    total_assigned = len(claim_ids)
    approved = 0
    rejected = 0
    pending_review = 0
    total_settlement = 0.0
    
    for claim_id in claim_ids:
        claim_data = redis_client.get(f"insurance_claim:{claim_id}")
        if claim_data:
            claim = json.loads(claim_data)
            if claim["status"] == ClaimStatus.APPROVED:
                approved += 1
                total_settlement += claim.get("settlement_amount", 0)
            elif claim["status"] == ClaimStatus.REJECTED:
                rejected += 1
            elif claim["status"] == ClaimStatus.UNDER_REVIEW:
                pending_review += 1
    
    return {
        "statistics": {
            "total_assigned": total_assigned,
            "pending_review": pending_review,
            "approved": approved,
            "rejected": rejected,
            "total_settlement_amount": total_settlement
        }
    }


# ============================================================================
# ADMIN: VENDOR MANAGEMENT
# ============================================================================

@router.post("/admin/vendors/create")
async def create_vendor_account(
    vendor_name: str,
    email: str,
    phone: str,
    username: str,
    password: str,
    admin_id: str = Depends(verify_admin_token)
):
    """Admin creates insurance vendor account"""
    vendor_id = f"VEN{secrets.token_hex(4).upper()}"
    
    vendor_data = {
        "vendor_id": vendor_id,
        "vendor_name": vendor_name,
        "email": email,
        "phone": phone,
        "username": username,
        "password": password,  # In production: hash with bcrypt
        "active": True,
        "created_at": datetime.utcnow().isoformat(),
        "created_by": admin_id
    }
    
    redis_client.set(f"insurance_vendor:{username}", json.dumps(vendor_data))
    redis_client.sadd("insurance_vendors:all", vendor_id)
    
    return {
        "success": True,
        "vendor_id": vendor_id,
        "message": f"Vendor account created for {vendor_name}",
        "login_url": "https://vendors.navigate.in",  # Separate subdomain
        "credentials": {
            "username": username,
            "temporary_password": password
        }
    }


@router.get("/admin/vendors/list")
async def list_all_vendors(admin_id: str = Depends(verify_admin_token)):
    """Get list of all insurance vendors"""
    vendor_ids = redis_client.smembers("insurance_vendors:all")
    
    vendors = []
    for username in redis_client.scan_iter("insurance_vendor:*"):
        vendor_data = redis_client.get(username)
        if vendor_data:
            vendor = json.loads(vendor_data)
            # Remove password from response
            vendor.pop("password", None)
            vendors.append(vendor)
    
    return {
        "vendors": vendors,
        "total": len(vendors)
    }


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def _log_claim_action(claim_id: str, actor_id: str, action: str, description: str):
    """Log all actions on claim for audit trail"""
    log_entry = {
        "claim_id": claim_id,
        "actor_id": actor_id,
        "action": action,
        "description": description,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    redis_client.lpush(f"claim_activity:{claim_id}", json.dumps(log_entry))
    redis_client.ltrim(f"claim_activity:{claim_id}", 0, 999)  # Keep last 1000 entries


def _get_claim_activity_log(claim_id: str) -> List[Dict]:
    """Get activity log for claim"""
    logs = redis_client.lrange(f"claim_activity:{claim_id}", 0, -1)
    return [json.loads(log) for log in logs]
