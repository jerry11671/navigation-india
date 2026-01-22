import React, { useState, useEffect } from 'react';
import './MonitoringConfig.css';

const MonitoringConfig = () => {
  const [config, setConfig] = useState({
    prometheus: {
      enabled: false,
      host: '',
      port: 9090,
      scrape_interval: 15,
      scrape_timeout: 10,
      retention_days: 15,
      basic_auth_username: '',
      basic_auth_password: '',
      targets: [
        { name: 'core-api', endpoint: 'http://core-api:8000/metrics' },
        { name: 'identity-service', endpoint: 'http://identity-service:8010/metrics' },
        { name: 'treasurer', endpoint: 'http://treasurer:8030/metrics' },
        { name: 'negotiator', endpoint: 'http://negotiator:8006/metrics' },
        { name: 'support-service', endpoint: 'http://support-service:8020/metrics' },
        { name: 'communications', endpoint: 'http://communications:8050/metrics' }
      ]
    },
    grafana: {
      enabled: false,
      host: '',
      port: 3000,
      admin_username: 'admin',
      admin_password: '',
      allow_signup: false,
      org_name: 'Navigate India',
      prometheus_datasource_url: '',
      default_dashboard: 'platform-overview',
      smtp_enabled: false,
      smtp_host: '',
      smtp_user: '',
      smtp_password: '',
      alert_email: ''
    }
  });

  const [testResults, setTestResults] = useState({
    prometheus: null,
    grafana: null
  });

  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await fetch('/api/admin/config/monitoring');
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
      }
    } catch (error) {
      console.error('Failed to fetch monitoring config:', error);
    }
  };

  const handleInputChange = (service, field, value) => {
    setConfig(prev => ({
      ...prev,
      [service]: {
        ...prev[service],
        [field]: value
      }
    }));
  };

  const handleTargetChange = (index, field, value) => {
    const updatedTargets = [...config.prometheus.targets];
    updatedTargets[index] = {
      ...updatedTargets[index],
      [field]: value
    };
    setConfig(prev => ({
      ...prev,
      prometheus: {
        ...prev.prometheus,
        targets: updatedTargets
      }
    }));
  };

  const addTarget = () => {
    setConfig(prev => ({
      ...prev,
      prometheus: {
        ...prev.prometheus,
        targets: [
          ...prev.prometheus.targets,
          { name: '', endpoint: '' }
        ]
      }
    }));
  };

  const removeTarget = (index) => {
    setConfig(prev => ({
      ...prev,
      prometheus: {
        ...prev.prometheus,
        targets: prev.prometheus.targets.filter((_, i) => i !== index)
      }
    }));
  };

  const testConnection = async (service) => {
    setLoading(true);
    try {
      const response = await fetch(`/api/admin/config/test/${service}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config[service])
      });
      
      const result = await response.json();
      setTestResults(prev => ({
        ...prev,
        [service]: result
      }));
    } catch (error) {
      setTestResults(prev => ({
        ...prev,
        [service]: { success: false, message: error.message }
      }));
    } finally {
      setLoading(false);
    }
  };

  const saveConfig = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/admin/config/monitoring', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      
      if (response.ok) {
        alert('Monitoring configuration saved successfully!');
      } else {
        alert('Failed to save configuration');
      }
    } catch (error) {
      alert('Error saving configuration: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="monitoring-config">
      <div className="config-header">
        <h2>Monitoring & Observability Configuration</h2>
        <p>Configure Prometheus metrics and Grafana dashboards</p>
      </div>

      {/* Prometheus Configuration */}
      <div className="config-section">
        <div className="section-header">
          <div>
            <h3>Prometheus</h3>
            <span className="section-subtitle">Metrics Collection & Storage</span>
          </div>
          <label className="toggle-switch">
            <input
              type="checkbox"
              checked={config.prometheus.enabled}
              onChange={(e) => handleInputChange('prometheus', 'enabled', e.target.checked)}
            />
            <span className="slider"></span>
          </label>
        </div>

        {config.prometheus.enabled && (
          <div className="config-form">
            <div className="form-row">
              <div className="form-group">
                <label>Host</label>
                <input
                  type="text"
                  placeholder="localhost or prometheus.example.com"
                  value={config.prometheus.host}
                  onChange={(e) => handleInputChange('prometheus', 'host', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Port</label>
                <input
                  type="number"
                  value={config.prometheus.port}
                  onChange={(e) => handleInputChange('prometheus', 'port', parseInt(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Scrape Interval (seconds)</label>
                <input
                  type="number"
                  value={config.prometheus.scrape_interval}
                  onChange={(e) => handleInputChange('prometheus', 'scrape_interval', parseInt(e.target.value))}
                />
              </div>
              <div className="form-group">
                <label>Scrape Timeout (seconds)</label>
                <input
                  type="number"
                  value={config.prometheus.scrape_timeout}
                  onChange={(e) => handleInputChange('prometheus', 'scrape_timeout', parseInt(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Retention Period (days)</label>
                <input
                  type="number"
                  value={config.prometheus.retention_days}
                  onChange={(e) => handleInputChange('prometheus', 'retention_days', parseInt(e.target.value))}
                />
              </div>
              <div className="form-group">
                <label>Basic Auth Username (optional)</label>
                <input
                  type="text"
                  value={config.prometheus.basic_auth_username}
                  onChange={(e) => handleInputChange('prometheus', 'basic_auth_username', e.target.value)}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Basic Auth Password (optional)</label>
                <input
                  type="password"
                  value={config.prometheus.basic_auth_password}
                  onChange={(e) => handleInputChange('prometheus', 'basic_auth_password', e.target.value)}
                />
              </div>
            </div>

            <div className="targets-section">
              <div className="targets-header">
                <h4>Scrape Targets</h4>
                <button className="btn-add" onClick={addTarget}>+ Add Target</button>
              </div>
              
              <div className="targets-list">
                {config.prometheus.targets.map((target, index) => (
                  <div key={index} className="target-item">
                    <div className="target-fields">
                      <input
                        type="text"
                        placeholder="Service name"
                        value={target.name}
                        onChange={(e) => handleTargetChange(index, 'name', e.target.value)}
                      />
                      <input
                        type="text"
                        placeholder="http://service:port/metrics"
                        value={target.endpoint}
                        onChange={(e) => handleTargetChange(index, 'endpoint', e.target.value)}
                      />
                    </div>
                    <button 
                      className="btn-remove"
                      onClick={() => removeTarget(index)}
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <div className="test-section">
              <button 
                className="btn-test"
                onClick={() => testConnection('prometheus')}
                disabled={loading}
              >
                Test Connection
              </button>
              {testResults.prometheus && (
                <div className={`test-result ${testResults.prometheus.success ? 'success' : 'error'}`}>
                  {testResults.prometheus.message}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Grafana Configuration */}
      <div className="config-section">
        <div className="section-header">
          <div>
            <h3>Grafana</h3>
            <span className="section-subtitle">Metrics Visualization & Dashboards</span>
          </div>
          <label className="toggle-switch">
            <input
              type="checkbox"
              checked={config.grafana.enabled}
              onChange={(e) => handleInputChange('grafana', 'enabled', e.target.checked)}
            />
            <span className="slider"></span>
          </label>
        </div>

        {config.grafana.enabled && (
          <div className="config-form">
            <div className="form-row">
              <div className="form-group">
                <label>Host</label>
                <input
                  type="text"
                  placeholder="localhost or grafana.example.com"
                  value={config.grafana.host}
                  onChange={(e) => handleInputChange('grafana', 'host', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Port</label>
                <input
                  type="number"
                  value={config.grafana.port}
                  onChange={(e) => handleInputChange('grafana', 'port', parseInt(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Admin Username</label>
                <input
                  type="text"
                  value={config.grafana.admin_username}
                  onChange={(e) => handleInputChange('grafana', 'admin_username', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Admin Password</label>
                <input
                  type="password"
                  value={config.grafana.admin_password}
                  onChange={(e) => handleInputChange('grafana', 'admin_password', e.target.value)}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Organization Name</label>
                <input
                  type="text"
                  value={config.grafana.org_name}
                  onChange={(e) => handleInputChange('grafana', 'org_name', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Prometheus Datasource URL</label>
                <input
                  type="text"
                  placeholder="http://prometheus:9090"
                  value={config.grafana.prometheus_datasource_url}
                  onChange={(e) => handleInputChange('grafana', 'prometheus_datasource_url', e.target.value)}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group checkbox-group">
                <label>
                  <input
                    type="checkbox"
                    checked={config.grafana.allow_signup}
                    onChange={(e) => handleInputChange('grafana', 'allow_signup', e.target.checked)}
                  />
                  Allow User Signup
                </label>
              </div>
              <div className="form-group">
                <label>Default Dashboard</label>
                <select
                  value={config.grafana.default_dashboard}
                  onChange={(e) => handleInputChange('grafana', 'default_dashboard', e.target.value)}
                >
                  <option value="platform-overview">Platform Overview</option>
                  <option value="service-health">Service Health</option>
                  <option value="ride-metrics">Ride Metrics</option>
                  <option value="driver-analytics">Driver Analytics</option>
                  <option value="financial-dashboard">Financial Dashboard</option>
                </select>
              </div>
            </div>

            <div className="subsection">
              <h4>Email Alerts (Optional)</h4>
              <div className="form-row">
                <div className="form-group checkbox-group">
                  <label>
                    <input
                      type="checkbox"
                      checked={config.grafana.smtp_enabled}
                      onChange={(e) => handleInputChange('grafana', 'smtp_enabled', e.target.checked)}
                    />
                    Enable SMTP Alerts
                  </label>
                </div>
              </div>

              {config.grafana.smtp_enabled && (
                <>
                  <div className="form-row">
                    <div className="form-group">
                      <label>SMTP Host</label>
                      <input
                        type="text"
                        placeholder="smtppro.zoho.in"
                        value={config.grafana.smtp_host}
                        onChange={(e) => handleInputChange('grafana', 'smtp_host', e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>SMTP User</label>
                      <input
                        type="text"
                        value={config.grafana.smtp_user}
                        onChange={(e) => handleInputChange('grafana', 'smtp_user', e.target.value)}
                      />
                    </div>
                  </div>

                  <div className="form-row">
                    <div className="form-group">
                      <label>SMTP Password</label>
                      <input
                        type="password"
                        value={config.grafana.smtp_password}
                        onChange={(e) => handleInputChange('grafana', 'smtp_password', e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Alert Email</label>
                      <input
                        type="email"
                        placeholder="alerts@navigate-india.com"
                        value={config.grafana.alert_email}
                        onChange={(e) => handleInputChange('grafana', 'alert_email', e.target.value)}
                      />
                    </div>
                  </div>
                </>
              )}
            </div>

            <div className="test-section">
              <button 
                className="btn-test"
                onClick={() => testConnection('grafana')}
                disabled={loading}
              >
                Test Connection
              </button>
              {testResults.grafana && (
                <div className={`test-result ${testResults.grafana.success ? 'success' : 'error'}`}>
                  {testResults.grafana.message}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="config-actions">
        <button 
          className="btn-save"
          onClick={saveConfig}
          disabled={loading}
        >
          {loading ? 'Saving...' : 'Save Configuration'}
        </button>
      </div>
    </div>
  );
};

export default MonitoringConfig;
