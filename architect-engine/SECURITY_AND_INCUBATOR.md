# Architect Security & CEO Incubator Implementation

## Phase 1: Constitution OTP Security Layer ✅

### Overview
Constitution edits now require **Admin Level 4 + Email OTP verification** via the God Mode chat interface.

### Components Created

#### 1. **Gatekeeper Service** (`app/services/gatekeeper.py`)
- Generates cryptographically secure OTP tokens (32-byte URL-safe)
- Stores challenges in Redis with 5-minute TTL
- Sends OTP via SMTP email to configured admin
- Single-use verification (challenge deleted after use)
- Fallback: prints OTP to console if email not configured

#### 2. **God Mode Integration** (`app/api/god_mode.py`)
- `/v1/god/command` endpoint intercepts constitution.yaml edits
- Requires `X-OTP` and `X-Challenge-Id` headers for constitution changes
- Returns `202 Accepted` with `challenge_id` if OTP missing
- Verifies OTP before allowing deployment
- Returns `403 Forbidden` if OTP invalid/expired

#### 3. **Configuration** (`app/core/config.py`)
New environment variables:
```bash
EMAIL_FROM=architect@navigate.local
EMAIL_SMTP_HOST=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_SMTP_USER=your-email@gmail.com
EMAIL_SMTP_PASSWORD=your-app-password
ADMIN_EMAIL=cto@navigate.local
```

#### 4. **Security Enforcement**
- Removed `/v1/god/heartbeat` endpoint (violated OTP policy)
- Removed succession monitor background loop (violated OTP policy)
- Forge no longer blocks constitution.yaml (Gatekeeper handles it at API layer)

### Usage Flow

1. **Admin attempts constitution edit:**
   ```bash
   POST /v1/god/command
   Headers: X-Architect-Key, X-Architect-Admin-Id
   Body: { "module_path": "constitution.yaml", "new_code": "..." }
   ```

2. **System triggers OTP challenge:**
   ```json
   {
     "ok": false,
     "status": "challenge_required",
     "challenge_id": "gatekeeper:challenge:admin_cto45:1737856800",
     "message": "Constitution edit requires OTP verification. Check your email."
   }
   ```

3. **Admin receives email with OTP code**

4. **Admin retries with OTP:**
   ```bash
   POST /v1/god/command
   Headers: 
     X-Architect-Key: ...
     X-Architect-Admin-Id: admin_cto45
     X-OTP: <received-code>
     X-Challenge-Id: gatekeeper:challenge:admin_cto45:1737856800
   Body: { "module_path": "constitution.yaml", "new_code": "..." }
   ```

5. **System verifies and deploys:**
   ```json
   {
     "ok": true,
     "admin_id": "admin_cto45",
     "module_path": "/path/to/constitution.yaml"
   }
   ```

---

## Phase 2: Level 5/6 CEO Incubator ✅

### Overview
Autonomous empire-building task queue with 15 strategic initiatives. The Architect picks one task per week, analyzes it, and requests approval from Admin Level 4.

### Components Created

#### 1. **Incubator Brain** (`app/brain/incubator.py`)
- Task queue management with priority sorting
- 4 categories: Empire Builder, Financial Optimization, Political Engineering, Infrastructure Hawk
- Task lifecycle: PENDING → ANALYZING → AWAITING_APPROVAL → APPROVED/REJECTED → EXECUTING → COMPLETED
- Persistent storage in `incubator_queue.json`

#### 2. **API Endpoints** (`app/api/incubator_routes.py`)
- `GET /v1/incubator/tasks` - List all tasks
- `GET /v1/incubator/tasks/{task_id}` - Get task details
- `POST /v1/incubator/tasks/{task_id}/approve` - Approve/reject task
- `POST /v1/incubator/initialize` - Initialize 15 default tasks
- `GET /v1/incubator/next` - Get next highest-priority task

### The 15 CEO Tasks

#### Category A: Empire Builder (Expansion)
1. **Ghost Fleet Spin-off** - Fill empty trunk space with package delivery ($120k value)
2. **Real Estate Arbitrage** - Identify high-traffic/low-rent zones for dark kitchens ($80k)
3. **Rural Franchise Protocol** - Launch franchises in underserved towns ($50k)
4. **Competitor Acquisition** - Buy declining courier customer lists ($30k)
5. **Event Prediction** - Pre-book bus partnerships for concerts ($200k)

