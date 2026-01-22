import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './WebhookManager.css';

const COMMS_SERVICE_BASE_URL = process.env.REACT_APP_COMMS_SERVICE_BASE_URL || 'http://localhost:8040';

const WebhookManager = () => {
  const [configs, setConfigs] = useState([]);
  const [systemConfig, setSystemConfig] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [editingConfig, setEditingConfig] = useState(null);
  const [formData, setFormData] = useState({
    service_name: '',
    webhook_path: '',
    is_active: true,
    auth_type: 'none',
    auth_config: {},
    metadata: {},
    notes: ''
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('authToken');
      const headers = { Authorization: `Bearer ${token}` };

      const [configsRes, systemRes] = await Promise.all([
        axios.get(`${COMMS_SERVICE_BASE_URL}/admin/webhooks/configs`, { headers }),
        axios.get(`${COMMS_SERVICE_BASE_URL}/admin/webhooks/system-config`, { headers })
      ]);

      setConfigs(configsRes.data.items || []);
      setSystemConfig(systemRes.data);
      setError(null);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load webhook configurations');
      console.error('Error loading webhooks:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      const token = localStorage.getItem('authToken');
      await axios.post(
        `${COMMS_SERVICE_BASE_URL}/admin/webhooks/configs`,
        formData,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      setShowCreateModal(false);
      resetForm();
      loadData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to create webhook config');
    }
  };

  const handleUpdate = async (e) => {
    e.preventDefault();
    try {
      const token = localStorage.getItem('authToken');
      await axios.patch(
        `${COMMS_SERVICE_BASE_URL}/admin/webhooks/configs/${editingConfig.service_name}`,
        formData,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      setEditingConfig(null);
      resetForm();
      loadData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to update webhook config');
    }
  };

  const handleDelete = async (serviceName) => {
    if (!window.confirm(`Delete webhook config for ${serviceName}?`)) return;
    
    try {
      const token = localStorage.getItem('authToken');
      await axios.delete(
        `${COMMS_SERVICE_BASE_URL}/admin/webhooks/configs/${serviceName}`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      
      loadData();
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete webhook config');
    }
  };

  const handleEdit = (config) => {
    setEditingConfig(config);
    setFormData({
      service_name: config.service_name,
      webhook_path: config.webhook_path,
      is_active: config.is_active,
      auth_type: config.auth_type,
      auth_config: config.auth_config,
      metadata: config.metadata,
      notes: config.notes || ''
    });
  };

  const resetForm = () => {
    setFormData({
      service_name: '',
      webhook_path: '',
      is_active: true,
      auth_type: 'none',
      auth_config: {},
      metadata: {},
      notes: ''
    });
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    alert('Copied to clipboard!');
  };

  const presetServices = [
    { name: 'msg91', path: '/webhooks/msg91/otp-status', description: 'MSG91 OTP Delivery Status' },
    { name: 'twilio', path: '/webhooks/twilio/status', description: 'Twilio Message Status' },
    { name: 'firebase', path: '/webhooks/firebase/events', description: 'Firebase Cloud Messaging Events' },
  ];

  const loadPreset = (preset) => {
    setFormData({
      ...formData,
      service_name: preset.name,
      webhook_path: preset.path,
      notes: preset.description
    });
  };

  if (loading) {
    return <div className="webhook-manager"><div className="loading">Loading webhook configurations...</div></div>;
  }

  return (
    <div className="webhook-manager">
      <div className="webhook-header">
        <h2>🔗 Webhook Configuration Manager</h2>
        <button className="btn-primary" onClick={() => setShowCreateModal(true)}>
          ➕ Add New Webhook
        </button>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {systemConfig && (
        <div className="system-config-card">
          <h3>🌐 System Configuration</h3>
          <div className="config-grid">
            <div className="config-item">
              <label>Public URL:</label>
              <div className="config-value">
                <code>{systemConfig.public_url}</code>
                <button className="btn-copy" onClick={() => copyToClipboard(systemConfig.public_url)}>📋 Copy</button>
              </div>
            </div>
            <div className="config-item">
              <label>Environment:</label>
              <span className={`badge badge-${systemConfig.environment}`}>{systemConfig.environment.toUpperCase()}</span>
            </div>
            <div className="config-item">
              <label>MSG91 Configured:</label>
              <span className={systemConfig.has_msg91_key ? '✅ Yes' : '❌ No'}>
                {systemConfig.has_msg91_key ? '✅ Yes' : '❌ No'}
              </span>
            </div>
          </div>
        </div>
      )}

      <div className="webhooks-list">
        <h3>📋 Active Webhooks</h3>
        {configs.length === 0 ? (
          <div className="empty-state">
            <p>No webhook configurations found. Click "Add New Webhook" to get started.</p>
          </div>
        ) : (
          <div className="webhooks-grid">
            {configs.map((config) => (
              <div key={config.id} className={`webhook-card ${!config.is_active ? 'inactive' : ''}`}>
                <div className="webhook-card-header">
                  <h4>{config.service_name}</h4>
                  <span className={`status-badge ${config.is_active ? 'active' : 'inactive'}`}>
                    {config.is_active ? '🟢 Active' : '🔴 Inactive'}
                  </span>
                </div>
                
                <div className="webhook-details">
                  <div className="detail-row">
                    <label>Full URL:</label>
                    <div className="url-display">
                      <code>{config.full_webhook_url}</code>
                      <button className="btn-copy" onClick={() => copyToClipboard(config.full_webhook_url)}>
                        📋
                      </button>
                    </div>
                  </div>
                  
                  <div className="detail-row">
                    <label>Path:</label>
                    <code>{config.webhook_path}</code>
                  </div>
                  
                  <div className="detail-row">
                    <label>Auth Type:</label>
                    <span className="badge">{config.auth_type}</span>
                  </div>
                  
                  {config.notes && (
                    <div className="detail-row">
                      <label>Notes:</label>
                      <p className="notes">{config.notes}</p>
                    </div>
                  )}
                  
                  <div className="detail-row">
                    <label>Created:</label>
                    <span className="timestamp">{new Date(config.created_at).toLocaleString()}</span>
                  </div>
                </div>
                
                <div className="webhook-actions">
                  <button className="btn-edit" onClick={() => handleEdit(config)}>✏️ Edit</button>
                  <button className="btn-delete" onClick={() => handleDelete(config.service_name)}>🗑️ Delete</button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {(showCreateModal || editingConfig) && (
        <div className="modal-overlay" onClick={() => { setShowCreateModal(false); setEditingConfig(null); resetForm(); }}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h3>{editingConfig ? '✏️ Edit Webhook' : '➕ Create New Webhook'}</h3>
              <button className="btn-close" onClick={() => { setShowCreateModal(false); setEditingConfig(null); resetForm(); }}>✖</button>
            </div>
            
            <form onSubmit={editingConfig ? handleUpdate : handleCreate}>
              {!editingConfig && (
                <div className="form-group">
                  <label>Quick Presets:</label>
                  <div className="preset-buttons">
                    {presetServices.map((preset) => (
                      <button
                        key={preset.name}
                        type="button"
                        className="btn-preset"
                        onClick={() => loadPreset(preset)}
                      >
                        {preset.name}
                      </button>
                    ))}
                  </div>
                </div>
              )}
              
              <div className="form-group">
                <label>Service Name *</label>
                <input
                  type="text"
                  value={formData.service_name}
                  onChange={(e) => setFormData({ ...formData, service_name: e.target.value })}
                  placeholder="e.g., msg91, twilio"
                  required
                  disabled={!!editingConfig}
                />
              </div>
              
              <div className="form-group">
                <label>Webhook Path *</label>
                <input
                  type="text"
                  value={formData.webhook_path}
                  onChange={(e) => setFormData({ ...formData, webhook_path: e.target.value })}
                  placeholder="/webhooks/service/endpoint"
                  required
                />
              </div>
              
              <div className="form-group">
                <label>Auth Type</label>
                <select
                  value={formData.auth_type}
                  onChange={(e) => setFormData({ ...formData, auth_type: e.target.value })}
                >
                  <option value="none">None</option>
                  <option value="header">Header</option>
                  <option value="hmac">HMAC</option>
                  <option value="basic">Basic Auth</option>
                </select>
              </div>
              
              <div className="form-group">
                <label>
                  <input
                    type="checkbox"
                    checked={formData.is_active}
                    onChange={(e) => setFormData({ ...formData, is_active: e.target.checked })}
                  />
                  <span>Active</span>
                </label>
              </div>
              
              <div className="form-group">
                <label>Notes</label>
                <textarea
                  value={formData.notes}
                  onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                  placeholder="Optional description or notes"
                  rows="3"
                />
              </div>
              
              <div className="modal-actions">
                <button type="button" className="btn-secondary" onClick={() => { setShowCreateModal(false); setEditingConfig(null); resetForm(); }}>
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  {editingConfig ? 'Update' : 'Create'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default WebhookManager;
