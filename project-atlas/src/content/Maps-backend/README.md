# Navigate Monorepo

A production-grade, distributed agentic system for ride-sharing with comprehensive monitoring, testing, and management capabilities.

## 🏗️ Architecture

This monorepo hosts **18 independent agents** that work together to provide a complete ride-sharing platform:

### Core Services
- **Gateway** (Port 8080): Entry point for all external traffic, rate limiting, request forwarding, Unified Command Center
- **Matchmaker**: Handles ride requests, bid matching, and driver-passenger pairing
- **Treasurer** (Port 8002): Payment processing, invoice generation, financial transactions
- **Archivist**: Records and manages ride history, data archival

### Registration & Identity
- **Registration-Passenger**: Passenger registration, KYC, ID verification
- **Registration-Driver**: Driver registration, license verification, document management
- **Compliance-Audit**: Document expiry tracking, regulatory compliance checks

### Business Logic
- **Bid-Calibration**: Autonomous dynamic pricing, surge calculation, profit optimization
- **Strategist**: Pricing strategy, market analysis, surge recommendations
- **Subscription**: Subscription management, feature gating, entitlement system
- **Offer-Management** (Port 8003): Promotional offers, discounts, credit management
- **Promotions**: Promotion engine, discount application

### Operations & Management
- **Supervisor**: System orchestration, agent health monitoring, alerting
- **Monitoring**: Real-time health reporting, anomaly detection, system status
- **Cancellation**: Ride cancellation handling, penalty calculation

### Quality & Testing
- **Automation-Testing**: End-to-end lifecycle testing, compliance auditing
- **Reputation**: Sentiment analysis, tier calculation, gamification

### Infrastructure
- **Redis**: Data store with ACL authentication (Port 6379)
- **Prometheus**: Metrics collection (Port 9090)
- **Grafana**: Visualization and dashboards (Port 3000)

All agents share a common library (`/shared`) for logging, Redis connectivity, security, and metrics.

## 🚀 Quick Start

### Prerequisites

- **Docker** and **Docker Compose** installed
- **Python 3.11+** (for local development)
- **Git** (for cloning the repository)

### Step 1: Clone and Setup

```bash
# Clone the repository
git clone <repository-url>
cd Navigate-monorepo

# Copy environment file (already created, but verify)
cp .env.example .env  # Optional: Edit .env with your values
```

### Step 2: Start All Services

```bash
# Start all agents and infrastructure
docker-compose up -d --build

# Check service status
docker-compose ps

# View logs
docker-compose logs -f gateway

# Display all service URLs (Windows PowerShell)
powershell -ExecutionPolicy Bypass -File show-urls.ps1

# Or use the batch file (PowerShell or CMD):
.\docker-compose-up.bat

# Or manually check:
# Swagger UI: http://127.0.0.1:8080/docs
# Health:     http://127.0.0.1:8080/health
# Grafana:    http://127.0.0.1:3000
# Prometheus: http://127.0.0.1:9090
```

### Step 3: Start Monitoring Stack

```bash
# Start Prometheus and Grafana
docker-compose -f docker-compose.monitoring.yml up -d

# Verify monitoring services
docker-compose -f docker-compose.monitoring.yml ps
```

## 🌐 Accessing Services

### API Gateway & Swagger Documentation

**Gateway API** (Main Entry Point): http://127.0.0.1:8080

- **Swagger UI**: http://127.0.0.1:8080/docs
  - Interactive API documentation
  - Test all endpoints directly from browser
  - Role-based UI (Admin-1, Admin-2, Admin-3)
  
- **ReDoc**: http://127.0.0.1:8080/redoc
  - Alternative API documentation format

- **OpenAPI JSON**: http://127.0.0.1:8080/openapi.json
  - Machine-readable API specification

### Direct Agent Access (Internal)

These services are accessible via Docker network but not exposed externally:

