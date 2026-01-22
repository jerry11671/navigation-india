import React, { useState, useEffect } from 'react';
import './RefundApprovalQueue.css';

const RefundApprovalQueue = () => {
  const [refunds, setRefunds] = useState([]);
  const [filter, setFilter] = useState('ALL');
  const [loading, setLoading] = useState(true);
  const [selectedRefund, setSelectedRefund] = useState(null);
  const [adminLevel, setAdminLevel] = useState(3); // Get from auth context
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    loadRefunds();
    // Refresh every 30 seconds
    const interval = setInterval(loadRefunds, 30000);
    return () => clearInterval(interval);
  }, [filter]);

  const loadRefunds = async () => {
    try {
      setLoading(true);
      const response = await fetch(`http://localhost:8055/support/refunds?status=${filter}`);
      const data = await response.json();
      setRefunds(data.refunds || []);
    } catch (error) {
      console.error('Failed to load refunds:', error);
    } finally {
      setLoading(false);
    }
  };

  const canApprove = (amount) => {
    if (adminLevel === 4) return true; // Level 4 can approve all
    if (adminLevel === 3 && amount >= 400 && amount <= 1000) return true;
    return false;
  };

  const getRefundColor = (amount) => {
    if (amount < 400) return '#10B981'; // Green - auto-approved
    if (amount <= 1000) return '#F59E0B'; // Yellow - Level 3
    return '#EF4444'; // Red - Level 4 required
  };

  const getRequiredLevel = (amount) => {
    if (amount < 400) return 'AUTO';
    if (amount <= 1000) return 'LEVEL 3';
    return 'LEVEL 4';
  };

  const handleApprove = async (refundId, amount) => {
    if (!canApprove(amount)) {
      alert(`You need Admin Level ${amount > 1000 ? 4 : 3} to approve this refund`);
      return;
    }

    if (!confirm(`Approve refund of ₹${amount.toFixed(2)}?`)) return;

    setActionLoading(true);
    try {
      const response = await fetch(`http://localhost:8055/support/refunds/${refundId}/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ admin_id: 1, admin_level: adminLevel })
      });

      if (response.ok) {
        alert('Refund approved successfully');
        loadRefunds();
        setSelectedRefund(null);
      } else {
        alert('Failed to approve refund');
      }
    } catch (error) {
      console.error('Approval error:', error);
      alert('Error approving refund');
    } finally {
      setActionLoading(false);
    }
  };

  const handleReject = async (refundId, amount) => {
    const reason = prompt('Enter rejection reason:');
    if (!reason) return;

    setActionLoading(true);
    try {
      const response = await fetch(`http://localhost:8055/support/refunds/${refundId}/reject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          admin_id: 1, 
          admin_level: adminLevel,
          rejection_reason: reason 
        })
      });

      if (response.ok) {
        alert('Refund rejected');
        loadRefunds();
        setSelectedRefund(null);
      } else {
        alert('Failed to reject refund');
      }
    } catch (error) {
      console.error('Rejection error:', error);
      alert('Error rejecting refund');
    } finally {
      setActionLoading(false);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleString('en-IN', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  return (
    <div className="refund-approval-container">
      <div className="refund-header">
        <h2>🎫 Refund Approval Queue</h2>
        <div className="admin-level-badge">Admin Level {adminLevel}</div>
      </div>

      <div className="refund-filters">
        <button 
          className={filter === 'ALL' ? 'active' : ''} 
          onClick={() => setFilter('ALL')}
        >
          All Requests
        </button>
        <button 
          className={filter === 'PENDING' ? 'active' : ''} 
          onClick={() => setFilter('PENDING')}
        >
          Pending ({refunds.filter(r => r.status === 'PENDING').length})
        </button>
        <button 
          className={filter === 'AUTO_APPROVED' ? 'active' : ''} 
          onClick={() => setFilter('AUTO_APPROVED')}
        >
          Auto-Approved
        </button>
        <button 
          className={filter === 'APPROVED' ? 'active' : ''} 
          onClick={() => setFilter('APPROVED')}
        >
          Approved
        </button>
        <button 
          className={filter === 'REJECTED' ? 'active' : ''} 
          onClick={() => setFilter('REJECTED')}
        >
          Rejected
        </button>
      </div>

      <div className="refund-legend">
        <div className="legend-item">
          <span className="color-box" style={{backgroundColor: '#10B981'}}></span>
          &lt; ₹400 (Auto)
        </div>
        <div className="legend-item">
          <span className="color-box" style={{backgroundColor: '#F59E0B'}}></span>
          ₹400-₹1,000 (Level 3)
        </div>
        <div className="legend-item">
          <span className="color-box" style={{backgroundColor: '#EF4444'}}></span>
          &gt; ₹1,000 (Level 4)
        </div>
      </div>

      {loading ? (
        <div className="loading">Loading refund requests...</div>
      ) : (
        <div className="refund-grid">
          {refunds.map(refund => (
            <div 
              key={refund.id} 
              className="refund-card"
              style={{borderLeft: `4px solid ${getRefundColor(refund.amount)}`}}
            >
              <div className="refund-card-header">
                <div className="refund-id">#{refund.request_id}</div>
                <div className="refund-amount" style={{color: getRefundColor(refund.amount)}}>
                  ₹{refund.amount.toFixed(2)}
                </div>
              </div>

              <div className="refund-card-body">
                <div className="refund-row">
                  <span className="label">Customer:</span>
                  <span className="value">ID {refund.customer_id}</span>
                </div>
                <div className="refund-row">
                  <span className="label">Type:</span>
                  <span className="value">{refund.refund_type}</span>
                </div>
                <div className="refund-row">
                  <span className="label">Required Level:</span>
                  <span className="value level-badge">{getRequiredLevel(refund.amount)}</span>
                </div>
                <div className="refund-row">
                  <span className="label">Submitted:</span>
                  <span className="value">{formatDate(refund.submitted_at)}</span>
                </div>
                <div className="refund-row">
                  <span className="label">Agent:</span>
                  <span className="value">Agent #{refund.submitted_by_agent_id}</span>
                </div>
                <div className="refund-row">
                  <span className="label">Status:</span>
                  <span className={`status-badge ${refund.status.toLowerCase()}`}>
                    {refund.status}
                  </span>
                </div>
                {refund.ml_risk_score > 0 && (
                  <div className="refund-row">
                    <span className="label">ML Risk:</span>
                    <span className="value" style={{color: refund.ml_risk_score > 0.7 ? '#EF4444' : '#10B981'}}>
                      {(refund.ml_risk_score * 100).toFixed(1)}%
                    </span>
                  </div>
                )}
              </div>

              <div className="refund-reason">
                <strong>Reason:</strong> {refund.reason}
              </div>

              {refund.status === 'PENDING' && (
                <div className="refund-actions">
                  <button 
                    className="btn-view"
                    onClick={() => setSelectedRefund(refund)}
                  >
                    View Details
                  </button>
                  {canApprove(refund.amount) && (
                    <>
                      <button 
                        className="btn-approve"
                        onClick={() => handleApprove(refund.id, refund.amount)}
                        disabled={actionLoading}
                      >
                        ✓ Approve
                      </button>
                      <button 
                        className="btn-reject"
                        onClick={() => handleReject(refund.id, refund.amount)}
                        disabled={actionLoading}
                      >
                        ✗ Reject
                      </button>
                    </>
                  )}
                  {!canApprove(refund.amount) && (
                    <div className="permission-warning">
                      Requires Admin Level {refund.amount > 1000 ? 4 : 3}
                    </div>
                  )}
                </div>
              )}

              {refund.status === 'APPROVED' && (
                <div className="refund-result approved">
                  ✓ Approved by Admin #{refund.approved_by_agent_id} on {formatDate(refund.approved_at)}
                </div>
              )}

              {refund.status === 'REJECTED' && (
                <div className="refund-result rejected">
                  ✗ Rejected: {refund.rejection_reason}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {selectedRefund && (
        <div className="modal-overlay" onClick={() => setSelectedRefund(null)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h3>Refund Request Details</h3>
              <button className="modal-close" onClick={() => setSelectedRefund(null)}>×</button>
            </div>
            <div className="modal-body">
              <div className="detail-row">
                <strong>Request ID:</strong> {selectedRefund.request_id}
              </div>
              <div className="detail-row">
                <strong>Amount:</strong> ₹{selectedRefund.amount.toFixed(2)}
              </div>
              <div className="detail-row">
                <strong>Customer ID:</strong> {selectedRefund.customer_id}
              </div>
              {selectedRefund.ride_id && (
                <div className="detail-row">
                  <strong>Ride ID:</strong> {selectedRefund.ride_id}
                </div>
              )}
              <div className="detail-row">
                <strong>Type:</strong> {selectedRefund.refund_type}
              </div>
              <div className="detail-row">
                <strong>Reason:</strong> {selectedRefund.reason}
              </div>
              {selectedRefund.evidence && (
                <div className="detail-row">
                  <strong>Evidence:</strong>
                  <pre>{JSON.stringify(selectedRefund.evidence, null, 2)}</pre>
                </div>
              )}
              {selectedRefund.fraud_flags && Object.keys(selectedRefund.fraud_flags).length > 0 && (
                <div className="detail-row fraud-alert">
                  <strong>⚠️ Fraud Flags:</strong>
                  <pre>{JSON.stringify(selectedRefund.fraud_flags, null, 2)}</pre>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default RefundApprovalQueue;
