/**
 * System Vitals Dashboard
 * Optimized single-view health monitoring for all services
 * 100% autonomous, agentic, self-healing
 * Maximum visibility, minimum complexity
 */
import React, { useState, useEffect } from 'react';
import './SystemVitals.css';

export default function SystemVitals() {
  const [vitals, setVitals] = useState(null);
  const [loading, setLoading] = useState(true);
  const [autoRefresh, setAutoRefresh] = useState(true);

  useEffect(() => {
    fetchVitals();
    
    if (autoRefresh) {
      const interval = setInterval(fetchVitals, 5000); // Every 5 seconds
      return () => clearInterval(interval);
    }
  }, [autoRefresh]);

  const fetchVitals = async () => {
    try {
      const res = await fetch('http://localhost:8090/vitals');
      const data = await res.json();
      setVitals(data);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch vitals:', error);
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="vitals-loading">
        <div className="pulse-ring"></div>
        <p>Loading System Vitals...</p>
      </div>
    );
  }

  const getHealthColor = (score) => {
    if (score >= 90) return '#10b981';
    if (score >= 70) return '#f59e0b';
    if (score >= 50) return '#ef4444';
    return '#7f1d1d';
  };

  const getStatusBadge = (status) => {
    const badges = {
      healthy: { color: '#10b981', icon: '✓', text: 'Healthy' },
      degraded: { color: '#f59e0b', icon: '⚠', text: 'Degraded' },
      down: { color: '#ef4444', icon: '✕', text: 'Down' },
      unknown: { color: '#6b7280', icon: '?', text: 'Unknown' }
    };
    return badges[status] || badges.unknown;
  };

  const categorizeServices = () => {
    if (!vitals?.services) return {};
    
    return {
      core: vitals.services.filter(s => 
        ['negotiator-engine', 'identity-service', 'fleet-service', 'subscription-service', 'communications-service', 'support-service'].includes(s.name)
      ),
      maps: vitals.services.filter(s => s.name.startsWith('navigate-maps') || s.name === 'tileserver-gl'),
      monitoring: vitals.services.filter(s => 
        ['monitoring-service', 'error-tracking-service'].includes(s.name)
      ),
      infrastructure: vitals.services.filter(s => 
        ['postgres', 'redis'].includes(s.name)
      )
    };
  };

  const categories = categorizeServices();

  return (
    <div className="system-vitals">
      {/* Header */}
      <div className="vitals-header">
        <div className="header-left">
          <h1>🏥 System Vitals</h1>
          <p className="subtitle">Real-time health monitoring • 100% autonomous</p>
        </div>
        <div className="header-right">
          <label className="auto-refresh">
            <input 
              type="checkbox" 
              checked={autoRefresh} 
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            Auto-refresh (5s)
          </label>
          <button onClick={fetchVitals} className="refresh-btn">🔄 Refresh</button>
        </div>
      </div>

      {/* Overall Health Score */}
      <div className="health-hero" style={{ borderColor: getHealthColor(vitals?.overall_health) }}>
        <div className="health-score-circle" style={{ borderColor: getHealthColor(vitals?.overall_health) }}>
          <div className="score-value" style={{ color: getHealthColor(vitals?.overall_health) }}>
            {vitals?.overall_health}
          </div>
          <div className="score-label">Health Score</div>
        </div>
        
        <div className="health-stats">
          <div className="stat">
            <div className="stat-value">{vitals?.summary?.healthy || 0}</div>
            <div className="stat-label">✓ Healthy</div>
          </div>
          <div className="stat">
            <div className="stat-value">{vitals?.summary?.degraded || 0}</div>
            <div className="stat-label">⚠ Degraded</div>
          </div>
          <div className="stat">
            <div className="stat-value">{vitals?.summary?.down || 0}</div>
            <div className="stat-label">✕ Down</div>
          </div>
          <div className="stat">
            <div className="stat-value">{vitals?.summary?.total_services || 0}</div>
            <div className="stat-label">Total Services</div>
          </div>
        </div>

        {vitals?.summary?.self_healing_active && (
          <div className="self-healing-alert">
            <span className="healing-icon">🤖</span>
            <span>Self-healing active • {vitals.summary.critical_failures} critical issue(s) being resolved</span>
          </div>
        )}
      </div>

      {/* Autonomous Summary */}
      {vitals?.autonomous && (
        <div className="autonomous-bar">
          <span className="auto-badge">🤖 AUTONOMOUS MODE</span>
          <span className="auto-stat">
            {vitals.autonomous.actions_24h} actions (24h)
          </span>
          <span className="auto-stat">
            {vitals.autonomous.success_rate.toFixed(1)}% success rate
          </span>
          <span className="auto-stat">
            {vitals.autonomous.active_predictions} active predictions
          </span>
        </div>
      )}

      {/* Service Categories */}
      <div className="services-grid">
        {/* Core Services */}
        <div className="service-category">
          <h3>⚡ Core Services</h3>
          <div className="service-list">
            {categories.core?.map(service => (
              <ServiceCard key={service.name} service={service} getStatusBadge={getStatusBadge} />
            ))}
          </div>
        </div>

        {/* Navigate Maps */}
        <div className="service-category">
          <h3>🗺️ Navigate Maps</h3>
          <div className="service-list">
            {categories.maps?.map(service => (
              <ServiceCard key={service.name} service={service} getStatusBadge={getStatusBadge} />
            ))}
          </div>
        </div>

        {/* Monitoring */}
        <div className="service-category">
          <h3>📊 Monitoring</h3>
          <div className="service-list">
            {categories.monitoring?.map(service => (
              <ServiceCard key={service.name} service={service} getStatusBadge={getStatusBadge} />
            ))}
          </div>
        </div>

        {/* Infrastructure */}
        <div className="service-category">
          <h3>🔧 Infrastructure</h3>
          <div className="service-list">
            {categories.infrastructure?.map(service => (
              <ServiceCard key={service.name} service={service} getStatusBadge={getStatusBadge} />
            ))}
          </div>
        </div>
      </div>

      {/* Last Updated */}
      <div className="vitals-footer">
        Last updated: {new Date(vitals?.timestamp).toLocaleString()} • 
        Autonomous mode: {vitals?.summary?.autonomous_mode === 'active' ? '✅ Active' : '❌ Disabled'}
      </div>
    </div>
  );
}

// Optimized Service Card Component
function ServiceCard({ service, getStatusBadge }) {
  const badge = getStatusBadge(service.status);
  
  return (
    <div className={`service-card ${service.status} ${service.critical ? 'critical' : ''}`}>
      <div className="service-header">
        <span className="service-name">{service.name}</span>
        {service.critical && <span className="critical-badge">CRITICAL</span>}
      </div>
      
      <div className="service-status">
        <span 
          className="status-badge" 
          style={{ 
            background: `${badge.color}20`, 
            color: badge.color,
            border: `1px solid ${badge.color}40`
          }}
        >
          {badge.icon} {badge.text}
        </span>
        <span className="health-score" style={{ color: badge.color }}>
          {service.health_score}%
        </span>
      </div>

      {service.response_time_ms !== null && (
        <div className="service-metrics">
          <span className="metric">⏱ {service.response_time_ms}ms</span>
        </div>
      )}

      {service.issues?.length > 0 && (
        <div className="service-issues">
          {service.issues.map((issue, idx) => (
            <div key={idx} className="issue">{issue}</div>
          ))}
        </div>
      )}

      {service.self_healing_active && (
        <div className="healing-indicator">
          <span className="healing-pulse"></span>
          Self-healing active
        </div>
      )}
    </div>
  );
}
