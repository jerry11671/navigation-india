/**
 * Custom Monitoring Dashboard - Replaces Grafana
 * Integrated in Admin Panel
 */
import React, { useState, useEffect } from 'react';
import {
  LineChart, Line, AreaChart, Area, BarChart, Bar,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import './MonitoringDashboard.css';

const MONITORING_API = process.env.REACT_APP_MONITORING_API || 'http://localhost:8090';

export default function MonitoringDashboard() {
  const [overview, setOverview] = useState({
    active_rides: 0,
    requests_per_minute: 0,
    error_rate_percent: 0,
    avg_response_time_ms: 0
  });
  
  const [servicesHealth, setServicesHealth] = useState([]);
  const [cpuData, setCpuData] = useState([]);
  const [memoryData, setMemoryData] = useState([]);
  const [requestsData, setRequestsData] = useState([]);
  const [selectedService, setSelectedService] = useState('all');
  const [refreshInterval, setRefreshInterval] = useState(30); // seconds

  useEffect(() => {
    fetchDashboardData();
    
    const interval = setInterval(() => {
      fetchDashboardData();
    }, refreshInterval * 1000);

    return () => clearInterval(interval);
  }, [refreshInterval, selectedService]);

  const fetchDashboardData = async () => {
    try {
      // Fetch overview
      const overviewRes = await fetch(`${MONITORING_API}/dashboard/overview`);
      const overviewData = await overviewRes.json();
      setOverview(overviewData);

      // Fetch service health
      const healthRes = await fetch(`${MONITORING_API}/services/health`);
      const healthData = await healthRes.json();
      setServicesHealth(healthData.services);

      // Fetch time-series data
      const cpuRes = await fetch(
        `${MONITORING_API}/metrics/timeseries?service=system&metric_name=cpu_percent&duration_minutes=60`
      );
      const cpuTimeSeries = await cpuRes.json();
      setCpuData(cpuTimeSeries.data);

      const memoryRes = await fetch(
        `${MONITORING_API}/metrics/timeseries?service=system&metric_name=memory_percent&duration_minutes=60`
      );
      const memoryTimeSeries = await memoryRes.json();
      setMemoryData(memoryTimeSeries.data);

      if (selectedService !== 'all') {
        const reqRes = await fetch(
          `${MONITORING_API}/metrics/timeseries?service=${selectedService}&metric_name=http_requests_total&duration_minutes=60&aggregation=sum`
        );
        const reqTimeSeries = await reqRes.json();
        setRequestsData(reqTimeSeries.data);
      }
    } catch (error) {
      console.error('Failed to fetch monitoring data:', error);
    }
  };

  const getHealthColor = (health) => {
    switch (health) {
      case 'healthy': return '#10b981';
      case 'degraded': return '#f59e0b';
      case 'down': return '#ef4444';
      default: return '#6b7280';
    }
  };

  const getHealthIcon = (health) => {
    switch (health) {
      case 'healthy': return '✓';
      case 'degraded': return '⚠';
      case 'down': return '✗';
      default: return '?';
    }
  };

  return (
    <div className="monitoring-dashboard">
      <div className="dashboard-header">
        <h1>System Monitoring</h1>
        <div className="header-controls">
          <select 
            value={refreshInterval} 
            onChange={(e) => setRefreshInterval(Number(e.target.value))}
            className="refresh-select"
          >
            <option value={10}>Refresh: 10s</option>
            <option value={30}>Refresh: 30s</option>
            <option value={60}>Refresh: 1min</option>
            <option value={300}>Refresh: 5min</option>
          </select>
          <button onClick={fetchDashboardData} className="refresh-btn">
            🔄 Refresh Now
          </button>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="metrics-grid">
        <MetricCard
          title="Active Rides"
          value={overview.active_rides}
          icon="🚗"
          color="#3b82f6"
        />
        <MetricCard
          title="Requests/Min"
          value={overview.requests_per_minute.toFixed(1)}
          icon="📊"
          color="#8b5cf6"
        />
        <MetricCard
          title="Error Rate"
          value={`${overview.error_rate_percent.toFixed(2)}%`}
          icon="⚠️"
          color={overview.error_rate_percent > 5 ? '#ef4444' : '#10b981'}
          warning={overview.error_rate_percent > 5}
        />
        <MetricCard
          title="Avg Response Time"
          value={`${overview.avg_response_time_ms.toFixed(0)}ms`}
          icon="⚡"
          color={overview.avg_response_time_ms > 500 ? '#f59e0b' : '#10b981'}
          warning={overview.avg_response_time_ms > 500}
        />
      </div>

      {/* Service Health */}
      <div className="section">
        <h2>Service Health</h2>
        <div className="services-grid">
          {servicesHealth.map(service => (
            <div 
              key={service.service} 
              className="service-card"
              style={{ borderLeft: `4px solid ${getHealthColor(service.health)}` }}
            >
              <div className="service-header">
                <span className="service-name">{service.service}</span>
                <span 
                  className="service-status"
                  style={{ color: getHealthColor(service.health) }}
                >
                  {getHealthIcon(service.health)} {service.health}
                </span>
              </div>
              <div className="service-metrics">
                {service.response_time_ms && (
                  <div className="service-metric">
                    <span className="metric-label">Response Time:</span>
                    <span className="metric-value">{service.response_time_ms.toFixed(0)}ms</span>
                  </div>
                )}
                {service.cpu_percent && (
                  <div className="service-metric">
                    <span className="metric-label">CPU:</span>
                    <span className="metric-value">{service.cpu_percent.toFixed(1)}%</span>
                  </div>
                )}
                {service.memory_percent && (
                  <div className="service-metric">
                    <span className="metric-label">Memory:</span>
                    <span className="metric-value">{service.memory_percent.toFixed(1)}%</span>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* CPU Chart */}
      <div className="section">
        <h2>System CPU Usage (Last Hour)</h2>
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={cpuData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis 
              dataKey="time" 
              tickFormatter={(time) => new Date(time).toLocaleTimeString()} 
            />
            <YAxis domain={[0, 100]} />
            <Tooltip 
              labelFormatter={(time) => new Date(time).toLocaleString()}
              formatter={(value) => [`${value.toFixed(1)}%`, 'CPU']}
            />
            <Area 
              type="monotone" 
              dataKey="value" 
              stroke="#3b82f6" 
              fill="#3b82f680" 
              name="CPU %" 
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Memory Chart */}
      <div className="section">
        <h2>System Memory Usage (Last Hour)</h2>
        <ResponsiveContainer width="100%" height={300}>
          <AreaChart data={memoryData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis 
              dataKey="time" 
              tickFormatter={(time) => new Date(time).toLocaleTimeString()} 
            />
            <YAxis domain={[0, 100]} />
            <Tooltip 
              labelFormatter={(time) => new Date(time).toLocaleString()}
              formatter={(value) => [`${value.toFixed(1)}%`, 'Memory']}
            />
            <Area 
              type="monotone" 
              dataKey="value" 
              stroke="#8b5cf6" 
              fill="#8b5cf680" 
              name="Memory %" 
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Service-specific metrics */}
      {selectedService !== 'all' && requestsData.length > 0 && (
        <div className="section">
          <h2>HTTP Requests - {selectedService} (Last Hour)</h2>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={requestsData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="time" 
                tickFormatter={(time) => new Date(time).toLocaleTimeString()} 
              />
              <YAxis />
              <Tooltip 
                labelFormatter={(time) => new Date(time).toLocaleString()}
                formatter={(value) => [value, 'Requests']}
              />
              <Bar dataKey="value" fill="#10b981" name="Requests" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

function MetricCard({ title, value, icon, color, warning }) {
  return (
    <div className={`metric-card ${warning ? 'warning' : ''}`}>
      <div className="metric-icon" style={{ color }}>
        {icon}
      </div>
      <div className="metric-content">
        <div className="metric-title">{title}</div>
        <div className="metric-value" style={{ color }}>
          {value}
        </div>
      </div>
    </div>
  );
}
