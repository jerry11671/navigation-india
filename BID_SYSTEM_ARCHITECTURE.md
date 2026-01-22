# Navigate India - Autonomous Bid-Based Ride System Architecture
## 2100-Style Agentic System Design

**Vision:** World's first fully autonomous, AI-powered bid-based ride-hailing platform with real-time market dynamics, predictive pricing, and self-optimizing algorithms.

---

## 🚀 SYSTEM OVERVIEW

### Core Philosophy
- **Autonomous Agents:** Each component is an intelligent agent making real-time decisions
- **Market Dynamics:** True free-market pricing with regulatory compliance
- **Predictive AI:** ML models predict demand, supply, and optimal pricing
- **Self-Healing:** Auto-recovery from failures without human intervention
- **Real-Time Everything:** WebSocket-driven, sub-second response times

### Architecture Layers
```
┌─────────────────────────────────────────────────────────────┐
│                    CUSTOMER & DRIVER APPS                   │
│              (Flutter - 120fps Animations)                  │
└─────────────────────────────────────────────────────────────┘
                            ↕ WebSocket
┌─────────────────────────────────────────────────────────────┐
│                     API GATEWAY (8000)                       │
│           Load Balancer, Rate Limiter, Auth                 │
└─────────────────────────────────────────────────────────────┘
                            ↕ gRPC
┌──────────────┬──────────────┬──────────────┬───────────────┐
│ BID SERVICE  │  AUCTION     │  WALLET      │  COMPLIANCE   │
│   (8040)     │  ENGINE      │  SERVICE     │  ENGINE       │
│              │  (8006)      │  (8030)      │  (8045)       │
└──────────────┴──────────────┴──────────────┴───────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│              POSTGRESQL + REDIS + ELASTICSEARCH             │
│              Time-Series DB (InfluxDB) for Metrics          │
└─────────────────────────────────────────────────────────────┘
```

---

## 📊 DATABASE SCHEMA

### 1. Ride Requests Table
```sql
CREATE TABLE ride_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES users(id),
    
    -- Location
    pickup_location GEOGRAPHY(POINT, 4326) NOT NULL,
    pickup_address TEXT NOT NULL,
    drop_location GEOGRAPHY(POINT, 4326) NOT NULL,
    drop_address TEXT NOT NULL,
    
    -- Trip Details
    estimated_distance_km DECIMAL(10,2),
    estimated_duration_min INT,
    vehicle_type VARCHAR(50) NOT NULL, -- 'auto', 'sedan', 'suv', 'bike'
    
    -- Pricing
    estimated_base_fare DECIMAL(10,2),
    max_budget DECIMAL(10,2), -- Customer's max price
    surge_multiplier DECIMAL(3,2) DEFAULT 1.0 CHECK (surge_multiplier <= 1.5), -- COMPLIANCE
    
    -- Bid Management
    bid_deadline TIMESTAMP NOT NULL, -- When bidding closes
    auto_select_enabled BOOLEAN DEFAULT true,
    min_bids_required INT DEFAULT 1,
    
    -- Status
    status VARCHAR(30) NOT NULL DEFAULT 'BIDDING_OPEN',
    -- Status: BIDDING_OPEN, BIDDING_CLOSED, DRIVER_MATCHED, 
    --         DRIVER_EN_ROUTE, ARRIVED, RIDE_STARTED, RIDE_COMPLETED,
    --         CANCELLED_CUSTOMER, CANCELLED_DRIVER, CANCELLED_NO_BIDS, DISPUTED
    
    -- Winner
    winning_bid_id UUID REFERENCES bids(id),
    matched_driver_id UUID REFERENCES users(id),
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    bidding_closed_at TIMESTAMP,
    matched_at TIMESTAMP,
    ride_started_at TIMESTAMP,
    ride_completed_at TIMESTAMP,
    
    -- Compliance
    state_code VARCHAR(10), -- For state-specific rules
    compliance_validated BOOLEAN DEFAULT false,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    
    INDEX idx_status (status),
    INDEX idx_customer (customer_id),
    INDEX idx_created (created_at DESC),
    INDEX idx_bidding_deadline (bid_deadline) WHERE status = 'BIDDING_OPEN'
);
```

### 2. Bids Table
```sql
CREATE TABLE bids (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ride_request_id UUID NOT NULL REFERENCES ride_requests(id) ON DELETE CASCADE,
    driver_id UUID NOT NULL REFERENCES users(id),
    
    -- Bid Details
    bid_amount DECIMAL(10,2) NOT NULL CHECK (bid_amount > 0),
    estimated_pickup_time INT NOT NULL, -- minutes
    
    -- Driver Info (denormalized for faster ranking)
    driver_rating DECIMAL(3,2) NOT NULL,
    driver_total_rides INT NOT NULL,
    vehicle_number VARCHAR(20),
    vehicle_model VARCHAR(100),
    
    -- Pricing Breakdown
    base_fare DECIMAL(10,2) NOT NULL,
    distance_charge DECIMAL(10,2),
    time_charge DECIMAL(10,2),
    surge_charge DECIMAL(10,2) DEFAULT 0,
    
    -- Commission Calculation
    commission_rate DECIMAL(5,4) NOT NULL CHECK (commission_rate <= 0.20), -- COMPLIANCE: Max 20%
    commission_amount DECIMAL(10,2) NOT NULL,
    gst_on_commission DECIMAL(10,2) NOT NULL, -- 18% GST
    driver_net_earnings DECIMAL(10,2) NOT NULL, -- bid_amount - commission - gst
    
    -- Ranking
    ai_score DECIMAL(5,2), -- ML model score (0-100)
    rank INT, -- Position in bid list (1 = best)
    
    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    -- Status: PENDING, RANKED, ACCEPTED, REJECTED, EXPIRED, WITHDRAWN
    
    -- Timestamps
    submitted_at TIMESTAMP DEFAULT NOW(),
    expires_at TIMESTAMP NOT NULL,
    accepted_at TIMESTAMP,
    
    -- Compliance
    complies_with_min_fare BOOLEAN DEFAULT true,
    complies_with_max_surge BOOLEAN DEFAULT true,
    complies_with_commission BOOLEAN DEFAULT true,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    
    UNIQUE (ride_request_id, driver_id), -- One bid per driver per ride
    INDEX idx_ride_request (ride_request_id, rank),
    INDEX idx_driver (driver_id),
    INDEX idx_status (status),
    INDEX idx_submitted (submitted_at DESC)
);
```

### 3. Rides Table (Completed Rides)
```sql
CREATE TABLE rides (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ride_request_id UUID NOT NULL REFERENCES ride_requests(id),
    bid_id UUID NOT NULL REFERENCES bids(id),
    customer_id UUID NOT NULL REFERENCES users(id),
    driver_id UUID NOT NULL REFERENCES users(id),
    
    -- Route
    pickup_location GEOGRAPHY(POINT, 4326) NOT NULL,
    pickup_address TEXT NOT NULL,
    drop_location GEOGRAPHY(POINT, 4326) NOT NULL,
    drop_address TEXT NOT NULL,
    actual_route GEOGRAPHY(LINESTRING, 4326), -- GPS track
    
    -- Trip Metrics
    actual_distance_km DECIMAL(10,2),
    actual_duration_min INT,
    waiting_time_min INT DEFAULT 0,
    
    -- Pricing
    bid_amount DECIMAL(10,2) NOT NULL,
    waiting_charges DECIMAL(10,2) DEFAULT 0, -- ₹2/min
    toll_charges DECIMAL(10,2) DEFAULT 0,
    parking_charges DECIMAL(10,2) DEFAULT 0,
    final_fare DECIMAL(10,2) NOT NULL,
    
    -- Commission & Taxes
    commission_rate DECIMAL(5,4) NOT NULL,
    commission_amount DECIMAL(10,2) NOT NULL,
    cgst DECIMAL(10,2) DEFAULT 0, -- 9% for intra-state
    sgst DECIMAL(10,2) DEFAULT 0, -- 9% for intra-state
    igst DECIMAL(10,2) DEFAULT 0, -- 18% for inter-state
    total_gst DECIMAL(10,2) NOT NULL,
    
    -- Earnings
    driver_gross_earnings DECIMAL(10,2) NOT NULL, -- final_fare - commission
    driver_net_earnings DECIMAL(10,2) NOT NULL, -- gross - gst
    platform_earnings DECIMAL(10,2) NOT NULL, -- commission + gst
    
    -- Payment
    payment_status VARCHAR(20) DEFAULT 'PENDING',
    -- Status: PENDING, WALLET_BLOCKED, DEDUCTED, SETTLED_TO_DRIVER, REFUNDED
    wallet_transaction_id UUID,
    
    -- Ratings
    customer_rating INT CHECK (customer_rating >= 1 AND customer_rating <= 5),
    driver_rating INT CHECK (driver_rating >= 1 AND driver_rating <= 5),
    customer_feedback TEXT,
    driver_feedback TEXT,
    
    -- Status
    status VARCHAR(30) NOT NULL,
    
    -- Timestamps
    started_at TIMESTAMP NOT NULL,
    completed_at TIMESTAMP NOT NULL,
    
    -- Compliance
    complies_with_surge_cap BOOLEAN DEFAULT true,
    complies_with_commission_cap BOOLEAN DEFAULT true,
    gst_invoice_generated BOOLEAN DEFAULT false,
    gst_invoice_number VARCHAR(50),
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    
    INDEX idx_customer (customer_id),
    INDEX idx_driver (driver_id),
    INDEX idx_completed (completed_at DESC),
    INDEX idx_payment_status (payment_status)
);
```

