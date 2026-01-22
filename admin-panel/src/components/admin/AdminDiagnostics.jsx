import React, { useEffect, useMemo, useRef, useState } from "react";
import axios from "axios";

import AdminSidebar from "./AdminSidebar";
import { useAuth } from "../../AuthContext";

const presentOrMissing = (value) => {
  const v = String(value || "").trim();
  return v ? v : "MISSING";
};

const tokenPresence = (value) => {
  const v = String(value || "").trim();
  return v ? "PRESENT" : "MISSING";
};

const statusBadgeClass = (state) => {
  if (state === "OK") return "bg-success";
  if (state === "CHECKING") return "bg-warning";
  if (state === "MISSING") return "bg-secondary";
  if (state === "ERROR") return "bg-danger";
  return "bg-secondary";
};

const AdminDiagnostics = () => {
  const { apiBaseUrl, treasurerBaseUrl, fileBaseUrl } = useAuth();

  const [apiCheck, setApiCheck] = useState({
    state: "IDLE",
    url: "",
    detail: "",
  });

  const [treasurerCheck, setTreasurerCheck] = useState({
    state: "IDLE",
    url: "",
    detail: "",
  });

  const [wsCheck, setWsCheck] = useState({
    state: "IDLE",
    url: "",
    detail: "",
  });

  const wsRef = useRef(null);

  const envSnapshot = useMemo(() => {
    return {
      NODE_ENV: presentOrMissing(process.env.NODE_ENV),
      REACT_APP_ALLOW_DEV_AUTH_BYPASS: presentOrMissing(process.env.REACT_APP_ALLOW_DEV_AUTH_BYPASS),
      REACT_APP_API_BASE_URL: presentOrMissing(process.env.REACT_APP_API_BASE_URL),
      REACT_APP_TREASURER_BASE_URL: presentOrMissing(process.env.REACT_APP_TREASURER_BASE_URL),
      REACT_APP_FILE_BASE_URL: presentOrMissing(process.env.REACT_APP_FILE_BASE_URL),
      REACT_APP_NEXUS_WS_URL: presentOrMissing(process.env.REACT_APP_NEXUS_WS_URL),
      REACT_APP_NEGOTIATION_WS_URL: presentOrMissing(process.env.REACT_APP_NEGOTIATION_WS_URL),
      REACT_APP_MAPBOX_BASE_URL: presentOrMissing(process.env.REACT_APP_MAPBOX_BASE_URL),
      REACT_APP_MAPBOX_STYLE: presentOrMissing(process.env.REACT_APP_MAPBOX_STYLE),
      REACT_APP_MAPBOX_TOKEN: tokenPresence(process.env.REACT_APP_MAPBOX_TOKEN),
      effective: {
        apiBaseUrl: presentOrMissing(apiBaseUrl),
        treasurerBaseUrl: presentOrMissing(treasurerBaseUrl),
        fileBaseUrl: presentOrMissing(fileBaseUrl),
        frontendOrigin: typeof window !== "undefined" ? window.location.origin : "MISSING",
      },
    };
  }, [apiBaseUrl, fileBaseUrl, treasurerBaseUrl]);

  useEffect(() => {
    const url = String(apiBaseUrl || "").trim();
    if (!url) {
      setApiCheck({ state: "MISSING", url: "", detail: "API base URL is missing" });
      return;
    }

    let cancelled = false;

    const check = async () => {
      setApiCheck({ state: "CHECKING", url, detail: "" });
      try {
        const res = await axios.get(url, {
          timeout: 7000,
          validateStatus: () => true,
        });
        if (cancelled) return;
        setApiCheck({ state: "OK", url, detail: `HTTP ${res.status}` });
      } catch (e) {
        if (cancelled) return;
        setApiCheck({ state: "ERROR", url, detail: e?.message || "Request failed" });
      }
    };

    check();

    return () => {
      cancelled = true;
    };
  }, [apiBaseUrl]);

  useEffect(() => {
    const url = String(treasurerBaseUrl || "").trim();
    if (!url) {
      setTreasurerCheck({ state: "MISSING", url: "", detail: "Treasurer base URL is missing" });
      return;
    }

    let cancelled = false;

    const check = async () => {
      setTreasurerCheck({ state: "CHECKING", url, detail: "" });
      try {
        const res = await axios.get(url, {
          timeout: 7000,
          validateStatus: () => true,
        });
        if (cancelled) return;
        setTreasurerCheck({ state: "OK", url, detail: `HTTP ${res.status}` });
      } catch (e) {
        if (cancelled) return;
        setTreasurerCheck({ state: "ERROR", url, detail: e?.message || "Request failed" });
      }
    };

    check();

    return () => {
      cancelled = true;
    };
  }, [treasurerBaseUrl]);

  useEffect(() => {
    const url = String(process.env.REACT_APP_NEXUS_WS_URL || "").trim();
    if (!url) {
      setWsCheck({ state: "MISSING", url: "", detail: "REACT_APP_NEXUS_WS_URL is undefined" });
      return;
    }

    setWsCheck({ state: "CHECKING", url, detail: "CONNECTING..." });

    try {
      const ws = new WebSocket(url);
      wsRef.current = ws;

      ws.onopen = () => setWsCheck({ state: "OK", url, detail: "OPEN" });
      ws.onclose = () => setWsCheck({ state: "ERROR", url, detail: "CLOSED" });
      ws.onerror = () => setWsCheck({ state: "ERROR", url, detail: "ERROR" });

      return () => {
        try {
          ws.close();
        } catch (e) {
          // ignore
        }
        wsRef.current = null;
      };
    } catch (e) {
      setWsCheck({ state: "ERROR", url, detail: e?.message || "WebSocket failed" });
    }
  }, []);

  return (
    <>
      <AdminSidebar />
      <div className="home">
        <div className="dashboard">
          <div className="dashboard-header">
            <h1>Diagnostics / Review</h1>
          </div>

          <div className="container-fluid mt-3">
            <div className="row">
              <div className="col-lg-12">
                <div className="card mb-3">
                  <div className="card-header">Environment</div>
                  <div className="card-body">
                    <pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>
                      {JSON.stringify(envSnapshot, null, 2)}
                    </pre>
                  </div>
                </div>
              </div>

              <div className="col-lg-6">
                <div className="card mb-3">
                  <div className="card-header">HTTP Connectivity</div>
                  <div className="card-body">
                    <div className="mb-3">
                      <div className="d-flex align-items-center" style={{ gap: 8 }}>
                        <span className={`badge ${statusBadgeClass(apiCheck.state)}`}>{apiCheck.state}</span>
                        <strong>API</strong>
                      </div>
                      <div style={{ fontSize: 12, opacity: 0.8 }}>{apiCheck.url}</div>
                      <div>{apiCheck.detail}</div>
                    </div>

                    <div>
                      <div className="d-flex align-items-center" style={{ gap: 8 }}>
                        <span className={`badge ${statusBadgeClass(treasurerCheck.state)}`}>{treasurerCheck.state}</span>
                        <strong>Treasurer</strong>
                      </div>
                      <div style={{ fontSize: 12, opacity: 0.8 }}>{treasurerCheck.url}</div>
                      <div>{treasurerCheck.detail}</div>
                    </div>
                  </div>
                </div>
              </div>

              <div className="col-lg-6">
                <div className="card mb-3">
                  <div className="card-header">WebSocket Connectivity</div>
                  <div className="card-body">
                    <div className="d-flex align-items-center" style={{ gap: 8 }}>
                      <span className={`badge ${statusBadgeClass(wsCheck.state)}`}>{wsCheck.state}</span>
                      <strong>Nexus</strong>
                    </div>
                    <div style={{ fontSize: 12, opacity: 0.8 }}>{wsCheck.url}</div>
                    <div>{wsCheck.detail}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
};

export default AdminDiagnostics;
