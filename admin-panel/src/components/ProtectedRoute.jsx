import { Navigate } from 'react-router-dom';

const ProtectedRoute = ({ children }) => {
  // Allow dev bypass only in development
  const allowDevBypass = String(process.env.REACT_APP_ALLOW_DEV_AUTH_BYPASS || "").toLowerCase() === "true";
  if (allowDevBypass) {
    return children;
  }
  
  // Check both storages to handle legacy login logic
  const token =
    sessionStorage.getItem('token') ||
    localStorage.getItem('token') ||
    sessionStorage.getItem('admintoken') ||
    localStorage.getItem('admintoken');
  
  if (!token) {
    return <Navigate to="/admin/login" replace />;
  }
  
  return children;
};

export default ProtectedRoute;
