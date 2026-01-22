import React, { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import AdminSidebar from "./AdminSidebar";
import iziToast from "izitoast";
import { format } from "date-fns";
import $ from "jquery";
import { useAuth } from '../../AuthContext';

const LUGGAGE_CAPACITY_CHOICES = [
  { value: "None", label: "None" },
  { value: "Small", label: "Small" },
  { value: "Medium", label: "Medium" },
  { value: "Large", label: "Large" },
];

const DriverManagement = () => {
  const { apipath } = useAuth();
  const [drivers, setDrivers] = useState([]);
  const [riders, setRiders] = useState([]); // <-- Add this
  const [vehicleTypes, setVehicleTypes] = useState([]); // <-- Add this
  const [, setIsLoading] = useState(false);
  const dataTableRef = useRef();
  const searchInputRef = useRef();
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [driverToDelete, setDriverToDelete] = useState(null);
  const [showAddModal, setShowAddModal] = useState(false);
  const [addForm, setAddForm] = useState({
    user: "",
    vehicle_type_id: "",
    vehicle_category_name: "",
    vehicle_manufacture_year: "",
    vehicle_license_plate_number: "",
    vehicle_seating_capacity: "",
    vehicle_luggage_capacity: "",
    driving_license_number: "", // required
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);
  const [editForm, setEditForm] = useState({});
  const [driverToEdit, setDriverToEdit] = useState(null);

  // Fetch all drivers
  const fetchDrivers = useCallback(async () => {
    try {
      setIsLoading(true);
      const token = sessionStorage.getItem("token");
      const response = await axios.get(`${apipath}/manage/drivers/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      // Sort drivers by created_at descending (newest first)
      const sortedDrivers = (response.data || []).sort((a, b) => {
        const dateA = new Date(a.created_at || a.user?.date_joined || 0);
        const dateB = new Date(b.created_at || b.user?.date_joined || 0);
        return dateB - dateA;
      });
      setDrivers(sortedDrivers);
      setIsLoading(false);
    } catch (error) {
      setIsLoading(false);
      iziToast.error({ message: "Error fetching drivers", position: "topCenter" });
    }
  }, [apipath, setIsLoading]);

  // Fetch all riders
  const fetchRiders = useCallback(async () => {
    try {
      const token = sessionStorage.getItem("token");
      const response = await axios.get(`${apipath}/manage/riders/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setRiders(response.data || []);
    } catch (error) {
      iziToast.error({ message: "Error fetching riders", position: "topCenter" });
    }
  }, [apipath]);

  // Fetch all vehicle types
  const fetchVehicleTypes = useCallback(async () => {
    try {
      const token = sessionStorage.getItem("token");
      const response = await axios.get(`${apipath}/manage/vehicle-types/`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setVehicleTypes(response.data || []);
    } catch (error) {
      iziToast.error({ message: "Error fetching vehicle types", position: "topCenter" });
    }
  }, [apipath]);

  useEffect(() => {
    fetchDrivers();
    fetchRiders();
    fetchVehicleTypes();
  }, [fetchDrivers, fetchRiders, fetchVehicleTypes]);

  useEffect(() => {
    if (drivers.length > 0) {
      $(dataTableRef.current).DataTable();
    }
  }, [drivers]);

  useEffect(() => {
    if (drivers.length > 0) {
      const dataTable = $(dataTableRef.current).DataTable();
      $(searchInputRef.current).on("keyup", function () {
        dataTable.search(this.value).draw();
      });
    }
  }, [drivers]);

  // Delete driver
  const handleDeleteDriver = async (id) => {
    try {
      setIsLoading(true);
      const token = sessionStorage.getItem("token");
      await axios.delete(
        `${apipath}/manage/drivers/${id}/`,
        { headers: { Authorization: `Bearer ${token}` } }
      );
      setShowDeleteModal(false);
      setDriverToDelete(null);
      fetchDrivers();
      setIsLoading(false);
      iziToast.success({ message: "Driver deleted successfully", position: "topCenter" });
    } catch (error) {
      setIsLoading(false);
      iziToast.error({ message: "Failed to delete driver", position: "topCenter" });
    }
  };

  // Format date
  const formatDate = (dateString) => {
    const date = new Date(dateString);
    if (isNaN(date.getTime())) return "Invalid date";
    return format(date, "dd/MM/yyyy HH:mm");
  };

  // Handler for form change
  const handleAddFormChange = (e) => {
    const { name, value } = e.target;
    setAddForm(prev => ({ ...prev, [name]: value }));
  };

  // Handler for add submit
  const handleAddSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      const payload = { ...addForm };
      if (!payload.vehicle_luggage_capacity) {
        delete payload.vehicle_luggage_capacity;
      }
      await axios.post(`${apipath}/manage/drivers/`, payload, axiosConfig);
      iziToast.success({ message: "Driver added!", position: "topCenter" });
      setShowAddModal(false);
      setAddForm({
        user: "",
        vehicle_type_id: "",
        vehicle_category_name: "",
        vehicle_manufacture_year: "",
        vehicle_license_plate_number: "",
        vehicle_seating_capacity: "",
        vehicle_luggage_capacity: "",
        driving_license_number: "", // required
      });
      fetchDrivers();
    } catch (error) {
      const apiMsg = error.response?.data?.detail || error.response?.data?.user || error.response?.data?.message || "Failed to add driver.";
      iziToast.error({ message: apiMsg, position: "topCenter" });
      console.error(error);
    }
    setIsSubmitting(false);
  };

  const handleEditClick = (driver) => {
    setDriverToEdit(driver);
    setEditForm({
      vehicle_category_name: driver.vehicle_category_name || "",
      vehicle_manufacture_year: driver.vehicle_manufacture_year || "",
      vehicle_license_plate_number: driver.vehicle_license_plate_number || "",
      vehicle_seating_capacity: driver.vehicle_seating_capacity || "",
      vehicle_luggage_capacity: driver.vehicle_luggage_capacity || "",
      // ...add other editable fields
    });
    setShowEditModal(true);
  };

  const handleEditFormChange = (e) => {
    const { name, value } = e.target;
    setEditForm(prev => ({ ...prev, [name]: value }));
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    if (!driverToEdit) return;
    setIsSubmitting(true);
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      editForm['status'] = editForm['status'] === '1' ? true : false;
      const payload = { ...editForm };
      if (!payload.vehicle_luggage_capacity) {
        delete payload.vehicle_luggage_capacity;
      }
      await axios.put(`${apipath}/manage/drivers/${driverToEdit.id}/`, payload, axiosConfig);
      iziToast.success({ message: "Driver updated!", position: "topCenter" });
      setShowEditModal(false);
      setDriverToEdit(null);
      fetchDrivers();
    } catch (error) {
      iziToast.error({ message: "Failed to update driver.", position: "topCenter" });
      console.error(error);
    }
    setIsSubmitting(false);
  };

  return (
    <>
      <AdminSidebar />
      <div className="home">
        <div className="toggle-sidebar" style={{ display: "none" }}>
          <i className="bi bi-menu"></i>
        </div>
        <div className="dashboard">
          <div className="dashboard-header d-flex justify-content-between align-items-center">
            <h1>Driver Management</h1>
          </div>
          <div className="container-fluid">
            <div className="row foot-tablerow">
              <div className="col-lg-11 maintable-column mx-auto">
                <div className="container mt-4 overflow-auto">
                  <div className="d-flex justify-content-between align-items-center mb-3">
                    <button
                      className="btn btn-primary"
                      onClick={() => setShowAddModal(true)}
                    >
                      Add Driver
                    </button>
                    <div className="d-flex aligndriver.user['id']?.slice(0, 4)}...{driver.user['id']?.slice(-4)-items-center">
                      <label className="me-2">Search:</label>
                      <input
                        type="text"
                        className="form-control"
                        placeholder="Search drivers..."
                        ref={searchInputRef}
                        style={{ width: "200px" }}
                      />
                    </div>
                  </div>
                  <table id="datatable" className="table" ref={dataTableRef}>
                    <thead>
                      <tr className="tr1">
                        <th>#</th>
                        <th>Driver ID</th>
                        <th>Driver Name</th>
                        <th>Mobile</th>
                        <th>Email</th>
                        {/* <th>Roles</th> */}
                        <th>Subscription</th>
                        <th>Created At</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {drivers.length > 0 ? (
                        drivers.map((driver, index) => (
                          <tr key={driver.id || driver._id}>
                            <td >{index + 1}</td>
                            <td style={{ whiteSpace: "nowrap" }}>
                            {driver.user['id']?.slice(0, 4)}...{driver.user['id']?.slice(-4)}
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

                                copyToClipboard(driver.user['id']).then(success => {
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
                            <td>{driver.user?.full_name || "-"}</td>
                            <td>{driver.user?.mobile_number || "-"}</td>
                            <td>{driver.user?.email || "-"}</td>
                            {/* <td>{driver.user?.roles?.join(", ") || "-"}</td> */}
                            <td>{driver.subscription_type || "-"}</td>
                            <td>{formatDate(driver.user?.created_at)}</td>
                            <td>
                              <i
                                className="fa-regular fa-pen-to-square"
                                style={{ cursor: "pointer", marginRight: "10px" }}
                                onClick={() => handleEditClick(driver)}
                                title="Edit"
                              ></i>
                              <i
                                className="fa-solid fa-trash"
                                style={{ cursor: "pointer", color: "red" }}
                                onClick={() => {
                                  setDriverToDelete(driver);
                                  setShowDeleteModal(true);
                                }}
                                title="Delete"
                              ></i>
                            </td>
                          </tr>
                        ))
                      ) : (
                        <tr>
                          <td colSpan="9" className="text-center">No drivers found</td>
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
      {/* Delete Modal */}
      {showDeleteModal && (
        <div className="modal fade show" style={{ display: "block" }} tabIndex="-1" role="dialog">
          <div className="modal-dialog" role="document">
            <div className="modal-content">
              <div className="modal-header">
                <h5 className="modal-title">Confirm Deletion</h5>
                <button
                  type="button"
                  className="close"
                  data-bs-dismiss="modal"
                  aria-label="Close"
                  onClick={() => setShowDeleteModal(false)}
                >
                  <span aria-hidden="true">&times;</span>
                </button>
              </div>
              <div className="modal-body">
                <p>Are you sure you want to delete this driver?</p>
              </div>
              <div className="modal-footer">
                <button
                  type="button"
                  className="btn btn-secondary"
                  data-bs-dismiss="modal"
                  onClick={() => setShowDeleteModal(false)}
                >
                  Cancel
                </button>
                <button
                  type="button"
                  className="btn btn-danger"
                  onClick={() => driverToDelete && handleDeleteDriver(driverToDelete.id ?? driverToDelete._id)}
                >
                  Delete
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
      {/* Add Driver Modal */}
      {showAddModal && (
        <div className="modal fade show" style={{ display: "block", background: "rgba(0,0,0,0.3)" }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <form onSubmit={handleAddSubmit}>
                <div className="modal-header">
                  <h5 className="modal-title">Add Driver</h5>
                  <button type="button" className="close" onClick={() => setShowAddModal(false)}>
                    <span>&times;</span>
                  </button>
                </div>
                <div className="modal-body">
                  <div className="form-group mb-3">
                    <label>User ID</label>
                    <select
                      name="user"
                      className="form-control"
                      value={addForm.user}
                      onChange={handleAddFormChange}
                      required
                    >
                      <option value="">Select Rider</option>
                      {riders.map(rider => (
                        <option key={rider.id} value={rider.id}>
                          {rider.full_name ? `${rider.full_name} (${rider.id.slice(0, 4)}...${rider.id.slice(-4)})` : rider.id}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Type ID</label>
                    <select
                      name="vehicle_type_id"
                      className="form-control"
                      value={addForm.vehicle_type_id}
                      onChange={handleAddFormChange}
                      required
                    >
                      <option value="">Select Vehicle Type</option>
                      {vehicleTypes.map(type => (
                        <option key={type.id} value={type.id}>
                          {type.name ? `${type.name} (${type.id.slice(0, 4)}...${type.id.slice(-4)})` : type.id}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Category Name</label>
                    <input
                      type="text"
                      name="vehicle_category_name"
                      className="form-control"
                      value={addForm.vehicle_category_name}
                      onChange={handleAddFormChange}
                      required
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Manufacture Year</label>
                    <input
                      type="text"
                      name="vehicle_manufacture_year"
                      className="form-control"
                      value={addForm.vehicle_manufacture_year}
                      onChange={handleAddFormChange}
                      required
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle License Plate Number</label>
                    <input
                      type="text"
                      name="vehicle_license_plate_number"
                      className="form-control"
                      value={addForm.vehicle_license_plate_number}
                      onChange={handleAddFormChange}
                      required
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Seating Capacity</label>
                    <input
                      type="number"
                      name="vehicle_seating_capacity"
                      className="form-control"
                      value={addForm.vehicle_seating_capacity}
                      onChange={handleAddFormChange}
                      required
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Driving License Number</label>
                    <input
                      type="text"
                      name="driving_license_number"
                      className="form-control"
                      value={addForm.driving_license_number}
                      onChange={handleAddFormChange}
                      required
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Luggage Capacity</label>
                    <select
                      name="vehicle_luggage_capacity"
                      className="form-control"
                      value={addForm.vehicle_luggage_capacity}
                      onChange={handleAddFormChange}
                    >
                      <option value="">Select Capacity (optional)</option>
                      {LUGGAGE_CAPACITY_CHOICES.map(opt => (
                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                      ))}
                    </select>
                  </div>
                  {/* Add other fields as needed */}
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-secondary" onClick={() => setShowAddModal(false)}>
                    Cancel
                  </button>
                  <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
                    {isSubmitting ? "Saving..." : "Save"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
      {/* Edit Driver Modal */}
      {showEditModal && (
        <div className="modal fade show" style={{ display: "block", background: "rgba(0,0,0,0.3)" }}>
          <div className="modal-dialog modal-dialog-centered">
            <div className="modal-content">
              <form onSubmit={handleEditSubmit}>
                <div className="modal-header">
                  <h5 className="modal-title">Edit Driver</h5>
                  <button type="button" className="close" onClick={() => setShowEditModal(false)}>
                    <span>&times;</span>
                  </button>
                </div>
                <div className="modal-body">
                  {/* Add fields as needed */}
                  <div className="form-group mb-3">
                    <label>Vehicle Category Name</label>
                    <input
                      type="text"
                      name="vehicle_category_name"
                      className="form-control"
                      value={editForm.vehicle_category_name}
                      onChange={handleEditFormChange}
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Manufacture Year</label>
                    <input
                      type="text"
                      name="vehicle_manufacture_year"
                      className="form-control"
                      value={editForm.vehicle_manufacture_year}
                      onChange={handleEditFormChange}
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Status</label>
                    <input
                      type="text"
                      name="status"
                      className="form-control"
                      value={editForm.status}
                      onChange={handleEditFormChange}
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle License Plate Number</label>
                    <input
                      type="text"
                      name="vehicle_license_plate_number"
                      className="form-control"
                      value={editForm.vehicle_license_plate_number}
                      onChange={handleEditFormChange}
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Seating Capacity</label>
                    <input
                      type="number"
                      name="vehicle_seating_capacity"
                      className="form-control"
                      value={editForm.vehicle_seating_capacity}
                      onChange={handleEditFormChange}
                    />
                  </div>
                  <div className="form-group mb-3">
                    <label>Vehicle Luggage Capacity</label>
                    <select
                      name="vehicle_luggage_capacity"
                      className="form-control"
                      value={editForm.vehicle_luggage_capacity}
                      onChange={handleEditFormChange}
                    >
                      <option value="">Select Luggage Capacity</option>
                      {LUGGAGE_CAPACITY_CHOICES.map(choice => (
                        <option key={choice.value} value={choice.value}>
                          {choice.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  {/* Add other editable fields as needed */}
                </div>
                <div className="modal-footer">
                  <button type="button" className="btn btn-secondary" onClick={() => setShowEditModal(false)}>
                    Cancel
                  </button>
                  <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
                    {isSubmitting ? "Saving..." : "Save"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </>
  );
};

export default DriverManagement;
