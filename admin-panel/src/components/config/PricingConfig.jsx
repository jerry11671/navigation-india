import React, { useState, useEffect } from 'react';
import { Card, CardHeader, CardContent, CardTitle } from '../ui/card';
import { Alert, AlertDescription } from '../ui/alert';
import './PricingConfig.css';

const API_BASE_URL = process.env.REACT_APP_API_BASE_URL || 'http://localhost:8000';

const PricingConfig = () => {
  const [activeTab, setActiveTab] = useState('tax');
  const [vehicleType, setVehicleType] = useState('sedan');
  const [taxRates, setTaxRates] = useState({});
  const [commissionRates, setCommissionRates] = useState({});
  const [premiumPlans, setPremiumPlans] = useState([]);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);

  const VEHICLE_TYPES = [
    { key: 'auto', label: 'Auto (3-Wheeler)', icon: '🛺' },
    { key: 'sedan', label: 'Sedan (4-Seater)', icon: '🚗' },
    { key: 'suv', label: 'SUV (6-Seater)', icon: '🚙' },
    { key: 'luxury', label: 'Luxury Premium', icon: '🚘' },
    { key: 'bike', label: 'Bike (2-Wheeler)', icon: '🏍️' },
  ];

  useEffect(() => {
    if (activeTab === 'tax') {
      fetchTaxRates(vehicleType);
    } else if (activeTab === 'commission') {
      fetchCommissionRates(vehicleType);
    } else if (activeTab === 'premium') {
      fetchPremiumPlans();
    }
  }, [activeTab, vehicleType]);

  const fetchTaxRates = async (vtype) => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/pricing/tax-rates/${vtype}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setTaxRates(data.config || getDefaultTaxRates(vtype));
      } else {
        setTaxRates(getDefaultTaxRates(vtype));
      }
    } catch (error) {
      console.error('Failed to fetch tax rates:', error);
      setTaxRates(getDefaultTaxRates(vtype));
    }
    setLoading(false);
  };

  const fetchCommissionRates = async (vtype) => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/pricing/commission/${vtype}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setCommissionRates(data.config || getDefaultCommission(vtype));
      } else {
        setCommissionRates(getDefaultCommission(vtype));
      }
    } catch (error) {
      console.error('Failed to fetch commission rates:', error);
      setCommissionRates(getDefaultCommission(vtype));
    }
    setLoading(false);
  };

  const fetchPremiumPlans = async () => {
    setLoading(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/pricing/premium-plans`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setPremiumPlans(data.premium_plans || getDefaultPremiumPlans());
      } else {
        setPremiumPlans(getDefaultPremiumPlans());
      }
    } catch (error) {
      console.error('Failed to fetch premium plans:', error);
      setPremiumPlans(getDefaultPremiumPlans());
    }
    setLoading(false);
  };

  const getDefaultTaxRates = (vtype) => ({
    vehicle_type: vtype,
    base_fare: vtype === 'auto' ? 30 : vtype === 'luxury' ? 100 : 50,
    per_km_rate: vtype === 'auto' ? 8 : vtype === 'luxury' ? 25 : 12,
    per_minute_rate: vtype === 'auto' ? 1 : vtype === 'luxury' ? 5 : 2,
    platform_fee_percentage: 20,
    apply_gst: true,
    cgst_rate: 9.0,
    sgst_rate: 9.0,
    igst_rate: 18.0,
    sac_code: '996411'
  });

  const getDefaultCommission = (vtype) => ({
    vehicle_type: vtype,
    commission_type: 'percentage',
    commission_rate: 20,
    minimum_amount: 10,
    maximum_amount: 500
  });

  const getDefaultPremiumPlans = () => [
    {
      plan_name: 'Basic',
      monthly_fee: 0,
      commission_rate: 20,
      benefits: ['Standard commission', 'Basic support'],
      active: true
    },
    {
      plan_name: 'Pro',
      monthly_fee: 299,
      commission_rate: 15,
      benefits: ['15% commission (save 5%)', 'Priority support', 'Weekly settlements'],
      active: true
    },
    {
      plan_name: 'Elite',
      monthly_fee: 599,
      commission_rate: 10,
      benefits: ['10% commission (save 10%)', 'Premium support', 'Daily settlements', 'Zero cancellation penalty'],
      active: true
    }
  ];

  const handleSaveTaxRates = async () => {
    setSaving(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/pricing/tax-rates`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(taxRates)
      });

      if (response.ok) {
        alert('✅ Tax rates updated successfully!\n\nChanges are effective immediately for all new bookings.');
      } else {
        const error = await response.json();
        alert(`❌ Failed to save: ${error.detail}`);
      }
    } catch (error) {
      alert(`❌ Error: ${error.message}`);
    }
    setSaving(false);
  };

  const handleSaveCommission = async () => {
    setSaving(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/pricing/commission`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(commissionRates)
      });

      if (response.ok) {
        alert('✅ Commission rates updated successfully!\n\nChanges are effective immediately.');
      } else {
        const error = await response.json();
        alert(`❌ Failed to save: ${error.detail}`);
      }
    } catch (error) {
      alert(`❌ Error: ${error.message}`);
    }
    setSaving(false);
  };

  const handleSavePremiumPlan = async (plan) => {
    setSaving(true);
    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`${API_BASE_URL}/api/admin/config/pricing/premium-plans`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(plan)
      });

      if (response.ok) {
        alert(`✅ Premium plan "${plan.plan_name}" updated successfully!`);
        fetchPremiumPlans();
      } else {
        const error = await response.json();
        alert(`❌ Failed to save: ${error.detail}`);
      }
    } catch (error) {
      alert(`❌ Error: ${error.message}`);
    }
    setSaving(false);
  };

  const calculateFarePreview = () => {
    const distance = 10; // km
    const duration = 20; // minutes
    
    const baseFare = parseFloat(taxRates.base_fare || 0);
    const distanceFare = distance * parseFloat(taxRates.per_km_rate || 0);
    const timeFare = duration * parseFloat(taxRates.per_minute_rate || 0);
    const subtotal = baseFare + distanceFare + timeFare;
    
    const platformFee = (subtotal * parseFloat(taxRates.platform_fee_percentage || 0)) / 100;
    
    let gstAmount = 0;
    if (taxRates.apply_gst) {
      gstAmount = (platformFee * parseFloat(taxRates.cgst_rate + taxRates.sgst_rate || 18)) / 100;
    }
    
    const total = subtotal + platformFee + gstAmount;
    
    return {
      base: baseFare.toFixed(2),
      distance: distanceFare.toFixed(2),
      time: timeFare.toFixed(2),
      subtotal: subtotal.toFixed(2),
      platformFee: platformFee.toFixed(2),
      cgst: ((platformFee * parseFloat(taxRates.cgst_rate || 0)) / 100).toFixed(2),
      sgst: ((platformFee * parseFloat(taxRates.sgst_rate || 0)) / 100).toFixed(2),
      gstTotal: gstAmount.toFixed(2),
      total: total.toFixed(2)
    };
  };

  return (
    <div className="pricing-config">
      <div className="pricing-header">
        <h1>💰 Dynamic Pricing Configuration</h1>
        <p className="subtitle">Update taxes, commission, and premium plans in real-time</p>
      </div>

      {/* Tabs */}
      <div className="pricing-tabs">
        <button 
          className={`tab ${activeTab === 'tax' ? 'active' : ''}`}
          onClick={() => setActiveTab('tax')}
        >
          📊 Tax Rates
        </button>
        <button 
          className={`tab ${activeTab === 'commission' ? 'active' : ''}`}
          onClick={() => setActiveTab('commission')}
        >
          💵 Commission
        </button>
        <button 
          className={`tab ${activeTab === 'premium' ? 'active' : ''}`}
          onClick={() => setActiveTab('premium')}
        >
          ⭐ Premium Plans
        </button>
      </div>

      {/* Vehicle Type Selector (for tax and commission tabs) */}
      {(activeTab === 'tax' || activeTab === 'commission') && (
        <div className="vehicle-selector">
          {VEHICLE_TYPES.map(vt => (
            <button
              key={vt.key}
              className={`vehicle-button ${vehicleType === vt.key ? 'active' : ''}`}
              onClick={() => setVehicleType(vt.key)}
            >
              <span className="vehicle-icon">{vt.icon}</span>
              <span className="vehicle-label">{vt.label}</span>
            </button>
          ))}
        </div>
      )}

      {/* Tax Rates Configuration */}
      {activeTab === 'tax' && !loading && (
        <div className="config-content">
          <div className="config-grid">
            {/* Fare Configuration */}
            <Card className="config-card">
              <CardHeader>
                <CardTitle>Base Fare Structure</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="form-grid">
                  <div className="form-field">
                    <label>Base Fare (₹)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={taxRates.base_fare || ''}
                      onChange={(e) => setTaxRates({...taxRates, base_fare: parseFloat(e.target.value)})}
                      className="form-input"
                    />
                  </div>
                  <div className="form-field">
                    <label>Per KM Rate (₹)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={taxRates.per_km_rate || ''}
                      onChange={(e) => setTaxRates({...taxRates, per_km_rate: parseFloat(e.target.value)})}
                      className="form-input"
                    />
                  </div>
                  <div className="form-field">
                    <label>Per Minute Rate (₹)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={taxRates.per_minute_rate || ''}
                      onChange={(e) => setTaxRates({...taxRates, per_minute_rate: parseFloat(e.target.value)})}
                      className="form-input"
                    />
                  </div>
                  <div className="form-field">
                    <label>Platform Fee (%)</label>
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      value={taxRates.platform_fee_percentage || ''}
                      onChange={(e) => setTaxRates({...taxRates, platform_fee_percentage: parseFloat(e.target.value)})}
                      className="form-input"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* GST Configuration */}
            <Card className="config-card">
              <CardHeader>
                <CardTitle>GST Configuration</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="form-grid">
                  <div className="form-field checkbox-field">
                    <label>
                      <input
                        type="checkbox"
                        checked={taxRates.apply_gst || false}
                        onChange={(e) => setTaxRates({...taxRates, apply_gst: e.target.checked})}
                      />
                      <span>Apply GST</span>
                    </label>
                  </div>
                  <div className="form-field">
                    <label>CGST Rate (%)</label>
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      value={taxRates.cgst_rate || ''}
                      onChange={(e) => setTaxRates({...taxRates, cgst_rate: parseFloat(e.target.value)})}
                      className="form-input"
                      disabled={!taxRates.apply_gst}
                    />
                  </div>
                  <div className="form-field">
                    <label>SGST Rate (%)</label>
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      value={taxRates.sgst_rate || ''}
                      onChange={(e) => setTaxRates({...taxRates, sgst_rate: parseFloat(e.target.value)})}
                      className="form-input"
                      disabled={!taxRates.apply_gst}
                    />
                  </div>
                  <div className="form-field">
                    <label>IGST Rate (%)</label>
                    <input
                      type="number"
                      step="0.1"
                      min="0"
                      max="100"
                      value={taxRates.igst_rate || ''}
                      onChange={(e) => setTaxRates({...taxRates, igst_rate: parseFloat(e.target.value)})}
                      className="form-input"
                      disabled={!taxRates.apply_gst}
                    />
                  </div>
                  <div className="form-field">
                    <label>SAC Code</label>
                    <input
                      type="text"
                      value={taxRates.sac_code || ''}
                      onChange={(e) => setTaxRates({...taxRates, sac_code: e.target.value})}
                      className="form-input"
                    />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Fare Preview */}
          <Card className="preview-card">
            <CardHeader>
              <CardTitle>💡 Fare Preview (10km, 20min ride)</CardTitle>
            </CardHeader>
            <CardContent>
              {(() => {
                const preview = calculateFarePreview();
                return (
                  <div className="fare-breakdown">
                    <div className="fare-row">
                      <span>Base Fare:</span>
                      <span>₹{preview.base}</span>
                    </div>
                    <div className="fare-row">
                      <span>Distance (10km):</span>
                      <span>₹{preview.distance}</span>
                    </div>
                    <div className="fare-row">
                      <span>Time (20min):</span>
                      <span>₹{preview.time}</span>
                    </div>
                    <div className="fare-row subtotal">
                      <span><strong>Subtotal:</strong></span>
                      <span><strong>₹{preview.subtotal}</strong></span>
                    </div>
                    <div className="fare-row">
                      <span>Platform Fee ({taxRates.platform_fee_percentage}%):</span>
                      <span>₹{preview.platformFee}</span>
                    </div>
                    {taxRates.apply_gst && (
                      <>
                        <div className="fare-row tax">
                          <span>CGST ({taxRates.cgst_rate}%):</span>
                          <span>₹{preview.cgst}</span>
                        </div>
                        <div className="fare-row tax">
                          <span>SGST ({taxRates.sgst_rate}%):</span>
                          <span>₹{preview.sgst}</span>
                        </div>
                      </>
                    )}
                    <div className="fare-row total">
                      <span><strong>Total Amount:</strong></span>
                      <span className="total-amount"><strong>₹{preview.total}</strong></span>
                    </div>
                  </div>
                );
              })()}
            </CardContent>
          </Card>

          <Alert className="warning-alert">
            <AlertDescription>
              ⚠️ <strong>Real-Time Effect:</strong> Changes will apply to all new bookings immediately 
              after saving. Existing ongoing rides will use the old rates.
            </AlertDescription>
          </Alert>

          <button 
            className="save-button-main"
            onClick={handleSaveTaxRates}
            disabled={saving}
          >
            {saving ? '💾 Saving...' : '💾 Save Tax Configuration'}
          </button>
        </div>
      )}

      {/* Commission Configuration */}
      {activeTab === 'commission' && !loading && (
        <div className="config-content">
          <Card className="config-card-full">
            <CardHeader>
              <CardTitle>Commission Structure for {VEHICLE_TYPES.find(v => v.key === vehicleType)?.label}</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="form-grid">
                <div className="form-field">
                  <label>Commission Type</label>
                  <select
                    value={commissionRates.commission_type || 'percentage'}
                    onChange={(e) => setCommissionRates({...commissionRates, commission_type: e.target.value})}
                    className="form-input"
                  >
                    <option value="percentage">Percentage (%)</option>
                    <option value="fixed">Fixed Amount (₹)</option>
                  </select>
                </div>
                <div className="form-field">
                  <label>Commission Rate {commissionRates.commission_type === 'percentage' ? '(%)' : '(₹)'}</label>
                  <input
                    type="number"
                    step="0.1"
                    value={commissionRates.commission_rate || ''}
                    onChange={(e) => setCommissionRates({...commissionRates, commission_rate: parseFloat(e.target.value)})}
                    className="form-input"
                  />
                </div>
                <div className="form-field">
                  <label>Minimum Amount (₹)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={commissionRates.minimum_amount || ''}
                    onChange={(e) => setCommissionRates({...commissionRates, minimum_amount: parseFloat(e.target.value)})}
                    className="form-input"
                  />
                </div>
                <div className="form-field">
                  <label>Maximum Amount (₹)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={commissionRates.maximum_amount || ''}
                    onChange={(e) => setCommissionRates({...commissionRates, maximum_amount: parseFloat(e.target.value) || null})}
                    className="form-input"
                    placeholder="Optional"
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          <button 
            className="save-button-main"
            onClick={handleSaveCommission}
            disabled={saving}
          >
            {saving ? '💾 Saving...' : '💾 Save Commission Rates'}
          </button>
        </div>
      )}

      {/* Premium Plans Configuration */}
      {activeTab === 'premium' && !loading && (
        <div className="config-content">
          <div className="premium-plans-grid">
            {premiumPlans.map((plan, index) => (
              <Card key={plan.plan_name} className="premium-card">
                <CardHeader>
                  <CardTitle>{plan.plan_name} Plan</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="premium-form">
                    <div className="form-field">
                      <label>Monthly Fee (₹)</label>
                      <input
                        type="number"
                        step="1"
                        value={plan.monthly_fee}
                        onChange={(e) => {
                          const updated = [...premiumPlans];
                          updated[index].monthly_fee = parseFloat(e.target.value);
                          setPremiumPlans(updated);
                        }}
                        className="form-input"
                      />
                    </div>
                    <div className="form-field">
                      <label>Commission Rate (%)</label>
                      <input
                        type="number"
                        step="0.1"
                        value={plan.commission_rate}
                        onChange={(e) => {
                          const updated = [...premiumPlans];
                          updated[index].commission_rate = parseFloat(e.target.value);
                          setPremiumPlans(updated);
                        }}
                        className="form-input"
                      />
                    </div>
                    <div className="form-field checkbox-field">
                      <label>
                        <input
                          type="checkbox"
                          checked={plan.active}
                          onChange={(e) => {
                            const updated = [...premiumPlans];
                            updated[index].active = e.target.checked;
                            setPremiumPlans(updated);
                          }}
                        />
                        <span>Active</span>
                      </label>
                    </div>
                    <div className="benefits-list">
                      <strong>Benefits:</strong>
                      <ul>
                        {plan.benefits.map((benefit, bIndex) => (
                          <li key={bIndex}>{benefit}</li>
                        ))}
                      </ul>
                    </div>
                    <button
                      className="save-plan-button"
                      onClick={() => handleSavePremiumPlan(plan)}
                      disabled={saving}
                    >
                      💾 Save {plan.plan_name}
                    </button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default PricingConfig;
