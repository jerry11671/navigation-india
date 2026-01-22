"""
Training Module Database Models

Schema for driver training, certification, and compliance tracking.
Supports multi-language content, quiz system, and progress enforcement.
"""

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List, Dict, Any


class Language(str, Enum):
    ENGLISH = "en"
    HINDI = "hi"
    TELUGU = "te"
    TAMIL = "ta"
    KANNADA = "kn"


class ContentType(str, Enum):
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    QUIZ = "quiz"


class CertificationStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    EXPIRED = "expired"
    BLOCKED = "blocked"  # Failed to complete in time


class CertificationTier(str, Enum):
    """Certification tier based on completion and score"""
    NONE = "none"
    FAST_TRACK = "fast_track_active"  # Quick onboarding (3 chapters)
    BASIC = "certified_driver"  # 70%+ score, 8+ modules
    PROFESSIONAL = "professional_driver"  # 75%+ score, 12+ modules
    ELITE = "elite_driver"  # 80%+ score, 16 modules


class EnforcementLevel(str, Enum):
    NONE = "none"  # Normal operation
    REMINDER = "reminder"  # Show reminder, can dismiss
    MANDATORY = "mandatory"  # Must complete 20%/day
    LOCKOUT = "lockout"  # Cannot use services until complete


@dataclass
class TrainingModule:
    """A training module (e.g., 'Navigate Driver Training v1')"""
    id: int
    code: str  # e.g., "NDT_2024_V1"
    version: int
    total_hours: int  # 40 hours as per guidelines
    validity_months: int  # 6 months
    renewal_gap_months: int  # 3 months after completion before next cycle
    passing_score_percent: int  # Minimum quiz score to pass (e.g., 70%)
    quiz_interval_percent: int  # Quiz every X% (e.g., 10%)
    is_active: bool
    created_at: datetime
    updated_at: datetime


@dataclass
class TrainingChapter:
    """A chapter within a training module"""
    id: int
    module_id: int
    chapter_number: int
    estimated_minutes: int  # Reading time for this chapter
    created_at: datetime


@dataclass
class TrainingChapterContent:
    """Localized content for a chapter"""
    id: int
    chapter_id: int
    language: Language
    title: str
    content_json: Dict[str, Any]  # Rich content with text, images, emojis
    created_at: datetime
    updated_at: datetime


@dataclass
class QuizQuestion:
    """Quiz question for a chapter"""
    id: int
    chapter_id: int
    question_order: int
    created_at: datetime


@dataclass
class QuizQuestionContent:
    """Localized quiz question content"""
    id: int
    question_id: int
    language: Language
    question_text: str
    options_json: List[Dict[str, Any]]  # [{id, text, is_correct}]
    explanation: Optional[str]  # Shown after answering
    created_at: datetime


@dataclass
class DriverCertification:
    """Driver's certification cycle"""
    id: int
    driver_id: str
    module_id: int
    status: CertificationStatus
    cycle_start_date: datetime
    cycle_end_date: datetime  # 6 months from start
    completed_at: Optional[datetime]
    total_progress_percent: Decimal
    total_quiz_score_percent: Optional[Decimal]
    enforcement_level: EnforcementLevel
    certification_tier: CertificationTier  # Tier based on score
    modules_completed: int  # Number of modules completed
    is_fast_track: bool  # True if fast-track onboarding
    fast_track_expires_at: Optional[datetime]  # When fast-track grace period ends
    created_at: datetime
    updated_at: datetime


@dataclass
class DriverChapterProgress:
    """Driver's progress on a specific chapter"""
    id: int
    certification_id: int
    chapter_id: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    time_spent_seconds: int
    quiz_score_percent: Optional[Decimal]
    quiz_attempts: int
    quiz_passed: bool
    quiz_started_at: Optional[datetime]  # When quiz session began
    quiz_time_spent_seconds: int  # Time spent on quiz (anti-cheating)
    created_at: datetime
    updated_at: datetime


@dataclass
class DailyProgressLog:
    """Daily progress tracking for enforcement"""
    id: int
    certification_id: int
    date: datetime  # Date only
    progress_percent_start: Decimal
    progress_percent_end: Decimal
    time_spent_seconds: int
    created_at: datetime


