import React, { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";
import { AnimatePresence, motion } from "framer-motion";
import { Radar } from "lucide-react";

import AdminSidebar from "../admin/AdminSidebar";
import { SUPPORT_SERVICE_BASE_URL } from "../../config";

const normalizeColor = (value) => String(value || "").trim().toLowerCase();

const colorToAccent = (color) => {
  const c = normalizeColor(color);

  if (c === "red") return "var(--danger-red)";
  if (c === "amber" || c === "yellow" || c === "orange") return "var(--warn-amber)";
  if (c === "green") return "var(--matrix-green)";
  if (c === "blue") return "var(--neon-blue)";

  return "rgba(226, 253, 255, 0.75)";
};

const TileCard = ({ title, count, icon: Icon, color }) => {
  const isCritical = Number(count) > 0 && normalizeColor(color) === "red";
  const accentColor = colorToAccent(color);

  return (
    <motion.div
      className={`cc-tile glass-panel hologram-border ${isCritical ? "cc-critical" : ""}`}
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      whileHover={{ y: -2 }}
    >
      <div className="cc-tile-label">
        <span>{title}</span>
        {Icon ? <Icon size={18} style={{ color: accentColor }} /> : null}
      </div>

      <div className="cc-tile-value">
        <AnimatePresence mode="popLayout" initial={false}>
          <motion.span
            key={count}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.2 }}
            style={{
              display: "inline-block",
              minWidth: "6ch",
              textAlign: "right",
              fontVariantNumeric: "tabular-nums",
            }}
          >
            {Number.isFinite(Number(count)) ? Number(count) : 0}
          </motion.span>
        </AnimatePresence>
      </div>

      <div className="cc-tile-sub">{normalizeColor(color) || "unknown"}</div>
    </motion.div>
  );
};

const normalizeTile = (raw) => {
  if (!raw || typeof raw !== "object") return null;
  return {
    id: raw.id,
    title: raw.title || raw.name || "",
    query: raw.query || "",
    color: raw.color || "",
    count: Number.isFinite(Number(raw.count)) ? Number(raw.count) : 0,
  };
};

const TileGrid = () => {
  const [tiles, setTiles] = useState([]);
  const [error, setError] = useState(null);
  const [lastUpdatedAt, setLastUpdatedAt] = useState(null);

  const inFlightRef = useRef(false);

  const poll = useCallback(async () => {
    if (inFlightRef.current) return;
    inFlightRef.current = true;

    try {
      const base = SUPPORT_SERVICE_BASE_URL;
      const timeout = 2500;
      const res = await axios.get(`${base}/tiles/live`, { timeout });
      const raw = Array.isArray(res?.data) ? res.data : [];
      const normalized = raw.map(normalizeTile).filter(Boolean);

      setTiles(normalized);
      setLastUpdatedAt(new Date());
      setError(null);
    } catch (e) {
      setError(e?.message || "Failed to fetch live tiles");
    } finally {
      inFlightRef.current = false;
    }
  }, []);

  useEffect(() => {
    void poll();
    const id = setInterval(() => {
      void poll();
    }, 3000);

    return () => clearInterval(id);
  }, [poll]);

  return (
    <>
      <AdminSidebar />

      <div className="home command-center-home">
        <div className="toggle-sidebar" style={{ display: "none" }}>
          <i className="bi bi-menu"></i>
        </div>

        <div className="command-center-grid">
          <div className="cc-wrap">
            <div className="cc-header">
              <div className="cc-title">
                <Radar size={20} className="neon-text" />
                <div>
                  <div className="neon-text" style={{ fontSize: 18, fontWeight: 750 }}>
                    Command Center Tiles
                  </div>
                  <div style={{ fontSize: 12, color: "rgba(226, 253, 255, 0.62)" }}>
                    Live tile feed{lastUpdatedAt ? ` | updated ${lastUpdatedAt.toLocaleTimeString()}` : ""}
                  </div>
                </div>
              </div>
            </div>

            <div className="cc-tiles">
              {error ? (
                <div
                  className="glass-panel hologram-border"
                  style={{ padding: 14, gridColumn: "1 / -1", color: "rgba(255, 149, 166, 0.85)" }}
                >
                  {error}
                </div>
              ) : null}
              {tiles.length ? (
                tiles.map((tile) => (
                  <TileCard
                    key={tile.id || tile.title}
                    title={tile.title}
                    count={tile.count}
                    icon={tile.icon}
                    color={tile.color}
                  />
                ))
              ) : (
                <div
                  className="glass-panel hologram-border"
                  style={{ padding: 14, gridColumn: "1 / -1", color: "rgba(226, 253, 255, 0.65)" }}
                >
                  No tiles configured.
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </>
  );
};

export default TileGrid;
