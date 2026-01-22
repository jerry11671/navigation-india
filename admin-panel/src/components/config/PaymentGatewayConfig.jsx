import React, { useState, useEffect } from 'react';
import './PaymentGatewayConfig.css';

const PaymentGatewayConfig = () => {
  const [config, setConfig] = useState({
    active_provider: 'razorpay',
    providers: {
      razorpay: {
        enabled: true,
        key_id: '',
        key_secret: '',
        webhook_secret: '',
        account_id: '',
        mode: 'live',
        auto_capture: true,
        currency: 'INR',
        timeout: 30
      },
      payu: {
        enabled: false,
        merchant_key: '',
        merchant_salt: '',
        mode: 'live',
        currency: 'INR',
        timeout: 30
      },
      stripe: {
        enabled: false,
        publishable_key: '',
        secret_key: '',
        webhook_secret: '',
        mode: 'live',
        currency: 'INR',
        timeout: 30
      },
      ccavenue: {
        enabled: false,
        merchant_id: '',
        access_code: '',
        working_key: '',
        mode: 'live',
        currency: 'INR',
        timeout: 30
      },
      paytm: {
        enabled: false,
        merchant_id: '',
        merchant_key: '',
        website: '',
        industry_type: 'Retail',
        mode: 'production',
        currency: 'INR',
        timeout: 30
      },
      upi: {
        enabled: true,
        provider: 'razorpay',
        merchant_vpa: '',
        qr_code_enabled: true,
        intent_flow_enabled: true,
        collect_flow_enabled: true,
        autopay_enabled: false,
        timeout: 60,
        max_amount: 100000
      }
    },
    regional_routing: {
      default: 'razorpay',
      karnataka: 'razorpay',
      maharashtra: 'razorpay',
      delhi: 'payu',
      tamil_nadu: 'razorpay'
    },
    failover: {
      enabled: true,
      primary: 'razorpay',
      secondary: 'payu',
      auto_switch_on_error: true,
      error_threshold: 3
    }
  });

  const [testResults, setTestResults] = useState({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await fetch('/api/admin/config/payment-gateway');
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
      }
    } catch (error) {
      console.error('Failed to fetch payment gateway config:', error);
    }
  };

  const handleProviderChange = (provider, field, value) => {
    setConfig(prev => ({
      ...prev,
      providers: {
        ...prev.providers,
        [provider]: {
          ...prev.providers[provider],
          [field]: value
        }
      }
    }));
  };

  const handleRegionalRoutingChange = (state, provider) => {
    setConfig(prev => ({
      ...prev,
      regional_routing: {
        ...prev.regional_routing,
        [state]: provider
      }
    }));
  };

  const testConnection = async (provider) => {
    setLoading(true);
    try {
      const response = await fetch(`/api/admin/config/test/payment/${provider}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config.providers[provider])
      });
      
      const result = await response.json();
      setTestResults(prev => ({
        ...prev,
        [provider]: result
      }));
    } catch (error) {
      setTestResults(prev => ({
        ...prev,
        [provider]: { success: false, message: error.message }
      }));
    } finally {
      setLoading(false);
    }
  };

  const saveConfig = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/admin/config/payment-gateway', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      
      if (response.ok) {
        alert('Payment gateway configuration saved successfully!');
      } else {
        alert('Failed to save configuration');
      }
    } catch (error) {
      alert('Error saving configuration: ' + error.message);
    } finally {
      setLoading(false);
    }
  };

  const providerInfo = {
    razorpay: { name: 'Razorpay', icon: '💳', color: '#3395FF' },
    payu: { name: 'PayU', icon: '💰', color: '#00C853' },
    stripe: { name: 'Stripe', icon: '💎', color: '#635BFF' },
    ccavenue: { name: 'CCAvenue', icon: '🏦', color: '#FF6D00' },
    paytm: { name: 'Paytm', icon: '📱', color: '#00BAF2' },
    upi: { name: 'UPI (Unified Payments)', icon: '📲', color: '#5F259F' }
  };

  const states = [
    'default', 'karnataka', 'maharashtra', 'delhi', 'tamil_nadu',
    'telangana', 'gujarat', 'rajasthan', 'uttar_pradesh', 'west_bengal'
  ];

  return (
    <div className="payment-gateway-config">
      <div className="config-header">
        <h2>Payment Gateway Configuration</h2>
        <p>Configure multiple payment providers with regional routing and failover</p>
      </div>

      {/* Active Provider */}
      <div className="active-provider-section">
        <h3>Active Provider</h3>
        <div className="provider-selector">
          {Object.keys(providerInfo).map(provider => (
            <div
              key={provider}
              className={`provider-card ${config.active_provider === provider ? 'active' : ''} ${!config.providers[provider].enabled ? 'disabled' : ''}`}
              style={{ borderColor: providerInfo[provider].color }}
              onClick={() => config.providers[provider].enabled && setConfig(prev => ({ ...prev, active_provider: provider }))}
            >
              <div className="provider-icon">{providerInfo[provider].icon}</div>
              <div className="provider-name">{providerInfo[provider].name}</div>
              {config.active_provider === provider && <span className="active-badge">Active</span>}
            </div>
          ))}
        </div>
      </div>

      {/* Provider Configurations */}
      {Object.keys(config.providers).map(provider => (
        <div key={provider} className="config-section">
          <div className="section-header">
            <div>
              <h3>{providerInfo[provider].icon} {providerInfo[provider].name}</h3>
              <span className="section-subtitle">Payment gateway integration</span>
            </div>
            <label className="toggle-switch">
              <input
                type="checkbox"
                checked={config.providers[provider].enabled}
                onChange={(e) => handleProviderChange(provider, 'enabled', e.target.checked)}
              />
              <span className="slider"></span>
            </label>
          </div>

          {config.providers[provider].enabled && (
            <div className="config-form">
              {provider === 'razorpay' && (
                <>
                  <div className="form-row">
                    <div className="form-group">
                      <label>Key ID <span className="required">*</span></label>
                      <input
                        type="text"
                        placeholder="rzp_live_..."
                        value={config.providers[provider].key_id}
                        onChange={(e) => handleProviderChange(provider, 'key_id', e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Key Secret <span className="required">*</span></label>
                      <input
                        type="password"
                        value={config.providers[provider].key_secret}
                        onChange={(e) => handleProviderChange(provider, 'key_secret', e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="form-row">
                    <div className="form-group">
                      <label>Webhook Secret</label>
                      <input
                        type="password"
                        value={config.providers[provider].webhook_secret}
                        onChange={(e) => handleProviderChange(provider, 'webhook_secret', e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Account ID</label>
                      <input
                        type="text"
                        value={config.providers[provider].account_id}
                        onChange={(e) => handleProviderChange(provider, 'account_id', e.target.value)}
                      />
                    </div>
                  </div>
                </>
              )}

              {provider === 'payu' && (
                <div className="form-row">
                  <div className="form-group">
                    <label>Merchant Key <span className="required">*</span></label>
                    <input
                      type="text"
                      value={config.providers[provider].merchant_key}
                      onChange={(e) => handleProviderChange(provider, 'merchant_key', e.target.value)}
                    />
                  </div>
                  <div className="form-group">
                    <label>Merchant Salt <span className="required">*</span></label>
                    <input
                      type="password"
                      value={config.providers[provider].merchant_salt}
                      onChange={(e) => handleProviderChange(provider, 'merchant_salt', e.target.value)}
                    />
                  </div>
                </div>
              )}

              {provider === 'stripe' && (
                <>
                  <div className="form-row">
                    <div className="form-group">
                      <label>Publishable Key <span className="required">*</span></label>
                      <input
                        type="text"
                        placeholder="pk_live_..."
                        value={config.providers[provider].publishable_key}
                        onChange={(e) => handleProviderChange(provider, 'publishable_key', e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>Secret Key <span className="required">*</span></label>
                      <input
                        type="password"
                        placeholder="sk_live_..."
                        value={config.providers[provider].secret_key}
                        onChange={(e) => handleProviderChange(provider, 'secret_key', e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="form-row">
                    <div className="form-group">
                      <label>Webhook Secret</label>
                      <input
                        type="password"
                        value={config.providers[provider].webhook_secret}
                        onChange={(e) => handleProviderChange(provider, 'webhook_secret', e.target.value)}
                      />
                    </div>
                  </div>
                </>
              )}

              {provider === 'upi' && (
                <>
                  <div className="form-row">
                    <div className="form-group">
                      <label>UPI Provider</label>
                      <select
                        value={config.providers[provider].provider}
                        onChange={(e) => handleProviderChange(provider, 'provider', e.target.value)}
                      >
                        <option value="razorpay">Razorpay</option>
                        <option value="payu">PayU</option>
                        <option value="paytm">Paytm</option>
                      </select>
                    </div>
                    <div className="form-group">
                      <label>Merchant VPA</label>
                      <input
                        type="text"
                        placeholder="merchant@ybl"
                        value={config.providers[provider].merchant_vpa}
                        onChange={(e) => handleProviderChange(provider, 'merchant_vpa', e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="form-row">
                    <div className="form-group">
                      <label>Max Amount (₹)</label>
                      <input
                        type="number"
                        value={config.providers[provider].max_amount}
                        onChange={(e) => handleProviderChange(provider, 'max_amount', parseInt(e.target.value))}
                      />
                      <small>Maximum amount per UPI transaction</small>
                    </div>
                    <div className="form-group">
                      <label>Timeout (seconds)</label>
                      <input
                        type="number"
                        value={config.providers[provider].timeout}
                        onChange={(e) => handleProviderChange(provider, 'timeout', parseInt(e.target.value))}
                      />
                    </div>
                  </div>
                  <div className="form-row">
                    <div className="form-group">
                      <label style={{display: 'flex', alignItems: 'center', gap: '8px'}}>
                        <input
                          type="checkbox"
                          checked={config.providers[provider].qr_code_enabled}
                          onChange={(e) => handleProviderChange(provider, 'qr_code_enabled', e.target.checked)}
                        />
                        Enable QR Code Payment
                      </label>
                    </div>
                    <div className="form-group">
                      <label style={{display: 'flex', alignItems: 'center', gap: '8px'}}>
                        <input
                          type="checkbox"
                          checked={config.providers[provider].intent_flow_enabled}
                          onChange={(e) => handleProviderChange(provider, 'intent_flow_enabled', e.target.checked)}
                        />
                        Enable Intent Flow
                      </label>
                    </div>
                  </div>
                  <div className="form-row">
                    <div className="form-group">
                      <label style={{display: 'flex', alignItems: 'center', gap: '8px'}}>
                        <input
                          type="checkbox"
                          checked={config.providers[provider].collect_flow_enabled}
                          onChange={(e) => handleProviderChange(provider, 'collect_flow_enabled', e.target.checked)}
                        />
                        Enable Collect Flow
                      </label>
                    </div>
                    <div className="form-group">
                      <label style={{display: 'flex', alignItems: 'center', gap: '8px'}}>
                        <input
                          type="checkbox"
                          checked={config.providers[provider].autopay_enabled}
                          onChange={(e) => handleProviderChange(provider, 'autopay_enabled', e.target.checked)}
                        />
                        Enable AutoPay/Mandate
                      </label>
                    </div>
                  </div>
                </>
              )}

              {provider !== 'upi' && <div className="form-row">
                <div className="form-group">
                  <label>Mode</label>
                  <select
                    value={config.providers[provider].mode}
                    onChange={(e) => handleProviderChange(provider, 'mode', e.target.value)}
                  >
                    <option value="test">Test</option>
                    <option value="live">Live</option>
                  </select>
                </div>
                <div className="form-group">
                  <label>Currency</label>
                  <select
                    value={config.providers[provider].currency}
                    onChange={(e) => handleProviderChange(provider, 'currency', e.target.value)}
                  >
                    <option value="INR">INR - Indian Rupee</option>
                    <option value="USD">USD - US Dollar</option>
                  </select>
                </div>
              </div>

              <div className="test-section">
                <button 
                  className="btn-test"
                  onClick={() => testConnection(provider)}
                  disabled={loading}
                >
                  Test Connection
                </button>
                {testResults[provider] && (
                  <div className={`test-result ${testResults[provider].success ? 'success' : 'error'}`}>
                    {testResults[provider].message}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      ))}

      {/* Regional Routing */}
      <div className="config-section">
        <div className="section-header">
          <h3>🗺️ Regional Routing</h3>
          <span className="section-subtitle">Route payments to different providers by state</span>
        </div>

        <div className="regional-routing-grid">
          {states.map(state => (
            <div key={state} className="routing-item">
              <label>{state.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</label>
              <select
                value={config.regional_routing[state] || 'razorpay'}
                onChange={(e) => handleRegionalRoutingChange(state, e.target.value)}
              >
                {Object.keys(config.providers)
                  .filter(p => config.providers[p].enabled)
                  .map(provider => (
                    <option key={provider} value={provider}>
                      {providerInfo[provider].name}
                    </option>
                  ))}
              </select>
            </div>
          ))}
        </div>
      </div>

      {/* Failover Configuration */}
      <div className="config-section">
        <div className="section-header">
          <div>
            <h3>🔄 Failover Configuration</h3>
            <span className="section-subtitle">Automatic fallback when primary gateway fails</span>
          </div>
          <label className="toggle-switch">
            <input
              type="checkbox"
              checked={config.failover.enabled}
              onChange={(e) => setConfig(prev => ({
                ...prev,
                failover: { ...prev.failover, enabled: e.target.checked }
              }))}
            />
            <span className="slider"></span>
          </label>
        </div>

        {config.failover.enabled && (
          <div className="config-form">
            <div className="form-row">
              <div className="form-group">
                <label>Primary Gateway</label>
                <select
                  value={config.failover.primary}
                  onChange={(e) => setConfig(prev => ({
                    ...prev,
                    failover: { ...prev.failover, primary: e.target.value }
                  }))}
                >
                  {Object.keys(config.providers)
                    .filter(p => config.providers[p].enabled)
                    .map(provider => (
                      <option key={provider} value={provider}>
                        {providerInfo[provider].name}
                      </option>
                    ))}
                </select>
              </div>
              <div className="form-group">
                <label>Secondary Gateway</label>
                <select
                  value={config.failover.secondary}
                  onChange={(e) => setConfig(prev => ({
                    ...prev,
                    failover: { ...prev.failover, secondary: e.target.value }
                  }))}
                >
                  {Object.keys(config.providers)
                    .filter(p => config.providers[p].enabled && p !== config.failover.primary)
                    .map(provider => (
                      <option key={provider} value={provider}>
                        {providerInfo[provider].name}
                      </option>
                    ))}
                </select>
              </div>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label>Error Threshold</label>
                <input
                  type="number"
                  min="1"
                  max="10"
                  value={config.failover.error_threshold}
                  onChange={(e) => setConfig(prev => ({
                    ...prev,
                    failover: { ...prev.failover, error_threshold: parseInt(e.target.value) }
                  }))}
                />
                <small>Switch to secondary after N consecutive errors</small>
              </div>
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

export default PaymentGatewayConfig;
