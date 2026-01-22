/**
 * Autonomous Intelligence Dashboard
 * 100% Autonomous | 100% Agentic | Zero-Touch Operations
 * Displays ML predictions, self-healing actions, and learned patterns
 */
import React, { useState, useEffect } from 'react';
import {
  LineChart, Line, AreaChart, Area, BarChart, Bar, PieChart, Pie, Cell,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import './AutonomousDashboard.css';

const MONITORING_API = process.env.REACT_APP_MONITORING_API || 'http://localhost:8090';

export default function AutonomousDashboard() {
  const [summary, setSummary] = useState({
    total_actions_24h: 0,
    successful_actions: 0,
    failed_actions: 0,
    success_rate: 0,
    health_score: 0,
    active_predictions: 0,
    models_trained: 0
  });
  
  const [recentActions, setRecentActions] = useState([]);
  const [predictions, setPredictions] = useState([]);
  const [learnedPatterns, setLearnedPatterns] = useState([]);
  const [anomalies, setAnomalies] = useState([]);
  const [autoRefresh, setAutoRefresh] = useState(true);

  useEffect(() => {
    fetchAllData();
    
    if (autoRefresh) {
      const interval = setInterval(() => {
        fetchAllData();
      }, 15000); // Refresh every 15 seconds

      return () => clearInterval(interval);
    }
  }, [autoRefresh]);

  const fetchAllData = async () => {
    try {
      const [summaryRes, actionsRes, predictionsRes, patternsRes, anomaliesRes] = await Promise.all([
        fetch(`${MONITORING_API}/autonomous/summary`),
        fetch(`${MONITORING_API}/autonomous/actions?limit=20`),
        fetch(`${MONITORING_API}/autonomous/predictions`),
        fetch(`${MONITORING_API}/autonomous/patterns`),
        fetch(`${MONITORING_API}/autonomous/anomalies?limit=10`)
      ]);

      const summaryData = await summaryRes.json();
      const actionsData = await actionsRes.json();
      const predictionsData = await predictionsRes.json();
      const patternsData = await patternsRes.json();
      const anomaliesData = await anomaliesRes.json();

      setSummary(summaryData);
      setRecentActions(actionsData.actions || []);
      setPredictions(predictionsData.predictions || []);
      setLearnedPatterns(patternsData.patterns || []);
      setAnomalies(anomaliesData.anomalies || []);
    } catch (error) {
      console.error('Failed to fetch autonomous data:', error);
    }
  };

  const getHealthScoreColor = (score) => {
    if (score >= 95) return '#10b981';
    if (score >= 85) return '#3b82f6';
    if (score >= 70) return '#f59e0b';
    return '#ef4444';
  };

  const getActionIcon = (issueType) => {
    const icons = {
      'high_cpu': '🔥',
      'high_memory': '💾',
      'high_error_rate': '⚠️',
      'service_down': '🔴',
      'capacity_warning': '📈',
      'anomaly_detected': '🤖'
    };
    return icons[issueType] || '🔧';
  };

  const formatTimestamp = (timestamp) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffMins < 1440) return `${Math.floor(diffMins / 60)}h ago`;
    return date.toLocaleDateString();
  };

  return (
    <div className="autonomous-dashboard">
      <div className="dashboard-header">
        <div className="header-left">
          <h1>🤖 Autonomous Intelligence</h1>
          <div className="subtitle">Self-Healing | Predictive | Learning</div>
        </div>
        <div className="header-controls">
          <label className="auto-refresh-toggle">
            <input
              type="checkbox"
              checked={autoRefresh}
              onChange={(e) => setAutoRefresh(e.target.checked)}
            />
            <span>Auto-refresh (15s)</span>
          </label>
          <button onClick={fetchAllData} className="refresh-btn">
            🔄 Refresh Now
          </button>
        </div>
      </div>

      {/* Health Score Banner */}
      <div 
        className="health-score-banner"
        style={{ 
          background: `linear-gradient(135deg, ${getHealthScoreColor(summary.health_score)}20, ${getHealthScoreColor(summary.health_score)}40)`
        }}
      >
        <div className="health-score-content">
          <div className="health-score-main">
            <div className="health-score-circle" style={{ borderColor: getHealthScoreColor(summary.health_score) }}>
              <span className="health-score-value" style={{ color: getHealthScoreColor(summary.health_score) }}>
                {summary.health_score}
              </span>
              <span className="health-score-label">System Health</span>
            </div>
          </div>
          <div className="health-score-stats">
            <div className="stat-item">
              <span className="stat-value">{summary.total_actions_24h}</span>
              <span className="stat-label">Actions (24h)</span>
            </div>
            <div className="stat-item">
              <span className="stat-value">{summary.success_rate.toFixed(1)}%</span>
              <span className="stat-label">Success Rate</span>
            </div>
            <div className="stat-item">
              <span className="stat-value">{summary.active_predictions}</span>
              <span className="stat-label">Active Predictions</span>
            </div>
            <div className="stat-item">
              <span className="stat-value">{summary.models_trained}</span>
              <span className="stat-label">ML Models Active</span>
            </div>
          </div>
        </div>
      </div>

      {/* Active Predictions */}
      {predictions.length > 0 && (
        <div className="section urgent">
          <div className="section-header">
            <h2>⚡ Predictive Alerts</h2>
            <span className="badge urgent">{predictions.length} Active</span>
          </div>
          <div className="predictions-grid">
            {predictions.map((pred, idx) => (
              <div key={idx} className="prediction-card">
                <div className="prediction-header">
                  <span className="prediction-service">{pred.service}</span>
                  <span className="prediction-time urgent">
                    {pred.minutes_until_critical}m until critical
                  </span>
                </div>
                <div className="prediction-body">
                  <div className="prediction-metric">{pred.metric}</div>
                  <div className="prediction-progress">
                    <div 
                      className="progress-bar"
                      style={{ 
                        width: `${(pred.current_value / pred.threshold) * 100}%`,
                        background: pred.minutes_until_critical < 30 ? '#ef4444' : '#f59e0b'
                      }}
                    ></div>
                  </div>
                  <div className="prediction-values">
                    <span>Current: {pred.current_value.toFixed(1)}%</span>
                    <span>Threshold: {pred.threshold}%</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent Autonomous Actions */}
      <div className="section">
        <div className="section-header">
          <h2>🔧 Self-Healing Actions</h2>
          <span className="badge">{recentActions.length} Recent</span>
        </div>
        <div className="actions-timeline">
          {recentActions.map((action) => (
            <div key={action.id} className={`action-item ${action.success ? 'success' : 'failed'}`}>
              <div className="action-icon">
                {getActionIcon(action.issue_type)}
              </div>
              <div className="action-content">
                <div className="action-header">
                  <span className="action-service">{action.service}</span>
                  <span className="action-time">{formatTimestamp(action.timestamp)}</span>
                </div>
                <div className="action-details">
                  <div className="action-issue">{action.issue_type.replace(/_/g, ' ')}</div>
                  <div className="action-taken">
                    {action.action_taken || 'Analyzing...'}
                  </div>
                </div>
                <div className="action-footer">
                  <span className={`action-status ${action.success ? 'success' : 'failed'}`}>
                    {action.success ? '✓ Success' : '✗ Failed'}
                  </span>
                  <span className="action-confidence">
                    Confidence: {(action.confidence * 100).toFixed(0)}%
                  </span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Learned Patterns */}
      <div className="section">
        <div className="section-header">
          <h2>🧠 Learned Patterns</h2>
          <span className="info-text">AI learns from historical incidents</span>
        </div>
        <div className="patterns-grid">
          {learnedPatterns.slice(0, 8).map((pattern, idx) => (
            <div key={idx} className="pattern-card">
              <div className="pattern-header">
                <span className="pattern-rank">#{idx + 1}</span>
                <span className="pattern-confidence">
                  {pattern.confidence.toFixed(0)}% confidence
                </span>
              </div>
              <div className="pattern-body">
                <div className="pattern-name">{pattern.pattern}</div>
                <div className="pattern-frequency">
                  Occurred {pattern.frequency} times
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Anomaly Detection */}
      {anomalies.length > 0 && (
        <div className="section">
          <div className="section-header">
            <h2>🎯 Anomaly Detection</h2>
            <span className="badge">{anomalies.length} Detected</span>
          </div>
          <div className="anomalies-list">
            {anomalies.map((anomaly, idx) => (
              <div key={idx} className="anomaly-item">
                <div className="anomaly-service">{anomaly.service}</div>
                <div className="anomaly-score">
                  <div className="score-label">Anomaly Score</div>
                  <div className="score-value" style={{ 
                    color: Math.abs(anomaly.anomaly_score) > 0.7 ? '#ef4444' : '#f59e0b' 
                  }}>
                    {Math.abs(anomaly.anomaly_score).toFixed(3)}
                  </div>
                </div>
                <div className="anomaly-confidence">
                  {(anomaly.confidence * 100).toFixed(0)}% confidence
                </div>
                <div className="anomaly-status">
                  {anomaly.remediation_triggered ? '🔧 Remediated' : '👁️ Monitoring'}
                </div>
                <div className="anomaly-time">
                  {formatTimestamp(anomaly.timestamp)}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* System Intelligence Metrics */}
      <div className="intelligence-footer">
        <div className="footer-stat">
          <span className="footer-icon">🤖</span>
          <span className="footer-text">100% Autonomous Operations</span>
        </div>
        <div className="footer-stat">
          <span className="footer-icon">⚡</span>
          <span className="footer-text">Real-time ML Predictions</span>
        </div>
        <div className="footer-stat">
          <span className="footer-icon">🔧</span>
          <span className="footer-text">Self-Healing Enabled</span>
        </div>
        <div className="footer-stat">
          <span className="footer-icon">🧠</span>
          <span className="footer-text">Pattern Learning Active</span>
        </div>
      </div>
    </div>
  );
}
