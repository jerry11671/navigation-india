# Social Media Integration Guide - Automated Campaign Distribution

## 🎯 Required Platform Integrations

### **1. Instagram Business API** (CRITICAL - Highest ROI)

**Why**: Visual platform, high engagement, young audience (18-35)

**What You Need**:
```bash
# Instagram Business Account (free)
1. Convert personal account to Business Account
2. Link to Facebook Page
3. Get Instagram Business Account ID

# Facebook Developer App
4. Create app at developers.facebook.com
5. Add Instagram Basic Display + Instagram Graph API
6. Get Access Token (long-lived, 60 days)

# Environment Variables
INSTAGRAM_BUSINESS_ACCOUNT_ID=your-account-id
INSTAGRAM_ACCESS_TOKEN=your-access-token
FACEBOOK_PAGE_ID=your-page-id
FACEBOOK_ACCESS_TOKEN=your-page-token
```

**API Endpoints**:
- Post photo: `POST /{ig-user-id}/media`
- Publish: `POST /{ig-user-id}/media_publish`
- Stories: `POST /{ig-user-id}/media` (story=true)

**Cost**: Free (organic posts)

**Expected Reach**: 5,000-10,000 impressions per post (with good hashtags)

---

### **2. Facebook Graph API** (CRITICAL - Broad Reach)

**Why**: Largest user base in India, community groups, events

**What You Need**:
```bash
# Facebook Page (free)
1. Create Facebook Business Page
2. Get Page ID

# Facebook Developer App
3. Create app at developers.facebook.com
4. Add Facebook Login + Pages API
5. Get Page Access Token (long-lived)

# Environment Variables
FACEBOOK_PAGE_ID=your-page-id
FACEBOOK_PAGE_ACCESS_TOKEN=your-page-token
```

**API Endpoints**:
- Post to page: `POST /{page-id}/feed`
- Upload photo: `POST /{page-id}/photos`
- Create event: `POST /{page-id}/events`

**Cost**: Free (organic posts), ₹500-5000/day for ads

**Expected Reach**: 10,000-20,000 impressions per post

---

### **3. Twitter API v2** (HIGH PRIORITY - Real-time Engagement)

**Why**: Real-time updates, trending topics, customer service

**What You Need**:
```bash
# Twitter Developer Account
1. Apply at developer.twitter.com
2. Create project and app
3. Get API keys

# Environment Variables
TWITTER_API_KEY=your-api-key
TWITTER_API_SECRET=your-api-secret
TWITTER_ACCESS_TOKEN=your-access-token
TWITTER_ACCESS_TOKEN_SECRET=your-access-secret
TWITTER_BEARER_TOKEN=your-bearer-token
```

**API Endpoints**:
- Post tweet: `POST /2/tweets`
- Upload media: `POST /1.1/media/upload`
- Reply to mentions: `POST /2/tweets` (reply_to)

**Cost**: Free (organic tweets)

**Expected Reach**: 2,000-5,000 impressions per tweet (with trending hashtags)

---

### **4. LinkedIn API** (MEDIUM PRIORITY - B2B Focus)

**Why**: Corporate partnerships, B2B marketing, professional audience

**What You Need**:
```bash
# LinkedIn Company Page
1. Create LinkedIn Company Page
2. Get Company Page ID

# LinkedIn Developer App
3. Create app at developer.linkedin.com
4. Request r_organization_social permission
5. Get Access Token

# Environment Variables
LINKEDIN_COMPANY_ID=your-company-id
LINKEDIN_ACCESS_TOKEN=your-access-token
```

**API Endpoints**:
- Post to company page: `POST /ugcPosts`
- Share article: `POST /shares`

**Cost**: Free (organic posts)

**Expected Reach**: 500-1,000 impressions per post (niche audience)

---

### **5. YouTube Data API** (MEDIUM PRIORITY - Video Content)

**Why**: Video testimonials, explainer content, long-form marketing

**What You Need**:
```bash
# YouTube Channel
1. Create YouTube Channel
2. Enable monetization (optional)

# Google Cloud Project
3. Create project at console.cloud.google.com
4. Enable YouTube Data API v3
5. Get API Key

# Environment Variables
YOUTUBE_CHANNEL_ID=your-channel-id
YOUTUBE_API_KEY=your-api-key
YOUTUBE_OAUTH_TOKEN=your-oauth-token
```

**API Endpoints**:
- Upload video: `POST /youtube/v3/videos`
- Update metadata: `PUT /youtube/v3/videos`

**Cost**: Free (organic uploads)

**Expected Reach**: 1,000-5,000 views per video (with SEO optimization)

---

### **6. WhatsApp Business API** (HIGH PRIORITY - Direct Communication)