### 4. Wallets Table
```sql
CREATE TABLE wallets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) UNIQUE,
    user_type VARCHAR(20) NOT NULL, -- 'CUSTOMER' or 'DRIVER'
    
    -- Balance
    balance DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (balance >= 0),
    blocked_amount DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (blocked_amount >= 0),
    available_balance DECIMAL(10,2) GENERATED ALWAYS AS (balance - blocked_amount) STORED,
    
    -- Limits
    wallet_limit DECIMAL(10,2) NOT NULL DEFAULT 10000, -- Max balance
    daily_load_limit DECIMAL(10,2) DEFAULT 200000,
    transaction_limit DECIMAL(10,2) DEFAULT 100000,
    
    -- Lifetime Stats
    lifetime_loaded DECIMAL(12,2) DEFAULT 0, -- Customer only
    lifetime_spent DECIMAL(12,2) DEFAULT 0, -- Customer only
    lifetime_earned DECIMAL(12,2) DEFAULT 0, -- Driver only
    lifetime_redeemed DECIMAL(12,2) DEFAULT 0, -- Driver only
    total_commission_paid DECIMAL(12,2) DEFAULT 0, -- Driver only
    total_gst_paid DECIMAL(12,2) DEFAULT 0, -- Driver only
    
    -- Verification
    kyc_level VARCHAR(20) DEFAULT 'BASIC', -- BASIC, MEDIUM, FULL
    kyc_verified_at TIMESTAMP,
    pan_verified BOOLEAN DEFAULT false,
    bank_account_verified BOOLEAN DEFAULT false,
    
    -- Security
    pin_set BOOLEAN DEFAULT false,
    pin_hash VARCHAR(255),
    locked BOOLEAN DEFAULT false,
    locked_reason TEXT,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    last_transaction_at TIMESTAMP,
    
    INDEX idx_user (user_id),
    INDEX idx_user_type (user_type)
);
```

### 5. Wallet Transactions Table
```sql
CREATE TABLE wallet_transactions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    wallet_id UUID NOT NULL REFERENCES wallets(id),
    
    -- Transaction Details
    type VARCHAR(30) NOT NULL,
    -- Type: LOAD, DEDUCT_RIDE, BLOCK_FOR_RIDE, UNBLOCK, CREDIT_EARNINGS,
    --       REDEMPTION, REFUND, COMMISSION, GST, TDS, PENALTY, BONUS
    amount DECIMAL(10,2) NOT NULL,
    
    -- Balance Snapshots
    balance_before DECIMAL(10,2) NOT NULL,
    balance_after DECIMAL(10,2) NOT NULL,
    
    -- References
    ride_id UUID REFERENCES rides(id),
    ride_request_id UUID REFERENCES ride_requests(id),
    payment_gateway_txn_id VARCHAR(100),
    bank_reference VARCHAR(100),
    
    -- Status
    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    -- Status: PENDING, PROCESSING, SUCCESS, FAILED, REVERSED
    
    -- Description
    description TEXT NOT NULL,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    processed_at TIMESTAMP,
    
    INDEX idx_wallet (wallet_id, created_at DESC),
    INDEX idx_type (type),
    INDEX idx_status (status),
    INDEX idx_ride (ride_id),
    INDEX idx_created (created_at DESC)
);
```

### 6. Bid Audit Log Table
```sql
CREATE TABLE bid_audit_log (
    id BIGSERIAL PRIMARY KEY,
    bid_id UUID REFERENCES bids(id),
    ride_request_id UUID REFERENCES ride_requests(id),
    
    -- Event
    event_type VARCHAR(50) NOT NULL,
    -- Event: BID_SUBMITTED, BID_RANKED, BID_ACCEPTED, BID_REJECTED, 
    --        BID_EXPIRED, BID_WITHDRAWN, RANK_CHANGED
    
    -- Actor
    actor_id UUID, -- user_id or 'SYSTEM'
    actor_type VARCHAR(20), -- DRIVER, CUSTOMER, ADMIN, SYSTEM
    
    -- Changes
    old_status VARCHAR(20),
    new_status VARCHAR(20),
    old_rank INT,
    new_rank INT,
    
    -- Context
    reason TEXT,
    metadata JSONB DEFAULT '{}'::jsonb,
    
    -- Timestamp
    timestamp TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_bid (bid_id, timestamp DESC),
    INDEX idx_ride_request (ride_request_id, timestamp DESC),
    INDEX idx_event_type (event_type),
    INDEX idx_timestamp (timestamp DESC)
);
```

### 7. Compliance Rules Table
```sql
CREATE TABLE compliance_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Jurisdiction
    country_code VARCHAR(10) DEFAULT 'IN',
    state_code VARCHAR(10), -- NULL means applies to all states
    city VARCHAR(100),
    
    -- Rule Type
    rule_type VARCHAR(50) NOT NULL,
    -- Type: SURGE_CAP, COMMISSION_CAP, MIN_FARE, MAX_FARE, DRIVER_HOURS,
    --       INSURANCE, CANCELLATION_PENALTY, DRIVER_COMMISSION
    
    -- Rule Values
    rule_value JSONB NOT NULL,
    -- Example for SURGE_CAP: {"max_multiplier": 1.5}
    -- Example for COMMISSION_CAP: {"max_rate": 0.20}
    -- Example for DRIVER_HOURS: {"max_continuous_hours": 12, "min_break_hours": 10}
    
    -- Validity
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_active BOOLEAN DEFAULT true,
    
    -- Priority
    priority INT DEFAULT 100, -- Higher = more specific rule takes precedence
    
    -- Metadata
    description TEXT,
    reference_law TEXT, -- e.g., "Motor Vehicles Act 2019, Section 93"
    created_by UUID REFERENCES users(id),
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_state (state_code),
    INDEX idx_rule_type (rule_type),
    INDEX idx_active (is_active, effective_from, effective_to)
);
```

### 8. Driver Insurance Coverage Table
```sql
CREATE TABLE driver_insurance (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id UUID NOT NULL REFERENCES users(id) UNIQUE,
    
    -- Master Policy (Group Insurance)
    master_policy_id UUID REFERENCES insurance_master_policies(id),
    policy_number VARCHAR(100) NOT NULL,
    
    -- Coverage
    health_insurance_amount DECIMAL(12,2) NOT NULL DEFAULT 500000, -- ₹5 Lakhs
    term_insurance_amount DECIMAL(12,2) NOT NULL DEFAULT 1000000, -- ₹10 Lakhs
    accident_coverage_amount DECIMAL(12,2) DEFAULT 1000000,
    
    -- Validity
    coverage_start_date DATE NOT NULL,
    coverage_end_date DATE NOT NULL,
    is_active BOOLEAN DEFAULT true,
    
    -- Claims
    claims_filed INT DEFAULT 0,
    total_claims_amount DECIMAL(12,2) DEFAULT 0,
    
    -- Verification
    verified_by_admin BOOLEAN DEFAULT false,
    verified_at TIMESTAMP,
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_driver (driver_id),
    INDEX idx_expiry (coverage_end_date) WHERE is_active = true
);
```

### 9. Driver Work Hours Tracking Table
```sql
CREATE TABLE driver_work_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    driver_id UUID NOT NULL REFERENCES users(id),
    
    -- Session
    session_start TIMESTAMP NOT NULL,
    session_end TIMESTAMP,
    duration_hours DECIMAL(5,2),
    
    -- Rides Completed
    rides_completed INT DEFAULT 0,
    earnings DECIMAL(10,2) DEFAULT 0,
    
    -- Break Compliance
    previous_session_end TIMESTAMP,
    break_duration_hours DECIMAL(5,2),
    complies_with_break_rule BOOLEAN DEFAULT true, -- Min 10 hours break
    
    -- Compliance Validation
    complies_with_max_hours BOOLEAN DEFAULT true CHECK (duration_hours <= 12), -- COMPLIANCE
    auto_logged_out BOOLEAN DEFAULT false,
    logout_reason VARCHAR(50),
    
    -- Status
    status VARCHAR(20) DEFAULT 'ACTIVE', -- ACTIVE, ENDED, FORCED_LOGOUT
    
    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_driver (driver_id, session_start DESC),
    INDEX idx_active (driver_id) WHERE status = 'ACTIVE'
);
```

