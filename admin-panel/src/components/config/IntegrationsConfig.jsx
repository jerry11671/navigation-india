import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardContent, CardTitle } from '../ui/card';
import { Alert, AlertDescription } from '../ui/alert';
import './IntegrationsConfig.css';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000';

const IntegrationsConfig = () => {
  const [integrations, setIntegrations] = useState([]);
  const [selectedIntegration, setSelectedIntegration] = useState(null);
  const [configData, setConfigData] = useState({});
  const [testResult, setTestResult] = useState(null);
  const [testing, setTesting] = useState(false);
  const [saving, setSaving] = useState(false);
  const [loading, setLoading] = useState(true);

  // Integration definitions with all required fields
  const INTEGRATION_DEFINITIONS = {
    api_setu: {
      name: 'API Setu',
      description: 'Government document verification (DL, RC, Insurance)',
      icon: '🏛️',
      fields: [
        { key: 'client_id', label: 'Client ID', type: 'text', required: true },
        { key: 'client_secret', label: 'Client Secret', type: 'password', required: true },
        { key: 'api_key', label: 'API Key', type: 'password', required: true },
        { key: 'base_url', label: 'Base URL', type: 'text', required: true, defaultValue: 'https://apisetu.gov.in/certificate/v3/transport' },
      ]
    },
    firebase_fcm: {
      name: 'Firebase FCM',
      description: 'Push notifications to mobile apps',
      icon: '🔔',
      fields: [
        { key: 'server_key', label: 'Server Key', type: 'password', required: true },
        { key: 'sender_id', label: 'Sender ID', type: 'text', required: false },
        { key: 'project_id', label: 'Project ID', type: 'text', required: false },
      ]
    },
    razorpay: {
      name: 'Razorpay',
      description: 'Payment gateway for transactions',
      icon: '💳',
      fields: [
        { key: 'key_id', label: 'Key ID', type: 'text', required: true, placeholder: 'rzp_live_...' },
        { key: 'key_secret', label: 'Key Secret', type: 'password', required: true },
        { key: 'webhook_secret', label: 'Webhook Secret', type: 'password', required: false },
      ]
    },
    msg91: {
      name: 'MSG91 SMS',
      description: 'SMS gateway for OTP and alerts',
      icon: '📱',
      fields: [
        { key: 'auth_key', label: 'Auth Key', type: 'password', required: true },
        { key: 'sender_id', label: 'Sender ID', type: 'text', required: true, placeholder: 'NVGATE' },
        { key: 'route', label: 'Route', type: 'select', required: true, options: ['transactional', 'promotional'], defaultValue: 'transactional' },
        { key: 'otp_template_id', label: 'OTP Template ID', type: 'text', required: true },
        { key: 'booking_template_id', label: 'Booking Template ID', type: 'text', required: false },
        { key: 'driver_alert_template_id', label: 'Driver Alert Template ID', type: 'text', required: false },
        { key: 'sos_template_id', label: 'SOS Alert Template ID', type: 'text', required: false },
      ]
    },
    gcs: {
      name: 'Google Cloud Storage',
      description: 'Document storage and management',
      icon: '☁️',
      fields: [
        { key: 'project_id', label: 'Project ID', type: 'text', required: true },
        { key: 'bucket_name', label: 'Bucket Name', type: 'text', required: true, placeholder: 'navigate-documents' },
        { key: 'region', label: 'Region', type: 'select', required: true, options: ['asia-south1', 'us-central1', 'europe-west1'], defaultValue: 'asia-south1' },
      ]
    },
  };

  useEffect(() => {
    fetchIntegrationsStatus();
  }, []);

  const fetchIntegrationsStatus = async () => {
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/integrations/status`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      setIntegrations(data.integrations || []);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch integrations:', error);
      setLoading(false);
    }
  };

  const handleConfigureClick = async (integrationKey) => {
    setSelectedIntegration(integrationKey);
    setTestResult(null);
    
    // Fetch existing config
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/integration/${integrationKey}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        // Pre-fill with existing config (masked values)
        const existingConfig = {};
        INTEGRATION_DEFINITIONS[integrationKey].fields.forEach(field => {
          if (data.config[field.key]) {
            existingConfig[field.key] = data.config[field.key];
          } else if (field.defaultValue) {
            existingConfig[field.key] = field.defaultValue;
          }
        });
        setConfigData(existingConfig);
      } else {
        // New config, set defaults
        const defaultConfig = {};
        INTEGRATION_DEFINITIONS[integrationKey].fields.forEach(field => {
          if (field.defaultValue) {
            defaultConfig[field.key] = field.defaultValue;
          }
        });
        setConfigData(defaultConfig);
      }
    } catch (error) {
      console.error('Failed to fetch config:', error);
      setConfigData({});
    }
  };

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);

    try {
      const token = localStorage.getItem('token');
      const response = await fetch(
        `${API_BASE_URL}/api/admin/config/integration/${selectedIntegration}/test`,
        { headers: { 'Authorization': `Bearer ${token}` } }
      );
      
      const data = await response.json();
      setTestResult(data.test_result);
      setTesting(false);
    } catch (error) {
      setTestResult({
        success: false,
        message: `Test failed: ${error.message}`,
        response_time_ms: 0
      });
      setTesting(false);
    }
  };

  const handleSaveConfig = async () => {
    setSaving(true);

    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/integration/configure`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          integration_name: selectedIntegration,
          config_data: configData,
          test_before_save: true
        })
      });

      const result = await response.json();

      if (response.ok) {
        alert('✅ Configuration saved successfully!\n\nChanges are effective immediately without service restart.');
        setSelectedIntegration(null);
        fetchIntegrationsStatus();
      } else {
        alert(`❌ Failed to save configuration:\n\n${result.detail || result.message}`);
      }
      
      setSaving(false);
    } catch (error) {
      alert(`❌ Error: ${error.message}`);
      setSaving(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return '#10b981';
      case 'missing': return '#ef4444';
      default: return '#f59e0b';
    }
  };

  if (loading) {
    return <div className="loading">Loading integrations...</div>;
  }

  return (
    <div className="integrations-config">
      <div className="config-header">
        <h1>🔌 Third-Party Integrations</h1>
        <p className="subtitle">Configure all integrations with real-time connection testing</p>
      </div>

      {/* Integration Cards Grid */}
      <div className="integrations-grid">
        {Object.entries(INTEGRATION_DEFINITIONS).map(([key, definition]) => {
          const integration = integrations.find(i => i.integration_name === key);
          const isConfigured = integration?.configured || false;
          const status = integration?.status || 'missing';

          return (
            <Card key={key} className="integration-card">
              <CardContent>
                <div className="card-icon">{definition.icon}</div>
                <h3 className="card-title">{definition.name}</h3>
                <p className="card-description">{definition.description}</p>
                
                <div className="status-row">
                  <div 
                    className="status-indicator"
                    style={{ backgroundColor: getStatusColor(status) }}
                  />
                  <span className="status-text">
                    {isConfigured ? '✅ Configured' : '❌ Not Configured'}
                  </span>
                </div>

                <button
                  className={`configure-button ${!isConfigured ? 'primary' : 'secondary'}`}
                  onClick={() => handleConfigureClick(key)}
                >
                  {isConfigured ? '⚙️ Update' : '🔧 Configure Now'}
                </button>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Configuration Modal */}
      {selectedIntegration && (
        <div className="config-modal-overlay" onClick={() => setSelectedIntegration(null)}>
          <div className="config-modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <div className="modal-title">
                <span className="modal-icon">{INTEGRATION_DEFINITIONS[selectedIntegration].icon}</span>
                <h2>{INTEGRATION_DEFINITIONS[selectedIntegration].name}</h2>
              </div>
              <button className="close-button" onClick={() => setSelectedIntegration(null)}>✕</button>
            </div>

            <div className="modal-body">
              <Alert className="info-alert">
                <AlertDescription>
                  ℹ️ <strong>Zero-Downtime Configuration:</strong> All changes are saved to Redis and 
                  effective immediately without requiring service restart or code deployment.
                </AlertDescription>
              </Alert>

              <div className="config-form">
                {INTEGRATION_DEFINITIONS[selectedIntegration].fields.map(field => (
                  <div key={field.key} className="form-group">
                    <label htmlFor={field.key}>
                      {field.label}
                      {field.required && <span className="required">*</span>}
                    </label>
                    
                    {field.type === 'select' ? (
                      <select
                        id={field.key}
                        className="form-input"
                        value={configData[field.key] || field.defaultValue || ''}
                        onChange={(e) => setConfigData({...configData, [field.key]: e.target.value})}
                      >
                        <option value="">Select {field.label}</option>
                        {field.options.map(opt => (
                          <option key={opt} value={opt}>{opt}</option>
                        ))}
                      </select>
                    ) : (
                      <input
                        id={field.key}
                        type={field.type}
                        className="form-input"
                        value={configData[field.key] || ''}
                        onChange={(e) => setConfigData({...configData, [field.key]: e.target.value})}
                        placeholder={field.placeholder || `Enter ${field.label}`}
                      />
                    )}
                  </div>
                ))}
              </div>

              {/* Test Connection Section */}
              <div className="test-connection-section">
                <button
                  className="test-button"
                  onClick={handleTestConnection}
                  disabled={testing}
                >
                  {testing ? '🔄 Testing...' : '🧪 Test Connection'}
                </button>

                {testResult && (
                  <div className={`test-result ${testResult.success ? 'success' : 'error'}`}>
                    <div className="test-status">
                      {testResult.success ? '✅' : '❌'}
                      <span>{testResult.message}</span>
                    </div>
                    {testResult.response_time_ms > 0 && (
                      <div className="response-time">
                        ⚡ Response time: {testResult.response_time_ms}ms
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            <div className="modal-footer">
              <button 
                className="cancel-button"
                onClick={() => setSelectedIntegration(null)}
              >
                Cancel
              </button>
              <button 
                className="save-button"
                onClick={handleSaveConfig}
                disabled={saving}
              >
                {saving ? '💾 Saving...' : '💾 Save & Test'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Production Readiness Summary */}
      <Card className="summary-card">
        <CardHeader>
          <CardTitle>📊 Production Readiness</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="readiness-stats">
            <div className="stat">
              <span className="stat-label">Total Integrations:</span>
              <span className="stat-value">{Object.keys(INTEGRATION_DEFINITIONS).length}</span>
            </div>
            <div className="stat">
              <span className="stat-label">Configured:</span>
              <span className="stat-value success">
                {integrations.filter(i => i.configured).length}
              </span>
            </div>
            <div className="stat">
              <span className="stat-label">Missing:</span>
              <span className="stat-value error">
                {integrations.filter(i => !i.configured).length}
              </span>
            </div>
            <div className="stat">
              <span className="stat-label">Ready to Launch:</span>
              <span className={`stat-value ${integrations.filter(i => i.required && !i.configured).length === 0 ? 'success' : 'error'}`}>
                {integrations.filter(i => i.required && !i.configured).length === 0 ? '✅ YES' : '❌ NO'}
              </span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default IntegrationsConfig;