- **Treasurer API**: http://localhost:8002 (Payment processing)
- **Offer Management API**: http://localhost:8003 (Promotional offers)

**Note**: All other agents are internal-only. Access them through the Gateway at `http://localhost:8080/api/{agent-name}/...`

### Monitoring & Observability

- **Prometheus**: http://localhost:9090
  - Metrics collection and querying
  - Targets: http://localhost:9090/targets
  - Graph: http://localhost:9090/graph
  
- **Grafana**: http://localhost:3000
  - **Username**: `admin`
  - **Password**: `admin`
  - Pre-configured dashboards for all agents
  - Real-time metrics visualization

### Infrastructure

- **Redis**: `localhost:6379` (with ACL authentication)
  - Username/password required per service
  - Health check: `redis-cli -h localhost -p 6379 ping`

## 🧾 Titanium Pricing & Fintech Engine (India)

This repo includes a **Titanium** pricing + fintech engine implemented in the **Treasurer** agent.

### Where the logic lives

- **Pricing logic (authoritative)**: `agents/treasurer/fare_calculator.py`
  - Cache: Redis (`fare_rule:{city_id}:{vehicle_type}`)
  - Source of truth: Postgres table `fare_rules`
  - Pricing models:
    - `DISTANCE_TIME`: `base_fare + per_km_rate*dist_km + per_minute_rate*time_min`
    - `HOURLY`: display = per-hour rate; total only computed when `confirmed_time=true`
- **Fintech / escrow logic**: `agents/treasurer/payout_manager.py`
  - Wallet debit/credit
  - Escrow hold/release
  - Daily sweep release
  - Penalty processing (waiver/discount aware)
- **Admin API surface**: `agents/treasurer/main.py`
  - Includes optimistic locking on fare rules (`version` column)

### Titanium endpoints (Treasurer direct)

Treasurer is exposed on host port **8002** (container port 8000):

- **Fare rules**
  - `GET  http://localhost:8002/fares`
  - `POST http://localhost:8002/fares` (optimistic locking via `expected_version`)
  - `POST http://localhost:8002/fares/display` (display-only pricing)
  - `POST http://localhost:8002/fares/simulate` (full breakdown)
- **Subscription plans (Titanium payout plans)**
  - `GET  http://localhost:8002/subscriptions/plans`
  - `POST http://localhost:8002/subscriptions/plans`
- **Payout operations**
  - `POST http://localhost:8002/payout/ride-start`
  - `POST http://localhost:8002/payout/midnight-sweep`
  - `POST http://localhost:8002/payout/penalty`

### Titanium admin UI (React)

- **App**: `admin-panel-new`
- **Page**: `admin-panel-new/src/components/admin/FareManagement.jsx`
- **Route**: `/fare-management` (legacy `/Pricing` redirects here)
- **Local Treasurer base URL (recommended)**:
  - `REACT_APP_TREASURER_BASE_URL=http://localhost:8002`

### Database (Postgres) connectivity

Postgres container:
- **Container**: `navigate-postgres`
- **Host port**: `5432`
- **Compose service DNS**: `postgres:5432` (inside Docker network)

Treasurer connection string:
- `DATABASE_URL=postgresql://${POSTGRES_USER:-navigate}:${POSTGRES_PASSWORD:-navigate}@postgres:5432/${POSTGRES_DB:-navigate}`

### Titanium tables (Postgres)

Defined in: `infra/fare_migration_unified.sql`

- `fare_rules`
  - Authoritative pricing rules by `(city_id, vehicle_type)`
  - Includes hybrid pricing model (`pricing_model`) and optimistic locking (`version`)
- `wallets`
  - Ledgered wallet balance per user ref
- `escrow_transactions`
  - Escrow holds/releases per ride (tracks passenger_id + driver_id)
- `subscription_plans`
  - Titanium payout plans (e.g., payout speed, waivers, discounts)
- `driver_subscriptions`
  - Driver -> plan assignment and validity

