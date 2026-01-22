import React, { useState, useEffect, useCallback } from 'react';
import AdminSidebar from './AdminSidebar';
import axios from 'axios';
import { useAuth } from '../../AuthContext';
import iziToast from 'izitoast';

const DocumentMng = () => {
  const [drivers, setDrivers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedDriver, setSelectedDriver] = useState(null);
  const [showModal, setShowModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0); // Force re-render key
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [filteredDrivers, setFilteredDrivers] = useState([]);
  const [, setSearchLoading] = useState(false);
  const [rejectionReasons, setRejectionReasons] = useState({}); // Per-document rejection reasons
  const [showRejectionInputs, setShowRejectionInputs] = useState({}); // Per-document input visibility
  const [processingAction, setProcessingAction] = useState(null); // Track which action is being processed: 'approve' or 'reject'
  
  const { apipath } = useAuth();

  const fetchDrivers = useCallback(async () => {
    try {
      setLoading(true);
      setError('');
      
      const token = sessionStorage.getItem("token");
      if (!token) {
        setError('Authentication required');
        setLoading(false);
        return;
      }

      const response = await axios.get(`${apipath}/manage/drivers/`, {
        headers: { Authorization: `Bearer ${token}` }
      });

      setDrivers(response.data || []);
      setFilteredDrivers(response.data || []);
    } catch (error) {
      console.error('Error fetching drivers:', error);
      setError(error.response?.data?.message || 'Failed to fetch drivers data');
    } finally {
      setLoading(false);
    }
  }, [apipath]);

  useEffect(() => {
    fetchDrivers();
  }, [fetchDrivers]);

  const getDriverStatusWithDetails = useCallback((driver) => {
    const isDocumentExpiringSoon = (expiryDate) => {
      if (!expiryDate) return false;

      const expiry = new Date(expiryDate);
      const today = new Date();
      const twoWeeksFromNow = new Date();
      twoWeeksFromNow.setDate(today.getDate() + 14);

      return expiry <= twoWeeksFromNow && expiry >= today;
    };

    const isDocumentExpired = (expiryDate) => {
      if (!expiryDate) return false;

      const expiry = new Date(expiryDate);
      const today = new Date();

      return expiry < today;
    };

    const docs = driver.documents || [];
    
    if (docs.length === 0) return { status: 'pending', details: 'No documents' };
    
    const approvedCount = docs.filter(doc => doc?.verification_status === 'approved').length;
    const rejectedCount = docs.filter(doc => doc?.verification_status === 'rejected').length;
    const pendingCount = docs.filter(doc => !doc?.verification_status || doc?.verification_status === 'pending').length;
    
    // Check for expiring/expired documents
    const expiredCount = docs.filter(doc => isDocumentExpired(doc.expiry_date)).length;
    const expiringSoonCount = docs.filter(doc => isDocumentExpiringSoon(doc.expiry_date)).length;
    
    let status = 'pending';
    let details = '';
    
    if (rejectedCount > 0) {
      status = 'rejected';
      details = `${rejectedCount} rejected, ${approvedCount} approved, ${pendingCount} pending`;
    } else if (approvedCount === docs.length) {
      status = 'approved';
      details = `All ${docs.length} documents approved`;
    } else {
      status = 'pending';
      details = `${approvedCount} approved, ${pendingCount} pending`;
    }
    
    // Add expiry warnings to details
    if (expiredCount > 0) {
      details += ` | ${expiredCount} expired`;
    }
    if (expiringSoonCount > 0) {
      details += ` | ${expiringSoonCount} expiring soon`;
    }
    
    return { status, details };
  }, []);

  // Filter drivers based on search term and status
  useEffect(() => {
    const filterDrivers = () => {
      setSearchLoading(true);
      
      let filtered = [...drivers];

      // Filter by search term (driver name or ID)
      if (searchTerm.trim()) {
        filtered = filtered.filter(driver => {
          const driverName = driver.user?.full_name?.toLowerCase() || '';
          const driverId = driver.user?.id?.toString().toLowerCase() || '';
          const driverEmail = driver.user?.email?.toLowerCase() || '';
          const driverMobile = driver.user?.mobile_number?.toLowerCase() || '';
          const searchLower = searchTerm.toLowerCase();
          
          return driverName.includes(searchLower) || 
                 driverId.includes(searchLower) || 
                 driverEmail.includes(searchLower) ||
                 driverMobile.includes(searchLower);
        });
      }

      // Filter by status
      if (statusFilter !== 'all') {
        filtered = filtered.filter(driver => {
          const { status } = getDriverStatusWithDetails(driver);
          return status === statusFilter;
        });
      }

      // Sort by created_at or id descending (newest first)
      filtered = filtered.sort((a, b) => {
        const dateA = new Date(a.created_at || a.user?.date_joined || 0);
        const dateB = new Date(b.created_at || b.user?.date_joined || 0);
        return dateB - dateA;
      });

      // Add a small delay to show the search is working
      setTimeout(() => {
        setFilteredDrivers(filtered);
        setSearchLoading(false);
      }, 100);

    };

    filterDrivers();
  }, [drivers, searchTerm, statusFilter, getDriverStatusWithDetails]);

  const getStatusBadge = (status) => {
    switch (status) {
      case 'approved':
        return 'badge bg-success';
      case 'rejected':
        return 'badge bg-danger';
      default:
        return 'badge bg-warning';
    }
  };

  const handleViewDocuments = (driver) => {
    setSelectedDriver(driver);
    setShowModal(true);
  };

  const handleCloseModal = () => {
    setShowModal(false);
    setSelectedDriver(null);
    // Clear all rejection inputs when closing modal
    setRejectionReasons({});
    setShowRejectionInputs({});
    setProcessingAction(null); // Reset processing action
  };

  const handleDocumentAction = async (action) => {
    if (!selectedDriver) return;
    
    // If rejecting all documents, check for rejection reason from bulk input
    if (action === 'rejected') {
      const bulkRejectionReason = rejectionReasons['bulk'] || '';
      if (!bulkRejectionReason || bulkRejectionReason.trim() === '') {
        iziToast.warning({
          title: 'Missing Information',
          message: 'Please provide a reason before rejecting all documents',
          position: 'topRight',
          timeout: 4000,
          close: true,
          closeOnClick: true,
          closeOnEscape: true,
          theme: 'light',
          color: 'orange',
          icon: 'fas fa-exclamation-triangle',
          progressBar: true,
          transitionIn: 'fadeInLeft',
          transitionOut: 'fadeOutRight'
        });
        setShowRejectionInputs(prev => ({ ...prev, bulk: true }));
        return;
      }
    }

    // Show confirmation dialog
    iziToast.question({
      timeout: 0,
      close: false,
      overlay: true,
      overlayClose: false,
      displayMode: 'once',
      id: 'documentActionConfirm',
      zindex: 9999,
      backgroundColor: '#ffffff',
      titleColor: '#000000',
      messageColor: '#000000',
      borderColor: '#ffb366',
      borderWidth: 2,
      layout: 2,
      balloon: false,
      title: 'Confirm Action',
      message: `${action === 'approved' ? 'Approve' : 'Reject'} all documents for ${selectedDriver.user?.full_name || 'this driver'}?`,
      position: 'center',
      buttons: [
        [`<button style="background-color: #90ee90; color: #000; border: 1px solid #90ee90; padding: 8px 16px; border-radius: 4px; font-weight: 500;">Yes, ${action === 'approved' ? 'Approve' : 'Reject'}</button>`, function (instance, toast) {
          instance.hide({ transitionOut: 'fadeOut' }, toast, 'button');
          performDocumentAction(action);
        }, true],
        [`<button style="background-color: #ffb366; color: #000; border: 1px solid #ffb366; padding: 8px 16px; border-radius: 4px; font-weight: 500; margin-left: 8px;">Cancel</button>`, function (instance, toast) {
          instance.hide({ transitionOut: 'fadeOut' }, toast, 'button');
        }]
      ]
    });
  };

  const performDocumentAction = async (action) => {
    try {
      setSaving(true);
      setProcessingAction(action === 'approved' ? 'approve' : 'reject');
      const token = sessionStorage.getItem("token");
      
      // Update all documents to the selected action
      const updatedDocuments = selectedDriver.documents.map(doc => ({
        document_type: doc.document_type,
        document_url: doc.document_url,
        verification_status: action,
        issue_date: doc.issue_date || null,
        expiry_date: doc.expiry_date || null,
        rejection_reason: action === 'rejected' ? rejectionReasons['bulk']?.trim() : doc.rejection_reason
      }));

      // Create a shallow copy to avoid mutating state
      const cleanUser = { ...selectedDriver.user };
      // Explicitly delete the password field
      delete cleanUser.password;

      // Create payload with only writable fields (exclude read-only fields)
      const payload = {
        // User fields (only writable ones)
        user: {
          mobile_number: cleanUser?.mobile_number,
          username: cleanUser?.username,
          email: cleanUser?.email,
          full_name: cleanUser?.full_name,
          first_name: cleanUser?.first_name,
          last_name: cleanUser?.last_name,
          date_of_birth: cleanUser?.date_of_birth,
          gender: cleanUser?.gender,
          profile_picture_url: cleanUser?.profile_picture_url,
          emergency_contact: cleanUser?.emergency_contact
        },
        // Vehicle fields
        vehicle_type_id: selectedDriver.vehicle_type_id,
        vehicle_category_name: selectedDriver.vehicle_category_name,
        vehicle_manufacture_year: selectedDriver.vehicle_manufacture_year,
        vehicle_license_plate_number: selectedDriver.vehicle_license_plate_number,
        vehicle_seating_capacity: selectedDriver.vehicle_seating_capacity,
        vehicle_luggage_capacity: selectedDriver.vehicle_luggage_capacity,
        vehicle_registration_number_official: selectedDriver.vehicle_registration_number_official,
        vehicle_make: selectedDriver.vehicle_make,
        vehicle_model: selectedDriver.vehicle_model,
        vehicle_color: selectedDriver.vehicle_color,
        driving_license_number: selectedDriver.driving_license_number,
        is_online: selectedDriver.is_online,
        is_on_trip: selectedDriver.is_on_trip,
        current_location: selectedDriver.current_location,
        auto_renew_enabled: selectedDriver.auto_renew_enabled,
        vehicle_access_types: selectedDriver.vehicle_access_types,
        // Updated documents
        documents: updatedDocuments
      };

      const response = await axios.put(
        `${apipath}/manage/drivers/${selectedDriver.id}/`,
        payload,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      console.log('Update response:', response.data);

      // Update the driver in the main list
      setDrivers(prev => 
        prev.map(driver => 
          driver.id === selectedDriver.id 
            ? { ...driver, documents: updatedDocuments }
            : driver
        )
      );
      
      // Force re-render to update status badges
      setRefreshKey(prev => prev + 1);
      
      // Clear rejection reason input after successful action
      if (action === 'rejected') {
        setRejectionReasons(prev => ({ ...prev, bulk: '' }));
        setShowRejectionInputs(prev => ({ ...prev, bulk: false }));
      } else if (action === 'approved') {
        // Hide rejection input if it was shown
        setShowRejectionInputs(prev => ({ ...prev, bulk: false }));
      }
      
      // Show success message and close modal
      iziToast.success({
        title: 'Success!',
        message: `All documents ${action} successfully`,
        position: 'topRight',
        timeout: 3000,
        close: true,
        closeOnClick: true,
        closeOnEscape: true,
        theme: 'light',
        color: 'green',
        icon: 'fas fa-check-circle',
        progressBar: true,
        transitionIn: 'fadeInLeft',
        transitionOut: 'fadeOutRight'
      });
      
      // Close the modal after successful action
      handleCloseModal();
      
    } catch (error) {
      console.error('Error updating documents:', error);
      iziToast.error({
        title: 'Error',
        message: `Failed to ${action} documents. Please try again.`,
        position: 'topRight',
        timeout: 5000,
        close: true,
        closeOnClick: true,
        closeOnEscape: true,
        theme: 'light',
        color: 'red',
        icon: 'fas fa-exclamation-circle',
        progressBar: true,
        transitionIn: 'fadeInLeft',
        transitionOut: 'fadeOutRight'
      });
    } finally {
      setSaving(false);
      setProcessingAction(null);
    }
  };

  const handleSingleDocumentAction = async (docIndex, action) => {
    if (!selectedDriver) return;
    
    // If rejecting, check for rejection reason for this specific document
    let rejectionReasonToUse = null;
    if (action === 'rejected') {
      // Get rejection reason from state or existing document reason
      const docRejectionReason = rejectionReasons[docIndex] !== undefined 
        ? rejectionReasons[docIndex] 
        : (selectedDriver.documents[docIndex]?.rejection_reason || '');
      
      if (!docRejectionReason || docRejectionReason.trim() === '') {
        iziToast.warning({
          title: 'Missing Information',
          message: 'Please provide a rejection reason for this document',
          position: 'topRight',
          timeout: 4000,
          close: true,
          closeOnClick: true,
          closeOnEscape: true,
          theme: 'light',
          color: 'orange',
          icon: 'fas fa-exclamation-triangle',
          progressBar: true,
          transitionIn: 'fadeInLeft',
          transitionOut: 'fadeOutRight'
        });
        return;
      }
      rejectionReasonToUse = docRejectionReason.trim();
    }

    const documentType = selectedDriver.documents[docIndex]?.document_type || 'document';
    
    // Show confirmation dialog
    iziToast.question({
      timeout: 0,
      close: false,
      overlay: true,
      overlayClose: false,
      displayMode: 'once',
      id: 'singleDocumentActionConfirm',
      zindex: 9999,
      backgroundColor: '#ffffff',
      titleColor: '#000000',
      messageColor: '#000000',
      borderColor: '#ffb366',
      borderWidth: 2,
      layout: 2,
      balloon: false,
      title: 'Confirm Document Action',
      message: `${action === 'approved' ? 'Approve' : 'Reject'} ${documentType} for ${selectedDriver.user?.full_name || 'this driver'}?`,
      position: 'center',
      buttons: [
        [`<button style="background-color: #90ee90; color: #000; border: 1px solid #90ee90; padding: 8px 16px; border-radius: 4px; font-weight: 500;">Yes, ${action === 'approved' ? 'Approve' : 'Reject'}</button>`, function (instance, toast) {
          instance.hide({ transitionOut: 'fadeOut' }, toast, 'button');
          performSingleDocumentAction(docIndex, action, rejectionReasonToUse);
        }, true],
        [`<button style="background-color: #ffb366; color: #000; border: 1px solid #ffb366; padding: 8px 16px; border-radius: 4px; font-weight: 500; margin-left: 8px;">Cancel</button>`, function (instance, toast) {
          instance.hide({ transitionOut: 'fadeOut' }, toast, 'button');
        }]
      ]
    });
  };

  const performSingleDocumentAction = async (docIndex, action, rejectionReasonToUse) => {
    try {
      setSaving(true);
      const token = sessionStorage.getItem("token");
      
      // Update specific document
      const updatedDocuments = selectedDriver.documents.map((doc, index) => ({
        document_type: doc.document_type,
        document_url: doc.document_url,
        verification_status: index === docIndex ? action : doc.verification_status,
        issue_date: doc.issue_date || null,
        expiry_date: doc.expiry_date || null,
        rejection_reason: index === docIndex && action === 'rejected' ? rejectionReasonToUse : doc.rejection_reason
      }));

      // Create a shallow copy to avoid mutating state
      const cleanUser = { ...selectedDriver.user };
      // Explicitly delete the password field
      delete cleanUser.password;

      console.log('=== SINGLE DOCUMENT ACTION ===');
      console.log('Action:', action);
      console.log('Document Index:', docIndex);
      console.log('Driver ID:', selectedDriver.id);
      console.log('API Endpoint:', `${apipath}/manage/drivers/${selectedDriver.id}/`);
      console.log('Updated Documents:', updatedDocuments);

      // Create payload with only writable fields (exclude read-only fields)
      const payload = {
        // User fields (only writable ones)
        user: {
          mobile_number: cleanUser?.mobile_number,
          username: cleanUser?.username,
          email: cleanUser?.email,
          full_name: cleanUser?.full_name,
          first_name: cleanUser?.first_name,
          last_name: cleanUser?.last_name,
          date_of_birth: cleanUser?.date_of_birth,
          gender: cleanUser?.gender,
          profile_picture_url: cleanUser?.profile_picture_url,
          emergency_contact: cleanUser?.emergency_contact
        },
        // Vehicle fields
        vehicle_type_id: selectedDriver.vehicle_type_id,
        vehicle_category_name: selectedDriver.vehicle_category_name,
        vehicle_manufacture_year: selectedDriver.vehicle_manufacture_year,
        vehicle_license_plate_number: selectedDriver.vehicle_license_plate_number,
        vehicle_seating_capacity: selectedDriver.vehicle_seating_capacity,
        vehicle_luggage_capacity: selectedDriver.vehicle_luggage_capacity,
        vehicle_registration_number_official: selectedDriver.vehicle_registration_number_official,
        vehicle_make: selectedDriver.vehicle_make,
        vehicle_model: selectedDriver.vehicle_model,
        vehicle_color: selectedDriver.vehicle_color,
        driving_license_number: selectedDriver.driving_license_number,
        is_online: selectedDriver.is_online,
        is_on_trip: selectedDriver.is_on_trip,
        current_location: selectedDriver.current_location,
        auto_renew_enabled: selectedDriver.auto_renew_enabled,
        vehicle_access_types: selectedDriver.vehicle_access_types,
        // Updated documents
        documents: updatedDocuments
      };

      const response = await axios.put(
        `${apipath}/manage/drivers/${selectedDriver.id}/`,
        payload,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      console.log('Update response:', response.data);

      // Update the driver in the main list
      setDrivers(prev => 
        prev.map(driver => 
          driver.id === selectedDriver.id 
            ? { ...driver, documents: updatedDocuments }
            : driver
        )
      );
      
      // Force re-render to update status badges
      setRefreshKey(prev => prev + 1);
      
      // Show success message and close modal
      iziToast.success({
        title: 'Success!',
        message: `Document ${action} successfully`,
        position: 'topRight',
        timeout: 3000,
        close: true,
        closeOnClick: true,
        closeOnEscape: true,
        theme: 'light',
        color: 'green',
        icon: 'fas fa-check-circle',
        progressBar: true,
        transitionIn: 'fadeInLeft',
        transitionOut: 'fadeOutRight'
      });
      
      // Close the modal after successful action
      handleCloseModal();
      
    } catch (error) {
      console.error('Error updating document:', error);
      iziToast.error({
        title: 'Error',
        message: `Failed to ${action} document. Please try again.`,
        position: 'topRight',
        timeout: 5000,
        close: true,
        closeOnClick: true,
        closeOnEscape: true,
        theme: 'light',
        color: 'red',
        icon: 'fas fa-exclamation-circle',
        progressBar: true,
        transitionIn: 'fadeInLeft',
        transitionOut: 'fadeOutRight'
      });
    } finally {
      setSaving(false);
    }
  };

  const handleSearchChange = (e) => {
    setSearchTerm(e.target.value);
  };

  const handleStatusFilterChange = (e) => {
    setStatusFilter(e.target.value);
  };

  // Check if document is expiring soon (within 2 weeks)
  const isDocumentExpiringSoon = (expiryDate) => {
    if (!expiryDate) return false;
    
    const expiry = new Date(expiryDate);
    const today = new Date();
    const twoWeeksFromNow = new Date();
    twoWeeksFromNow.setDate(today.getDate() + 14);
    
    return expiry <= twoWeeksFromNow && expiry >= today;
  };

  // Check if document is expired
  const isDocumentExpired = (expiryDate) => {
    if (!expiryDate) return false;
    
    const expiry = new Date(expiryDate);
    const today = new Date();
    
    return expiry < today;
  };

  // Format date for display
  const formatDate = (dateString) => {
    if (!dateString) return 'Not specified';
    
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  // Get expiry status badge
  const getExpiryStatusBadge = (expiryDate) => {
    if (!expiryDate) return null;
    
    if (isDocumentExpired(expiryDate)) {
      return <span className="badge bg-danger ms-1">Expired</span>;
    } else if (isDocumentExpiringSoon(expiryDate)) {
      return <span className="badge bg-warning ms-1">Expiring Soon</span>;
    }
    return null;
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
            <h1>Driver Document Management</h1>
          </div>

          <div className="container-fluid">
        
        {/* Search Bar */}
        <div className="search-container mt-3 mb-4">
          <div className="row g-3">
            <div className="col-md-7">
              <div className="search-box">
                <label htmlFor="searchInput" className="form-label">
                  <i className="bi bi-search me-2"></i>Search by Driver Name, ID, Mobile, or Email
                </label>
                <div className="input-group">
                  <input
                    type="text"
                    id="searchInput"
                    className="form-control"
                    placeholder="Type driver name, ID, mobile, or email..."
                    value={searchTerm}
                    onChange={handleSearchChange}
                    style={{
                      borderRadius: '8px 0 0 8px',
                      border: '2px solid #e9ecef',
                      padding: '10px 15px',
                      fontSize: '14px'
                    }}
                  />
                  {searchTerm && (
                    <button
                      className="btn btn-outline-secondary"
                      type="button"
                      onClick={() => setSearchTerm('')}
                      style={{
                        borderRadius: '0 8px 8px 0',
                        border: '2px solid #e9ecef',
                        borderLeft: 'none'
                      }}
                      title="Clear search"
                    >
                      <i className="bi bi-x-lg"></i>
                    </button>
                  )}
                </div>
              </div>
            </div>
            <div className="col-md-3">
              <div className="filter-box">
                <label htmlFor="statusFilter" className="form-label">
                  <i className="bi bi-funnel me-2"></i>Filter by Status
                </label>
                <select
                  id="statusFilter"
                  className="form-select"
                  value={statusFilter}
                  onChange={handleStatusFilterChange}
                  style={{
                    borderRadius: '8px',
                    border: '2px solid #e9ecef',
                    padding: '10px 15px',
                    fontSize: '14px'
                  }}
                >
                  <option value="all">All Statuses</option>
                  <option value="approved">Approved</option>
                  <option value="pending">Pending</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>
            </div>
            <div className="col-md-2">
              <div className="clear-filters">
                <label className="form-label" style={{ opacity: 0 }}>Clear</label>
                <button
                  className="btn btn-outline-danger w-100"
                  onClick={() => {
                    setSearchTerm('');
                    setStatusFilter('all');
                  }}
                  disabled={!searchTerm && statusFilter === 'all'}
                  style={{
                    borderRadius: '8px',
                    padding: '10px 15px',
                    fontSize: '14px'
                  }}
                >
                  <i className="bi bi-arrow-clockwise me-1"></i>
                  Clear All
                </button>
              </div>
            </div>
          </div>
        </div>
        
        {loading && (
          <div className="text-center mt-4">
            <div className="spinner-border" role="status">
              <span className="visually-hidden">Loading...</span>
            </div>
            <p className="mt-2">Loading drivers...</p>
          </div>
        )}

        {error && (
          <div className="alert alert-danger mt-4" role="alert">
            {error}
            <button 
              className="btn btn-sm btn-outline-danger ms-2"
              onClick={fetchDrivers}
            >
              Retry
            </button>
          </div>
        )}

        {!loading && !error && (
          <div className="table-responsive mt-4" key={refreshKey}>
              <table className="table table-striped table-hover">
                <thead className="table-dark" style={{ color: 'black' }}>
                  <tr>
                    <th style={{ color: 'black' }}>Driver ID</th>
                    <th style={{ color: 'black' }}>Driver Name</th>
                    <th style={{ color: 'black' }}>Mobile</th>
                    <th style={{ color: 'black' }}>Email</th>
                    <th style={{ color: 'black' }}>Status</th>
                    <th style={{ color: 'black' }}>Documents</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredDrivers.length === 0 ? (
                    <tr>
                      <td colSpan="6" className="text-center py-4">
                        {searchTerm || statusFilter !== 'all' 
                          ? 'No drivers found matching your search criteria' 
                          : 'No drivers found'
                        }
                      </td>
                    </tr>
                  ) : (
                    filteredDrivers.map((driver) => {
                      const { status, details } = getDriverStatusWithDetails(driver);
                      return (
                        <tr key={`${driver.id || driver._id}-${refreshKey}`}>
                          <td style={{ whiteSpace: "nowrap" }}>
                            {driver.user?.id?.slice(0, 4)}...{driver.user?.id?.slice(-4)}
                            <button
                              type="button"
                              className="btn btn-link btn-sm p-0 ms-2"
                              title="Copy ID"
                              style={{ fontSize: "1rem", verticalAlign: "middle" }}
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

                                copyToClipboard(driver.user?.id).then(success => {
                                  if (success) {
                                    iziToast.success({
                                      title: 'Copied!',
                                      message: 'Driver ID copied to clipboard',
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
                            >
                              <i className="fa-regular fa-copy"></i>
                            </button>
                          </td>
                          <td>{driver.user?.full_name || 'N/A'}</td>
                          <td>{driver.user?.mobile_number || 'N/A'}</td>
                          <td>{driver.user?.email || 'N/A'}</td>
                          <td>
                            <span className={getStatusBadge(status)} title={details}>
                              {status.charAt(0).toUpperCase() + status.slice(1)}
                            </span>
                            <br />
                            <small className="text-muted">{details}</small>
                          </td>
                          <td>
                            <button 
                              className="btn btn-primary btn-sm"
                              onClick={() => handleViewDocuments(driver)}
                            >
                              View Documents
                            </button>
                          </td>
                        </tr>
                      );
                    })
                  )}
                </tbody>
              </table>
            </div>
          )}
        </div>

      {/* Document View Modal */}
      {showModal && selectedDriver && (
        <div className="modal fade show d-block" tabIndex="-1" style={{ backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-lg">
            <div className="modal-content">
              <div className="modal-header">
                <h5 className="modal-title">
                  Documents - {selectedDriver.user?.full_name || 'N/A'}
                </h5>
                <button
                  type="button"
                  className="btn-close"
                  onClick={handleCloseModal}
                ></button>
              </div>
              
              <div className="modal-body">
                <div className="row mb-3">
                  <div className="col-md-6">
                    <strong>Driver ID:</strong> {selectedDriver.user?.id || 'N/A'}
                  </div>
                  <div className="col-md-6">
                    <strong>Email:</strong> {selectedDriver.user?.email || 'N/A'}
                  </div>
                </div>

                <hr />

                <h6>Uploaded Documents</h6>
                <div className="table-responsive">
                  <table className="table table-bordered">
                    <thead className="table-light">
                      <tr>
                        <th>Document Type</th>
                        <th>Issue Date</th>
                        <th>Expiry Date</th>
                        <th>Status</th>
                        <th>View Document</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>                      {selectedDriver.documents && selectedDriver.documents.length > 0 ? (
                        selectedDriver.documents.map((doc, index) => (
                          <React.Fragment key={index}>
                            <tr>
                              <td>{doc.document_type || 'Unknown'}</td>
                              <td>{formatDate(doc.issue_date)}</td>
                              <td>
                                {formatDate(doc.expiry_date)}
                                {getExpiryStatusBadge(doc.expiry_date)}
                              </td>
                              <td>
                                <span className={getStatusBadge(doc.verification_status || 'pending')}>
                                  {(doc.verification_status || 'pending').charAt(0).toUpperCase() + (doc.verification_status || 'pending').slice(1)}
                                </span>
                                {doc.verification_status === 'rejected' && doc.rejection_reason && (
                                  <div className="mt-1">
                                    <small className="text-danger">
                                      <i className="bi bi-exclamation-triangle-fill me-1"></i>
                                      {doc.rejection_reason}
                                    </small>
                                  </div>
                                )}
                              </td>
            
                              <td>
                                {doc.document_url ? (
                                  <a 
                                    href={doc.document_url} 
                                    target="_blank" 
                                    rel="noopener noreferrer"
                                    className="btn btn-outline-primary btn-sm"
                                  >
                                    View
                                  </a>
                                ) : (
                                  <span className="text-muted">No document uploaded</span>
                                )}
                              </td>
                              <td>
                                <div className="btn-group" role="group">
                                  <button
                                    type="button"
                                    className="btn btn-success btn-sm"
                                    onClick={() => handleSingleDocumentAction(index, 'approved')}
                                    disabled={saving}
                                  >
                                    Approve
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-danger btn-sm"
                                    onClick={() => {
                                      // Initialize rejection reason if not already set
                                      if (rejectionReasons[index] === undefined) {
                                        setRejectionReasons(prev => ({ ...prev, [index]: doc.rejection_reason || '' }));
                                      }
                                      setShowRejectionInputs(prev => ({ ...prev, [index]: true }));
                                    }}
                                    disabled={saving}
                                  >
                                    Reject
                                  </button>
                                  {doc.verification_status === 'rejected' && (
                                    <button
                                      type="button"
                                      className="btn btn-outline-warning btn-sm"
                                      onClick={() => {
                                        setRejectionReasons(prev => ({ ...prev, [index]: doc.rejection_reason || '' }));
                                        setShowRejectionInputs(prev => ({ ...prev, [index]: true }));
                                      }}
                                      disabled={saving}
                                    >
                                      <i className="bi bi-pencil me-1"></i>Edit Reason
                                    </button>
                                  )}
                                </div>
                              </td>
                            </tr>
                          </React.Fragment>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="6" className="text-center">No documents uploaded</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>

                {/* Individual Document Rejection Reason Input - Shows below table */}
                {Object.keys(showRejectionInputs).some(key => key !== 'bulk' && showRejectionInputs[key]) && (
                  <div className="mt-4 p-3 border rounded" style={{ backgroundColor: '#f8f9fa' }}>
                    {Object.keys(showRejectionInputs).map(index => {
                      if (index === 'bulk' || !showRejectionInputs[index]) return null;
                      const docIndex = parseInt(index, 10);
                      const doc = selectedDriver.documents[docIndex];
                      
                      return (
                        <div key={index} className="rejection-input-section mb-3">
                          <h6 className="text-danger mb-2">
                            <i className="bi bi-exclamation-triangle-fill me-2"></i>
                            {doc.verification_status === 'rejected' ? 'Update' : 'Add'} Rejection Reason for {doc.document_type || 'Document'}
                          </h6>
                          <div className="form-group mb-3">
                            <label htmlFor={`rejectionInput${index}`} className="form-label">
                              Please provide a reason for rejecting this document:
                            </label>
                            <textarea
                              id={`rejectionInput${index}`}
                              className="form-control"
                              value={rejectionReasons[index] || ''}
                              onChange={(e) => setRejectionReasons(prev => ({ 
                                ...prev, 
                                [index]: e.target.value 
                              }))}
                              placeholder="Enter reason for rejection..."
                              rows="3"
                              required
                            />
                          </div>
                          <div className="text-end">
                            <button
                              type="button"
                              className="btn btn-sm btn-outline-secondary me-2"
                              onClick={() => {
                                setRejectionReasons(prev => ({ ...prev, [index]: doc.rejection_reason || '' }));
                                setShowRejectionInputs(prev => ({ ...prev, [index]: false }));
                              }}
                            >
                              <i className="bi bi-x-circle me-1"></i>Cancel
                            </button>
                            <button
                              type="button"
                              className="btn btn-sm btn-danger"
                              onClick={() => {
                                handleSingleDocumentAction(docIndex, 'rejected');
                                setShowRejectionInputs(prev => ({ ...prev, [index]: false }));
                              }}
                              disabled={saving || !rejectionReasons[index]?.trim()}
                            >
                              <i className="bi bi-check-circle me-1"></i>
                              {saving ? 'Processing...' : (doc.verification_status === 'rejected' ? 'Update Rejection' : 'Confirm Rejection')}
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}

                <hr />

                <div className="text-center">
                  <h6>Document Actions</h6>
                  <p className="text-muted">Apply action to all documents:</p>
                  <div className="d-flex justify-content-center gap-3">
                    <button
                      type="button"
                      className="btn btn-success"
                      onClick={() => handleDocumentAction('approved')}
                      disabled={saving}
                    >
                      {saving && processingAction === 'approve' ? 'Approving All...' : 'Approve All'}
                    </button>
                    <button
                      type="button"
                      className="btn btn-danger"
                      onClick={() => {
                        setShowRejectionInputs(prev => ({ ...prev, bulk: true }));
                      }}
                      disabled={saving}
                    >
                      {saving && processingAction === 'reject' ? 'Rejecting All...' : 'Reject All'}
                    </button>
                  </div>
                </div>

                {/* Bulk Rejection Reason Input */}
                {showRejectionInputs.bulk && (
                  <div className="mt-4 rejection-input-section">
                    <h6><i className="bi bi-exclamation-triangle-fill me-2"></i>Bulk Rejection Reason</h6>
                    <div className="form-group">
                      <label htmlFor="bulkRejectionReasonInput" className="form-label">
                        Please provide a reason for rejecting all documents:
                      </label>
                      <textarea
                        id="bulkRejectionReasonInput"
                        className="form-control"
                        value={rejectionReasons.bulk || ''}
                        onChange={(e) => setRejectionReasons(prev => ({ 
                          ...prev, 
                          bulk: e.target.value 
                        }))}
                        placeholder="Enter reason for rejecting all documents..."
                        rows="3"
                        required
                      />
                    </div>
                    <div className="text-end mt-2">
                      <button
                        type="button"
                        className="btn btn-sm btn-outline-secondary me-2"
                        onClick={() => {
                          setRejectionReasons(prev => ({ ...prev, bulk: '' }));
                          setShowRejectionInputs(prev => ({ ...prev, bulk: false }));
                        }}
                      >
                        <i className="bi bi-x-circle me-1"></i>Cancel
                      </button>
                      <button
                        type="button"
                        className="btn btn-sm btn-danger"
                        onClick={() => handleDocumentAction('rejected')}
                        disabled={saving || !rejectionReasons.bulk?.trim()}
                      >
                        <i className="bi bi-check-circle me-1"></i>
                        {saving ? 'Processing...' : 'Confirm Reject All'}
                      </button>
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
                  Save Changes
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

export default DocumentMng;
