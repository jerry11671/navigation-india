import React, { useEffect, useMemo, useRef, useState } from "react";
import { FixedSizeList as List } from "react-window";

import AdminSidebar from "../admin/AdminSidebar";
import { useAuth } from "../../AuthContext";

const maskPhone = (value) => {
  const raw = String(value || "");
  const digits = raw.replace(/\D/g, "");
  if (!digits) return "";
  const keep = Math.min(4, digits.length);
  const masked = `${"*".repeat(Math.max(0, digits.length - keep))}${digits.slice(-keep)}`;
  return masked;
};

const normalizeStatus = (raw) => {
  const s = String(raw || "").toUpperCase();
  if (!s) return { label: "Unknown", color: "secondary" };

  if (s.includes("TIMEOUT") || s.includes("FAIL") || s.includes("REJECT")) {
    return { label: s, color: "danger" };
  }

  if (s.includes("CLOSED") || s.includes("ACCEPT") || s.includes("FINAL_OFFER")) {
    return { label: s, color: "success" };
  }

  if (s.includes("BARGAIN") || s.includes("COUNTER") || s.includes("OPEN")) {
    return { label: s, color: "warning" };
  }

  return { label: s, color: "secondary" };
};

const buildWsUrl = (apiBaseUrl) => {
  const fromEnv = (process.env.REACT_APP_NEGOTIATION_WS_URL || "").trim();
  if (fromEnv) return fromEnv;

  try {
    const u = new URL(apiBaseUrl);
    const wsProto = u.protocol === "https:" ? "wss:" : "ws:";
    return `${wsProto}//${u.host}/ws/negotiations`;
  } catch (e) {
    const isHttps = window.location.protocol === "https:";
    return `${isHttps ? "wss" : "ws"}://${window.location.host}/ws/negotiations`;
  }
};

const mapPreviewUrl = ({ lat, lon }) => {
  const baseUrl = (process.env.REACT_APP_MAPBOX_BASE_URL || "").trim();
  const token = (process.env.REACT_APP_MAPBOX_TOKEN || "").trim();
  if (!baseUrl || !token) return "";

  const safeLat = Number(lat);
  const safeLon = Number(lon);
  if (!Number.isFinite(safeLat) || !Number.isFinite(safeLon)) return "";

  const zoom = 14;
  const width = 240;
  const height = 140;

  return `${baseUrl.replace(/\/$/, "")}/styles/v1/mapbox/streets-v12/static/pin-s+ff0000(${safeLon},${safeLat})/${safeLon},${safeLat},${zoom}/${width}x${height}?access_token=${token}`;
};

const sanitizeNegotiationEvent = (evt) => {
  const e = evt || {};

  const stops = Array.isArray(e.stops) ? e.stops : [];
  const stop1 = stops[0] || e.stop1 || e.pickup || null;

  const stop1Lat = stop1 && stop1.lat != null ? Number(stop1.lat) : null;
  const stop1Lon = stop1 && stop1.lon != null ? Number(stop1.lon) : null;

  return {
    ride_uuid: String(e.ride_uuid || e.rideId || e.trace_id || "").trim(),
    status: String(e.status || e.state || e.reasoning || "").trim(),
    negotiation_round: Number(e.negotiation_round || e.round || 1),

    customer_bid: e.customer_bid != null ? Number(e.customer_bid) : null,
    counter_offer: e.counter_offer != null ? Number(e.counter_offer) : null,
    effective_floor: e.effective_floor != null ? Number(e.effective_floor) : null,

    driver_floor: e.driver_floor != null ? Number(e.driver_floor) : null,
    driver_ceiling: e.driver_ceiling != null ? Number(e.driver_ceiling) : null,
    surge_multiplier: e.surge_multiplier != null ? Number(e.surge_multiplier) : null,

    rider_phone: maskPhone(e.rider_phone || e.riderPhone || ""),
    driver_phone: maskPhone(e.driver_phone || e.driverPhone || ""),

    stop1: stop1Lat != null && stop1Lon != null ? { lat: stop1Lat, lon: stop1Lon } : null,

    updated_at_ms: Date.now(),
  };
};

