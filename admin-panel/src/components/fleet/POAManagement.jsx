import React, { useState, useEffect } from 'react';
import './POAManagement.css';

const POAManagement = () => {
  const [delegations, setDelegations] = useState([]);
  const [filter, setFilter] = useState('ALL');
  const [loading, setLoading] = useState(false);
  const [selectedDelegation, setSelectedDelegation] = useState(null);
  const [auditTrail, setAuditTrail] = useState([]);
  const [showAuditModal, setShowAuditModal] = useState(false);

  const statusFilters = ['ALL', 'PROPOSED', 'ACTIVE', 'COMPLETED', 'CANCELLED', 'REJECTED', 'EXPIRED'];

  useEffect(() => {
    loadDelegations();
  }, [filter]);

  const loadDelegations = async () => {
    setLoading(true);
    try {
      const url = filter === 'ALL' 
        ? '/api/fleet/admin/delegations'
        : `/api/fleet/admin/delegations?status=${filter}`;
      
      const response = await fetch(url);
      if (response.ok) {
        const data = await response.json();
        setDelegations(data.delegations || []);
      }
    } catch (error) {
      console.error('Error loading delegations:', error);
    } finally {
      setLoading(false);
    }
  };

  const viewAuditTrail = async (poaId, requesterId) => {
    try {
      const response = await fetch(
        `/api/fleet/power-of-attorney/audit-trail/${poaId}?requester_id=${requesterId}`
      );
      
      if (response.ok) {
        const data = await response.json();
        setAuditTrail(data);
        setShowAuditModal(true);
      } else {
        alert('❌ Failed to load audit trail');
      }
    } catch (error) {
      console.error('Error loading audit trail:', error);
      alert('❌ Error loading audit trail');
    }
  };

  const approveDelegation = async (poaId) => {
    if (!confirm('Approve this delegation?')) return;

    try {
      const response = await fetch(`/api/fleet/admin/approve-delegation/${poaId}`, {
        method: 'POST'
      });

      if (response.ok) {
        alert('✅ Delegation approved');
        loadDelegations();
      } else {
        alert('❌ Failed to approve delegation');
      }
    } catch (error) {
      console.error('Error approving delegation:', error);
    }
  };

  const cancelDelegation = async (poaId) => {
    const reason = prompt('Enter cancellation reason:');
    if (!reason) return;

    try {
      const response = await fetch('/api/fleet/power-of-attorney/cancel', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          poa_id: poaId,
          cancelled_by_id: 'ADMIN',
          cancelled_by_type: 'ADMIN',
          cancellation_reason: reason
        })
      });

      if (response.ok) {
        alert('✅ Delegation cancelled');
        loadDelegations();
      } else {
        alert('❌ Failed to cancel delegation');
      }
    } catch (error) {
      console.error('Error cancelling delegation:', error);
    }
  };

  const getStatusBadgeClass = (status) => {
    const statusMap = {
      'PROPOSED': 'status-proposed',
      'ACTIVE': 'status-active',
      'COMPLETED': 'status-completed',
      'CANCELLED': 'status-cancelled',
      'REJECTED': 'status-rejected',
      'EXPIRED': 'status-expired'
    };
    return statusMap[status] || 'status-default';
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString('en-IN', {
      dateStyle: 'medium',
      timeStyle: 'short'
    });
  };

  return (
    <div className="poa-management">
      <div className="poa-header">
        <h1>Power of Attorney Management</h1>
        <div className="header-stats">
          <div className="stat-card">
            <span className="stat-value">{delegations.filter(d => d.status === 'ACTIVE').length}</span>
            <span className="stat-label">Active</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{delegations.filter(d => d.status === 'PROPOSED').length}</span>
            <span className="stat-label">Pending</span>
          </div>
          <div className="stat-card">
            <span className="stat-value">{delegations.length}</span>
            <span className="stat-label">Total</span>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="filters-section">
        <div className="filter-tabs">
          {statusFilters.map(status => (
            <button
              key={status}
              className={`filter-tab ${filter === status ? 'active' : ''}`}
              onClick={() => setFilter(status)}
            >
              {status}
            </button>
          ))}
        </div>
        <button onClick={loadDelegations} className="btn-refresh">
          🔄 Refresh
        </button>
      </div>

      {/* Delegations List */}
      {loading ? (
        <div className="loading">Loading delegations...</div>
      ) : delegations.length === 0 ? (
        <div className="empty-state">
          <p>No delegations found for filter: {filter}</p>
        </div>
      ) : (
        <div className="delegations-grid">
          {delegations.map(delegation => (
            <div key={delegation.poa_id} className="delegation-card">
              <div className="card-header">
                <div className="delegation-id">
                  POA: {delegation.poa_id.substring(0, 8)}...
                </div>
                <span className={`status-badge ${getStatusBadgeClass(delegation.status)}`}>
                  {delegation.status}
                </span>
              </div>

              <div className="card-body">
                <div className="info-grid">
                  <div className="info-item">
                    <label>Owner</label>
                    <span>{delegation.owner_id.substring(0, 12)}...</span>
                  </div>
                  <div className="info-item">
                    <label>Driver</label>
                    <span>{delegation.driver_id.substring(0, 12)}...</span>
                  </div>
                  <div className="info-item">
                    <label>Vehicle</label>
                    <span>{delegation.vehicle_id.substring(0, 12)}...</span>
                  </div>
                  <div className="info-item">
                    <label>Registration</label>
                    <span className="vehicle-reg">{delegation.vehicle_registration || 'N/A'}</span>
                  </div>
                </div>

                <div className="time-window">
                  <div className="time-item">
                    <label>Start</label>
                    <span>{formatDate(delegation.delegation_start)}</span>
                  </div>
                  <div className="time-divider">→</div>
                  <div className="time-item">
                    <label>End</label>
                    <span>{formatDate(delegation.delegation_end)}</span>
                  </div>
                </div>

                {delegation.driver_acceptance_status && (
                  <div className="acceptance-status">
                    <label>Driver Status:</label>
                    <span className={`acceptance-badge acceptance-${delegation.driver_acceptance_status.toLowerCase()}`}>
                      {delegation.driver_acceptance_status}
                    </span>
                  </div>
                )}

                {delegation.requires_admin_approval && (
                  <div className="alert-warning">
                    ⚠️ Requires Admin Approval (Suspicious Activity Detected)
                  </div>
                )}
              </div>

              <div className="card-actions">
                <button
                  onClick={() => viewAuditTrail(delegation.poa_id, 'ADMIN')}
                  className="btn-action btn-audit"
                >
                  📋 Audit Trail
                </button>

                {delegation.requires_admin_approval && delegation.status === 'PROPOSED' && (
                  <button
                    onClick={() => approveDelegation(delegation.poa_id)}
                    className="btn-action btn-approve"
                  >
                    ✅ Approve
                  </button>
                )}

                {delegation.status === 'ACTIVE' && (
                  <button
                    onClick={() => cancelDelegation(delegation.poa_id)}
                    className="btn-action btn-cancel"
                  >
                    🚫 Cancel
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Audit Trail Modal */}
      {showAuditModal && (
        <div className="modal-overlay" onClick={() => setShowAuditModal(false)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>7-Year Audit Trail</h2>
              <button onClick={() => setShowAuditModal(false)} className="btn-close">
                ✕
              </button>
            </div>

            <div className="modal-body">
              {auditTrail.length === 0 ? (
                <p>No audit entries found</p>
              ) : (
                <div className="audit-timeline">
                  {auditTrail.map((entry, index) => (
                    <div key={entry.event_id} className="audit-entry">
                      <div className="audit-marker"></div>
                      <div className="audit-content">
                        <div className="audit-header">
                          <strong className="event-type">{entry.event_type}</strong>
                          <span className="event-time">{formatDate(entry.timestamp)}</span>
                        </div>
                        <div className="audit-details">
                          <div className="detail-row">
                            <span>Actor:</span>
                            <span>{entry.actor_type} ({entry.actor_id.substring(0, 8)}...)</span>
                          </div>
                          {entry.ip_address && (
                            <div className="detail-row">
                              <span>IP Address:</span>
                              <span>{entry.ip_address}</span>
                            </div>
                          )}
                          {entry.device_fingerprint && (
                            <div className="detail-row">
                              <span>Device:</span>
                              <span className="fingerprint">{entry.device_fingerprint.substring(0, 16)}...</span>
                            </div>
                          )}
                          {entry.event_data && Object.keys(entry.event_data).length > 0 && (
                            <div className="detail-row">
                              <span>Data:</span>
                              <pre className="event-data">{JSON.stringify(entry.event_data, null, 2)}</pre>
                            </div>
                          )}
                          <div className="detail-row retention-info">
                            <span>Retention Until:</span>
                            <span>{new Date(entry.retention_until).toLocaleDateString()}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="modal-footer">
              <button onClick={() => setShowAuditModal(false)} className="btn-secondary">
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default POAManagement;