---

## 🤖 AUTONOMOUS AUCTION ENGINE

### Bid Ranking Algorithm

```python
class AutonomousAuctionEngine:
    """
    AI-Powered Auction Engine with Multi-Objective Optimization
    Optimizes for: Price, ETA, Driver Quality, Market Balance
    """
    
    def __init__(self):
        self.ml_model = load_model('bid_ranking_v3.h5')
        self.price_weight = 0.40
        self.driver_rating_weight = 0.30
        self.eta_weight = 0.20
        self.vehicle_condition_weight = 0.10
        
    def rank_bids(self, ride_request: RideRequest, bids: List[Bid]) -> List[RankedBid]:
        """
        Autonomous bid ranking with ML-based scoring
        Returns bids sorted by composite score
        """
        ranked_bids = []
        
        for bid in bids:
            # Compliance validation
            if not self.validate_compliance(bid, ride_request):
                bid.status = 'REJECTED'
                continue
            
            # Calculate individual scores
            price_score = self.calculate_price_score(bid.bid_amount, ride_request.estimated_base_fare)
            rating_score = self.calculate_rating_score(bid.driver_rating, bid.driver_total_rides)
            eta_score = self.calculate_eta_score(bid.estimated_pickup_time)
            vehicle_score = self.calculate_vehicle_score(bid.vehicle_model, bid.metadata)
            
            # ML-based prediction
            features = self.extract_features(bid, ride_request)
            ml_score = self.ml_model.predict(features)[0]
            
            # Composite score
            composite_score = (
                self.price_weight * price_score +
                self.driver_rating_weight * rating_score +
                self.eta_weight * eta_score +
                self.vehicle_condition_weight * vehicle_score
            )
            
            # Blend with ML score
            final_score = 0.7 * composite_score + 0.3 * ml_score
            
            ranked_bids.append(RankedBid(
                bid=bid,
                price_score=price_score,
                rating_score=rating_score,
                eta_score=eta_score,
                vehicle_score=vehicle_score,
                ml_score=ml_score,
                composite_score=composite_score,
                final_score=final_score
            ))
        
        # Sort by final score (descending)
        ranked_bids.sort(key=lambda x: x.final_score, reverse=True)
        
        # Assign ranks
        for i, ranked_bid in enumerate(ranked_bids, start=1):
            ranked_bid.bid.rank = i
            ranked_bid.bid.ai_score = ranked_bid.final_score
        
        return ranked_bids
    
    def validate_compliance(self, bid: Bid, ride_request: RideRequest) -> bool:
        """Validate bid against aggregator license regulations"""
        
        # 1. Commission cap: Max 20%
        if bid.commission_rate > 0.20:
            return False
        
        # 2. Surge cap: Max 1.5x
        if ride_request.surge_multiplier > 1.5:
            return False
        
        # 3. Minimum fare: State-specific
        min_fare = self.get_min_fare(ride_request.state_code, ride_request.vehicle_type)
        if bid.bid_amount < min_fare:
            return False
        
        # 4. Driver work hours: Max 12 hours continuous
        if not self.validate_driver_work_hours(bid.driver_id):
            return False
        
        # 5. Insurance: Active coverage required
        if not self.validate_driver_insurance(bid.driver_id):
            return False
        
        return True
    
    def calculate_price_score(self, bid_amount: Decimal, estimated_fare: Decimal) -> float:
        """Lower bid = higher score (0-100)"""
        if bid_amount <= estimated_fare * 0.8:  # 20% below estimate
            return 100
        elif bid_amount <= estimated_fare:
            return 80 + (1 - (bid_amount / estimated_fare)) * 100
        elif bid_amount <= estimated_fare * 1.2:  # Up to 20% above
            return 60 - ((bid_amount / estimated_fare - 1) * 100)
        else:
            return max(0, 40 - ((bid_amount / estimated_fare - 1.2) * 200))
    
    def calculate_rating_score(self, rating: Decimal, total_rides: int) -> float:
        """Higher rating + more rides = higher score (0-100)"""
        rating_score = (rating / 5.0) * 70  # 70% weight to rating
        
        # Experience bonus
        if total_rides >= 1000:
            experience_score = 30
        elif total_rides >= 500:
            experience_score = 25
        elif total_rides >= 100:
            experience_score = 20
        elif total_rides >= 50:
            experience_score = 15
        else:
            experience_score = (total_rides / 50) * 10
        
        return rating_score + experience_score
    
    def calculate_eta_score(self, eta_minutes: int) -> float:
        """Faster pickup = higher score (0-100)"""
        if eta_minutes <= 3:
            return 100
        elif eta_minutes <= 5:
            return 90
        elif eta_minutes <= 10:
            return 80 - ((eta_minutes - 5) * 2)
        else:
            return max(0, 60 - ((eta_minutes - 10) * 3))
    
    def auto_select_winner(self, ride_request_id: UUID, timeout_seconds: int = 30):
        """
        Auto-select best bid after deadline
        Runs as async background task
        """
        await asyncio.sleep(timeout_seconds)
        
        ride_request = await db.get_ride_request(ride_request_id)
        
        if ride_request.status != 'BIDDING_OPEN':
            return  # Already processed
        
        bids = await db.get_bids(ride_request_id, status='PENDING')
        
        if not bids:
            await self.handle_no_bids(ride_request)
            return
        
        # Rank bids
        ranked_bids = self.rank_bids(ride_request, bids)
        
        # Select winner (rank 1)
        winner = ranked_bids[0].bid
        
        # Update statuses
        await db.update_bid_status(winner.id, 'ACCEPTED')
        await db.update_ride_request_status(ride_request_id, 'DRIVER_MATCHED', winning_bid_id=winner.id)
        
        # Reject other bids
        for ranked_bid in ranked_bids[1:]:
            await db.update_bid_status(ranked_bid.bid.id, 'REJECTED')
        
        # Notify customer and driver via WebSocket
        await websocket.send_to_customer(ride_request.customer_id, {
            "type": "DRIVER_MATCHED",
            "ride_request_id": ride_request_id,
            "driver": winner.driver_details,
            "final_fare": winner.bid_amount,
            "eta": winner.estimated_pickup_time
        })
        
        await websocket.send_to_driver(winner.driver_id, {
            "type": "BID_ACCEPTED",
            "ride_request_id": ride_request_id,
            "pickup_location": ride_request.pickup_location,
            "customer_name": ride_request.customer_name
        })
```

---

## 🌐 WEBSOCKET PROTOCOL

### Customer WebSocket Events

```javascript
// Connect
ws.connect(`wss://navigate-india.com/ws/customer/${customerId}`)

// Subscribe to ride updates
{
  "type": "SUBSCRIBE_RIDE",
  "ride_request_id": "uuid"
}

// Incoming: New bid notification (120fps animation trigger)
{
  "type": "NEW_BID",
  "bid_id": "uuid",
  "driver_name": "Ramesh Kumar",
  "driver_rating": 4.8,
  "bid_amount": 450,
  "estimated_pickup_time": 3,
  "vehicle_number": "KA01AB1234",
  "vehicle_model": "Honda City",
  "rank": 1,
  "total_bids": 5
}

// Incoming: Bid ranking update
{
  "type": "BID_RANKING_UPDATE",
  "ride_request_id": "uuid",
  "top_3_bids": [
    {"rank": 1, "driver": "...", "amount": 450, "eta": 3},
    {"rank": 2, "driver": "...", "amount": 475, "eta": 5},
    {"rank": 3, "driver": "...", "amount": 490, "eta": 4}
  ],
  "countdown_seconds": 15
}

// Outgoing: Customer accepts specific bid
{
  "type": "ACCEPT_BID",
  "bid_id": "uuid"
}

// Incoming: Driver matched
{
  "type": "DRIVER_MATCHED",
  "driver": {
    "id": "uuid",
    "name": "Ramesh Kumar",
    "rating": 4.8,
    "phone": "+91XXXXXXXXXX",
    "vehicle": "Honda City - KA01AB1234",
    "photo_url": "https://..."
  },
  "final_fare": 450,
  "eta": 3
}
```

### Driver WebSocket Events

```javascript
// Connect
ws.connect(`wss://navigate-india.com/ws/driver/${driverId}`)

