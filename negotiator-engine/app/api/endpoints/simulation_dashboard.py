"""
Level 2100 Simulation Dashboard - Futuristic Real-Time View

Beautiful, non-technical dashboard showing simulated market data.
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.brain.data_simulator import get_simulated_market_context, is_simulation_enabled


router = APIRouter()


@router.get("/dashboard", response_class=HTMLResponse)
async def simulation_dashboard(request: Request):
    """
    Beautiful Level 2100 simulation dashboard.
    
    Shows real-time simulated data with futuristic UI.
    """
    
    html_content = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Navigate - Level 2100 Simulation Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1a2e 100%);
            color: #00d9ff;
            min-height: 100vh;
            padding: 20px;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
        }

        .header {
            text-align: center;
            margin-bottom: 40px;
            padding: 30px;
            background: rgba(0, 217, 255, 0.05);
            border-radius: 20px;
            border: 1px solid rgba(0, 217, 255, 0.2);
            box-shadow: 0 0 30px rgba(0, 217, 255, 0.1);
        }

        .header h1 {
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 10px;
            text-shadow: 0 0 20px rgba(0, 217, 255, 0.5);
            animation: glow 2s ease-in-out infinite alternate;
        }

        @keyframes glow {
            from { text-shadow: 0 0 20px rgba(0, 217, 255, 0.5); }
            to { text-shadow: 0 0 30px rgba(0, 217, 255, 0.8); }
        }

        .subtitle {
            color: #00ff88;
            font-size: 1.1rem;
            margin-bottom: 10px;
        }

        .status-badge {
            display: inline-block;
            padding: 8px 20px;
            background: rgba(0, 255, 136, 0.2);
            border: 1px solid #00ff88;
            border-radius: 20px;
            color: #00ff88;
            font-weight: 600;
            animation: pulse 2s ease-in-out infinite;
        }

        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.7; }
        }

        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(350px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }

        .card {
            background: rgba(26, 26, 46, 0.8);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(0, 217, 255, 0.3);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
            transition: all 0.3s ease;
        }

        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 12px 40px rgba(0, 217, 255, 0.2);
            border-color: rgba(0, 217, 255, 0.5);
        }

        .card-header {
            display: flex;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 1px solid rgba(0, 217, 255, 0.2);
        }

        .card-icon {
            font-size: 2rem;
            margin-right: 15px;
        }

        .card-title {
            font-size: 1.3rem;
            font-weight: 600;
            color: #00d9ff;
        }

        .metric {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 12px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }

        .metric:last-child {
            border-bottom: none;
        }

        .metric-label {
            color: #8892b0;
            font-size: 0.95rem;
        }

        .metric-value {
            font-size: 1.1rem;
            font-weight: 600;
            color: #00ff88;
        }

        .metric-value.warning {
            color: #ffa500;
        }

        .metric-value.critical {
            color: #ff4444;
            animation: blink 1s ease-in-out infinite;
        }

        @keyframes blink {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }

        .multiplier-badge {
            display: inline-block;
            padding: 4px 12px;
            background: rgba(255, 165, 0, 0.2);
            border: 1px solid #ffa500;
            border-radius: 12px;
            color: #ffa500;
            font-weight: 600;
            font-size: 0.9rem;
        }

        .multiplier-badge.high {
            background: rgba(255, 68, 68, 0.2);
            border-color: #ff4444;
            color: #ff4444;
        }

        .multiplier-badge.normal {
            background: rgba(0, 255, 136, 0.2);
            border-color: #00ff88;
            color: #00ff88;
        }

        .refresh-btn {
            position: fixed;
            bottom: 30px;
            right: 30px;
            padding: 15px 30px;
            background: linear-gradient(135deg, #00d9ff 0%, #00ff88 100%);
            color: #0a0e27;
            border: none;
            border-radius: 50px;
            font-weight: 700;
            font-size: 1rem;
            cursor: pointer;
            box-shadow: 0 10px 30px rgba(0, 217, 255, 0.3);
            transition: all 0.3s ease;
        }

        .refresh-btn:hover {
            transform: translateY(-3px);
            box-shadow: 0 15px 40px rgba(0, 217, 255, 0.5);
        }

        .auto-refresh {
            text-align: center;
            margin-top: 20px;
            color: #8892b0;
            font-size: 0.9rem;
        }

        .progress-bar {
            width: 100%;
            height: 4px;
            background: rgba(0, 217, 255, 0.1);
            border-radius: 2px;
            overflow: hidden;
            margin-top: 10px;
        }

        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #00d9ff 0%, #00ff88 100%);
            animation: progress 30s linear infinite;
        }

        @keyframes progress {
            from { width: 0%; }
            to { width: 100%; }
        }

        .location-badge {
            display: inline-block;
            padding: 6px 15px;
            background: rgba(138, 43, 226, 0.2);
            border: 1px solid #8a2be2;
            border-radius: 15px;
            color: #8a2be2;
            font-weight: 600;
            margin-bottom: 15px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌐 LEVEL 2100 SIMULATION DASHBOARD</h1>
            <p class="subtitle">Real-Time Market Intelligence Simulation</p>
            <span class="status-badge">● SIMULATION ACTIVE</span>
            <div class="location-badge" id="location">📍 Loading...</div>
        </div>

        <div class="grid">
            <!-- Weather Card -->
            <div class="card">
                <div class="card-header">
                    <div class="card-icon">🌤️</div>
                    <div class="card-title">Weather Conditions</div>
                </div>
                <div class="metric">
                    <span class="metric-label">Rain Intensity</span>
                    <span class="metric-value" id="rain">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Temperature</span>
                    <span class="metric-value" id="temp">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Visibility</span>
                    <span class="metric-value" id="visibility">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Flood Risk</span>
                    <span class="metric-value" id="flood">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Pricing Impact</span>
                    <span class="multiplier-badge" id="weather-mult">--</span>
                </div>
            </div>

            <!-- Traffic Card -->
            <div class="card">
                <div class="card-header">
                    <div class="card-icon">🚦</div>
                    <div class="card-title">Traffic Status</div>
                </div>
                <div class="metric">
                    <span class="metric-label">Congestion Level</span>
                    <span class="metric-value" id="congestion">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Average Speed</span>
                    <span class="metric-value" id="speed">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Incidents</span>
                    <span class="metric-value" id="incidents">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Road Condition</span>
                    <span class="metric-value" id="road">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Pricing Impact</span>
                    <span class="multiplier-badge" id="traffic-mult">--</span>
                </div>
            </div>

            <!-- Supply/Demand Card -->
            <div class="card">
                <div class="card-header">
                    <div class="card-icon">📊</div>
                    <div class="card-title">Market Dynamics</div>
                </div>
                <div class="metric">
                    <span class="metric-label">Active Requests</span>
                    <span class="metric-value" id="requests">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Available Drivers</span>
                    <span class="metric-value" id="drivers">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Demand/Supply Ratio</span>
                    <span class="metric-value" id="ratio">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Wait Time</span>
                    <span class="metric-value" id="wait">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Surge Multiplier</span>
                    <span class="multiplier-badge" id="surge-mult">--</span>
                </div>
            </div>

            <!-- Events Card -->
            <div class="card">
                <div class="card-header">
                    <div class="card-icon">🎉</div>
                    <div class="card-title">Events & Competitor</div>
                </div>
                <div class="metric">
                    <span class="metric-label">Event Type</span>
                    <span class="metric-value" id="event-type">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Event Demand</span>
                    <span class="metric-value" id="event-demand">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Competitor Surge</span>
                    <span class="metric-value" id="comp-surge">--</span>
                </div>
                <div class="metric">
                    <span class="metric-label">Our Price vs Theirs</span>
                    <span class="metric-value" id="price-delta">--</span>
                </div>
            </div>
        </div>

        <div class="auto-refresh">
            <div>🔄 Auto-refreshing every 30 seconds</div>
            <div class="progress-bar">
                <div class="progress-fill" id="progress"></div>
            </div>
        </div>

        <button class="refresh-btn" onclick="loadData()">⚡ Refresh Now</button>
    </div>

    <script>
        let refreshInterval;
        
        async function loadData() {
            try {
                const response = await fetch('/simulation/test-simulation/bangalore_mg_road');
                const data = await response.json();
                
                // Update location
                document.getElementById('location').textContent = `📍 ${data.geohash.replace(/_/g, ' ').toUpperCase()}`;
                
                // Weather
                document.getElementById('rain').textContent = data.weather.rain_intensity.toFixed(1) + '/10';
                document.getElementById('rain').className = 'metric-value' + (data.weather.rain_intensity > 5 ? ' warning' : '');
                
                document.getElementById('temp').textContent = data.weather.temperature_celsius.toFixed(1) + '°C';
                document.getElementById('visibility').textContent = data.weather.visibility_km.toFixed(1) + ' km';
                document.getElementById('flood').textContent = data.weather.flood_risk ? '⚠️ YES' : '✓ NO';
                document.getElementById('flood').className = 'metric-value' + (data.weather.flood_risk ? ' critical' : '');
                
                const weatherMult = data.weather.weather_multiplier;
                document.getElementById('weather-mult').textContent = weatherMult.toFixed(2) + 'x';
                document.getElementById('weather-mult').className = 'multiplier-badge' + (weatherMult > 1.5 ? ' high' : weatherMult > 1.1 ? '' : ' normal');
                
                // Traffic
                document.getElementById('congestion').textContent = data.traffic.friction_score.toFixed(0) + '/100';
                document.getElementById('congestion').className = 'metric-value' + (data.traffic.friction_score > 70 ? ' warning' : '');
                
                document.getElementById('speed').textContent = data.traffic.average_speed_kmh.toFixed(0) + ' km/h';
                document.getElementById('incidents').textContent = data.traffic.incident_count;
                document.getElementById('incidents').className = 'metric-value' + (data.traffic.incident_count > 0 ? ' warning' : '');
                
                document.getElementById('road').textContent = data.traffic.road_condition.toUpperCase();
                
                const trafficMult = data.traffic.traffic_multiplier;
                document.getElementById('traffic-mult').textContent = trafficMult.toFixed(2) + 'x';
                document.getElementById('traffic-mult').className = 'multiplier-badge' + (trafficMult > 1.5 ? ' high' : trafficMult > 1.1 ? '' : ' normal');
                
                // Supply/Demand
                document.getElementById('requests').textContent = data.supply_demand.active_requests;
                document.getElementById('drivers').textContent = data.supply_demand.available_drivers;
                
                const ratio = data.supply_demand.demand_supply_ratio;
                document.getElementById('ratio').textContent = ratio.toFixed(2);
                document.getElementById('ratio').className = 'metric-value' + (ratio > 2 ? ' warning' : '');
                
                document.getElementById('wait').textContent = data.supply_demand.average_wait_time_min.toFixed(1) + ' min';
                
                const surgeMult = data.supply_demand.surge_multiplier;
                document.getElementById('surge-mult').textContent = surgeMult.toFixed(2) + 'x';
                document.getElementById('surge-mult').className = 'multiplier-badge' + (surgeMult > 2 ? ' high' : surgeMult > 1.3 ? '' : ' normal');
                
                // Events & Competitor
                document.getElementById('event-type').textContent = data.event.event_type === 'none' ? 'No Events' : data.event.event_type.toUpperCase();
                document.getElementById('event-demand').textContent = data.event.demand_multiplier.toFixed(2) + 'x';
                document.getElementById('comp-surge').textContent = data.competitor.competitor_surge.toFixed(2) + 'x';
                
                const priceDelta = data.competitor.price_delta_percent * 100;
                const deltaText = priceDelta < 0 ? `${Math.abs(priceDelta).toFixed(1)}% CHEAPER` : `${priceDelta.toFixed(1)}% HIGHER`;
                document.getElementById('price-delta').textContent = deltaText;
                document.getElementById('price-delta').className = 'metric-value' + (priceDelta < 0 ? '' : ' warning');
                
            } catch (error) {
                console.error('Error loading data:', error);
            }
        }
        
        function startAutoRefresh() {
            // Load immediately
            loadData();
            
            // Refresh every 30 seconds
            if (refreshInterval) clearInterval(refreshInterval);
            refreshInterval = setInterval(loadData, 30000);
            
            // Restart progress animation
            const progress = document.getElementById('progress');
            progress.style.animation = 'none';
            setTimeout(() => {
                progress.style.animation = 'progress 30s linear infinite';
            }, 10);
        }
        
        // Start on page load
        window.addEventListener('load', startAutoRefresh);
    </script>
</body>
</html>
    """
    
    return HTMLResponse(content=html_content)
