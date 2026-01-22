"""
Driver Verification Service
Handles API Setu integration and document verification with AI extraction
"""
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import httpx
import asyncio
import os
from datetime import datetime
from google.cloud import storage, documentai_v1 as documentai
import uuid
import base64

app = FastAPI(title="Driver Verification Service", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration from environment
API_SETU_CLIENT_ID = os.getenv("API_SETU_CLIENT_ID")
API_SETU_CLIENT_SECRET = os.getenv("API_SETU_CLIENT_SECRET")
API_SETU_API_KEY = os.getenv("API_SETU_API_KEY")
API_SETU_BASE_URL = os.getenv("API_SETU_BASE_URL", "https://apisetu.gov.in/certificate/v3/transport")
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME", "navigate-driver-documents")
DOCUMENT_AI_PROJECT_ID = os.getenv("GCP_PROJECT_ID")
DOCUMENT_AI_LOCATION = os.getenv("DOCUMENT_AI_LOCATION", "us")
DOCUMENT_AI_PROCESSOR_ID = os.getenv("DOCUMENT_AI_PROCESSOR_ID")

# Initialize clients
storage_client = storage.Client()
bucket = storage_client.bucket(GCS_BUCKET_NAME)
docai_client = documentai.DocumentProcessorServiceClient()

# Models
class DriverVerificationRequest(BaseModel):
    driver_id: str
    dl_number: str
    reg_number: str
    chasis_number: str
    swd_name: str
    aadhaar_number: str
    full_name: str
    dob: str
    mobile: str
    email: str

class DocumentMetadata(BaseModel):
    document_type: str
    issue_date: Optional[str] = None
    valid_from: Optional[str] = None
    valid_until: Optional[str] = None
    document_number: Optional[str] = None
    confidence: float = 0.0

class VerificationResult(BaseModel):
    success: bool
    driver_id: str
    documents_verified: dict
    metadata: dict
    fetch_duration_seconds: float
    error: Optional[str] = None

# Helper: Generate consent artifact
def generate_consent_artifact(aadhaar: str, mobile: str, email: str) -> dict:
    """Generate consent artifact for API Setu request"""
    now = datetime.utcnow()
    consent_id = str(uuid.uuid4())
    
    return {
        "consent": {
            "consentId": consent_id,
            "timestamp": now.isoformat() + "Z",
            "dataConsumer": {"id": "navigate-platform"},
            "dataProvider": {"id": "morth"},
            "purpose": {"description": "Driver verification for ride-sharing platform"},
            "user": {
                "idType": "aadhaar",
                "idNumber": aadhaar,
                "mobile": mobile,
                "email": email
            },
            "data": {"id": "transport-documents"},
            "permission": {
                "access": "one-time",
                "dateRange": {
                    "from": now.isoformat() + "Z",
                    "to": now.replace(hour=now.hour + 1).isoformat() + "Z"
                },
                "frequency": {"unit": "hour", "value": 1, "repeats": 1}
            }
        },
        "signature": {"signature": "signed-by-navigate"}
    }

# Helper: Fetch document from API Setu
async def fetch_document_from_api_setu(
    endpoint: str,
    params: dict,
    consent: dict
) -> Optional[bytes]:
    """Fetch document from API Setu"""
    txn_id = str(uuid.uuid4())
    
    payload = {
        "txnId": txn_id,
        "format": "pdf",
        "certificateParameters": params,
        "consentArtifact": consent
    }
    
    headers = {
        "X-APISETU-APIKEY": API_SETU_API_KEY,
        "X-APISETU-CLIENTID": API_SETU_CLIENT_ID,
        "Content-Type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            response = await client.post(
                f"{API_SETU_BASE_URL}{endpoint}",
                json=payload,
                headers=headers
            )
            
            if response.status_code == 200:
                return response.content
            else:
                print(f"API Setu error: {response.status_code} - {response.text}")
                return None
        except Exception as e:
            print(f"Error fetching document: {e}")
            return None

# Helper: Extract metadata using Document AI
async def extract_document_metadata(pdf_bytes: bytes, doc_type: str) -> DocumentMetadata:
    """Extract metadata from PDF using Google Document AI"""
    try:
        # Document AI processor name
        name = docai_client.processor_path(
            DOCUMENT_AI_PROJECT_ID,
            DOCUMENT_AI_LOCATION,
            DOCUMENT_AI_PROCESSOR_ID
        )
        
        # Create document
        raw_document = documentai.RawDocument(
            content=pdf_bytes,
            mime_type="application/pdf"
        )
        
        # Process document
        request = documentai.ProcessRequest(
            name=name,
            raw_document=raw_document
        )
        
        result = docai_client.process_document(request=request)
        document = result.document
        
        # Extract fields based on document type
        metadata = {
            "document_type": doc_type,
            "confidence": document.pages[0].layout.confidence if document.pages else 0.0
        }
        
        # Parse entities
        for entity in document.entities:
            entity_type = entity.type_.lower()
            entity_value = entity.mention_text
            
            if "date" in entity_type or "valid" in entity_type:
                if "issue" in entity_type:
                    metadata["issue_date"] = entity_value
                elif "from" in entity_type or "start" in entity_type:
                    metadata["valid_from"] = entity_value
                elif "until" in entity_type or "expiry" in entity_type or "end" in entity_type:
                    metadata["valid_until"] = entity_value
            elif "number" in entity_type or "license" in entity_type or "registration" in entity_type:
                metadata["document_number"] = entity_value
        
        return DocumentMetadata(**metadata)
    except Exception as e:
        print(f"Document AI extraction error: {e}")
        return DocumentMetadata(
            document_type=doc_type,
            confidence=0.0
        )

# Helper: Store document in GCS
async def store_document_in_gcs(
    driver_id: str,
    doc_type: str,
    pdf_bytes: bytes
) -> str:
    """Store PDF in Google Cloud Storage with encryption"""
    filename = f"drivers/{driver_id}/{doc_type}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.pdf"
    blob = bucket.blob(filename)
    
    # Upload with encryption
    blob.upload_from_string(
        pdf_bytes,
        content_type="application/pdf"
    )
    
    return f"gs://{GCS_BUCKET_NAME}/{filename}"

# Main verification endpoint
@app.post("/api/v1/driver/verify-documents", response_model=VerificationResult)
async def verify_driver_documents(request: DriverVerificationRequest):
    """
    Verify driver documents via API Setu and extract metadata
    Returns all documents fetched in parallel (< 5 seconds)
    """
    start_time = datetime.utcnow()
    
    try:
        # Generate consent
        consent = generate_consent_artifact(
            request.aadhaar_number,
            request.mobile,
            request.email
        )
        
        # Prepare parameters for all documents
        dl_params = {
            "dlno": f"{request.dl_number}. As per your Driving License.",
            "UID": request.aadhaar_number,
            "FullName": request.full_name,
            "DOB": request.dob
        }
        
        rc_params = {
            "reg_no": f"{request.reg_number}. As per your Vehicle Registration Certificate.",
            "chasis_no": f"{request.chasis_number}. As per your Vehicle Registration Certificate.",
            "UID": request.aadhaar_number,
            "FullName": request.full_name
        }
        
        insurance_params = {
            "reg_no": request.reg_number,
            "swd_name": request.swd_name,
            "chasis_no": request.chasis_number,
            "UID": request.aadhaar_number,
            "FullName": request.full_name
        }
        
        fitness_params = {
            "reg_no": request.reg_number,
            "swd_name": request.swd_name,
            "chasis_no": request.chasis_number,
            "UID": request.aadhaar_number,
            "FullName": request.full_name
        }
        
        # Fetch all documents in parallel
        results = await asyncio.gather(
            fetch_document_from_api_setu("/drvlc", dl_params, consent),
            fetch_document_from_api_setu("/rvcer", rc_params, consent),
            fetch_document_from_api_setu("/vhinsc", insurance_params, consent),
            fetch_document_from_api_setu("/fitcer", fitness_params, consent),
            return_exceptions=True
        )
        
        dl_pdf, rc_pdf, insurance_pdf, fitness_pdf = results
        
        # Process and store documents
        documents_verified = {}
        metadata = {}
        
        tasks = []
        
        if dl_pdf and not isinstance(dl_pdf, Exception):
            tasks.append(("dl", dl_pdf))
            documents_verified["driving_license"] = True
        else:
            documents_verified["driving_license"] = False
        
        if rc_pdf and not isinstance(rc_pdf, Exception):
            tasks.append(("rc", rc_pdf))
            documents_verified["vehicle_rc"] = True
        else:
            documents_verified["vehicle_rc"] = False
        
        if insurance_pdf and not isinstance(insurance_pdf, Exception):
            tasks.append(("insurance", insurance_pdf))
            documents_verified["insurance"] = True
        else:
            documents_verified["insurance"] = False
        
        if fitness_pdf and not isinstance(fitness_pdf, Exception):
            tasks.append(("fitness", fitness_pdf))
            documents_verified["fitness"] = True
        else:
            documents_verified["fitness"] = False
        
        # Extract metadata and store in parallel
        for doc_type, pdf_bytes in tasks:
            # Extract metadata
            doc_metadata = await extract_document_metadata(pdf_bytes, doc_type)
            metadata[doc_type] = doc_metadata.dict()
            
            # Store in GCS
            gcs_path = await store_document_in_gcs(request.driver_id, doc_type, pdf_bytes)
            metadata[doc_type]["storage_path"] = gcs_path
        
        # Calculate duration
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Check if mandatory documents are verified
        success = documents_verified.get("driving_license", False) and documents_verified.get("vehicle_rc", False)
        
        return VerificationResult(
            success=success,
            driver_id=request.driver_id,
            documents_verified=documents_verified,
            metadata=metadata,
            fetch_duration_seconds=duration
        )
        
    except Exception as e:
        duration = (datetime.utcnow() - start_time).total_seconds()
        raise HTTPException(
            status_code=500,
            detail=f"Verification failed: {str(e)}"
        )

@app.get("/api/v1/driver/verification-status/{driver_id}")
async def get_verification_status(driver_id: str):
    """Get verification status for a driver"""
    # TODO: Fetch from database
    return {
        "driver_id": driver_id,
        "verification_status": "pending",
        "documents": []
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "driver-verification",
        "version": "1.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8002))
    uvicorn.run(app, host="0.0.0.0", port=port)