// Incoming: New ride request nearby (with sound + vibration)
{
  "type": "NEW_RIDE_REQUEST",
  "ride_request_id": "uuid",
  "pickup_location": {"lat": 12.9716, "lng": 77.5946},
  "drop_location": {"lat": 12.2958, "lng": 76.6394},
  "distance_km": 5.2,
  "estimated_fare": 500,
  "estimated_duration_min": 15,
  "vehicle_type": "sedan",
  "bid_deadline": "2026-01-20T23:00:00Z",
  "countdown_seconds": 30
}

// Outgoing: Driver submits bid
{
  "type": "SUBMIT_BID",
  "ride_request_id": "uuid",
  "bid_amount": 450,
  "estimated_pickup_time": 3,
  "message": "On my way! Clean AC car"
}

// Incoming: Bid accepted
{
  "type": "BID_ACCEPTED",
  "ride_request_id": "uuid",
  "customer": {
    "name": "Priya Sharma",
    "rating": 4.9,
    "phone": "+91XXXXXXXXXX",
    "photo_url": "https://..."
  },
  "pickup_address": "MG Road, Bangalore",
  "drop_address": "Mysore Palace",
  "final_fare": 450
}

// Incoming: Bid rejected
{
  "type": "BID_REJECTED",
  "ride_request_id": "uuid",
  "reason": "Customer selected lower bid",
  "your_rank": 3
}
```

---

## 🎨 UI/UX DESIGN - 120FPS ANIMATIONS

### Customer App - Bid Viewing Screen

**Color Palette** (Existing Navigate India Colors):
- Primary: `#667eea` (Purple Blue)
- Secondary: `#764ba2` (Deep Purple)
- Success: `#4CAF50` (Green)
- Warning: `#FF9800` (Orange)
- Error: `#F44336` (Red)
- Background: `#F5F7FA`
- Card: `#FFFFFF`

**Font**: Inter, SF Pro (iOS), Roboto (Android)

**Animation Framework**: Flutter Rive + Custom 120fps animations

```dart
// customer-ui/lib/screens/bid_viewing_screen.dart
class BidViewingScreen extends StatefulWidget {
  final String rideRequestId;
  
  @override
  _BidViewingScreenState createState() => _BidViewingScreenState();
}

class _BidViewingScreenState extends State<BidViewingScreen>
    with TickerProviderStateMixin {
  
  late AnimationController _pulseController;
  late AnimationController _slideController;
  late AnimationController _countdownController;
  
  List<Bid> bids = [];
  int countdownSeconds = 30;
  
  @override
  void initState() {
    super.initState();
    
    // 120fps pulse animation for new bids
    _pulseController = AnimationController(
      vsync: this,
      duration: Duration(milliseconds: 800),
    )..repeat(reverse: true);
    
    // Slide-in animation for bid cards
    _slideController = AnimationController(
      vsync: this,
      duration: Duration(milliseconds: 400),
    );
    
    // Countdown circular progress
    _countdownController = AnimationController(
      vsync: this,
      duration: Duration(seconds: countdownSeconds),
    )..forward();
    
    _connectWebSocket();
  }
  
  void _connectWebSocket() {
    final channel = IOWebSocketChannel.connect(
      'wss://navigate-india.com/ws/customer/${userId}',
    );
    
    channel.stream.listen((message) {
      final data = jsonDecode(message);
      
      if (data['type'] == 'NEW_BID') {
        setState(() {
          bids.add(Bid.fromJson(data));
          _triggerNewBidAnimation();
          HapticFeedback.lightImpact(); // Subtle vibration
        });
      }
      
      if (data['type'] == 'BID_RANKING_UPDATE') {
        setState(() {
          bids = data['top_3_bids'].map((b) => Bid.fromJson(b)).toList();
          countdownSeconds = data['countdown_seconds'];
        });
      }
    });
  }
  
  void _triggerNewBidAnimation() {
    _slideController.reset();
    _slideController.forward();
    _pulseController.forward(from: 0);
  }
  
  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Color(0xFFF5F7FA),
      body: CustomScrollView(
        physics: BouncingScrollPhysics(), // iOS-style bounce
        slivers: [
          // Animated header with countdown
          SliverAppBar(
            expandedHeight: 200,
            pinned: true,
            flexibleSpace: FlexibleSpaceBar(
              background: Container(
                decoration: BoxDecoration(
                  gradient: LinearGradient(
                    colors: [Color(0xFF667eea), Color(0xFF764ba2)],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                ),
                child: Center(
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Text(
                        'Drivers Are Bidding!',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 28,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      SizedBox(height: 20),
                      // Circular countdown timer
                      AnimatedBuilder(
                        animation: _countdownController,
                        builder: (context, child) {
                          return Stack(
                            alignment: Alignment.center,
                            children: [
                              SizedBox(
                                width: 100,
                                height: 100,
                                child: CircularProgressIndicator(
                                  value: 1 - _countdownController.value,
                                  strokeWidth: 8,
                                  backgroundColor: Colors.white.withOpacity(0.3),
                                  valueColor: AlwaysStoppedAnimation<Color>(Colors.white),
                                ),
                              ),
                              Text(
                                '${countdownSeconds}s',
                                style: TextStyle(
                                  color: Colors.white,
                                  fontSize: 32,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ],
                          );
                        },
                      ),
                      SizedBox(height: 10),
                      Text(
                        '${bids.length} bids received',
                        style: TextStyle(
                          color: Colors.white.withOpacity(0.9),
                          fontSize: 16,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ),
          
          // Bid list with 120fps animations
          SliverPadding(
            padding: EdgeInsets.all(16),
            sliver: SliverList(
              delegate: SliverChildBuilderDelegate(
                (context, index) {
                  final bid = bids[index];
                  
                  return SlideTransition(
                    position: Tween<Offset>(
                      begin: Offset(1, 0),
                      end: Offset.zero,
                    ).animate(CurvedAnimation(
                      parent: _slideController,
                      curve: Curves.easeOutCubic,
                    )),
                    child: FadeTransition(
                      opacity: _slideController,
                      child: _buildBidCard(bid, index),
                    ),
                  );
                },
                childCount: bids.length,
              ),
            ),
          ),
        ],
      ),
      
      // Auto-select toggle
      bottomNavigationBar: Container(
        padding: EdgeInsets.all(16),
        decoration: BoxDecoration(
          color: Colors.white,
          boxShadow: [
            BoxShadow(
              color: Colors.black.withOpacity(0.05),
              blurRadius: 10,
              offset: Offset(0, -5),
            ),
          ],
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Auto-select best bid',
              style: TextStyle(fontSize: 16),
            ),
            Switch(
              value: true,
              activeColor: Color(0xFF667eea),
              onChanged: (value) {},
            ),
          ],
        ),
      ),
    );
  }
  
  Widget _buildBidCard(Bid bid, int index) {
    final isTopBid = index == 0;
    
    return Container(
      margin: EdgeInsets.only(bottom: 16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: isTopBid
            ? Border.all(color: Color(0xFF667eea), width: 2)
            : null,
        boxShadow: [
          BoxShadow(
            color: isTopBid
                ? Color(0xFF667eea).withOpacity(0.3)
                : Colors.black.withOpacity(0.05),
            blurRadius: isTopBid ? 15 : 10,
            offset: Offset(0, 5),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => _acceptBid(bid),
          child: Padding(
            padding: EdgeInsets.all(16),
            child: Row(
              children: [
                // Driver avatar with pulse animation
                AnimatedBuilder(
                  animation: isTopBid ? _pulseController : kAlwaysCompleteAnimation,
                  builder: (context, child) {
                    return Container(
                      width: 60,
                      height: 60,
                      decoration: BoxDecoration(
                        shape: BoxShape.circle,
                        boxShadow: isTopBid
                            ? [
                                BoxShadow(
                                  color: Color(0xFF667eea).withOpacity(0.5 * _pulseController.value),
                                  blurRadius: 20,
                                  spreadRadius: 5,
                                ),
                              ]
                            : [],
                      ),
                      child: CircleAvatar(
                        backgroundImage: NetworkImage(bid.driverPhotoUrl),
                      ),
                    );
                  },
                ),
                SizedBox(width: 16),
                
                // Driver details
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Text(
                            bid.driverName,
                            style: TextStyle(
                              fontSize: 18,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          if (isTopBid) ...[
                            SizedBox(width: 8),
                            Container(
                              padding: EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                              decoration: BoxDecoration(
                                color: Color(0xFF667eea),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: Text(
                                'BEST',
                                style: TextStyle(
                                  color: Colors.white,
                                  fontSize: 12,
                                  fontWeight: FontWeight.bold,
                                ),
                              ),
                            ),
                          ],
                        ],
                      ),
                      SizedBox(height: 4),
                      Row(
                        children: [
                          Icon(Icons.star, color: Color(0xFFFF9800), size: 16),
                          SizedBox(width: 4),
                          Text('${bid.driverRating}'),
                          SizedBox(width: 16),
                          Icon(Icons.local_taxi, size: 16),
                          SizedBox(width: 4),
                          Text(bid.vehicleModel, style: TextStyle(fontSize: 12)),
                        ],
                      ),
                      SizedBox(height: 4),
                      Text(
                        '${bid.estimatedPickupTime} min away',
                        style: TextStyle(color: Colors.grey[600], fontSize: 12),
                      ),
                    ],
                  ),
                ),
                
                // Bid amount (prominent)
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      '₹${bid.bidAmount}',
                      style: TextStyle(
                        fontSize: 24,
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF667eea),
                      ),
                    ),
                    if (index == 0)
                      Text(
                        'Lowest',
                        style: TextStyle(
                          fontSize: 12,
                          color: Color(0xFF4CAF50),
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
  
  void _acceptBid(Bid bid) {
    // Send to backend
    // Show confirmation animation
  }
}
```