## ⚠️ Titanium risks, loopholes, and known gaps (developer notes)

These are intentionally highlighted so developers understand what still needs hardening.

### Security / auth

- **Dev auth bypass exists** (Treasurer): `ALLOW_DEV_AUTH_BYPASS`
  - Production must keep this **false**.
  - Local dev can enable via `docker-compose.override.yml`.
- **Frontend route bypass exists** (Admin panel): `REACT_APP_ALLOW_DEV_AUTH_BYPASS`
  - This is for local debugging only.
  - Do not enable in production builds.

### CORS

- Treasurer CORS is **opt-in** via `TREASURER_CORS_ORIGINS`.
  - If set, it allows `allow_methods=["*"]` and `allow_headers=["*"]`.
  - This is acceptable for local dev; for production, restrict origins/headers to known values.

### Data consistency / safety

- **Migration application is manual**: developers must run `infra/fare_migration_unified.sql`.
- **Fare rules caching** is best-effort:
  - Redis cache invalidation happens after upsert; failures are ignored.
  - Stale cache is possible until TTL expiry.
- **Monetary types**:
  - Internal math uses `Decimal`, but API models transport numbers as `float`.
  - Rounding is handled in code, but integrators should avoid assuming infinite precision.

### Domain gaps / open questions

- Titanium “subscription plans” (Treasurer) are distinct from the existing feature-gating Subscription agent.
  - Developers must not conflate `agents/subscription` tier capabilities with `subscription_plans` payout speed.
- Some finance flows depend on external systems (Razorpay/Zoho) and may degrade when credentials are missing.

## 📚 Available Operations

### 1. Ride Management

#### Request a Ride
```bash
POST http://localhost:8080/api/matchmaker/request_ride
Content-Type: application/json

{
  "rider_id": "passenger-123",
  "pickup": {"lat": 12.9716, "lon": 77.5946},
  "dropoff": {"lat": 12.9352, "lon": 77.6245},
  "vehicle_type": "SEDAN"
}
```

#### Accept a Bid
```bash
POST http://localhost:8080/api/matchmaker/accept_bid
Content-Type: application/json

{
  "ride_uuid": "ride-uuid-here",
  "driver_id": "driver-456"
}
```

#### Cancel a Ride
```bash
POST http://localhost:8080/api/cancellation/cancel
Content-Type: application/json

{
  "ride_uuid": "ride-uuid-here",
  "actor_id": "passenger-123",
  "actor_type": "passenger"
}
```

### 2. Registration & Identity

#### Register Passenger
```bash
POST http://localhost:8080/api/registration-passenger/register
Content-Type: application/json

{
  "phone_number": "+919876543210",
  "email": "user@example.com",
  "name": "John Doe"
}
```

#### Register Driver
```bash
POST http://localhost:8080/api/registration-driver/register
Content-Type: application/json

{
  "phone_number": "+919876543211",
  "license_number": "DL1234567890",
  "vehicle_number": "KA01AB1234"
}
```

#### Verify IDV (Identity Verification)
```bash
POST http://localhost:8080/api/registration-passenger/passenger/{passenger_id}/verify_idv
Content-Type: multipart/form-data

{
  "id_document": <file>,
  "id_type": "AADHAAR"
}
```

### 3. Subscription Management

#### Get User Entitlements
```bash
GET http://localhost:8080/api/subscription/entitlements/{user_id}
```

#### Subscribe to Plan
```bash
POST http://localhost:8080/api/subscription/subscribe
Content-Type: application/json

{
  "user_id": "user-123",
  "tier": "PREMIUM",
  "payment_method": "razorpay"
}
```

#### Admin: Feature Matrix
```bash
GET http://localhost:8080/api/subscription/admin/feature-matrix
Headers: X-Navigate-Identity: <admin-psk>
```

### 4. Payment & Financial

