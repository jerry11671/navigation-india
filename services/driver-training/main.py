"""
Driver Training Service - Mandatory Training Platform
Regulatory compliance for all Indian states
"""
from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict
from datetime import datetime, timedelta
import json
import redis
import uuid
from config import get_config

config = get_config()
app = FastAPI(title="Driver Training Service", version=config.SERVICE_VERSION)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

redis_client = redis.from_url(config.REDIS_URL, decode_responses=True)

# ============================================================================
# MODELS
# ============================================================================

class TrainingModule(BaseModel):
    id: str
    name: str
    category: str
    duration_minutes: int
    video_url: str
    description: str
    mandatory: bool
    quiz_questions: int

class QuizQuestion(BaseModel):
    question: str
    options: List[str]
    correct_answer: int
    explanation: str

class QuizSubmission(BaseModel):
    driver_id: str
    module_id: str
    answers: List[int]

class EnrollmentRequest(BaseModel):
    driver_id: str
    module_id: str

class ProgressUpdate(BaseModel):
    driver_id: str
    module_id: str
    watched_seconds: int
    total_seconds: int

# ============================================================================
# TRAINING MODULES REGISTRY
# ============================================================================

TRAINING_MODULES = {
    "road_safety": {
        "id": "road_safety",
        "name": "Road Safety & Defensive Driving",
        "category": "safety",
        "duration_minutes": 480,  # 8 hours
        "video_url": "/videos/road_safety.mp4",
        "description": "Comprehensive road safety training including traffic rules, defensive driving, night driving, and emergency handling",
        "mandatory": True,
        "quiz_questions": 50
    },
    "customer_service": {
        "id": "customer_service",
        "name": "Customer Service Excellence",
        "category": "service",
        "duration_minutes": 240,  # 4 hours
        "video_url": "/videos/customer_service.mp4",
        "description": "Professional behavior, conflict resolution, communication skills, and accessibility guidelines",
        "mandatory": True,
        "quiz_questions": 30
    },
    "platform_usage": {
        "id": "platform_usage",
        "name": "Navigate Platform Training",
        "category": "technical",
        "duration_minutes": 120,  # 2 hours
        "video_url": "/videos/platform_usage.mp4",
        "description": "App navigation, ride acceptance, payment collection, and emergency protocols",
        "mandatory": True,
        "quiz_questions": 25
    },
    "legal_compliance": {
        "id": "legal_compliance",
        "name": "Legal & Regulatory Compliance",
        "category": "legal",
        "duration_minutes": 120,  # 2 hours
        "video_url": "/videos/legal_compliance.mp4",
        "description": "Driver rights, responsibilities, insurance, document requirements, and penalty system",
        "mandatory": True,
        "quiz_questions": 30
    },
    "first_aid": {
        "id": "first_aid",
        "name": "First Aid & Emergency Response",
        "category": "safety",
        "duration_minutes": 120,  # 2 hours
        "video_url": "/videos/first_aid.mp4",
        "description": "Basic first aid, CPR awareness, and emergency contact procedures",
        "mandatory": True,
        "quiz_questions": 20
    }
}

# ============================================================================
# QUIZ QUESTIONS DATABASE
# ============================================================================

QUIZ_QUESTIONS = {
    "road_safety": [
        {
            "question": "What is the maximum speed limit in residential areas in India?",
            "options": ["30 km/h", "40 km/h", "50 km/h", "60 km/h"],
            "correct_answer": 2,
            "explanation": "The speed limit in residential areas is typically 50 km/h"
        },
        {
            "question": "When should you use hazard lights?",
            "options": ["While parking", "During emergency/breakdown", "In heavy rain", "When overtaking"],
            "correct_answer": 1,
            "explanation": "Hazard lights should be used during emergencies or vehicle breakdown"
        },
        # Add 48 more questions...
    ],
    "customer_service": [
        {
            "question": "How should you greet a customer?",
            "options": ["Ignore them", "Polite greeting with name", "Just start driving", "Ask for rating first"],
            "correct_answer": 1,
            "explanation": "Always greet customers politely, preferably by name"
        },
        # Add 29 more questions...
    ],
    "platform_usage": [
        {
            "question": "What should you do if you receive a ride request?",
            "options": ["Ignore it", "Accept within 30 seconds", "Call customer first", "Check destination first"],
            "correct_answer": 1,
            "explanation": "Ride requests should be accepted or rejected within 30 seconds"
        },
        # Add 24 more questions...
    ],
    "legal_compliance": [
        {
            "question": "What is the minimum insurance coverage required for passengers?",
            "options": ["₹5 lakh", "₹10 lakh", "₹15 lakh", "₹20 lakh"],
            "correct_answer": 2,
            "explanation": "Minimum ₹15 lakh passenger insurance is mandatory"
        },
        # Add 29 more questions...
    ],
    "first_aid": [
        {
            "question": "What is the first step in performing CPR?",
            "options": ["Check responsiveness", "Start chest compressions", "Call 112", "Give rescue breaths"],
            "correct_answer": 0,
            "explanation": "Always check if the person is responsive before starting CPR"
        },
        # Add 19 more questions...
    ]
}

