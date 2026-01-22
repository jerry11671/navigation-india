import React, { useState, useEffect, useRef, useCallback } from 'react'
import axios from 'axios'
import { format, parseISO } from 'date-fns'
import { utcToZonedTime } from 'date-fns-tz'
import { throttle, debounce } from 'lodash'
import { Sparklines, SparklinesLine } from 'react-sparklines'
import './index.css'

const API_BASE = '/api'

function App() {
  const [offers, setOffers] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [adminId] = useState('admin-123') // In production, get from auth

  useEffect(() => {
    fetchOffers()
    // Refresh every 30 seconds for real-time metrics
    const interval = setInterval(fetchOffers, 30000)
    return () => clearInterval(interval)
  }, [])

  const fetchOffers = async () => {
    try {
      const response = await axios.get(`${API_BASE}/offers`)
      setOffers(response.data)
      setLoading(false)
    } catch (error) {
      console.error('Error fetching offers:', error)
      setLoading(false)
    }
  }

  const toggleOffer = async (offerId, currentStatus) => {
    try {
      const newStatus = currentStatus === 'LIVE' ? 'STOPPED' : 'LIVE'
      await axios.patch(
        `${API_BASE}/offers/${offerId}/toggle`,
        { status: newStatus },
        { headers: { 'X-Admin-ID': adminId } }
      )
      fetchOffers()
    } catch (error) {
      console.error('Error toggling offer:', error)
      alert(error.response?.data?.detail || 'Failed to toggle offer')
    }
  }

  const formatIST = (utcDateStr) => {
    if (!utcDateStr) return '-'
    try {
      const date = parseISO(utcDateStr)
      const istDate = utcToZonedTime(date, 'Asia/Kolkata')
      return format(istDate, 'dd MMM yyyy, HH:mm IST')
    } catch {
      return utcDateStr
    }
  }

  const formatCurrency = (amount) => {
    return `₹${amount.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
  }

  if (loading) {
    return <div className="container">Loading...</div>
  }

  return (
    <div className="container">
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
        <h1>Navigate Offer Management Dashboard</h1>
        <button className="btn btn-primary" onClick={() => setShowCreateModal(true)}>
          + Create New Offer
        </button>
      </div>

      <div className="card">
        <h2>Offers Overview</h2>
        <table className="table">
          <thead>
            <tr>
              <th>Label</th>
              <th>Target</th>
              <th>Start Date (IST)</th>
              <th>End Date (IST)</th>
              <th>Status</th>
              <th>Redemption Count</th>
              <th>Burn Rate</th>
              <th>Attributed Revenue</th>
              <th>ROI</th>
              <th>New vs Returning</th>
              <th>Budget Cap</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {offers.map((offer) => {
              const budgetPercent = offer.budget_cap ? (offer.burn_rate / offer.budget_cap) * 100 : 0
              const isNearCap = budgetPercent > 80
              const isCapped = offer.status === 'STOPPED' && offer.budget_cap && offer.burn_rate >= offer.budget_cap
              
              return (
                <tr key={offer.offer_id} className={`offer-card ${isCapped ? 'shield-overlay' : ''}`}>
                  <td><strong>{offer.label}</strong></td>
                  <td>{offer.target}</td>
                  <td>{formatIST(offer.start_date)}</td>
                  <td>{formatIST(offer.end_date)}</td>
                  <td>
                    <span className={`status-badge status-${offer.status.toLowerCase()}`}>
                      {offer.status}
                    </span>
                  </td>
                  <td>{offer.redemption_count}</td>
                  <td>
                    <div className={`glow-effect ${isNearCap ? 'glow-red' : 'glow-green'}`}>
                      <span className="live-counter pulsing">
                        {formatCurrency(offer.burn_rate)}
                      </span>
                    </div>
                  </td>
                  <td>
                    <div style={{ display: 'flex', alignItems: 'center' }}>
                      {formatCurrency(offer.attributed_revenue)}
                      {offerSparklines.current[offer.offer_id] && offerSparklines.current[offer.offer_id].length > 0 && (
                        <div className="sparkline-container">
                          <svg width="100" height="30">
                            <polyline
                              points={offerSparklines.current[offer.offer_id]
                                .map((val, i) => {
                                  const max = Math.max(...offerSparklines.current[offer.offer_id])
                                  const min = Math.min(...offerSparklines.current[offer.offer_id])
                                  const range = max - min || 1
                                  const x = (i / (offerSparklines.current[offer.offer_id].length - 1)) * 100
                                  const y = 30 - ((val - min) / range) * 25
                                  return `${x},${y}`
                                })
                                .join(' ')}
                              fill="none"
                              stroke="#007bff"
                              strokeWidth="2"
                            />
                          </svg>
                        </div>
                      )}
                    </div>
                  </td>
                  <td>
                    <span style={{ color: offer.roi >= 0 ? '#28a745' : '#dc3545' }}>
                      {offer.roi >= 0 ? '+' : ''}{offer.roi.toFixed(2)}x
                    </span>
                  </td>
                  <td>
                    {offer.new_user_percentage.toFixed(1)}% new / {offer.returning_user_percentage.toFixed(1)}% returning
                  </td>
                  <td>
                    {offer.budget_cap ? (
                      <div>
                        {formatCurrency(offer.burn_rate)} / {formatCurrency(offer.budget_cap)}
                        <div className="gauge-progress">
                          <div 
                            className="gauge-fill" 
                            style={{ width: `${Math.min(budgetPercent, 100)}%` }}
                          ></div>
                        </div>
                      </div>
                    ) : 'No limit'}
                  </td>
                  <td>
                    <div className="heat-map-container">
                      {/* Simplified heat map - in production, use actual geolocation data */}
                      {Array.from({ length: 5 }).map((_, i) => (
                        <div
                          key={i}
                          className="heat-point"
                          style={{
                            left: `${20 + i * 30}%`,
                            top: `${30 + i * 15}%`,
                            animationDelay: `${i * 0.2}s`
                          }}
                        />
                      ))}
                    </div>
                  </td>
                  <td>
                    {isCapped ? (
                      <div className="shield-overlay">
                        <span>🛡️</span>
                      </div>
                    ) : (
                      <label className="toggle-switch">
                        <input
                          type="checkbox"
                          checked={offer.status === 'LIVE'}
                          onChange={() => toggleOffer(offer.offer_id, offer.status)}
                          disabled={offer.status === 'DRAFT'}
                        />
                        <span className="toggle-slider"></span>
                      </label>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {showCreateModal && (
        <CreateOfferModal
          onClose={() => setShowCreateModal(false)}
          onSuccess={() => {
            setShowCreateModal(false)
            fetchOffers()
          }}
          adminId={adminId}
        />
      )}
      
      {/* Driver Incentives Section */}
      <div className="card" style={{ marginTop: '24px' }}>
        <h2>🚗 Driver Incentives</h2>
        {offers.filter(o => o.target === 'DRIVER' || o.target === 'ALL').map(offer => (
          <div key={offer.offer_id} style={{ marginBottom: '16px', padding: '12px', background: '#f8f9fa', borderRadius: '4px' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <strong>{offer.label}</strong>
                <div>Avg Online Hours: 8.5 / Target: 10</div>
              </div>
              <div className="gauge-container">
                <div className="gauge-progress">
                  <div className="gauge-fill spark" style={{ width: '85%' }}></div>
                </div>
                <div style={{ fontSize: '12px', marginTop: '4px' }}>85%</div>
              </div>
            </div>
          </div>
        ))}
      </div>
      
      {/* Rider Promotions Section */}
      <div className="card" style={{ marginTop: '24px' }}>
        <h2>🚴 Customer Promotions</h2>
        {offers.filter(o => o.target === 'RIDER' || o.target === 'ALL').map(offer => {
          const isUpcoming = offer.start_date && new Date(offer.start_date) > new Date()
          const isLive = offer.status === 'LIVE'
          
          return (
            <div 
              key={offer.offer_id} 
              className={`offer-card ${isUpcoming && isLive ? 'flip' : ''} ${!isUpcoming && isLive ? 'highlight' : ''}`}
              style={{ marginBottom: '16px', padding: '16px', background: '#fff', border: '1px solid #ddd', borderRadius: '8px' }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <strong>{offer.label}</strong>
                  <div>Distance Clocked: {formatCurrency(offer.attributed_revenue * 0.1)} km</div>
                </div>
                <div>
                  <span className={`status-badge status-${offer.status.toLowerCase()}`}>
                    {isUpcoming ? 'UPCOMING' : offer.status}
                  </span>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

function CreateOfferModal({ onClose, onSuccess, adminId }) {
  const [formData, setFormData] = useState({
    label: '',
    target: 'RIDER',
    discount_type: 'PERCENTAGE',
    percentage: null,
    flat_amount: null,
    max_discount_cap: null,
    frequency_type: 'FIRST_X_RIDES',
    frequency_value: 1,
    start_date: '',
    end_date: '',
    target_user_id: '',
    is_private: false,
    budget_cap: null
  })

  const handleSubmit = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        label: formData.label,
        target: formData.target,
        discount_logic: {
          discount_type: formData.discount_type,
          percentage: formData.percentage ? parseFloat(formData.percentage) : null,
          flat_amount: formData.flat_amount ? parseFloat(formData.flat_amount) : null,
          max_discount_cap: formData.max_discount_cap ? parseFloat(formData.max_discount_cap) : null
        },
        constraint: {
          frequency_type: formData.frequency_type,
          frequency_value: parseInt(formData.frequency_value),
          start_date: formData.start_date,
          end_date: formData.end_date || null,
          target_user_id: formData.is_private ? formData.target_user_id : null,
          is_private: formData.is_private
        },
        budget_cap: formData.budget_cap ? parseFloat(formData.budget_cap) : null
      }

      await axios.post(
        `${API_BASE}/offers`,
        payload,
        { headers: { 'X-Admin-ID': adminId } }
      )
      onSuccess()
    } catch (error) {
      console.error('Error creating offer:', error)
      alert(error.response?.data?.detail || 'Failed to create offer')
    }
  }

  return (
    <div className="modal show">
      <div className="modal-content">
        <div className="modal-header">
          <h2>Create New Offer</h2>
          <span className="close" onClick={onClose}>&times;</span>
        </div>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label>Label *</label>
            <input
              type="text"
              value={formData.label}
              onChange={(e) => setFormData({ ...formData, label: e.target.value })}
              required
              placeholder="e.g., Monsoon Magic"
            />
          </div>

          <div className="form-group">
            <label>Target *</label>
            <select
              value={formData.target}
              onChange={(e) => setFormData({ ...formData, target: e.target.value })}
              required
            >
              <option value="RIDER">Rider</option>
              <option value="DRIVER">Driver</option>
              <option value="ALL">All</option>
            </select>
          </div>

          <h3 style={{ marginTop: '24px', marginBottom: '16px' }}>Discount Logic</h3>
          <div className="form-group">
            <label>Discount Type *</label>
            <select
              value={formData.discount_type}
              onChange={(e) => setFormData({ ...formData, discount_type: e.target.value })}
              required
            >
              <option value="PERCENTAGE">Percentage</option>
              <option value="FLAT_AMOUNT">Flat Amount</option>
              <option value="MAX_OF_BOTH">Max of Both (e.g., 10% or ₹5, whichever is higher)</option>
            </select>
          </div>

          {formData.discount_type !== 'FLAT_AMOUNT' && (
            <div className="form-group">
              <label>Percentage (%)</label>
              <input
                type="number"
                step="0.1"
                min="0"
                max="100"
                value={formData.percentage || ''}
                onChange={(e) => setFormData({ ...formData, percentage: e.target.value })}
                placeholder="e.g., 10"
              />
            </div>
          )}

          {formData.discount_type !== 'PERCENTAGE' && (
            <div className="form-group">
              <label>Flat Amount (₹)</label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={formData.flat_amount || ''}
                onChange={(e) => setFormData({ ...formData, flat_amount: e.target.value })}
                placeholder="e.g., 5"
              />
            </div>
          )}

          <div className="form-group">
            <label>Max Discount Cap (₹)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              value={formData.max_discount_cap || ''}
              onChange={(e) => setFormData({ ...formData, max_discount_cap: e.target.value })}
              placeholder="Maximum discount per ride"
            />
          </div>

          <h3 style={{ marginTop: '24px', marginBottom: '16px' }}>Constraints</h3>
          <div className="form-group">
            <label>Frequency Type</label>
            <select
              value={formData.frequency_type}
              onChange={(e) => setFormData({ ...formData, frequency_type: e.target.value })}
            >
              <option value="FIRST_X_RIDES">First X rides</option>
              <option value="EVERY_X_RIDES">Every X rides</option>
            </select>
          </div>

          <div className="form-group">
            <label>Frequency Value (X)</label>
            <input
              type="number"
              min="1"
              value={formData.frequency_value}
              onChange={(e) => setFormData({ ...formData, frequency_value: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label>Start Date (IST) *</label>
            <input
              type="datetime-local"
              value={formData.start_date}
              onChange={(e) => setFormData({ ...formData, start_date: e.target.value })}
              required
            />
          </div>

          <div className="form-group">
            <label>End Date (IST)</label>
            <input
              type="datetime-local"
              value={formData.end_date}
              onChange={(e) => setFormData({ ...formData, end_date: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label>
              <input
                type="checkbox"
                checked={formData.is_private}
                onChange={(e) => setFormData({ ...formData, is_private: e.target.checked })}
              />
              Private Offer (Specific User)
            </label>
          </div>

          {formData.is_private && (
            <div className="form-group">
              <label>Target User ID</label>
              <input
                type="text"
                value={formData.target_user_id}
                onChange={(e) => setFormData({ ...formData, target_user_id: e.target.value })}
                placeholder="User ID for private offer"
              />
            </div>
          )}

          <h3 style={{ marginTop: '24px', marginBottom: '16px' }}>Budget Cap (Killswitch)</h3>
          <div className="form-group">
            <label>Budget Cap (₹)</label>
            <input
              type="number"
              step="0.01"
              min="0"
              value={formData.budget_cap || ''}
              onChange={(e) => setFormData({ ...formData, budget_cap: e.target.value })}
              placeholder="Auto-stop when burn rate exceeds this amount"
            />
          </div>

          <div style={{ marginTop: '24px', display: 'flex', gap: '12px', justifyContent: 'flex-end' }}>
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Create Offer
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default App

