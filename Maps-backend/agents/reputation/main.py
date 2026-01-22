"""
Reputation Agent - Sentiment Analysis & Gamification System.

This agent handles:
- Sentiment analysis of ride reviews using NLTK VADER
- Tier calculation and XP management
- Badge awarding and reputation tracking
- Integration with Matchmaker and Treasurer
- Anti-gaming measures
"""

import asyncio
import json
import re
from contextlib import asynccontextmanager
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
from dataclasses import dataclass, field, asdict

import httpx
from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import nltk
from nltk.sentiment import SentimentIntensityAnalyzer

from shared.logger import logger
from shared.redis_client import get_redis
from shared.openapi_config import get_openapi_config
from shared.metrics import setup_prometheus_instrumentation, MetricsMiddleware

# Download NLTK data if not present
try:
    nltk.data.find('vader_lexicon')
except LookupError:
    nltk.download('vader_lexicon', quiet=True)

# Initialize VADER sentiment analyzer
sia = SentimentIntensityAnalyzer()


# ============================================================================
# Configuration
# ============================================================================

# Safety lexicon keywords
SAFETY_LEXICON = {
    "negative": ["drunk", "rash", "scary", "dangerous", "unsafe", "reckless", "aggressive", "threatening"],
    "positive": ["safe", "careful", "defensive", "cautious", "secure"],
    "punctuality": ["late", "delayed", "on-time", "punctual", "early"],
    "cleanliness": ["clean", "dirty", "messy", "hygienic", "smelly"],
    "politeness": ["polite", "rude", "courteous", "respectful", "disrespectful"]
}

# Sentiment thresholds
NEGATIVE_SENTIMENT_THRESHOLD = -0.5
POSITIVE_SENTIMENT_THRESHOLD = 0.8
SENTIMENT_MISMATCH_THRESHOLD = -0.5  # Star 5 but sentiment < -0.5

# Tier thresholds
TIER_XP_THRESHOLDS = {
    "Diamond": 50000,
    "Platinum": 20000,
    "Gold": 10000,
    "Silver": 5000,
    "Bronze": 0
}

TIER_RATING_THRESHOLDS = {
    "Diamond": 4.95,
    "Platinum": 4.9,
    "Gold": 4.8,
    "Silver": 4.5,
    "Bronze": 0.0
}

TIER_CANCEL_RATE_THRESHOLDS = {
    "Diamond": 0.01,  # 1%
    "Platinum": 0.03,  # 3%
    "Gold": 0.05,     # 5%
    "Silver": 0.10,   # 10%
    "Bronze": 1.0     # No limit
}

# Review cooldown (24 hours)
REVIEW_COOLDOWN_HOURS = 24

# XP rewards
XP_REWARDS = {
    "ride_completion": 100,
    "five_star_review": 50,
    "promoter_tag": 100,
    "badge_earned": 200
}

# Badge definitions
BADGES = {
    "Night Owl": {"condition": "rides_after_10pm >= 50"},
    "Clean Car Certified": {"condition": "cleanliness_score >= 90"},
    "500 Club": {"condition": "total_rides >= 500"},
    "Safety Champion": {"condition": "safety_score >= 95"},
    "Punctuality Pro": {"condition": "punctuality_score >= 90"}
}


# ============================================================================
# Models
# ============================================================================

class ReputationTier(str, Enum):
    """Reputation tier levels."""
    BRONZE = "Bronze"
    SILVER = "Silver"
    GOLD = "Gold"
    PLATINUM = "Platinum"
    DIAMOND = "Diamond"


class ReviewRequest(BaseModel):
    """Review submission request."""
    ride_uuid: str = Field(..., description="Ride UUID")
    reviewer_id: str = Field(..., description="User ID of reviewer (passenger or driver)")
    reviewed_id: str = Field(..., description="User ID being reviewed (driver or passenger)")
    reviewer_type: str = Field(..., description="'passenger' or 'driver'")
    star_rating: int = Field(..., ge=1, le=5, description="Star rating (1-5)")
    review_text: str = Field(..., description="Review text")
    tags: Optional[List[str]] = Field(None, description="Optional tags")