const LiveNegotiationMonitor = () => {
  const { apiBaseUrl } = useAuth();

  console.log("Monitor Rendering...");

  const wsUrl = useMemo(() => {
    if (!apiBaseUrl) return "";
    try {
      return buildWsUrl(apiBaseUrl);
    } catch (e) {
      console.error("buildWsUrl crashed:", e);
      return "";
    }
  }, [apiBaseUrl]);

  const wsRef = useRef(null);
  const reconnectRef = useRef({ attempts: 0, timer: null });

  const [items, setItems] = useState([]);
  const [filter, setFilter] = useState("");

  const sendCommand = (action, ride_uuid) => {
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return;

    ws.send(
      JSON.stringify({
        action,
        ride_uuid,
        timestamp_ms: Date.now(),
      })
    );
  };

  useEffect(() => {
    if (!wsUrl) return;
    const reconnect = reconnectRef.current;
    const connect = () => {
      if (reconnect.timer) {
        clearTimeout(reconnect.timer);
        reconnect.timer = null;
      }

      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        reconnect.attempts = 0;
      };

      ws.onmessage = (msg) => {
        let parsed = null;
        try {
          parsed = JSON.parse(msg.data);
        } catch (e) {
          parsed = null;
        }
        if (!parsed) return;

        const events = Array.isArray(parsed) ? parsed : [parsed];

        setItems((prev) => {
          const byId = new Map(prev.map((x) => [x.ride_uuid, x]));
          for (const rawEvt of events) {
            const evt = sanitizeNegotiationEvent(rawEvt);
            if (!evt.ride_uuid) continue;
            byId.set(evt.ride_uuid, { ...(byId.get(evt.ride_uuid) || {}), ...evt });
          }
          const next = Array.from(byId.values());
          next.sort((a, b) => (b.updated_at_ms || 0) - (a.updated_at_ms || 0));
          return next;
        });
      };

      ws.onclose = () => {
        const attempt = reconnect.attempts + 1;
        reconnect.attempts = attempt;
        const delay = Math.min(1000 * Math.pow(2, attempt), 30000);
        reconnect.timer = setTimeout(connect, delay);
      };

      ws.onerror = () => {
        try {
          ws.close();
        } catch (e) {
          // ignore
        }
      };
    };

    connect();

    return () => {
      if (reconnect.timer) {
        clearTimeout(reconnect.timer);
        reconnect.timer = null;
      }
      try {
        wsRef.current && wsRef.current.close();
      } catch (e) {
        // ignore
      }
      wsRef.current = null;
    };
  }, [wsUrl]);

  const filteredItems = useMemo(() => {
    const q = String(filter || "").trim().toLowerCase();
    if (!q) return items;
    return items.filter((it) => {
      return (
        String(it.ride_uuid || "").toLowerCase().includes(q) ||
        String(it.status || "").toLowerCase().includes(q) ||
        String(it.rider_phone || "").toLowerCase().includes(q) ||
        String(it.driver_phone || "").toLowerCase().includes(q)
      );
    });
  }, [filter, items]);

  const Row = ({ index, style }) => {
    const item = filteredItems[index];
    const status = normalizeStatus(item.status);
    const preview = item.stop1 ? mapPreviewUrl(item.stop1) : "";

    return (
      <div style={{ ...style, padding: "8px 12px" }}>
        <div className="card" style={{ height: "100%" }}>
          <div className="card-body" style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
            <div style={{ flex: 1, minWidth: 0 }}>
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 12 }}>
                <div style={{ fontWeight: 700, overflow: "hidden", textOverflow: "ellipsis" }}>
                  {item.ride_uuid || "(missing ride_uuid)"}
                </div>
                <span className={`badge bg-${status.color}`}>{status.label}</span>
              </div>

              <div style={{ marginTop: 8, display: "flex", gap: 16, flexWrap: "wrap" }}>
                <div>
                  <div style={{ fontSize: 12, opacity: 0.75 }}>Round</div>
                  <div>{Number.isFinite(item.negotiation_round) ? item.negotiation_round : "-"}</div>
                </div>
                <div>
                  <div style={{ fontSize: 12, opacity: 0.75 }}>Customer Bid</div>
                  <div>{item.customer_bid != null ? `₹${item.customer_bid}` : "-"}</div>
                </div>
                <div>
                  <div style={{ fontSize: 12, opacity: 0.75 }}>Counter / Final</div>
                  <div>{item.counter_offer != null ? `₹${item.counter_offer}` : item.effective_floor != null ? `₹${item.effective_floor}` : "-"}</div>
                </div>
                <div>
                  <div style={{ fontSize: 12, opacity: 0.75 }}>Rider</div>
                  <div>{item.rider_phone || "-"}</div>
                </div>
                <div>
                  <div style={{ fontSize: 12, opacity: 0.75 }}>Driver</div>
                  <div>{item.driver_phone || "-"}</div>
                </div>
              </div>

              <div style={{ marginTop: 10, display: "flex", gap: 8, flexWrap: "wrap" }}>
                <button
                  className="btn btn-sm btn-success"
                  onClick={() => sendCommand("OVERRIDE_ACCEPT", item.ride_uuid)}
                  disabled={!item.ride_uuid}
                >
                  Override Accept
                </button>
                <button
                  className="btn btn-sm btn-danger"
                  onClick={() => sendCommand("KILL_BOT", item.ride_uuid)}
                  disabled={!item.ride_uuid}
                >
                  Kill Bot
                </button>
              </div>
            </div>

            <div style={{ width: 260 }}>
              <div style={{ fontSize: 12, opacity: 0.75, marginBottom: 6 }}>Stop 1</div>
              <div style={{ position: "relative" }}>
                <div
                  style={{
                    padding: "6px 8px",
                    border: "1px solid #e5e7eb",
                    borderRadius: 6,
                    fontSize: 12,
                    cursor: preview ? "pointer" : "default",
                    background: "#fff",
                  }}
                  title={preview ? "Hover to preview" : "No coordinates"}
                >
                  {item.stop1 ? `${item.stop1.lat.toFixed(5)}, ${item.stop1.lon.toFixed(5)}` : "-"}
                </div>

                {preview ? (
                  <div
                    style={{
                      position: "absolute",
                      right: 0,
                      top: 28,
                      zIndex: 10,
                      display: "none",
                    }}
                    className="neg-map-preview"
                  >
                    <img
                      src={preview}
                      alt="Stop 1 map"
                      style={{ borderRadius: 8, border: "1px solid #e5e7eb" }}
                    />
                  </div>
                ) : null}
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  };

  if (!apiBaseUrl) return <div style={{ color: "white" }}>Loading Auth...</div>;

  return (
    <>
      <AdminSidebar />

      <div className="home">
        <div className="dashboard">
          <div className="dashboard-header" style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
            <h1>Live Negotiation Monitor</h1>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <input
                className="form-control"
                style={{ width: 320 }}
                placeholder="Filter by ride, status, masked phone"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              />
            </div>
          </div>

          <div style={{ fontSize: 12, opacity: 0.75, marginBottom: 10 }}>
            <div>WebSocket: {wsUrl}</div>
            <div>PII: masked in UI (phones only)</div>
          </div>

          <style>{`
            .neg-map-preview {
              pointer-events: none;
            }
            .card-body:hover .neg-map-preview {
              display: block !important;
            }
          `}</style>

          <List height={720} itemCount={filteredItems.length} itemSize={190} width={"100%"}>
            {Row}
          </List>
        </div>
      </div>
    </>
  );
};

const ErrorBoundary = ({ children }) => {
  try {
    return children;
  } catch (e) {
    return (
      <div style={{ color: "red", padding: 20 }}>
        CRASH: {e.message}
      </div>
    );
  }
};

const LiveNegotiationMonitorWithErrorBoundary = () => {
  return (
    <ErrorBoundary>
      <LiveNegotiationMonitor />
    </ErrorBoundary>
  );
};

export default LiveNegotiationMonitorWithErrorBoundary;