# SQL Schema for PostgreSQL
TRAINING_SCHEMA_SQL = """
-- Training Modules (static content definition)
CREATE TABLE IF NOT EXISTS training_modules (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) UNIQUE NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    total_hours INTEGER NOT NULL DEFAULT 40,
    validity_months INTEGER NOT NULL DEFAULT 6,
    renewal_gap_months INTEGER NOT NULL DEFAULT 3,
    passing_score_percent INTEGER NOT NULL DEFAULT 70,
    quiz_interval_percent INTEGER NOT NULL DEFAULT 10,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Training Chapters
CREATE TABLE IF NOT EXISTS training_chapters (
    id SERIAL PRIMARY KEY,
    module_id INTEGER NOT NULL REFERENCES training_modules(id) ON DELETE CASCADE,
    chapter_number INTEGER NOT NULL,
    estimated_minutes INTEGER NOT NULL DEFAULT 30,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(module_id, chapter_number)
);

-- Chapter Content (multi-language)
CREATE TABLE IF NOT EXISTS training_chapter_content (
    id SERIAL PRIMARY KEY,
    chapter_id INTEGER NOT NULL REFERENCES training_chapters(id) ON DELETE CASCADE,
    language VARCHAR(5) NOT NULL DEFAULT 'en',
    title VARCHAR(500) NOT NULL,
    content_json JSONB NOT NULL DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(chapter_id, language)
);

-- Quiz Questions
CREATE TABLE IF NOT EXISTS training_quiz_questions (
    id SERIAL PRIMARY KEY,
    chapter_id INTEGER NOT NULL REFERENCES training_chapters(id) ON DELETE CASCADE,
    question_order INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Quiz Question Content (multi-language)
CREATE TABLE IF NOT EXISTS training_quiz_content (
    id SERIAL PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES training_quiz_questions(id) ON DELETE CASCADE,
    language VARCHAR(5) NOT NULL DEFAULT 'en',
    question_text TEXT NOT NULL,
    options_json JSONB NOT NULL DEFAULT '[]',
    explanation TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(question_id, language)
);

-- Driver Certifications (per driver per cycle)
CREATE TABLE IF NOT EXISTS driver_certifications (
    id SERIAL PRIMARY KEY,
    driver_id VARCHAR(100) NOT NULL,
    module_id INTEGER NOT NULL REFERENCES training_modules(id),
    status VARCHAR(20) NOT NULL DEFAULT 'not_started',
    cycle_start_date TIMESTAMP WITH TIME ZONE NOT NULL,
    cycle_end_date TIMESTAMP WITH TIME ZONE NOT NULL,
    completed_at TIMESTAMP WITH TIME ZONE,
    total_progress_percent DECIMAL(5,2) NOT NULL DEFAULT 0,
    total_quiz_score_percent DECIMAL(5,2),
    enforcement_level VARCHAR(20) NOT NULL DEFAULT 'none',
    certification_tier VARCHAR(30) NOT NULL DEFAULT 'none',
    modules_completed INTEGER NOT NULL DEFAULT 0,
    is_fast_track BOOLEAN NOT NULL DEFAULT false,
    fast_track_expires_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(driver_id, module_id, cycle_start_date)
);

-- Driver Chapter Progress
CREATE TABLE IF NOT EXISTS driver_chapter_progress (
    id SERIAL PRIMARY KEY,
    certification_id INTEGER NOT NULL REFERENCES driver_certifications(id) ON DELETE CASCADE,
    chapter_id INTEGER NOT NULL REFERENCES training_chapters(id),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    time_spent_seconds INTEGER NOT NULL DEFAULT 0,
    quiz_score_percent DECIMAL(5,2),
    quiz_attempts INTEGER NOT NULL DEFAULT 0,
    quiz_passed BOOLEAN NOT NULL DEFAULT false,
    quiz_started_at TIMESTAMP WITH TIME ZONE,
    quiz_time_spent_seconds INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(certification_id, chapter_id)
);

-- Daily Progress Log (for enforcement tracking)
CREATE TABLE IF NOT EXISTS driver_daily_progress (
    id SERIAL PRIMARY KEY,
    certification_id INTEGER NOT NULL REFERENCES driver_certifications(id) ON DELETE CASCADE,
    log_date DATE NOT NULL,
    progress_percent_start DECIMAL(5,2) NOT NULL DEFAULT 0,
    progress_percent_end DECIMAL(5,2) NOT NULL DEFAULT 0,
    time_spent_seconds INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(certification_id, log_date)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_driver_cert_driver_id ON driver_certifications(driver_id);
CREATE INDEX IF NOT EXISTS idx_driver_cert_status ON driver_certifications(status);
CREATE INDEX IF NOT EXISTS idx_driver_cert_end_date ON driver_certifications(cycle_end_date);
CREATE INDEX IF NOT EXISTS idx_driver_progress_cert ON driver_chapter_progress(certification_id);
CREATE INDEX IF NOT EXISTS idx_daily_progress_date ON driver_daily_progress(log_date);
"""

# Redis key patterns for caching
REDIS_KEYS = {
    "driver_training_status": "training:status:{driver_id}",  # Current certification status
    "driver_enforcement": "training:enforce:{driver_id}",  # Current enforcement level
    "training_content_cache": "training:content:{module_id}:{chapter_id}:{lang}",
    "quiz_cache": "training:quiz:{chapter_id}:{lang}",
    "quiz_session": "training:quiz_session:{driver_id}:{chapter_id}",  # Active quiz session (security)
    "daily_progress": "training:daily:{driver_id}:{date}",  # Today's progress
    "lockout_flag": "training:lockout:{driver_id}",  # If driver is locked out
    "fast_track_flag": "training:fast_track:{driver_id}",  # Fast-track status
}
