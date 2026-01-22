# Navigate Real-Time Offer Management Dashboard

## Overview

High-performance, real-time dashboard with WebSocket streaming, advanced visual effects, and live metrics updates.

## Architecture

### 1. Live Streaming Architecture

#### WebSocket Implementation
- **Endpoint**: `ws://localhost:8003/ws/live-metrics`
- **Protocol**: FastAPI WebSocket
- **Connection Management**: Maintains list of connected clients
- **Initial State**: Sends complete offer state on connection
- **Delta Updates**: Batched every 300ms for debouncing

#### Promotions Agent
- **Purpose**: Listens to ride completion and bid acceptance events
- **Event Queues**: 
  - `ride_completion_queue` - Ride completion events
  - `bid_acceptance_queue` - Bid acceptance events
- **Action**: Automatically applies eligible offers and triggers delta updates

#### Atomic State Sync
- When a ride completes or bid is accepted:
  1. PromotionsAgent processes event
  2. Calls Offer Management `/apply` endpoint
  3. Offer Management pushes delta update
  4. Delta broadcaster batches updates (300ms)
  5. WebSocket broadcasts to all connected clients
  6. Dashboard updates in real-time

#### Debouncing
- **Batch Interval**: 300ms
- **Purpose**: Prevents browser overload during peak surge hours
- **Implementation**: `debounce` from lodash with 300ms delay
- **Frame Drop Detection**: Monitors frame time, logs warning if >16ms

### 2. Visual Effects & Live Indicators

#### Financial Pulse (Budget Burn)
- **Live Counter**: Real-time burn rate display
- **Glow Effect**:
  - Green glow: Healthy (<80% of budget cap)
  - Red glow with pulse: Near cap (>80% of budget cap)
- **Pulse Animation**: Triggers on each new redemption
- **Visual**: CSS `@keyframes pulse` with scale transform

#### Redemption Funnel
- **Stages**:
  1. Total Users (all redemptions)
  2. Eligible (users who can use offers)
  3. Active (users currently using offers)
  4. Converted (users who completed rides)
- **Animated Particles**: CSS animation with flowing particles between stages
- **Visual**: Gradient background with radial gradient animation

#### ROI Sparklines
- **Micro-Sparkline**: SVG polyline next to each offer
- **Data**: Last 20 revenue increments
- **Update**: Live as revenue is attributed
- **Visual**: Blue line chart, 100x30px

#### Live Map Heat Overlay
- **Purpose**: Show offer hotspots (3km radius usage)
- **Visual**: Animated heat points on mini map
- **Animation**: Pulsing circles with staggered delays
- **Future**: Integrate with actual geolocation data

### 3. Advanced Target Logic

#### Driver Incentives
- **Live Gauge**: Progress bar showing "Avg Online Hours" vs "Target Hours"
- **Spark Effect**: Progress bar "sparks" when driver crosses revenue milestone (₹50,000)
- **Visual**: Gradient fill with spark animation on milestone

#### Customer Promotions
- **Live Counter**: "Distance Clocked" by all targeted riders
- **Card Flip**: Offer cards flip when transitioning from "Upcoming" to "LIVE"
- **Highlight Effect**: Cards highlight when becoming active
- **Visual**: CSS 3D transform flip animation

### 4. Edge Cases & Resilience

#### Reconciliation Effect
- **Trigger**: When ride is cancelled, call `/offers/{offer_id}/reconcile`
- **Visual**: Red flash effect on burn rate counter
- **Animation**: `flashRed` keyframe (0.5s)
- **Rollback**: Burn rate decreases, counter flashes red

#### Budget Killswitch Animation
- **Trigger**: When offer hits budget cap
- **Visual**: 
  - Toggle slides from LIVE to STOP
  - Shield overlay appears over card
  - Prevents further edits
- **Animation**: Smooth transition with shield icon

#### Stale Data Warning
- **Detection**: If WebSocket disconnects or no updates for 10 seconds
- **Visual**:
  - Blur effect on all counters
  - "Stale Data - Reconnecting..." warning
  - Heartbeat animation
- **Reconnection**: Automatic reconnection after 3 seconds

### 5. Logging

#### Info Level
```
INFO: Dashboard push: Offer {ID} - Burn increment: {val} - ClientLatency: {ms}
```

#### Warning Level
```
WARNING: UI Frame Drop detected. Throttling dashboard refresh rate.
```

#### Critical Level
```
CRITICAL: Offer {Label} reached Budget Cap (₹{amount}). Auto-Stopped.
```

## Performance Optimizations

### Debouncing
- UI updates batched every 300ms
- Prevents excessive re-renders
- Maintains 60fps during peak hours

### Frame Drop Detection
- Monitors `performance.now()` for frame time
- Logs warning if frame time > 16ms (60fps threshold)
- Automatically throttles if needed

### WebSocket Efficiency
- Batched delta updates (300ms)
- Keepalive pings every 30 seconds
- Automatic reconnection on disconnect

## Usage

### Connect to WebSocket
```javascript
const ws = new WebSocket('ws://localhost:8003/ws/live-metrics')

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  
  if (data.type === 'delta_batch') {
    // Update UI with delta updates
    handleDeltaUpdates(data.updates)
  }
}
```

### Reconcile Offer (Ride Cancelled)
```bash
POST /api/offers/{offer_id}/reconcile
Body: {
  "redemption_id": "redemption-123",
  "reason": "RIDE_CANCELLED"
}
```

### Apply Offer (Internal)
```bash
POST /api/offers/{offer_id}/apply
Headers:
  X-User-ID: rider-123
  X-User-Type: rider
Body: {
  "ride_id": "ride-456",
  "ride_amount": 250.0
}
```

## Visual Effects Reference

### CSS Classes
- `.live-counter.pulsing` - Pulsing counter animation
- `.glow-effect.glow-green` - Green glow for healthy budget
- `.glow-effect.glow-red` - Red glow with pulse for near cap
- `.reconciliation-flash` - Red flash for rollback
- `.funnel-stage` - Animated funnel stage with particles
- `.gauge-fill.spark` - Spark effect on milestone
- `.offer-card.flip` - Card flip animation
- `.offer-card.highlight` - Highlight animation
- `.shield-overlay` - Budget cap shield overlay
- `.stale-data-blur` - Blur effect for stale data
- `.stale-data-warning` - Reconnecting warning with heartbeat

## Integration Points

### Matchmaker Integration
When a ride is completed:
```python
# Push to queue
repo.queue_push("ride_completion_queue", {
    "ride_uuid": ride.uuid,
    "rider_id": ride.rider_id,
    "amount": ride.price
})
```

### Treasurer Integration
When payment is processed:
```python
# Apply offer
response = await http_client.post(
    f"{OFFER_MANAGEMENT_URL}/offers/{offer_id}/apply",
    headers={"X-User-ID": rider_id, "X-User-Type": "rider"},
    json={"ride_id": ride_id, "ride_amount": amount}
)
```

### Cancellation Integration
When ride is cancelled:
```python
# Reconcile offer
await http_client.post(
    f"{OFFER_MANAGEMENT_URL}/offers/{offer_id}/reconcile",
    json={"redemption_id": redemption_id, "reason": "RIDE_CANCELLED"}
)
```

