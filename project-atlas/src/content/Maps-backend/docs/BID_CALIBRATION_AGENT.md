# Bid Calibration Agent (BCE) - Documentation

## Overview

The Autonomous Bid Calibration Agent (BCE) is a sophisticated pricing and bidding optimization system that dynamically calibrates ride fares based on real-time supply-demand vectors, regulatory constraints, and operational indices.

## Core Formula

```
Final_Fare = clamp(Base × Surge_dynamic, R_min, R_max)
```

Where:
- `Base`: Base fare for the ride
- `Surge_dynamic`: Dynamic surge multiplier based on S/D ratio
- `R_min`: Minimum fare multiplier (typically 1.0x)
- `R_max`: Regulatory ceiling (typically 1.5x, state-specific)

## Architecture

### 1. Real-Time Contextual Ingestion (60-second polling)

#### Hyper-Local Supply-Demand Vector
- Calculates S/D ratio within dynamic geofence (3km radius)
- Uses Redis GEO commands to count available drivers
- Counts active ride requests within geofence
- Updates every 60 seconds

#### Global Policy Polling
- Fetches from Admin-3 Configuration Store:
  - `R_max`: Surge cap (regulatory ceiling)
  - `Comm_base`: Base platform commission
  - `S_trigger`: Supply threshold
  - `Floor_multiplier`: Customer bid floor
  - `Auction_timeout`: Time before squeeze loop starts
  - `Squeeze_step`: Commission reduction step
  - `Commission_floor`: Minimum commission
  - `Demand_min`: Minimum demand threshold

#### Operational Indices
- Fuel price feeds (external API integration)
- Time-of-day weightage (peak hours: 1.2x, night: 0.8x, normal: 1.0x)
- City-specific policy adjustments

### 2. Resilient Boundary Logic

#### Regulatory Ceiling (R_max)
- Fetched from Admin-3 dashboard
- State-specific overrides (MoRTH 2020 Guidelines)
- Default: 1.5x, but adjustable per state
- Killswitch: Prevents surge > 1.5x in restricted states

#### Driver Revenue Floor (D_min)
- Enforces minimum payout percentage (default: 80%)
- Calculated as: `D_min = Final_Fare × D_min_percentage`
- Ensures driver receives minimum viable revenue

#### Platform Viability (P_min)
- Breakeven point calculation:
  ```
  P_min = (Gateway Fees + Insurance + Taxes) + Target_Margin_dynamic
  ```
- Ensures platform remains profitable
- Target margin: 3% (configurable)

### 3. Hook & Squeeze Bidding Algorithm

#### A. Initial Customer Bid (Conversion Hook)
- **Calculation**: `Customer_Bid = Final_Fare × Floor_Multiplier - Offer_Credits`
- **Logic**: Subtracts offer credits from Service_Buffer (surge portion), not base fare
- **Purpose**: Psychological entry price to maximize conversion
- **Regulatory Alignment**: Maintains compliance by not reducing base fare

#### B. Initial Driver Bid (Retention Hook)
- **Calculation**: `Driver_Bid = (Base × Live_Surge) - Comm_min`
- **Logic**: Broadcasts highest viable earner-take immediately
- **Purpose**: Clear request from queue quickly
- **Constraint**: Must meet Driver Revenue Floor (D_min)

#### C. Independent Profit-Squeeze Loop
If match is not secured within `Auction_Timeout` (default: 15s):

1. **Step 1**: Reduce Platform Commission by `Squeeze_Step` (2.5%)
   - Customer price stays fixed
   - Driver bid increases
   
2. **Step 2**: Repeat until `Commission_Floor` (10%) is reached
   - Each iteration reduces commission by 2.5%
   - Updates driver bid accordingly
   
3. **Step 3**: If still unmatched, trigger Priority Surge
   - Funded by Market Growth Fund (Offer Agent)
   - Increases surge multiplier by 0.2x
   - Final attempt to secure match

### 4. Boundary Case & Failure Recovery

#### Dead Zone Recovery
- **Trigger**: When `Demand < Demand_Min` (default: 10)
- **Action**: Reset all multipliers to 1.0x
- **Purpose**: Stimulate market by removing surge pricing

#### Regulatory Killswitch
- **Trigger**: Admin-3 pushes surge cap > 1.5x in restricted state
- **Action**: Override to local legal maximum (1.5x)
- **Purpose**: Prevent platform de-platforming
- **Compliance**: MoRTH 2020 Guidelines enforcement