class SentimentAnalysis(BaseModel):
    """Sentiment analysis result."""
    compound_score: float = Field(..., description="Compound polarity (-1.0 to +1.0)")
    positive_score: float = Field(..., description="Positive sentiment score")
    negative_score: float = Field(..., description="Negative sentiment score")
    neutral_score: float = Field(..., description="Neutral sentiment score")
    safety_keywords_found: List[str] = Field(default_factory=list)
    sentiment_category: str = Field(..., description="'positive', 'negative', or 'neutral'")
    is_promoter: bool = Field(False, description="True if high positive sentiment and 5 stars")
    requires_alert: bool = Field(False, description="True if negative sentiment or safety keywords")


class ReputationProfile(BaseModel):
    """Reputation profile for a user."""
    user_id: str
    user_type: str  # "driver" or "passenger"
    current_tier: ReputationTier
    xp_points: int
    relegation_counter: int = 0
    sentiment_profile: Dict[str, float] = Field(default_factory=dict)  # {"politeness": 85%, "safety": 92%, ...}
    badges: List[str] = Field(default_factory=list)
    total_rides: int = 0
    average_rating: float = 0.0
    cancel_rate: float = 0.0
    safety_flags_last_30_days: int = 0
    last_updated: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class PriorityScoreResponse(BaseModel):
    """Priority score for matchmaking."""
    user_id: str
    priority_score: float
    tier: ReputationTier
    sentiment_boost: float


class CommissionDiscountResponse(BaseModel):
    """Commission discount for driver."""
    driver_id: str
    tier: ReputationTier
    commission_discount_percentage: float
    effective_commission_rate: float


# ============================================================================
# Helper Functions
# ============================================================================

def sanitize_review_text(text: str) -> str:
    """
    Remove PII (Names, Phone Numbers) from review text.
    
    Args:
        text: Original review text
        
    Returns:
        Sanitized text
    """
    # Remove phone numbers (Indian format: +91XXXXXXXXXX or 10 digits)
    text = re.sub(r'\+91\d{10}|\d{10}', '[PHONE]', text)
    
    # Remove email addresses
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', '[EMAIL]', text)
    
    # Remove common Indian names (basic pattern)
    # In production, use a more sophisticated NER model
    text = re.sub(r'\b[A-Z][a-z]+\s+[A-Z][a-z]+\b', '[NAME]', text)
    
    return text


def scan_safety_lexicon(text: str) -> List[str]:
    """
    Scan review text for safety-related keywords.
    
    Args:
        text: Review text
        
    Returns:
        List of found safety keywords
    """
    text_lower = text.lower()
    found_keywords = []
    
    for category, keywords in SAFETY_LEXICON.items():
        for keyword in keywords:
            if keyword in text_lower:
                found_keywords.append(f"{category}:{keyword}")
    
    return found_keywords


def analyze_sentiment(review_text: str, star_rating: int) -> SentimentAnalysis:
    """
    Analyze sentiment of review text using VADER.
    
    Args:
        review_text: Review text
        star_rating: Star rating (1-5)
        
    Returns:
        SentimentAnalysis object
    """
    # Sanitize text
    sanitized_text = sanitize_review_text(review_text)
    
    # Get VADER scores
    scores = sia.polarity_scores(sanitized_text)
    
    compound_score = scores['compound']
    positive_score = scores['pos']
    negative_score = scores['neg']
    neutral_score = scores['neu']
    
    # Determine sentiment category
    if compound_score >= 0.05:
        sentiment_category = "positive"
    elif compound_score <= -0.05:
        sentiment_category = "negative"
    else:
        sentiment_category = "neutral"
    
    # Scan for safety keywords
    safety_keywords = scan_safety_lexicon(sanitized_text)
    
    # Check if promoter (high positive sentiment + 5 stars)
    is_promoter = (compound_score > POSITIVE_SENTIMENT_THRESHOLD) and (star_rating == 5)
    
    # Check if requires alert (negative sentiment or safety keywords)
    requires_alert = (compound_score < NEGATIVE_SENTIMENT_THRESHOLD) or (len(safety_keywords) > 0)
    
    return SentimentAnalysis(
        compound_score=compound_score,
        positive_score=positive_score,
        negative_score=negative_score,
        neutral_score=neutral_score,
        safety_keywords_found=safety_keywords,
        sentiment_category=sentiment_category,
        is_promoter=is_promoter,
        requires_alert=requires_alert
    )


