# Reputation Agent - Implementation Documentation

## Overview

The Reputation Agent is a comprehensive gamification and sentiment analysis system that tracks user reputation, awards badges, calculates tiers, and provides integration hooks for Matchmaker and Treasurer agents.

## Architecture

### Core Components

1. **Sentiment Analysis Engine**: Uses NLTK VADER for offline sentiment analysis
2. **Tier Calculation Engine**: Hard-gated tier system with relegation checks
3. **Badge System**: Automated badge awarding based on achievements
4. **Anti-Gaming Measures**: Review cooldown and sentiment mismatch detection
5. **Integration Hooks**: Priority scoring and commission discounts

## Features

### 1. Sentiment Analysis Pipeline

**Input**: Review Text + Star Rating

**Processing**:
1. **Sanitize**: Removes PII (phone numbers, emails, names) using regex
2. **Sentiment Score**: Calculates compound polarity (-1.0 to +1.0) using VADER
3. **Keyword Scan**: Checks against Safety Lexicon for safety-related keywords

**Decision Logic**:
- `IF (Compound < -0.5) OR (Safety_Keyword_Found)`: Trigger High Priority Alert to Monitoring Agent
- `IF (Compound > 0.8) AND (Stars == 5)`: Tag as 'Promoter' (Boosts visibility)

### 2. Data Schema

**Redis Keys**:
- `reputation:{user_type}:{user_id}` - Reputation profile
- `review_cooldown:{reviewer_id}:{reviewed_id}` - Review cooldown tracking
- `review_flag:{ride_uuid}` - Flagged reviews for manual review

**ReputationProfile Fields**:
- `current_tier`: Bronze, Silver, Gold, Platinum, Diamond
- `xp_points`: Integer XP points
- `relegation_counter`: Tracks consecutive low-rated rides
- `sentiment_profile`: JSON with politeness, safety, punctuality scores
- `badges`: Array of earned badges
- `total_rides`: Total completed rides
- `average_rating`: Average star rating
- `cancel_rate`: Cancellation rate percentage
- `safety_flags_last_30_days`: Count of safety flags

### 3. Hard-Gated Tier Calculation

**Relegation Check First**:
- If `safety_flags_last_30_days > 0`: Cap tier at Silver (Safety Cap)

**Ascension Logic** (Must meet ALL 3 conditions):

| Tier | XP Required | Rating Required | Cancel Rate |
|------|-------------|-----------------|-------------|
| Diamond | ≥ 50,000 | ≥ 4.95 | < 1% |
| Platinum | ≥ 20,000 | ≥ 4.9 | < 3% |
| Gold | ≥ 10,000 | ≥ 4.8 | < 5% |
| Silver | ≥ 5,000 | ≥ 4.5 | < 10% |
| Bronze | 0 | 0.0 | No limit |

### 4. Integration Hooks

#### Matchmaker Hook: Priority Score

**Endpoint**: `GET /reputation/priority-score/{user_id}`

**Formula**: `Score = Tier_Weight + (Sentiment_Score * 10)`

**Tier Weights**:
- Diamond: 100
- Platinum: 80
- Gold: 60
- Silver: 40
- Bronze: 20

**Effect**: Gold/Platinum users get matched with top-rated drivers first.

#### Treasurer Hook: Commission Discount

**Endpoint**: `GET /reputation/commission-discount/{driver_id}`

**Discounts**:
- Diamond: 0% Fee (100% discount)
- Platinum: 10% Fee (90% discount)
- Gold: 20% Fee (80% discount)
- Silver: 30% Fee (70% discount)
- Bronze: Standard fee (0% discount)

### 5. Anti-Gaming Measures

#### Review Cooldown
- **Duration**: 24 hours
- **Logic**: Reject rating submission if (User, Driver) pair exists in rating_history within last 24h
- **Implementation**: Redis key with TTL

#### Sentiment Mismatch Detection
- **Detection**: If Star Rating == 5 BUT Sentiment Score < -0.5 (sarcasm)
- **Action**: Flag for manual review, do NOT award XP
- **Example**: "Great job being 20 mins late" (5 stars, negative sentiment)

### 6. Badge System

**Available Badges**:
- **Night Owl**: 50+ rides after 10 PM
- **Clean Car Certified**: Cleanliness score ≥ 90%
- **500 Club**: Total rides ≥ 500
- **Safety Champion**: Safety score ≥ 95%
- **Punctuality Pro**: Punctuality score ≥ 90%

