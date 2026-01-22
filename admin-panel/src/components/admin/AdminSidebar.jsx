import React, { useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useNavigate } from "react-router-dom";
import { FaCarSide, FaCity, FaUserFriends, FaReceipt, FaSignOutAlt, FaFileSignature, FaCoins, FaPeriscope, FaRobot, FaChartLine } from "react-icons/fa";
import { MdOutlineDriveEta } from "react-icons/md";

const AdminSidebar = () => {
  const [isActive, setIsActive] = useState(false);
  const [activeSubmenu, setActiveSubmenu] = useState(null);
  const navigate = useNavigate();

  const toggleSubmenu = (index) => {
    setActiveSubmenu(activeSubmenu === index ? null : index);
  };

  const toggleSidebar = () => {
    setIsActive(!isActive);
  };

  const location = useLocation();
  
  const adminToken = localStorage.getItem("admintoken");
  const adminname = localStorage.getItem("adminname");
  const adminemail = localStorage.getItem("adminemail");

  // TODO: connect this logic (used to control sidebar state and auth gating)
  void adminToken;
  void activeSubmenu;
  void setActiveSubmenu;
  void toggleSubmenu;

  const adminLogout = () => {
    // Remove all possible auth/session keys
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("admintoken");
    localStorage.removeItem("token");
    localStorage.removeItem("name");
    localStorage.removeItem("userId");
    localStorage.removeItem("email");
    localStorage.removeItem("admintoken");
    localStorage.removeItem("adminname");
    localStorage.removeItem("adminemail");
    localStorage.removeItem("adminId");
    // Optionally clear all session/local storage if you want:
    // sessionStorage.clear();
    // localStorage.clear();

    navigate("/");
    // Force a reload to reset all state/UI
    window.location.reload();
  };

    const isTabActive = (path) => {
      return location.pathname === path ? "active" : "";
    };

    return (
      <>
        <div className={`sidebar ${isActive ? "close" : ""}`} style={{ paddingTop: "20px" }}>
          <Link className="logo-box text-decoration-none" onClick={toggleSidebar}>
            <img
              src={`${process.env.PUBLIC_URL}/images/navigate-logo.svg`}
              alt="Navigate Logo"
              style={{ width: "80px", height: "80px", objectFit: "contain", marginTop: "10px" }}
            />
            <span style={{ 
              display: isActive ? 'none' : 'block', 
              color: '#c0c0c0', 
              fontWeight: 'bold', 
              fontSize: '18px',
              marginTop: '5px',
              fontFamily: 'Times New Roman, serif'
            }}>NAVIGATE</span>
          </Link>

          <ul className="sidebar-list">
            {/* <li className={isTabActive("/adminDashboard")}>
              <div className="title">
                <Link to="/adminDashboard" className="link">
                  <i className="bi bi-ui-checks-grid"></i>
                  <span className="name">Dashboard</span>
                </Link>
              </div>
            </li> */}
            <li className={isTabActive("/command-center")}>
              <div className="title">
                <Link to="/command-center" className="link">
                  <FaRobot style={{ marginRight: "8px" }} />
                  <span className="name">AI Command Center</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/panopticon/system-graph")}>
              <div className="title">
                <Link to="/panopticon/system-graph" className="link">
                  <FaPeriscope style={{ marginRight: "8px" }} />
                  <span className="name">Panopticon System Graph</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/customerDetails")}>
              <div className="title">
                <Link to="/customerDetails" className="link">
                  <FaCarSide style={{ marginRight: "8px" }} />
                  <span className="name">Vehicle Management</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/productsDetails")}>
              <div className="title">
                <Link to="/productsDetails" className="link">
                  <FaCity style={{ marginRight: "8px" }} />
                  <span className="name">City Tier Management</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/ordermanagement")}>
              <div className="title">
                <Link to="/ordermanagement" className="link">
                  <MdOutlineDriveEta style={{ marginRight: "8px" }} />
                  <span className="name">Driver Management</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/billingdetails")}>
              <div className="title">
                <Link to="/billingdetails" className="link">
                  <FaUserFriends style={{ marginRight: "8px" }} />
                  <span className="name">Rider Management</span>
                </Link>
              </div>
            </li>
             
            <li className={isTabActive("/DocumentMng")}>
              <div className="title">
                <Link to="/DocumentMng" className="link">
                  <FaFileSignature style={{ marginRight: "8px" }} />
                  <span className="name">Doc's Management</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/fare-management")}>
              <div className="title">
                <Link to="/fare-management" className="link">
                  <FaCoins style={{ marginRight: "8px" }} />
                  <span className="name">Fare Management</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/RidesManagement")}>
              <div className="title">
                <Link to="/RidesManagement" className="link">
                  <FaPeriscope style={{ marginRight: "8px" }} />
                  <span className="name">Rides Management</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/live-negotiations")}>
              <div className="title">
                <Link to="/live-negotiations" className="link">
                  <FaReceipt style={{ marginRight: "8px" }} />
                  <span className="name">Live Negotiations</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/admin/diagnostics")}>
              <div className="title">
                <Link to="/admin/diagnostics" className="link">
                  <FaPeriscope style={{ marginRight: "8px" }} />
                  <span className="name">Diagnostics / Review</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/city-simulation")}>
              <div className="title">
                <Link to="/city-simulation" className="link">
                  <FaChartLine style={{ marginRight: "8px" }} />
                  <span className="name">City Simulation</span>
                </Link>
              </div>
            </li>
            
            {/* <li className={isTabActive("/shippingdetails")}>
              <div className="title">
                <Link to="/shippingdetails" className="link">
                  <i className="bi bi-cart4"></i>
                  <span className="name">Shipping Management</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/careerDetails")}>
              <div className="title">
                <Link to="/careerDetails" className="link">
                  <i className="bi bi-briefcase"></i>
                  <span className="name">Career Management</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/contactUsDetails")}>
              <div className="title">
                <Link to="/contactUsDetails" className="link">
                  <i className="bi bi-person-lines-fill"></i>
                  <span className="name">Contact Management</span>
                </Link>
              </div>
            </li>

            <li className={isTabActive("/enquireDetails")}>
              <div className="title">
                <Link to="/enquireDetails" className="link">
                  <i className="bi bi-info-square"></i>
                  <span className="name">Enquiry Management</span>
                </Link>
              </div>
            </li>
            <li className={isTabActive("/teamEdit")}>
              <div className="title">
                <Link to="/teamEdit" className="link">
                  <i class="bi bi-people-fill"></i>{" "}
                  <span className="name">Team Management</span>
                </Link>
              </div>
            </li> */}
            {/*
            <hr />
            <center>
              <h5>CMS Section</h5>
            </center>
            <hr />

            <li
              className={`dropdown ${activeSubmenu === "page" ? "active" : ""}`}
              onClick={() => {
                toggleSubmenu("page");
              }}
            >
              <div className="title">
                <Link className="link">
                  <i className="bi bi-file-earmark"></i>
                  <span className="name">Page Management</span>
                </Link>
                <i className="bi bi-chevron-down"></i>
              </div>
              <div className="submenu text-center">
                <Link className="link submenu-title">Page Management</Link>
                <Link to="/homecmsAdd" className="link">
                  Home Page
                </Link>
                <Link to="/aboutcmsUpdate" className="link">
                  About Page
                </Link>
                <Link to="/aboutcmsadd" className="link">
                  About More
                </Link>
                <Link to="/manufactureadd" className="link">
                  Manufacturing Page
                </Link>
                <Link to="/manufacturingcmsadd" className="link">
                  Manufacturing More
                </Link>
                <Link to="/policycmseditor" className="link">
                  Policy Pages
                </Link>
                <Link to="/footeredit" className="link">
                  Footer
                </Link>
              </div>
            </li>
            <li className={isTabActive("/faq")}>
              <div className="title">
                <Link to="/faq" className="link">
                  <i className="bi bi-gear-fill"></i>
                  <span className="name">FAQs Management</span>
                </Link>
              </div>
            </li>
            */}
           

            <hr />
            <li>
              <div className="title">
                <Link onClick={adminLogout} className="link">
                  <FaSignOutAlt style={{ marginRight: "8px" }} />
                  <span className="name">Logout</span>
                </Link>
              </div>
            </li>
            <li className="side-profile d-flex">
              <div className="profile-img">
                <img src="assets/profile.png" alt="" />
              </div>
              <div className="side-name">
                <h3>{adminname}</h3>
                <h5>{adminemail}</h5>
              </div>
            </li>
          </ul>
        </div>
      </>
    );
  };

  export default AdminSidebar;