# ============================================================================
# ENDPOINTS
# ============================================================================

@app.get("/training/modules")
async def get_all_modules() -> Dict:
    """Get list of all training modules"""
    return {
        "success": True,
        "modules": list(TRAINING_MODULES.values()),
        "total": len(TRAINING_MODULES)
    }

@app.get("/training/modules/{module_id}")
async def get_module_details(module_id: str) -> Dict:
    """Get detailed information about a specific module"""
    if module_id not in TRAINING_MODULES:
        raise HTTPException(status_code=404, detail="Module not found")
    
    module = TRAINING_MODULES[module_id]
    
    return {
        "success": True,
        "module": module,
        "quiz_sample": QUIZ_QUESTIONS.get(module_id, [])[:5]  # First 5 questions as sample
    }

@app.post("/training/enroll")
async def enroll_driver(request: EnrollmentRequest) -> Dict:
    """Enroll driver in a training module"""
    if request.module_id not in TRAINING_MODULES:
        raise HTTPException(status_code=404, detail="Module not found")
    
    # Check if already enrolled
    enrollment_key = f"enrollment:{request.driver_id}:{request.module_id}"
    if redis_client.exists(enrollment_key):
        return {
            "success": False,
            "message": "Already enrolled in this module"
        }
    
    # Create enrollment
    enrollment = {
        "driver_id": request.driver_id,
        "module_id": request.module_id,
        "enrolled_at": datetime.utcnow().isoformat(),
        "status": "in_progress",
        "progress_percent": 0,
        "watched_seconds": 0,
        "quiz_attempts": 0,
        "completed": False
    }
    
    redis_client.setex(
        enrollment_key,
        86400 * 90,  # 90 days
        json.dumps(enrollment)
    )
    
    return {
        "success": True,
        "message": "Enrolled successfully",
        "enrollment": enrollment
    }

@app.post("/training/progress")
async def update_progress(update: ProgressUpdate) -> Dict:
    """Update video watching progress"""
    enrollment_key = f"enrollment:{update.driver_id}:{update.module_id}"
    
    enrollment_data = redis_client.get(enrollment_key)
    if not enrollment_data:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    
    enrollment = json.loads(enrollment_data)
    
    # Update progress
    enrollment["watched_seconds"] = update.watched_seconds
    enrollment["progress_percent"] = int((update.watched_seconds / update.total_seconds) * 100)
    enrollment["last_watched_at"] = datetime.utcnow().isoformat()
    
    # Check if minimum watch requirement met
    if enrollment["progress_percent"] >= config.MIN_WATCH_PERCENTAGE:
        enrollment["video_completed"] = True
        enrollment["quiz_unlocked"] = True
    
    redis_client.setex(enrollment_key, 86400 * 90, json.dumps(enrollment))
    
    return {
        "success": True,
        "progress_percent": enrollment["progress_percent"],
        "quiz_unlocked": enrollment.get("quiz_unlocked", False)
    }

@app.get("/training/quiz/{module_id}")
async def get_quiz(module_id: str) -> Dict:
    """Get quiz questions for a module"""
    if module_id not in QUIZ_QUESTIONS:
        raise HTTPException(status_code=404, detail="Quiz not found")
    
    # Return questions without correct answers
    questions = [
        {
            "question": q["question"],
            "options": q["options"]
        }
        for q in QUIZ_QUESTIONS[module_id]
    ]
    
    return {
        "success": True,
        "module_id": module_id,
        "questions": questions,
        "total": len(questions),
        "pass_percentage": config.QUIZ_PASS_PERCENTAGE
    }

