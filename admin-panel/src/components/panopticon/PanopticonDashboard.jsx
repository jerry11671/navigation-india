import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardContent, CardTitle } from '../ui/card';
import { Alert, AlertDescription } from '../ui/alert';
import './Panopticon.css';

const PanopticonDashboard = () => {
  const [integrations, setIntegrations] = useState([]);
  const [systemHealth, setSystemHealth] = useState({});
  const [loading, setLoading] = useState(true);
  const [configMode, setConfigMode] = useState(false);
  const [selectedIntegration, setSelectedIntegration] = useState(null);
  const [configData, setConfigData] = useState({});

  useEffect(() => {
    fetchIntegrationStatus();
    fetchSystemHealth();
    
    // Poll every 30 seconds
    const interval = setInterval(() => {
      fetchIntegrationStatus();
      fetchSystemHealth();
    }, 30000);
    
    return () => clearInterval(interval);
  }, []);

  const fetchIntegrationStatus = async () => {
    try {
      const response = await fetch('/api/panopticon/integrations/status', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      const data = await response.json();
      setIntegrations(data.integrations || []);
      setLoading(false);
    } catch (error) {
      console.error('Failed to fetch integrations:', error);
      setLoading(false);
    }
  };

  const fetchSystemHealth = async () => {
    try {
      const response = await fetch('/api/panopticon/health/all', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      const data = await response.json();
      setSystemHealth(data);
    } catch (error) {
      console.error('Failed to fetch system health:', error);
    }
  };

  const handleConfigureIntegration = async (integration) => {
    setSelectedIntegration(integration);
    setConfigMode(true);
    setConfigData(integration.current_config || {});
  };

  const handleSaveConfig = async () => {
    try {
      const response = await fetch(`/api/panopticon/integrations/${selectedIntegration.name}/configure`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          integration_name: selectedIntegration.name,
          config_data: configData,
          enabled: true
        })
      });
      
      if (response.ok) {
        alert('Configuration saved successfully! Changes are effective immediately.');
        setConfigMode(false);
        setSelectedIntegration(null);
        fetchIntegrationStatus();
      } else {
        alert('Failed to save configuration');
      }
    } catch (error) {
      console.error('Failed to save config:', error);
      alert('Error saving configuration');
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return '#10b981';
      case 'missing': return '#ef4444';
      case 'partial': return '#f59e0b';
      default: return '#6b7280';
    }
  };

  const getHealthColor = (status) => {
    switch (status) {
      case 'healthy': return '#10b981';
      case 'degraded': return '#f59e0b';
      case 'unhealthy': return '#ef4444';
      default: return '#6b7280';
    }
  };

  if (loading) {
    return <div className="panopticon-loading">Loading system status...</div>;
  }

  return (
    <div className="panopticon-dashboard">
      <div className="panopticon-header">
        <h1>🔭 Panopticon - System Control Center</h1>
        <p className="subtitle">Real-time monitoring and dynamic configuration</p>
      </div>

      {/* System Health Overview */}
      <div className="health-grid">
        <Card className="health-card">
          <CardHeader>
            <CardTitle>Container Health</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="container-grid">
              {systemHealth.containers?.map(container => (
                <div key={container.name} className="container-status">
                  <div 
                    className="status-indicator"
                    style={{ backgroundColor: getHealthColor(container.status) }}
                  />
                  <span className="container-name">{container.name}</span>
                  <span className="container-uptime">{container.uptime || 'N/A'}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card className="health-card">
          <CardHeader>
            <CardTitle>LLM Auto-Repair</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="auto-repair-stats">
              <div className="stat-item">
                <span className="stat-label">Active:</span>
                <span className="stat-value">{systemHealth.auto_repair?.active ? '✅' : '❌'}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">DLQ Items:</span>
                <span className="stat-value">{systemHealth.auto_repair?.dlq_count || 0}</span>
              </div>
              <div className="stat-item">
                <span className="stat-label">Last Decision:</span>
                <span className="stat-value">{systemHealth.auto_repair?.last_decision || 'None'}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Integration Status */}
      <Card className="integrations-card">
        <CardHeader>
          <CardTitle>Integration Status & Configuration</CardTitle>
          <p className="card-subtitle">
            Configure integrations in real-time without redeploying code
          </p>
        </CardHeader>
        <CardContent>
          <div className="integrations-list">
            {integrations.map(integration => (
              <div key={integration.name} className="integration-item">
                <div className="integration-info">
                  <div 
                    className="status-dot"
                    style={{ backgroundColor: getStatusColor(integration.status) }}
                  />
                  <div className="integration-details">
                    <h3 className="integration-name">
                      {integration.display_name || integration.name}
                    </h3>
                    <p className="integration-description">{integration.description}</p>
                    
                    {integration.status === 'missing' && (
                      <Alert className="missing-alert">
                        <AlertDescription>
                          <strong>Missing Configuration:</strong> {integration.missing_keys?.join(', ')}
                        </AlertDescription>
                      </Alert>
                    )}
                    
                    {integration.status === 'active' && (
                      <div className="active-config">
                        <span className="config-info">✅ Configured and active</span>
                        {integration.last_used && (
                          <span className="last-used">
                            Last used: {new Date(integration.last_used).toLocaleString()}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
                
                <button
                  className={`configure-btn ${integration.status === 'missing' ? 'primary' : 'secondary'}`}
                  onClick={() => handleConfigureIntegration(integration)}
                >
                  {integration.status === 'missing' ? '⚠️ Configure Now' : '⚙️ Update'}
                </button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Configuration Modal */}
      {configMode && selectedIntegration && (
        <div className="config-modal-overlay">
          <div className="config-modal">
            <div className="modal-header">
              <h2>Configure {selectedIntegration.display_name}</h2>
              <button 
                className="close-btn"
                onClick={() => setConfigMode(false)}
              >
                ✕
              </button>
            </div>
            
            <div className="modal-body">
              <Alert className="info-alert">
                <AlertDescription>
                  ℹ️ Changes will be effective immediately without requiring code redeployment.
                  All values are stored securely in Redis.
                </AlertDescription>
              </Alert>
              
              <div className="config-form">
                {selectedIntegration.required_keys?.map(key => (
                  <div key={key} className="form-group">
                    <label htmlFor={key}>{key.replace(/_/g, ' ').toUpperCase()}</label>
                    <input
                      id={key}
                      type={key.includes('SECRET') || key.includes('PASSWORD') ? 'password' : 'text'}
                      className="form-input"
                      value={configData[key] || ''}
                      onChange={(e) => setConfigData({...configData, [key]: e.target.value})}
                      placeholder={`Enter ${key}`}
                    />
                  </div>
                ))}
                
                {/* Additional optional fields */}
                {selectedIntegration.name === 'api_setu' && (
                  <div className="form-group">
                    <label htmlFor="base_url">Base URL</label>
                    <input
                      id="base_url"
                      type="text"
                      className="form-input"
                      value={configData.base_url || 'https://apisetu.gov.in/certificate/v3/transport'}
                      onChange={(e) => setConfigData({...configData, base_url: e.target.value})}
                    />
                  </div>
                )}
              </div>
            </div>
            
            <div className="modal-footer">
              <button 
                className="cancel-btn"
                onClick={() => setConfigMode(false)}
              >
                Cancel
              </button>
              <button 
                className="save-btn"
                onClick={handleSaveConfig}
              >
                💾 Save & Apply
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Missing Integrations Summary */}
      <Card className="summary-card">
        <CardHeader>
          <CardTitle>Deployment Readiness</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="readiness-summary">
            <div className="readiness-stat">
              <span className="stat-label">Total Integrations:</span>
              <span className="stat-value">{integrations.length}</span>
            </div>
            <div className="readiness-stat">
              <span className="stat-label">Active:</span>
              <span className="stat-value success">
                {integrations.filter(i => i.status === 'active').length}
              </span>
            </div>
            <div className="readiness-stat">
              <span className="stat-label">Missing:</span>
              <span className="stat-value error">
                {integrations.filter(i => i.status === 'missing').length}
              </span>
            </div>
            <div className="readiness-stat">
              <span className="stat-label">Production Ready:</span>
              <span className={`stat-value ${integrations.every(i => i.status === 'active') ? 'success' : 'error'}`}>
                {integrations.every(i => i.status === 'active') ? '✅ YES' : '❌ NO'}
              </span>
            </div>
          </div>
          
          {integrations.filter(i => i.required && i.status === 'missing').length > 0 && (
            <Alert className="blocking-alert">
              <AlertDescription>
                <strong>⚠️ Blocking Issues:</strong> Configure the following required integrations 
                before production launch: {integrations.filter(i => i.required && i.status === 'missing')
                  .map(i => i.display_name).join(', ')}
              </AlertDescription>
            </Alert>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default PanopticonDashboard;
