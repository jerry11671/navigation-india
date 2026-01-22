/**
 * Custom Error Tracking Dashboard - Replaces Sentry
 * Integrated in Admin Panel
 */
import React, { useState, useEffect } from 'react';
import './ErrorTrackingDashboard.css';

const ERROR_API = process.env.REACT_APP_ERROR_TRACKING_API || 'http://localhost:8091';

export default function ErrorTrackingDashboard() {
  const [summary, setSummary] = useState({
    total_open_errors: 0,
    critical_errors: 0,
    errors_last_hour: 0,
    top_errors: []
  });
  
  const [errors, setErrors] = useState([]);
  const [selectedError, setSelectedError] = useState(null);
  const [statusFilter, setStatusFilter] = useState('open');
  const [serviceFilter, setServiceFilter] = useState('all');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchErrorSummary();
    fetchErrors();
    
    const interval = setInterval(() => {
      fetchErrorSummary();
      fetchErrors();
    }, 30000); // Refresh every 30 seconds

    return () => clearInterval(interval);
  }, [statusFilter, serviceFilter]);

  const fetchErrorSummary = async () => {
    try {
      const res = await fetch(`${ERROR_API}/errors/summary`);
      const data = await res.json();
      setSummary(data);
    } catch (error) {
      console.error('Failed to fetch error summary:', error);
    }
  };

  const fetchErrors = async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams({
        status: statusFilter,
        limit: 50
      });
      
      if (serviceFilter !== 'all') {
        params.append('service', serviceFilter);
      }
      
      const res = await fetch(`${ERROR_API}/errors/list?${params}`);
      const data = await res.json();
      setErrors(data.errors);
    } catch (error) {
      console.error('Failed to fetch errors:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchErrorDetail = async (errorId) => {
    try {
      const res = await fetch(`${ERROR_API}/errors/${errorId}`);
      const data = await res.json();
      setSelectedError(data);
    } catch (error) {
      console.error('Failed to fetch error detail:', error);
    }
  };

  const updateErrorStatus = async (errorId, status) => {
    try {
      const res = await fetch(`${ERROR_API}/errors/${errorId}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          status,
          resolved_by: 1 // TODO: Get from auth context
        })
      });
      
      if (res.ok) {
        fetchErrors();
        fetchErrorSummary();
        setSelectedError(null);
      }
    } catch (error) {
      console.error('Failed to update error:', error);
    }
  };

  const getErrorTypeColor = (errorType) => {
    if (errorType.includes('CRITICAL') || errorType.includes('Payment')) {
      return '#ef4444';
    }
    if (errorType.includes('Database') || errorType.includes('Connection')) {
      return '#f59e0b';
    }
    return '#6b7280';
  };

  return (
    <div className="error-tracking-dashboard">
      <div className="dashboard-header">
        <h1>Error Tracking</h1>
        <button onClick={() => { fetchErrors(); fetchErrorSummary(); }} className="refresh-btn">
          🔄 Refresh
        </button>
      </div>

      {/* Summary Cards */}
      <div className="error-summary-grid">
        <div className="summary-card">
          <div className="summary-icon" style={{ color: '#ef4444' }}>⚠️</div>
          <div className="summary-content">
            <div className="summary-label">Total Open Errors</div>
            <div className="summary-value">{summary.total_open_errors}</div>
          </div>
        </div>
        
        <div className="summary-card critical">
          <div className="summary-icon" style={{ color: '#dc2626' }}>🚨</div>
          <div className="summary-content">
            <div className="summary-label">Critical Errors</div>
            <div className="summary-value">{summary.critical_errors}</div>
          </div>
        </div>
        
        <div className="summary-card">
          <div className="summary-icon" style={{ color: '#f59e0b' }}>⏱️</div>
          <div className="summary-content">
            <div className="summary-label">Last Hour</div>
            <div className="summary-value">{summary.errors_last_hour}</div>
          </div>
        </div>
      </div>

      {/* Top Errors */}
      {summary.top_errors.length > 0 && (
        <div className="section">
          <h2>Top Errors by Occurrence</h2>
          <div className="top-errors-list">
            {summary.top_errors.map((err, idx) => (
              <div key={idx} className="top-error-item">
                <div className="top-error-rank">#{idx + 1}</div>
                <div className="top-error-info">
                  <div className="top-error-service">{err.service}</div>
                  <div className="top-error-type" style={{ color: getErrorTypeColor(err.error_type) }}>
                    {err.error_type}
                  </div>
                </div>
                <div className="top-error-count">
                  {err.total_count} occurrences
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="filters-bar">
        <div className="filter-group">
          <label>Status:</label>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="open">Open</option>
            <option value="resolved">Resolved</option>
            <option value="ignored">Ignored</option>
          </select>
        </div>
        
        <div className="filter-group">
          <label>Service:</label>
          <select value={serviceFilter} onChange={(e) => setServiceFilter(e.target.value)}>
            <option value="all">All Services</option>
            <option value="negotiator-engine">Negotiator Engine</option>
            <option value="identity-service">Identity Service</option>
            <option value="fleet-service">Fleet Service</option>
            <option value="compliance-service">Compliance Service</option>
            <option value="communications-service">Communications Service</option>
            <option value="support-service">Support Service</option>
          </select>
        </div>
      </div>

      {/* Errors List */}
      <div className="section">
        <h2>Errors ({errors.length})</h2>
        
        {loading ? (
          <div className="loading">Loading errors...</div>
        ) : errors.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">✓</div>
            <div className="empty-text">No {statusFilter} errors found</div>
          </div>
        ) : (
          <div className="errors-table">
            <table>
              <thead>
                <tr>
                  <th>Service</th>
                  <th>Error Type</th>
                  <th>Message</th>
                  <th>Count</th>
                  <th>First Seen</th>
                  <th>Last Seen</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {errors.map(error => (
                  <tr key={error.id}>
                    <td>
                      <span className="service-badge">{error.service}</span>
                    </td>
                    <td>
                      <span 
                        className="error-type-badge"
                        style={{ background: getErrorTypeColor(error.error_type) + '20', color: getErrorTypeColor(error.error_type) }}
                      >
                        {error.error_type}
                      </span>
                    </td>
                    <td className="error-message">
                      {error.message.substring(0, 100)}
                      {error.message.length > 100 && '...'}
                    </td>
                    <td className="error-count">{error.count}</td>
                    <td className="error-time">
                      {new Date(error.first_seen).toLocaleDateString()}
                    </td>
                    <td className="error-time">
                      {new Date(error.last_seen).toLocaleString()}
                    </td>
                    <td>
                      <button 
                        className="btn-view"
                        onClick={() => fetchErrorDetail(error.id)}
                      >
                        View
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Error Detail Modal */}
      {selectedError && (
        <div className="modal-overlay" onClick={() => setSelectedError(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>Error Details</h2>
              <button className="modal-close" onClick={() => setSelectedError(null)}>×</button>
            </div>
            
            <div className="modal-body">
              <div className="detail-row">
                <span className="detail-label">Service:</span>
                <span className="detail-value">{selectedError.service}</span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">Error Type:</span>
                <span 
                  className="detail-value error-type-badge"
                  style={{ background: getErrorTypeColor(selectedError.error_type) + '20', color: getErrorTypeColor(selectedError.error_type) }}
                >
                  {selectedError.error_type}
                </span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">Message:</span>
                <span className="detail-value">{selectedError.message}</span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">Occurrences:</span>
                <span className="detail-value">{selectedError.count}</span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">First Seen:</span>
                <span className="detail-value">{new Date(selectedError.first_seen).toLocaleString()}</span>
              </div>
              
              <div className="detail-row">
                <span className="detail-label">Last Seen:</span>
                <span className="detail-value">{new Date(selectedError.last_seen).toLocaleString()}</span>
              </div>
              
              {selectedError.user_id && (
                <div className="detail-row">
                  <span className="detail-label">User ID:</span>
                  <span className="detail-value">{selectedError.user_id}</span>
                </div>
              )}
              
              {selectedError.stack_trace && (
                <div className="detail-section">
                  <span className="detail-label">Stack Trace:</span>
                  <pre className="stack-trace">{selectedError.stack_trace}</pre>
                </div>
              )}
              
              {selectedError.context && Object.keys(selectedError.context).length > 0 && (
                <div className="detail-section">
                  <span className="detail-label">Context:</span>
                  <pre className="context-json">{JSON.stringify(selectedError.context, null, 2)}</pre>
                </div>
              )}
            </div>
            
            <div className="modal-footer">
              {selectedError.status === 'open' && (
                <>
                  <button 
                    className="btn-resolve"
                    onClick={() => updateErrorStatus(selectedError.id, 'resolved')}
                  >
                    ✓ Mark as Resolved
                  </button>
                  <button 
                    className="btn-ignore"
                    onClick={() => updateErrorStatus(selectedError.id, 'ignored')}
                  >
                    🔕 Ignore
                  </button>
                </>
              )}
              {selectedError.status !== 'open' && (
                <button 
                  className="btn-reopen"
                  onClick={() => updateErrorStatus(selectedError.id, 'open')}
                >
                  ↺ Reopen
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
