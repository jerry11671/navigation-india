import React, { useState, useEffect } from 'react';
import './DatabaseConfig.css';

const DatabaseConfig = () => {
  const [config, setConfig] = useState({
    elasticsearch: {
      enabled: false,
      host: '',
      port: 9200,
      username: '',
      password: '',
      index_prefix: 'navigate_',
      ssl: true,
      verify_certs: true,
      connection_timeout: 30,
      max_retries: 3
    },
    s3: {
      enabled: false,
      endpoint: '',
      bucket_name: '',
      access_key_id: '',
      secret_access_key: '',
      region: 'ap-south-1',
      use_ssl: true,
      path_style: false,
      max_upload_size_mb: 100,
      allowed_extensions: ['.pdf', '.jpg', '.jpeg', '.png', '.doc', '.docx']
    }
  });

  const [testResults, setTestResults] = useState({
    elasticsearch: null,
    s3: null
  });

  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await fetch('/api/admin/config/databases');
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
      }
    } catch (error) {
      console.error('Failed to fetch config:', error);
    }
  };

  const handleInputChange = (database, field, value) => {
    setConfig(prev => ({
      ...prev,
      [database]: {
        ...prev[database],
        [field]: value
      }
    }));
  };

  const testConnection = async (database) => {
    setLoading(true);
    try {
      const response = await fetch(`/api/admin/config/test/${database}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config[database])
      });
      
      const result = await response.json();
      setTestResults(prev => ({
        ...prev,
        [database]: result
      }));
    } catch (error) {
      setTestResults(prev => ({
        ...prev,
        [database]: { success: false, message: error.message }
      }));
    } finally {
      setLoading(false);
    }
  };

  const saveConfig = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/admin/config/databases', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      
      if (response.ok) {
        alert('Configuration saved successfully!');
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
    <div className="database-config">
      <div className="config-header">
        <h2>Database Configuration</h2>
        <p>Configure Elasticsearch and S3 storage for the platform</p>
      </div>

      {/* Elasticsearch Configuration */}
      <div className="config-section">
        <div className="section-header">
          <h3>Elasticsearch</h3>
          <label className="toggle-switch">
            <input
              type="checkbox"
              checked={config.elasticsearch.enabled}
              onChange={(e) => handleInputChange('elasticsearch', 'enabled', e.target.checked)}
            />
            <span className="slider"></span>
          </label>
        </div>

        {config.elasticsearch.enabled && (
          <div className="config-form">
            <div className="form-row">
              <div className="form-group">
                <label>Host</label>
                <input
                  type="text"
                  placeholder="localhost or elasticsearch.example.com"
                  value={config.elasticsearch.host}
                  onChange={(e) => handleInputChange('elasticsearch', 'host', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Port</label>
                <input
                  type="number"
                  value={config.elasticsearch.port}
                  onChange={(e) => handleInputChange('elasticsearch', 'port', parseInt(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Username</label>
                <input
                  type="text"
                  value={config.elasticsearch.username}
                  onChange={(e) => handleInputChange('elasticsearch', 'username', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Password</label>
                <input
                  type="password"
                  value={config.elasticsearch.password}
                  onChange={(e) => handleInputChange('elasticsearch', 'password', e.target.value)}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Index Prefix</label>
                <input
                  type="text"
                  value={config.elasticsearch.index_prefix}
                  onChange={(e) => handleInputChange('elasticsearch', 'index_prefix', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Connection Timeout (s)</label>
                <input
                  type="number"
                  value={config.elasticsearch.connection_timeout}
                  onChange={(e) => handleInputChange('elasticsearch', 'connection_timeout', parseInt(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group checkbox-group">
                <label>
                  <input
                    type="checkbox"
                    checked={config.elasticsearch.ssl}
                    onChange={(e) => handleInputChange('elasticsearch', 'ssl', e.target.checked)}
                  />
                  Use SSL
                </label>
              </div>
              <div className="form-group checkbox-group">
                <label>
                  <input
                    type="checkbox"
                    checked={config.elasticsearch.verify_certs}
                    onChange={(e) => handleInputChange('elasticsearch', 'verify_certs', e.target.checked)}
                  />
                  Verify Certificates
                </label>
              </div>
            </div>

            <div className="test-section">
              <button 
                className="btn-test"
                onClick={() => testConnection('elasticsearch')}
                disabled={loading}
              >
                Test Connection
              </button>
              {testResults.elasticsearch && (
                <div className={`test-result ${testResults.elasticsearch.success ? 'success' : 'error'}`}>
                  {testResults.elasticsearch.message}
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {/* S3 Configuration */}
      <div className="config-section">
        <div className="section-header">
          <h3>S3 Storage</h3>
          <label className="toggle-switch">
            <input
              type="checkbox"
              checked={config.s3.enabled}
              onChange={(e) => handleInputChange('s3', 'enabled', e.target.checked)}
            />
            <span className="slider"></span>
          </label>
        </div>

        {config.s3.enabled && (
          <div className="config-form">
            <div className="form-row">
              <div className="form-group">
                <label>Endpoint</label>
                <input
                  type="text"
                  placeholder="s3.ap-south-1.amazonaws.com"
                  value={config.s3.endpoint}
                  onChange={(e) => handleInputChange('s3', 'endpoint', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Bucket Name</label>
                <input
                  type="text"
                  placeholder="navigate-india-documents"
                  value={config.s3.bucket_name}
                  onChange={(e) => handleInputChange('s3', 'bucket_name', e.target.value)}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Access Key ID</label>
                <input
                  type="text"
                  value={config.s3.access_key_id}
                  onChange={(e) => handleInputChange('s3', 'access_key_id', e.target.value)}
                />
              </div>
              <div className="form-group">
                <label>Secret Access Key</label>
                <input
                  type="password"
                  value={config.s3.secret_access_key}
                  onChange={(e) => handleInputChange('s3', 'secret_access_key', e.target.value)}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Region</label>
                <select
                  value={config.s3.region}
                  onChange={(e) => handleInputChange('s3', 'region', e.target.value)}
                >
                  <option value="ap-south-1">Asia Pacific (Mumbai)</option>
                  <option value="ap-south-2">Asia Pacific (Hyderabad)</option>
                  <option value="us-east-1">US East (N. Virginia)</option>
                  <option value="us-west-2">US West (Oregon)</option>
                  <option value="eu-west-1">Europe (Ireland)</option>
                </select>
              </div>
              <div className="form-group">
                <label>Max Upload Size (MB)</label>
                <input
                  type="number"
                  value={config.s3.max_upload_size_mb}
                  onChange={(e) => handleInputChange('s3', 'max_upload_size_mb', parseInt(e.target.value))}
                />
              </div>
            </div>

            <div className="form-row">
              <div className="form-group checkbox-group">
                <label>
                  <input
                    type="checkbox"
                    checked={config.s3.use_ssl}
                    onChange={(e) => handleInputChange('s3', 'use_ssl', e.target.checked)}
                  />
                  Use SSL
                </label>
              </div>
              <div className="form-group checkbox-group">
                <label>
                  <input
                    type="checkbox"
                    checked={config.s3.path_style}
                    onChange={(e) => handleInputChange('s3', 'path_style', e.target.checked)}
                  />
                  Path Style Access
                </label>
              </div>
            </div>

            <div className="test-section">
              <button 
                className="btn-test"
                onClick={() => testConnection('s3')}
                disabled={loading}
              >
                Test Connection
              </button>
              {testResults.s3 && (
                <div className={`test-result ${testResults.s3.success ? 'success' : 'error'}`}>
                  {testResults.s3.message}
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

export default DatabaseConfig;