---

## 📈 PERFORMANCE TARGETS

| Metric | Target | Actual (to achieve) |
|--------|--------|---------------------|
| **Bid submission → ranking** | < 100ms | |
| **WebSocket latency** | < 50ms | |
| **Animation frame rate** | 120fps | |
| **UI responsiveness** | < 16ms | |
| **Database query time** | < 10ms | |
| **Bid notification delivery** | < 200ms | |
| **Auto-select execution** | < 500ms | |

---

## 🔒 SECURITY & FRAUD PREVENTION

### Anti-Gaming Mechanisms

1. **Driver Collusion Detection**
   - ML model detects coordinated bidding patterns
   - Flag drivers who always bid together
   - Automatic suspension if confidence > 80%

2. **Fake Bid Prevention**
   - Require active ride history (min 10 rides)
   - Wallet verification before bidding
   - Rate limit: Max 20 bids/hour per driver

3. **Price Manipulation Protection**
   - Anomaly detection for bid amounts
   - Alert if bid > 2x estimated fare
   - Block bids outside state-specific ranges

4. **Customer Gaming Prevention**
   - Limit ride request cancellations (max 3/day)
   - Penalty for repeated cancel-after-matching
   - Require minimum wallet balance

---

## 📊 ANALYTICS & ML FEATURES

### Real-Time ML Models

1. **Demand Prediction** (Prophet + LSTM)
   - Predict ride demand 15/30/60 minutes ahead
   - Factor: Time, weather, events, holidays
   - Accuracy target: 85%+

2. **Dynamic Pricing Suggestion**
   - Suggest optimal base fare
   - Balance supply-demand
   - Comply with surge cap (1.5x)

3. **Driver Earnings Optimization**
   - Suggest high-demand zones
   - Optimal bid amount recommendation
   - Maximize earnings within compliance

4. **Customer Churn Prediction**
   - Predict likelihood of churn
   - Trigger retention campaigns
   - Offer targeted promotions

---

## 🚗 GOLD PREMIUM MEMBERSHIP & VEHICLE DELEGATION

### Gold Premium Membership System

**Purpose:** Enable multi-vehicle owners to delegate vehicles to drivers with streamlined approval and compliance.

**Eligibility:**
- Minimum 2 vehicles owned
- All vehicles must have valid DigiLocker-verified fitness certificates
- Owner KYC verified

**Pricing Structure:**
- **Initial Membership:** ₹250 per vehicle for 6 months
- **Expedited Approval:** ₹2,500 per vehicle (same-day approval)
- **Standard Approval:** 15-day automatic approval (no expedite fee)
- **Renewal:** ₹25 per vehicle for 6 months
- **Commission:** 0% by default on net daily earnings (configurable per owner)

**Application Workflow:**
```
1. Owner applies with vehicle list
2. System validates:
   - Minimum 2 vehicles
   - All vehicles have DigiLocker-verified fitness certificates
   - RC verification
   - Insurance validation
3. Payment processing:
   - Base: ₹250 × vehicle_count
   - If expedited: + ₹2,500 × vehicle_count
4. If NOT expedited:
   - Status: PENDING_APPROVAL
   - Auto-approve after 15 days if no issues
5. If expedited:
   - Status: PENDING_APPROVAL
   - Admin review within 24 hours
6. On approval:
   - Status: ACTIVE
   - Valid for 6 months
   - Can delegate vehicles to drivers
```

**CRITICAL FITNESS VALIDATION:**
- **NO vehicle approved without valid fitness certificate**
- Even ₹2,500 expedite fee does NOT bypass fitness validation
- DigiLocker verification mandatory (manual uploads rejected)
- Expired fitness certificates: Application REJECTED
- Fitness certificate must be valid for duration of membership

**Database Schema:**
```sql
CREATE TABLE gold_premium_memberships (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id),
    status VARCHAR(30) NOT NULL,
    -- PENDING_PAYMENT, PENDING_APPROVAL, ACTIVE, EXPIRED, REJECTED
    
    -- Payment
    total_vehicles_registered INT NOT NULL,
    base_amount_paid DECIMAL(10,2),
    expedite_amount_paid DECIMAL(10,2),
    total_amount_paid DECIMAL(10,2),
    is_expedited BOOLEAN DEFAULT false,
    
    -- Dates
    application_submitted_at TIMESTAMP NOT NULL,
    payment_completed_at TIMESTAMP,
    approved_at TIMESTAMP,
    valid_until TIMESTAMP,
    auto_approve_date TIMESTAMP,
    
    -- Privileges
    daily_commission_on_owner_earnings DECIMAL(5,4) DEFAULT 0,
    can_delegate_vehicles BOOLEAN DEFAULT true,
    max_simultaneous_delegations INT DEFAULT 999,
    
    -- Renewal
    renewal_count INT DEFAULT 0,
    last_renewed_at TIMESTAMP,
    
    -- Admin
    approved_by_admin_id UUID,
    requires_admin_approval BOOLEAN DEFAULT false,
    admin_notes TEXT,
    
    metadata JSONB DEFAULT '{}'::jsonb,
    
    INDEX idx_owner (owner_id),
    INDEX idx_status (status),
    INDEX idx_expiry (valid_until) WHERE status = 'ACTIVE'
);

CREATE TABLE vehicle_types (
    id UUID PRIMARY KEY,
    type_name VARCHAR(100) NOT NULL UNIQUE,
    category VARCHAR(50) NOT NULL, -- TWO_WHEELER, THREE_WHEELER, FOUR_WHEELER, COMMERCIAL
    display_name VARCHAR(100),
    description TEXT,
    rollout_phase INT NOT NULL, -- 1-5
    seating_capacity_range INT[2], -- [min, max]
    luggage_capacity_range INT[2],
    base_fare_multiplier DECIMAL(3,2) DEFAULT 1.0,
    is_active BOOLEAN DEFAULT false,
    activation_date DATE,
    metadata JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE vehicles (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id),
    vehicle_type_id UUID REFERENCES vehicle_types(id),
    
    -- Registration
    registration_number VARCHAR(20) NOT NULL UNIQUE,
    manufacturer VARCHAR(100),
    model VARCHAR(100),
    year INT,
    color VARCHAR(50),
    
    -- Verification
    status VARCHAR(30) NOT NULL,
    -- PENDING_VERIFICATION, ACTIVE, SUSPENDED, REJECTED
    rc_verified BOOLEAN DEFAULT false,
    insurance_verified BOOLEAN DEFAULT false,
    fitness_verified BOOLEAN DEFAULT false,
    puc_verified BOOLEAN DEFAULT false,
    
    -- DigiLocker Documents (JSONB)
    metadata JSONB DEFAULT '{}'::jsonb,
    -- Contains: documents.rc_book, documents.fitness_certificate, documents.insurance
    
    -- Ownership
    is_delegated BOOLEAN DEFAULT false,
    current_delegation_id UUID,
    
    created_at TIMESTAMP DEFAULT NOW(),
    verified_at TIMESTAMP,
    
    INDEX idx_owner (owner_id),
    INDEX idx_registration (registration_number),
    INDEX idx_status (status)
);
```

### Power of Attorney (POA) Vehicle Delegation

**Purpose:** Allow Gold Premium members to delegate vehicles to drivers with bilateral confirmation and full audit trail.

**Key Features:**
- **Bilateral Confirmation:** Both owner and driver must agree
- **Time-Bounded:** Specific start/end dates
- **7-Year Audit Trail:** Immutable log of all events
- **Liability Terms:** Clearly defined responsibility
- **Booking Conflict Prevention:** Cannot delegate if owner has active bookings in time window

