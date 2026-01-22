"""
Driver Verification Models

CDO: Data models with strict validation
CLO: Compliance status tracking
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class DriverDocument(Base):
    __tablename__ = "driver_documents"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(String(100), nullable=False, index=True)
    document_type = Column(String(50), nullable=False)
    document_number = Column(String(100), nullable=False)
    verification_status = Column(String(50), nullable=False, default="PENDING")
    
    # Document details
    holder_name = Column(String(200), nullable=False)
    dob = Column(String(20))
    issue_date = Column(String(20))
    expiry_date = Column(String(20))
    issuing_authority = Column(String(200))
    
    # Security
    checksum = Column(String(64), nullable=False)
    raw_data_encrypted = Column(Text)
    
    # Verification metadata
    verified_at = Column(DateTime(timezone=True))
    verified_by = Column(String(100))
    verification_method = Column(String(50))
    failure_reason = Column(Text)
    
    # Audit
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(String(100))


class DriverVerificationAudit(Base):
    __tablename__ = "driver_verification_audit"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(String(100), nullable=False, index=True)
    document_id = Column(UUID(as_uuid=True), nullable=False)
    event_type = Column(String(50), nullable=False)
    old_status = Column(String(50))
    new_status = Column(String(50))
    event_metadata = Column(JSONB)
    performed_by = Column(String(100))
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    timestamp = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class DriverVerificationStatus(Base):
    __tablename__ = "driver_verification_status"
    
    driver_id = Column(String(100), primary_key=True)
    overall_status = Column(String(50), nullable=False, default="INCOMPLETE")
    dl_verified = Column(Boolean, default=False)
    rc_verified = Column(Boolean, default=False)
    aadhaar_verified = Column(Boolean, default=False)
    background_check_status = Column(String(50))
    
    # Compliance flags
    is_suspended = Column(Boolean, default=False)
    suspension_reason = Column(String(200))
    suspended_at = Column(DateTime(timezone=True))
    can_accept_rides = Column(Boolean, default=False)
    
    # Expiry tracking
    next_expiry_date = Column(String(20))
    next_expiry_document = Column(String(50))
    expiry_reminder_sent = Column(Boolean, default=False)
    
    # Timestamps
    verification_completed_at = Column(DateTime(timezone=True))
    last_checked_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class DigiLockerAPIAudit(Base):
    __tablename__ = "digilocker_api_audit"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    request_id = Column(String(100))
    driver_id = Column(String(100))
    document_type = Column(String(50), nullable=False)
    document_number = Column(String(100))
    status_code = Column(Integer)
    response_time_ms = Column(Integer)
    error_message = Column(Text)
    rate_limited = Column(Boolean, default=False)
    circuit_breaker_open = Column(Boolean, default=False)
    retry_count = Column(Integer, default=0)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)


class DocumentExpiryQueue(Base):
    __tablename__ = "document_expiry_queue"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    driver_id = Column(String(100), nullable=False)
    document_id = Column(UUID(as_uuid=True), nullable=False)
    document_type = Column(String(50), nullable=False)
    expiry_date = Column(String(20), nullable=False)
    days_until_expiry = Column(Integer, nullable=False)
    reminder_sent = Column(Boolean, default=False)
    reminder_sent_at = Column(DateTime(timezone=True))
    suspension_triggered = Column(Boolean, default=False)
    suspension_triggered_at = Column(DateTime(timezone=True))
    processed = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)
