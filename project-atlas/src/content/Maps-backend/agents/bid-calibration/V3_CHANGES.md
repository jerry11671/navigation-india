# Bid Calibration Agent V3 - Changes Summary

## Overview

Updated the Bid Calibration Agent to V3 with refined "Hook & Squeeze" protocol, stateless reset, and enhanced edge case handling.

## Key Changes

### 1. Dynamic Commission Decay (Refined Squeeze Protocol)

#### Previous (V2)
- Reduced commission by 2.5% every 2 seconds in a loop
- Continued until Commission_Floor reached
- Could reduce commission too low, affecting business continuity

#### V3 (Current)
- **Single Reduction**: Reduces commission by Δ_admin (0.5% default, Admin-configurable) ONCE
- **Stateless Reset**: Commission resets to Comm_base after search expires/cancelled
- **Floor Guard**: Stops at Comm_floor to protect Platform Viability (P_min)
- **Squeeze Limit**: Maximum total reduction cap (default 10%, Admin-configurable)

**Formula:**
```
Comm_next = max(Comm_current - Δ_admin, Comm_floor)
```

### 2. Flash-Sync Reset (Gaming Prevention)

**Problem**: Users could cancel and re-request immediately to "game" the squeeze and get lower prices.

**Solution**: 
- Detects User_ID and tracks request timing
- If user re-requests within 30 seconds of cancellation, resets commission to Comm_base (peak rate)
- Prevents systematic margin erosion

### 3. Regulatory Killswitch (Override)

**Problem**: Admin-3 could accidentally set illegal surge caps (e.g., 2.0x in a 1.5x capped state).

**Solution**:
- Cross-references Admin-3 R_max against Hardcoded State Legal Registry
- Auto-corrects to legal maximum if admin sets illegal value
- Prevents platform de-platforming

**Hardcoded State Legal Registry:**
```python
{
    "Maharashtra": 1.5,
    "Delhi": 1.5,
    "Karnataka": 1.5,
    # ... (MoRTH 2020 Guidelines)
}
```

### 4. Supply Vacuum Handling

**Problem**: When S=0 (no drivers), squeeze loop would continue unnecessarily.

**Solution**:
- Detects Supply Vacuum (S=0) before squeeze loop
- Suspends squeeze loop entirely
- Triggers "Driver Attraction Broadcast" to neighboring zones

### 5. Credential Blacklist (Atomic Eviction)

**Problem**: Drivers with expired credentials could still participate in auctions.

**Solution**:
- Queries Monitoring Agent for driver status
- If flagged (expiry/safety), performs Atomic Eviction
- Removes driver from calculation mid-stream without crashing auction
- Maintains blacklist for fast lookup

### 6. Driver Max-Hook (Initial Bid)

**Updated**: Initial driver bid now uses Comm_base (not Comm_min) to maximize instant liquidity.

**Formula:**
```
Driver_Bid = (Base × Live_Surge) - Comm_base
```

This broadcasts the highest legally allowed payout immediately to clear request from queue.

## Admin-3 Configurable Variables

All variables are now exposed in Admin-3 Dashboard for real-time tuning:

| Variable | Default Value | Admin-3 Control | Impact |
|----------|---------------|-----------------|--------|
| Δ_admin (Squeeze Step) | 0.5% | Full (Slider) | Controls how fast you sacrifice profit to close a ride |
| T_timeout (Auction Duration) | 15s | Full (Numeric) | Sets the "patience" of the auction before squeezing |
| Surge Cap | 1.5x | Restricted by Law | Maximum legal price multiplier (validated against State Legal Registry) |
| Squeeze Limit | 10% | Full (Numeric) | The "Line in the Sand" where you stop reducing fees |

## Business Continuity Protection

### Commission Protection
- **Single Reduction**: Only 0.5% reduction per search (not iterative)
- **Squeeze Limit**: Maximum 10% total reduction cap
- **Floor Guard**: Never goes below Comm_floor (P_min protection)
- **Stateless Reset**: Commission resets to Comm_base on next request

### Margin Protection
- **Flash-Sync Reset**: Prevents gaming that erodes margins
- **Regulatory Killswitch**: Prevents illegal pricing that could de-platform
- **Supply Vacuum**: Suspends squeeze when no drivers available

## Code Changes

### Updated Functions

1. **`profit_squeeze_loop()`**: 
   - Single reduction by Δ_admin
   - Stateless reset logic
   - Supply vacuum detection
   - Floor guard enforcement

2. **`calculate_regulatory_ceiling()`**:
   - Cross-references with Hardcoded State Legal Registry
   - Regulatory killswitch enforcement

3. **`check_driver_document_integrity()`**:
   - Atomic eviction implementation
   - Blacklist maintenance

4. **`calculate_driver_bid()`**:
   - Uses Comm_base for Driver Max-Hook
   - Maximizes instant liquidity

5. **`calibrate_bid()`**:
   - Flash-Sync Reset detection
   - User session tracking

### New Functions

1. **`trigger_driver_attraction_broadcast()`**: Handles Supply Vacuum

### Updated Models

1. **`GlobalPolicy`**: Added `squeeze_limit` field
2. **`BidRequest`**: Added `user_id` field for Flash-Sync Reset
3. **`BCEState`**: Added:
   - `user_sessions`: Track user request patterns
   - `state_legal_registry`: Hardcoded legal ceilings
   - `blacklisted_drivers`: Credential blacklist

## Migration Notes

### Breaking Changes
- None (backward compatible)

### Configuration Updates
- Admin-3 must configure `squeeze_limit` (default: 10%)
- Admin-3 can adjust `squeeze_step` (default: 0.5%)

### Behavior Changes
- Commission reduction is now single-shot (not iterative)
- Commission resets to Comm_base after search expires
- Flash-Sync Reset prevents gaming
- Regulatory killswitch enforces legal limits

## Testing

### Test Single Reduction
```python
# Request bid
bid = await calibrate_bid(request)

# Wait for auction timeout
await asyncio.sleep(15)

# Check commission reduced by 0.5% only (not iterative)
assert bid.platform_commission == initial_commission - (final_fare * 0.005)
```

### Test Flash-Sync Reset
```python
# First request
bid1 = await calibrate_bid(request1)

# Cancel and re-request within 30s
await asyncio.sleep(5)
bid2 = await calibrate_bid(request2)  # Same user_id

# Commission should reset to Comm_base (no squeeze)
assert bid2.platform_commission == final_fare * comm_base
```

### Test Regulatory Killswitch
```python
# Admin-3 sets R_max = 2.0x in Maharashtra (legal max: 1.5x)
policy.r_max = 2.0
policy.state = "Maharashtra"

# Killswitch should auto-correct to 1.5x
r_max = calculate_regulatory_ceiling("Maharashtra", policy)
assert r_max == 1.5
```

## Conclusion

V3 provides:
- ✅ Business continuity protection (single reduction, squeeze limit)
- ✅ Gaming prevention (Flash-Sync Reset)
- ✅ Regulatory compliance (Killswitch with State Legal Registry)
- ✅ Supply vacuum handling (Driver Attraction Broadcast)
- ✅ Credential safety (Atomic Eviction)
- ✅ Admin-3 control (All variables configurable)

All changes maintain backward compatibility while significantly improving business continuity and regulatory compliance.