**Delegation Workflow:**
```
1. Owner proposes delegation:
   - Selects vehicle (must be Gold Premium enabled)
   - Selects driver
   - Sets delegation time window
   - Signs digital liability terms
   
2. System validation:
   - Owner has active Gold Premium membership
   - Vehicle verified and not currently delegated
   - No booking conflicts in time window
   - Driver eligible (KYC verified, active)
   
3. Driver notification:
   - Push notification to Navigate app
   - 48-hour acceptance window
   
4. Driver response:
   - ACCEPT: Reviews terms, signs digitally
   - REJECT: Delegation cancelled, owner notified
   
5. On acceptance:
   - Status: ACTIVE
   - Driver can accept rides with delegated vehicle
   - Commission split: Owner may get % (default 0%)
   
6. During delegation:
   - Driver responsible for vehicle
   - Insurance coverage verified
   - Earnings tracked separately
   
7. Completion:
   - Auto-complete at end date
   - Final settlement
   - Audit log sealed (7-year retention)
```

**Database Schema:**
```sql
CREATE TABLE power_of_attorney_delegations (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id),
    driver_id UUID NOT NULL REFERENCES users(id),
    vehicle_id UUID NOT NULL REFERENCES vehicles(id),
    membership_id UUID REFERENCES gold_premium_memberships(id),
    
    -- Time Window
    delegation_start TIMESTAMP NOT NULL,
    delegation_end TIMESTAMP NOT NULL,
    
    -- Status
    status VARCHAR(30) NOT NULL,
    -- PROPOSED, ACTIVE, COMPLETED, CANCELLED, REJECTED, EXPIRED
    
    -- Bilateral Confirmation
    owner_digital_signature TEXT,
    owner_consent_timestamp TIMESTAMP,
    owner_ip_address INET,
    owner_device_fingerprint TEXT,
    
    driver_acceptance_status VARCHAR(20),
    -- PENDING, ACCEPTED, REJECTED
    driver_digital_signature TEXT,
    driver_consent_timestamp TIMESTAMP,
    driver_ip_address INET,
    driver_device_fingerprint TEXT,
    
    -- Liability Terms
    liability_terms_version VARCHAR(10),
    liability_accepted_by_owner BOOLEAN DEFAULT false,
    liability_accepted_by_driver BOOLEAN DEFAULT false,
    
    -- Financial
    owner_commission_rate DECIMAL(5,4) DEFAULT 0,
    total_rides_completed INT DEFAULT 0,
    total_earnings DECIMAL(10,2) DEFAULT 0,
    owner_earnings DECIMAL(10,2) DEFAULT 0,
    driver_earnings DECIMAL(10,2) DEFAULT 0,
    
    -- Validation
    has_booking_conflicts BOOLEAN DEFAULT false,
    requires_admin_approval BOOLEAN DEFAULT false,
    admin_approved_by UUID,
    admin_notes TEXT,
    
    -- Timestamps
    proposed_at TIMESTAMP NOT NULL,
    proposal_expires_at TIMESTAMP, -- 48 hours
    activated_at TIMESTAMP,
    completed_at TIMESTAMP,
    cancelled_at TIMESTAMP,
    cancelled_by_id UUID,
    cancellation_reason TEXT,
    cancellation_penalty DECIMAL(10,2),
    
    metadata JSONB DEFAULT '{}'::jsonb,
    
    INDEX idx_owner (owner_id),
    INDEX idx_driver (driver_id),
    INDEX idx_vehicle (vehicle_id),
    INDEX idx_status (status),
    INDEX idx_time_window (delegation_start, delegation_end)
);

CREATE TABLE poa_audit_log (
    id BIGSERIAL PRIMARY KEY,
    poa_id UUID NOT NULL REFERENCES power_of_attorney_delegations(id),
    
    -- Event
    event_type VARCHAR(50) NOT NULL,
    -- PROPOSED, DRIVER_ACCEPTED, DRIVER_REJECTED, ACTIVATED,
    -- COMPLETED, CANCELLED, MODIFIED
    
    -- Actor
    actor_id UUID NOT NULL,
    actor_type VARCHAR(20) NOT NULL, -- OWNER, DRIVER, ADMIN, SYSTEM
    
    -- Context
    ip_address INET,
    user_agent TEXT,
    device_fingerprint TEXT,
    geo_location GEOGRAPHY(POINT, 4326),
    
    -- Changes
    event_data JSONB DEFAULT '{}'::jsonb,
    
    -- Timestamp (immutable, 7-year retention)
    timestamp TIMESTAMP NOT NULL DEFAULT NOW(),
    retention_until DATE NOT NULL DEFAULT (CURRENT_DATE + INTERVAL '7 years'),
    
    INDEX idx_poa (poa_id, timestamp DESC),
    INDEX idx_retention (retention_until) WHERE retention_until > CURRENT_DATE
);
```

**7-Year Audit Trail:**
- Every action logged immutably
- Compliance with regulatory requirements
- Digital signatures preserved
- IP addresses and device fingerprints tracked
- Automatic purge after 7 years (compliance window)

### DigiLocker Integration

**Mandatory Fitness Validation:**
```python
async def validate_vehicle_for_gold_premium(vehicle_id: str) -> ValidationResult:
    """
    CRITICAL: Validates vehicle via DigiLocker
    - RC Book verification
    - Fitness Certificate verification (CANNOT be bypassed)
    - Insurance verification
    
    Returns ValidationResult with pass/fail for each document
    """
    # Fetch DigiLocker documents
    rc_result = await digilocker.validate_rc(vehicle_registration)
    fitness_result = await digilocker.validate_fitness(vehicle_registration)
    insurance_result = await digilocker.validate_insurance(vehicle_registration)
    
    # Check fitness expiry
    if fitness_result.expired:
        return ValidationResult(
            valid=False,
            error="Fitness certificate EXPIRED. Renew before applying."
        )
    
    if not fitness_result.digilocker_verified:
        return ValidationResult(
            valid=False,
            error="Fitness certificate must be verified via DigiLocker. Manual uploads not accepted."
        )
    
    # All must pass
    return ValidationResult(
        valid=rc_result.valid and fitness_result.valid and insurance_result.valid,
        rc=rc_result,
        fitness=fitness_result,
        insurance=insurance_result
    )
```

---

## 💳 WALLET & PAYMENT SYSTEM

### Wallet Architecture

**Purpose:** Escrow-based payment system for ride transactions with instant settlements.

**Features:**
- Pre-ride escrow blocking
- Instant post-ride settlement
- Refund management
- Transaction history (7 years retention)
- Lifetime financial statistics

**Wallet Flow:**
```
1. Customer loads wallet:
   - UPI/Card/Net Banking via Razorpay
   - Instant credit to wallet balance
   
2. Ride booking:
   - Estimated fare blocked from wallet (escrow)
   - Reduces available_balance
   
3. Ride completion:
   - Final fare calculated
   - If final > blocked: Deduct difference
   - If final < blocked: Refund difference
   - Commission deducted
   - GST calculated
   - Driver credited net earnings
   
4. Settlement:
   - Customer: Deducted from wallet
   - Driver: Credited to wallet
   - Platform: Commission + GST
```

**Database Schema:**
```sql
-- See Wallets and Wallet Transactions tables above (already defined)

CREATE TABLE offers (
    id UUID PRIMARY KEY,
    offer_code VARCHAR(50) NOT NULL UNIQUE,
    offer_type VARCHAR(30) NOT NULL,
    -- PERCENTAGE_DISCOUNT, FLAT_DISCOUNT, CASHBACK, FREE_RIDE
    
    -- Discount
    discount_percentage DECIMAL(5,2),
    discount_amount DECIMAL(10,2),
    max_discount DECIMAL(10,2),
    
    -- Eligibility
    min_ride_value DECIMAL(10,2),
    applicable_vehicle_types TEXT[],
    user_segment VARCHAR(50), -- NEW_USER, ALL, PREMIUM
    
    -- Usage Limits
    usage_limit_per_user INT DEFAULT 1,
    total_usage_limit INT,
    current_usage_count INT DEFAULT 0,
    
    -- Ride Requirements
    min_rides_required INT DEFAULT 0,
    ride_requirement_window_days INT DEFAULT 30,
    
    -- Cashback
    cashback_percentage DECIMAL(5,2),
    cashback_amount DECIMAL(10,2),
    cashback_credited_after_rides INT DEFAULT 1,
    
    -- Validity
    valid_from TIMESTAMP NOT NULL,
    valid_until TIMESTAMP NOT NULL,
    is_active BOOLEAN DEFAULT true,
    
    -- Metadata
    description TEXT,
    terms_and_conditions TEXT,
    created_by UUID REFERENCES users(id),
    
    created_at TIMESTAMP DEFAULT NOW(),
    
    INDEX idx_code (offer_code),
    INDEX idx_validity (valid_from, valid_until) WHERE is_active = true
);

CREATE TABLE user_offer_usage (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    offer_id UUID NOT NULL REFERENCES offers(id),
    
    -- Application
    applied_at TIMESTAMP NOT NULL,
    ride_id UUID REFERENCES rides(id),
    discount_amount DECIMAL(10,2),
    cashback_amount DECIMAL(10,2),
    
    -- Ride Progress
    rides_completed_count INT DEFAULT 0,
    rides_required INT NOT NULL,
    
    -- Cashback Status
    cashback_status VARCHAR(20),
    -- PENDING, CREDITED, CANCELLED
    cashback_credited_at TIMESTAMP,
    
    metadata JSONB DEFAULT '{}'::jsonb,
    
    UNIQUE (user_id, offer_id, ride_id),
    INDEX idx_user (user_id),
    INDEX idx_offer (offer_id)
);
```