#### Process Payment
```bash
POST http://localhost:8080/api/treasurer/process_payment
Content-Type: application/json

{
  "ride_uuid": "ride-uuid-here",
  "amount": 250.00,
  "currency": "INR",
  "payment_method": "razorpay"
}
```

#### Generate Invoice
```bash
POST http://localhost:8080/api/treasurer/invoice/generate
Content-Type: application/json

{
  "ride_uuid": "ride-uuid-here",
  "format": "PDF"
}
```

### 5. Promotions & Offers

#### Apply Promotion
```bash
POST http://localhost:8080/api/promotions/apply
Content-Type: application/json

{
  "user_id": "user-123",
  "promo_code": "WELCOME50",
  "ride_uuid": "ride-uuid-here"
}
```

#### Create Offer
```bash
POST http://localhost:8080/api/offer-management/offers
Content-Type: application/json
Headers: X-Navigate-Identity: <admin-psk>

{
  "name": "New User Discount",
  "discount_percent": 20,
  "max_discount": 100,
  "valid_until": "2024-12-31T23:59:59Z"
}
```

### 6. Safety & Emergency

#### Trigger SOS
```bash
POST http://localhost:8080/api/safety/sos
Content-Type: application/json

{
  "passenger_id": "passenger-123",
  "ride_uuid": "ride-uuid-here",
  "current_location": {"lat": 12.9716, "lon": 77.5946}
}
```

#### Report Accident
```bash
POST http://localhost:8080/api/safety/accident
Content-Type: application/json

{
  "actor_id": "driver-456",
  "actor_type": "driver",
  "ride_uuid": "ride-uuid-here",
  "current_location": {"lat": 12.9716, "lon": 77.5946},
  "severity": "major"
}
```

### 7. Testing & Automation

#### Run End-to-End Test
```bash
POST http://localhost:8080/api/automation-testing/test/end-to-end
Content-Type: application/json

{
  "scenario": "ride_completion",
  "include_cancellation": false
}
```

#### Run Cancellation Audit
```bash
POST http://localhost:8080/api/automation-testing/test/cancellation
Content-Type: application/json

{
  "test_penalty_calculation": true
}
```

### 8. Monitoring & Health

#### System Health
```bash
GET http://localhost:8080/api/supervisor/health
```

#### Agent Status
```bash
GET http://localhost:8080/api/monitoring/status
```

#### Live Traffic Stream (SSE)
```bash
GET http://localhost:8080/api/gateway/monitoring/live-traffic
Accept: text/event-stream
```

## 🔍 Swagger Documentation

### Accessing Swagger UI

1. **Open Browser**: Navigate to http://localhost:8080/docs
2. **Role-Based Access**: The UI adapts based on your JWT role:
   - **Admin-3**: Full access, can see all endpoints
   - **Admin-2**: Limited access, some endpoints hidden
   - **Admin-1**: Minimal access, validation endpoints only

### Using Swagger UI

1. **Explore Endpoints**: Browse all available API endpoints organized by tags
2. **Test APIs**: Click "Try it out" on any endpoint
3. **View Schemas**: See request/response models
4. **Authentication**: Use "Authorize" button to set JWT token or PSK

### Swagger Features

- **Interactive Testing**: Execute API calls directly from browser
- **Request/Response Examples**: See sample payloads
- **Schema Validation**: Understand required fields
- **Error Responses**: View all possible error codes

## 📊 Prometheus Monitoring

### Accessing Prometheus

1. **Web UI**: http://localhost:9090
2. **Query Metrics**: Use PromQL in the Graph tab
3. **View Targets**: Check http://localhost:9090/targets to see all agents

### Key Metrics

All agents expose metrics at `/metrics` endpoint:

- **HTTP Requests**: `navigate_http_requests_total`
- **Request Duration**: `navigate_http_request_duration_seconds`
- **BAU Tasks**: `navigate_bau_tasks_total`
- **Errors**: `navigate_errors_total`
- **Queue Sizes**: `navigate_queue_size`
- **Agent Heartbeat**: `navigate_agent_heartbeat`

