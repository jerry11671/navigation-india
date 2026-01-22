import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import axios from "axios";

import { SUPPORT_SERVICE_BASE_URL } from "../config";

const clampInt = (value, min, max) => {
  const n = Math.round(Number(value));
  if (Number.isNaN(n)) return min;
  return Math.min(max, Math.max(min, n));
};

const pick = (arr) => arr[Math.floor(Math.random() * arr.length)];

const nextSimStats = (prev) => {
  const prevTotal = clampInt(prev?.total_tickets ?? 18, 0, 99999);
  const bump = pick([0, 1, 1, 2, 2, 3, -1]);
  const total = clampInt(prevTotal + bump, 0, 99999);

  const critical = clampInt(pick([0, 0, 0, 1, 0, 2]), 0, total);
  const high = clampInt(pick([0, 1, 2, 3, 1, 0]), 0, total - critical);
  const medium = clampInt(pick([2, 3, 4, 5, 2, 1]), 0, total - critical - high);
  const low = clampInt(total - critical - high - medium, 0, total);

  const open = clampInt(pick([Math.floor(total * 0.5), Math.floor(total * 0.6), Math.floor(total * 0.4)]), 0, total);
  const triaged = clampInt(pick([Math.floor(total * 0.25), Math.floor(total * 0.2), Math.floor(total * 0.3)]), 0, total - open);
  const closed = clampInt(total - open - triaged, 0, total);

  return {
    total_tickets: total,
    by_status: {
      OPEN: open,
      TRIAGED: triaged,
      CLOSED: closed,
    },
    by_severity: {
      LOW: low,
      MEDIUM: medium,
      HIGH: high,
      CRITICAL: critical,
    },
    generated_at: new Date().toISOString(),
  };
};

const normalizeStats = (raw) => {
  if (!raw || typeof raw !== "object") return null;
  return {
    total_tickets: clampInt(raw.total_tickets ?? 0, 0, 999999),
    by_status: raw.by_status && typeof raw.by_status === "object" ? raw.by_status : {},
    by_severity: raw.by_severity && typeof raw.by_severity === "object" ? raw.by_severity : {},
    generated_at: raw.generated_at || new Date().toISOString(),
  };
};

export const useSystemPulse = ({ pollMs = 2000, maxEvents = 40 } = {}) => {
  const [mode, setMode] = useState("sim");
  const [supportOnline, setSupportOnline] = useState(false);
  const [stats, setStats] = useState(() => nextSimStats(null));
  const [lastUpdatedAt, setLastUpdatedAt] = useState(() => new Date());
  const [error, setError] = useState(null);
  const [events, setEvents] = useState([]);

  const inFlightRef = useRef(false);
  const simRef = useRef(stats);

  const pushEvent = useCallback(
    ({ message, level = "info" }) => {
      const line = {
        id: `${Date.now()}-${Math.random().toString(16).slice(2)}`,
        ts: new Date(),
        message,
        level,
      };
      setEvents((prev) => {
        const next = [line, ...prev];
        if (next.length > maxEvents) return next.slice(0, maxEvents);
        return next;
      });
    },
    [maxEvents]
  );

  const poll = useCallback(async () => {
    if (inFlightRef.current) return;
    inFlightRef.current = true;

    try {
      const base = SUPPORT_SERVICE_BASE_URL;
      const timeout = Math.max(800, Math.min(2500, pollMs - 200));

      const [healthRes, statsRes] = await Promise.all([
        axios.get(`${base}/health`, { timeout }),
        axios.get(`${base}/support/stats/live`, { timeout }),
      ]);

      const statusText = String(healthRes?.data?.status || "").toLowerCase();
      const ok = statusText === "ok" || statusText === "healthy";
      if (!ok) {
        throw new Error("Support service healthcheck failed");
      }

      const normalized = normalizeStats(statsRes?.data);
      if (!normalized) {
        throw new Error("Invalid stats payload");
      }

      setMode("live");
      setSupportOnline(true);
      setStats(normalized);
      simRef.current = normalized;
      setLastUpdatedAt(new Date());
      setError(null);

      const criticalCount = clampInt(normalized.by_severity?.CRITICAL ?? 0, 0, 999999);
      const highCount = clampInt(normalized.by_severity?.HIGH ?? 0, 0, 999999);
      const level = criticalCount > 0 ? "critical" : highCount > 0 ? "high" : "info";
      pushEvent({
        message: `LIVE PULSE | total=${normalized.total_tickets} | critical=${criticalCount} | high=${highCount}`,
        level,
      });
    } catch (e) {
      const nextSim = nextSimStats(simRef.current);
      simRef.current = nextSim;

      setMode("sim");
      setSupportOnline(false);
      setStats(nextSim);
      setLastUpdatedAt(new Date());
      setError(e?.message || "Failed to fetch live stats");

      const criticalCount = clampInt(nextSim.by_severity?.CRITICAL ?? 0, 0, 999999);
      const highCount = clampInt(nextSim.by_severity?.HIGH ?? 0, 0, 999999);
      const level = criticalCount > 0 ? "critical" : highCount > 0 ? "high" : "info";
      pushEvent({
        message: `SIM PULSE | total=${nextSim.total_tickets} | critical=${criticalCount} | high=${highCount}`,
        level,
      });
    } finally {
      inFlightRef.current = false;
    }
  }, [pollMs, pushEvent]);

  useEffect(() => {
    void poll();
    const id = setInterval(() => {
      void poll();
    }, pollMs);

    return () => clearInterval(id);
  }, [poll, pollMs]);

  const derived = useMemo(() => {
    const safeStats = stats || {};

    const byStatus = safeStats.by_status || {};
    const bySeverity = safeStats.by_severity || {};

    const openTickets = clampInt(byStatus.OPEN ?? 0, 0, 999999);
    const totalTickets = clampInt(safeStats.total_tickets ?? 0, 0, 999999);
    const criticalTickets = clampInt(bySeverity.CRITICAL ?? 0, 0, 999999);
    const highTickets = clampInt(bySeverity.HIGH ?? 0, 0, 999999);

    const generatedAt = safeStats.generated_at ? new Date(safeStats.generated_at) : null;

    const isCritical = !supportOnline || criticalTickets > 0;

    return {
      totalTickets,
      openTickets,
      criticalTickets,
      highTickets,
      generatedAt,
      isCritical,
    };
  }, [stats, supportOnline]);

  return {
    mode,
    supportOnline,
    stats,
    lastUpdatedAt,
    error,
    events,
    addEvent: pushEvent,
    poll,
    ...derived,
  };
};

export default useSystemPulse;
