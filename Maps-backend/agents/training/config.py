"""
Training Service Configuration
"""

import os
from typing import Optional


class TrainingConfig:
    """Configuration for the Training Service"""
    
    # Database
    SERVICE_NAME: str = os.getenv("SERVICE_NAME", "training")
    
    # Training Requirements (per Indian ride-hailing guidelines)
    TOTAL_TRAINING_HOURS: int = int(os.getenv("TRAINING_TOTAL_HOURS", "40"))
    VALIDITY_MONTHS: int = int(os.getenv("TRAINING_VALIDITY_MONTHS", "6"))
    RENEWAL_GAP_MONTHS: int = int(os.getenv("TRAINING_RENEWAL_GAP_MONTHS", "3"))
    
    # Fast-Track Onboarding (for new drivers to start quickly)
    FAST_TRACK_ENABLED: bool = os.getenv("TRAINING_FAST_TRACK_ENABLED", "true").lower() == "true"
    FAST_TRACK_CHAPTERS: int = int(os.getenv("TRAINING_FAST_TRACK_CHAPTERS", "3"))  # Only 3 chapters to start
    FAST_TRACK_VALIDITY_DAYS: int = int(os.getenv("TRAINING_FAST_TRACK_VALIDITY_DAYS", "30"))  # 30 days to complete full
    FAST_TRACK_CHAPTERS_LIST: list = [1, 2, 3]  # App Usage, Safety Basics, First Ride Protocol
    
    # Quiz Configuration
    PASSING_SCORE_PERCENT: int = int(os.getenv("TRAINING_PASSING_SCORE", "70"))
    QUIZ_INTERVAL_PERCENT: int = int(os.getenv("TRAINING_QUIZ_INTERVAL", "10"))  # Quiz every 10%
    MAX_QUIZ_ATTEMPTS: int = int(os.getenv("TRAINING_MAX_QUIZ_ATTEMPTS", "3"))
    
    # Quiz Security
    QUIZ_TIME_LIMIT_MINUTES: int = int(os.getenv("TRAINING_QUIZ_TIME_LIMIT", "15"))  # 15 min per quiz
    QUIZ_RANDOMIZE_OPTIONS: bool = os.getenv("TRAINING_QUIZ_RANDOMIZE", "true").lower() == "true"
    QUIZ_MIN_TIME_PER_QUESTION_SECONDS: int = int(os.getenv("TRAINING_QUIZ_MIN_TIME_PER_Q", "5"))  # Anti-cheating
    QUIZ_PREVENT_COPY_PASTE: bool = True
    QUIZ_SESSION_TIMEOUT_MINUTES: int = int(os.getenv("TRAINING_QUIZ_SESSION_TIMEOUT", "30"))
    
    # Enforcement Configuration
    REMINDER_START_DAYS_BEFORE_END: int = int(os.getenv("TRAINING_REMINDER_DAYS", "15"))  # Last 15 days of 5th month
    MANDATORY_START_DAYS_BEFORE_END: int = int(os.getenv("TRAINING_MANDATORY_DAYS", "4"))  # Last 4 days
    LOCKOUT_START_DAYS_BEFORE_END: int = int(os.getenv("TRAINING_LOCKOUT_DAYS", "2"))  # Last 2 days
    MANDATORY_DAILY_PROGRESS_PERCENT: float = float(os.getenv("TRAINING_DAILY_PROGRESS", "20"))  # 20% per day
    
    # Content Configuration
    SUPPORTED_LANGUAGES: list = ["en", "hi", "te", "ta", "kn"]
    DEFAULT_LANGUAGE: str = os.getenv("TRAINING_DEFAULT_LANG", "en")
    
    # Cache TTL (seconds)
    CONTENT_CACHE_TTL: int = int(os.getenv("TRAINING_CONTENT_CACHE_TTL", "3600"))  # 1 hour
    STATUS_CACHE_TTL: int = int(os.getenv("TRAINING_STATUS_CACHE_TTL", "300"))  # 5 minutes
    
    # Minimum time per chapter to prevent speed-scrolling (seconds)
    MIN_CHAPTER_TIME_SECONDS: int = int(os.getenv("TRAINING_MIN_CHAPTER_TIME", "60"))  # 1 minute minimum
    
    @classmethod
    def get_enforcement_level(cls, days_remaining: int, progress_percent: float) -> str:
        """
        Determine enforcement level based on days remaining and progress.
        
        Returns: 'none', 'reminder', 'mandatory', or 'lockout'
        """
        if days_remaining <= cls.LOCKOUT_START_DAYS_BEFORE_END:
            if progress_percent < 100:
                return "lockout"
        
        if days_remaining <= cls.MANDATORY_START_DAYS_BEFORE_END:
            return "mandatory"
        
        if days_remaining <= cls.REMINDER_START_DAYS_BEFORE_END:
            return "reminder"
        
        return "none"
    
    @classmethod
    def is_daily_progress_sufficient(cls, daily_progress_percent: float, enforcement_level: str) -> bool:
        """Check if daily progress meets mandatory requirements"""
        if enforcement_level != "mandatory":
            return True
        return daily_progress_percent >= cls.MANDATORY_DAILY_PROGRESS_PERCENT
    
    @classmethod
    def is_fast_track_eligible(cls, driver_ride_count: int) -> bool:
        """Check if driver is eligible for fast-track onboarding"""
        return cls.FAST_TRACK_ENABLED and driver_ride_count == 0
    
    @classmethod
    def get_fast_track_chapter_ids(cls) -> list:
        """Get list of chapter IDs for fast-track onboarding"""
        return cls.FAST_TRACK_CHAPTERS_LIST[:cls.FAST_TRACK_CHAPTERS]