def detect_sentiment_mismatch(star_rating: int, sentiment_score: float) -> bool:
    """
    Detect sentiment mismatch (e.g., sarcasm: 5 stars but negative sentiment).
    
    Args:
        star_rating: Star rating (1-5)
        sentiment_score: Compound sentiment score
        
    Returns:
        True if mismatch detected
    """
    if star_rating == 5 and sentiment_score < SENTIMENT_MISMATCH_THRESHOLD:
        return True
    if star_rating == 1 and sentiment_score > 0.5:
        return True
    return False


# ============================================================================
# Application State
# ============================================================================

class ReputationState:
    """Application state for Reputation agent."""
    
    def __init__(self):
        self.http_client: Optional[httpx.AsyncClient] = None
        self.redis = get_redis()


state = ReputationState()


# ============================================================================
# Reputation Management
# ============================================================================

async def check_review_cooldown(reviewer_id: str, reviewed_id: str) -> bool:
    """
    Check if review cooldown period has passed.
    
    Args:
        reviewer_id: ID of reviewer
        reviewed_id: ID of reviewed user
        
    Returns:
        True if cooldown has passed (can submit review)
    """
    redis = state.redis
    cooldown_key = f"review_cooldown:{reviewer_id}:{reviewed_id}"
    
    last_review_time = redis.get(cooldown_key)
    if not last_review_time:
        return True
    
    last_review = datetime.fromisoformat(last_review_time.decode('utf-8'))
    cooldown_end = last_review + timedelta(hours=REVIEW_COOLDOWN_HOURS)
    
    return datetime.utcnow() > cooldown_end


async def save_review_cooldown(reviewer_id: str, reviewed_id: str):
    """Save review timestamp for cooldown tracking."""
    redis = state.redis
    cooldown_key = f"review_cooldown:{reviewer_id}:{reviewed_id}"
    redis.setex(cooldown_key, REVIEW_COOLDOWN_HOURS * 3600, datetime.utcnow().isoformat())


async def get_reputation_profile(user_id: str, user_type: str) -> ReputationProfile:
    """
    Get reputation profile for a user.
    
    Args:
        user_id: User ID
        user_type: "driver" or "passenger"
        
    Returns:
        ReputationProfile object
    """
    redis = state.redis
    profile_key = f"reputation:{user_type}:{user_id}"
    
    profile_data = redis.get(profile_key)
    if not profile_data:
        # Create default profile
        return ReputationProfile(
            user_id=user_id,
            user_type=user_type,
            current_tier=ReputationTier.BRONZE,
            xp_points=0,
            relegation_counter=0,
            sentiment_profile={},
            badges=[],
            total_rides=0,
            average_rating=0.0,
            cancel_rate=0.0,
            safety_flags_last_30_days=0
        )
    
    data = json.loads(profile_data.decode('utf-8'))
    return ReputationProfile(**data)


async def save_reputation_profile(profile: ReputationProfile):
    """Save reputation profile to Redis."""
    redis = state.redis
    profile_key = f"reputation:{profile.user_type}:{profile.user_id}"
    redis.set(profile_key, json.dumps(profile.dict()))


async def calculate_tier(profile: ReputationProfile) -> ReputationTier:
    """
    Calculate reputation tier based on user stats.
    
    Hard-gated tier calculation with relegation check first.
    
    Args:
        profile: ReputationProfile object
        
    Returns:
        ReputationTier
    """
    # Relegation Check First (Safety Cap)
    if profile.safety_flags_last_30_days > 0:
        # Cap at Silver if safety flags exist
        if profile.current_tier in [ReputationTier.GOLD, ReputationTier.PLATINUM, ReputationTier.DIAMOND]:
            logger.warning(f"User {profile.user_id} has safety flags, capping tier at Silver")
            return ReputationTier.SILVER
        return min(profile.current_tier, ReputationTier.SILVER)
    
    # Ascension Logic (Must meet ALL 3 conditions)
    # Diamond
    if (profile.xp_points >= TIER_XP_THRESHOLDS["Diamond"] and
        profile.average_rating >= TIER_RATING_THRESHOLDS["Diamond"] and
        profile.cancel_rate < TIER_CANCEL_RATE_THRESHOLDS["Diamond"]):
        return ReputationTier.DIAMOND
    
    # Platinum
    if (profile.xp_points >= TIER_XP_THRESHOLDS["Platinum"] and
        profile.average_rating >= TIER_RATING_THRESHOLDS["Platinum"] and
        profile.cancel_rate < TIER_CANCEL_RATE_THRESHOLDS["Platinum"]):
        return ReputationTier.PLATINUM
    
    # Gold
    if (profile.xp_points >= TIER_XP_THRESHOLDS["Gold"] and
        profile.average_rating >= TIER_RATING_THRESHOLDS["Gold"] and
        profile.cancel_rate < TIER_CANCEL_RATE_THRESHOLDS["Gold"]):
        return ReputationTier.GOLD
    
    # Silver
    if (profile.xp_points >= TIER_XP_THRESHOLDS["Silver"] and
        profile.average_rating >= TIER_RATING_THRESHOLDS["Silver"] and
        profile.cancel_rate < TIER_CANCEL_RATE_THRESHOLDS["Silver"]):
        return ReputationTier.SILVER
    
    # Bronze (default)
    return ReputationTier.BRONZE


