import React, { useState, useEffect } from 'react';
import './GoldMembershipConfig.css';

const GoldMembershipConfig = () => {
  const [config, setConfig] = useState({
    base_price_per_vehicle: 250,
    expedite_fee_per_vehicle: 2500,
    renewal_fee_per_vehicle: 25,
    membership_duration_months: 6,
    auto_approve_days: 15,
    default_owner_commission_rate: 0,
    min_vehicles_required: 2
  });

  const [pendingApprovals, setPendingApprovals] = useState([]);
  const [activeMembers, setActiveMembers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    loadConfig();
    loadPendingApprovals();
    loadActiveMembers();
  }, []);

  const loadConfig = async () => {
    try {
      const response = await fetch('/api/fleet/gold-membership/pricing');
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
      }
    } catch (error) {
      console.error('Error loading config:', error);
    }
  };

  const loadPendingApprovals = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/fleet/admin/pending-approvals');
      if (response.ok) {
        const data = await response.json();
        setPendingApprovals(data.applications || []);
      }
    } catch (error) {
      console.error('Error loading pending approvals:', error);
    } finally {
      setLoading(false);
    }
  };

  const loadActiveMembers = async () => {
    try {
      const response = await fetch('/api/fleet/admin/active-members');
      if (response.ok) {
        const data = await response.json();
        setActiveMembers(data.members || []);
      }
    } catch (error) {
      console.error('Error loading active members:', error);
    }
  };

  const handleConfigChange = (field, value) => {
    setConfig(prev => ({
      ...prev,
      [field]: parseFloat(value) || 0
    }));
  };

  const saveConfig = async () => {
    setSaving(true);
    try {
      const response = await fetch('/api/fleet/admin/pricing-config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });

      if (response.ok) {
        alert('✅ Pricing configuration saved successfully');
        loadConfig();
      } else {
        alert('❌ Failed to save configuration');
      }
    } catch (error) {
      console.error('Error saving config:', error);
      alert('❌ Error saving configuration');
    } finally {
      setSaving(false);
    }
  };

  const approveMembership = async (membershipId) => {
    try {
      const response = await fetch(`/api/fleet/admin/approve-membership/${membershipId}`, {
        method: 'POST'
      });

      if (response.ok) {
        alert('✅ Membership approved');
        loadPendingApprovals();
        loadActiveMembers();
      } else {
        alert('❌ Failed to approve membership');
      }
    } catch (error) {
      console.error('Error approving membership:', error);
      alert('❌ Error approving membership');
    }
  };

  const rejectMembership = async (membershipId, reason) => {
    const rejectionReason = reason || prompt('Enter rejection reason:');
    if (!rejectionReason) return;

    try {
      const response = await fetch(`/api/fleet/admin/reject-membership/${membershipId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ reason: rejectionReason })
      });

      if (response.ok) {
        alert('✅ Membership rejected');
        loadPendingApprovals();
      } else {
        alert('❌ Failed to reject membership');
      }
    } catch (error) {
      console.error('Error rejecting membership:', error);
      alert('❌ Error rejecting membership');
    }
  };

  const runAutoApprovals = async () => {
    try {
      const response = await fetch('/api/fleet/gold-membership/admin/auto-approve', {
        method: 'POST'
      });

      if (response.ok) {
        const data = await response.json();
        alert(`✅ Auto-approved ${data.approved_count} memberships`);
        loadPendingApprovals();
        loadActiveMembers();
      }
    } catch (error) {
      console.error('Error running auto-approvals:', error);
    }
  };

  return (
    <div className="gold-membership-config">
      <div className="config-header">
        <h1>Gold Premium Membership Management</h1>
        <div className="header-actions">
          <button onClick={runAutoApprovals} className="btn-secondary">
            ⚡ Run Auto-Approvals
          </button>
        </div>
      </div>

      {/* Pricing Configuration */}
      <section className="config-section">
        <div className="section-header">
          <h2>💰 Pricing Configuration</h2>
          <span className="info-badge">Admin Level 3+ Only</span>
        </div>

        <div className="pricing-grid">
          <div className="pricing-card">
            <label>Base Price (per vehicle)</label>
            <div className="input-group">
              <span className="currency">₹</span>
              <input
                type="number"
                value={config.base_price_per_vehicle}
                onChange={(e) => handleConfigChange('base_price_per_vehicle', e.target.value)}
                min="0"
                step="10"
              />
            </div>
            <small>Initial 6-month membership fee per vehicle</small>
          </div>

          <div className="pricing-card">
            <label>Expedite Fee (per vehicle)</label>
            <div className="input-group">
              <span className="currency">₹</span>
              <input
                type="number"
                value={config.expedite_fee_per_vehicle}
                onChange={(e) => handleConfigChange('expedite_fee_per_vehicle', e.target.value)}
                min="0"
                step="100"
              />
            </div>
            <small>Same-day approval fee per vehicle</small>
          </div>

          <div className="pricing-card">
            <label>Renewal Fee (per vehicle)</label>
            <div className="input-group">
              <span className="currency">₹</span>
              <input
                type="number"
                value={config.renewal_fee_per_vehicle}
                onChange={(e) => handleConfigChange('renewal_fee_per_vehicle', e.target.value)}
                min="0"
                step="5"
              />
            </div>
            <small>6-month renewal fee per vehicle</small>
          </div>

          <div className="pricing-card">
            <label>Membership Duration</label>
            <div className="input-group">
              <input
                type="number"
                value={config.membership_duration_months}
                onChange={(e) => handleConfigChange('membership_duration_months', e.target.value)}
                min="1"
                max="12"
              />
              <span className="unit">months</span>
            </div>
            <small>Duration of each membership period</small>
          </div>

          <div className="pricing-card">
            <label>Auto-Approve Days</label>
            <div className="input-group">
              <input
                type="number"
                value={config.auto_approve_days}
                onChange={(e) => handleConfigChange('auto_approve_days', e.target.value)}
                min="1"
                max="30"
              />
              <span className="unit">days</span>
            </div>
            <small>Days before auto-approval (non-expedited)</small>
          </div>

          <div className="pricing-card">
            <label>Default Commission</label>
            <div className="input-group">
              <input
                type="number"
                value={config.default_owner_commission_rate * 100}
                onChange={(e) => handleConfigChange('default_owner_commission_rate', e.target.value / 100)}
                min="0"
                max="10"
                step="0.1"
              />
              <span className="unit">%</span>
            </div>
            <small>Default commission on owner earnings</small>
          </div>

          <div className="pricing-card">
            <label>Minimum Vehicles</label>
            <div className="input-group">
              <input
                type="number"
                value={config.min_vehicles_required}
                onChange={(e) => handleConfigChange('min_vehicles_required', e.target.value)}
                min="2"
                max="10"
              />
              <span className="unit">vehicles</span>
            </div>
            <small>Minimum vehicles to qualify</small>
          </div>

          <div className="pricing-card save-card">
            <button onClick={saveConfig} disabled={saving} className="btn-save">
              {saving ? '💾 Saving...' : '💾 Save Configuration'}
            </button>
          </div>
        </div>
      </section>

      {/* Pending Approvals */}
      <section className="config-section">
        <div className="section-header">
          <h2>⏳ Pending Approvals ({pendingApprovals.length})</h2>
          <button onClick={loadPendingApprovals} className="btn-refresh">
            🔄 Refresh
          </button>
        </div>

        {loading ? (
          <div className="loading">Loading...</div>
        ) : pendingApprovals.length === 0 ? (
          <div className="empty-state">No pending approvals</div>
        ) : (
          <div className="approvals-list">
            {pendingApprovals.map(app => (
              <div key={app.membership_id} className="approval-card">
                <div className="approval-header">
                  <div className="owner-info">
                    <strong>Owner ID:</strong> {app.owner_id}
                  </div>
                  <span className={`badge ${app.is_expedited ? 'badge-expedited' : 'badge-regular'}`}>
                    {app.is_expedited ? '⚡ EXPEDITED' : '⏱️ REGULAR'}
                  </span>
                </div>

                <div className="approval-details">
                  <div className="detail-row">
                    <span>Vehicles:</span>
                    <strong>{app.vehicle_count}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Amount Paid:</span>
                    <strong>₹{app.total_amount_paid}</strong>
                  </div>
                  <div className="detail-row">
                    <span>Applied:</span>
                    <span>{new Date(app.application_submitted_at).toLocaleDateString()}</span>
                  </div>
                  {!app.is_expedited && (
                    <div className="detail-row">
                      <span>Auto-Approve:</span>
                      <span>{new Date(app.auto_approve_date).toLocaleDateString()}</span>
                    </div>
                  )}
                </div>

                <div className="approval-actions">
                  <button
                    onClick={() => approveMembership(app.membership_id)}
                    className="btn-approve"
                  >
                    ✅ Approve
                  </button>
                  <button
                    onClick={() => rejectMembership(app.membership_id)}
                    className="btn-reject"
                  >
                    ❌ Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Active Members */}
      <section className="config-section">
        <div className="section-header">
          <h2>✅ Active Members ({activeMembers.length})</h2>
          <button onClick={loadActiveMembers} className="btn-refresh">
            🔄 Refresh
          </button>
        </div>

        <div className="members-table">
          <table>
            <thead>
              <tr>
                <th>Owner ID</th>
                <th>Vehicles</th>
                <th>Valid Until</th>
                <th>Commission</th>
                <th>Renewals</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {activeMembers.map(member => (
                <tr key={member.membership_id}>
                  <td>{member.owner_id.substring(0, 8)}...</td>
                  <td>{member.total_vehicles_registered}</td>
                  <td>{new Date(member.valid_until).toLocaleDateString()}</td>
                  <td>{(member.daily_commission_on_owner_earnings * 100).toFixed(2)}%</td>
                  <td>{member.renewal_count}</td>
                  <td>
                    <span className="status-badge status-active">ACTIVE</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};

export default GoldMembershipConfig;