**Why**: Direct user communication, high open rates (98%), personal touch

**What You Need**:
```bash
# WhatsApp Business Account
1. Apply for WhatsApp Business API access
2. Get verified business account
3. Set up messaging templates

# Provider (Twilio, MessageBird, or Meta)
4. Choose WhatsApp Business Solution Provider
5. Get API credentials

# Environment Variables
WHATSAPP_BUSINESS_ACCOUNT_ID=your-account-id
WHATSAPP_ACCESS_TOKEN=your-access-token
WHATSAPP_PHONE_NUMBER_ID=your-phone-id
```

**API Endpoints**:
- Send message: `POST /{phone-number-id}/messages`
- Send template: `POST /{phone-number-id}/messages` (template)

**Cost**: ₹0.25-0.50 per message (conversation-based pricing)

**Expected Reach**: 98% open rate, 45% click rate

---

## 🚀 SEO & Viral Optimization Techniques

### **1. Hashtag Strategy**

**Platform-Specific Limits**:
- Instagram: 20-30 hashtags (use all)
- Facebook: 2-3 hashtags (less is more)
- Twitter: 1-2 hashtags (character limit)
- LinkedIn: 3-5 hashtags (professional)

**Hashtag Mix** (for viral reach):
- **Branded** (10%): #Navigate, #NavigateIndia
- **Trending** (30%): #MondayMotivation, #TravelIndia
- **Event-Specific** (30%): #Diwali2026, #HappyDiwali
- **SEO** (30%): #CabService, #RideHailing, #CheapCab

**Example for Diwali**:
```
#Navigate #NavigateIndia #Diwali #Diwali2026 #HappyDiwali 
#FestivalOfLights #DiwaliCelebration #IndianFestivals 
#CabService #RideHailing #SafeRides #FairPricing 
#MumbaiDiwali #DelhiDiwali #BangaloreDiwali
```

---

### **2. Optimal Posting Times** (India Timezone)

**Instagram**:
- Best: 7-9 PM (evening scroll)
- Good: 12-1 PM (lunch break)
- Avoid: 2-5 AM (low engagement)

**Facebook**:
- Best: 1-3 PM (lunch + afternoon)
- Good: 7-9 PM (evening)

**Twitter**:
- Best: 12-1 PM (lunch), 5-6 PM (commute)
- Good: 9-10 AM (morning)

**LinkedIn**:
- Best: 9-11 AM (business hours)
- Good: 12-1 PM (lunch)

**YouTube**:
- Best: 6-9 PM (evening viewing)
- Good: 12-2 PM (lunch)

**WhatsApp**:
- Best: 10-11 AM (morning check)
- Good: 7-8 PM (evening)

---

### **3. Content Types for Virality**

**Instagram**:
- Carousel posts (price comparison: Navigate vs Uber)
- Reels (15-30 sec driver testimonials)
- Stories (polls, Q&A, behind-the-scenes)
- IGTV (longer explainer videos)

**Facebook**:
- Community posts (engage with comments)
- Events (Diwali Ride Challenge)
- Live videos (Q&A with founders)
- Shareable graphics (infographics)

**Twitter**:
- Threads (storytelling: "How we keep prices low")
- Polls (engage audience)
- Reply to trending topics
- Customer service (respond to mentions)

**LinkedIn**:
- Articles (thought leadership)
- Company updates (milestones, hiring)
- Industry insights (ride-hailing trends)

**YouTube**:
- Explainer videos ("How Navigate works")
- Driver testimonials (emotional stories)
- Safety feature demos
- Behind-the-scenes (company culture)

**WhatsApp**:
- Broadcast messages (festival greetings)
- Status updates (offers, promotions)
- Customer support (1-on-1 chat)

---

### **4. Viral Content Formula**

**Emotional Triggers**:
- Joy (festival celebrations)
- Fear (safety features)
- Surprise (price comparisons)
- Anger (unfair competitor practices)
- Trust (driver verification)

**Shareability Factors**:
- Relatable (everyday commute problems)
- Useful (money-saving tips)
- Entertaining (memes, humor)
- Inspiring (driver success stories)
- Controversial (but respectful)

**Example Viral Post**:
```
Title: "I compared Uber vs Navigate for 30 days. Here's what I found:"

Content:
Day 1-15: Uber
- Average fare: ₹350
- Surge pricing: 5 times
- Total spent: ₹5,250

Day 16-30: Navigate
- Average fare: ₹310
- Surge pricing: 0 times (Diwali week)
- Total spent: ₹4,650

Savings: ₹600 in 15 days = ₹1,200/month

[Screenshot comparison]

#Navigate #MoneyS
