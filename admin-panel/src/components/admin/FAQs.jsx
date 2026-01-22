import React, { useCallback, useEffect, useRef, useState } from 'react'
import AdminSidebar from './AdminSidebar'
import axios from 'axios';
import $ from 'jquery';
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../AuthContext';

const FAQs = () =>{
    const [fAQs, setFAQs] = useState([]);
    const navigate = useNavigate();
    const { apipath } = useAuth();
    const [, setIsLoading] = useState(false);
    const dataTableRef = useRef();

    const fetchUsers = useCallback(async () => {
      try {
        const response = await axios.get(`${apipath}/homePage/details`);
        // Sort FAQs by createdAt descending (newest first)
        const sortedFAQs = (response.data.homePages || []).sort((a, b) => {
          const dateA = new Date(a.createdAt || a.created_at || 0);
          const dateB = new Date(b.createdAt || b.created_at || 0);
          return dateB - dateA;
        });
        setFAQs(sortedFAQs);
      } catch (error) {
        console.error('Error fetching courses:', error);
      }
    }, [apipath]);

    useEffect(() => {
      fetchUsers();
    }, [fetchUsers]);

    useEffect(() => {
      if (!dataTableRef.current || !$.fn.DataTable || fAQs.length === 0) return;

      if ($.fn.DataTable.isDataTable(dataTableRef.current)) {
        $(dataTableRef.current).DataTable().destroy();
      }

      $(dataTableRef.current).DataTable();
    }, [fAQs]);

    const handleDelete = async (faqsId) => {
      try {
        setIsLoading(true);
        await axios.delete(`${apipath}/homePage/details/${faqsId}`);

        await fetchUsers(); 
        setIsLoading(false);
      } catch (error) {
        console.error('Error deleting course:', error);
        setIsLoading(false);
      }
    };

    const handleUpdate = async (faqsId) => {
        try {
            // Redirect to the user details page with the productId as a parameter
            navigate(`/faqsEdit/${faqsId}`);
        } catch (error) {
            console.log(error);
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
            <h1>FAQs Management</h1>
          </div>

          <div className="container-fluid">
            <div className='filter-flex'>
            <div className="input-group search-group mt-2">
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
              />
              
            </div>

            <div><Link to="/faqsAdd"> <button className="btn btn-primary"> Add FAQs
              </button></Link></div>
            </div>
            <div className="row foot-tablerow">
              <div className="col-lg-11 maintable-column">
                <div className="container mt-4">
                  <table id="datatable" className="table" ref={dataTableRef}>
                    <thead>
                      <tr className="tr1">
                        <th>FAQs Id</th>
                        <th>FAQs Heading</th>
                        <th>FAQs Text</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                    {fAQs.map((faqs, index) => (
                      <tr key={faqs._id}>
                        <td>{index + 1}</td>
                        <td>{faqs.faqsHeading}</td>
                        <td>{faqs.faqsText}</td>
                        <td>
                        <button className="table-btn" onClick={() => handleUpdate(faqs._id)}><i className="fa-regular fa-pen-to-square"></i></button> &nbsp;                          
                        <button className="table-btn" onClick={() => handleDelete(faqs._id)}><i className="fa-solid fa-trash"></i> </button>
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
    </>
  )
}

export default FAQs