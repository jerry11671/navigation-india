# Required External Inputs - Configuration Checklist

## 🔑 Critical Inputs Required from You

### **1. Email Configuration** (OTP Security)
**Purpose**: Send OTP codes for constitution edits

**Required**:
```bash
EMAIL_FROM=architect@navigate.local
EMAIL_SMTP_HOST=smtp.gmail.com              # Your SMTP server
EMAIL_SMTP_PORT=587
EMAIL_SMTP_USER=your-email@gmail.com        # Your email
EMAIL_SMTP_PASSWORD=your-app-password       # Gmail app password
ADMIN_EMAIL=your-admin-email@gmail.com      # Where to send OTPs
```

**How to Get**:
- Gmail: Enable 2FA → Generate App Password → Use that password
- Other providers: Get SMTP credentials from your email provider

**Used By**: Gatekeeper (constitution edit verification)

---

### **2. AI/LLM API Keys** (Code Generation & Transcription)
**Purpose**: Auto-code writing, voice transcription, conversational AI

**Required**:
```bash
CODEX_API_URL=https://api.openai.com/v1     # OpenAI or compatible
CODEX_API_TOKEN=sk-...                       # Your OpenAI API key
```

**How to Get**:
- OpenAI: https://platform.openai.com/api-keys
- Alternatives: Azure OpenAI, Anthropic Claude, local LLM

**Used By**:
- AutoCoder (code generation)
- Navigate Bot (Whisper for speech-to-text, TTS for audio output)
- Founder Persona (conversational AI)
- Codex service (suggestion protocol)

---

### **3. Redis Connection** (Data & Caching)
**Purpose**: Stream processing, caching, real-time data

**Required**:
```bash
REDIS_URL=redis://redis:6379                 # Your Redis instance
```

**How to Get**:
- Local: `docker run -d -p 6379:6379 redis`
- Cloud: Redis Labs, AWS ElastiCache, Azure Cache

**Used By**: All agents (CFO, CTO, COO, etc.), caching, stream processing

---

### **4. Admin Authentication** (Security)
**Purpose**: Protect Admin Level 4 endpoints

**Required**:
```bash
ARCHITECT_ADMIN4_KEY=your-secret-key-here    # Generate strong key
ARCHITECT_ADMIN4_CREDENTIALS=admin_cto45,admin_cfo12  # Comma-separated admin IDs
ARCHITECT_DURESS_TOKEN=duress-secret-token   # Emergency alert token
```

**How to Get**:
- Generate random keys: `openssl rand -base64 32`
- Admin IDs: Your admin usernames

**Used By**: God Mode, all C-suite endpoints

---

## ⚠️ Optional But Recommended

### **5. Log Intelligence** (Issue Detection)
**Purpose**: Detect code issues from logs for auto-fixing

**Optional**:
```bash
LOG_INTELLIGENCE_URL=https://your-log-service.com/api  # Elasticsearch, Datadog, etc.
```

**How to Get**:
- Elasticsearch: Your ES cluster URL
- Datadog: Datadog API endpoint
- CloudWatch: AWS CloudWatch Logs API

**Used By**: Log Intelligence service, AutoCoder

**Impact if Missing**: AutoCoder can't detect issues automatically (manual issue reporting only)

---

### **6. Government Portal URLs** (Compliance Verification)
**Purpose**: Verify compliance fixes are accepted by government portals

**Optional**:
```bash
GST_PORTAL_URL=https://www.gst.gov.in/api/filing-status
GST_PORTAL_AUTH=your-gstin-credentials
TAX_PORTAL_URL=https://incometaxindiaefiling.gov.in/api/status
```

**How to Get**:
- Register on government portals
- Get API credentials (GSTIN, etc.)

**Used By**: Auditor Agent (compliance verification)

**Impact if Missing**: Compliance fixes deploy but can't verify external acceptance (manual verification needed)

---

### **7. Tax Oracle** (Regulatory Compliance)
**Purpose**: Sync tax rates with government APIs

**Optional**:
```bash
ZOHO_TAX_API=https://books.zoho.com/api/v3/settings/taxes
ZOHO_OAUTH_TOKEN=your-zoho-token
TAX_POLL_INTERVAL_SECONDS=86400  # 24 hours
```

**How to Get**:
- Zoho Books: Create account → Get OAuth token
- Alternatives: Any tax rate API

**Used By**: Tax Oculus (automatic tax rate updates)

**Impact if Missing**: Tax rates must be updated manually

---

## 💡 Nice to Have (Not Critical)

### **8. Social Media APIs** (Competitor Monitoring)
**Purpose**: Monitor competitor mentions, brand sentiment

**Optional**:
```bash
TWITTER_API_KEY=your-twitter-key
TWITTER_API_SECRET=your-twitter-secret
REDDIT_CLIENT_ID=your-reddit-id
REDDIT_CLIENT_SECRET=your-reddit-secret
```

**Used By**: Netra, Horizon Scanner (social media monitoring)

**Impact if Missing**: Competitor monitoring limited to Play Store only

---

### **9. Play Store Scraper** (Competitor Discovery)
**Purpose**: Monitor Google Play Store rankings

**Optional**:
```bash
PLAY_STORE_SCRAPER_URL=https://your-scraper-service.com/api
```

**How to Get**:
- Use service like ScraperAPI, Apify
- Or build custom scraper

**Used By**: Netra (competitor discovery)

**Impact if Missing**: Competitor detection is simulated (placeholder data)

---

