# Geographic Metrics & Drill-Down Analysis

## Overview

The Navigate monorepo includes comprehensive geographic metrics for hierarchical drill-down analysis (State → City → Neighborhood) and real-time ride flow analysis.

## Metrics

### Hierarchical Geographic Metrics

#### `maps_ride_requests_total`
Counter for ride requests with geographic hierarchy.

**Labels:**
- `state`: State name (e.g., 'California', 'New York')
- `city`: City name (e.g., 'San Francisco', 'Los Angeles')
- `neighborhood`: Neighborhood name (e.g., 'Mission District', 'Downtown')
- `status`: Request status ('OPEN', 'BOOKED', 'CANCELLED')

**Usage:**
```python
from shared.metrics import MetricsFactory

MetricsFactory.record_ride_request(
    state="California",
    city="San Francisco",
    neighborhood="Mission District",
    status="BOOKED"
)
```

#### `maps_active_users_total`
Gauge for active users by geographic location and subscription tier.

**Labels:**
- `state`: State name
- `city`: City name
- `tier`: Subscription tier ('Basic', 'Premium', 'Enterprise')

**Usage:**
```python
MetricsFactory.set_active_users(
    state="California",
    city="San Francisco",
    tier="Premium",
    count=1250
)
```

### Real-Time Traffic Metrics

#### `maps_ride_booking_timestamp`
Histogram for ride booking timestamps to identify rush hour patterns.

**Labels:**
- `state`: State name
- `city`: City name
- `neighborhood`: Neighborhood name

**Buckets:** Hourly (0-23) and minute-level precision for peak hours (8-10 AM, 5-7 PM)

**Usage:**
```python
from datetime import datetime

# Record booking at 8:30 AM
hour_of_day = 8.5  # 8 hours + 30 minutes
MetricsFactory.record_booking_timestamp(
    state="California",
    city="San Francisco",
    neighborhood="Mission District",
    hour_of_day=hour_of_day
)
```

#### `maps_city_inflow_drivers`
Gauge for driver inflow/outflow tracking.

**Labels:**
- `state`: State name
- `city`: City name
- `direction`: 'in' for entering, 'out' for leaving

**Usage:**
```python
# Track drivers entering San Francisco
MetricsFactory.update_city_inflow(
    state="California",
    city="San Francisco",
    direction="in",
    count=25
)

# Track drivers leaving San Francisco
MetricsFactory.update_city_inflow(
    state="California",
    city="San Francisco",
    direction="out",
    count=10
)
```

### Additional Geographic Metrics

- `maps_ride_density`: Ride density (active rides per square km)
- `maps_average_wait_time_seconds`: Average wait time for ride matching
- `maps_driver_availability`: Number of available drivers

## ConstLabels (Region/Zone Metadata)

All metrics automatically inherit `region` and `zone` labels from environment variables:

```bash
export REGION=us-west
export ZONE=us-west-1a
```

These are added as constant labels to all metrics, allowing filtering by deployment region/zone.

## Grafana Dashboard

### Geographic Drill-Down Dashboard

Access the dashboard at: **Grafana → Dashboards → Navigate - Geographic Drill-Down & Ride Flow Analysis**

#### Features

1. **Dynamic Variables**
   - `$State`: Dropdown for state selection
   - `$City`: Chained dropdown (filtered by selected state)

2. **Ride Density Heatmap**
   - Geomap panel showing ride density by location
   - Color gradient: Green (low) → Yellow → Orange → Red (high)
   - Interactive map with zoom and pan

3. **Time-Series Matrix**
   - Rides per hour with stacking
   - Shows total volume vs. neighborhood breakdown
   - Filtered by selected state/city

4. **Rush Hour Analysis**
   - Heatmap showing booking timestamp distribution
   - Identifies peak hours (8-10 AM, 5-7 PM)

5. **Driver Inflow/Outflow**
   - Real-time tracking of driver movement
   - Positive values = entering, Negative = leaving

6. **City-Specific Metrics**
   - Active Users by Tier
   - Average Wait Time
   - Driver Availability
   - Ride Status Breakdown

## Alerting Rules

### High Traffic Spike Alert

Triggers when ride requests increase by >50% in 10 minutes:

```yaml
- alert: HighTrafficSpike
  expr: |
    (
      rate(maps_ride_requests_total{status="BOOKED"}[10m])
      /
      rate(maps_ride_requests_total{status="BOOKED"}[10m] offset 10m)
    ) > 1.5
  for: 5m
```