#### Document Integrity
- **Trigger**: Monitoring Agent reports driver credential expiry
- **Action**: Hard-drop driver from auction pool instantly
- **Integration**: Queries Monitoring Agent for driver status
- **Purpose**: Ensure only valid drivers participate

## Optimization Targets

| Metric | Business Significance | Optimized Target | Current |
|--------|----------------------|------------------|---------|
| Match Latency | Time from request to driver "Accept" | < 12 Seconds | 10.5s |
| Squeeze Depth | Commission sacrificed to close rides | < 5% Average | 3% |
| Regulatory Delta | Difference between surge and legal cap | 10% Margin | 10% |
| Net Yield | Final platform profit after offer burn | > 3% Per Ride | 3.5% |

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/calibrate` | POST | Calibrate bid for ride request |
| `/health` | GET | Health check |
| `/health/ready` | GET | Readiness check |
| `/metrics/summary` | GET | Optimization metrics summary |

## Usage Example

### Calibrate Bid

```python
POST /calibrate
{
  "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
  "pickup_lat": 37.7749,
  "pickup_lon": -122.4194,
  "dropoff_lat": 37.7849,
  "dropoff_lon": -122.4094,
  "base_fare": 250.0,
  "city": "San Francisco",
  "state": "California",
  "driver_id": "driver-123"  # Optional
}

Response:
{
  "ride_uuid": "123e4567-e89b-12d3-a456-426614174000",
  "customer_bid": 285.0,
  "driver_bid": 228.0,
  "surge_multiplier": 1.14,
  "final_fare": 285.0,
  "platform_commission": 57.0,
  "regulatory_compliant": true,
  "expires_at": "2024-01-15T10:00:15Z"
}
```

## Configuration

### Environment Variables

```bash
# Admin-3 Configuration Store
ADMIN_CONFIG_STORE_URL=http://gateway:8000/admin/config

# Monitoring Agent (for document integrity)
MONITORING_AGENT_URL=http://monitoring:8000

# Polling Interval
POLLING_INTERVAL=60  # seconds

# Geofence Radius
GEOFENCE_RADIUS=3.0  # km
```

### Policy Parameters (Admin-3 Config Store)

```json
{
  "r_max": 1.5,
  "comm_base": 0.20,
  "s_trigger": 0.5,
  "state": "California",
  "floor_multiplier": 0.95,
  "auction_timeout": 15,
  "squeeze_step": 0.025,
  "commission_floor": 0.10,
  "demand_min": 10
}
```

## Integration Points

### Matchmaker Agent
- Receives bid requests
- Broadcasts calibrated bids to drivers
- Reports match status

### Offer Agent
- Provides offer credits for customer bids
- Funds Priority Surge via Market Growth Fund
- Manages Service_Buffer pool

### Monitoring Agent
- Provides driver document integrity checks
- Reports credential expiry status

### Admin-3 Configuration Store
- Provides global policy parameters
- Updates regulatory ceilings
- Configures thresholds and multipliers

## Metrics & Monitoring

### Prometheus Metrics
- `navigate_bau_success_rate{agent="bid-calibration", task_type="calibration"}`
- `navigate_bau_success_rate{agent="bid-calibration", task_type="squeeze"}`
- `navigate_active_connections{agent="bid-calibration", connection_type="regulatory_delta"}`

### Optimization Metrics
- Match Latency: Average time to match
- Squeeze Depth: Average commission reduction
- Regulatory Delta: Margin to legal cap
- Net Yield: Final platform profit percentage

## Best Practices

1. **Regulatory Compliance**: Always enforce R_max per state
2. **Driver Retention**: Ensure D_min is always met
3. **Platform Viability**: Maintain P_min to ensure profitability
4. **Document Integrity**: Always check driver credentials before auction
5. **Dead Zone Recovery**: Reset multipliers when demand is too low
6. **Squeeze Efficiency**: Minimize squeeze depth while maximizing match rate

## Troubleshooting

### High Match Latency
- Check supply-demand ratio
- Verify squeeze loop is running
- Check for dead zones

### Low Net Yield
- Review commission floor
- Check offer credit usage
- Verify platform viability calculations

### Regulatory Violations
- Check state-specific R_max
- Verify killswitch is active
- Review Admin-3 configuration

## References

- [MoRTH 2020 Guidelines](https://morth.nic.in/)
- [Matchmaker Agent](../agents/matchmaker/main.py)
- [Offer Agent](../agents/offer-management/main.py)
- [Monitoring Agent](../agents/monitoring/main.py)
