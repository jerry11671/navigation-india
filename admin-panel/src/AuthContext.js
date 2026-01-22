import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import axios from "axios";
import { jwtDecode } from "jwt-decode";

import { API_BASE_URL, FILE_BASE_URL, AXIOS_TIMEOUT_MS, TREASURER_BASE_URL } from "./config";

const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [isLoggedIn, setIsLoggedIn] = useState(false);

  const apiBaseUrl = API_BASE_URL;
  const fileBaseUrl = FILE_BASE_URL;
  const treasurerBaseUrl = TREASURER_BASE_URL;

  const apiClient = useMemo(() => {
    return axios.create({
      baseURL: apiBaseUrl,
      timeout: AXIOS_TIMEOUT_MS,
    });
  }, [apiBaseUrl]);

  const apipath = apiBaseUrl;
  const filepath = fileBaseUrl;
  const treasurerpath = treasurerBaseUrl;
  const api = apiClient;

  const login = () => {
    setIsLoggedIn(true);
    // Additional login logic (e.g., setting tokens, etc.)
  };

  const logout = useCallback(() => {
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
    setIsLoggedIn(false);
    window.location.href = "/";
    // Additional logout logic (e.g., clearing tokens, etc.)
  }, []);
  const adminLogout = useCallback(() => {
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
    setIsLoggedIn(false);
    window.location.href = "/";
    // Additional logout logic (e.g., clearing tokens, etc.)
  }, []);

  // TODO: connect this logic (run periodically / on route changes) to enforce session expiration.
  const _checkTokenExpiration = useCallback(() => {
    const token =
      sessionStorage.getItem("token") ||
      localStorage.getItem("token") ||
      sessionStorage.getItem("admintoken") ||
      localStorage.getItem("admintoken");
    if (!token) return;

    try {
      const decodedToken = jwtDecode(token);
      const currentTime = Date.now() / 1000;

      if (decodedToken?.exp && decodedToken.exp < currentTime) {
        logout();
      }
    } catch (e) {
      return;
    }
  }, [logout]);

  useEffect(() => {
    _checkTokenExpiration();
  }, [_checkTokenExpiration]);

  return (
    <AuthContext.Provider
      value={{
        isLoggedIn,
        apiBaseUrl,
        fileBaseUrl,
        treasurerBaseUrl,
        apiClient,
        apipath,
        filepath,
        treasurerpath,
        api,
        login,
        logout,
        adminLogout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
