import React, { useCallback, useEffect, useState } from "react";

import AdminSidebar from './AdminSidebar';
import axios from "axios";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../../AuthContext";
import iziToast from 'izitoast';

const ProductsDetails = () => {
  const navigate = useNavigate();
  const { apipath } = useAuth();
  const [cityTiers, setCityTiers] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [showAddModal, setShowAddModal] = useState(false);
  const [addForm, setAddForm] = useState({ city_name: "", tier: "" });
  const [isSubmitting, setIsSubmitting] = useState(false);

  // For CSV upload modal
  const [showCSVModal, setShowCSVModal] = useState(false);
  const [csvFile, setCsvFile] = useState(null);
  const [isUploading, setIsUploading] = useState(false);
  const [csvPreview, setCsvPreview] = useState([]);

  // For delete modal
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [cityToDelete, setCityToDelete] = useState(null);

  // Fetch city tier data
  const fetchData = useCallback(async () => {
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      const response = await axios.get(`${apipath}/manage/city-tiers/`, axiosConfig);
      setCityTiers(response.data || []);
    } catch (error) {
      console.error('Error fetching city tiers:', error);
      if (error.response && error.response.status === 401) {
        navigate("/login");
      }
    }
  }, [apipath, navigate]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Filtered city tiers for search
  const filteredCityTiers = cityTiers.filter(city =>
    city.city_name.toLowerCase().includes(searchTerm.toLowerCase())
  );

  // Handle add form change
  const handleAddFormChange = (e) => {
    const { name, value } = e.target;
    setAddForm(prev => ({ ...prev, [name]: value }));
  };

  // Handle CSV file selection and preview
  const handleCSVFileChange = (e) => {
    const file = e.target.files[0];
    if (file && file.type === "text/csv") {
      setCsvFile(file);
      
      // Read and preview CSV content
      const reader = new FileReader();
      reader.onload = (event) => {
        const text = event.target.result;
        const lines = text.split('\n').filter(line => line.trim());
        const preview = lines.slice(0, 6).map((line, index) => {
          const [city_name, tier] = line.split(',').map(item => item.trim());
          return { index: index + 1, city_name, tier };
        });
        setCsvPreview(preview);
      };
      reader.readAsText(file);
    } else {
      iziToast.error({ message: "Please select a valid CSV file.", position: "topCenter" });
      setCsvFile(null);
      setCsvPreview([]);
    }
  };

  // Handle CSV upload
  const handleCSVUpload = async () => {
    if (!csvFile) {
      iziToast.error({ message: "Please select a CSV file first.", position: "topCenter" });
      return;
    }

    setIsUploading(true);
    try {
      const reader = new FileReader();
      reader.onload = async (event) => {
        const text = event.target.result;
        const lines = text.split('\n').filter(line => line.trim());
        
        if (lines.length === 0) {
          iziToast.error({ message: "CSV file is empty.", position: "topCenter" });
          setIsUploading(false);
          return;
        }

        const token = sessionStorage.getItem("token");
        const axiosConfig = {
          headers: { Authorization: `Bearer ${token}` },
        };

        let successCount = 0;
        let errorCount = 0;
        const errors = [];

        // Process each line in the CSV
        for (let i = 0; i < lines.length; i++) {
          const line = lines[i].trim();
          if (!line) continue;

          const [city_name, tier] = line.split(',').map(item => item.trim());
          
          if (!city_name || !tier) {
            errorCount++;
            errors.push(`Line ${i + 1}: Invalid format - missing city name or tier`);
            continue;
          }

          if (!['Tier1', 'Tier2', 'Tier3'].includes(tier)) {
            errorCount++;
            errors.push(`Line ${i + 1}: Invalid tier "${tier}" for city "${city_name}"`);
            continue;
          }

          try {
            // Use the existing single add API endpoint
            await axios.post(`${apipath}/manage/city-tiers/`, { city_name, tier }, axiosConfig);
            successCount++;
          } catch (error) {
            errorCount++;
            const errorMessage = error.response?.data?.message || error.message;
            errors.push(`Line ${i + 1}: Failed to add "${city_name}" - ${errorMessage}`);
          }
        }

        // Show results
        if (successCount > 0 && errorCount === 0) {
          iziToast.success({ 
            message: `Successfully uploaded ${successCount} city tiers!`, 
            position: "topCenter",
            timeout: 5000
          });
        } else if (successCount > 0 && errorCount > 0) {
          iziToast.warning({ 
            message: `Uploaded ${successCount} city tiers successfully. ${errorCount} failed.`, 
            position: "topCenter",
            timeout: 7000
          });
          
          // Show first few errors
          if (errors.length > 0) {
            const errorSample = errors.slice(0, 3).join('\n');
            console.error('CSV Upload Errors:', errors);
            setTimeout(() => {
              iziToast.error({ 
                message: `Sample errors:\n${errorSample}${errors.length > 3 ? '\n...and more' : ''}`, 
                position: "topCenter",
                timeout: 10000
              });
            }, 1000);
          }
        } else {
          iziToast.error({ 
            message: `Failed to upload any city tiers. ${errorCount} errors occurred.`, 
            position: "topCenter",
            timeout: 7000
          });
          
          if (errors.length > 0) {
            const errorSample = errors.slice(0, 3).join('\n');
            console.error('CSV Upload Errors:', errors);
            setTimeout(() => {
              iziToast.error({ 
                message: `Sample errors:\n${errorSample}${errors.length > 3 ? '\n...and more' : ''}`, 
                position: "topCenter",
                timeout: 10000
              });
            }, 1000);
          }
        }

        // Close modal and refresh data if any success
        if (successCount > 0) {
          setShowCSVModal(false);
          setCsvFile(null);
          setCsvPreview([]);
          fetchData();
        }
      };

      reader.readAsText(csvFile);
    } catch (error) {
      console.error('CSV upload error:', error);
      iziToast.error({ message: "Failed to process CSV file.", position: "topCenter" });
    } finally {
      setIsUploading(false);
    }
  };

  // Download CSV template
  const downloadCSVTemplate = () => {
    const csvContent = "Mumbai,Tier1\nDelhi,Tier1\nBangalore,Tier1\nPune,Tier2\nAhmedabad,Tier2\nJaipur,Tier3";
    const blob = new Blob([csvContent], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'city_tier_template.csv';
    a.click();
    window.URL.revokeObjectURL(url);
  };
  const handleAddSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
      };
      await axios.post(`${apipath}/manage/city-tiers/`, addForm, axiosConfig);
      iziToast.success({ message: "City tier added/updated!", position: "topCenter" });
      setShowAddModal(false);
      setAddForm({ city_name: "", tier: "" });
      fetchData();
    } catch (error) {
      iziToast.error({ message: "Failed to add city tier.", position: "topCenter" });
      console.error(error);
    }
    setIsSubmitting(false);
  };

  // Handle delete city tier
  const handleDelete = async () => {
    if (!cityToDelete) return;
    try {
      const token = sessionStorage.getItem("token");
      const axiosConfig = {
        headers: { Authorization: `Bearer ${token}` },
        data: { city_name: cityToDelete.city_name }, // axios needs 'data' for DELETE body
      };
      await axios.delete(`${apipath}/manage/city-tiers/`, axiosConfig);
      iziToast.success({ message: "City tier deleted!", position: "topCenter" });
      setShowDeleteModal(false);
      setCityToDelete(null);
      fetchData();
    } catch (error) {
      iziToast.error({ message: "Failed to delete city tier.", position: "topCenter" });
      console.error(error);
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
            <h1>City Tier Management</h1>
          </div>
          <div className="container-fluid">
            <div className='filter-flex'>
              <div className="input-group search-group">
                <div className="input-group-prepend search-prepend">
                  <span className="input-group-text search-text" id="basic-addon1">
                    <i className="bi bi-search"></i>
                  </span>
                </div>
                <input
                  type="text"
                  className="form-control search-control"
                  placeholder="Search by city"
                  aria-label="City"
                  aria-describedby="basic-addon1"
                  value={searchTerm}
                  onChange={e => setSearchTerm(e.target.value)}
                />
              </div>
              <div>
                <button className="btn btn-primary me-2" onClick={() => setShowAddModal(true)}>
                  Add City Tier
                </button>
                <button className="btn btn-success" onClick={() => setShowCSVModal(true)}>
                  <i className="bi bi-upload me-1"></i>
                  Upload CSV
                </button>
              </div>
            </div>
            {/* Add City Tier Modal */}
            {showAddModal && (
              <div className="modal fade show" style={{ display: "block", background: "rgba(0,0,0,0.3)" }}>
                <div className="modal-dialog modal-dialog-centered">
                  <div className="modal-content">
                    <form onSubmit={handleAddSubmit}>
                      <div className="modal-header">
                        <h5 className="modal-title">Add City Tier</h5>
                        <button type="button" className="close" onClick={() => setShowAddModal(false)}>
                          <span>&times;</span>
                        </button>
                      </div>
                      <div className="modal-body">
                        <div className="form-group mb-3">
                          <label>City Name</label>
                          <input
                            type="text"
                            name="city_name"
                            className="form-control"
                            value={addForm.city_name}
                            onChange={handleAddFormChange}
                            required
                          />
                        </div>
                        <div className="form-group mb-3">
                          <label>Tier</label>
                          <select
                            name="tier"
                            className="form-control"
                            value={addForm.tier}
                            onChange={handleAddFormChange}
                            required
                          >
                            <option value="">Select Tier</option>
                            <option value="Tier1">Tier1</option>
                            <option value="Tier2">Tier2</option>
                            <option value="Tier3">Tier3</option>
                          </select>
                        </div>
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
            {/* CSV Upload Modal */}
            {showCSVModal && (
              <div className="modal fade show" style={{ display: "block", background: "rgba(0,0,0,0.3)" }}>
                <div className="modal-dialog modal-lg modal-dialog-centered">
                  <div className="modal-content">
                    <div className="modal-header">
                      <h5 className="modal-title">Upload City Tiers via CSV</h5>
                      <button type="button" className="close" onClick={() => setShowCSVModal(false)}>
                        <span>&times;</span>
                      </button>
                    </div>
                    <div className="modal-body">
                      <div className="alert alert-info">
                        <h6><i className="bi bi-info-circle me-2"></i>CSV Format Requirements:</h6>
                        <ul className="mb-2">
                          <li>CSV file should have two columns: <strong>city_name</strong> and <strong>tier</strong></li>
                          <li>Tier values should be: Tier1, Tier2, or Tier3</li>
                          <li>No header row required</li>
                        </ul>
                        <button type="button" className="btn btn-sm btn-outline-primary" onClick={downloadCSVTemplate}>
                          <i className="bi bi-download me-1"></i>
                          Download Template
                        </button>
                      </div>

      
                      
                      <div className="form-group mb-3">
                        <label>Select CSV File</label>
                        <input
                          type="file"
                          className="form-control"
                          accept=".csv"
                          onChange={handleCSVFileChange}
                        />
                      </div>

                      {csvPreview.length > 0 && (
                        <div className="mt-3">
                          <h6>Preview (First 5 rows):</h6>
                          <div className="table-responsive">
                            <table className="table table-sm table-bordered">
                              <thead>
                                <tr>
                                  <th>#</th>
                                  <th>City Name</th>
                                  <th>Tier</th>
                                </tr>
                              </thead>
                              <tbody>
                                {csvPreview.map((row, index) => (
                                  <tr key={index}>
                                    <td>{row.index}</td>
                                    <td>{row.city_name}</td>
                                    <td>
                                      <span className={`badge ${
                                        row.tier === 'Tier1' ? 'bg-success' :
                                        row.tier === 'Tier2' ? 'bg-warning' :
                                        row.tier === 'Tier3' ? 'bg-info' : 'bg-danger'
                                      }`}>
                                        {row.tier}
                                      </span>
                                    </td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </div>
                      )}
                    </div>
                    <div className="modal-footer">
                      <button type="button" className="btn btn-secondary" onClick={() => setShowCSVModal(false)}>
                        Cancel
                      </button>
                      <button 
                        type="button" 
                        className="btn btn-success" 
                        onClick={handleCSVUpload}
                        disabled={!csvFile || isUploading}
                      >
                        {isUploading ? (
                          <>
                            <span className="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
                            Uploading...
                          </>
                        ) : (
                          <>
                            <i className="bi bi-upload me-1"></i>
                            Upload CSV
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            )}
            {/* Delete City Tier Modal */}
            {showDeleteModal && (
              <div className="modal fade show" style={{ display: "block", background: "rgba(0,0,0,0.3)" }}>
                <div className="modal-dialog modal-dialog-centered">
                  <div className="modal-content">
                    <div className="modal-header">
                      <h5 className="modal-title">Delete City Tier</h5>
                      <button type="button" className="close" onClick={() => setShowDeleteModal(false)}>
                        <span>&times;</span>
                      </button>
                    </div>
                    <div className="modal-body">
                      <p>Are you sure you want to delete <b>{cityToDelete?.city_name}</b>?</p>
                    </div>
                    <div className="modal-footer">
                      <button type="button" className="btn btn-secondary" onClick={() => setShowDeleteModal(false)}>
                        Cancel
                      </button>
                      <button type="button" className="btn btn-danger" onClick={handleDelete}>
                        Delete
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            )}
            <div className="row foot-tablerow">
              <div className="col-lg-11 maintable-column">
                <div className="container mt-4">
                  <table id="datatable" className="table">
                    <thead>
                      <tr className="tr1">
                        <th>#</th>
                        <th>City Name</th>
                        <th>Tier</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {filteredCityTiers.map((city, index) => (
                        <tr key={city.city_name}>
                          <td>{index + 1}</td>
                          <td>{city.city_name}</td>
                          <td>{city.tier}</td>
                          <td>
                            <button
                              className="btn btn-danger btn-sm"
                              onClick={() => {
                                setCityToDelete(city);
                                setShowDeleteModal(true);
                              }}
                            >
                              Delete
                            </button>
                          </td>
                        </tr>
                      ))}
                      {filteredCityTiers.length === 0 && (
                        <tr>
                          <td colSpan={4} className="text-center">No city tiers found.</td>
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
    </>
  );
};

export default ProductsDetails;