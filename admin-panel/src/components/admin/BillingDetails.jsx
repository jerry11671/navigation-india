import React, { useCallback, useEffect, useState } from "react";
import AdminSidebar from './AdminSidebar'
import axios from "axios";
import { useAuth } from "../../AuthContext";
import iziToast from 'izitoast';
import { format } from "date-fns";

const BillingDetails = () => {
  const { apipath } = useAuth();
  const [riders, setRiders] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");

  // Fetch riders data
  const fetchData = useCallback(async () => {
    try {
      const token = sessionStorage.getItem("token");
      const response = await axios.get(`${apipath}/manage/riders/`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });
      setRiders(response.data || []);
    } catch (error) {
      console.error('Error fetching riders:', error);
      iziToast.error({ 
        title: 'Error',
        message: "Failed to fetch riders", 
        position: "topRight",
        timeout: 4000,
        close: true,
        closeOnClick: true,
        theme: 'light',
        color: 'red'
      });
    }
  }, [apipath]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Filtered and sorted riders for search (newest first)
  const filteredRiders = riders
    .filter(rider =>
      (rider.full_name || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
      (rider.id || "").toLowerCase().includes(searchTerm.toLowerCase()) ||
      (rider.mobile_number || "").toLowerCase().includes(searchTerm.toLowerCase())
    )
    .sort((a, b) => {
      // Sort by created_at descending (newest first)
      const dateA = new Date(a.created_at || 0);
      const dateB = new Date(b.created_at || 0);
      return dateB - dateA;
    });

  // Delete confirmation modal state
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [riderToDelete, setRiderToDelete] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);

  // Handle delete rider
  const handleDeleteRider = async () => {
    if (!riderToDelete || isDeleting) {
      console.error('No rider selected for deletion or already deleting');
      return;
    }

    setIsDeleting(true);
    console.log('Attempting to delete rider:', riderToDelete.id);

    try {
      const token = sessionStorage.getItem("token");
      
      if (!token) {
        iziToast.error({ 
          title: 'Error',
          message: "Authentication token not found", 
          position: "topRight",
          timeout: 4000,
          close: true,
          closeOnClick: true,
          theme: 'light',
          color: 'red'
        });
        setShowDeleteModal(false);
        setRiderToDelete(null);
        setIsDeleting(false);
        return;
      }

      // Use the correct manage/riders delete endpoint
      const deleteEndpoint = `${apipath}/manage/riders/${riderToDelete.id}/`;
      console.log('Making delete request to:', deleteEndpoint);
      
      const response = await axios.delete(deleteEndpoint, { 
        headers: { 
          Authorization: `Bearer ${token}`,
          'Content-Type': 'application/json'
        } 
      });

      console.log('Delete response:', response.status, response.statusText);

      // On success, remove the rider from the local state
      setRiders(prevRiders => 
        prevRiders.filter(rider => rider.id !== riderToDelete.id)
      );
      
      iziToast.success({ 
        title: 'Success!',
        message: "Rider deleted successfully", 
        position: "topRight",
        timeout: 3000,
        close: true,
        closeOnClick: true,
        theme: 'light',
        color: 'green'
      });
      
      // Close the modal and reset state
      setShowDeleteModal(false);
      setRiderToDelete(null);
      setIsDeleting(false);

    } catch (error) {
      console.error('Error deleting rider:', error);
      console.error('Error response:', error.response);
      
      let errorMessage = "Failed to delete rider.";
      if (error.response) {
        if (error.response.status === 401) {
          errorMessage = "Authentication failed. Please login again.";
        } else if (error.response.status === 403) {
          errorMessage = "You don't have permission to delete this rider.";
        } else if (error.response.status === 404) {
          errorMessage = "Rider not found or already deleted.";
        } else if (error.response.status === 405) {
          errorMessage = "Delete operation not allowed on this endpoint.";
        } else if (error.response.data?.detail) {
          errorMessage = error.response.data.detail;
        } else if (error.response.data?.message) {
          errorMessage = error.response.data.message;
        } else {
          errorMessage = `Server error: ${error.response.status} ${error.response.statusText}`;
        }
      } else if (error.request) {
        errorMessage = "Network error. Please check your connection.";
      } else {
        errorMessage = error.message || "Unknown error occurred.";
      }
      
      iziToast.error({ 
        title: 'Error',
        message: errorMessage, 
        position: "topRight",
        timeout: 5000,
        close: true,
        closeOnClick: true,
        theme: 'light',
        color: 'red'
      });
      
      setIsDeleting(false);
      setShowDeleteModal(false);
      setRiderToDelete(null);
    }
  };

   const formatDate = (dateString) => {
      if (!dateString) return "N/A";
      const date = new Date(dateString);
      if (isNaN(date.getTime())) return "Invalid date";
      return format(date, "dd/MM/yyyy HH:mm");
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
            <h1>Rider Information</h1>
          </div>

          <div className="container-fluid mt-2 ">
            <div className='filter-flex'>
              <div className="input-group search-group ">
                <div className="input-group-prepend search-prepend">
                  <span className="input-group-text search-text" id="basic-addon1">
                    <i className="bi bi-search"></i>
                  </span>
                </div>
                <input
                  type="text"
                  className="form-control search-control "
                  placeholder="Search by Username or mobile"
                  aria-label="Search"
                  aria-describedby="basic-addon1"
                  value={searchTerm}
                  onChange={e => setSearchTerm(e.target.value)}
                />
              </div>
            </div>
            <div className="row foot-tablerow">
              <div className="col-lg-11 maintable-column">
                <div className="container mt-4">
                  <table id="datatable" className="table">
                    <thead>
                      <tr className="tr1">
                        <th>#</th>
                        <th>Rider ID</th>
                        {/* <th>Full Name</th> */}
                        <th>User name</th>
                        <th>Mobile</th>
                        <th>Email</th>
                        <th>Created At</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredRiders.map((rider, index) => (
                        <tr key={rider.id}>
                          <td>{index + 1}</td>
                          <td style={{ whiteSpace: "nowrap" }}>
                            {rider.id ? `${rider.id.slice(0, 4)}...${rider.id.slice(-4)}` : 'N/A'}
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

                                copyToClipboard(rider.id).then(success => {
                                  if (success) {
                                    iziToast.success({
                                      title: 'Copied!',
                                      message: 'Rider ID copied to clipboard',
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
                          {/* <td>{rider.full_name || rider.username}</td> */}
                          <td>{rider.full_name}</td>
                          <td>{rider.mobile_number}</td>
                          <td>{rider.email || "-"}</td>
                          <td>{formatDate(rider.created_at)}</td>
                          <td>
                            <button
                              type="button"
                              className="btn btn-danger btn-sm"
                              title="Delete Rider"
                              onClick={(e) => {
                                e.preventDefault();
                                setRiderToDelete(rider);
                                setShowDeleteModal(true);
                              }}
                              disabled={isDeleting}
                            >
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                      {filteredRiders.length === 0 && (
                        <tr>
                          <td colSpan={8} className="text-center">No riders found.</td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {showDeleteModal && (
        <div className="modal fade show" style={{ display: 'block', backgroundColor: 'rgba(0,0,0,0.5)' }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <div className="modal-header">
                <h5 className="modal-title">Confirm Delete</h5>
                <button 
                  type="button" 
                  className="btn-close" 
                  onClick={() => {
                    if (!isDeleting) {
                      setShowDeleteModal(false);
                      setRiderToDelete(null);
                    }
                  }}
                  disabled={isDeleting}
                ></button>
              </div>
              <div className="modal-body">
                <p>Are you sure you want to delete this rider?</p>
                {riderToDelete && (
                  <div className="alert alert-warning">
                    <strong>Username:</strong> {riderToDelete.username}<br/>
                    <strong>Mobile:</strong> {riderToDelete.mobile_number}
                  </div>
                )}
              </div>
              <div className="modal-footer">
                <button 
                  type="button" 
                  className="btn btn-secondary" 
                  onClick={() => {
                    setShowDeleteModal(false);
                    setRiderToDelete(null);
                    setIsDeleting(false);
                  }}
                  disabled={isDeleting}
                >
                  Cancel
                </button>
                <button 
                  type="button" 
                  className="btn btn-danger" 
                  onClick={handleDeleteRider}
                  disabled={isDeleting}
                >
                  {isDeleting ? (
                    <>
                      <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                      Deleting...
                    </>
                  ) : (
                    'Delete'
                  )}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  )
}

export default BillingDetails;