### Example Queries

```promql
# Request rate per agent
rate(navigate_http_requests_total[5m])

# P95 latency
histogram_quantile(0.95, navigate_http_request_duration_seconds_bucket)

# Error rate
rate(navigate_errors_total[5m])

# Agent availability
navigate_agent_heartbeat
```

### Scrape Targets

All 18 agents are configured as scrape targets:
- matchmaker, gateway, subscription, treasurer, cancellation
- archivist, registration-passenger, registration-driver
- compliance-audit, supervisor, strategist, offer-management
- promotions, bid-calibration, reputation, automation-testing, monitoring

## 📈 Grafana Dashboards

### Accessing Grafana

1. **Web UI**: http://localhost:3000
2. **Login**: 
   - Username: `admin`
   - Password: `admin`
3. **Change Password**: You'll be prompted on first login

### Pre-Configured Dashboards

Navigate to **Dashboards** → **Navigate**:

1. **System Overview Dashboard**
   - Agent heartbeat status
   - Request rates across all agents
   - Error rates and types
   - Queue sizes
   - Business metrics (ride requests)

2. **Agent Detail Dashboard**
   - Select agent from dropdown
   - Agent-specific metrics
   - Request duration (p50, p95, p99)
   - BAU task success rates
   - Error breakdown

### Creating Custom Dashboards

1. Click **"+"** → **"Dashboard"**
2. Add panels with Prometheus queries
3. Use variables for dynamic filtering
4. Save dashboard to `/grafana/dashboards/` for persistence

### Grafana Features

- **Real-time Updates**: Auto-refresh dashboards
- **Alerting**: Set up alerts based on metrics
- **Annotations**: Mark events on graphs
- **Export/Import**: Share dashboards as JSON

## 🛠️ Development

### Local Development (Without Docker)

1. **Install Dependencies**:
   ```bash
   # Install shared dependencies
   pip install -r shared/requirements.txt
   
   # Install agent-specific dependencies
   pip install -r agents/gateway/requirements.txt
   pip install -r agents/matchmaker/requirements.txt
   # ... repeat for other agents
   ```

2. **Set Environment Variables**:
   ```bash
   export REDIS_HOST=localhost
   export REDIS_PORT=6379
   export REDIS_USERNAME=gateway
   export REDIS_PASSWORD=gateway_psk_2024!secure
   export NAVIGATE_PSK=default_psk_change_in_production
   export SERVICE_NAME=gateway
   export LOG_LEVEL=INFO
   ```

