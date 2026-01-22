import React, { useState, useEffect } from 'react';
import './LLMConfig.css';

const LLMConfig = () => {
  const [config, setConfig] = useState({
    provider: 'openai',
    providers: {
      openai: {
        enabled: true,
        api_key: '',
        organization_id: '',
        model: 'gpt-4-turbo-preview',
        temperature: 0.7,
        max_tokens: 4096,
        endpoint: 'https://api.openai.com/v1',
        timeout: 30,
        retry_attempts: 3
      },
      anthropic: {
        enabled: false,
        api_key: '',
        model: 'claude-3-opus-20240229',
        temperature: 0.7,
        max_tokens: 4096,
        endpoint: 'https://api.anthropic.com/v1',
        timeout: 30,
        retry_attempts: 3
      },
      google: {
        enabled: false,
        api_key: '',
        model: 'gemini-pro',
        temperature: 0.7,
        max_tokens: 4096,
        endpoint: 'https://generativelanguage.googleapis.com/v1',
        timeout: 30,
        retry_attempts: 3
      },
      azure_openai: {
        enabled: false,
        api_key: '',
        endpoint: '',
        deployment_name: '',
        api_version: '2024-02-01',
        temperature: 0.7,
        max_tokens: 4096,
        timeout: 30,
        retry_attempts: 3
      },
      cohere: {
        enabled: false,
        api_key: '',
        model: 'command-r-plus',
        temperature: 0.7,
        max_tokens: 4096,
        endpoint: 'https://api.cohere.ai/v1',
        timeout: 30,
        retry_attempts: 3
      },
      huggingface: {
        enabled: false,
        api_key: '',
        model: '',
        endpoint: '',
        temperature: 0.7,
        max_tokens: 4096,
        timeout: 30,
        retry_attempts: 3
      },
      ollama: {
        enabled: false,
        endpoint: 'http://localhost:11434',
        model: 'llama2',
        temperature: 0.7,
        max_tokens: 4096,
        timeout: 30,
        retry_attempts: 3
      }
    },
    use_cases: {
      customer_support: 'openai',
      driver_matching: 'openai',
      fraud_detection: 'openai',
      demand_prediction: 'google',
      sentiment_analysis: 'anthropic',
      document_processing: 'openai'
    }
  });

  const [testResults, setTestResults] = useState({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    fetchConfig();
  }, []);

  const fetchConfig = async () => {
    try {
      const response = await fetch('/api/admin/config/llm');
      if (response.ok) {
        const data = await response.json();
        setConfig(data);
      }
    } catch (error) {
      console.error('Failed to fetch LLM config:', error);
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

  const handleUseCaseChange = (useCase, provider) => {
    setConfig(prev => ({
      ...prev,
      use_cases: {
        ...prev.use_cases,
        [useCase]: provider
      }
    }));
  };

  const setActiveProvider = (provider) => {
    setConfig(prev => ({ ...prev, provider }));
  };

  const testConnection = async (provider) => {
    setLoading(true);
    try {
      const response = await fetch(`/api/admin/config/test/llm/${provider}`, {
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
      const response = await fetch('/api/admin/config/llm', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(config)
      });
      
      if (response.ok) {
        alert('LLM configuration saved successfully!');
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
    openai: { name: 'OpenAI (GPT-4)', icon: '🤖', description: 'Industry-leading GPT models' },
    anthropic: { name: 'Anthropic (Claude)', icon: '🧠', description: 'Advanced reasoning and safety' },
    google: { name: 'Google (Gemini)', icon: '🔍', description: 'Multimodal AI capabilities' },
    azure_openai: { name: 'Azure OpenAI', icon: '☁️', description: 'Enterprise OpenAI on Azure' },
    cohere: { name: 'Cohere', icon: '⚡', description: 'Production-ready language AI' },
    huggingface: { name: 'Hugging Face', icon: '🤗', description: 'Open-source models' },
    ollama: { name: 'Ollama (Local)', icon: '💻', description: 'Self-hosted models' }
  };

  return (
    <div className="llm-config">
      <div className="config-header">
        <h2>LLM Provider Configuration</h2>
        <p>Configure AI/ML providers for intelligent features across the platform</p>
      </div>

      {/* Active Provider Selector */}
      <div className="active-provider-section">
        <h3>Active Provider</h3>
        <div className="provider-selector">
          {Object.keys(providerInfo).map(provider => (
            <div
              key={provider}
              className={`provider-card ${config.provider === provider ? 'active' : ''} ${!config.providers[provider].enabled ? 'disabled' : ''}`}
              onClick={() => config.providers[provider].enabled && setActiveProvider(provider)}
            >
              <div className="provider-icon">{providerInfo[provider].icon}</div>
              <div className="provider-name">{providerInfo[provider].name}</div>
              {config.provider === provider && <span className="active-badge">Active</span>}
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
              <span className="section-subtitle">{providerInfo[provider].description}</span>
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
              <div className="form-row">
                <div className="form-group">
                  <label>API Key {provider !== 'ollama' && <span className="required">*</span>}</label>
                  <input
                    type="password"
                    placeholder="sk-..."
                    value={config.providers[provider].api_key || ''}
                    onChange={(e) => handleProviderChange(provider, 'api_key', e.target.value)}
                  />
                </div>
                <div className="form-group">
                  <label>Model</label>
                  <input
                    type="text"
                    placeholder="e.g., gpt-4-turbo-preview"
                    value={config.providers[provider].model || ''}
                    onChange={(e) => handleProviderChange(provider, 'model', e.target.value)}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Endpoint URL</label>
                  <input
                    type="text"
                    placeholder="https://api.provider.com/v1"
                    value={config.providers[provider].endpoint || ''}
                    onChange={(e) => handleProviderChange(provider, 'endpoint', e.target.value)}
                  />
                </div>
                {provider === 'openai' && (
                  <div className="form-group">
                    <label>Organization ID (optional)</label>
                    <input
                      type="text"
                      placeholder="org-..."
                      value={config.providers[provider].organization_id || ''}
                      onChange={(e) => handleProviderChange(provider, 'organization_id', e.target.value)}
                    />
                  </div>
                )}
                {provider === 'azure_openai' && (
                  <>
                    <div className="form-group">
                      <label>Deployment Name</label>
                      <input
                        type="text"
                        value={config.providers[provider].deployment_name || ''}
                        onChange={(e) => handleProviderChange(provider, 'deployment_name', e.target.value)}
                      />
                    </div>
                    <div className="form-group">
                      <label>API Version</label>
                      <input
                        type="text"
                        value={config.providers[provider].api_version || ''}
                        onChange={(e) => handleProviderChange(provider, 'api_version', e.target.value)}
                      />
                    </div>
                  </>
                )}
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Temperature (0-2)</label>
                  <input
                    type="number"
                    min="0"
                    max="2"
                    step="0.1"
                    value={config.providers[provider].temperature}
                    onChange={(e) => handleProviderChange(provider, 'temperature', parseFloat(e.target.value))}
                  />
                  <small>Lower = more focused, Higher = more creative</small>
                </div>
                <div className="form-group">
                  <label>Max Tokens</label>
                  <input
                    type="number"
                    value={config.providers[provider].max_tokens}
                    onChange={(e) => handleProviderChange(provider, 'max_tokens', parseInt(e.target.value))}
                  />
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Timeout (seconds)</label>
                  <input
                    type="number"
                    value={config.providers[provider].timeout}
                    onChange={(e) => handleProviderChange(provider, 'timeout', parseInt(e.target.value))}
                  />
                </div>
                <div className="form-group">
                  <label>Retry Attempts</label>
                  <input
                    type="number"
                    min="0"
                    max="10"
                    value={config.providers[provider].retry_attempts}
                    onChange={(e) => handleProviderChange(provider, 'retry_attempts', parseInt(e.target.value))}
                  />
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
                    {testResults[provider].model && <span> (Model: {testResults[provider].model})</span>}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      ))}

      {/* Use Case Mapping */}
      <div className="config-section">
        <div className="section-header">
          <h3>🎯 Use Case Mapping</h3>
          <span className="section-subtitle">Assign specific providers to different use cases</span>
        </div>

        <div className="use-case-grid">
          {Object.keys(config.use_cases).map(useCase => (
            <div key={useCase} className="use-case-item">
              <label>{useCase.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</label>
              <select
                value={config.use_cases[useCase]}
                onChange={(e) => handleUseCaseChange(useCase, e.target.value)}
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

export default LLMConfig;
