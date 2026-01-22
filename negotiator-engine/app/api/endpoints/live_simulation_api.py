"""
Live Simulation API Endpoints

Provides REST API for accessing simulation data:
- City statistics with 250+ drivers, 600+ bookings
- Individual driver and booking lists
- Real-time updates in continuous loop

IMPORTANT: Returns empty/error in production - real data endpoints used instead.
"""

from __future__ import annotations

import os
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse

from app.brain.live_simulation import get_simulation_engine, is_simulation_mode


router = APIRouter()


@router.get("/status")
async def simulation_status() -> Dict[str, Any]:
    """Get simulation engine status."""
    engine = get_simulation_engine()
    
    if not is_simulation_mode():
        return {
            "simulation_enabled": False,
            "environment": os.getenv("ENV", "dev"),
            "message": "Production mode - using real data",
        }
    
    return {
        "simulation_enabled": True,
        "environment": os.getenv("ENV", "dev"),
        "total_drivers": len(engine.drivers),
        "active_bookings": len(engine.bookings),
        "completed_bookings": len(engine.completed_bookings),
        "cities": list(engine.drivers.keys())[:3] if engine.drivers else ["Bangalore", "Mumbai", "Hyderabad"],
    }


@router.get("/cities/all")
async def all_cities_stats() -> Dict[str, Any]:
    """Get statistics for all 3 cities."""
    if not is_simulation_mode():
        return {
            "error": "Simulation disabled in production",
            "is_production": True,
            "message": "Use real data endpoints in production",
        }
    
    engine = get_simulation_engine()
    engine.initialize()
    return engine.get_all_cities_stats()


@router.get("/cities/{city}")
async def city_stats(city: str) -> Dict[str, Any]:
    """Get statistics for a specific city."""
    if not is_simulation_mode():
        return {
            "error": "Simulation disabled in production",
            "is_production": True,
        }
    
    valid_cities = ["Bangalore", "Mumbai", "Hyderabad"]
    city_normalized = city.title()
    
    if city_normalized not in valid_cities:
        return {
            "error": f"Invalid city. Valid cities: {valid_cities}",
            "requested": city,
        }
    
    engine = get_simulation_engine()
    engine.initialize()
    return engine.get_city_stats(city_normalized)


@router.get("/drivers")
async def list_drivers(
    city: Optional[str] = Query(None, description="Filter by city"),
    limit: int = Query(50, ge=1, le=250, description="Max drivers to return"),
) -> Dict[str, Any]:
    """Get list of simulated drivers."""
    if not is_simulation_mode():
        return {"error": "Simulation disabled in production", "drivers": []}
    
    engine = get_simulation_engine()
    engine.initialize()
    
    city_normalized = city.title() if city else None
    drivers = engine.get_drivers_list(city=city_normalized, limit=limit)
    
    return {
        "is_simulation": True,
        "count": len(drivers),
        "city_filter": city_normalized,
        "drivers": drivers,
    }


@router.get("/bookings")
async def list_bookings(
    city: Optional[str] = Query(None, description="Filter by city"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, ge=1, le=200, description="Max bookings to return"),
) -> Dict[str, Any]:
    """Get list of simulated bookings."""
    if not is_simulation_mode():
        return {"error": "Simulation disabled in production", "bookings": []}
    
    engine = get_simulation_engine()
    engine.initialize()
    
    city_normalized = city.title() if city else None
    bookings = engine.get_bookings_list(city=city_normalized, status=status, limit=limit)
    
    return {
        "is_simulation": True,
        "count": len(bookings),
        "city_filter": city_normalized,
        "status_filter": status,
        "bookings": bookings,
    }


