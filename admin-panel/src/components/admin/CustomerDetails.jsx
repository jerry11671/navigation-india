import React, { useCallback, useEffect, useRef, useState } from 'react'
import AdminSidebar from './AdminSidebar'
import axios from 'axios';
import $ from 'jquery';
// import { Link } from 'react-router-dom';
import { Modal } from "react-bootstrap";
import iziToast from "izitoast";
import { useAuth } from '../../AuthContext';
import { useNavigate } from "react-router-dom";

const CustomerDetails = () => {
  const navigate = useNavigate();

  // Vehicle types data structure
  const VEHICLE_TYPES = {
    "passenger": {
      "car": [
        "EV Car",
        "SUV", 
        "Sedan",
        "Hatchback",
        "Luxury Car"
      ],
      "bike": [
        "EV Bike",
        "Motor Bike"
      ],
      "scooty": [
        "EV Scooty",
        "Standard Scooty"
      ],
      "passenger_auto": [
        "EV Auto",
        "Standard Auto"
      ],
      "van": [
        "EV Van",
        "Mini Van", 
        "Passenger Van"
      ],
      "bus": [
        "EV Bus",
        "Mini Bus",
        "Luxury/Volvo Bus"
      ]
    },
    "logistics": {
      "three_wheeler_cargo": [
        "Cargo Auto"
      ],
      "light_commercial_vehicles": [
        "Mini Truck",
        "Pickup Truck"
      ],
      "medium_heavy_commercial_vehicles": [
        "Heavy Truck",
        "Trailer Truck"
      ],
      "agricultural_rural_transport": [
        "Tractor (with Trailer Attachment)"
      ],
      "construction_vehicles": [
        "Dump Truck",
        "Cement Mixer",
        "Tipper Truck"
      ],
      "cargo_vans": [
        "Small Delivery Van",
        "Large Cargo Van"
      ]
    }
  };

  useEffect(() => {
    const token = sessionStorage.getItem("token");
    if (!token) {
      navigate("/login");
    }
  }, [navigate]);

  const [users, setUsers] = useState([]);
  const dataTableRef = useRef();
  const [isLoading, setIsLoading] = useState(false);
  const [show, setShow] = useState(false);
  const [userToDelete, setUserToDelete] = useState(null);
  const [editModalShow, setEditModalShow] = useState(false);
  const [vehicleToEdit, setVehicleToEdit] = useState(null);
  const [editForm, setEditForm] = useState({
    name: "",
    category: "passenger", // dropdown: passenger or logistics
    base_fare: "",
    rate_per_km: "",
    rate_per_minute: "",
    minimum_fare: "",
    is_active: true,
    description: "",
    icon_url: "",
    supports_shared_ride: false,
    max_passengers: "",
    supported_load_types: [],
    max_weight_kg: "",
    max_volume_cubic_ft: "",
    metadata: {
      type: "",
      sub_type: ""
    }
  });
  const [addModalShow, setAddModalShow] = useState(false);
  const [addForm, setAddForm] = useState({
    name: "",
    category: "passenger",
    base_fare: "",
    rate_per_km: "",
    rate_per_minute: "",
    minimum_fare: "",
    is_active: true,
    description: "",
    icon_url: "",
    supports_shared_ride: false,
    max_passengers: "",
    supported_load_types: [],
    max_weight_kg: "",
    max_volume_cubic_ft: "",
    metadata: {
      type: "",
      sub_type: ""
    }
  });
  const [addImageFile, setAddImageFile] = useState(null);
  const [editImageFile, setEditImageFile] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const { apipath } = useAuth();

  const fetchUsers = useCallback(async () => {
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      const response = await axios.get(`${apipath}/manage/vehicle-types/`, axiosConfig);
      setUsers(response.data);
    } catch (error) {
      if (error.response && error.response.status === 401) {
        navigate("/login");
      }
      console.error('Error fetching vehicle types:', error);
    }
  }, [apipath, navigate]);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  useEffect(() => {
    if (!isLoading && users.length > 0) {
      $(dataTableRef.current).DataTable();
    }
  }, [isLoading, users]);

  const handleShow = (vehicle) => {
    setUserToDelete(vehicle.id);
    setShow(true);
  };

  const handleClose = () => {
    setUserToDelete(null);
    setShow(false);
  };

  const handleDelete = async (id) => {
    try {
      setIsLoading(true);
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      await axios.delete(`${apipath}/manage/vehicle-types/${id}/`, axiosConfig);
      setUsers(prevUsers => prevUsers.filter(vehicle => vehicle.id !== id));
      handleClose();
      iziToast.success({ message: "Vehicle type deleted!", position: "topCenter" });
    } catch (error) {
      if (error.response && error.response.status === 401) {
        navigate("/login");
      }
      console.error('Error deleting vehicle type:', error);
      iziToast.error({ message: "Delete failed.", position: "topCenter" });
    } finally {
      setIsLoading(false);
    }
  };

  const handleEdit = (vehicle) => {
    setVehicleToEdit(vehicle);
    setEditImageFile(null); // Reset image file
    setEditForm({
      name: vehicle.name,
      category: vehicle.category,
      base_fare: vehicle.base_fare,
      rate_per_km: vehicle.rate_per_km,
      rate_per_minute: vehicle.rate_per_minute,
      minimum_fare: vehicle.minimum_fare,
      is_active: vehicle.is_active,
      description: vehicle.description || "",
      icon_url: vehicle.icon_url || "",
      supports_shared_ride: vehicle.supports_shared_ride ?? false,
      max_passengers: vehicle.max_passengers ?? "",
      supported_load_types: Array.isArray(vehicle.supported_load_types) ? vehicle.supported_load_types : [],
      max_weight_kg: vehicle.max_weight_kg ?? "",
      max_volume_cubic_ft: vehicle.max_volume_cubic_ft ?? "",
      metadata: {
        type: vehicle.metadata?.type || "",
        sub_type: vehicle.metadata?.sub_type || ""
      }
    });
    setEditModalShow(true);
  };

  const handleEditSubmit = async (e) => {
    e.preventDefault();
    const payload = { ...editForm };

    if (payload.max_weight_kg === "" || isNaN(payload.max_weight_kg)) delete payload.max_weight_kg;
    else payload.max_weight_kg = parseFloat(payload.max_weight_kg);

    if (payload.max_volume_cubic_ft === "" || isNaN(payload.max_volume_cubic_ft)) delete payload.max_volume_cubic_ft;
    else payload.max_volume_cubic_ft = parseFloat(payload.max_volume_cubic_ft);

    if (payload.max_passengers === "" || isNaN(payload.max_passengers)) delete payload.max_passengers;
    else payload.max_passengers = parseInt(payload.max_passengers, 10);

    if (!payload.description) delete payload.description;
    
    // Remove icon_url from payload since we handle it separately
    delete payload.icon_url;

    // Handle metadata
    if (!payload.metadata.type) delete payload.metadata.type;
    if (!payload.metadata.sub_type) delete payload.metadata.sub_type;
    if (Object.keys(payload.metadata).length === 0) delete payload.metadata;

    try {
      const token = sessionStorage.getItem("token");
      
      // Create FormData to handle both data and image file
      const formData = new FormData();
      
      // Append all form fields except icon_url (handled separately)
      Object.keys(payload).forEach(key => {
        if (key === 'metadata') {
          formData.append('metadata', JSON.stringify(payload[key]));
        } else if (key === 'supported_load_types') {
          formData.append('supported_load_types', JSON.stringify(payload[key]));
        } else {
          formData.append(key, payload[key]);
        }
      });
      
      // Only append image file if user selected a new one
      if (editImageFile) {
        formData.append('icon_url', editImageFile);
      }

      const axiosConfig = {
        headers: { 
          Authorization: `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        },
      };
      
      await axios.put(`${apipath}/manage/vehicle-types/${vehicleToEdit.id}/`, formData, axiosConfig);
      setEditModalShow(false);
      setVehicleToEdit(null);
      setEditImageFile(null);
      await fetchUsers();
      iziToast.success({ message: "Vehicle type updated!", position: "topCenter" });
    } catch (error) {
      if (error.response && error.response.status === 401) {
        navigate("/login");
      }
      console.error('Update error:', error);
      iziToast.error({ message: "Update failed.", position: "topCenter" });
    }
  };

  const handleEditFormChange = (e) => {
    const { name, value, type, checked } = e.target;
    
    if (name.startsWith('metadata.')) {
      const metadataField = name.split('.')[1];
      setEditForm(prev => ({
        ...prev,
        metadata: {
          ...prev.metadata,
          [metadataField]: value
        }
      }));
      
      // Reset sub_type when type changes
      if (metadataField === 'type') {
        setEditForm(prev => ({
          ...prev,
          metadata: {
            ...prev.metadata,
            type: value,
            sub_type: ""
          },
          name: "" // Reset name when type changes
        }));
      }
      
      // Set name automatically when sub_type changes
      if (metadataField === 'sub_type') {
        setEditForm(prev => ({
          ...prev,
          metadata: {
            ...prev.metadata,
            sub_type: value
          },
          name: value // Set name as the selected sub_type
        }));
      }
    } else {
      setEditForm(prev => ({
        ...prev,
        [name]: type === "checkbox" ? checked : value,
      }));
    }
  };

  const handleAddSubmit = async (e) => {
    e.preventDefault();
    const payload = { ...addForm };

    // Ensure name is set from sub_type if available
    if (payload.metadata && payload.metadata.sub_type) {
      payload.name = payload.metadata.sub_type;
    }

    // Remove empty optional fields for logistics
    if (payload.max_weight_kg === "" || isNaN(payload.max_weight_kg)) delete payload.max_weight_kg;
    else payload.max_weight_kg = parseFloat(payload.max_weight_kg);

    if (payload.max_volume_cubic_ft === "" || isNaN(payload.max_volume_cubic_ft)) delete payload.max_volume_cubic_ft;
    else payload.max_volume_cubic_ft = parseFloat(payload.max_volume_cubic_ft);

    if (payload.max_passengers === "" || isNaN(payload.max_passengers)) delete payload.max_passengers;
    else payload.max_passengers = parseInt(payload.max_passengers, 10);

    // Optionally, remove description if blank
    if (!payload.description) delete payload.description;
    
    // Remove icon_url from payload since we handle it separately
    delete payload.icon_url;

    // Handle metadata
    if (!payload.metadata.type) delete payload.metadata.type;
    if (!payload.metadata.sub_type) delete payload.metadata.sub_type;
    if (Object.keys(payload.metadata).length === 0) delete payload.metadata;

    try {
      const token = sessionStorage.getItem("token");
      
      // Create FormData to handle both data and image file
      const formData = new FormData();
      
      // Append all form fields except icon_url (handled separately)
      Object.keys(payload).forEach(key => {
        if (key === 'metadata') {
          formData.append('metadata', JSON.stringify(payload[key]));
        } else if (key === 'supported_load_types') {
          formData.append('supported_load_types', JSON.stringify(payload[key]));
        } else {
          formData.append(key, payload[key]);
        }
      });
      
      // Append image file
      if (addImageFile) {
        formData.append('icon_url', addImageFile);
      }

      const axiosConfig = {
        headers: { 
          Authorization: `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        },
      };
      
      await axios.post(`${apipath}/manage/vehicle-types/`, formData, axiosConfig);
      setAddModalShow(false);
      setAddForm({
        name: "",
        category: "passenger",
        base_fare: "",
        rate_per_km: "",
        rate_per_minute: "",
        minimum_fare: "",
        is_active: true,
        description: "",
        icon_url: "",
        supports_shared_ride: false,
        max_passengers: "",
        supported_load_types: [],
        max_weight_kg: "",
        max_volume_cubic_ft: "",
        metadata: {
          type: "",
          sub_type: ""
        }
      });
      setAddImageFile(null);
      await fetchUsers();
      iziToast.success({ message: "Vehicle type added!", position: "topCenter" });
    } catch (error) {
      if (error.response && error.response.status === 401) {
        navigate("/login");
      }
      console.error('Add error:', error);
      iziToast.error({ message: "Add failed.", position: "topCenter" });
    }
  };

  const handleAddFormChange = (e) => {
    const { name, value, type, checked } = e.target;
    
    if (name.startsWith('metadata.')) {
      const metadataField = name.split('.')[1];
      setAddForm(prev => ({
        ...prev,
        metadata: {
          ...prev.metadata,
          [metadataField]: value
        }
      }));
      
      // Reset sub_type when type changes
      if (metadataField === 'type') {
        setAddForm(prev => ({
          ...prev,
          metadata: {
            ...prev.metadata,
            type: value,
            sub_type: ""
          },
          name: "" // Reset name when type changes
        }));
      }
      
      // Set name automatically when sub_type changes
      if (metadataField === 'sub_type') {
        setAddForm(prev => ({
          ...prev,
          metadata: {
            ...prev.metadata,
            sub_type: value
          },
          name: value // Set name as the selected sub_type
        }));
      }
    } else {
      setAddForm(prev => ({
        ...prev,
        [name]: type === "checkbox" ? checked : value,
      }));
    }
  };

  // Handle image file changes
  const handleAddImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      // Validate file type
      const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp'];
      if (!allowedTypes.includes(file.type)) {
        iziToast.error({ message: "Please select a valid image file (JPEG, PNG, GIF, WebP).", position: "topCenter" });
        return;
      }
      
      // Validate file size (5MB limit)
      const maxSize = 5 * 1024 * 1024; // 5MB in bytes
      if (file.size > maxSize) {
        iziToast.error({ message: "File size must be less than 5MB.", position: "topCenter" });
        return;
      }
      
      setAddImageFile(file);
    }
  };

  const handleEditImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      // Validate file type
      const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp'];
      if (!allowedTypes.includes(file.type)) {
        iziToast.error({ message: "Please select a valid image file (JPEG, PNG, GIF, WebP).", position: "topCenter" });
        return;
      }
      
      // Validate file size (5MB limit)
      const maxSize = 5 * 1024 * 1024; // 5MB in bytes
      if (file.size > maxSize) {
        iziToast.error({ message: "File size must be less than 5MB.", position: "topCenter" });
        return;
      }
      
      setEditImageFile(file);
    }
  };

  // Filtered and sorted users based on search term (newest first)
  const filteredUsers = users
    .filter(vehicle =>
      vehicle.name.toLowerCase().includes(searchTerm.toLowerCase())
    )
    .sort((a, b) => {
      // Sort by created_at descending (newest first)
      const dateA = new Date(a.created_at || 0);
      const dateB = new Date(b.created_at || 0);
      return dateB - dateA;
    });

  return (
    <>
      <AdminSidebar />
      <div className="home">
        <div className="toggle-sidebar" style={{ display: "none" }}>
          <i className="bi bi-menu"></i>
        </div>
        <div className="dashboard">
          <div className="dashboard-header">
            <h1>Vehicle Management</h1>
          </div>

          <div className="container-fluid">
            <div className="d-flex align-items-center mb-3" style={{ gap: "1rem" }}>
              <div className="input-group search-group">
                <div className="input-group-prepend search-prepend">
                  <span className="input-group-text search-text" id="basic-addon1">
                    <i className="bi bi-search"></i>
                  </span>
                </div>
                <input
                  type="text"
                  className="form-control search-control"
                  placeholder="Search by name"
                  aria-label="Username"
                  aria-describedby="basic-addon1"
                  value={searchTerm}
                  onChange={e => setSearchTerm(e.target.value)}
                />
              </div>
              <button className="btn btn-primary" onClick={() => setAddModalShow(true)}>
                Add Vehicle Type
              </button>
            </div>
            <div className="row foot-tablerow">
              <div className="col-lg-11 maintable-column">
                <div className="container mt-4">
                  <table id="datatable" className="table" ref={dataTableRef}>
                    <thead>
                      <tr className="tr1">
                        <th>S.No.</th>
                        <th>ID</th>
                        <th>Name</th>
                        <th>Type</th>
                        <th>Category</th>
                        <th>Base Fare</th>
                        <th>Rate per Km</th>
                        <th>Rate per Minute</th>
                        <th>Minimum Fare</th>
                        <th>Status</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredUsers.map((vehicle, index) => (
                        <tr key={vehicle.id}>
                          <td>{index + 1}</td>
                          <td style={{ whiteSpace: "nowrap" }}>
                            {/* Shorten ID for display */}
                            {vehicle.id.slice(0, 4)}...{vehicle.id.slice(-4)}
                            {/* Copy button */}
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

                                copyToClipboard(vehicle.id).then(success => {
                                  if (success) {
                                    iziToast.success({
                                      title: 'Copied!',
                                      message: 'Vehicle ID copied to clipboard',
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
                          <td>{vehicle.name}</td>
                          <td>{vehicle.metadata['type']}</td>
                          <td>{vehicle.category}</td>
                          <td>{vehicle.base_fare}</td>
                          <td>{vehicle.rate_per_km}</td>
                          <td>{vehicle.rate_per_minute}</td>
                          <td>{vehicle.minimum_fare}</td>
                          <td className={vehicle.is_active ? "success" : "pending"}>
                            {vehicle.is_active ? (
                              <>
                                <i className="fa-solid fa-check"></i> Active
                              </>
                            ) : (
                              <>
                                <i className="fa-solid fa-spinner"></i> Inactive
                              </>
                            )}
                          </td>
                          <td>
                            {/* Edit Button */}
                            <i
                              className="fa-regular fa-pen-to-square"
                              style={{ cursor: "pointer", marginRight: "10px" }}
                              onClick={() => handleEdit(vehicle)}
                              title="Edit"
                            ></i>
                            {/* Delete Button */}
                            <i
                              className="fa-solid fa-trash"
                              style={{ cursor: "pointer" }}
                              onClick={() => handleShow(vehicle)}
                              title="Delete"
                            ></i>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      <Modal show={show} onHide={handleClose} centered>
        <Modal.Header closeButton>
          <Modal.Title>Delete Vehicle Type</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <div className="modal-content1">
            <p>Are you sure you want to delete this vehicle type?</p>
          </div>
        </Modal.Body>
        <Modal.Footer>
          <button className="modal-footer-btn" onClick={handleClose}>
            Cancel
          </button>
          <button className="modal-footer-btn" onClick={() => handleDelete(userToDelete)}>
            Delete
          </button>
        </Modal.Footer>
      </Modal>

      {/* Edit Vehicle Type Modal */}
      <Modal show={editModalShow} onHide={() => setEditModalShow(false)} centered>
        <Modal.Header closeButton>
          <Modal.Title>Edit Vehicle Type</Modal.Title>
        </Modal.Header>
        <form onSubmit={handleEditSubmit}>
          <Modal.Body>
            <div className="form-group">
              <label>Name</label>
              <input name="name" className="form-control" value={editForm.name} onChange={handleEditFormChange} required />
            </div>
            <div className="form-group">
              <label>Category</label>
              <select
                name="category"
                className="form-control"
                value={editForm.category}
                onChange={handleEditFormChange}
              >
                <option value="passenger">Passenger</option>
                <option value="logistics">Logistic</option>
              </select>
            </div>
            
            {/* Metadata Fields */}
            <div className="form-group">
              <label>Type</label>
              <select
                name="metadata.type"
                className="form-control"
                value={editForm.metadata.type}
                onChange={handleEditFormChange}
              >
                <option value="">Select Type</option>
                {VEHICLE_TYPES[editForm.category] && Object.keys(VEHICLE_TYPES[editForm.category]).map(type => (
                  <option key={type} value={type}>
                    {type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label>Sub Type (Name)</label>
              <select
                name="metadata.sub_type"
                className="form-control"
                value={editForm.metadata.sub_type}
                onChange={handleEditFormChange}
                disabled={!editForm.metadata.type}
              >
                <option value="">Select Sub Type</option>
                {editForm.metadata.type && VEHICLE_TYPES[editForm.category]?.[editForm.metadata.type]?.map(subType => (
                  <option key={subType} value={subType}>
                    {subType}
                  </option>
                ))}
              </select>
            </div>
            
            {/* <div className="form-group">
              <label>Image URL</label>
              <input name="icon_url" className="form-control" value={editForm.icon_url} onChange={handleEditFormChange} required />
            </div> */}
            <div className="form-group">
              <label>Base Fare</label>
              <input name="base_fare" type="number" className="form-control" value={editForm.base_fare} onChange={handleEditFormChange} required />
            </div>
            <div className="form-group">
              <label>Rate per Km</label>
              <input name="rate_per_km" type="number" className="form-control" value={editForm.rate_per_km} onChange={handleEditFormChange} required />
            </div>
            <div className="form-group">
              <label>Rate per Minute</label>
              <input name="rate_per_minute" type="number" className="form-control" value={editForm.rate_per_minute} onChange={handleEditFormChange} required />
            </div>
            <div className="form-group">
              <label>Minimum Fare</label>
              <input name="minimum_fare" type="number" className="form-control" value={editForm.minimum_fare} onChange={handleEditFormChange} required />
            </div>
            <div className="form-group">
              <label>
                <input type="checkbox" name="is_active" checked={editForm.is_active} onChange={handleEditFormChange} />
                Active
              </label>
            </div>
            {/* Passenger-specific fields */}
            {editForm.category === "passenger" && (
              <div className="row mb-3">
                <div className="col-6 d-flex align-items-center">
                  <label className="mb-0" style={{ marginRight: "10px" }}>Supports Shared Ride</label>
                  <input
                    type="checkbox"
                    name="supports_shared_ride"
                    checked={editForm.supports_shared_ride}
                    onChange={handleEditFormChange}
                    style={{ marginLeft: "8px" }}
                  />
                </div>
                <div className="col-6">
                  <label>Max Passengers</label>
                  <input
                    type="number"
                    name="max_passengers"
                    className="form-control"
                    value={editForm.max_passengers}
                    onChange={handleEditFormChange}
                  />
                </div>
              </div>
            )}
            {/* Logistics-specific fields */}
            {editForm.category === "logistics" && (
              <>
                <div className="form-group">
                  <label>Supported Load Types (comma separated)</label>
                  <input
                    type="text"
                    name="supported_load_types"
                    className="form-control"
                    value={(editForm.supported_load_types || []).join(",")}
                    onChange={e =>
                      setEditForm(prev => ({
                        ...prev,
                        supported_load_types: e.target.value.split(",").map(s => s.trim()).filter(Boolean),
                      }))
                    }
                  />
                </div>
                <div className="form-group">
                  <label>Max Weight (kg)</label>
                  <input
                    type="number"
                    name="max_weight_kg"
                    className="form-control"
                    value={editForm.max_weight_kg}
                    onChange={handleEditFormChange}
                  />
                </div>
                <div className="form-group">
                  <label>Max Volume (cubic ft)</label>
                  <input
                    type="number"
                    name="max_volume_cubic_ft"
                    className="form-control"
                    value={editForm.max_volume_cubic_ft}
                    onChange={handleEditFormChange}
                  />
                </div>
              </>
            )}
            <div className="form-group mb-3">
              <label>Description</label>
              <input
                name="description"
                className="form-control"
                value={editForm.description}
                onChange={handleEditFormChange}
              />
            </div>
            <div className="form-group mb-3">
              <label>Icon Image</label>
              <input
                type="file"
                className="form-control"
                accept="image/*"
                onChange={handleEditImageChange}
              />
              {editForm.icon_url && !editImageFile && (
                <div className="mt-2">
                  <small className="text-muted">Current image:</small>
                  <br />
                  <img 
                    src={`${apipath}${editForm.icon_url}`} 
                    alt="Current vehicle icon" 
                    style={{ width: "50px", height: "50px", objectFit: "cover", marginTop: "5px" }}
                  />
                </div>
              )}
              {editImageFile && (
                <div className="mt-2">
                  <small className="text-success">New image selected: {editImageFile.name}</small>
                </div>
              )}
            </div>
          </Modal.Body>
          <Modal.Footer>
            <button type="button" className="modal-footer-btn" onClick={() => setEditModalShow(false)}>
              Cancel
            </button>
            <button type="submit" className="modal-footer-btn">
              Save
            </button>
          </Modal.Footer>
        </form>
      </Modal>

      {/* Add Vehicle Type Modal */}
      <Modal show={addModalShow} onHide={() => setAddModalShow(false)} centered>
        <Modal.Header closeButton>
          <Modal.Title>Add Vehicle Type</Modal.Title>
        </Modal.Header>
        <form onSubmit={handleAddSubmit}>
          <Modal.Body>
            <div className="form-group mb-3">
              <label>Category</label>
              <select
                name="category"
                className="form-control"
                value={addForm.category}
                onChange={handleAddFormChange}
              >
                <option value="passenger">Passenger</option>
                <option value="logistics">Logistic</option>
              </select>
            </div>
            
            {/* Metadata Fields */}
            <div className="form-group mb-3">
              <label>Type</label>
              <select
                name="metadata.type"
                className="form-control"
                value={addForm.metadata.type}
                onChange={handleAddFormChange}
              >
                <option value="">Select Type</option>
                {VEHICLE_TYPES[addForm.category] && Object.keys(VEHICLE_TYPES[addForm.category]).map(type => (
                  <option key={type} value={type}>
                    {type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group mb-3">
              <label>Sub Type (Name)</label>
              <select
                name="metadata.sub_type"
                className="form-control"
                value={addForm.metadata.sub_type}
                onChange={handleAddFormChange}
                disabled={!addForm.metadata.type}
              >
                <option value="">Select Sub Type</option>
                {addForm.metadata.type && VEHICLE_TYPES[addForm.category]?.[addForm.metadata.type]?.map(subType => (
                  <option key={subType} value={subType}>
                    {subType}
                  </option>
                ))}
              </select>
            </div>
            
            <div className="form-group mb-3">
              <label>Icon Image</label>
              <input
                type="file"
                className="form-control"
                accept="image/*"
                onChange={handleAddImageChange}
                required
              />
              {addImageFile && (
                <div className="mt-2">
                  <small className="text-success">Image selected: {addImageFile.name}</small>
                </div>
              )}
            </div>
            <div className="form-group mb-3">
              <label>Base Fare</label>
              <input name="base_fare" type="number" className="form-control" value={addForm.base_fare} onChange={handleAddFormChange} required />
            </div>
            <div className="form-group mb-3">
              <label>Rate per Km</label>
              <input name="rate_per_km" type="number" className="form-control" value={addForm.rate_per_km} onChange={handleAddFormChange} required />
            </div>
            <div className="form-group mb-3">
              <label>Rate per Minute</label>
              <input name="rate_per_minute" type="number" className="form-control" value={addForm.rate_per_minute} onChange={handleAddFormChange} required />
            </div>
            <div className="form-group mb-3">
              <label>Minimum Fare</label>
              <input name="minimum_fare" type="number" className="form-control" value={addForm.minimum_fare} onChange={handleAddFormChange} required />
            </div>
            <div className="form-group mb-3">
              <label>
                <input type="checkbox" name="is_active" checked={addForm.is_active} onChange={handleAddFormChange} style={{ marginRight: "8px" }} />
                Active
              </label>
            </div>
            {/* Passenger-specific fields */}
            {addForm.category === "passenger" && (
              <div className="row mb-3">
                <div className="col-6 d-flex align-items-center">
                  <label className="mb-0" style={{ marginRight: "10px" }}>Supports Shared Ride</label>
                  <input
                    type="checkbox"
                    name="supports_shared_ride"
                    checked={addForm.supports_shared_ride}
                    onChange={handleAddFormChange}
                    style={{ marginLeft: "8px" }}
                  />
                </div>
                <div className="col-6">
                  <label>Max Passengers</label>
                  <input
                    type="number"
                    name="max_passengers"
                    className="form-control"
                    value={addForm.max_passengers}
                    onChange={handleAddFormChange}
                  />
                </div>
              </div>
            )}
            {/* Logistics-specific fields */}
            {addForm.category === "logistics" && (
              <>
                <div className="form-group mb-3">
                  <label>Supported Load Types (comma separated)</label>
                  <input
                    type="text"
                    name="supported_load_types"
                    className="form-control"
                    value={(addForm.supported_load_types || []).join(",")}
                    onChange={e =>
                      setAddForm(prev => ({
                        ...prev,
                        supported_load_types: e.target.value.split(",").map(s => s.trim()).filter(Boolean),
                      }))
                    }
                  />
                </div>
                <div className="form-group mb-3">
                  <label>Max Weight (kg)</label>
                  <input
                    type="number"
                    name="max_weight_kg"
                    className="form-control"
                    value={addForm.max_weight_kg}
                    onChange={handleAddFormChange}
                  />
                </div>
                <div className="form-group mb-3">
                  <label>Max Volume (cubic ft)</label>
                  <input
                    type="number"
                    name="max_volume_cubic_ft"
                    className="form-control"
                    value={addForm.max_volume_cubic_ft}
                    onChange={handleAddFormChange}
                  />
                </div>
              </>
            )}
          </Modal.Body>
          <Modal.Footer>
            <button type="button" className="modal-footer-btn" onClick={() => setAddModalShow(false)}>
              Cancel
            </button>
            <button type="submit" className="modal-footer-btn">
              Add
            </button>
          </Modal.Footer>
        </form>
      </Modal>
    </>
  )
}

export default CustomerDetails