---

## 🛡️ CUSTOMER SUPPORT PORTAL

### OTP-Authenticated Support Access

**Security Model:**
- **NO SMS OTP** (prevents SIM swap attacks)
- **Navigate App OTP only** (push notification to authenticated device)
- **Time-limited sessions** (30 minutes)
- **Minimal data exposure** (masked PII)

**Support Agent Permission Levels:**

**Level 1 (Low Privilege):**
- View: Basic profile, ride history (30 days), wallet balance
- Actions: Submit refund requests, add notes, escalate
- CANNOT: Approve anything, access sensitive data, override system

**Level 2 (Senior Support):**
- View: Extended history (90 days), detailed logs
- Actions: Initiate re-verification, urgent escalations
- CANNOT: Still no financial approvals

**Level 3 (Admin Support):**
- View: Full ride details, fraud flags, audit logs
- Actions: Approve refunds ≥₹400 and ≤₹1,000, suspend accounts
- CANNOT: Approve Gold Premium, refunds <₹400 or >₹1,000

**Level 4 (Founder/Owner):**
- Full access to everything
- Override capabilities (with audit trail)

**Support Session Flow:**
```
1. Customer contacts support
2. Agent enters customer ID/phone
3. System sends OTP to customer's Navigate app
4. Customer shares OTP with agent
5. Agent validates OTP (5-minute expiry)
6. Session created (30-minute expiry)
7. Agent accesses LIMITED customer data
8. All actions logged (immutable audit trail)
9. Session auto-expires or manually closed
```

**Data Masking:**
```
Credit Card: Shows only last 4 digits
Bank Account: Shows only last 4 digits
PAN: Shows only last 4 characters
Aadhaar: Completely hidden
DigiLocker Tokens: Hidden
Payment Gateway IDs: Masked
Driver Earnings Breakdown: Hidden (only net shown)
Platform Commission: Hidden
```

**Refund Workflow:**
```
1. Customer reports issue
2. Level 1 agent validates
3. Agent submits refund request with evidence
4. Request queued for approval:
   - <₹400: Auto-approved to wallet (system)
   - ≥₹400 and ≤₹1,000: Level 3 can approve
   - >₹1,000: Level 4 required
5. Admin reviews and approves/rejects
6. If approved: Refund to customer WALLET only
7. Customer notified via Navigate app
```

**Gold Premium Application Support:**
- Support can VIEW application status
- Support can explain process
- Support CANNOT push approval
- Support CANNOT override fitness validation
- Support CANNOT bypass 15-day wait or expedite without payment
- Support can submit investigation for genuine issues

---

## 📊 KEY COMPLIANCE & EDGE CASES

### Gold Premium Edge Cases (60+ documented)

See `VEHICLE_DELEGATION_EDGE_CASES.md` for full documentation.

**Critical Rules:**
1. Fitness validation CANNOT be bypassed (even with ₹2,500 expedite)
2. Minimum 2 vehicles required
3. Owner cannot delegate if active bookings in time window
4. Driver must explicitly accept (bilateral confirmation)
5. 7-year audit trail immutable
6. Support agents cannot approve memberships
7. Commission default 0%, configurable per owner
8. Membership valid 6 months, renewal required

---

## 🔄 UPDATED SYSTEM ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────┐
│          CUSTOMER & DRIVER APPS (Flutter)                    │
│     + Vehicle Delegation UI + Gold Premium Dashboard         │
└─────────────────────────────────────────────────────────────┘
                            ↕ WebSocket + REST
┌─────────────────────────────────────────────────────────────┐
│                   API GATEWAY (8000)                         │
│        + OTP Auth for Support Portal                         │
└─────────────────────────────────────────────────────────────┘
                            ↕
┌──────────┬──────────┬──────────┬──────────┬────────────────┐
│ BID      │ FLEET    │ WALLET   │ SUPPORT  │ COMPLIANCE     │
│ SERVICE  │ SERVICE  │ SERVICE  │ SERVICE  │ ENGINE         │
│ (8040)   │ (8050)   │ (8030)   │ (8055)   │ (8045)         │
│          │          │          │          │                │
│ - Auction│ - Gold   │ - Escrow │ - OTP    │ - DigiLocker   │
│ - ML     │   Premium│ - Offers │   Auth   │ - Fitness      │
│ - Ranking│ - POA    │ - Refunds│ - Sessions│ - Validation  │
└──────────┴──────────┴──────────┴──────────┴────────────────┘
                            ↕
┌─────────────────────────────────────────────────────────────┐
│     POSTGRESQL + REDIS + ELASTICSEARCH + S3                  │
│     + 7-Year Audit Logs + Immutable Event Store              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🚧 IMPLEMENTATION STATUS & GAPS

### ✅ FULLY IMPLEMENTED

**Core Services:**
- ✅ **Maps-backend/agents/treasurer** - Wallet engine, escrow, payout, midnight sweep
- ✅ **Database Models** - Complete ORM models for all tables (fleet-service/app/models/database.py)
- ✅ **Gold Membership Engine** - Application, payment, DigiLocker validation (fleet-service/app/core/gold_membership_engine.py)
- ✅ **POA Engine** - Delegation proposal, acceptance, audit trail (fleet-service/app/core/poa_engine.py)
- ✅ **DigiLocker Validator** - RC, Fitness, Insurance validation (fleet-service/app/core/digilocker_validator.py)
- ✅ **Customer Support API** - OTP auth, sessions, refund requests (support-service/app/api/customer_support.py)
- ✅ **Admin Panel Components** - Gold Premium Config, POA Management (admin-panel/src/components/fleet/)
- ✅ **Driver UI** - Profile, vehicle registration, rides/trips screens (driver-ui)
- ✅ **Customer UI** - Booking flow, live auction screen (customer-ui)
- ✅ **Navigate UI Package** - Shared Figma design system (navigate_ui)

**Documentation:**
- ✅ **Architecture Docs** - BID_SYSTEM_ARCHITECTURE.md, ARCHITECTURE.md
- ✅ **Edge Cases** - VEHICLE_DELEGATION_EDGE_CASES.md (60+ scenarios)
- ✅ **Vehicle Taxonomy** - VEHICLE_TYPES_47_COMPLETE.md
- ✅ **Support Permissions** - CUSTOMER_SUPPORT_PERMISSIONS.md

### ⚠️ PARTIALLY IMPLEMENTED

**Backend Services:**
- ⚠️ **fleet-service API endpoints** - Core logic exists, FastAPI routes need full integration
  - `app/api/gold_membership.py` - Routes defined, need testing
  - `app/api/power_of_attorney.py` - Routes defined, need testing
  - Missing: Service startup script, Dockerfile, docker-compose integration
  
- ⚠️ **wallet-service** - Engine exists, API partially implemented
  - ✅ Wallet engine (Maps-backend/agents/treasurer)
  - ⚠️ `wallet-service/app/api/wallet.py` - Endpoints defined, need integration with treasurer
  - ⚠️ `wallet-service/app/api/offers.py` - Promo/offer endpoints defined
  - Missing: Service orchestration, Redis integration, proper error handling

- ⚠️ **support-service** - API exists, frontend portal missing
  - ✅ Backend API (support-service/app/api/customer_support.py)
  - ❌ Frontend support portal UI (not started)
  - ❌ OTP push notification integration with Navigate app
  - ❌ Session management UI
  - Missing: Admin approval queue UI, refund workflow UI

**Frontend Integration:**
- ⚠️ **Admin Panel** - Components exist, routing/integration incomplete
  - ✅ GoldMembershipConfig.jsx, POAManagement.jsx components
  - ❌ Integration with fleet-service API (hardcoded endpoints)
  - ❌ Refund approval queue UI
  - ❌ Support agent permission management UI
  