@router.get("/dashboard", response_class=HTMLResponse)
async def live_dashboard():
    """
    Interactive live simulation dashboard.
    
    Shows:
    - 250+ drivers across 3 cities
    - 600+ bookings in real-time
    - Continuous updates every 5 seconds
    """
    
    if not is_simulation_mode():
        return HTMLResponse(content="""
        <!DOCTYPE html>
        <html>
        <head><title>Production Mode</title></head>
        <body style="background:#0a0e27;color:#00d9ff;font-family:sans-serif;text-align:center;padding:100px;">
            <h1>🔒 Production Environment</h1>
            <p>Simulation dashboard is disabled in production.</p>
            <p>Real-time data is being used for all operations.</p>
        </body>
        </html>
        """)
    
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Navigate - Live Simulation Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1a2e 100%);
            color: #00d9ff;
            min-height: 100vh;
            padding: 20px;
        }
        
        .watermark {
            position: fixed;
            top: 0;
            left: 0;
            right: 0;
            background: linear-gradient(90deg, #ff4444 0%, #ff6b6b 50%, #ff4444 100%);
            color: white;
            text-align: center;
            padding: 10px;
            font-weight: 700;
            font-size: 14px;
            z-index: 9999;
            animation: pulse 2s ease-in-out infinite;
            letter-spacing: 2px;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.8; }
        }
        
        .container { max-width: 1800px; margin: 50px auto 0; }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
            padding: 30px;
            background: rgba(0, 217, 255, 0.05);
            border-radius: 20px;
            border: 1px solid rgba(0, 217, 255, 0.2);
        }
        
        .header h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
            text-shadow: 0 0 20px rgba(0, 217, 255, 0.5);
        }
        
        .totals-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .total-card {
            background: rgba(26, 26, 46, 0.8);
            border-radius: 15px;
            padding: 25px;
            text-align: center;
            border: 1px solid rgba(0, 217, 255, 0.3);
        }
        
        .total-value {
            font-size: 3rem;
            font-weight: 700;
            color: #00ff88;
            text-shadow: 0 0 15px rgba(0, 255, 136, 0.5);
        }
        
        .total-label {
            color: #8892b0;
            font-size: 1rem;
            margin-top: 10px;
        }
        
        .cities-grid {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 20px;
            margin-bottom: 30px;
        }
        
        .city-card {
            background: rgba(26, 26, 46, 0.8);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(0, 217, 255, 0.3);
            transition: all 0.3s ease;
        }
        
        .city-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0, 217, 255, 0.2);
        }
        
        .city-name {
            font-size: 1.5rem;
            font-weight: 700;
            margin-bottom: 20px;
            color: #8a2be2;
        }
        
        .stat-row {
            display: flex;
            justify-content: space-between;
            padding: 10px 0;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }
        
        .stat-label { color: #8892b0; }
        .stat-value { font-weight: 600; color: #00ff88; }
        .stat-value.warning { color: #ffa500; }
        
        .bookings-section {
            background: rgba(26, 26, 46, 0.8);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(0, 217, 255, 0.3);
            margin-bottom: 30px;
        }
        
        .section-title {
            font-size: 1.3rem;
            margin-bottom: 20px;
            color: #00d9ff;
        }
        
        .booking-list {
            max-height: 400px;
            overflow-y: auto;
        }
        
        .booking-item {
            display: grid;
            grid-template-columns: 120px 150px 100px 200px 100px 80px;
            gap: 15px;
            padding: 12px;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            font-size: 0.9rem;
        }
        
        .booking-item:hover {
            background: rgba(0, 217, 255, 0.05);
        }
        
        .status-badge {
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 0.8rem;
            font-weight: 600;
        }
        
        .status-searching { background: rgba(255,165,0,0.2); color: #ffa500; }
        .status-driver_assigned { background: rgba(0,217,255,0.2); color: #00d9ff; }
        .status-in_progress { background: rgba(0,255,136,0.2); color: #00ff88; }
        .status-completed { background: rgba(138,43,226,0.2); color: #8a2be2; }
        
        .refresh-indicator {
            text-align: center;
            color: #8892b0;
            margin-top: 20px;
        }
        
        .progress-bar {
            width: 300px;
            height: 4px;
            background: rgba(0, 217, 255, 0.1);
            border-radius: 2px;
            margin: 10px auto;
            overflow: hidden;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #00d9ff, #00ff88);
            animation: progress 5s linear infinite;
        }
        
        @keyframes progress {
            from { width: 0%; }
            to { width: 100%; }
        }
        
        @media (max-width: 1200px) {
            .cities-grid { grid-template-columns: 1fr; }
            .totals-grid { grid-template-columns: repeat(2, 1fr); }
            .booking-item { grid-template-columns: 1fr 1fr; }
        }
    </style>
</head>
<body>
    <div class="watermark">⚠️ SIMULATED DATA - DEVELOPMENT ONLY ⚠️</div>
    
    <div class="container">
        <div class="header">
            <h1>🚗 LIVE SIMULATION DASHBOARD</h1>
            <p style="color:#00ff88;">250+ Drivers | 600+ Bookings | 3 Cities | Real-Time Updates</p>
        </div>
        
        <div class="totals-grid" id="totals">
            <div class="total-card">
                <div class="total-value" id="total-drivers">--</div>
                <div class="total-label">Total Drivers</div>
            </div>
            <div class="total-card">
                <div class="total-value" id="online-drivers">--</div>
                <div class="total-label">Online Drivers</div>
            </div>
            <div class="total-card">
                <div class="total-value" id="active-bookings">--</div>
                <div class="total-label">Active Bookings</div>
            </div>
            <div class="total-card">
                <div class="total-value" id="completed-today">--</div>
                <div class="total-label">Completed Today</div>
            </div>
        </div>
        
        <div class="cities-grid" id="cities-grid"></div>
        
        <div class="bookings-section">
            <h3 class="section-title">📋 Recent Bookings (Live Feed)</h3>
            <div class="booking-list" id="booking-list">
                <div class="booking-item" style="font-weight:600;color:#8892b0;">
                    <span>Booking ID</span>
                    <span>Customer</span>
                    <span>City</span>
                    <span>Route</span>
                    <span>Fare</span>
                    <span>Status</span>
                </div>
            </div>
        </div>
        
        <div class="refresh-indicator">
            <div>🔄 Auto-refreshing every 5 seconds</div>
            <div class="progress-bar"><div class="progress-fill"></div></div>
            <div id="last-update">Last update: --</div>
        </div>
    </div>
    
    <script>
        async function loadData() {
            try {
                // Load all cities stats
                const statsRes = await fetch('/live-sim/cities/all');
                const stats = await statsRes.json();
                
                if (stats.error) {
                    document.body.innerHTML = '<div style="text-align:center;padding:100px;"><h1>Production Mode</h1><p>' + stats.message + '</p></div>';
                    return;
                }
                
                // Update totals
                document.getElementById('total-drivers').textContent = stats.totals.total_drivers;
                document.getElementById('online-drivers').textContent = stats.totals.online_drivers;
                document.getElementById('active-bookings').textContent = stats.totals.active_bookings;
                document.getElementById('completed-today').textContent = stats.totals.completed_today;
                
                // Update city cards
                const citiesGrid = document.getElementById('cities-grid');
                citiesGrid.innerHTML = '';
                
                for (const [city, data] of Object.entries(stats.cities)) {
                    const card = document.createElement('div');
                    card.className = 'city-card';
                    card.innerHTML = `
                        <div class="city-name">📍 ${city}, ${data.state}</div>
                        <div class="stat-row">
                            <span class="stat-label">Total Drivers</span>
                            <span class="stat-value">${data.drivers.total}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Online</span>
                            <span class="stat-value">${data.drivers.online}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">On Trip</span>
                            <span class="stat-value">${data.drivers.on_trip}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Active Bookings</span>
                            <span class="stat-value">${data.bookings.active}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Searching</span>
                            <span class="stat-value ${data.bookings.searching > 20 ? 'warning' : ''}">${data.bookings.searching}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">In Progress</span>
                            <span class="stat-value">${data.bookings.in_progress}</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Avg Wait Time</span>
                            <span class="stat-value">${data.metrics.avg_wait_time_min} min</span>
                        </div>
                        <div class="stat-row">
                            <span class="stat-label">Demand/Supply</span>
                            <span class="stat-value ${data.metrics.demand_supply_ratio > 2 ? 'warning' : ''}">${data.metrics.demand_supply_ratio}</span>
                        </div>
                    `;
                    citiesGrid.appendChild(card);
                }
                
                // Load recent bookings
                const bookingsRes = await fetch('/live-sim/bookings?limit=20');
                const bookingsData = await bookingsRes.json();
                
                const bookingList = document.getElementById('booking-list');
                // Keep header
                const header = bookingList.firstElementChild;
                bookingList.innerHTML = '';
                bookingList.appendChild(header);
                
                for (const booking of bookingsData.bookings) {
                    const item = document.createElement('div');
                    item.className = 'booking-item';
                    
                    const statusClass = 'status-' + booking.status;
                    const pickup = booking.pickup_address.split(',')[1] || booking.pickup_address;
                    const drop = booking.drop_address.split(',')[1] || booking.drop_address;
                    
                    item.innerHTML = `
                        <span style="color:#00d9ff;">${booking.booking_id}</span>
                        <span>${booking.customer_name}</span>
                        <span>${booking.city}</span>
                        <span style="font-size:0.85rem;">${pickup} → ${drop}</span>
                        <span style="color:#00ff88;">₹${booking.fare_estimate}</span>
                        <span class="status-badge ${statusClass}">${booking.status.replace('_', ' ')}</span>
                    `;
                    bookingList.appendChild(item);
                }
                
                document.getElementById('last-update').textContent = 'Last update: ' + new Date().toLocaleTimeString();
                
            } catch (error) {
                console.error('Error loading data:', error);
            }
        }
        
        // Initial load
        loadData();
        
        // Refresh every 5 seconds
        setInterval(loadData, 5000);
    </script>
</body>
</html>
    """
    
    return HTMLResponse(content=html_content)
