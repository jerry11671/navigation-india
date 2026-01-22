"""
Real-Time City Dashboard - Interactive State/City Selection

Level 2100 dashboard with state and city selection for real-time simulation data.
"""

from __future__ import annotations

from typing import Any, Dict, List

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.brain.data_simulator import get_simulated_market_context, is_simulation_enabled


router = APIRouter()


# Indian states and major cities
INDIAN_CITIES = {
    "Karnataka": ["Bangalore", "Mysore", "Mangalore", "Hubli", "Belgaum"],
    "Maharashtra": ["Mumbai", "Pune", "Nagpur", "Nashik", "Aurangabad"],
    "Delhi": ["New Delhi", "Dwarka", "Rohini", "Connaught Place", "Karol Bagh"],
    "Tamil Nadu": ["Chennai", "Coimbatore", "Madurai", "Salem", "Tiruchirappalli"],
    "Telangana": ["Hyderabad", "Warangal", "Nizamabad", "Karimnagar", "Khammam"],
    "Gujarat": ["Ahmedabad", "Surat", "Vadodara", "Rajkot", "Bhavnagar"],
    "West Bengal": ["Kolkata", "Howrah", "Durgapur", "Asansol", "Siliguri"],
    "Uttar Pradesh": ["Lucknow", "Kanpur", "Agra", "Varanasi", "Noida"],
    "Rajasthan": ["Jaipur", "Jodhpur", "Udaipur", "Kota", "Ajmer"],
    "Punjab": ["Chandigarh", "Ludhiana", "Amritsar", "Jalandhar", "Patiala"],
}