**XP Rewards**:
- Ride completion: 100 XP
- Five-star review: 50 XP
- Promoter tag: 100 XP
- Badge earned: 200 XP

### 7. Sentiment Dashboard (Admin-3)

**Endpoint**: `GET /reputation/dashboard/sentiment`

**Metrics**:
- **Net Sentiment Score**: Gauge (-100 to +100)
- **Tier Distribution**: Funnel chart (% in each tier)
- **Safety Heatmap**: Areas with high "Unsafe" keyword triggers
- **Safety Alerts**: Count of alerts in last 24 hours

## API Endpoints

### `POST /reputation/review`
Submit a ride review with sentiment analysis.

**Request**:
```json
{
  "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
  "reviewer_id": "passenger-123",
  "reviewed_id": "driver-456",
  "reviewer_type": "passenger",
  "star_rating": 5,
  "review_text": "Great driver, very safe and polite!",
  "tags": ["safe", "polite"]
}
```

**Response**:
```json
{
  "success": true,
  "review_id": "review-123e4567...",
  "sentiment_analysis": {
    "compound_score": 0.85,
    "sentiment_category": "positive",
    "is_promoter": true,
    "requires_alert": false
  },
  "reputation_updated": {
    "tier": "Gold",
    "xp_points": 250,
    "average_rating": 4.8,
    "badges": ["Clean Car Certified"]
  }
}
```

### `GET /reputation/profile/{user_id}`
Get reputation profile for a user.

### `GET /reputation/priority-score/{user_id}`
Get priority score for matchmaking.

### `GET /reputation/commission-discount/{driver_id}`
Get commission discount for driver.

### `GET /reputation/dashboard/sentiment`
Get sentiment dashboard data for Admin-3.

### `POST /reputation/ride-complete`
Process reputation update after ride completion.

## Safety Lexicon

**Negative Keywords**: drunk, rash, scary, dangerous, unsafe, reckless, aggressive, threatening

**Positive Keywords**: safe, careful, defensive, cautious, secure

**Punctuality Keywords**: late, delayed, on-time, punctual, early

**Cleanliness Keywords**: clean, dirty, messy, hygienic, smelly

**Politeness Keywords**: polite, rude, courteous, respectful, disrespectful

## Strategic Value

### Diamond Tier Benefits
- **0% Commission**: Full earnings for drivers
- **Priority Matching**: Matched with top-rated passengers first
- **Badge Display**: "Diamond Driver" badge visible to passengers
- **Sentiment Profile**: Shows "Top Tags: #SafeDriver, #CleanCar"

### Trust Building
Instead of just "4.8 Stars", passengers see:
- **"Driver: Rahul (Platinum) - Top Tags: #SafeDriver, #CleanCar"**
- This builds immense trust before the ride even starts.

## Integration Points

### Matchmaker Integration
```python
# In matchmaker agent
priority_score = await reputation_client.get_priority_score(passenger_id)
# Use priority_score to rank drivers/passengers
```

### Treasurer Integration
```python
# In treasurer agent
discount = await reputation_client.get_commission_discount(driver_id)
effective_commission = base_commission * (1 - discount.commission_discount_percentage / 100)
```

### Monitoring Agent Integration
```python
# Safety alerts sent to monitoring agent
await monitoring_client.post("/reputation/safety-alert", {
    "user_id": driver_id,
    "sentiment_score": -0.6,
    "safety_keywords": ["rash", "dangerous"]
})
```

## Future Enhancements

1. **Machine Learning**: Train custom sentiment model on ride reviews
2. **Real-time Dashboard**: WebSocket updates for Admin-3 dashboard
3. **Advanced Badges**: Location-based, time-based, seasonal badges
4. **Leaderboards**: Top drivers/passengers by tier
5. **Gamification Events**: Limited-time challenges and rewards

## Conclusion

The Reputation Agent provides a comprehensive gamification system that:
- ✅ Analyzes sentiment using NLTK VADER
- ✅ Calculates hard-gated tiers with safety caps
- ✅ Awards badges and XP points
- ✅ Integrates with Matchmaker and Treasurer
- ✅ Prevents gaming with cooldowns and mismatch detection
- ✅ Provides sentiment dashboard for Admin-3

All code is production-ready and follows the existing architecture patterns.
