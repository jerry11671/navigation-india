import React, { useState, useEffect, useCallback } from 'react';
import AdminSidebar from './AdminSidebar';
import axios from 'axios';
import { useAuth } from '../../AuthContext';

const Pricing = () => {
  const [vehicleTypes, setVehicleTypes] = useState([]);
  const [filteredVehicleTypes, setFilteredVehicleTypes] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [selectedVehicle, setSelectedVehicle] = useState(null);
  const [editedBaseFare, setEditedBaseFare] = useState('');
  const [editedRatePerKm, setEditedRatePerKm] = useState('');
  const [editedRatePerMinute, setEditedRatePerMinute] = useState('');
  const [editedMinimumFare, setEditedMinimumFare] = useState('');
  const [commissionPercentage, setCommissionPercentage] = useState('');
  const [saving, setSaving] = useState(false);
  const [globalCommission, setGlobalCommission] = useState('');
  const [applyingGlobalCommission, setApplyingGlobalCommission] = useState(false);
  
  const { apipath } = useAuth();

  useEffect(() => {
    fetchVehicleTypes();
  }, [fetchVehicleTypes]);

  // Update filtered results when vehicleTypes or searchTerm changes
  useEffect(() => {
    if (!searchTerm.trim()) {
      setFilteredVehicleTypes(vehicleTypes);
      return;
    }

    const filtered = vehicleTypes.filter(vehicle => 
      vehicle.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      vehicle.category.toLowerCase().includes(searchTerm.toLowerCase())
    );
    setFilteredVehicleTypes(filtered);
  }, [vehicleTypes, searchTerm]);

  const handleSearchChange = (e) => {
    setSearchTerm(e.target.value);
  };

  const handleApplyGlobalCommission = async () => {
    const commissionValue = parseFloat(globalCommission);
    
    if (isNaN(commissionValue) || commissionValue < 0 || commissionValue > 100) {
      alert('Please enter a valid commission percentage between 0 and 100');
      return;
    }

    const actionText = commissionValue === 0 ? 'remove commission from' : `apply ${commissionValue}% commission to`;
    if (!window.confirm(`Are you sure you want to ${actionText} all vehicle types?`)) {
      return;
    }

    try {
      setApplyingGlobalCommission(true);
      const token = sessionStorage.getItem("token");
      
      // Update each vehicle's commission_percentage individually
      const updatePromises = vehicleTypes.map(vehicle => {
        const payload = {
          name: vehicle.name,
          category: vehicle.category,
          base_fare: vehicle.base_fare,
          rate_per_km: vehicle.rate_per_km,
          rate_per_minute: vehicle.rate_per_minute,
          minimum_fare: vehicle.minimum_fare,
          commission_percentage: commissionValue
        };
        
        return axios.put(
          `${apipath}/manage/vehicle-types/${vehicle.id}/`,
          payload,
          {
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            }
          }
        );
      });

      await Promise.all(updatePromises);
      
      // Refresh data from server
      await fetchVehicleTypes();
      
      const successText = commissionValue === 0 ? 'Commission removed successfully from all vehicle types!' : `Global commission of ${commissionValue}% applied successfully to all vehicle types!`;
      alert(successText);
      setGlobalCommission('');
    } catch (error) {
      console.error('Error applying global commission:', error);
      alert(`Failed to apply global commission: ${error.response?.data?.message || error.message}`);
    } finally {
      setApplyingGlobalCommission(false);
    }
  };

  const fetchVehicleTypes = useCallback(async () => {
    try {
      setLoading(true);
      setError('');
      const token = sessionStorage.getItem("token");
      
      const response = await axios.get(`${apipath}/manage/vehicle-types/`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      });
      
      setVehicleTypes(response.data);
    } catch (error) {
      console.error('Error fetching vehicle types:', error);
      setError('Failed to fetch vehicle types');
    } finally {
      setLoading(false);
    }
  }, [apipath]);

  const handleEditBaseFare = (vehicle) => {
    setSelectedVehicle(vehicle);
    setEditedBaseFare(vehicle.base_fare?.toString() || '');
    setEditedRatePerKm(vehicle.rate_per_km?.toString() || '');
    setEditedRatePerMinute(vehicle.rate_per_minute?.toString() || '');
    setEditedMinimumFare(vehicle.minimum_fare?.toString() || '');
    setCommissionPercentage(vehicle.commission_percentage?.toString() || '');
    setShowModal(true);
  };

  const handleCloseModal = () => {
    setShowModal(false);
    setSelectedVehicle(null);
    setEditedBaseFare('');
    setEditedRatePerKm('');
    setEditedRatePerMinute('');
    setEditedMinimumFare('');
    setCommissionPercentage('');
  };



  const handleSaveChanges = async () => {
    if (!selectedVehicle) return;
    
    try {
      setSaving(true);
      const token = sessionStorage.getItem("token");
      
      const payload = {
        name: selectedVehicle.name,
        category: selectedVehicle.category,
        base_fare: parseFloat(editedBaseFare) || 0,
        rate_per_km: parseFloat(editedRatePerKm) || 0,
        rate_per_minute: parseFloat(editedRatePerMinute) || 0,
        minimum_fare: parseFloat(editedMinimumFare) || 0,
        commission_percentage: parseFloat(commissionPercentage) || 0
      };
      
      const response = await axios.put(
        `${apipath}/manage/vehicle-types/${selectedVehicle.id}/`,
        payload,
        {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        }
      );
      
      console.log('Update response:', response.data);
      
      // Update local state
      setVehicleTypes(prev => 
        prev.map(vehicle => 
          vehicle.id === selectedVehicle.id 
            ? { 
                ...vehicle, 
                base_fare: parseFloat(editedBaseFare) || 0,
                rate_per_km: parseFloat(editedRatePerKm) || 0,
                rate_per_minute: parseFloat(editedRatePerMinute) || 0,
                minimum_fare: parseFloat(editedMinimumFare) || 0,
                commission_percentage: parseFloat(commissionPercentage) || 0
              }
            : vehicle
        )
      );
      
      // Refresh data from server
      await fetchVehicleTypes();
      
      alert('Pricing updated successfully!');
      handleCloseModal();
    } catch (error) {
      console.error('Error updating pricing:', error);
      alert(`Failed to update pricing: ${error.response?.data?.message || error.message}`);
    } finally {
      setSaving(false);
    }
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
            <h1>Vehicle Pricing & Commission Management</h1>
          </div>

          <div className="container-fluid">
        
        {/* Search Bar */}
        <div className="row mt-3">
          <div className="col-md-6">
            <div className="input-group">
              <span className="input-group-text">
                <i className="bi bi-search"></i>
              </span>
              <input
                type="text"
                className="form-control"
                placeholder="Search by vehicle name or category..."
                value={searchTerm}
                onChange={handleSearchChange}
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
        </div>

        {/* Global Commission Section */}
        <div className="row mt-3">
          <div className="col-md-12">
            <div className="card border-gray">
              <div className="card-header  bg-opacity-10">
                <h6 className="mb-0">
                  <i className="bi bi-percent me-2"></i>
                  Global Commission Management
                </h6>
              </div>
              <div className="card-body">
                <div className="row align-items-end">
                  <div className="col-md-3">
                    <label htmlFor="globalCommissionInput" className="form-label">
                      <strong>Commission Percentage (%)</strong>
                    </label>
                    <input
                      type="number"
                      id="globalCommissionInput"
                      className="form-control"
                      value={globalCommission}
                      onChange={(e) => setGlobalCommission(e.target.value)}
                      placeholder="Enter commission % (0 for no commission)"
                      min="0"
                      max="100"
                      step="0.01"
                      disabled={applyingGlobalCommission}
                    />
                  </div>
                  <div className="col-md-9">
                    <div className="d-flex gap-2">
                      <button
                        className="btn btn-outline-primary btn-sm"
                        onClick={handleApplyGlobalCommission}
                        disabled={applyingGlobalCommission || globalCommission === ''}
                      >
                        {applyingGlobalCommission ? (
                          <>
                            <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                            Applying...
                          </>
                        ) : (
                          <>
                            <i className="bi bi-check-circle me-1"></i>
                            Apply to All
                          </>
                        )}
                      </button>
                    </div>
                    <small className="text-muted mt-1 d-block">
                      Apply the same commission percentage to all vehicle types. Enter 0 to remove commission from all vehicles.
                    </small>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
        
        {loading && (
          <div className="text-center mt-4">
            <div className="spinner-border" role="status">
              <span className="visually-hidden">Loading...</span>
            </div>
            <p className="mt-2">Loading vehicle types...</p>
          </div>
        )}

        {error && (
          <div className="alert alert-danger mt-4" role="alert">
            {error}
            <button 
              className="btn btn-sm btn-outline-danger ms-2"
              onClick={fetchVehicleTypes}
            >
              Retry
            </button>
          </div>
        )}

        {!loading && !error && (
          <>
            {/* Search Results Summary */}
            <div className="mt-3 mb-2">
              <small className="text-muted">
                {searchTerm 
                  ? `Showing ${filteredVehicleTypes.length} of ${vehicleTypes.length} vehicle types`
                  : `Total: ${vehicleTypes.length} vehicle types`
                }
              </small>
            </div>
            
            <div className="table-responsive">
              <table className="table table-striped table-hover">
              <thead className="table-dark">
                <tr>
                  {/* <th style={{ color: 'black' }}>ID</th> */}
                  <th style={{ color: 'black' }}>Name</th>
                  <th style={{ color: 'black' }}>Category</th>
                  <th style={{ color: 'black' }}>Base Fare</th>
                  <th style={{ color: 'black' }}>Rate/KM</th>
                  <th style={{ color: 'black' }}>Rate/Min</th>
                  <th style={{ color: 'black' }}>Min Fare</th>
                  <th style={{ color: 'black' }}>Commission</th>
                  <th style={{ color: 'black' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredVehicleTypes.length === 0 ? (
                  <tr>
                    <td colSpan="8" className="text-center py-4">
                      {searchTerm ? 'No vehicle types found matching your search' : 'No vehicle types found'}
                    </td>
                  </tr>
                ) : (
                  filteredVehicleTypes.map((vehicle) => (
                    <tr key={vehicle.id}>
                      {/* <td>{vehicle.id}</td> */}
                      <td>{vehicle.name}</td>
                      <td>
                        <span className={`badge ${vehicle.category === 'passenger' ? 'bg-primary' : 'bg-success'}`}>
                          {vehicle.category.charAt(0).toUpperCase() + vehicle.category.slice(1)}
                        </span>
                      </td>
                      <td>
                        <span className="fw-bold">₹{vehicle.base_fare || 'N/A'}</span>
                      </td>
                      <td>
                        <span className="fw-bold">₹{vehicle.rate_per_km || 'N/A'}</span>
                      </td>
                      <td>
                        <span className="fw-bold">₹{vehicle.rate_per_minute || 'N/A'}</span>
                      </td>
                      <td>
                        <span className="fw-bold">₹{vehicle.minimum_fare || 'N/A'}</span>
                      </td>
                      <td>
                        <span className="fw-bold text-info">
                          {vehicle.commission_percentage ? `${vehicle.commission_percentage}%` : '0%'}
                        </span>
                      </td>
                      <td>
                        <button
                          className="btn btn-outline-primary btn-sm"
                          onClick={() => handleEditBaseFare(vehicle)}
                        >
                          <i className="bi bi-pencil-square me-1"></i>
                          Edit Pricing
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
            </div>
          </>
        )}
      </div>

      {/* Base Fare Edit Modal */}
      {showModal && selectedVehicle && (
        <div className="modal fade show d-block" tabIndex="-1" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog">
            <div className="modal-content">
              <div className="modal-header">
                <h5 className="modal-title">
                  Edit Pricing - {selectedVehicle.name}
                </h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={handleCloseModal}
                ></button>
              </div>
              
              <div className="modal-body">
                <div className="mb-3">
                  <div className="row">
                    <div className="col-md-6">
                      <strong>Vehicle ID:</strong> {selectedVehicle.id}
                    </div>
                    <div className="col-md-6">
                      <strong>Category:</strong> {selectedVehicle.category}
                    </div>
                  </div>
                </div>

                <hr />

                <div className="row">
                  <div className="col-md-6">
                    <div className="mb-3">
                      <label htmlFor="baseFareInput" className="form-label">
                        <strong>Base Fare (₹)</strong>
                      </label>
                      <input
                        type="number"
                        id="baseFareInput"
                        className="form-control"
                        value={editedBaseFare}
                        onChange={(e) => setEditedBaseFare(e.target.value)}
                        placeholder="Enter base fare"
                        min="0"
                        step="0.01"
                      />
                      <div className="form-text">
                        Current: ₹{selectedVehicle.base_fare || 'N/A'}
                      </div>
                    </div>
                  </div>
                  
                  <div className="col-md-6">
                    <div className="mb-3">
                      <label htmlFor="ratePerKmInput" className="form-label">
                        <strong>Rate per KM (₹)</strong>
                      </label>
                      <input
                        type="number"
                        id="ratePerKmInput"
                        className="form-control"
                        value={editedRatePerKm}
                        onChange={(e) => setEditedRatePerKm(e.target.value)}
                        placeholder="Enter rate per km"
                        min="0"
                        step="0.01"
                      />
                      <div className="form-text">
                        Current: ₹{selectedVehicle.rate_per_km || 'N/A'}
                      </div>
                    </div>
                  </div>
                </div>

                <div className="row">
                  <div className="col-md-6">
                    <div className="mb-3">
                      <label htmlFor="ratePerMinuteInput" className="form-label">
                        <strong>Rate per Minute (₹)</strong>
                      </label>
                      <input
                        type="number"
                        id="ratePerMinuteInput"
                        className="form-control"
                        value={editedRatePerMinute}
                        onChange={(e) => setEditedRatePerMinute(e.target.value)}
                        placeholder="Enter rate per minute"
                        min="0"
                        step="0.01"
                      />
                      <div className="form-text">
                        Current: ₹{selectedVehicle.rate_per_minute || 'N/A'}
                      </div>
                    </div>
                  </div>
                  
                  <div className="col-md-6">
                    <div className="mb-3">
                      <label htmlFor="minimumFareInput" className="form-label">
                        <strong>Minimum Fare (₹)</strong>
                      </label>
                      <input
                        type="number"
                        id="minimumFareInput"
                        className="form-control"
                        value={editedMinimumFare}
                        onChange={(e) => setEditedMinimumFare(e.target.value)}
                        placeholder="Enter minimum fare"
                        min="0"
                        step="0.01"
                      />
                      <div className="form-text">
                        Current: ₹{selectedVehicle.minimum_fare || 'N/A'}
                      </div>
                    </div>
                  </div>
                </div>

                <hr />

                <div className="row">
                  <div className="col-md-12">
                    <div className="mb-3">
                      <label htmlFor="commissionInput" className="form-label">
                        <strong>Commission Percentage (%)</strong>
                      </label>
                      <input
                        type="number"
                        id="commissionInput"
                        className="form-control"
                        value={commissionPercentage}
                        onChange={(e) => setCommissionPercentage(e.target.value)}
                        placeholder="Enter commission percentage (0 for no commission)"
                        min="0"
                        max="100"
                        step="0.01"
                      />
                      <div className="form-text">
                        Current: {selectedVehicle.commission_percentage || 0}%
                      </div>
                    </div>
                  </div>
                </div>

                {/* Pricing Summary Preview */}
                {(editedBaseFare || editedRatePerKm || editedRatePerMinute || editedMinimumFare || commissionPercentage) && (
                  <div className="alert alert-info">
                    <h6 className="alert-heading">
                      <i className="bi bi-calculator me-2"></i>
                      Pricing Summary
                    </h6>
                    <div className="row">
                      <div className="col-6">
                        <strong>Base Fare:</strong> ₹{editedBaseFare || '0'}
                      </div>
                      <div className="col-6">
                        <strong>Rate per KM:</strong> ₹{editedRatePerKm || '0'}
                      </div>
                    </div>
                    <div className="row mt-2">
                      <div className="col-6">
                        <strong>Rate per Minute:</strong> ₹{editedRatePerMinute || '0'}
                      </div>
                      <div className="col-6">
                        <strong>Minimum Fare:</strong> ₹{editedMinimumFare || '0'}
                      </div>
                    </div>
                    <div className="row mt-2">
                      <div className="col-6">
                        <strong>Commission:</strong> {commissionPercentage || '0'}%
                      </div>
                    </div>
                  </div>
                )}
              </div>
              
              <div className="modal-footer">
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={handleCloseModal}
                  disabled={saving}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  className="btn btn-primary"
                  onClick={handleSaveChanges}
                  disabled={saving || (!editedBaseFare && !editedRatePerKm && !editedRatePerMinute && !editedMinimumFare && !commissionPercentage)}
                >
                  {saving ? (
                    <>
                      <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                      Saving...
                    </>
                  ) : (
                    <>
                      <i className="bi bi-check-circle me-1"></i>
                      Save Changes
                    </>
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
        </div>
      </div>
    </>
  );
};

export default Pricing;