3. **Run Agent**:
   ```bash
   cd agents/gateway
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

### Project Structure

```
Navigate-monorepo/
├── agents/                    # All agent services
│   ├── gateway/              # API Gateway & Command Center
│   ├── matchmaker/           # Ride matching & bidding
│   ├── treasurer/            # Payment processing
│   ├── archivist/            # Data archival
│   ├── registration-passenger/ # Passenger registration
│   ├── registration-driver/  # Driver registration
│   ├── compliance-audit/     # Compliance checks
│   ├── bid-calibration/      # Dynamic pricing
│   ├── strategist/           # Pricing strategy
│   ├── subscription/         # Subscription management
│   ├── offer-management/     # Promotional offers
│   ├── promotions/           # Promotion engine
│   ├── supervisor/           # System orchestration
│   ├── monitoring/           # Health monitoring
│   ├── cancellation/         # Cancellation handling
│   ├── automation-testing/   # QA automation
│   └── reputation/           # Reputation & gamification
├── shared/                    # Shared libraries
│   ├── logger.py            # Logging utilities
│   ├── redis_client.py      # Redis connectivity
│   ├── security.py          # Authentication
│   ├── metrics.py           # Prometheus metrics
│   └── factory.py           # Service factory
├── domain/                    # Domain entities
├── adapters/                  # External adapters
├── infra/                     # Infrastructure configs
├── prometheus/                # Prometheus config
│   └── prometheus.yml        # Scrape configuration
├── grafana/                   # Grafana configs
│   ├── provisioning/        # Auto-provisioning
│   └── dashboards/          # Dashboard definitions
├── docker-compose.yml         # Main services
├── docker-compose.monitoring.yml # Monitoring stack
├── .env                       # Environment variables
└── README.md                  # This file
```

## 🔒 Security Features

### Redis ACL (Access Control Lists)

Redis is configured with scoped user permissions:
- **matchmaker**: Read/write access to `ride:*` and `bid:*` keys
- **archivist**: Read/delete access to `archive_queue:*` keys
- **treasurer**: Read/write access to `payment:*` and `transaction:*` keys
- **gateway**: Read/write access to `rate_limit:*` keys

### Service-to-Service Authentication

Internal services authenticate using:
- **PSK (Pre-Shared Key)**: Via `X-Navigate-Identity` header
- **JWT**: Via `Authorization` header (optional)

### Gateway Security

The Gateway provides:
- **Rate Limiting**: 100 requests per minute per IP (configurable)
- **JSON Sanitization**: Removes dangerous patterns (XSS, injection)
- **Request Forwarding**: Routes to internal services via Docker DNS
- **DDoS Protection**: Redis-based sliding window rate limiting

## 🧪 Testing

### Automated Testing

The Automation Testing Agent provides:

1. **End-to-End Ride Tests**:
   ```bash
   POST /api/automation-testing/test/end-to-end
   ```
   - Tests complete ride lifecycle
   - Verifies all agent interactions
   - Checks regulatory compliance

2. **Cancellation Audit**:
   ```bash
   POST /api/automation-testing/test/cancellation
   ```
   - Tests penalty calculation
   - Verifies compliance flags

3. **View Test Results**:
   ```bash
   GET /api/automation-testing/test/results/{test_id}
   ```

### Manual Testing via Swagger

1. Open http://localhost:8080/docs
2. Select endpoint
3. Click "Try it out"
4. Fill in request body
5. Execute and view response

## 🐛 Troubleshooting

### Gateway Not Accessible (Port 8080)

**First, verify the service is running**:
```bash
docker-compose ps gateway
```

**If status shows "Restarting" or "Exited"**, check logs:
```bash
docker-compose logs gateway --tail 50
```

**Common Issues**:

1. **Import Error (contextvars)**:
   - **Symptom**: `ImportError: cannot import name 'contextvar' from 'contextvars'`
   - **Solution**: This has been fixed in `shared/logger.py`. Rebuild the container:
     ```bash
     docker-compose up -d --build gateway
     ```

2. **Port Already in Use**:
   ```bash
   # Windows
   netstat -ano | findstr :8080
   
   # Linux/Mac
   lsof -i :8080
   ```
   - **Solution**: Stop the process using port 8080 or change the port in `docker-compose.yml`

3. **Redis Connection Failed**:
   - **Symptom**: Gateway can't connect to Redis
   - **Solution**: Ensure Redis is healthy:
     ```bash
     docker-compose ps redis
     docker-compose logs redis
     ```

4. **Service Not Starting**:
   - **Check dependencies**:
     ```bash
     docker-compose ps
     ```
   - **Rebuild if needed**:
     ```bash
     docker-compose up -d --build
     ```

**Verify Gateway is Working**:
```bash
# Health check (PowerShell)
Invoke-WebRequest -Uri http://localhost:8080/health