@router.get("/cities", response_class=HTMLResponse)
async def city_dashboard():
    """
    Interactive real-time city dashboard.
    
    Features:
    - State and city selection
    - Real-time simulated data
    - Auto-refresh every 30 seconds
    - Beautiful Level 2100 UI
    """
    
    # Convert cities dict to JSON for JavaScript (BEFORE f-string)
    import json
    cities_json = json.dumps(INDIAN_CITIES)
    
    # Generate state options HTML
    state_options = ""
    for state in INDIAN_CITIES.keys():
        state_options += f'<option value="{state}">{state}</option>\n'
    
    html_content = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Navigate - Real-Time City Dashboard</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: 'Segoe UI', system-ui, sans-serif;
            background: linear-gradient(135deg, #0a0e27 0%, #1a1a2e 100%);
            color: #00d9ff;
            min-height: 100vh;
            padding: 20px;
        }}

        .container {{
            max-width: 1600px;
            margin: 0 auto;
        }}

        .header {{
            text-align: center;
            margin-bottom: 30px;
            padding: 30px;
            background: rgba(0, 217, 255, 0.05);
            border-radius: 20px;
            border: 1px solid rgba(0, 217, 255, 0.2);
            box-shadow: 0 0 30px rgba(0, 217, 255, 0.1);
        }}

        .header h1 {{
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 15px;
            text-shadow: 0 0 20px rgba(0, 217, 255, 0.5);
            animation: glow 2s ease-in-out infinite alternate;
        }}

        @keyframes glow {{
            from {{ text-shadow: 0 0 20px rgba(0, 217, 255, 0.5); }}
            to {{ text-shadow: 0 0 30px rgba(0, 217, 255, 0.8); }}
        }}

        .selector-panel {{
            display: flex;
            gap: 20px;
            justify-content: center;
            align-items: center;
            flex-wrap: wrap;
            margin-bottom: 30px;
        }}

        .selector-group {{
            display: flex;
            flex-direction: column;
            gap: 8px;
        }}

        .selector-label {{
            color: #8892b0;
            font-size: 0.9rem;
            font-weight: 600;
        }}

        select {{
            padding: 12px 20px;
            background: rgba(26, 26, 46, 0.8);
            border: 1px solid rgba(0, 217, 255, 0.3);
            border-radius: 10px;
            color: #00d9ff;
            font-size: 1rem;
            font-weight: 600;
            cursor: pointer;
            min-width: 200px;
            transition: all 0.3s ease;
        }}

        select:hover {{
            border-color: rgba(0, 217, 255, 0.6);
            box-shadow: 0 0 15px rgba(0, 217, 255, 0.2);
        }}

        select option {{
            background: #1a1a2e;
            color: #00d9ff;
        }}

        .status-badge {{
            display: inline-block;
            padding: 8px 20px;
            background: rgba(0, 255, 136, 0.2);
            border: 1px solid #00ff88;
            border-radius: 20px;
            color: #00ff88;
            font-weight: 600;
            animation: pulse 2s ease-in-out infinite;
        }}

        @keyframes pulse {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.7; }}
        }}

        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(380px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .card {{
            background: rgba(26, 26, 46, 0.8);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 25px;
            border: 1px solid rgba(0, 217, 255, 0.3);
            box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
            transition: all 0.3s ease;
        }}

        .card:hover {{
            transform: translateY(-5px);
            box-shadow: 0 12px 40px rgba(0, 217, 255, 0.2);
            border-color: rgba(0, 217, 255, 0.5);
        }}

        .card-header {{
            display: flex;
            align-items: center;
            margin-bottom: 20px;
            padding-bottom: 15px;
            border-bottom: 1px solid rgba(0, 217, 255, 0.2);
        }}

        .card-icon {{
            font-size: 2.5rem;
            margin-right: 15px;
        }}

        .card-title {{
            font-size: 1.4rem;
            font-weight: 600;
            color: #00d9ff;
        }}

        .metric {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 14px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.05);
        }}

        .metric:last-child {{
            border-bottom: none;
        }}

        .metric-label {{
            color: #8892b0;
            font-size: 1rem;
        }}

        .metric-value {{
            font-size: 1.2rem;
            font-weight: 700;
            color: #00ff88;
        }}

        .metric-value.warning {{
            color: #ffa500;
        }}

        .metric-value.critical {{
            color: #ff4444;
            animation: blink 1s ease-in-out infinite;
        }}

        @keyframes blink {{
            0%, 100% {{ opacity: 1; }}
            50% {{ opacity: 0.5; }}
        }}

        .multiplier-badge {{
            display: inline-block;
            padding: 6px 16px;
            background: rgba(255, 165, 0, 0.2);
            border: 1px solid #ffa500;
            border-radius: 12px;
            color: #ffa500;
            font-weight: 700;
            font-size: 1rem;
        }}

        .multiplier-badge.high {{
            background: rgba(255, 68, 68, 0.2);
            border-color: #ff4444;
            color: #ff4444;
        }}

        .multiplier-badge.normal {{
            background: rgba(0, 255, 136, 0.2);
            border-color: #00ff88;
            color: #00ff88;
        }}

        .auto-refresh {{
            text-align: center;
            margin-top: 20px;
            color: #8892b0;
            font-size: 0.95rem;
        }}

        .progress-bar {{
            width: 100%;
            height: 4px;
            background: rgba(0, 217, 255, 0.1);
            border-radius: 2px;
            overflow: hidden;
            margin-top: 10px;
        }}

        .progress-fill {{
            height: 100%;
            background: linear-gradient(90deg, #00d9ff 0%, #00ff88 100%);
            animation: progress 30s linear infinite;
        }}

        @keyframes progress {{
            from {{ width: 0%; }}
            to {{ width: 100%; }}
        }}

        .location-display {{
            text-align: center;
            margin: 20px 0;
            padding: 15px;
            background: rgba(138, 43, 226, 0.1);
            border: 1px solid #8a2be2;
            border-radius: 15px;
        }}

        .location-display h2 {{
            color: #8a2be2;
            font-size: 1.8rem;
            font-weight: 700;
        }}

        .timestamp {{
            color: #8892b0;
            font-size: 0.9rem;
            margin-top: 5px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🌐 REAL-TIME CITY DASHBOARD</h1>
            <p style="color: #00ff88; font-size: 1.1rem; margin-bottom: 20px;">Level 2100 Market Intelligence</p>
            <span class="status-badge">● SIMULATION ACTIVE</span>
        </div>

        <div class="selector-panel">
            <div class="selector-group">
                <label class="selector-label">SELECT STATE</label>
                <select id="stateSelect" onchange="updateCities()">
                    <option value="">Choose State...</option>
                    {state_options}
                </select>
            </div>

            <div class="selector-group">
                <label class="selector-label">SELECT CITY</label>
                <select id="citySelect" onchange="loadCityData()">
                    <option value="">Choose City...</option>
                </select>
            </div>
        </div>

        <div class="location-display" id="locationDisplay" style="display: none;">
            <h2 id="currentLocation">--</h2>
            <div class="timestamp" id="timestamp">Last updated: --</div>
        </div>

        <div class="grid" id="dataGrid" style="display: none;">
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

        <div class="auto-refresh" id="autoRefresh" style="display: none;">
            <div>🔄 Auto-refreshing every 30 seconds</div>
            <div class="progress-bar">
                <div class="progress-fill" id="progress"></div>
            </div>
        </div>
    </div>

    <script>
        const CITIES = {cities_json};
        
        let refreshInterval;
        let currentState = '';
        let currentCity = '';
        
        function updateCities() {{
            const stateSelect = document.getElementById('stateSelect');
            const citySelect = document.getElementById('citySelect');
            const state = stateSelect.value;
            
            currentState = state;
            citySelect.innerHTML = '<option value="">Choose City...</option>';
            
            if (state && CITIES[state]) {{
                CITIES[state].forEach(city => {{
                    const option = document.createElement('option');
                    option.value = city;
                    option.textContent = city;
                    citySelect.appendChild(option);
                }});
            }}
            
            // Hide data when state changes
            document.getElementById('dataGrid').style.display = 'none';
            document.getElementById('locationDisplay').style.display = 'none';
            document.getElementById('autoRefresh').style.display = 'none';
        }}
        
        async function loadCityData() {{
            const citySelect = document.getElementById('citySelect');
            const city = citySelect.value;
            
            if (!city) {{
                document.getElementById('dataGrid').style.display = 'none';
                document.getElementById('locationDisplay').style.display = 'none';
                document.getElementById('autoRefresh').style.display = 'none';
                return;
            }}
            
            currentCity = city;
            
            // Show loading
            document.getElementById('dataGrid').style.display = 'grid';
            document.getElementById('locationDisplay').style.display = 'block';
            document.getElementById('autoRefresh').style.display = 'block';
            
            // Load data
            await loadData();
            
            // Start auto-refresh
            if (refreshInterval) clearInterval(refreshInterval);
            refreshInterval = setInterval(loadData, 30000);
            
            // Restart progress animation
            const progress = document.getElementById('progress');
            progress.style.animation = 'none';
            setTimeout(() => {{
                progress.style.animation = 'progress 30s linear infinite';
            }}, 10);
        }}
        
        async function loadData() {{
            if (!currentCity) return;
            
            try {{
                const geohash = `${{currentState.toLowerCase().replace(/ /g, '_')}}_${{currentCity.toLowerCase().replace(/ /g, '_')}}`;
                const response = await fetch(`/simulation/test-simulation/${{geohash}}`);
                const data = await response.json();
                
                // Update location display
                document.getElementById('currentLocation').textContent = `📍 ${{currentCity}}, ${{currentState}}`;
                document.getElementById('timestamp').textContent = `Last updated: ${{new Date().toLocaleTimeString()}}`;
                
                // Weather
                const rainIntensity = data.weather.rain_intensity;
                document.getElementById('rain').textContent = rainIntensity.toFixed(1) + '/10';
                document.getElementById('rain').className = 'metric-value' + (rainIntensity > 7 ? ' critical' : rainIntensity > 4 ? ' warning' : '');
                
                document.getElementById('temp').textContent = data.weather.temperature_celsius.toFixed(1) + '°C';
                document.getElementById('visibility').textContent = data.weather.visibility_km.toFixed(1) + ' km';
                
                const floodRisk = data.weather.flood_risk;
                document.getElementById('flood').textContent = floodRisk ? '⚠️ HIGH RISK' : '✓ Safe';
                document.getElementById('flood').className = 'metric-value' + (floodRisk ? ' critical' : '');
                
                const weatherMult = data.weather.weather_multiplier;
                document.getElementById('weather-mult').textContent = weatherMult.toFixed(2) + 'x';
                document.getElementById('weather-mult').className = 'multiplier-badge' + (weatherMult > 1.5 ? ' high' : weatherMult > 1.1 ? '' : ' normal');
                
                // Traffic
                const friction = data.traffic.friction_score;
                document.getElementById('congestion').textContent = friction.toFixed(0) + '/100';
                document.getElementById('congestion').className = 'metric-value' + (friction > 80 ? ' critical' : friction > 60 ? ' warning' : '');
                
                document.getElementById('speed').textContent = data.traffic.average_speed_kmh.toFixed(0) + ' km/h';
                
                const incidents = data.traffic.incident_count;
                document.getElementById('incidents').textContent = incidents;
                document.getElementById('incidents').className = 'metric-value' + (incidents > 2 ? ' critical' : incidents > 0 ? ' warning' : '');
                
                document.getElementById('road').textContent = data.traffic.road_condition.toUpperCase();
                
                const trafficMult = data.traffic.traffic_multiplier;
                document.getElementById('traffic-mult').textContent = trafficMult.toFixed(2) + 'x';
                document.getElementById('traffic-mult').className = 'multiplier-badge' + (trafficMult > 1.5 ? ' high' : trafficMult > 1.1 ? '' : ' normal');
                
                // Supply/Demand
                document.getElementById('requests').textContent = data.supply_demand.active_requests;
                document.getElementById('drivers').textContent = data.supply_demand.available_drivers;
                
                const ratio = data.supply_demand.demand_supply_ratio;
                document.getElementById('ratio').textContent = ratio.toFixed(2);
                document.getElementById('ratio').className = 'metric-value' + (ratio > 3 ? ' critical' : ratio > 2 ? ' warning' : '');
                
                document.getElementById('wait').textContent = data.supply_demand.average_wait_time_min.toFixed(1) + ' min';
                
                const surgeMult = data.supply_demand.surge_multiplier;
                document.getElementById('surge-mult').textContent = surgeMult.toFixed(2) + 'x';
                document.getElementById('surge-mult').className = 'multiplier-badge' + (surgeMult > 2.5 ? ' high' : surgeMult > 1.5 ? '' : ' normal');
                
                // Events & Competitor
                const eventType = data.event.event_type === 'none' ? 'No Events' : data.event.event_type.toUpperCase().replace(/_/g, ' ');
                document.getElementById('event-type').textContent = eventType;
                document.getElementById('event-type').className = 'metric-value' + (data.event.event_type !== 'none' ? ' warning' : '');
                
                document.getElementById('event-demand').textContent = data.event.demand_multiplier.toFixed(2) + 'x';
                document.getElementById('comp-surge').textContent = data.competitor.competitor_surge.toFixed(2) + 'x';
                
                const priceDelta = data.competitor.price_delta_percent * 100;
                const deltaText = priceDelta < 0 ? `${{Math.abs(priceDelta).toFixed(1)}}% CHEAPER ✓` : `${{priceDelta.toFixed(1)}}% HIGHER`;
                document.getElementById('price-delta').textContent = deltaText;
                document.getElementById('price-delta').className = 'metric-value' + (priceDelta < 0 ? '' : ' warning');
                
            }} catch (error) {{
                console.error('Error loading data:', error);
                alert('Failed to load city data. Please try again.');
            }}
        }}
    </script>
</body>
</html>
    """
    
    # Convert cities dict to JSON for JavaScript
    import json
    cities_json = json.dumps(INDIAN_CITIES)
    html_content = html_content.replace("{cities_json}", cities_json)
    
    return HTMLResponse(content=html_content)


@router.get("/states")
async def get_states() -> Dict[str, Any]:
    """Get list of available states."""
    return {
        "states": list(INDIAN_CITIES.keys()),
        "total": len(INDIAN_CITIES),
    }


@router.get("/cities/{state}")
async def get_cities_by_state(state: str) -> Dict[str, Any]:
    """Get cities for a specific state."""
    cities = INDIAN_CITIES.get(state, [])
    return {
        "state": state,
        "cities": cities,
        "total": len(cities),
    }
