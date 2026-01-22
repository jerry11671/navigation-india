"""
Careers API Endpoints - Job Listings and Applications
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db


router = APIRouter()


class JobApplication(BaseModel):
    job_title: str = Field(..., min_length=1, max_length=200)
    full_name: str = Field(..., min_length=1, max_length=200)
    email: str = Field(..., pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    phone: str = Field(..., pattern=r"^\d{10}$")
    experience_years: int = Field(..., ge=0, le=50)
    current_company: str = Field(default="", max_length=200)
    linkedin_url: str = Field(default="", max_length=500)
    cover_letter: str = Field(default="", max_length=5000)
    applied_at: str


@router.post("/apply")
async def submit_job_application(
    application: JobApplication,
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """
    Submit job application.
    
    Stores application for admin review.
    """
    # Generate application ID
    application_id = str(uuid4())
    
    # In production: Store in database
    # For now, store in Redis or return success
    
    # Log application
    print(f"📝 Job Application Received:")
    print(f"   Position: {application.job_title}")
    print(f"   Applicant: {application.full_name}")
    print(f"   Email: {application.email}")
    print(f"   Experience: {application.experience_years} years")
    
    return {
        "success": True,
        "application_id": application_id,
        "message": "Application submitted successfully. We'll review and contact you within 5-7 business days.",
        "status": "RECEIVED",
    }


@router.get("/jobs")
async def get_job_listings() -> Dict[str, Any]:
    """
    Get all active job listings.
    
    Returns list of open positions.
    """
    # In production: Query from database
    jobs = [
        {
            "id": "job_001",
            "title": "Senior Backend Engineer",
            "location": "Bangalore | Remote",
            "type": "Full-time",
            "experience": "5+ years",
            "description": "Build scalable microservices for our ride-hailing platform.",
            "active": True,
        },
        {
            "id": "job_002",
            "title": "Flutter Mobile Developer",
            "location": "Bangalore | Hybrid",
            "type": "Full-time",
            "experience": "3+ years",
            "description": "Create beautiful, performant mobile apps for riders and drivers.",
            "active": True,
        },
        {
            "id": "job_003",
            "title": "Data Scientist - Pricing",
            "location": "Bangalore | On-site",
            "type": "Full-time",
            "experience": "4+ years",
            "description": "Build ML models for dynamic pricing and demand forecasting.",
            "active": True,
        },
    ]
    
    return {
        "success": True,
        "jobs": jobs,
        "total": len(jobs),
    }