# Or open in browser:
# http://localhost:8080/health
# http://localhost:8080/docs (Swagger UI)
```

### Services Not Starting

1. **Check Redis health**:
   ```bash
   docker-compose ps redis
   docker-compose logs redis
   ```

2. **Verify network**:
   ```bash
   docker network inspect navigate-monorepo_Maps-network
   ```

3. **Check environment variables**:
   ```bash
   docker-compose config
   ```

### Prometheus Not Scraping

1. **Check targets**:
   - Visit http://localhost:9090/targets
   - Verify all agents show as "UP"

2. **Check network connectivity**:
   ```bash
   docker exec navigate-prometheus ping matchmaker
   ```

3. **Verify scrape config**:
   ```bash
   cat prometheus/prometheus.yml
   ```

### Grafana Not Loading Dashboards

1. **Check datasource**:
   - Grafana → Configuration → Data Sources
   - Verify Prometheus datasource is configured

2. **Check dashboard provisioning**:
   ```bash
   ls grafana/dashboards/
   ```

3. **Check logs**:
   ```bash
   docker-compose -f docker-compose.monitoring.yml logs grafana
   ```

### Redis Connection Issues

1. **Test Redis connection**:
   ```bash
   docker exec -it navigate-redis redis-cli -a gateway_psk_2024!secure ping
   ```

2. **Check ACL users**:
   ```bash
   docker exec -it navigate-redis redis-cli ACL LIST
   ```

## 📝 Adding New Agents

To add a new agent:

1. **Create agent directory**:
   ```bash
   mkdir -p agents/my-agent
   ```

2. **Create files**:
   - `main.py`: FastAPI application
   - `requirements.txt`: Python dependencies
   - `Dockerfile`: Container definition

3. **Follow Dockerfile pattern**:
   ```dockerfile
   FROM python:3.11-slim
   WORKDIR /app
   COPY shared/ /app/shared/
   COPY domain/ /app/domain/
   COPY agents/my-agent/ /app/agents/my-agent/
   WORKDIR /app/agents/my-agent
   RUN pip install --no-cache-dir -r requirements.txt
   WORKDIR /app
   CMD ["uvicorn", "agents.my-agent.main:app", "--host", "0.0.0.0", "--port", "8000"]
   ```

4. **Add to docker-compose.yml**:
   ```yaml
   my-agent:
     build:
       context: .
       dockerfile: agents/my-agent/Dockerfile
     container_name: navigate-my-agent
     environment:
       - REDIS_HOST=Maps-redis
       - REDIS_PORT=6379
       - SERVICE_NAME=my-agent
     networks:
       - Maps-network
     restart: unless-stopped
   ```

5. **Add to Prometheus**:
   ```yaml
   - job_name: 'my-agent'
     static_configs:
       - targets: ['my-agent:8000']
   ```

## 📞 Support & Documentation

- **API Documentation**: http://localhost:8080/docs
- **Architecture Docs**: See `/docs` directory
- **Agent-Specific Docs**: See `/docs` directory for each agent
- **Implementation Summaries**: See root directory for `*_IMPLEMENTATION_SUMMARY.md` files

## 🎯 Quick Reference

| Service | Port | Access | Purpose |
|---------|------|--------|---------|
| Gateway | 8080 | External | API Gateway, Swagger UI |
| Treasurer | 8002 | External | Payment processing |
| Offer Management | 8003 | External | Promotional offers |
| Redis | 6379 | External | Data store |
| Prometheus | 9090 | External | Metrics collection |
| Grafana | 3000 | External | Visualization |
| All Other Agents | 8000 | Internal | Access via Gateway |

## 🔄 Common Commands

```bash
# Start all services
docker-compose up -d

# Start with rebuild
docker-compose up -d --build

# View logs
docker-compose logs -f [service-name]

# Stop all services
docker-compose down

# Restart a service
docker-compose restart [service-name]

# Check service status
docker-compose ps

# Validate configuration
docker-compose config

# Start monitoring stack
docker-compose -f docker-compose.monitoring.yml up -d

# View all logs
docker-compose logs -f
```

---

**Ready to start?** Run `docker-compose up -d` and visit http://localhost:8080/docs to explore the APIs!
