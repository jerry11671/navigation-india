import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardContent, CardTitle } from '../ui/card';
import { Alert, AlertDescription } from '../ui/alert';
import './StateLicenseConfig.css';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000';

const StateLicenseConfig = () => {
  const [licenses, setLicenses] = useState([]);
  const [selectedState, setSelectedState] = useState(null);
  const [formData, setFormData] = useState({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const INDIAN_STATES = [
    { key: 'delhi', name: 'Delhi NCT', icon: '🏛️' },
    { key: 'maharashtra', name: 'Maharashtra', icon: '🌆' },
    { key: 'karnataka', name: 'Karnataka', icon: '🌳' },
    { key: 'tamil_nadu', name: 'Tamil Nadu', icon: '🏖️' },
    { key: 'telangana', name: 'Telangana', icon: '💎' },
    { key: 'west_bengal', name: 'West Bengal', icon: '🌉' },
    { key: 'uttar_pradesh', name: 'Uttar Pradesh', icon: '🕌' },
    { key: 'gujarat', name: 'Gujarat', icon: '🦁' },
    { key: 'rajasthan', name: 'Rajasthan', icon: '🏰' },
    { key: 'punjab', name: 'Punjab', icon: '🌾' },
  ];

  useEffect(() => {
    fetchStateLicenses();
  }, []);

  const fetchStateLicenses = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/compliance/state-licenses`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setLicenses(data.licenses || []);
      }
    } catch (error) {
      console.error('Failed to fetch licenses:', error);
    }
    setLoading(false);
  };

  const handleConfigureState = (stateKey) => {
    const existing = licenses.find(l => l.state_name === stateKey);
    
    if (existing) {
      setFormData(existing);
    } else {
      const stateName = INDIAN_STATES.find(s => s.key === stateKey)?.name || stateKey;
      setFormData({
        state_name: stateKey,
        license_number: '',
        license_type: 'Aggregator License',
        issuing_authority: '',
        issue_date: '',
        expiry_date: '',
        renewal_fee: 0,
        security_deposit: 0,
        security_deposit_paid: false,
        contact_person: '',
        contact_number: ''
      });
    }
    setSelectedState(stateKey);
  };

  const handleSaveLicense = async () => {
    setSaving(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/compliance/state-license`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        alert('✅ State license configured successfully!');
        setSelectedState(null);
        fetchStateLicenses();
      } else {
        const error = await response.json();
        alert(`❌ Failed: ${error.detail}`);
      }
    } catch (error) {
      alert(`❌ Error: ${error.message}`);
    }
    setSaving(false);
  };

  const getLicenseStatus = (stateKey) => {
    const license = licenses.find(l => l.state_name === stateKey);
    if (!license) return { status: 'missing', color: '#ef4444', text: 'Not Configured' };
    
    if (license.expired) return { status: 'expired', color: '#dc2626', text: '❌ Expired' };
    if (license.expiring_soon) return { status: 'expiring', color: '#f59e0b', text: '⚠️ Expiring Soon' };
    if (!license.security_deposit_paid) return { status: 'pending', color: '#f59e0b', text: '⚠️ Deposit Pending' };
    
    return { status: 'active', color: '#10b981', text: '✅ Active' };
  };

  const getDaysToExpiryText = (days) => {
    if (days < 0) return `Expired ${Math.abs(days)} days ago`;
    if (days === 0) return 'Expires today';
    if (days <= 30) return `Expires in ${days} days`;
    return `Valid for ${days} days`;
  };

  if (loading) {
    return <div className="loading">Loading state licenses...</div>;
  }

  return (
    <div className="state-license-config">
      <div className="license-header">
        <h1>📜 State Aggregator Licenses</h1>
        <p className="subtitle">Manage state-wise operating licenses and compliance</p>
      </div>

      {/* Summary Cards */}
      <div className="summary-grid">
        <Card className="summary-card">
          <CardContent>
            <div className="summary-stat">
              <span className="stat-number">{licenses.length}</span>
              <span className="stat-label">Configured</span>
            </div>
          </CardContent>
        </Card>
        <Card className="summary-card">
          <CardContent>
            <div className="summary-stat">
              <span className="stat-number">{INDIAN_STATES.length - licenses.length}</span>
              <span className="stat-label">Missing</span>
            </div>
          </CardContent>
        </Card>
        <Card className="summary-card">
          <CardContent>
            <div className="summary-stat">
              <span className="stat-number">{licenses.filter(l => l.expiring_soon || l.expired).length}</span>
              <span className="stat-label">Needs Renewal</span>
            </div>
          </CardContent>
        </Card>
        <Card className="summary-card">
          <CardContent>
            <div className="summary-stat">
              <span className="stat-number">
                ₹{licenses.reduce((sum, l) => sum + (l.security_deposit_paid ? l.security_deposit : 0), 0).toLocaleString()}
              </span>
              <span className="stat-label">Deposits Paid</span>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* State Grid */}
      <div className="states-grid">
        {INDIAN_STATES.map(state => {
          const status = getLicenseStatus(state.key);
          const license = licenses.find(l => l.state_name === state.key);

          return (
            <Card key={state.key} className="state-card">
              <CardContent>
                <div className="state-icon">{state.icon}</div>
                <h3 className="state-name">{state.name}</h3>
                
                <div className="status-badge" style={{ backgroundColor: status.color }}>
                  {status.text}
                </div>

                {license && (
                  <div className="license-details">
                    <div className="detail-row">
                      <span className="detail-label">License #:</span>
                      <span className="detail-value">{license.license_number}</span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Expiry:</span>
                      <span className={`detail-value ${license.expiring_soon || license.expired ? 'warning' : ''}`}>
                        {getDaysToExpiryText(license.days_to_expiry)}
                      </span>
                    </div>
                    <div className="detail-row">
                      <span className="detail-label">Deposit:</span>
                      <span className="detail-value">
                        ₹{license.security_deposit.toLocaleString()} 
                        {license.security_deposit_paid ? ' ✓' : ' ⚠️'}
                      </span>
                    </div>
                  </div>
                )}

                <button
                  className={`configure-state-button ${!license ? 'primary' : 'secondary'}`}
                  onClick={() => handleConfigureState(state.key)}
                >
                  {license ? '⚙️ Update' : '📝 Configure'}
                </button>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Configuration Modal */}
      {selectedState && (
        <div className="config-modal-overlay" onClick={() => setSelectedState(null)}>
          <div className="config-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>
                {INDIAN_STATES.find(s => s.key === selectedState)?.icon} {' '}
                {INDIAN_STATES.find(s => s.key === selectedState)?.name} License
              </h2>
              <button className="close-button" onClick={() => setSelectedState(null)}>✕</button>
            </div>

            <div className="modal-body">
              <Alert className="info-alert">
                <AlertDescription>
                  ℹ️ Maintain accurate license information for regulatory compliance and renewal tracking.
                </AlertDescription>
              </Alert>

              <div className="license-form">
                <div className="form-row">
                  <div className="form-field">
                    <label>License Number <span className="required">*</span></label>
                    <input
                      type="text"
                      className="form-input"
                      value={formData.license_number || ''}
                      onChange={(e) => setFormData({...formData, license_number: e.target.value})}
                      placeholder="AGG/DL/2024/001"
                    />
                  </div>
                  <div className="form-field">
                    <label>License Type <span className="required">*</span></label>
                    <select
                      className="form-input"
                      value={formData.license_type || ''}
                      onChange={(e) => setFormData({...formData, license_type: e.target.value})}
                    >
                      <option value="Aggregator License">Aggregator License</option>
                      <option value="Taxi Permit">Taxi Permit</option>
                      <option value="Transport License">Transport License</option>
                    </select>
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-field">
                    <label>Issuing Authority <span className="required">*</span></label>
                    <input
                      type="text"
                      className="form-input"
                      value={formData.issuing_authority || ''}
                      onChange={(e) => setFormData({...formData, issuing_authority: e.target.value})}
                      placeholder="Transport Department"
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-field">
                    <label>Issue Date <span className="required">*</span></label>
                    <input
                      type="date"
                      className="form-input"
                      value={formData.issue_date || ''}
                      onChange={(e) => setFormData({...formData, issue_date: e.target.value})}
                    />
                  </div>
                  <div className="form-field">
                    <label>Expiry Date <span className="required">*</span></label>
                    <input
                      type="date"
                      className="form-input"
                      value={formData.expiry_date || ''}
                      onChange={(e) => setFormData({...formData, expiry_date: e.target.value})}
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-field">
                    <label>Renewal Fee (₹) <span className="required">*</span></label>
                    <input
                      type="number"
                      step="0.01"
                      className="form-input"
                      value={formData.renewal_fee || ''}
                      onChange={(e) => setFormData({...formData, renewal_fee: parseFloat(e.target.value)})}
                    />
                  </div>
                  <div className="form-field">
                    <label>Security Deposit (₹) <span className="required">*</span></label>
                    <input
                      type="number"
                      step="0.01"
                      className="form-input"
                      value={formData.security_deposit || ''}
                      onChange={(e) => setFormData({...formData, security_deposit: parseFloat(e.target.value)})}
                    />
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-field checkbox-field">
                    <label>
                      <input
                        type="checkbox"
                        checked={formData.security_deposit_paid || false}
                        onChange={(e) => setFormData({...formData, security_deposit_paid: e.target.checked})}
                      />
                      <span>Security Deposit Paid</span>
                    </label>
                  </div>
                </div>

                <div className="form-row">
                  <div className="form-field">
                    <label>Contact Person</label>
                    <input
                      type="text"
                      className="form-input"
                      value={formData.contact_person || ''}
                      onChange={(e) => setFormData({...formData, contact_person: e.target.value})}
                      placeholder="RTO Officer Name"
                    />
                  </div>
                  <div className="form-field">
                    <label>Contact Number</label>
                    <input
                      type="tel"
                      className="form-input"
                      value={formData.contact_number || ''}
                      onChange={(e) => setFormData({...formData, contact_number: e.target.value})}
                      placeholder="+91XXXXXXXXXX"
                    />
                  </div>
                </div>
              </div>
            </div>

            <div className="modal-footer">
              <button className="cancel-button" onClick={() => setSelectedState(null)}>
                Cancel
              </button>
              <button className="save-button" onClick={handleSaveLicense} disabled={saving}>
                {saving ? '💾 Saving...' : '💾 Save License'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Expiring Soon Alert */}
      {licenses.filter(l => l.expiring_soon || l.expired).length > 0 && (
        <Alert className="warning-alert">
          <AlertDescription>
            ⚠️ <strong>Action Required:</strong> {licenses.filter(l => l.expiring_soon || l.expired).length} 
            {' '}license(s) need renewal. Please contact respective authorities to renew before expiry.
          </AlertDescription>
        </Alert>
      )}
    </div>
  );
};

export default StateLicenseConfig;
