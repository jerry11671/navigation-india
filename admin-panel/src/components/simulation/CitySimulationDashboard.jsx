import React, { useState, useEffect, useCallback } from 'react';
import './CitySimulationDashboard.css';

const NEGOTIATOR_BASE_URL = process.env.REACT_APP_NEGOTIATOR_BASE_URL || 'http://localhost:8006';
const IS_PRODUCTION = process.env.NODE_ENV === 'production' || process.env.REACT_APP_ENV === 'prod';

const CitySimulationDashboard = () => {
  const [allCitiesData, setAllCitiesData] = useState(null);
  const [bookings, setBookings] = useState([]);
  const [drivers, setDrivers] = useState([]);
  const [selectedCityFilter, setSelectedCityFilter] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [autoRefresh, setAutoRefresh] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');

  const fetchAllData = useCallback(async () => {
    setError(null);
    
    try {
      const [citiesRes, bookingsRes, driversRes] = await Promise.all([
        fetch(`${NEGOTIATOR_BASE_URL}/live-sim/cities/all`),
        fetch(`${NEGOTIATOR_BASE_URL}/live-sim/bookings?limit=50`),
        fetch(`${NEGOTIATOR_BASE_URL}/live-sim/drivers?limit=100`),
      ]);
      
      if (!citiesRes.ok) throw new Error('Failed to fetch cities data');
      
      const citiesData = await citiesRes.json();
      const bookingsData = await bookingsRes.json();
      const driversData = await driversRes.json();
      
      if (citiesData.error) {
        setError(citiesData.message || 'Simulation disabled');
        return;
      }
      
      setAllCitiesData(citiesData);
      setBookings(bookingsData.bookings || []);
      setDrivers(driversData.drivers || []);
      setLastUpdated(new Date());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchAllData();
  }, [fetchAllData]);

  useEffect(() => {
    if (!autoRefresh) return;
    const interval = setInterval(fetchAllData, 5000);
    return () => clearInterval(interval);
  }, [autoRefresh, fetchAllData]);

  const getStatusClass = (status) => {
    const classes = {
      searching: 'status-searching',
      driver_assigned: 'status-assigned',
      driver_arriving: 'status-arriving',
      in_progress: 'status-progress',
      completed: 'status-completed',
      online: 'status-online',
      on_trip: 'status-trip',
      offline: 'status-offline',
    };
    return classes[status] || '';
  };

  if (IS_PRODUCTION) {
    return (
      <div className="simulation-dashboard">
        <div className="production-notice">
          <h2>🔒 Production Environment</h2>
          <p>Simulation dashboard is disabled in production.</p>
          <p>Real-time data is being used for all operations.</p>
        </div>
      </div>
    );
  }

  const filteredBookings = selectedCityFilter === 'all' 
    ? bookings 
    : bookings.filter(b => b.city === selectedCityFilter);

  const filteredDrivers = selectedCityFilter === 'all'
    ? drivers
    : drivers.filter(d => d.city === selectedCityFilter);

  return (
    <div className="simulation-dashboard">
      <div className="dummy-data-watermark">
        <span>⚠️ SIMULATED DATA - DEV ONLY | 250+ Drivers | 600+ Bookings | Continuous Loop ⚠️</span>
      </div>

      <div className="dashboard-header">
        <h1>🚗 LIVE SIMULATION DASHBOARD</h1>
        <p className="subtitle">250+ Drivers | 600+ Bookings | 3 Cities | Real-Time Updates</p>
        <div className="status-badge">
          <span className="pulse-dot"></span>
          SIMULATION ACTIVE
        </div>
      </div>

      <div className="controls-panel">
        <div className="tab-buttons">
          <button 
            className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
            onClick={() => setActiveTab('overview')}
          >
            📊 Overview
          </button>
          <button 
            className={`tab-btn ${activeTab === 'bookings' ? 'active' : ''}`}
            onClick={() => setActiveTab('bookings')}
          >
            📋 Bookings ({bookings.length})
          </button>
          <button 
            className={`tab-btn ${activeTab === 'drivers' ? 'active' : ''}`}
            onClick={() => setActiveTab('drivers')}
          >
            🚘 Drivers ({drivers.length})
          </button>
        </div>

        <div className="filter-controls">
          <select 
            value={selectedCityFilter}
            onChange={(e) => setSelectedCityFilter(e.target.value)}
            className="city-filter"
          >
            <option value="all">All Cities</option>
            <option value="Bangalore">Bangalore</option>
            <option value="Mumbai">Mumbai</option>
            <option value="Hyderabad">Hyderabad</option>
          </select>

          <button 
            className={`toggle-btn ${autoRefresh ? 'active' : ''}`}
            onClick={() => setAutoRefresh(!autoRefresh)}
          >
            {autoRefresh ? '🔄 Auto ON' : '⏸️ Auto OFF'}
          </button>

          <button className="refresh-btn" onClick={fetchAllData} disabled={loading}>
            {loading ? '⏳...' : '⚡ Refresh'}
          </button>
        </div>
      </div>

      {error && (
        <div className="error-banner">
          <span>❌ {error}</span>
          <button onClick={fetchAllData}>Retry</button>
        </div>
      )}

      {activeTab === 'overview' && allCitiesData && (
        <>
          <div className="totals-grid">
            <div className="total-card">
              <div className="total-value">{allCitiesData.totals?.total_drivers || 0}</div>
              <div className="total-label">Total Drivers</div>
            </div>
            <div className="total-card">
              <div className="total-value">{allCitiesData.totals?.online_drivers || 0}</div>
              <div className="total-label">Online Drivers</div>
            </div>
            <div className="total-card">
              <div className="total-value">{allCitiesData.totals?.active_bookings || 0}</div>
              <div className="total-label">Active Bookings</div>
            </div>
            <div className="total-card">
              <div className="total-value">{allCitiesData.totals?.completed_today || 0}</div>
              <div className="total-label">Completed Today</div>
            </div>
          </div>

          <div className="cities-grid">
            {allCitiesData.cities && Object.entries(allCitiesData.cities).map(([city, data]) => (
              <div key={city} className="city-card">
                <div className="city-name">📍 {city}, {data.state}</div>
                <div className="city-stats">
                  <div className="stat-row">
                    <span className="stat-label">Total Drivers</span>
                    <span className="stat-value">{data.drivers?.total || 0}</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">Online</span>
                    <span className="stat-value green">{data.drivers?.online || 0}</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">On Trip</span>
                    <span className="stat-value cyan">{data.drivers?.on_trip || 0}</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">Active Bookings</span>
                    <span className="stat-value">{data.bookings?.active || 0}</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">Searching</span>
                    <span className={`stat-value ${(data.bookings?.searching || 0) > 20 ? 'warning' : ''}`}>
                      {data.bookings?.searching || 0}
                    </span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">In Progress</span>
                    <span className="stat-value green">{data.bookings?.in_progress || 0}</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">Avg Wait</span>
                    <span className="stat-value">{data.metrics?.avg_wait_time_min || 0} min</span>
                  </div>
                  <div className="stat-row">
                    <span className="stat-label">D/S Ratio</span>
                    <span className={`stat-value ${(data.metrics?.demand_supply_ratio || 0) > 2 ? 'warning' : ''}`}>
                      {data.metrics?.demand_supply_ratio || 0}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {activeTab === 'bookings' && (
        <div className="data-table-container">
          <div className="table-header">
            <span>Booking ID</span>
            <span>Customer</span>
            <span>City</span>
            <span>Vehicle</span>
            <span>Fare</span>
            <span>Distance</span>
            <span>Status</span>
          </div>
          <div className="table-body">
            {filteredBookings.map(booking => (
              <div key={booking.booking_id} className="table-row">
                <span className="id-cell">{booking.booking_id}</span>
                <span>{booking.customer_name}</span>
                <span>{booking.city}</span>
                <span className="vehicle-badge">{booking.vehicle_type}</span>
                <span className="fare-cell">₹{booking.fare_estimate}</span>
                <span>{booking.distance_km} km</span>
                <span className={`status-badge ${getStatusClass(booking.status)}`}>
                  {booking.status.replace(/_/g, ' ')}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'drivers' && (
        <div className="data-table-container">
          <div className="table-header drivers-header">
            <span>Driver ID</span>
            <span>Name</span>
            <span>City</span>
            <span>Vehicle</span>
            <span>Rating</span>
            <span>Trips</span>
            <span>Today's Earnings</span>
            <span>Status</span>
          </div>
          <div className="table-body">
            {filteredDrivers.map(driver => (
              <div key={driver.driver_id} className="table-row">
                <span className="id-cell">{driver.driver_id}</span>
                <span>{driver.name}</span>
                <span>{driver.city}</span>
                <span className="vehicle-badge">{driver.vehicle_type}</span>
                <span className="rating-cell">⭐ {driver.rating}</span>
                <span>{driver.total_trips}</span>
                <span className="fare-cell">₹{driver.earnings_today?.toFixed(0) || 0}</span>
                <span className={`status-badge ${getStatusClass(driver.status)}`}>
                  {driver.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="auto-refresh-indicator">
        {lastUpdated && (
          <span>Last updated: {lastUpdated.toLocaleTimeString()}</span>
        )}
        {autoRefresh && (
          <>
            <span> | 🔄 Auto-refreshing every 5 seconds</span>
            <div className="progress-bar">
              <div className="progress-fill fast"></div>
            </div>
          </>
        )}
      </div>
    </div>
  );
};

export default CitySimulationDashboard;