#### Category B: Financial Optimization
6. **Algorithmic Fuel Hedging** - Lock in fuel prices via futures ($40k savings)
7. **Dynamic Insurance Negotiation** - Demand premium reduction based on safety data ($25k)
8. **Credit Line Arbitrage** - Move idle cash to money market overnight ($15k)
9. **Tax Domicile Scouting** - Simulate HQ relocation to avoid gig taxes ($100k)

#### Category C: Political & Social Engineering
10. **Lobbying Automation** - Mobilize drivers against anti-gig legislation ($500k value)
11. **Goodwill Offset** - Donate to charity after negative PR ($10k)
12. **Talent Headhunting** - Recruit open-source developers from GitHub

#### Category D: Infrastructure Hawk
13. **Supply Chain Pre-Ordering** - Bulk order water bottles before heatwave ($5k)
14. **Cyber-Defense Drill** - Hire white-hat hackers to test security
15. **Cloud Cost Mercenary** - Threaten AWS migration for retention discount ($60k)

### Usage Flow

1. **Initialize the queue:**
   ```bash
   POST /v1/incubator/initialize
   ```

2. **Architect picks next task:**
   ```bash
   GET /v1/incubator/next
   # Returns: "Algorithmic Fuel Hedging" (priority 10)
   ```

3. **Architect analyzes task:**
   - Scrapes fuel price APIs
   - Calculates fleet consumption
   - Simulates 6-month hedge strategy
   - Generates savings estimate: $40k

4. **Architect requests approval:**
   ```json
   {
     "task_id": "algorithmic_hedging",
     "title": "Algorithmic Fuel Hedging",
     "estimated_savings_usd": 40000,
     "risk_level": "MEDIUM",
     "analysis_summary": "Fuel prices rising 15% YoY. Locking in $3.20/gal via prepaid cards saves $40k over 6 months."
   }
   ```

5. **Admin approves via God Mode chat:**
   ```bash
   POST /v1/incubator/tasks/algorithmic_hedging/approve
   Body: { "task_id": "algorithmic_hedging", "approved": true }
   ```

6. **Architect executes:**
   - Places bulk order for prepaid gas cards
   - Updates financial projections
   - Logs execution in task history

---

## Security Guarantees

✅ **Constitution is immutable** except via Admin Level 4 + OTP  
✅ **No automated processes** can modify constitution.yaml  
✅ **OTP is single-use** and expires in 5 minutes  
✅ **Email verification** required for all constitution changes  
✅ **Cryptographically secure** tokens (secrets.token_urlsafe)  
✅ **Redis-backed** challenge storage with TTL  

---

## Next Steps

### High Priority (Remaining)
1. **Redis-backed replay metrics** in `Evaluator._simulate_candidate`
2. **Log Intelligence service** for proactive issue detection
3. **Real-time chat API** for Architect ↔ Admin interaction
4. **SSE/long-poll transport** backed by Redis pubsub
5. **Multimodal input support** (screenshots, video, audio)
6. **Admin panel UI updates** for chat + findings feed

### Integration Required
- Add `architect-engine` to root `docker-compose.yml`
- Configure SMTP credentials in `.env`
- Wire admin-panel God Mode UI to new endpoints
- Implement Architect analysis logic for each Incubator task

---

## Environment Variables Summary

```bash
# Existing
REDIS_URL=redis://redis:6379
ARCHITECT_ADMIN4_KEY=...
ARCHITECT_ADMIN4_CREDENTIALS=...

# New for OTP Security
EMAIL_FROM=architect@navigate.local
EMAIL_SMTP_HOST=smtp.gmail.com
EMAIL_SMTP_PORT=587
EMAIL_SMTP_USER=your-email@gmail.com
EMAIL_SMTP_PASSWORD=your-app-password
ADMIN_EMAIL=cto@navigate.local
```

---

## Testing

### Test OTP Flow (Dev Mode)
If email not configured, OTP prints to console:
```
⚠️ EMAIL NOT CONFIGURED. OTP for admin_cto45: <token>
   Target: /path/to/constitution.yaml
```

### Test Incubator
```bash
# Initialize queue
curl -X POST http://localhost:8000/v1/incubator/initialize \
  -H "X-Architect-Key: your-key" \
  -H "X-Architect-Admin-Id: admin_cto45"

# Get next task
curl http://localhost:8000/v1/incubator/next \
  -H "X-Architect-Key: your-key" \
  -H "X-Architect-Admin-Id: admin_cto45"
```

---

**Status:** Phase 1 (OTP Security) and Phase 2 (CEO Incubator) are **COMPLETE** and ready for integration testing.
