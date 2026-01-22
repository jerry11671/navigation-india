# Navigate Offer Management System

## Overview

Production-ready Offer Management System with React/FastAPI stack for centralized offer management, real-time metrics, and automated budget controls.

## Architecture

### Backend (`/agents/offer-management`)

**FastAPI Agent** with:
- Constraint engine for offer eligibility
- Multi-condition discount logic
- Budget cap killswitch
- Overlap protection
- Timezone integrity (UTC storage, IST display)

### Frontend (`/frontend`)

**React Dashboard** with:
- Simplified table view
- Real-time metrics display
- Create offer form
- Live/Stop toggle controls

## Features

### 1. Offer Management Dashboard

#### Table View
- **Label**: Offer name (e.g., "Diwali Offer")
- **Target**: Rider, Driver, or All
- **Start/End Date**: Displayed in IST (stored in UTC)
- **Status**: LIVE/STOPPED/DRAFT with toggle switch
- **Real-Time Metrics**:
  - Redemption Count
  - Burn Rate (total discount given)
  - Attributed Revenue (revenue from offer users)
  - ROI: (Attributed Revenue - Burn Rate) / Burn Rate
  - New vs Returning: Percentage breakdown

### 2. Create New Offer Form

#### Basic Information
- **Label**: Offer name
- **Target**: Rider, Driver, or All

#### Constraint Engine
- **Frequency**: 
  - "First X rides" - Offer applies only to first X rides
  - "Every X rides" - Offer applies every Xth ride
- **Duration**: Date range picker (Start/End in IST)
- **Target ID**: Specific UserID for private offers, or 'ALL' for general

#### Discount Logic (Multi-Condition)
- **Type**: 
  - `PERCENTAGE`: Percentage discount (e.g., 10%)
  - `FLAT_AMOUNT`: Fixed amount (e.g., ₹5)
  - `MAX_OF_BOTH`: Whichever is higher (e.g., "10% or ₹5, whichever is higher")
- **Cap**: Maximum discount allowed per ride

#### Budget Cap (Killswitch)
- **Budget Cap**: Maximum total discount amount
- **Auto-Stop**: When burn rate exceeds cap, offer automatically stops
- **Supervisor Alert**: Sends alert to Supervisor queue

### 3. System Resilience

#### Over-Burn Killswitch
- Background task monitors budget caps every 5 minutes
- Automatically stops offers when budget exceeded
- Logs CRITICAL alert
- Sends Supervisor notification

#### Overlap Protection
- Only one general (non-private) offer can be active at a time
- Prevents "stacked discounts"
- Private offers can overlap
- Validation on offer creation and activation

#### Timezone Integrity
- **Storage**: All dates stored in UTC
- **Display**: All dates displayed in IST (Indian Standard Time)
- **Conversion**: Automatic UTC ↔ IST conversion
- Prevents offers starting 5.5 hours late

### 4. Logging & Analytics

#### Log Levels
- **INFO**: `"Offer {Label} toggled {Status} by Admin {ID}."`
- **CRITICAL**: `"Offer {Label} reached Budget Cap (₹{amount}). Auto-Stopped."`

#### Real-Time Metrics
- Metrics updated on every redemption
- Dashboard refreshes every 30 seconds
- All calculations done server-side

## API Endpoints

### Offer Management
- `POST /offers` - Create new offer
- `GET /offers` - Get all offers with metrics
- `GET /offers/{offer_id}` - Get specific offer
- `PATCH /offers/{offer_id}/toggle` - Toggle offer status (LIVE/STOPPED)

### Offer Application (Internal)
- `POST /offers/{offer_id}/apply` - Apply offer to a ride
  - Headers: `X-User-ID`, `X-User-Type`
  - Body: `ride_id`, `ride_amount`
  - Returns: `discount_amount`, `final_amount`, `metrics`

## Discount Calculation Examples

### Percentage Only
```json
{
  "discount_type": "PERCENTAGE",
  "percentage": 10.0,
  "max_discount_cap": 50.0
}
```
- Ride: ₹500 → Discount: ₹50 (capped at ₹50)

### Flat Amount Only
```json
{
  "discount_type": "FLAT_AMOUNT",
  "flat_amount": 25.0
}
```
- Ride: ₹500 → Discount: ₹25

### Max of Both
```json
{
  "discount_type": "MAX_OF_BOTH",
  "percentage": 10.0,
  "flat_amount": 5.0
}
```
- Ride: ₹500 → Discount: max(₹50, ₹5) = ₹50
- Ride: ₹30 → Discount: max(₹3, ₹5) = ₹5

## Constraint Examples

### First 3 Rides
```json
{
  "frequency_type": "FIRST_X_RIDES",
  "frequency_value": 3
}
```

### Every 5th Ride
```json
{
  "frequency_type": "EVERY_X_RIDES",
  "frequency_value": 5
}
```

### Private Offer
```json
{
  "is_private": true,
  "target_user_id": "user-123"
}
```

## Integration

### From Matchmaker/Treasurer
When processing a ride payment, call:
```python
POST /offers/{offer_id}/apply
Headers:
  X-User-ID: rider-123
  X-User-Type: rider
Body:
  ride_id: ride-456
  ride_amount: 250.0
```

The system will:
1. Check offer constraints
2. Calculate discount
3. Update metrics
4. Check budget cap
5. Return discount amount

## Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Frontend runs on `http://localhost:3000` and proxies API calls to backend.

## Environment Variables

```bash
# Repository
REPO_TYPE=REDIS

# Redis
REDIS_HOST=Maps-redis
REDIS_PORT=6379
REDIS_USERNAME=gateway
REDIS_PASSWORD=gateway_psk_2024!secure

# Service
SERVICE_NAME=offer-management
LOG_LEVEL=INFO
```

## Clean Architecture Integration

- Uses `IRepository` interface (no direct Redis calls)
- Domain entities (`Offer`, `OfferRedemption`, `DiscountLogic`)
- Dependency injection via `ServiceFactory`
- Infrastructure independent

