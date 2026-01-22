import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import AdminSidebar from './AdminSidebar';
import axios from 'axios';
import { useAuth } from '../../AuthContext';
import iziToast from 'izitoast';

const RidesManagement = () => {
  const { apipath } = useAuth();
  const [activeTab, setActiveTab] = useState('ongoing');
  const [rides, setRides] = useState([]);
  const [filteredRides, setFilteredRides] = useState([]);
  const [loading, setLoading] = useState(true);
  const [initialLoad, setInitialLoad] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [selectedRide, setSelectedRide] = useState(null);
  const [showDetailModal, setShowDetailModal] = useState(false);
  const [realTimeEnabled, setRealTimeEnabled] = useState(true);
  const [loadedFromCache, setLoadedFromCache] = useState(false);
  const [lastUpdated, setLastUpdated] = useState(null);
  const [backgroundFetching, setBackgroundFetching] = useState(false);
  const intervalRef = useRef(null);
  const ridesRef = useRef([]);
  const initialLoadRef = useRef(true);
  const CACHE_KEY = 'rides_management_cache';
  const CACHE_TIMESTAMP_KEY = 'rides_management_cache_timestamp';

  // Ride status configurations
  const rideStatuses = useMemo(() => ({
    ongoing: ['requested', 'accepted', 'driver_arrived', 'ride_started'],
    scheduled: ['scheduled'],
    completed: ['completed'],
    cancelled: ['cancelled', 'cancelled_by_driver', 'cancelled_by_rider']
  }), []);

  const statusColors = useMemo(() => ({
    requested: 'bg-warning',
    accepted: 'bg-info',
    driver_arrived: 'bg-primary',
    ride_started: 'bg-success',
    scheduled: 'bg-secondary',
    completed: 'bg-success',
    cancelled: 'bg-danger',
    cancelled_by_driver: 'bg-danger',
    cancelled_by_rider: 'bg-danger'
  }), []);

  useEffect(() => {
    ridesRef.current = rides;
  }, [rides]);

  useEffect(() => {
    initialLoadRef.current = initialLoad;
  }, [initialLoad]);

  // Load rides from cache
  const loadRidesFromCache = useCallback(() => {
    try {
      const cachedData = localStorage.getItem(CACHE_KEY);
      const cacheTimestamp = localStorage.getItem(CACHE_TIMESTAMP_KEY);
      
      if (cachedData && cacheTimestamp) {
        const cachedRides = JSON.parse(cachedData);
        const timestamp = parseInt(cacheTimestamp, 10);
        const now = Date.now();
        
        // Use cache if less than 5 minutes old
        if (now - timestamp < 5 * 60 * 1000) {
          ridesRef.current = cachedRides;
          initialLoadRef.current = false;
          setRides(cachedRides);
          setInitialLoad(false);
          setLoading(false);
          setLoadedFromCache(true);
          setLastUpdated(new Date(timestamp));
        }
      }
    } catch (error) {
      console.warn('Error loading rides from cache:', error);
    }
  }, [CACHE_KEY, CACHE_TIMESTAMP_KEY]);

  // Save rides to cache
  const saveRidesToCache = useCallback((ridesData) => {
    try {
      localStorage.setItem(CACHE_KEY, JSON.stringify(ridesData));
      localStorage.setItem(CACHE_TIMESTAMP_KEY, Date.now().toString());
    } catch (error) {
      console.warn('Error saving rides to cache:', error);
    }
  }, [CACHE_KEY, CACHE_TIMESTAMP_KEY]);

  // Merge new rides with existing rides intelligently
  const mergeRides = useCallback((existingRides, newRides) => {
    if (!existingRides.length) return newRides;
    
    const ridesMap = new Map();
    
    // Add existing rides to map
    existingRides.forEach(ride => {
      ridesMap.set(ride.id, ride);
    });
    
    // Update/add new rides (newer data overwrites existing)
    newRides.forEach(ride => {
      ridesMap.set(ride.id, ride);
    });
    
    // Convert back to array and sort by created/scheduled time (most recent first)
    return Array.from(ridesMap.values()).sort((a, b) => {
      const timeA = new Date(a.created_at || a.scheduled_time || 0);
      const timeB = new Date(b.created_at || b.scheduled_time || 0);
      return timeB - timeA;
    });
  }, []);

  const fetchRides = useCallback(async () => {
    try {
      if (initialLoadRef.current || ridesRef.current.length === 0) {
        setLoading(true);
      } else {
        setBackgroundFetching(true);
      }
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      const response = await axios.get(`${apipath}/manage/rides/`, axiosConfig);
      const newRidesRaw = response.data || [];
      // Flatten and map ride data for UI
      const newRides = newRidesRaw.map(ride => ({
        ...ride,
        rider_name: ride.rider?.full_name || ride.rider?.username || '',
        rider_phone: ride.rider?.mobile_number || '',
        rider_email: ride.rider?.email || '',
        driver_name: ride.driver?.full_name || ride.driver?.username || '',
        driver_phone: ride.driver?.mobile_number || '',
        driver_email: ride.driver?.email || '',
        driver_vehicle: ride.driver?.vehicle || '',
        driver_license: ride.driver?.license || '',
        vehicle_type: ride.vehicle_type_requested?.name || '',
        vehicle_icon_url: ride.vehicle_type_requested?.icon_url || '',
        base_fare: ride.vehicle_type_requested?.base_fare ?? ride.base_fare ?? '',
        rate_per_km: ride.vehicle_type_requested?.rate_per_km ?? ride.rate_per_km ?? '',
        rate_per_minute: ride.vehicle_type_requested?.rate_per_minute ?? ride.rate_per_minute ?? '',
        minimum_fare: ride.vehicle_type_requested?.minimum_fare ?? ride.minimum_fare ?? '',
        commission: ride.vehicle_type_requested?.commission_percentage ?? ride.commission_percentage ?? '',
        discount: ride.vehicle_type_requested?.discount_percentage ?? ride.discount_percentage ?? '',
        metadata: ride.vehicle_type_requested?.metadata || {},
        pickup_location: ride.pickup_address || ride.pickup_location || '',
        destination: ride.dropoff_address || ride.destination || '',
        pickup_coordinates: ride.pickup_location_coords || '',
        destination_coordinates: ride.dropoff_location_coords || '',
        total_fare: ride.actual_fare ?? ride.estimated_fare ?? ride.negotiated_fare_by_driver ?? '',
        payment_status: ride.payment_status || '',
        created_at: ride.created_at,
        completed_at: ride.completed_at,
        cancelled_at: ride.cancelled_at,
        status: ride.status,
        route_taken: ride.route_taken || '',
        special_instructions: ride.special_instructions || '',
        rider_feedback: ride.feedback_for_rider || '',
        driver_feedback: ride.feedback_for_driver || '',
        rider_rating: ride.rating_for_rider || '',
        driver_rating: ride.rating_for_driver || '',
        cancelled_reason: ride.cancellation_reason_by_rider || ride.cancellation_reason_by_driver || ride.custom_cancellation_reason_by_driver || '',
        is_scheduled: !!ride.scheduled_pickup_time,
        // Add any other fields needed for UI here
      }));
      // Merge with existing rides to prevent flickering
      const mergedRides = mergeRides(ridesRef.current, newRides);
      setRides(mergedRides);
      saveRidesToCache(mergedRides);
      if (initialLoadRef.current) {
        setInitialLoad(false);
      }
      setLoadedFromCache(false);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Error fetching rides:', error);
      iziToast.error({ message: "Failed to fetch rides data.", position: "topCenter" });
    } finally {
      setLoading(false);
      setBackgroundFetching(false);
    }
  }, [apipath, mergeRides, saveRidesToCache]);

  const filterRides = useCallback(() => {
    let filtered = [...rides];

    // Filter by tab (ride status category)
    if (activeTab !== 'all') {
      const statusList = rideStatuses[activeTab] || [];
      filtered = filtered.filter(ride => statusList.includes(ride.status));
    }

    // Filter by specific status
    if (statusFilter !== 'all') {
      filtered = filtered.filter(ride => ride.status === statusFilter);
    }

    // Filter by search term
    if (searchTerm.trim()) {
      filtered = filtered.filter(ride => 
        ride.id.toString().includes(searchTerm) ||
        ride.rider_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        ride.driver_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        ride.pickup_location?.toLowerCase().includes(searchTerm.toLowerCase()) ||
        ride.destination?.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Sort by created_at or requested_at descending (newest first)
    filtered = filtered.sort((a, b) => {
      const dateA = new Date(a.created_at || a.requested_at || 0);
      const dateB = new Date(b.created_at || b.requested_at || 0);
      return dateB - dateA;
    });

    setFilteredRides(filtered);
  }, [activeTab, rides, searchTerm, statusFilter, rideStatuses]);

  // Load rides from cache on component mount
  useEffect(() => {
    loadRidesFromCache();
  }, [loadRidesFromCache]);

  useEffect(() => {
    fetchRides();
    
    // Set up real-time updates for ongoing rides
    if (realTimeEnabled && activeTab === 'ongoing') {
      intervalRef.current = setInterval(() => {
        fetchRides();
      }, 10000); // Update every 10 seconds
    }

    return () => {
      if (intervalRef.current) {
        clearInterval(intervalRef.current);
      }
    };
  }, [activeTab, fetchRides, realTimeEnabled]);

  useEffect(() => {
    filterRides();
  }, [filterRides]);

  const handleRideAction = async (rideId, action) => {
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };

      await axios.post(`${apipath}/manage/rides/${rideId}/${action}/`, {}, axiosConfig);
      iziToast.success({ message: `Ride ${action} successfully!`, position: "topCenter" });
      
      // Refresh rides and update cache
      await fetchRides();
    } catch (error) {
      console.error(`Error ${action} ride:`, error);
      iziToast.error({ message: `Failed to ${action} ride.`, position: "topCenter" });
    }
  };

  // Clear cache and force refresh
  const clearCacheAndRefresh = async () => {
    try {
      localStorage.removeItem(CACHE_KEY);
      localStorage.removeItem(CACHE_TIMESTAMP_KEY);
      setRides([]);
      setInitialLoad(true);
      setLoadedFromCache(false);
      await fetchRides();
      iziToast.success({ message: "Cache cleared and data refreshed!", position: "topCenter" });
    } catch (error) {
      console.error('Error clearing cache:', error);
      iziToast.error({ message: "Failed to clear cache.", position: "topCenter" });
    }
  };

  const openRideDetails = (ride) => {
    setSelectedRide(ride);
    setShowDetailModal(true);
  };

  const closeRideDetails = () => {
    setSelectedRide(null);
    setShowDetailModal(false);
  };

  const formatDateTime = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleString();
  };

  const calculateDuration = (startTime, endTime) => {
    if (!startTime || !endTime) return 'N/A';
    const start = new Date(startTime);
    const end = new Date(endTime);
    const duration = Math.abs(end - start) / (1000 * 60); // in minutes
    return `${Math.floor(duration)} min`;
  };

  const getStatusBadge = (status) => {
    const colorClass = statusColors[status] || 'bg-secondary';
    return (
      <span className={`badge ${colorClass}`}>
        {status.replace(/_/g, ' ').toUpperCase()}
      </span>
    );
  };

  return (
    <>
      <AdminSidebar />
      <div className="home">
        <div className="toggle-sidebar" style={{ display: "none" }}>
          <i className="bi bi-menu"></i>
        </div>
        <div className="dashboard">
          <div className="dashboard-header">
            <h1>Rides Management</h1>
            <div className="ml-5 d-flex align-items-center">
              <button
                className="btn btn-outline-secondary btn-sm me-3"
                onClick={clearCacheAndRefresh}
                title="Clear cache and refresh data"
              >
                <i className="bi bi-arrow-clockwise me-1"></i>
                Refresh
              </button>
              <div className="form-check form-switch me-3">
                <input
                  className="form-check-input"
                  type="checkbox"
                  id="realTimeToggle"
                  checked={realTimeEnabled}
                  onChange={(e) => setRealTimeEnabled(e.target.checked)}
                />
                <label className="form-check-label" htmlFor="realTimeToggle">
                  Real-time Updates
                </label>
              </div>
              {realTimeEnabled && activeTab === 'ongoing' && (
                <span className="badge bg-success me-2">
                  <i className="bi bi-circle-fill blink me-1"></i>
                  Live
                </span>
              )}
              {backgroundFetching && (
                <span className="badge bg-primary me-2">
                  <i className="bi bi-arrow-clockwise spin me-1"></i>
                  Updating
                </span>
              )}
              {loadedFromCache && (
                <span className="badge bg-info">
                  <i className="bi bi-hdd me-1"></i>
                  Cached
                </span>
              )}
            </div>
          </div>

          <div className="container-fluid">
            {/* Navigation Tabs */}
            <ul className="nav p-2 nav-tabs mb-3">
              <li className="nav-item">
                <button
                  className={`nav-link ${activeTab === 'ongoing' ? 'active' : ''}`}
                  onClick={() => setActiveTab('ongoing')}
                >
                  <i className="bi bi-play-circle me-1"></i>
                  Ongoing Rides
                  <span className="badge bg-danger ms-2">
                    {rides.filter(r => rideStatuses.ongoing.includes(r.status)).length}
                  </span>
                </button>
              </li>
              <li className="nav-item">
                <button
                  className={`nav-link ${activeTab === 'scheduled' ? 'active' : ''}`}
                  onClick={() => setActiveTab('scheduled')}
                >
                  <i className="bi bi-calendar-event me-1"></i>
                  Scheduled Rides
                  <span className="badge bg-secondary ms-2">
                    {rides.filter(r => rideStatuses.scheduled.includes(r.status)).length}
                  </span>
                </button>
              </li>
              <li className="nav-item">
                <button
                  className={`nav-link ${activeTab === 'completed' ? 'active' : ''}`}
                  onClick={() => setActiveTab('completed')}
                >
                  <i className="bi bi-check-circle me-1"></i>
                  Completed Rides
                </button>
              </li>
              <li className="nav-item">
                <button
                  className={`nav-link ${activeTab === 'cancelled' ? 'active' : ''}`}
                  onClick={() => setActiveTab('cancelled')}
                >
                  <i className="bi bi-x-circle me-1"></i>
                  Cancelled Rides
                </button>
              </li>
            </ul>

            {/* Filters and Search */}
            <div className="row mb-3">
              <div className="col-md-6">
                <div className="input-group">
                  <span className="input-group-text">
                    <i className="bi bi-search"></i>
                  </span>
                  <input
                    type="text"
                    className="form-control"
                    placeholder="Search by ride ID, rider, driver, or location..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                  {searchTerm && (
                    <button
                      className="btn btn-outline-secondary"
                      type="button"
                      onClick={() => setSearchTerm('')}
                      title="Clear search"
                    >
                      <i className="bi bi-x"></i>
                    </button>
                  )}
                </div>
              </div>
              <div className="col-md-3">
                <select
                  className="form-select"
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                >
                  <option value="all">All Statuses</option>
                  {activeTab === 'ongoing' && (
                    <>
                      <option value="requested">Requested</option>
                      <option value="accepted">Accepted</option>
                      <option value="driver_arrived">Driver Arrived</option>
                      <option value="ride_started">Ride Started</option>
                    </>
                  )}
                  {activeTab === 'scheduled' && (
                    <option value="scheduled">Scheduled</option>
                  )}
                  {activeTab === 'cancelled' && (
                    <>
                      <option value="cancelled">Cancelled</option>
                      <option value="cancelled_by_driver">Cancelled by Driver</option>
                      <option value="cancelled_by_rider">Cancelled by Rider</option>
                    </>
                  )}
                </select>
              </div>
              <div className="col-md-3">
                <button className="btn btn-outline-primary" onClick={fetchRides}>
                  <i className="bi bi-arrow-clockwise me-1"></i>
                  Refresh
                </button>
              </div>
            </div>

            {/* Last Updated Info */}
            {lastUpdated && (
              <div className="row mb-2">
                <div className="col-12">
                  <small className="text-muted">
                    <i className="bi bi-clock me-1"></i>
                    Last updated: {lastUpdated.toLocaleTimeString()}
                    {loadedFromCache && <span className="text-info ms-2">(from cache)</span>}
                  </small>
                </div>
              </div>
            )}

            {/* Summary Cards */}
            <div className="row mb-3">
              <div className="col-md-3">
                <div className="card bg-warning text-white">
                  <div className="card-body">
                    <div className="d-flex justify-content-between">
                      <div>
                        <h6 className="card-title">Ongoing Rides</h6>
                        <h3>{rides.filter(r => rideStatuses.ongoing.includes(r.status)).length}</h3>
                      </div>
                      <i className="bi bi-play-circle fs-1"></i>
                    </div>
                  </div>
                </div>
              </div>
              <div className="col-md-3">
                <div className="card bg-info text-white">
                  <div className="card-body">
                    <div className="d-flex justify-content-between">
                      <div>
                        <h6 className="card-title">Scheduled</h6>
                        <h3>{rides.filter(r => rideStatuses.scheduled.includes(r.status)).length}</h3>
                      </div>
                      <i className="bi bi-calendar-event fs-1"></i>
                    </div>
                  </div>
                </div>
              </div>
              <div className="col-md-3">
                <div className="card bg-success text-white">
                  <div className="card-body">
                    <div className="d-flex justify-content-between">
                      <div>
                        <h6 className="card-title">Completed Today</h6>
                        <h3>{rides.filter(r => r.status === 'completed' && 
                          new Date(r.completed_at).toDateString() === new Date().toDateString()).length}</h3>
                      </div>
                      <i className="bi bi-check-circle fs-1"></i>
                    </div>
                  </div>
                </div>
              </div>
              <div className="col-md-3">
                <div className="card bg-danger text-white">
                  <div className="card-body">
                    <div className="d-flex justify-content-between">
                      <div>
                        <h6 className="card-title">Cancelled Today</h6>
                        <h3>{rides.filter(r => rideStatuses.cancelled.includes(r.status) && 
                          new Date(r.cancelled_at || r.created_at).toDateString() === new Date().toDateString()).length}</h3>
                      </div>
                      <i className="bi bi-x-circle fs-1"></i>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Loading State */}
            {loading && (
              <div className="text-center mt-4">
                <div className="spinner-border" role="status">
                  <span className="visually-hidden">Loading...</span>
                </div>
                <p className="mt-2">Loading rides...</p>
              </div>
            )}

            {/* Rides Table */}
            {!loading && (
              <div className="table-responsive">
                <table className="table table-striped table-hover">
                  <thead className="table-dark">
                    <tr>
                      <th>Ride ID</th>
                      <th>Status</th>
                      <th>Rider</th>
                      <th>Driver</th>
                      <th>Pickup Location</th>
                      <th>Destination</th>
                      <th>Fare</th>
                      <th>Created</th>
                      <th>Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {filteredRides.length === 0 ? (
                      <tr>
                        <td colSpan="9" className="text-center py-4">
                          {searchTerm || statusFilter !== 'all' ? 'No rides found matching your filters' : `No ${activeTab} rides found`}
                        </td>
                      </tr>
                    ) : (
                      filteredRides.map((ride) => (
                        <tr key={ride.id} className={ride.status === 'ride_started' ? 'table-warning' : ''}>
                          <td>
                            <div className="d-flex align-items-center">
                              <strong>{ride.id ? `${ride.id.toString().slice(0, 3)}...${ride.id.toString().slice(-3)}` : 'N/A'}</strong>
                              {ride.id && (
                                <button
                                  className="btn btn-sm ms-2"
                                  onClick={() => {
                                    // Cross-browser compatible copy function
                                    const copyToClipboard = async (text) => {
                                      try {
                                        // Try modern Clipboard API first (requires HTTPS in production)
                                        if (navigator.clipboard && navigator.clipboard.writeText) {
                                          await navigator.clipboard.writeText(text);
                                          return true;
                                        }
                                      } catch (err) {
                                        console.warn('Clipboard API failed, trying fallback method:', err);
                                      }
                                      
                                      // Fallback method for HTTP or unsupported browsers
                                      try {
                                        const textArea = document.createElement('textarea');
                                        textArea.value = text;
                                        textArea.style.position = 'fixed';
                                        textArea.style.left = '-999999px';
                                        textArea.style.top = '-999999px';
                                        document.body.appendChild(textArea);
                                        textArea.focus();
                                        textArea.select();
                                        const result = document.execCommand('copy');
                                        document.body.removeChild(textArea);
                                        return result;
                                      } catch (err) {
                                        console.error('Fallback copy method failed:', err);
                                        return false;
                                      }
                                    };

                                    copyToClipboard(ride.id.toString()).then(success => {
                                      if (success) {
                                        iziToast.success({
                                          title: 'Copied!',
                                          message: 'Ride ID copied to clipboard',
                                          position: 'topRight',
                                          timeout: 2000,
                                          close: true,
                                          closeOnClick: true,
                                          closeOnEscape: true,
                                          theme: 'light',
                                          color: 'green',
                                          icon: 'fas fa-copy',
                                          progressBar: false,
                                          transitionIn: 'fadeInLeft',
                                          transitionOut: 'fadeOutRight'
                                        });
                                      } else {
                                        iziToast.error({
                                          title: 'Copy Failed',
                                          message: 'Unable to copy to clipboard. Please copy manually.',
                                          position: 'topRight',
                                          timeout: 3000,
                                          close: true,
                                          closeOnClick: true,
                                          closeOnEscape: true,
                                          theme: 'light',
                                          color: 'red'
                                        });
                                      }
                                    });
                                  }}
                                  title="Copy Ride ID"
                                  style={{ padding: '2px 6px', fontSize: '10px', border: 'none' }}
                                >
                                  <i className="bi bi-copy"></i>
                                </button>
                              )}
                              {ride.is_scheduled && (
                                <span className="badge bg-info ms-1">Scheduled</span>
                              )}
                            </div>
                          </td>
                          <td>{getStatusBadge(ride.status)}</td>
                          <td>
                            <div>
                              <strong>{ride.rider_name || 'N/A'}</strong>
                              <br />
                              <small className="text-muted">{ride.rider_phone || 'N/A'}</small>
                            </div>
                          </td>
                          <td>
                            <div>
                              <strong>{ride.driver_name || 'Not Assigned'}</strong>
                              <br />
                              <small className="text-muted">{ride.driver_phone || 'N/A'}</small>
                            </div>
                          </td>
                          <td className="text-truncate" style={{ maxWidth: '150px' }}>
                            {ride.pickup_location || 'N/A'}
                          </td>
                          <td className="text-truncate" style={{ maxWidth: '150px' }}>
                            {ride.destination || 'N/A'}
                          </td>
                          <td>
                            <strong>₹{ride.total_fare || 'N/A'}</strong>
                          </td>
                          <td>{formatDateTime(ride.created_at)}</td>
                          <td>
                            <div className="btn-group">
                              <button
                                className="btn btn-sm"
                                onClick={() => openRideDetails(ride)}
                                title="View Details"
                                style={{ border: 'none', color: '#0d6efd' }}
                              >
                                <i className="bi bi-eye"></i>
                              </button>
                              {activeTab === 'ongoing' && ride.status === 'requested' && (
                                <button
                                  className="btn btn-sm"
                                  onClick={() => handleRideAction(ride.id, 'cancel')}
                                  title="Cancel Ride"
                                  style={{ border: 'none', color: '#dc3545' }}
                                >
                                  <i className="bi bi-x-circle"></i>
                                </button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            )}

            {/* Results Summary */}
            {!loading && filteredRides.length > 0 && (
              <div className="mt-3 mb-2">
                <small className="text-muted">
                  Showing {filteredRides.length} of {rides.filter(r => 
                    activeTab === 'all' ? true : rideStatuses[activeTab]?.includes(r.status)
                  ).length} rides
                </small>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Ride Details Modal */}
      {showDetailModal && selectedRide && (
        <div className="modal fade show d-block" tabIndex="-1" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-lg">
            <div className="modal-content">
              <div className="modal-header">
                <h5 className="modal-title">
                  <i className="bi bi-car-front me-2"></i>
                  Ride Details - #{selectedRide.id}
                </h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={closeRideDetails}
                ></button>
              </div>
              
              <div className="modal-body">
                <div className="row">
                  {/* Basic Information */}
                  <div className="col-md-6">
                    <h6 className="fw-bold mb-3">Basic Information</h6>
                    <table className="table table-sm">
                      <tbody>
                        <tr>
                          <td><strong>Ride ID:</strong></td>
                          <td>#{selectedRide.id}</td>
                        </tr>
                        <tr>
                          <td><strong>Status:</strong></td>
                          <td>{getStatusBadge(selectedRide.status)}</td>
                        </tr>
                        <tr>
                          <td><strong>Vehicle Type:</strong></td>
                          <td>{selectedRide.vehicle_type || 'N/A'}</td>
                        </tr>
                        <tr>
                          <td><strong>Created:</strong></td>
                          <td>{formatDateTime(selectedRide.created_at)}</td>
                        </tr>
                        <tr>
                          <td><strong>Started:</strong></td>
                          <td>{formatDateTime(selectedRide.ride_started_at)}</td>
                        </tr>
                        <tr>
                          <td><strong>Completed:</strong></td>
                          <td>{formatDateTime(selectedRide.completed_at)}</td>
                        </tr>
                        <tr>
                          <td><strong>Duration:</strong></td>
                          <td>{calculateDuration(selectedRide.ride_started_at, selectedRide.completed_at)}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>

                  {/* Rider & Driver Information */}
                  <div className="col-md-6">
                    <h6 className="fw-bold mb-3">Participants</h6>
                    <div className="card mb-2">
                      <div className="card-header bg-primary text-white">
                        <strong>Rider Information</strong>
                      </div>
                      <div className="card-body">
                        <p><strong>Name:</strong> {selectedRide.rider_name || 'N/A'}</p>
                        <p><strong>Phone:</strong> {selectedRide.rider_phone || 'N/A'}</p>
                        <p><strong>Email:</strong> {selectedRide.rider_email || 'N/A'}</p>
                      </div>
                    </div>
                    <div className="card">
                      <div className="card-header bg-success text-white">
                        <strong>Driver Information</strong>
                      </div>
                      <div className="card-body">
                        <p><strong>Name:</strong> {selectedRide.driver_name || 'Not Assigned'}</p>
                        <p><strong>Phone:</strong> {selectedRide.driver_phone || 'N/A'}</p>
                        <p><strong>Vehicle:</strong> {selectedRide.driver_vehicle || 'N/A'}</p>
                        <p><strong>License:</strong> {selectedRide.driver_license || 'N/A'}</p>
                      </div>
                    </div>
                  </div>
                </div>

                <hr />

                {/* Location Information */}
                <div className="row">
                  <div className="col-12">
                    <h6 className="fw-bold mb-3">Location Details</h6>
                    <div className="row">
                      <div className="col-md-6">
                        <div className="card">
                          <div className="card-header bg-info text-white">
                            <i className="bi bi-geo-alt me-2"></i>
                            Pickup Location
                          </div>
                          <div className="card-body">
                            <p>{selectedRide.pickup_location || 'N/A'}</p>
                            {selectedRide.pickup_coordinates && (
                              <small className="text-muted">
                                Coordinates: {selectedRide.pickup_coordinates}
                              </small>
                            )}
                          </div>
                        </div>
                      </div>
                      <div className="col-md-6">
                        <div className="card">
                          <div className="card-header bg-warning text-white">
                            <i className="bi bi-flag me-2"></i>
                            Destination
                          </div>
                          <div className="card-body">
                            <p>{selectedRide.destination || 'N/A'}</p>
                            {selectedRide.destination_coordinates && (
                              <small className="text-muted">
                                Coordinates: {selectedRide.destination_coordinates}
                              </small>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>

                <hr />

                {/* Fare Information */}
                <div className="row">
                  <div className="col-md-6">
                    <h6 className="fw-bold mb-3">Fare Breakdown</h6>
                    <table className="table table-sm">
                      <tbody>
                        <tr>
                          <td><strong>Base Fare:</strong></td>
                          <td>₹{selectedRide.base_fare || '0'}</td>
                        </tr>
                        <tr>
                          <td><strong>Distance Fare:</strong></td>
                          <td>₹{selectedRide.distance_fare || '0'}</td>
                        </tr>
                        <tr>
                          <td><strong>Time Fare:</strong></td>
                          <td>₹{selectedRide.time_fare || '0'}</td>
                        </tr>
                        <tr>
                          <td><strong>Commission:</strong></td>
                          <td>₹{selectedRide.commission || '0'} ({selectedRide.commission_percentage || '0'}%)</td>
                        </tr>
                        <tr className="table-primary">
                          <td><strong>Total Fare:</strong></td>
                          <td><strong>₹{selectedRide.total_fare || '0'}</strong></td>
                        </tr>
                        <tr>
                          <td><strong>Payment Status:</strong></td>
                          <td>
                            <span className={`badge ${selectedRide.payment_status === 'paid' ? 'bg-success' : 'bg-warning'}`}>
                              {selectedRide.payment_status || 'Pending'}
                            </span>
                          </td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                  <div className="col-md-6">
                    <h6 className="fw-bold mb-3">Trip Details</h6>
                    <table className="table table-sm">
                      <tbody>
                        <tr>
                          <td><strong>Distance:</strong></td>
                          <td>{selectedRide.distance || 'N/A'} km</td>
                        </tr>
                        <tr>
                          <td><strong>Estimated Time:</strong></td>
                          <td>{selectedRide.estimated_time || 'N/A'} min</td>
                        </tr>
                        <tr>
                          <td><strong>Actual Time:</strong></td>
                          <td>{calculateDuration(selectedRide.ride_started_at, selectedRide.completed_at)}</td>
                        </tr>
                        <tr>
                          <td><strong>Route:</strong></td>
                          <td>{selectedRide.route_taken || 'Standard route'}</td>
                        </tr>
                        <tr>
                          <td><strong>Special Instructions:</strong></td>
                          <td>{selectedRide.special_instructions || 'None'}</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Additional Information */}
                {(selectedRide.cancelled_reason || selectedRide.rider_feedback || selectedRide.driver_feedback) && (
                  <>
                    <hr />
                    <div className="row">
                      <div className="col-12">
                        <h6 className="fw-bold mb-3">Additional Information</h6>
                        {selectedRide.cancelled_reason && (
                          <div className="alert alert-danger">
                            <strong>Cancellation Reason:</strong> {selectedRide.cancelled_reason}
                          </div>
                        )}
                        {selectedRide.rider_feedback && (
                          <div className="alert alert-info">
                            <strong>Rider Feedback:</strong> {selectedRide.rider_feedback}
                            {selectedRide.rider_rating && (
                              <span className="ms-2">
                                Rating: {selectedRide.rider_rating}/5 ⭐
                              </span>
                            )}
                          </div>
                        )}
                        {selectedRide.driver_feedback && (
                          <div className="alert alert-success">
                            <strong>Driver Feedback:</strong> {selectedRide.driver_feedback}
                            {selectedRide.driver_rating && (
                              <span className="ms-2">
                                Rating: {selectedRide.driver_rating}/5 ⭐
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  </>
                )}
              </div>
              
              <div className="modal-footer">
                <button type="button" className="btn btn-secondary" onClick={closeRideDetails}>
                  Close
                </button>
                {selectedRide.route_map_url && (
                  <a
                    href={selectedRide.route_map_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-primary"
                  >
                    <i className="bi bi-map me-1"></i>
                    View Route
                  </a>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      <style jsx>{`
        .blink {
          animation: blink 1s infinite;
        }
        @keyframes blink {
          0%, 50% { opacity: 1; }
          51%, 100% { opacity: 0.3; }
        }
        .spin {
          animation: spin 1s linear infinite;
        }
        @keyframes spin {
          from { transform: rotate(0deg); }
          to { transform: rotate(360deg); }
        }
        .table-warning {
          --bs-table-bg: #fff3cd;
        }
      `}</style>
    </>
  );
};

export default RidesManagement;