**Action:** Automatically triggers surge pricing and driver broadcast via Strategist Agent.

### Other Alerts

- **LowDriverAvailability**: Triggers when < 5 drivers available for 10 minutes
- **HighWaitTime**: Triggers when average wait time > 5 minutes
- **NegativeDriverInflow**: Triggers when more drivers leaving than entering
- **RushHourTrafficSpike**: Pre-emptive alerts for morning/evening rush hours
- **CityRideDensityCritical**: Triggers when density > 100 rides/km²

## Integration Example

### In Matchmaker Agent

```python
from shared.geographic_utils import record_geographic_metrics
from shared.metrics import MetricsFactory

# When a ride request is created
async def request_ride(ride: RideRequest):
    # ... existing logic ...
    
    # Record geographic metrics
    record_geographic_metrics(
        pickup_lat=ride.pickup.lat,
        pickup_lon=ride.pickup.lon,
        status="OPEN"
    )
    
    # When ride is booked
    if ride.status == "BOOKED":
        record_geographic_metrics(
            pickup_lat=ride.pickup.lat,
            pickup_lon=ride.pickup.lon,
            status="BOOKED",
            booking_timestamp=ride.booked_at
        )
```

### Updating Active Users

```python
# Periodically update active users count
async def update_active_users_metrics():
    # Query database for active users by location and tier
    users_by_location = get_active_users_by_location()
    
    for location, tiers in users_by_location.items():
        for tier, count in tiers.items():
            MetricsFactory.set_active_users(
                state=location["state"],
                city=location["city"],
                tier=tier,
                count=count
            )
```

### Tracking Driver Inflow/Outflow

```python
# When driver enters city boundary
def on_driver_enters_city(driver_id: str, city: str, state: str):
    # Get current inflow count
    current = get_driver_inflow_count(city, state, "in")
    
    # Update metric
    MetricsFactory.update_city_inflow(
        state=state,
        city=city,
        direction="in",
        count=current + 1
    )

# When driver leaves city boundary
def on_driver_leaves_city(driver_id: str, city: str, state: str):
    current = get_driver_inflow_count(city, state, "out")
    MetricsFactory.update_city_inflow(
        state=state,
        city=city,
        direction="out",
        count=current + 1
    )
```

## Geocoding Service Integration

The `shared/geographic_utils.py` module includes a simple boundary-based geocoding implementation. In production, replace this with:

1. **Google Maps Geocoding API**
2. **OpenStreetMap Nominatim**
3. **Local geocoding database** (e.g., PostGIS with OSM data)

Example with Google Maps API:

```python
import googlemaps

gmaps = googlemaps.Client(key=os.getenv('GOOGLE_MAPS_API_KEY'))

def get_location_hierarchy(lat: float, lon: float) -> Dict[str, str]:
    """Use Google Maps API for reverse geocoding."""
    result = gmaps.reverse_geocode((lat, lon))
    
    # Parse result to extract state, city, neighborhood
    # ... parsing logic ...
    
    return {
        "state": state,
        "city": city,
        "neighborhood": neighborhood
    }
```

## Best Practices

1. **Use Helper Functions**: Always use `record_geographic_metrics()` for consistency
2. **Update Metrics Periodically**: Update gauges (active users, driver availability) every 30-60 seconds
3. **Handle Unknown Locations**: Default to "Unknown" for locations outside known boundaries
4. **Monitor Cardinality**: Be mindful of label cardinality (avoid too many unique neighborhoods)
5. **Cache Geocoding**: Cache geocoding results to reduce API calls

## Troubleshooting

### Metrics Not Appearing

1. Check that geographic labels are being set correctly
2. Verify Prometheus is scraping metrics: `curl http://localhost:8000/metrics | grep maps_`
3. Check Grafana query: Ensure state/city variables are set correctly

### High Cardinality Warnings

If you see high cardinality warnings:
1. Reduce neighborhood granularity (use city-level only)
2. Use recording rules to aggregate metrics
3. Consider using exemplars for detailed drill-down

## References

- [Prometheus Best Practices - Labels](https://prometheus.io/docs/practices/naming/)
- [Grafana Geomap Panel](https://grafana.com/docs/grafana/latest/panels/visualizations/geomap/)
- [Grafana Variables](https://grafana.com/docs/grafana/latest/variables/)
