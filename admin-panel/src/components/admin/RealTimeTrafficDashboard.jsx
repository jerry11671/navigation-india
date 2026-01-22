/**
 * Real-Time Traffic Analysis Dashboard
 * State and city level metrics with simulation mode
 */

import React, { useState, useEffect } from 'react';
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';

const RealTimeTrafficDashboard = () => {
  const [mode, setMode] = useState('REAL');  // REAL or SIMULATION
  const [level, setLevel] = useState('CITY');  // CITY or STATE
  const [selectedRegion, setSelectedRegion] = useState('Mumbai');
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchMetrics();
    const interval = setInterval(fetchMetrics, 5000);  // Update every 5 seconds
    return () => clearInterval(interval);
  }, [mode, level, selectedRegion]);

  const fetchMetrics = async () => {
    try {
      const response = await fetch(
        `/api/v1/admin/traffic/metrics?level=${level}&region=${selectedRegion}&mode=${mode}`
      );
      const data = await response.json();
      
      setMetrics(data);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch metrics:', error);
      
      // Fallback to simulation mode if real data unavailable
      if (mode === 'REAL') {
        console.log('Real data unavailable, switching to simulation mode');
        setMode('SIMULATION');
      }
    }
  };

  const renderMetricCard = (title, value, unit, trend) => (
    <div className="metric-card">
      <div className="metric-title">{title}</div>
      <div className="metric-value">
        {value} <span className="metric-unit">{unit}</span>
      </div>
      {trend && (
        <div className={`metric-trend ${trend > 0 ? 'positive' : 'negative'}`}>
          {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
        </div>
      )}
      {mode === 'SIMULATION' && (
        <div className="simulation-badge">SIMULATION</div>
      )}
    </div>
  );

  if (loading) {
    return <div className="loading">Loading traffic data...</div>;
  }

  return (
    <div className="traffic-dashboard">
      {/* Header */}
      <div className="dashboard-header">
        <h1>Real-Time Traffic Analysis</h1>
        
        {/* Mode Toggle */}
        <div className="mode-toggle">
          <button
            className={mode === 'REAL' ? 'active' : ''}
            onClick={() => setMode('REAL')}
          >
            Real Data
          </button>
          <button
            className={mode === 'SIMULATION' ? 'active' : ''}
            onClick={() => setMode('SIMULATION')}
          >
            Simulation Mode
          </button>
        </div>
        
        {/* Level Toggle */}
        <div className="level-toggle">
          <button
            className={level === 'CITY' ? 'active' : ''}
            onClick={() => setLevel('CITY')}
          >
            City Level
          </button>
          <button
            className={level === 'STATE' ? 'active' : ''}
            onClick={() => setLevel('STATE')}
          >
            State Level
          </button>
        </div>
        
        {/* Region Selector */}
        <select
          value={selectedRegion}
          onChange={(e) => setSelectedRegion(e.target.value)}
          className="region-selector"
        >
          {level === 'CITY' ? (
            <>
              <option value="Mumbai">Mumbai</option>
              <option value="Delhi">Delhi</option>
              <option value="Bangalore">Bangalore</option>
              <option value="Pune">Pune</option>
            </>
          ) : (
            <>
              <option value="Maharashtra">Maharashtra</option>
              <option value="Delhi">Delhi</option>
              <option value="Karnataka">Karnataka</option>
              <option value="Tamil Nadu">Tamil Nadu</option>
            </>
          )}
        </select>
      </div>

      {/* Warning Banner for Simulation Mode */}
      {mode === 'SIMULATION' && (
        <div className="simulation-warning">
          ⚠️ SIMULATION MODE: Data shown is for testing only. 
          Not used for operational expenses or business decisions.
        </div>
      )}

      {/* Metrics Grid */}
      <div className="metrics-grid">
        {renderMetricCard('Active Rides', metrics?.active_rides || 0, 'rides', metrics?.rides_trend)}
        {renderMetricCard('Active Drivers', metrics?.active_drivers || 0, 'drivers', metrics?.drivers_trend)}
        {renderMetricCard('Avg Wait Time', metrics?.avg_wait_time || 0, 'min', metrics?.wait_trend)}
        {renderMetricCard('Completion Rate', metrics?.completion_rate || 0, '%', metrics?.completion_trend)}
        {renderMetricCard('Revenue (Hour)', metrics?.hourly_revenue || 0, '₹', metrics?.revenue_trend)}
        {renderMetricCard('Avg Fare', metrics?.avg_fare || 0, '₹', metrics?.fare_trend)}
      </div>

      {/* Charts */}
      <div className="charts-container">
        {/* Rides Over Time */}
        <div className="chart-card">
          <h3>Rides Over Time (Last 24 Hours)</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={metrics?.hourly_data || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="hour" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="rides" stroke="#8884d8" />
              <Line type="monotone" dataKey="drivers" stroke="#82ca9d" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Revenue by Vehicle Type */}
        <div className="chart-card">
          <h3>Revenue by Vehicle Type</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={metrics?.vehicle_breakdown || []}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="vehicle_type" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar dataKey="revenue" fill="#8884d8" />
              <Bar dataKey="rides" fill="#82ca9d" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Data Source Indicator */}
      <div className="data-source">
        Data Source: {mode === 'REAL' ? 'Live Production Data' : 'Simulated Test Data'}
        {mode === 'SIMULATION' && ' (Not used for financial calculations)'}
      </div>
    </div>
  );
};

export default RealTimeTrafficDashboard;
