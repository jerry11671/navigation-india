# Nexus Infrastructure Document: Hybrid Mapping Strategy

Date: January 06, 2026

Version: 1.0

Status: Implemented

## 1. Executive Summary

To optimize operational costs while maintaining high data accuracy for the Indian market, Nexus employs a Hybrid Map Strategy. This separates the Consumer Layer (High Accuracy, High Cost) from the Operational Layer (High Volume, Low Cost).

Consumer/Driver Apps: Google Maps Platform

Admin/Ops Panel: Mapbox

## 2. Configuration Detail

### A. Admin Panel (Mission Control)

The "War Room" dashboard requires high-frequency rendering of thousands of data points (Ghost Fleets, Heatmaps, Live Negotiations).

Vendor: Mapbox

Library: react-map-gl (Wrapper for Mapbox GL JS).

Token Scope: Public (pk.) token only. No Secret (sk.) tokens in frontend code.

Style Configuration: mapbox://styles/mapbox/dark-v11 (Optimized for low-light Ops environments).

Features Enabled:

Static Images: Used for "Hover Previews" on the Live Monitor (Zero-latency).

Vector Tiles: Used for the main "Zone Commander" map.

Geocoding: Used strictly for Admin inputs (e.g., defining a new zone).

### B. Mobile Apps (Passenger & Driver)

Pending Implementation (Phase 3)

Vendor: Google Maps Platform

Rationale: Superior coverage of Tier-2/3 Indian cities (e.g., Guntur, Vijayawada) and precise "Point of Interest" (POI) resolution.

Features Targeted:

Places API: For Address Autocomplete (Debounced to 300ms to save costs).

Directions API: For calculating Fare Estimates and ETAs.

Maps SDK: For visual rendering on iOS/Android.

External Intents: Driver navigation is offloaded to the external Google Maps app (Cost: $0).

## 3. Cost & Optimization Strategy

LayerUsage PatternProviderOptimization TechniqueAdminHigh Frequency (Monitoring)MapboxUsage falls within the Free Tier (50k loads/mo).PassengerTransactional (Booking)Google"Session Tokens" for Autocomplete to group billing.DriverContinuous (Navigation)Google AppDeep-linking to external app avoids per-minute API costs.

## 4. Environment Variables

File: admin-panel-new/.env

```bash
# Mapbox Configuration
# Access Level: Public (Safe for Browser)

REACT_APP_MAPBOX_TOKEN=pk.eyJ...[Redacted]
REACT_APP_MAPBOX_STYLE=mapbox://styles/mapbox/dark-v11
```

## 5. Audit & Compliance

Data Sovereignty: No user location data is permanently stored on Mapbox servers; it is used strictly for transient rendering.

Accuracy: Google Maps is the "Source of Truth" for all fare calculations. Mapbox is used solely for visualization.

Failover: If Mapbox API fails, the Admin Panel gracefully degrades to a "List View" without map visualizations.
