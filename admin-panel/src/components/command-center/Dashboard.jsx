import React, { useEffect, useRef, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  Bot,
  Cpu,
  Flame,
  MapPinned,
  Radar,
  RefreshCcw,
  ShieldAlert,
  Ticket,
  Volume2,
  VolumeX,
} from "lucide-react";

import AdminSidebar from "../admin/AdminSidebar";
import useSystemPulse from "../../hooks/useSystemPulse";

const formatClock = (date) => {
  if (!date) return "--";
  try {
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch (e) {
    return "--";
  }
};

const playAlertTone = () => {
  const AudioContext = window.AudioContext || window.webkitAudioContext;
  if (!AudioContext) return;

  const ctx = new AudioContext();
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();

  osc.type = "sine";
  osc.frequency.value = 880;
  gain.gain.value = 0.04;

  osc.connect(gain);
  gain.connect(ctx.destination);

  const stopAt = ctx.currentTime + 0.14;
  osc.start();
  osc.stop(stopAt);
  osc.onended = () => {
    void ctx.close();
  };
};

const Tile = ({ label, value, subLabel, Icon, accentColor, isCritical }) => {
  return (
    <motion.div
      className={`cc-tile glass-panel hologram-border ${isCritical ? "cc-critical" : ""}`}
      initial={{ opacity: 0, y: 14 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      whileHover={{ y: -2 }}
    >
      <div className="cc-tile-label">
        <span>{label}</span>
        <Icon size={18} style={{ color: accentColor }} />
      </div>
      <div className="cc-tile-value">
        <motion.span
          key={value}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
        >
          {value}
        </motion.span>
      </div>
      <div className="cc-tile-sub">{subLabel}</div>
    </motion.div>
  );
};

const Dashboard = () => {
  const {
    mode,
    supportOnline,
    totalTickets,
    openTickets,
    criticalTickets,
    highTickets,
    generatedAt,
    lastUpdatedAt,
    error,
    events,
    addEvent,
    poll,
    isCritical,
  } = useSystemPulse({ pollMs: 2000 });

  const [autonomyOn, setAutonomyOn] = useState(true);
  const [soundOn, setSoundOn] = useState(false);
  const prevCriticalRef = useRef(false);

  useEffect(() => {
    const hasJustEnteredCritical = isCritical && !prevCriticalRef.current;
    prevCriticalRef.current = isCritical;

    if (hasJustEnteredCritical && soundOn) {
      playAlertTone();
    }
  }, [isCritical, soundOn]);

  const toggleAutonomy = () => {
    setAutonomyOn((prev) => {
      const next = !prev;
      addEvent({ message: `AI AUTONOMY ${next ? "ON" : "OFF"}`, level: next ? "info" : "high" });
      return next;
    });
  };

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
                    AI Command Center
                  </div>
                  <div style={{ fontSize: 12, color: "rgba(226, 253, 255, 0.62)" }}>
                    Pulse: {formatClock(lastUpdatedAt)} | Stats: {formatClock(generatedAt)}
                  </div>
                </div>
              </div>

              <div className="cc-header-right">
                <span className={`mode-chip ${mode === "live" ? "live" : "sim"} glass-panel hologram-border`}>
                  <span className={`status-dot ${supportOnline ? "" : "offline"}`}></span>
                  {mode === "live" ? "LIVE" : "SIM"}
                </span>

                <button
                  type="button"
                  className={`cc-btn ${soundOn ? "on" : "off"}`}
                  onClick={() => {
                    setSoundOn((prev) => {
                      const next = !prev;
                      addEvent({ message: `ALERT SOUND ${next ? "ENABLED" : "DISABLED"}`, level: "info" });
                      return next;
                    });
                  }}
                >
                  {soundOn ? <Volume2 size={14} /> : <VolumeX size={14} />} SOUND
                </button>

                <button
                  type="button"
                  className="cc-btn on"
                  onClick={() => {
                    addEvent({ message: "MANUAL PULSE", level: "info" });
                    void poll();
                  }}
                >
                  <RefreshCcw size={14} /> PULSE
                </button>
              </div>
            </div>

            {error ? (
              <div
                className={`glass-panel hologram-border ${isCritical ? "cc-critical" : ""}`}
                style={{ padding: 12, marginBottom: 14, color: "rgba(226, 253, 255, 0.8)" }}
              >
                <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <ShieldAlert size={16} style={{ color: "var(--warn-amber)" }} />
                  <div style={{ fontSize: 12, letterSpacing: "0.08em", textTransform: "uppercase" }}>
                    Live link degraded
                  </div>
                </div>
                <div style={{ marginTop: 6, fontSize: 12, color: "rgba(226, 253, 255, 0.62)" }}>{error}</div>
              </div>
            ) : null}

            <div className="cc-tiles">
              <Tile
                label="Total Tickets"
                value={totalTickets}
                subLabel="Support queue"
                Icon={Ticket}
                accentColor="var(--neon-blue)"
                isCritical={false}
              />
              <Tile
                label="Open"
                value={openTickets}
                subLabel={mode === "live" ? "Live feed" : "Simulation mode"}
                Icon={Activity}
                accentColor="var(--matrix-green)"
                isCritical={!supportOnline}
              />
              <Tile
                label="Critical"
                value={criticalTickets}
                subLabel={criticalTickets > 0 ? "Immediate action" : "Stable"}
                Icon={ShieldAlert}
                accentColor="var(--danger-red)"
                isCritical={criticalTickets > 0 || !supportOnline}
              />
              <Tile
                label="High"
                value={highTickets}
                subLabel={highTickets > 0 ? "Escalate soon" : "Normal"}
                Icon={Flame}
                accentColor="var(--warn-amber)"
                isCritical={highTickets > 0}
              />
            </div>

            <div className="cc-warroom">
              <div className={`cc-map glass-panel hologram-border ${isCritical ? "cc-critical" : ""}`}>
                <div className="cc-panel-title">
                  <MapPinned size={16} /> Live Incident Map
                </div>
                <div className="cc-map-placeholder">
                  <div>
                    <div style={{ fontWeight: 650, marginBottom: 6 }}>No incident telemetry configured</div>
                    <div style={{ fontSize: 12, color: "rgba(226, 253, 255, 0.62)" }}>
                      Hook up your incident feed to render hotspots and routes here.
                    </div>
                  </div>
                </div>
              </div>

              <div className={`cc-stream glass-panel hologram-border ${isCritical ? "cc-critical" : ""}`}>
                <div className="cc-panel-title">
                  <Cpu size={16} /> Live Event Stream
                </div>
                <div className="cc-stream-body">
                  {events.length ? (
                    events.map((evt) => {
                      const levelClass = String(evt.level || "").toLowerCase();
                      return (
                        <div key={evt.id} className="cc-stream-line">
                          <span className="cc-stream-time">{formatClock(new Date(evt.ts))}</span>
                          <span className={`cc-stream-msg ${levelClass}`}>{evt.message}</span>
                        </div>
                      );
                    })
                  ) : (
                    <div style={{ color: "rgba(226, 253, 255, 0.55)" }}>Awaiting telemetry...</div>
                  )}
                </div>
              </div>
            </div>

            <div className="cc-autonomy glass-panel hologram-border">
              <div className="cc-panel-title">
                <img 
                  src={`${process.env.PUBLIC_URL}/images/navigate-logo.svg`} 
                  alt="Navigate AI" 
                  style={{ width: 20, height: 20, marginRight: 6 }} 
                /> AI Autonomy
              </div>
              <div className="cc-autonomy-row">
                <div className="cc-switch-label">AI AUTONOMY: {autonomyOn ? "ON" : "OFF"}</div>

                <button
                  type="button"
                  className={`cc-switch ${autonomyOn ? "on" : ""}`}
                  onClick={toggleAutonomy}
                  aria-label="Toggle AI autonomy"
                >
                  <span className="cc-switch-knob" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
};

export default Dashboard;