async def update_sentiment_profile(profile: ReputationProfile, sentiment: SentimentAnalysis, review_text: str):
    """
    Update sentiment profile based on review analysis.
    
    Args:
        profile: ReputationProfile object
        sentiment: SentimentAnalysis result
        review_text: Review text for keyword extraction
    """
    # Extract sentiment dimensions from keywords
    text_lower = review_text.lower()
    
    # Update sentiment profile scores (weighted average)
    if "politeness" in text_lower or "polite" in text_lower or "rude" in text_lower:
        current_politeness = profile.sentiment_profile.get("politeness", 50.0)
        new_politeness = current_politeness * 0.9 + (100 if sentiment.compound_score > 0 else 0) * 0.1
        profile.sentiment_profile["politeness"] = min(100.0, max(0.0, new_politeness))
    
    if "safety" in text_lower or any("safety" in kw for kw in sentiment.safety_keywords_found):
        current_safety = profile.sentiment_profile.get("safety", 50.0)
        new_safety = current_safety * 0.9 + (100 if not sentiment.requires_alert else 0) * 0.1
        profile.sentiment_profile["safety"] = min(100.0, max(0.0, new_safety))
    
    if "punctuality" in text_lower or "late" in text_lower or "on-time" in text_lower:
        current_punctuality = profile.sentiment_profile.get("punctuality", 50.0)
        new_punctuality = current_punctuality * 0.9 + (100 if sentiment.compound_score > 0 else 0) * 0.1
        profile.sentiment_profile["punctuality"] = min(100.0, max(0.0, new_punctuality))


async def check_and_award_badges(profile: ReputationProfile):
    """
    Check if user qualifies for badges and award them.
    
    Args:
        profile: ReputationProfile object
    """
    new_badges = []
    
    # Check each badge condition
    for badge_name, badge_config in BADGES.items():
        if badge_name in profile.badges:
            continue  # Already awarded
        
        condition = badge_config["condition"]
        
        # Evaluate condition (simplified - in production, use a proper expression evaluator)
        if badge_name == "500 Club" and profile.total_rides >= 500:
            new_badges.append(badge_name)
        elif badge_name == "Safety Champion" and profile.sentiment_profile.get("safety", 0) >= 95:
            new_badges.append(badge_name)
        elif badge_name == "Punctuality Pro" and profile.sentiment_profile.get("punctuality", 0) >= 90:
            new_badges.append(badge_name)
        elif badge_name == "Clean Car Certified" and profile.sentiment_profile.get("cleanliness", 0) >= 90:
            new_badges.append(badge_name)
    
    if new_badges:
        profile.badges.extend(new_badges)
        # Award XP for badges
        profile.xp_points += XP_REWARDS["badge_earned"] * len(new_badges)
        logger.info(f"User {profile.user_id} earned badges: {new_badges}")


