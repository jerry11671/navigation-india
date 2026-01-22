import React, { useState } from 'react';
import './SubscriptionPlans.css';

const SubscriptionPlans = () => {
  const [userType, setUserType] = useState('driver'); // 'driver' or 'customer'

  const driverPlans = [
    {
      id: 'driver_free',
      name: 'Free',
      price: 0,
      period: 'forever',
      color: '#6B7280',
      badge: null,
      features: [
        { name: 'Accept ride requests', included: true },
        { name: 'Basic earnings dashboard', included: true },
        { name: 'Customer ratings & reviews', included: true },
        { name: 'Standard support (24-48 hrs)', included: true },
        { name: 'Weekly payment settlement', included: true },
        { name: 'Gold Premium membership', included: false },
        { name: 'Vehicle delegation (POA)', included: false },
        { name: 'Advanced analytics & insights', included: false },
        { name: 'Priority support (2-4 hrs)', included: false },
        { name: 'ML bid suggestions', included: false },
        { name: 'Fleet management tools', included: false },
        { name: 'Daily payment settlement', included: false },
        { name: 'Premium driver badge', included: false },
        { name: 'Dedicated account manager', included: false },
      ],
      cta: 'Get Started Free',
      popular: false,
    },
    {
      id: 'driver_gold',
      name: 'Gold Premium',
      price: 250,
      period: '/vehicle/year',
      color: '#F59E0B',
      badge: '🌟 GOLD',
      features: [
        { name: 'Accept ride requests', included: true },
        { name: 'Basic earnings dashboard', included: true },
        { name: 'Customer ratings & reviews', included: true },
        { name: 'Standard support (24-48 hrs)', included: true },
        { name: 'Weekly payment settlement', included: true },
        { name: 'Gold Premium membership', included: true, highlight: true },
        { name: 'Vehicle delegation (POA)', included: true, highlight: true },
        { name: 'Advanced analytics & insights', included: true, highlight: true },
        { name: 'Priority support (2-4 hrs)', included: true, highlight: true },
        { name: 'ML bid suggestions', included: false },
        { name: 'Fleet management tools', included: true, highlight: true },
        { name: 'Daily payment settlement', included: false },
        { name: 'Premium driver badge', included: true, highlight: true },
        { name: 'Dedicated account manager', included: false },
      ],
      expedited: {
        price: 2500,
        duration: '24 hours',
        description: 'Fast-track approval in 24 hours instead of 15 days'
      },
      cta: 'Upgrade to Gold',
      popular: true,
    },
    {
      id: 'driver_platinum',
      name: 'Platinum',
      price: 500,
      period: '/vehicle/year',
      color: '#3B82F6',
      badge: '💎 PLATINUM',
      features: [
        { name: 'Accept ride requests', included: true },
        { name: 'Basic earnings dashboard', included: true },
        { name: 'Customer ratings & reviews', included: true },
        { name: 'Standard support (24-48 hrs)', included: true },
        { name: 'Weekly payment settlement', included: true },
        { name: 'Gold Premium membership', included: true },
        { name: 'Vehicle delegation (POA)', included: true },
        { name: 'Advanced analytics & insights', included: true },
        { name: 'Priority support (2-4 hrs)', included: true },
        { name: 'ML bid suggestions', included: true, highlight: true },
        { name: 'Fleet management tools', included: true },
        { name: 'Daily payment settlement', included: true, highlight: true },
        { name: 'Premium driver badge', included: true },
        { name: 'Dedicated account manager', included: true, highlight: true },
      ],
      cta: 'Upgrade to Platinum',
      popular: false,
    },
  ];

  const customerPlans = [
    {
      id: 'customer_free',
      name: 'Basic',
      price: 0,
      period: 'forever',
      color: '#6B7280',
      badge: null,
      features: [
        { name: 'Book rides instantly', included: true },
        { name: 'Real-time tracking', included: true },
        { name: 'Safety features (SOS, share ride)', included: true },
        { name: 'Multiple payment options', included: true },
        { name: 'Ride history & invoices', included: true },
        { name: 'Priority ride matching', included: false },
        { name: 'Zero cancellation fees (5/month)', included: false },
        { name: 'Fare discounts (10%)', included: false },
        { name: 'Airport lounge access', included: false },
        { name: 'Scheduled rides (unlimited)', included: false },
        { name: 'Premium customer support', included: false },
        { name: 'Ride credits on referrals', included: false },
      ],
      cta: 'Sign Up Free',
      popular: false,
    },
    {
      id: 'customer_plus',
      name: 'Navigate Plus',
      price: 199,
      period: '/month',
      color: '#10B981',
      badge: '⭐ PLUS',
      features: [
        { name: 'Book rides instantly', included: true },
        { name: 'Real-time tracking', included: true },
        { name: 'Safety features (SOS, share ride)', included: true },
        { name: 'Multiple payment options', included: true },
        { name: 'Ride history & invoices', included: true },
        { name: 'Priority ride matching', included: true, highlight: true },
        { name: 'Zero cancellation fees (5/month)', included: true, highlight: true },
        { name: 'Fare discounts (10%)', included: true, highlight: true },
        { name: 'Airport lounge access', included: false },
        { name: 'Scheduled rides (unlimited)', included: true, highlight: true },
        { name: 'Premium customer support', included: true, highlight: true },
        { name: 'Ride credits on referrals', included: true, highlight: true },
      ],
      cta: 'Subscribe to Plus',
      popular: true,
    },
    {
      id: 'customer_premium',
      name: 'Navigate Premium',
      price: 499,
      period: '/month',
      color: '#8B5CF6',
      badge: '👑 PREMIUM',
      features: [
        { name: 'Book rides instantly', included: true },
        { name: 'Real-time tracking', included: true },
        { name: 'Safety features (SOS, share ride)', included: true },
        { name: 'Multiple payment options', included: true },
        { name: 'Ride history & invoices', included: true },
        { name: 'Priority ride matching', included: true },
        { name: 'Zero cancellation fees (unlimited)', included: true, highlight: true },
        { name: 'Fare discounts (20%)', included: true, highlight: true },
        { name: 'Airport lounge access', included: true, highlight: true },
        { name: 'Scheduled rides (unlimited)', included: true },
        { name: 'Premium customer support (24/7)', included: true, highlight: true },
        { name: 'Ride credits on referrals (2x)', included: true, highlight: true },
      ],
      cta: 'Subscribe to Premium',
      popular: false,
    },
  ];

  const plans = userType === 'driver' ? driverPlans : customerPlans;

  return (
    <div className="subscription-plans-container">
      <div className="subscription-header">
        <h1>Choose Your Plan</h1>
        <p className="subtitle">
          {userType === 'driver' 
            ? 'Empower your driving business with Navigate premium features'
            : 'Enjoy seamless rides with Navigate subscription benefits'}
        </p>
        
        <div className="user-type-toggle">
          <button
            className={`toggle-btn ${userType === 'driver' ? 'active' : ''}`}
            onClick={() => setUserType('driver')}
          >
            For Drivers
          </button>
          <button
            className={`toggle-btn ${userType === 'customer' ? 'active' : ''}`}
            onClick={() => setUserType('customer')}
          >
            For Customers
          </button>
        </div>
      </div>

      <div className="plans-grid">
        {plans.map((plan) => (
          <div
            key={plan.id}
            className={`plan-card ${plan.popular ? 'popular' : ''}`}
            style={{ borderTopColor: plan.color }}
          >
            {plan.popular && <div className="popular-badge">MOST POPULAR</div>}
            
            {plan.badge && (
              <div className="plan-badge" style={{ backgroundColor: plan.color }}>
                {plan.badge}
              </div>
            )}

            <div className="plan-header">
              <h2 className="plan-name">{plan.name}</h2>
              <div className="plan-price">
                <span className="currency">₹</span>
                <span className="amount">{plan.price}</span>
                <span className="period">{plan.period}</span>
              </div>
            </div>

            {plan.expedited && userType === 'driver' && (
              <div className="expedited-option">
                <div className="expedited-badge">⚡ EXPEDITED</div>
                <p className="expedited-text">
                  <strong>₹{plan.expedited.price}</strong> for {plan.expedited.duration} approval
                </p>
                <small>{plan.expedited.description}</small>
              </div>
            )}

            <ul className="features-list">
              {plan.features.map((feature, idx) => (
                <li
                  key={idx}
                  className={`feature-item ${feature.included ? 'included' : 'not-included'} ${
                    feature.highlight ? 'highlight' : ''
                  }`}
                >
                  <span className="feature-icon">
                    {feature.included ? '✓' : '×'}
                  </span>
                  <span className="feature-text">{feature.name}</span>
                </li>
              ))}
            </ul>

            <button
              className="cta-button"
              style={{ backgroundColor: plan.color }}
            >
              {plan.cta}
            </button>
          </div>
        ))}
      </div>

      <div className="comparison-table-section">
        <h2>Detailed Feature Comparison</h2>
        <div className="table-responsive">
          <table className="comparison-table">
            <thead>
              <tr>
                <th className="feature-column">Features</th>
                {plans.map((plan) => (
                  <th key={plan.id} style={{ color: plan.color }}>
                    {plan.name}
                    {plan.badge && <div className="table-badge">{plan.badge}</div>}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {plans[0].features.map((_, featureIdx) => (
                <tr key={featureIdx}>
                  <td className="feature-name">
                    {plans[0].features[featureIdx].name}
                  </td>
                  {plans.map((plan) => (
                    <td key={plan.id} className="feature-value">
                      {plan.features[featureIdx].included ? (
                        <span className="check-mark" style={{ color: plan.color }}>
                          ✓
                        </span>
                      ) : (
                        <span className="cross-mark">×</span>
                      )}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="faq-section">
        <h2>Frequently Asked Questions</h2>
        <div className="faq-grid">
          <div className="faq-item">
            <h3>How do I upgrade my plan?</h3>
            <p>You can upgrade anytime from your profile settings. Changes take effect immediately with pro-rata billing.</p>
          </div>
          <div className="faq-item">
            <h3>Can I cancel my subscription?</h3>
            <p>Yes, you can cancel anytime. You'll retain access until the end of your billing period.</p>
          </div>
          <div className="faq-item">
            <h3>What payment methods are accepted?</h3>
            <p>We accept UPI, credit/debit cards, and digital wallets through Razorpay.</p>
          </div>
          <div className="faq-item">
            <h3>Is there a refund policy?</h3>
            <p>Pro-rata refunds available for annual plans if cancelled within 30 days. Monthly plans are non-refundable.</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default SubscriptionPlans;