- ⚠️ **Driver App - Gold Premium** - UI missing
  - ❌ Gold Premium application flow
  - ❌ Vehicle delegation acceptance UI
  - ❌ POA digital signature UI
  - ❌ Delegation time window selector

- ⚠️ **Driver App - Wallet** - Basic UI exists, advanced features missing
  - ✅ Wallet balance display
  - ❌ Detailed transaction history
  - ❌ Withdrawal flow
  - ❌ Earnings breakdown with commission/GST

### ❌ NOT IMPLEMENTED

**Critical Missing Services:**

1. **bid-service (negotiator-engine)** - PARTIALLY EXISTS
   - ⚠️ negotiator-engine service exists with basic structure
   - ❌ Auction engine with ML-based bid ranking
   - ❌ Real-time bid processing
   - ❌ WebSocket integration for live auctions
   - ❌ Compliance validation integration
   - ❌ Auto-winner selection logic
   - **Status:** Basic scaffolding exists, core auction logic missing

2. **compliance-service** - NOT STARTED
   - ❌ State-specific rule engine
   - ❌ Fare cap validation
   - ❌ Surge pricing limits
   - ❌ Vehicle permit verification
   - ❌ Dynamic rule loading
   - **Status:** No implementation, critical for production

3. **notifications-service** - PARTIALLY EXISTS
   - ⚠️ communications-service exists with email/SMS
   - ❌ Push notification to Navigate app for OTP
   - ❌ Delegation acceptance notifications
   - ❌ Refund notification system
   - ❌ Gold Premium status updates
   - **Status:** Basic comms exist, push notifications missing

4. **Admin Approval Workflows** - NOT IMPLEMENTED
   - ❌ Gold Premium manual approval UI
   - ❌ Refund approval queue (₹400-₹1,000 Level 3, >₹1,000 Level 4)
   - ❌ POA cancellation approval
   - ❌ Admin action audit log viewer
   - **Status:** Backend APIs exist, frontend completely missing

5. **DigiLocker Integration** - LOGIC EXISTS, INTEGRATION MISSING
   - ✅ DigiLockerValidator class implemented
   - ❌ Actual DigiLocker API credentials configuration
   - ❌ OAuth flow for user consent
   - ❌ Document fetch automation
   - ❌ Real-time fitness certificate expiry monitoring
   - **Status:** Validator logic ready, API integration not configured

6. **Payment Gateway Integration** - PARTIALLY CONFIGURED
   - ✅ Razorpay basic integration in treasurer
   - ❌ PayU fallback integration
   - ❌ UPI mandate for Gold Premium
   - ❌ Automatic refund processing
   - ❌ Failed payment retry logic
   - **Status:** Single gateway working, redundancy missing

7. **Auto-Approval Scheduler** - NOT IMPLEMENTED
   - ❌ 15-day auto-approval cron job for Gold Premium
   - ❌ Background worker for scheduled approvals
   - ❌ Notification trigger on auto-approval
   - **Status:** Manual approval only, automation missing

8. **Audit Log Retention System** - NOT IMPLEMENTED
   - ❌ 7-year retention enforcement
   - ❌ Immutable log storage (append-only)
   - ❌ Compliance report generation
   - ❌ Audit log viewer for Admin Level 4
   - **Status:** Logs written, retention/immutability not enforced

9. **Support Portal Frontend** - NOT STARTED
   - ❌ OTP authentication UI
   - ❌ Customer account view with masked data
   - ❌ Refund request submission form
   - ❌ Session management
   - ❌ Agent dashboard
   - **Status:** Backend API ready, entire frontend missing

10. **ML Bid Ranking Model** - NOT IMPLEMENTED
    - ❌ Training data collection
    - ❌ Model training pipeline
    - ❌ Feature engineering (10+ parameters)
    - ❌ Model serving infrastructure
    - ❌ A/B testing framework
    - **Status:** Mentioned in architecture, not started

### 🔧 CONFIGURATION GAPS

**Environment Variables Missing:**
```bash
# DigiLocker (CRITICAL for Gold Premium)
DIGILOCKER_API_URL=https://api.digilocker.gov.in
DIGILOCKER_API_KEY=<not_configured>
DIGILOCKER_CLIENT_ID=<not_configured>
DIGILOCKER_CLIENT_SECRET=<not_configured>

# Push Notifications (CRITICAL for Support OTP)
FIREBASE_PROJECT_ID=<not_configured>
FIREBASE_PRIVATE_KEY=<not_configured>
FCM_SERVER_KEY=<not_configured>

# Payment Gateway Redundancy
PAYU_MERCHANT_KEY=<not_configured>
PAYU_MERCHANT_SALT=<not_configured>

# Service URLs (need configuration)
FLEET_SERVICE_URL=http://localhost:8050
WALLET_SERVICE_URL=http://localhost:8030
SUPPORT_SERVICE_URL=http://localhost:8055
COMPLIANCE_SERVICE_URL=http://localhost:8045  # Service doesn't exist yet
```

**Database Migrations Needed:**
- ❌ Gold Premium membership tables (schema defined, not migrated)
- ❌ POA delegation tables
- ❌ Vehicle types table (47 types)
- ❌ Support session tables
- ❌ Refund request tables
- ❌ Audit log tables with 7-year retention

**Redis Keys Not Configured:**
- ❌ `support:session:{session_id}` - Support agent sessions
- ❌ `support:otp:{customer_id}` - OTP for support authentication
- ❌ `gold:application:{membership_id}` - Application status cache
- ❌ `poa:delegation:{delegation_id}` - Active delegation cache
- ❌ `refund:pending:{request_id}` - Pending refund requests

### 📋 TESTING GAPS

**Unit Tests:**
- ❌ Gold Membership Engine tests
- ❌ POA Engine tests
- ❌ DigiLocker Validator tests
- ❌ Customer Support API tests
- ❌ Wallet Engine refund workflow tests

**Integration Tests:**
- ❌ End-to-end Gold Premium application flow
- ❌ Vehicle delegation bilateral confirmation
- ❌ Support portal OTP authentication
- ❌ Refund approval workflow (₹400/₹1,000 thresholds)
- ❌ DigiLocker fitness validation

**Load Tests:**
- ❌ Concurrent Gold Premium applications
- ❌ Support portal session load
- ❌ Wallet transaction throughput
- ❌ Bid service auction load

### 🎯 PRIORITY IMPLEMENTATION ROADMAP

**Phase 1 - Critical (Week 1-2):**
1. Configure DigiLocker API integration (BLOCKER for Gold Premium)
2. Implement push notifications for Support OTP (BLOCKER for support portal)
3. Create database migrations for all new tables
4. Build Support Portal frontend (OTP auth + customer view)
5. Implement refund approval queue UI (Admin Panel)

**Phase 2 - High Priority (Week 3-4):**
1. Complete bid-service auction engine with ML ranking
2. Build compliance-service for state-specific rules
3. Implement 15-day auto-approval scheduler
4. Add Driver UI for Gold Premium application flow
5. Implement vehicle delegation acceptance UI

**Phase 3 - Medium Priority (Week 5-6):**
1. Add payment gateway redundancy (PayU)
2. Build audit log viewer for Admin Level 4
3. Implement 7-year retention enforcement
4. Add detailed wallet transaction history UI
5. Create ML model training pipeline for bid ranking

**Phase 4 - Polish (Week 7-8):**
1. End-to-end testing of all workflows
2. Load testing and performance optimization
3. Security audit of support portal
4. Documentation updates
5. Deployment automation

### 🚨 BLOCKERS FOR PRODUCTION

**CRITICAL BLOCKERS:**
1. ❌ DigiLocker API not configured (Gold Premium CANNOT launch)
2. ❌ Push notifications not working (Support portal CANNOT authenticate)
3. ❌ Refund approval UI missing (Admins cannot approve refunds)
4. ❌ Database migrations not run (Tables don't exist)
5. ❌ Compliance service missing (Regulatory violation risk)

**HIGH-RISK GAPS:**
1. ⚠️ No audit log immutability (Compliance risk)
2. ⚠️ Single payment gateway (Payment failure risk)
3. ⚠️ No auto-approval scheduler (Manual workload)
4. ⚠️ Support portal frontend missing (No customer support)
5. ⚠️ Bid service incomplete (Core business logic missing)

**MEDIUM-RISK GAPS:**
1. ⚠️ ML bid ranking not implemented (Suboptimal matching)
2. ⚠️ No load testing done (Scalability unknown)
3. ⚠️ Limited unit test coverage (Quality risk)
4. ⚠️ Driver delegation UI missing (Feature incomplete)
5. ⚠️ No monitoring/alerting for Gold Premium workflows

---

This architecture document will be continuously updated as implementation progresses. Next: Resolve critical blockers (DigiLocker, push notifications, database migrations) before launching Gold Premium.