async def process_review_after_ride(ride_uuid: str, reviewed_user_id: str, reviewed_user_type: str):
    """
    Process review and update reputation after ride completion.
    
    This is called asynchronously after ride completion.
    
    Args:
        ride_uuid: Ride UUID
        reviewed_user_id: User ID being reviewed
        reviewed_user_type: "driver" or "passenger"
    """
    # Get reputation profile
    profile = await get_reputation_profile(reviewed_user_id, reviewed_user_type)
    
    # Update total rides
    profile.total_rides += 1
    
    # Award XP for ride completion
    profile.xp_points += XP_REWARDS["ride_completion"]
    
    # Recalculate tier
    new_tier = await calculate_tier(profile)
    profile.current_tier = new_tier
    
    # Check and award badges
    await check_and_award_badges(profile)
    
    # Save updated profile
    await save_reputation_profile(profile)
    
    logger.info(f"Reputation updated for {reviewed_user_id}: Tier={new_tier.value}, XP={profile.xp_points}")


# ============================================================================
# FastAPI Application
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan manager for FastAPI application."""
    # Startup
    logger.info("Reputation Agent starting up...")
    state.http_client = httpx.AsyncClient(timeout=30.0)
    logger.info("Reputation Agent online")
    
    yield
    
    # Shutdown
    logger.info("Reputation Agent shutting down...")
    if state.http_client:
        await state.http_client.aclose()
    logger.info("Reputation Agent offline")


openapi_config = get_openapi_config(
    title="Reputation Agent API",
    version="1.0.0",
    description="""
    ## Reputation Agent - Sentiment Analysis & Gamification
    
    This agent handles:
    - Sentiment analysis of ride reviews using NLTK VADER
    - Tier calculation and XP management
    - Badge awarding and reputation tracking
    - Integration with Matchmaker and Treasurer
    - Anti-gaming measures
    """,
    agent_name="reputation"
)

app = FastAPI(
    **openapi_config,
    lifespan=lifespan
)

# Prometheus instrumentation
setup_prometheus_instrumentation(app, agent_name="reputation")
app.add_middleware(MetricsMiddleware, agent_name="reputation")


# ============================================================================
# API Endpoints
# ============================================================================

@app.post(
    "/reputation/review",
    tags=["⭐ Reputation"],
    summary="Submit a ride review",
    description="""
    ## Submit Ride Review
    
    Submits a review with sentiment analysis:
    1. Sanitizes PII from review text
    2. Analyzes sentiment using VADER
    3. Scans for safety keywords
    4. Updates reputation profile
    5. Awards XP and badges
    6. Triggers alerts if needed
    
    **Anti-Gaming**: 24-hour cooldown between reviews for same user pair.
    """,
    responses={
        200: {"description": "Review submitted successfully"},
        400: {"description": "Review cooldown active or sentiment mismatch"},
        500: {"description": "Internal server error"}
    }
)
async def submit_review(request: ReviewRequest) -> Dict[str, Any]:
    """Submit a ride review."""
    # Check review cooldown
    can_review = await check_review_cooldown(request.reviewer_id, request.reviewed_id)
    if not can_review:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "ReviewCooldownActive",
                "message": f"Review cooldown active. Please wait {REVIEW_COOLDOWN_HOURS} hours between reviews.",
                "action": "You can submit another review after the cooldown period."
            }
        )
    
    # Analyze sentiment
    sentiment = analyze_sentiment(request.review_text, request.star_rating)
    
    # Detect sentiment mismatch (sarcasm detection)
    mismatch = detect_sentiment_mismatch(request.star_rating, sentiment.compound_score)
    if mismatch:
        logger.warning(
            f"Sentiment mismatch detected: {request.reviewer_id} -> {request.reviewed_id} "
            f"(Stars: {request.star_rating}, Sentiment: {sentiment.compound_score:.2f})"
        )
        # Flag for manual review - do NOT award XP
        redis = state.redis
        flag_key = f"review_flag:{request.ride_uuid}"
        redis.setex(flag_key, 86400 * 7, json.dumps({
            "ride_uuid": request.ride_uuid,
            "reviewer_id": request.reviewer_id,
            "reviewed_id": request.reviewed_id,
            "star_rating": request.star_rating,
            "sentiment_score": sentiment.compound_score,
            "review_text": request.review_text,
            "flagged_at": datetime.utcnow().isoformat(),
            "reason": "sentiment_mismatch"
        }))
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "error": "SentimentMismatch",
                "message": "Review flagged for manual review due to sentiment mismatch.",
                "action": "Your review will be reviewed by our team. XP will not be awarded until verification."
            }
        )
    
    # Get reputation profile
    profile = await get_reputation_profile(request.reviewed_id, request.reviewer_type)
    
    # Update average rating (simplified - in production, use proper weighted average)
    total_reviews = profile.total_rides
    current_avg = profile.average_rating
    new_avg = ((current_avg * total_reviews) + request.star_rating) / (total_reviews + 1)
    profile.average_rating = round(new_avg, 2)
    
    # Update sentiment profile
    await update_sentiment_profile(profile, sentiment, request.review_text)
    
    # Award XP
    profile.xp_points += XP_REWARDS["ride_completion"]
    if request.star_rating == 5:
        profile.xp_points += XP_REWARDS["five_star_review"]
    if sentiment.is_promoter:
        profile.xp_points += XP_REWARDS["promoter_tag"]
    
    # Update safety flags if alert required
    if sentiment.requires_alert:
        profile.safety_flags_last_30_days += 1
        # Trigger alert to Monitoring Agent
        try:
            async with state.http_client.post(
                "http://monitoring:8000/reputation/safety-alert",
                json={
                    "user_id": request.reviewed_id,
                    "user_type": request.reviewer_type,
                    "ride_uuid": request.ride_uuid,
                    "sentiment_score": sentiment.compound_score,
                    "safety_keywords": sentiment.safety_keywords_found,
                    "review_text": request.review_text,
                    "timestamp": datetime.utcnow().isoformat()
                }
            ) as response:
                if response.status_code == 200:
                    logger.info(f"Safety alert sent to Monitoring Agent for {request.reviewed_id}")
        except Exception as e:
            logger.error(f"Failed to send safety alert: {e}")
    
    # Recalculate tier
    new_tier = await calculate_tier(profile)
    profile.current_tier = new_tier
    
    # Check and award badges
    await check_and_award_badges(profile)
    
    # Save profile
    await save_reputation_profile(profile)
    
    # Save cooldown
    await save_review_cooldown(request.reviewer_id, request.reviewed_id)
    
    logger.info(
        f"Review submitted: {request.reviewer_id} -> {request.reviewed_id} "
        f"(Stars: {request.star_rating}, Sentiment: {sentiment.compound_score:.2f})"
    )
    
    return {
        "success": True,
        "review_id": f"review-{request.ride_uuid}",
        "sentiment_analysis": sentiment.dict(),
        "reputation_updated": {
            "tier": new_tier.value,
            "xp_points": profile.xp_points,
            "average_rating": profile.average_rating,
            "badges": profile.badges
        },
        "requires_manual_review": False
    }


@app.get(
    "/reputation/profile/{user_id}",
    tags=["⭐ Reputation"],
    summary="Get reputation profile",
    description="Get reputation profile for a user including tier, XP, badges, and sentiment profile."
)
async def get_profile(user_id: str, user_type: str = "driver") -> ReputationProfile:
    """Get reputation profile."""
    profile = await get_reputation_profile(user_id, user_type)
    return profile


@app.get(
    "/reputation/priority-score/{user_id}",
    tags=["🔗 Integration"],
    summary="Get priority score for matchmaking",
    description="""
    ## Priority Score for Matchmaker
    
    Calculates priority score for matchmaking:
    - Score = Tier_Weight + (Sentiment_Score * 10)
    - Gold/Platinum users get matched with top-rated drivers first
    """,
    response_model=PriorityScoreResponse
)
async def get_priority_score(user_id: str, user_type: str = "passenger") -> PriorityScoreResponse:
    """Get priority score for matchmaking."""
    profile = await get_reputation_profile(user_id, user_type)
    
    # Tier weights
    tier_weights = {
        ReputationTier.DIAMOND: 100,
        ReputationTier.PLATINUM: 80,
        ReputationTier.GOLD: 60,
        ReputationTier.SILVER: 40,
        ReputationTier.BRONZE: 20
    }
    
    tier_weight = tier_weights.get(profile.current_tier, 20)
    
    # Sentiment boost (average of sentiment profile scores)
    sentiment_avg = sum(profile.sentiment_profile.values()) / len(profile.sentiment_profile) if profile.sentiment_profile else 50.0
    sentiment_boost = (sentiment_avg / 100.0) * 10  # Scale to 0-10
    
    priority_score = tier_weight + sentiment_boost
    
    return PriorityScoreResponse(
        user_id=user_id,
        priority_score=priority_score,
        tier=profile.current_tier,
        sentiment_boost=sentiment_boost
    )


@app.get(
    "/reputation/commission-discount/{driver_id}",
    tags=["🔗 Integration"],
    summary="Get commission discount for driver",
    description="""
    ## Commission Discount for Treasurer
    
    Returns commission discount based on tier:
    - Diamond: 0% Fee (100% discount)
    - Platinum: 10% Fee (90% discount)
    - Gold: 20% Fee (80% discount)
    - Silver: 30% Fee (70% discount)
    - Bronze: Standard fee (0% discount)
    """,
    response_model=CommissionDiscountResponse
)
async def get_commission_discount(driver_id: str, base_commission_rate: float = 0.15) -> CommissionDiscountResponse:
    """Get commission discount for driver."""
    profile = await get_reputation_profile(driver_id, "driver")
    
    # Commission discounts by tier
    tier_discounts = {
        ReputationTier.DIAMOND: 1.0,      # 100% discount (0% fee)
        ReputationTier.PLATINUM: 0.9,    # 90% discount (10% fee)
        ReputationTier.GOLD: 0.8,        # 80% discount (20% fee)
        ReputationTier.SILVER: 0.7,     # 70% discount (30% fee)
        ReputationTier.BRONZE: 0.0       # No discount (standard fee)
    }
    
    discount_percentage = tier_discounts.get(profile.current_tier, 0.0) * 100
    effective_rate = base_commission_rate * (1 - tier_discounts.get(profile.current_tier, 0.0))
    
    return CommissionDiscountResponse(
        driver_id=driver_id,
        tier=profile.current_tier,
        commission_discount_percentage=discount_percentage,
        effective_commission_rate=effective_rate
    )


@app.get(
    "/reputation/dashboard/sentiment",
    tags=["📊 Dashboard"],
    summary="Get sentiment dashboard data for Admin-3",
    description="""
    ## Sentiment Dashboard
    
    Returns platform-wide sentiment metrics:
    - Net Sentiment Score (-100 to +100)
    - Safety Heatmap data
    - Tier Distribution
    """,
    responses={
        200: {
            "description": "Dashboard data",
            "content": {
                "application/json": {
                    "example": {
                        "net_sentiment_score": 75.5,
                        "tier_distribution": {
                            "Diamond": 5,
                            "Platinum": 15,
                            "Gold": 30,
                            "Silver": 40,
                            "Bronze": 10
                        },
                        "safety_alerts_last_24h": 3
                    }
                }
            }
        }
    }
)
async def get_sentiment_dashboard() -> Dict[str, Any]:
    """Get sentiment dashboard data for Admin-3."""
    redis = state.redis
    
    # Calculate net sentiment score (simplified - in production, aggregate from all reviews)
    # For now, return a placeholder
    net_sentiment_score = 75.5  # Placeholder
    
    # Get tier distribution (simplified - in production, scan all profiles)
    tier_distribution = {
        "Diamond": 0,
        "Platinum": 0,
        "Gold": 0,
        "Silver": 0,
        "Bronze": 0
    }
    
    # Count safety alerts in last 24 hours
    safety_alerts = redis.keys("safety_alert:*")
    safety_alerts_last_24h = len([k for k in safety_alerts if True])  # Simplified
    
    return {
        "net_sentiment_score": net_sentiment_score,
        "tier_distribution": tier_distribution,
        "safety_alerts_last_24h": safety_alerts_last_24h,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post(
    "/reputation/ride-complete",
    tags=["⭐ Reputation"],
    summary="Process reputation update after ride completion",
    description="Called asynchronously after ride completion to update reputation."
)
async def process_ride_completion(ride_uuid: str, user_id: str, user_type: str) -> Dict[str, Any]:
    """Process reputation update after ride completion."""
    await process_review_after_ride(ride_uuid, user_id, user_type)
    return {
        "success": True,
        "message": "Reputation updated after ride completion"
    }


@app.get("/health")
async def health_check() -> Dict[str, Any]:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "reputation"
    }


@app.get("/health/ready")
async def readiness_check() -> Dict[str, Any]:
    """Readiness check endpoint."""
    return {
        "ready": state.http_client is not None,
        "service": "reputation"
    }