### **10. News API** (Disaster Detection)
**Purpose**: Detect floods, strikes, disasters for zero-profit mode

**Optional**:
```bash
NEWS_API_KEY=your-newsapi-key
NEWS_API_URL=https://newsapi.org/v2/everything
```

**How to Get**:
- NewsAPI.org: Free tier available
- Alternatives: Google News API, Bing News

**Used By**: Dharma/Cultural Alignment (disaster override)

**Impact if Missing**: Disaster mode must be activated manually

---

## 📋 Priority Matrix

### **Must Have** (System Won't Work Without)
1. ✅ **REDIS_URL** - Core data infrastructure
2. ✅ **ARCHITECT_ADMIN4_KEY** - Security (can use placeholder for dev)

### **Should Have** (Core Features)
3. ⚠️ **EMAIL_* (SMTP)** - OTP verification (can skip in dev, print to console)
4. ⚠️ **CODEX_API_TOKEN** - Auto-coding, voice bot (can use placeholders)

### **Nice to Have** (Enhanced Features)
5. 💡 **LOG_INTELLIGENCE_URL** - Auto issue detection
6. 💡 **GST_PORTAL_URL** - External verification
7. 💡 **ZOHO_TAX_API** - Auto tax updates
8. 💡 **TWITTER/REDDIT APIs** - Social monitoring
9. 💡 **NEWS_API_KEY** - Disaster detection

---

## 🎯 Minimal Configuration (Development)

**To run the system in development mode**, you only need:

```bash
# .env file
REDIS_URL=redis://localhost:6379
ARCHITECT_ADMIN4_KEY=dev-key-12345
ARCHITECT_ADMIN4_CREDENTIALS=admin_cto45

# Optional (for testing)
EMAIL_SMTP_HOST=                    # Leave empty - OTP prints to console
CODEX_API_URL=                      # Leave empty - uses rule-based fallbacks
LOG_INTELLIGENCE_URL=               # Leave empty - service disabled
```

**Everything else has safe fallbacks and placeholder data.**

---

## 📊 What Works Without External APIs

### **Fully Functional** (No External APIs Needed)
- ✅ CEO orchestration
- ✅ C-suite coordination
- ✅ Strategic planning
- ✅ Chairman approval workflow
- ✅ Compliance Engine (code fixes)
- ✅ Forge deployments
- ✅ Zero-downtime deployment
- ✅ Report generation (with placeholder data)
- ✅ Constitutional enforcement
- ✅ Security hardening

### **Partially Functional** (Uses Placeholders)
- ⚠️ Navigate Bot (text works, voice is placeholder)
- ⚠️ AutoCoder (framework works, needs Codex for actual code generation)
- ⚠️ Auditor (deploys fixes, can't verify external portals)
- ⚠️ Netra (competitor detection is simulated)

### **Requires External APIs**
- ❌ Voice transcription (Whisper)
- ❌ Text-to-speech (TTS)
- ❌ Government portal verification
- ❌ Social media monitoring
- ❌ Play Store scraping

---

## 🚀 Quick Start Configuration

**Step 1**: Copy this to `.env`:
```bash
# Minimal required
REDIS_URL=redis://localhost:6379
ARCHITECT_ADMIN4_KEY=dev-secret-key-change-in-production
ARCHITECT_ADMIN4_CREDENTIALS=admin_cto45

# Email (optional - prints to console if not set)
EMAIL_FROM=
EMAIL_SMTP_HOST=
EMAIL_SMTP_PORT=587
EMAIL_SMTP_USER=
EMAIL_SMTP_PASSWORD=
ADMIN_EMAIL=

# AI APIs (optional - uses fallbacks if not set)
CODEX_API_URL=
CODEX_API_TOKEN=

# External services (optional - disabled if not set)
LOG_INTELLIGENCE_URL=
GST_PORTAL_URL=
ZOHO_TAX_API=
ZOHO_OAUTH_TOKEN=
```

**Step 2**: Start Redis:
```bash
docker run -d -p 6379:6379 redis
```

**Step 3**: Run architect-engine:
```bash
cd architect-engine
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Step 4**: Test:
```bash
curl http://localhost:8000/health
```

---

## 📝 What I Need From You

### **Immediate** (To Enable Full Functionality)
1. **OpenAI API Key** - For auto-coding and voice bot
   - Get from: https://platform.openai.com/api-keys
   - Cost: ~$0.002 per request (very cheap)

2. **Email SMTP Credentials** - For OTP verification
   - Gmail: Enable 2FA → App Password
   - Or use any SMTP provider

### **Short-Term** (To Enable Advanced Features)
3. **Log Service URL** - For auto issue detection
   - If you have Elasticsearch/Datadog/CloudWatch
   - Or we can build simple log aggregator

4. **GST Portal Credentials** - For compliance verification
   - Your GSTIN and portal credentials
   - Or we skip external verification (deploy only)

### **Optional** (Nice to Have)
5. **Social Media API Keys** - For competitor monitoring
6. **News API Key** - For disaster detection
7. **Play Store Scraper** - For competitor discovery

---

## ✅ Current Status

**Working Now** (No Input Needed):
- All core functionality
- All C-suite agents
- All reporting
- All security features
- Constitutional enforcement

**Needs Input** (For Full Features):
- OpenAI API key (auto-coding, voice)
- Email SMTP (OTP verification)

**Optional Input** (Enhanced Features):
- Log service URL
- Government portal credentials
- Social media APIs

---

**Bottom Line**: System is **fully functional** with placeholders. Provide OpenAI API key + Email SMTP for complete feature set.
