/**
 * Billing Tracker Dashboard
 * Track all third-party services costs and usage
 */
import React, { useState, useEffect } from 'react';
import {
  PieChart, Pie, Cell, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';
import './BillingTracker.css';

const COLORS = ['#ef4444', '#f59e0b', '#10b981', '#3b82f6', '#8b5cf6', '#ec4899'];

export default function BillingTracker() {
  const [services, setServices] = useState([
    {
      id: 1,
      name: 'Razorpay',
      category: 'Payment Gateway',
      status: 'active',
      billing: 'transaction',
      rate: '2%',
      monthlyCost: 12000,
      annualCost: 144000,
      usage: '₹6L processed',
      critical: 'high',
      canReplace: false,
      replacement: 'Cannot replace (requires RBI license)',
      config: 'RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET',
      location: 'subscription-service/.env'
    },
    {
      id: 2,
      name: 'Google Cloud Platform',
      category: 'Infrastructure',
      status: 'active',
      billing: 'monthly',
      rate: 'Usage-based',
      monthlyCost: 3500,
      annualCost: 42000,
      usage: 'Cloud Logging, Storage',
      critical: 'medium',
      canReplace: true,
      replacement: 'AWS/Azure (similar cost)',
      config: 'GCP_PROJECT_ID',
      location: 'Global .env'
    },
    {
      id: 3,
      name: 'MSG91',
      category: 'Communications',
      status: 'active',
      billing: 'prepaid',
      rate: '₹0.25-0.40/SMS',
      monthlyCost: 1250,
      annualCost: 15000,
      usage: '50K SMS/month',
      critical: 'high',
      canReplace: true,
      replacement: 'Twilio/AWS SNS (similar cost)',
      config: 'MSG91_API_KEY, MSG91_SENDER_ID',
      location: 'communications-service/.env',
      note: 'User has existing credits'
    },
    {
      id: 4,
      name: 'Navigate Maps (Custom)',
      category: 'Maps & Location',
      status: 'active',
      billing: 'free',
      rate: 'Self-built',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Unlimited tiles, routing, tracking (OSM + OSRM)',
      critical: 'high',
      canReplace: false,
      replacement: 'N/A (our custom solution - superior to Google Maps)',
      config: 'Maps-backend services',
      location: 'Maps-backend/',
      savings: '₹50K/year saved (vs Google Maps)',
      note: 'Proven at 1.5M+ concurrent users'
    },
    {
      id: 5,
      name: 'Firebase FCM',
      category: 'Communications',
      status: 'active',
      billing: 'free',
      rate: 'Free tier',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Unlimited push notifications',
      critical: 'high',
      canReplace: true,
      replacement: 'OneSignal (free tier)',
      config: 'FCM_SERVER_KEY, FIREBASE_PROJECT_ID',
      location: 'communications-service/.env'
    },
    {
      id: 6,
      name: 'API Setu',
      category: 'Government API',
      status: 'active',
      billing: 'free',
      rate: 'Free (Govt)',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Aadhaar/PAN verification',
      critical: 'high',
      canReplace: false,
      replacement: 'No alternative (govt monopoly)',
      config: 'API_SETU_CLIENT_ID, API_SETU_CLIENT_SECRET',
      location: 'identity-service/.env'
    },
    {
      id: 7,
      name: 'DigiLocker',
      category: 'Government API',
      status: 'active',
      billing: 'free',
      rate: 'Free (Govt)',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Document verification',
      critical: 'high',
      canReplace: false,
      replacement: 'No alternative (govt monopoly)',
      config: 'DIGILOCKER_CLIENT_ID, DIGILOCKER_CLIENT_SECRET',
      location: 'fleet-service/.env'
    },
    {
      id: 8,
      name: 'PostgreSQL',
      category: 'Infrastructure',
      status: 'active',
      billing: 'free',
      rate: 'Self-hosted',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Primary database',
      critical: 'high',
      canReplace: true,
      replacement: 'MySQL/MariaDB (free)',
      config: 'DATABASE_URL',
      location: 'All services'
    },
    {
      id: 9,
      name: 'Redis',
      category: 'Infrastructure',
      status: 'active',
      billing: 'free',
      rate: 'Self-hosted',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Cache, sessions',
      critical: 'high',
      canReplace: true,
      replacement: 'Memcached (free)',
      config: 'REDIS_URL',
      location: 'All services'
    },
    {
      id: 10,
      name: 'Custom Monitoring',
      category: 'Monitoring',
      status: 'active',
      billing: 'free',
      rate: 'Self-built',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Replaces Grafana/Prometheus',
      critical: 'medium',
      canReplace: false,
      replacement: 'N/A (our custom solution)',
      savings: '₹48K-3L/year saved',
      location: 'monitoring-service'
    },
    {
      id: 11,
      name: 'Custom Error Tracking',
      category: 'Monitoring',
      status: 'active',
      billing: 'free',
      rate: 'Self-built',
      monthlyCost: 0,
      annualCost: 0,
      usage: 'Replaces Sentry',
      critical: 'medium',
      canReplace: false,
      replacement: 'N/A (our custom solution)',
      savings: '₹30K-1L/year saved',
      location: 'error-tracking-service'
    },
  ]);

  const [selectedService, setSelectedService] = useState(null);
  const [filter, setFilter] = useState('all'); // all, billed, free

  const totalMonthlyCost = services.reduce((sum, s) => sum + s.monthlyCost, 0);
  const totalAnnualCost = services.reduce((sum, s) => sum + s.annualCost, 0);
  const billedServices = services.filter(s => s.monthlyCost > 0);
  const freeServices = services.filter(s => s.monthlyCost === 0);

  const costByCategory = Object.entries(
    services.reduce((acc, service) => {
      acc[service.category] = (acc[service.category] || 0) + service.monthlyCost;
      return acc;
    }, {})
  ).map(([name, value]) => ({ name, value }));

  const filteredServices = services.filter(s => {
    if (filter === 'billed') return s.monthlyCost > 0;
    if (filter === 'free') return s.monthlyCost === 0;
    return true;
  });

  const getCriticalityColor = (level) => {
    switch (level) {
      case 'high': return '#ef4444';
      case 'medium': return '#f59e0b';
      case 'low': return '#10b981';
      default: return '#6b7280';
    }
  };

  return (
    <div className="billing-tracker">
      <div className="header">
        <h1>💰 Third-Party Services & Billing Tracker</h1>
        <div className="header-stats">
          <div className="stat-card">
            <span className="stat-label">Total Services</span>
            <span className="stat-value">{services.length}</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Billed Services</span>
            <span className="stat-value">{billedServices.length}</span>
          </div>
          <div className="stat-card">
            <span className="stat-label">Monthly Cost</span>
            <span className="stat-value">₹{totalMonthlyCost.toLocaleString()}</span>
          </div>
          <div className="stat-card highlight">
            <span className="stat-label">Annual Cost</span>
            <span className="stat-value">₹{totalAnnualCost.toLocaleString()}</span>
          </div>
        </div>
      </div>

      {/* Cost by Category Pie Chart */}
      <div className="section">
        <h2>Cost Distribution by Category</h2>
        <div className="chart-container">
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={costByCategory.filter(c => c.value > 0)}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                outerRadius={100}
                fill="#8884d8"
                dataKey="value"
              >
                {costByCategory.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip formatter={(value) => `₹${value.toLocaleString()}/month`} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Services Table */}
      <div className="section">
        <div className="section-header">
          <h2>All Services</h2>
          <div className="filters">
            <button 
              className={filter === 'all' ? 'active' : ''}
              onClick={() => setFilter('all')}
            >
              All ({services.length})
            </button>
            <button 
              className={filter === 'billed' ? 'active' : ''}
              onClick={() => setFilter('billed')}
            >
              Billed ({billedServices.length})
            </button>
            <button 
              className={filter === 'free' ? 'active' : ''}
              onClick={() => setFilter('free')}
            >
              Free ({freeServices.length})
            </button>
          </div>
        </div>

        <div className="services-table">
          <table>
            <thead>
              <tr>
                <th>Service</th>
                <th>Category</th>
                <th>Billing</th>
                <th>Monthly Cost</th>
                <th>Annual Cost</th>
                <th>Critical</th>
                <th>Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredServices.map(service => (
                <tr key={service.id} className={service.monthlyCost === 0 ? 'free-service' : ''}>
                  <td>
                    <div className="service-name">
                      {service.name}
                      {service.note && <span className="service-note">⚠️ {service.note}</span>}
                    </div>
                  </td>
                  <td>{service.category}</td>
                  <td>
                    <span className={`billing-badge ${service.billing}`}>
                      {service.billing}
                    </span>
                  </td>
                  <td className="cost-cell">
                    {service.monthlyCost === 0 ? 
                      <span className="free-badge">FREE</span> : 
                      `₹${service.monthlyCost.toLocaleString()}`
                    }
                  </td>
                  <td className="cost-cell">
                    {service.annualCost === 0 ? 
                      <span className="free-badge">FREE</span> : 
                      `₹${service.annualCost.toLocaleString()}`
                    }
                  </td>
                  <td>
                    <span 
                      className="critical-badge"
                      style={{ background: `${getCriticalityColor(service.critical)}20`, color: getCriticalityColor(service.critical) }}
                    >
                      {service.critical}
                    </span>
                  </td>
                  <td>
                    <span className={`status-badge ${service.status}`}>
                      {service.status}
                    </span>
                  </td>
                  <td>
                    <button 
                      className="btn-details"
                      onClick={() => setSelectedService(service)}
                    >
                      Details
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Savings Summary */}
      <div className="section savings-section">
        <h2>💰 Cost Optimization Summary</h2>
        <div className="savings-grid">
          <div className="savings-card">
            <div className="savings-title">Removed Grafana</div>
            <div className="savings-amount">₹48K-3L/year saved</div>
            <div className="savings-note">Replaced with custom monitoring</div>
          </div>
          <div className="savings-card">
            <div className="savings-title">Removed Prometheus</div>
            <div className="savings-amount">₹48K-2L/year saved</div>
            <div className="savings-note">Custom metrics collection</div>
          </div>
          <div className="savings-card">
            <div className="savings-title">Removed Sentry</div>
            <div className="savings-amount">₹30K-1L/year saved</div>
            <div className="savings-note">Custom error tracking</div>
          </div>
          <div className="savings-card">
            <div className="savings-title">Removed Elasticsearch</div>
            <div className="savings-amount">₹96K-6L/year saved</div>
            <div className="savings-note">PostgreSQL full-text search</div>
          </div>
          <div className="savings-card highlight">
            <div className="savings-title">Total Annual Savings</div>
            <div className="savings-amount">₹2.2L-12L/year</div>
            <div className="savings-note">By building custom solutions</div>
          </div>
        </div>
      </div>

      {/* Service Details Modal */}
      {selectedService && (
        <div className="modal-overlay" onClick={() => setSelectedService(null)}>
          <div className="modal-content" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{selectedService.name}</h2>
              <button className="modal-close" onClick={() => setSelectedService(null)}>×</button>
            </div>
            
            <div className="modal-body">
              <div className="detail-grid">
                <div className="detail-item">
                  <span className="detail-label">Category:</span>
                  <span className="detail-value">{selectedService.category}</span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Billing Type:</span>
                  <span className="detail-value">{selectedService.billing}</span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Rate:</span>
                  <span className="detail-value">{selectedService.rate}</span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Monthly Cost:</span>
                  <span className="detail-value">
                    {selectedService.monthlyCost === 0 ? 'FREE' : `₹${selectedService.monthlyCost.toLocaleString()}`}
                  </span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Annual Cost:</span>
                  <span className="detail-value">
                    {selectedService.annualCost === 0 ? 'FREE' : `₹${selectedService.annualCost.toLocaleString()}`}
                  </span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Usage:</span>
                  <span className="detail-value">{selectedService.usage}</span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Critical Level:</span>
                  <span 
                    className="detail-value"
                    style={{ color: getCriticalityColor(selectedService.critical) }}
                  >
                    {selectedService.critical.toUpperCase()}
                  </span>
                </div>
                
                <div className="detail-item">
                  <span className="detail-label">Can Replace:</span>
                  <span className="detail-value">{selectedService.canReplace ? 'Yes' : 'No'}</span>
                </div>
              </div>
              
              <div className="detail-section">
                <h3>Configuration</h3>
                <div className="config-info">
                  <div><strong>Variables:</strong> <code>{selectedService.config}</code></div>
                  <div><strong>Location:</strong> <code>{selectedService.location}</code></div>
                </div>
              </div>
              
              <div className="detail-section">
                <h3>Replacement Options</h3>
                <p>{selectedService.replacement}</p>
              </div>
              
              {selectedService.savings && (
                <div className="detail-section savings-highlight">
                  <h3>💰 Savings</h3>
                  <p className="savings-text">{selectedService.savings}</p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
