# System Logic (Developer Map)

This document is a practical “one page” reference for developers.

## Repos / Apps

- **Backend**: `Navigate-monorepo`
- **Admin UI**: `admin-panel-new`

## Runtime topology (Docker Compose)

### Exposed host ports

- **Gateway**: `http://localhost:8080` (container `gateway:8000`)
- **Treasurer**: `http://localhost:8002` (container `treasurer:8000`)
- **Offer Management**: `http://localhost:8003` (container `offer-management:8000`)
- **Redis**: `localhost:6379` (`navigate-redis`)
- **Postgres (PostGIS)**: `localhost:5432` (`navigate-postgres`)
- **MinIO**:
  - API `http://localhost:9000`
  - Console `http://localhost:9001`

### Internal-only services

Most agents run on container port `8000` and are intended to be reached through the **Gateway**.

## Agent catalog (high level)

- **Gateway**: entry point, request forwarding, Swagger aggregation.
- **Matchmaker**: ride request lifecycle, bidding.
- **Treasurer**:
  - legacy payment processing + Razorpay/Zoho flows
  - **Titanium Pricing & Fintech Engine** (fare rules + wallets/escrow + payout operations)
- **Subscription**: plan entitlements/capability gating (feature access).
- **Cancellation**: cancellation penalty computation + workflows.
- **Supervisor / Monitoring / Automation-testing**: ops + test harness.

## Titanium Pricing & Fintech Engine

### Code entry points

- **Pricing rules & calculation**: `agents/treasurer/fare_calculator.py`
- **Wallet/escrow/payout flows**: `agents/treasurer/payout_manager.py`
- **Admin endpoints**: `agents/treasurer/main.py`
- **DB schema**: `infra/fare_migration_unified.sql`

### Treasury endpoints (Titanium)

Base URL (local dev): `http://localhost:8002`

- **Fare rules**
  - `GET  /fares`
  - `POST /fares` (optimistic locking: `expected_version`)
  - `POST /fares/display`
  - `POST /fares/simulate`

- **Subscription plans (Titanium payout plans)**
  - `GET  /subscriptions/plans`
  - `POST /subscriptions/plans`

- **Payout operations**
  - `POST /payout/ride-start`
  - `POST /payout/midnight-sweep`
  - `POST /payout/penalty`

### Pricing models

- `DISTANCE_TIME`: total = base + per_km*distance + per_minute*time
- `HOURLY`:
  - display shows hourly rate
  - total only computed when time is confirmed (`confirmed_time=true`)

## Database integration

### Postgres connection

Treasurer reads:

- `DATABASE_URL=postgresql://${POSTGRES_USER:-navigate}:${POSTGRES_PASSWORD:-navigate}@postgres:5432/${POSTGRES_DB:-navigate}`

### Titanium tables

- `fare_rules`
- `wallets`
- `escrow_transactions`
- `subscription_plans`
- `driver_subscriptions`

## Admin panel integration

- UI component: `admin-panel-new/src/components/admin/FareManagement.jsx`
- Route: `/fare-management` (legacy `/Pricing` redirects)
- API base for Treasurer calls: `REACT_APP_TREASURER_BASE_URL`

## Local dev flags

- Treasurer:
  - `ALLOW_DEV_AUTH_BYPASS=true` (dev only)
  - `TREASURER_CORS_ORIGINS=http://localhost:3000` (dev only)
- Admin panel:
  - `REACT_APP_ALLOW_DEV_AUTH_BYPASS=true` (dev only)