@app.post("/training/quiz/submit")
async def submit_quiz(submission: QuizSubmission) -> Dict:
    """Submit quiz answers and generate certificate if passed"""
    enrollment_key = f"enrollment:{submission.driver_id}:{submission.module_id}"
    
    enrollment_data = redis_client.get(enrollment_key)
    if not enrollment_data:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    
    enrollment = json.loads(enrollment_data)
    
    # Check if quiz unlocked
    if not enrollment.get("quiz_unlocked"):
        raise HTTPException(status_code=400, detail="Complete video before attempting quiz")
    
    # Check attempts
    attempts = enrollment.get("quiz_attempts", 0)
    if attempts >= config.MAX_QUIZ_ATTEMPTS:
        raise HTTPException(status_code=400, detail="Maximum quiz attempts exceeded")
    
    # Grade quiz
    questions = QUIZ_QUESTIONS[submission.module_id]
    correct = 0
    results = []
    
    for i, answer in enumerate(submission.answers):
        is_correct = answer == questions[i]["correct_answer"]
        if is_correct:
            correct += 1
        
        results.append({
            "question_num": i + 1,
            "correct": is_correct,
            "correct_answer": questions[i]["correct_answer"],
            "explanation": questions[i]["explanation"]
        })
    
    score = int((correct / len(questions)) * 100)
    passed = score >= config.QUIZ_PASS_PERCENTAGE
    
    # Update enrollment
    enrollment["quiz_attempts"] = attempts + 1
    enrollment["last_quiz_score"] = score
    enrollment["last_quiz_at"] = datetime.utcnow().isoformat()
    
    certificate_url = None
    
    if passed:
        enrollment["completed"] = True
        enrollment["completed_at"] = datetime.utcnow().isoformat()
        enrollment["status"] = "completed"
        
        # Generate certificate
        certificate_id = str(uuid.uuid4())
        valid_until = datetime.utcnow() + timedelta(days=config.CERTIFICATE_VALIDITY_DAYS)
        
        certificate = {
            "certificate_id": certificate_id,
            "driver_id": submission.driver_id,
            "module_id": submission.module_id,
            "module_name": TRAINING_MODULES[submission.module_id]["name"],
            "score": score,
            "issued_at": datetime.utcnow().isoformat(),
            "valid_until": valid_until.isoformat(),
            "certificate_url": f"/certificates/{certificate_id}.pdf"
        }
        
        # Store certificate
        redis_client.setex(
            f"certificate:{certificate_id}",
            86400 * config.CERTIFICATE_VALIDITY_DAYS,
            json.dumps(certificate)
        )
        
        enrollment["certificate_id"] = certificate_id
        certificate_url = certificate["certificate_url"]
    
    redis_client.setex(enrollment_key, 86400 * 90, json.dumps(enrollment))
    
    return {
        "success": True,
        "passed": passed,
        "score": score,
        "correct": correct,
        "total": len(questions),
        "attempts_used": enrollment["quiz_attempts"],
        "attempts_remaining": config.MAX_QUIZ_ATTEMPTS - enrollment["quiz_attempts"],
        "certificate_url": certificate_url,
        "results": results
    }

@app.get("/training/driver/{driver_id}/progress")
async def get_driver_progress(driver_id: str) -> Dict:
    """Get all training progress for a driver"""
    progress = []
    
    for module_id in TRAINING_MODULES.keys():
        enrollment_key = f"enrollment:{driver_id}:{module_id}"
        enrollment_data = redis_client.get(enrollment_key)
        
        if enrollment_data:
            enrollment = json.loads(enrollment_data)
            progress.append({
                "module_id": module_id,
                "module_name": TRAINING_MODULES[module_id]["name"],
                "status": enrollment["status"],
                "progress_percent": enrollment.get("progress_percent", 0),
                "quiz_score": enrollment.get("last_quiz_score"),
                "completed": enrollment.get("completed", False),
                "certificate_id": enrollment.get("certificate_id")
            })
    
    # Calculate overall completion
    completed_count = sum(1 for p in progress if p["completed"])
    total_mandatory = sum(1 for m in TRAINING_MODULES.values() if m["mandatory"])
    
    all_completed = completed_count >= total_mandatory
    
    return {
        "success": True,
        "driver_id": driver_id,
        "progress": progress,
        "completed_modules": completed_count,
        "total_mandatory": total_mandatory,
        "all_training_completed": all_completed
    }

@app.get("/training/certificate/{certificate_id}")
async def get_certificate(certificate_id: str) -> Dict:
    """Get certificate details"""
    cert_data = redis_client.get(f"certificate:{certificate_id}")
    
    if not cert_data:
        raise HTTPException(status_code=404, detail="Certificate not found")
    
    certificate = json.loads(cert_data)
    
    # Check if still valid
    valid_until = datetime.fromisoformat(certificate["valid_until"])
    is_valid = datetime.utcnow() < valid_until
    
    certificate["is_valid"] = is_valid
    
    return {
        "success": True,
        "certificate": certificate
    }

@app.get("/health")
async def health_check():
    """Health check"""
    return {
        "status": "healthy",
        "service": config.SERVICE_NAME,
        "version": config.SERVICE_VERSION,
        "total_modules": len(TRAINING_MODULES),
        "redis": "up" if redis_client.ping() else "down"
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=config.PORT)
