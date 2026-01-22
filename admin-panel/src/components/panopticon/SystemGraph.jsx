import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import axios from "axios";
import dagre from "dagre";
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  MarkerType,
  useEdgesState,
  useNodesState,
} from "reactflow";
import "reactflow/dist/style.css";

import { Radar, X, Activity, Server, Database, Monitor, Cpu, Zap, AlertTriangle, CheckCircle, XCircle } from "lucide-react";

import AdminSidebar from "../admin/AdminSidebar";
import { SUPPORT_SERVICE_BASE_URL } from "../../config";

const NODE_WIDTH = 280;
const NODE_HEIGHT = 110;

const normalizeState = (value) => String(value || "").trim().toUpperCase();

const stateToAccent = (state) => {
  const s = normalizeState(state);
  if (s === "RED") return "#ff4757";
  if (s === "YELLOW" || s === "AMBER" || s === "ORANGE") return "#ffa502";
  if (s === "GREEN") return "#2ed573";
  if (s === "VIRTUAL") return "#70a1ff";
  return "rgba(226, 253, 255, 0.45)";
};

const stateToPillClass = (state) => {
  const s = normalizeState(state);
  if (s === "RED") return "critical";
  if (s === "YELLOW") return "warning";
  if (s === "GREEN") return "safe";
  return "unknown";
};

const categoryToIcon = (category) => {
  switch (category) {
    case "ui": return Monitor;
    case "infrastructure": return Zap;
    case "core": return Server;
    case "agent": return Cpu;
    case "datastore": return Database;
    default: return Activity;
  }
};

const categoryToColor = (category) => {
  switch (category) {
    case "ui": return "#a29bfe";
    case "infrastructure": return "#fdcb6e";
    case "core": return "#74b9ff";
    case "agent": return "#00cec9";
    case "datastore": return "#fab1a0";
    default: return "#dfe6e9";
  }
};

const formatIsoTime = (value) => {
  if (!value) return "";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return String(value);
  return d.toLocaleTimeString();
};

const buildFlowFromGraph = (graph, onNodeClick) => {
  const rawNodes = Array.isArray(graph?.nodes) ? graph.nodes : [];
  const rawEdges = Array.isArray(graph?.edges) ? graph.edges : [];

  // Assign ranks based on category for layered layout
  const categoryRank = {
    ui: 0,
    infrastructure: 1,
    core: 2,
    agent: 3,
    datastore: 4,
  };

  const nodes = rawNodes
    .filter((n) => n && typeof n === "object")
    .map((n) => {
      const id = String(n.id || n.service_id || "").trim();
      if (!id) return null;

      const state = normalizeState(n.state);
      const accent = stateToAccent(state);
      const category = n.category || "core";
      const catColor = categoryToColor(category);
      const port = n.port || 0;
      const isVirtual = n.is_virtual;

      return {
        id,
        position: { x: 0, y: 0 },
        data: { 
          label: id,
          fullData: n,
          state,
          category,
          port,
          isVirtual,
          description: n.description || "",
          latency: n.latency_ms,
          error: n.error,
          failures: n.consecutive_failures,
          depends_on: n.depends_on || [],
        },
        style: {
          width: NODE_WIDTH,
          minHeight: NODE_HEIGHT,
          borderRadius: 12,
          border: `2px solid ${accent}`,
          boxShadow: `0 0 20px ${accent}44, inset 0 0 30px rgba(0,0,0,0.5)`,
          background: `linear-gradient(135deg, rgba(20,20,30,0.95) 0%, rgba(30,30,45,0.9) 100%)`,
          color: "rgba(226, 253, 255, 0.95)",
          fontFamily: "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace",
          fontSize: 11,
          lineHeight: 1.3,
          padding: 0,
          cursor: "pointer",
          overflow: "hidden",
        },
        rank: categoryRank[category] ?? 2,
      };
    })
    .filter(Boolean);

  const edges = rawEdges
    .filter((e) => e && typeof e === "object")
    .map((e, idx) => {
      const source = String(e.source || "").trim();
      const target = String(e.target || "").trim();
      if (!source || !target) return null;

      const connState = normalizeState(e.connection_state);
      const connColor = stateToAccent(connState);
      const sourcePort = e.source_port || 0;
      const targetPort = e.target_port || 0;

      return {
        id: String(e.id || `${source}->${target}:${idx}`),
        source,
        target,
        markerEnd: { type: MarkerType.ArrowClosed, width: 12, height: 12, color: connColor },
        style: { 
          stroke: connColor, 
          strokeWidth: connState === "RED" ? 2.5 : 1.5,
          strokeDasharray: connState === "RED" ? "5,5" : "none",
        },
        animated: connState === "GREEN",
        label: `${sourcePort}→${targetPort}`,
        labelStyle: { 
          fill: connColor, 
          fontSize: 9, 
          fontFamily: "monospace",
          fontWeight: 600,
        },
        labelBgStyle: { 
          fill: "rgba(0,0,0,0.8)", 
          fillOpacity: 0.9,
        },
        labelBgPadding: [4, 2],
        labelBgBorderRadius: 4,
        data: {
          connection_state: connState,
          source_port: sourcePort,
          target_port: targetPort,
          source_state: e.source_state,
          target_state: e.target_state,
        },
      };
    })
    .filter(Boolean);

  // Use dagre for hierarchical layout
  const dagreGraph = new dagre.graphlib.Graph();
  dagreGraph.setDefaultEdgeLabel(() => ({}));
  dagreGraph.setGraph({ 
    rankdir: "TB",  // Top to bottom for hierarchy
    ranksep: 80, 
    nodesep: 30,
    marginx: 20,
    marginy: 20,
  });

  nodes.forEach((node) => {
    dagreGraph.setNode(node.id, { 
      width: NODE_WIDTH, 
      height: NODE_HEIGHT,
      rank: node.rank,
    });
  });

  edges.forEach((edge) => {
    dagreGraph.setEdge(edge.source, edge.target);
  });

  try {
    dagre.layout(dagreGraph);
  } catch (e) {
    return { nodes, edges };
  }

  const layoutedNodes = nodes.map((node) => {
    const pos = dagreGraph.node(node.id);
    if (!pos) return node;

    return {
      ...node,
      position: {
        x: pos.x - NODE_WIDTH / 2,
        y: pos.y - NODE_HEIGHT / 2,
      },
      sourcePosition: "bottom",
      targetPosition: "top",
    };
  });

  return { nodes: layoutedNodes, edges };
};

// Custom Node Component with rich display
const ServiceNode = ({ data }) => {
  const IconComponent = categoryToIcon(data.category);
  const catColor = categoryToColor(data.category);
  const stateColor = stateToAccent(data.state);
  
  const StateIcon = data.state === "GREEN" ? CheckCircle : 
                    data.state === "RED" ? XCircle : 
                    data.state === "YELLOW" ? AlertTriangle : Activity;

  return (
    <div style={{ padding: 10, height: "100%" }}>
      {/* Header with icon and name */}
      <div style={{ 
        display: "flex", 
        alignItems: "center", 
        gap: 8, 
        marginBottom: 6,
        borderBottom: `1px solid ${catColor}33`,
        paddingBottom: 6,
      }}>
        <IconComponent size={16} color={catColor} />
        <span style={{ fontWeight: 700, fontSize: 12, flex: 1 }}>{data.label}</span>
        <StateIcon size={14} color={stateColor} />
      </div>
      
      {/* Port and Category */}
      <div style={{ 
        display: "flex", 
        justifyContent: "space-between", 
        fontSize: 10, 
        marginBottom: 4,
        color: "rgba(226, 253, 255, 0.7)",
      }}>
        <span style={{ 
          background: catColor + "33", 
          padding: "2px 6px", 
          borderRadius: 4,
          color: catColor,
        }}>
          {data.category}
        </span>
        <span style={{ 
          background: "rgba(0,243,255,0.15)", 
          padding: "2px 6px", 
          borderRadius: 4,
          fontFamily: "monospace",
        }}>
          :{data.port}
        </span>
      </div>

      {/* Status line */}
      <div style={{ 
        fontSize: 9, 
        color: stateColor,
        display: "flex",
        gap: 8,
        flexWrap: "wrap",
      }}>
        {data.latency !== undefined && data.latency !== null && (
          <span>{data.latency}ms</span>
        )}
        {data.failures > 0 && (
          <span style={{ color: "#ff4757" }}>fails: {data.failures}</span>
        )}
        {data.isVirtual && (
          <span style={{ color: "#70a1ff" }}>virtual</span>
        )}
      </div>

      {/* Description */}
      {data.description && (
        <div style={{ 
          fontSize: 9, 
          color: "rgba(226, 253, 255, 0.5)", 
          marginTop: 4,
          overflow: "hidden",
          textOverflow: "ellipsis",
          whiteSpace: "nowrap",
        }}>
          {data.description}
        </div>
      )}
    </div>
  );
};

const nodeTypes = {
  default: ServiceNode,
};

// Detail Panel Component
const NodeDetailPanel = ({ node, edges, onClose }) => {
  if (!node) return null;
  
  const data = node.data?.fullData || node.data || {};
  const IconComponent = categoryToIcon(data.category);
  const catColor = categoryToColor(data.category);
  const stateColor = stateToAccent(normalizeState(data.state));

  // Find incoming and outgoing connections
  const incomingEdges = edges.filter(e => e.target === node.id);
  const outgoingEdges = edges.filter(e => e.source === node.id);

  return (
    <div style={{
      position: "absolute",
      right: 20,
      top: 20,
      width: 340,
      background: "linear-gradient(135deg, rgba(15,15,25,0.98) 0%, rgba(25,25,40,0.95) 100%)",
      border: `1px solid ${stateColor}`,
      borderRadius: 12,
      boxShadow: `0 0 30px ${stateColor}44`,
      zIndex: 1000,
      overflow: "hidden",
    }}>
      {/* Header */}
      <div style={{
        background: `linear-gradient(90deg, ${catColor}22 0%, transparent 100%)`,
        padding: "12px 16px",
        borderBottom: `1px solid ${catColor}33`,
        display: "flex",
        alignItems: "center",
        gap: 10,
      }}>
        <IconComponent size={24} color={catColor} />
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 14, color: "#fff" }}>{data.service_id || node.id}</div>
          <div style={{ fontSize: 11, color: catColor }}>{data.category}</div>
        </div>
        <button 
          onClick={onClose}
          style={{
            background: "transparent",
            border: "none",
            cursor: "pointer",
            padding: 4,
          }}
        >
          <X size={18} color="rgba(226, 253, 255, 0.6)" />
        </button>
      </div>

      {/* Content */}
      <div style={{ padding: 16, fontSize: 12, color: "rgba(226, 253, 255, 0.85)" }}>
        {/* Status Row */}
        <div style={{ 
          display: "grid", 
          gridTemplateColumns: "1fr 1fr", 
          gap: 12, 
          marginBottom: 16,
        }}>
          <div style={{ 
            background: "rgba(0,0,0,0.3)", 
            padding: 10, 
            borderRadius: 8,
            borderLeft: `3px solid ${stateColor}`,
          }}>
            <div style={{ fontSize: 10, color: "rgba(226, 253, 255, 0.5)", marginBottom: 4 }}>STATUS</div>
            <div style={{ color: stateColor, fontWeight: 700 }}>{data.state || "UNKNOWN"}</div>
          </div>
          <div style={{ 
            background: "rgba(0,0,0,0.3)", 
            padding: 10, 
            borderRadius: 8,
            borderLeft: "3px solid #00f3ff",
          }}>
            <div style={{ fontSize: 10, color: "rgba(226, 253, 255, 0.5)", marginBottom: 4 }}>PORT</div>
            <div style={{ fontFamily: "monospace", fontWeight: 700 }}>{data.port || "N/A"}</div>
          </div>
        </div>

        {/* Metrics */}
        {(data.latency_ms || data.consecutive_failures || data.http_status) && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ fontSize: 10, color: "rgba(226, 253, 255, 0.5)", marginBottom: 8 }}>METRICS</div>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
              {data.latency_ms !== undefined && (
                <span style={{ 
                  background: "rgba(0,243,255,0.15)", 
                  padding: "4px 8px", 
                  borderRadius: 4,
                  fontSize: 11,
                }}>
                  Latency: {data.latency_ms}ms
                </span>
              )}
              {data.http_status && (
                <span style={{ 
                  background: data.http_status === 200 ? "rgba(46,213,115,0.15)" : "rgba(255,71,87,0.15)", 
                  padding: "4px 8px", 
                  borderRadius: 4,
                  fontSize: 11,
                }}>
                  HTTP {data.http_status}
                </span>
              )}
              {data.consecutive_failures > 0 && (
                <span style={{ 
                  background: "rgba(255,71,87,0.15)", 
                  padding: "4px 8px", 
                  borderRadius: 4,
                  fontSize: 11,
                  color: "#ff4757",
                }}>
                  Failures: {data.consecutive_failures}
                </span>
              )}
            </div>
          </div>
        )}

        {/* Error */}
        {data.error && (
          <div style={{ 
            marginBottom: 16,
            background: "rgba(255,71,87,0.1)",
            border: "1px solid rgba(255,71,87,0.3)",
            borderRadius: 8,
            padding: 10,
          }}>
            <div style={{ fontSize: 10, color: "#ff4757", marginBottom: 4 }}>ERROR</div>
            <div style={{ fontSize: 11, color: "#ff9f9f", wordBreak: "break-all" }}>{data.error}</div>
          </div>
        )}

        {/* Description */}
        {data.description && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ fontSize: 10, color: "rgba(226, 253, 255, 0.5)", marginBottom: 4 }}>DESCRIPTION</div>
            <div style={{ fontSize: 11 }}>{data.description}</div>
          </div>
        )}

        {/* Base URL */}
        {data.base_url && (
          <div style={{ marginBottom: 16 }}>
            <div style={{ fontSize: 10, color: "rgba(226, 253, 255, 0.5)", marginBottom: 4 }}>ENDPOINT</div>
            <div style={{ 
              fontSize: 10, 
              fontFamily: "monospace", 
              background: "rgba(0,0,0,0.3)",
              padding: 8,
              borderRadius: 4,
              wordBreak: "break-all",
            }}>
              {data.base_url}
            </div>
          </div>
        )}

        {/* Connections */}
        <div style={{ marginBottom: 8 }}>
          <div style={{ fontSize: 10, color: "rgba(226, 253, 255, 0.5)", marginBottom: 8 }}>
            CONNECTIONS ({incomingEdges.length + outgoingEdges.length})
          </div>
          
          {/* Outgoing (Dependencies) */}
          {outgoingEdges.length > 0 && (
            <div style={{ marginBottom: 8 }}>
              <div style={{ fontSize: 9, color: "#00cec9", marginBottom: 4 }}>→ DEPENDS ON</div>
              {outgoingEdges.map(edge => {
                const connColor = stateToAccent(edge.data?.connection_state);
                return (
                  <div key={edge.id} style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    padding: "4px 8px",
                    background: "rgba(0,0,0,0.2)",
                    borderRadius: 4,
                    marginBottom: 4,
                    fontSize: 10,
                  }}>
                    <span style={{ 
                      width: 8, 
                      height: 8, 
                      borderRadius: "50%", 
                      background: connColor,
                    }} />
                    <span style={{ flex: 1 }}>{edge.target}</span>
                    <span style={{ fontFamily: "monospace", color: "rgba(226, 253, 255, 0.5)" }}>
                      :{edge.data?.source_port}→:{edge.data?.target_port}
                    </span>
                  </div>
                );
              })}
            </div>
          )}

          {/* Incoming (Dependents) */}
          {incomingEdges.length > 0 && (
            <div>
              <div style={{ fontSize: 9, color: "#a29bfe", marginBottom: 4 }}>← USED BY</div>
              {incomingEdges.map(edge => {
                const connColor = stateToAccent(edge.data?.connection_state);
                return (
                  <div key={edge.id} style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    padding: "4px 8px",
                    background: "rgba(0,0,0,0.2)",
                    borderRadius: 4,
                    marginBottom: 4,
                    fontSize: 10,
                  }}>
                    <span style={{ 
                      width: 8, 
                      height: 8, 
                      borderRadius: "50%", 
                      background: connColor,
                    }} />
                    <span style={{ flex: 1 }}>{edge.source}</span>
                    <span style={{ fontFamily: "monospace", color: "rgba(226, 253, 255, 0.5)" }}>
                      :{edge.data?.source_port}→:{edge.data?.target_port}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Last Check */}
        {data.checked_at && (
          <div style={{ 
            fontSize: 9, 
            color: "rgba(226, 253, 255, 0.4)", 
            textAlign: "right",
            marginTop: 8,
          }}>
            Last check: {formatIsoTime(data.checked_at)}
          </div>
        )}
      </div>
    </div>
  );
};

// Stats Bar Component
const StatsBar = ({ stats }) => {
  if (!stats) return null;
  
  return (
    <div style={{
      display: "flex",
      gap: 16,
      padding: "8px 16px",
      background: "rgba(0,0,0,0.4)",
      borderRadius: 8,
      fontSize: 11,
      marginBottom: 12,
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <Server size={14} color="#74b9ff" />
        <span style={{ color: "rgba(226, 253, 255, 0.6)" }}>Nodes:</span>
        <span style={{ color: "#2ed573" }}>{stats.healthy_nodes}</span>
        <span style={{ color: "rgba(226, 253, 255, 0.4)" }}>/</span>
        <span>{stats.total_nodes}</span>
      </div>
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <Activity size={14} color="#00cec9" />
        <span style={{ color: "rgba(226, 253, 255, 0.6)" }}>Connections:</span>
        <span style={{ color: "#2ed573" }}>{stats.healthy_connections}</span>
        <span style={{ color: "rgba(226, 253, 255, 0.4)" }}>/</span>
        <span>{stats.total_connections}</span>
      </div>
      {stats.failed_nodes > 0 && (
        <div style={{ display: "flex", alignItems: "center", gap: 6, color: "#ff4757" }}>
          <XCircle size={14} />
          <span>Failed: {stats.failed_nodes}</span>
        </div>
      )}
      {stats.degraded_nodes > 0 && (
        <div style={{ display: "flex", alignItems: "center", gap: 6, color: "#ffa502" }}>
          <AlertTriangle size={14} />
          <span>Degraded: {stats.degraded_nodes}</span>
        </div>
      )}
    </div>
  );
};

const SystemGraph = () => {
  const [rawGraph, setRawGraph] = useState(null);
  const [error, setError] = useState(null);
  const [selectedNode, setSelectedNode] = useState(null);

  const inFlightRef = useRef(false);

  const poll = useCallback(async () => {
    if (inFlightRef.current) return;
    inFlightRef.current = true;

    try {
      const base = SUPPORT_SERVICE_BASE_URL;
      const timeout = 2500;
      const res = await axios.get(`${base}/system/architecture-graph`, { timeout });
      setRawGraph(res?.data || null);
      setError(null);
    } catch (e) {
      const detail = e?.response?.data?.detail;
      setError(detail || e?.message || "Failed to fetch architecture graph");
    } finally {
      inFlightRef.current = false;
    }
  }, []);

  useEffect(() => {
    void poll();

    const id = setInterval(() => {
      void poll();
    }, 5000);

    return () => clearInterval(id);
  }, [poll]);

  const computed = useMemo(() => buildFlowFromGraph(rawGraph), [rawGraph]);

  const [nodes, setNodes, onNodesChange] = useNodesState(computed.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(computed.edges);

  useEffect(() => {
    setNodes(computed.nodes);
    setEdges(computed.edges);
  }, [computed.nodes, computed.edges, setEdges, setNodes]);

  const onNodeClick = useCallback((event, node) => {
    setSelectedNode(node);
  }, []);

  const overall = normalizeState(rawGraph?.overall);
  const overallAccent = stateToAccent(overall);
  const generatedAt = rawGraph?.generated_at;
  const stats = rawGraph?.stats;

  return (
    <>
      <AdminSidebar />

      <div className="home command-center-home">
        <div className="command-center-grid">
          <div className="cc-wrap" style={{ padding: 18 }}>
            <div className="cc-header">
              <div className="cc-title">
                <Radar size={20} className="neon-text" />
                <div>
                  <div className="neon-text" style={{ fontSize: 18, fontWeight: 750 }}>
                    Navigate Nervous System
                  </div>
                  <div style={{ fontSize: 12, color: "rgba(226, 253, 255, 0.62)" }}>
                    {generatedAt ? `Pulse: ${formatIsoTime(generatedAt)}` : "Initializing neural pathways..."}
                  </div>
                </div>
              </div>

              <div className="cc-header-right">
                <span
                  className={`mode-chip ${stateToPillClass(overall)}`}
                  style={{ borderColor: overallAccent, color: overallAccent }}
                >
                  {overall ? `SYSTEM: ${overall}` : "SYSTEM: UNKNOWN"}
                </span>
              </div>
            </div>

            <StatsBar stats={stats} />

            {error ? (
              <div
                className="glass-panel hologram-border"
                style={{ padding: 14, marginBottom: 12, color: "rgba(255, 149, 166, 0.85)" }}
              >
                {error}
              </div>
            ) : null}

            <div className="glass-panel hologram-border" style={{ 
              height: "calc(100vh - 260px)", 
              minHeight: 520,
              position: "relative",
            }}>
              <ReactFlow
                nodes={nodes}
                edges={edges}
                onNodesChange={onNodesChange}
                onEdgesChange={onEdgesChange}
                onNodeClick={onNodeClick}
                nodeTypes={nodeTypes}
                fitView
                minZoom={0.2}
                maxZoom={2}
                proOptions={{ hideAttribution: true }}
              >
                <Background gap={40} size={1} color="rgba(0, 243, 255, 0.08)" />
                <MiniMap
                  nodeColor={(node) => {
                    const state = node?.data?.state;
                    return stateToAccent(state);
                  }}
                  maskColor="rgba(0, 0, 0, 0.7)"
                  style={{
                    background: "rgba(0,0,0,0.5)",
                    border: "1px solid rgba(0, 243, 255, 0.2)",
                  }}
                />
                <Controls 
                  style={{
                    background: "rgba(0,0,0,0.6)",
                    border: "1px solid rgba(0, 243, 255, 0.2)",
                    borderRadius: 8,
                  }}
                />
              </ReactFlow>

              {/* Detail Panel */}
              <NodeDetailPanel 
                node={selectedNode} 
                edges={edges}
                onClose={() => setSelectedNode(null)} 
              />

              {/* Legend */}
              <div style={{
                position: "absolute",
                left: 20,
                bottom: 20,
                background: "rgba(0,0,0,0.7)",
                border: "1px solid rgba(0, 243, 255, 0.2)",
                borderRadius: 8,
                padding: 12,
                fontSize: 10,
              }}>
                <div style={{ fontWeight: 700, marginBottom: 8, color: "rgba(226, 253, 255, 0.8)" }}>CATEGORIES</div>
                {["ui", "infrastructure", "core", "agent", "datastore"].map(cat => {
                  const Icon = categoryToIcon(cat);
                  return (
                    <div key={cat} style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 4 }}>
                      <Icon size={12} color={categoryToColor(cat)} />
                      <span style={{ color: categoryToColor(cat) }}>{cat}</span>
                    </div>
                  );
                })}
                <div style={{ borderTop: "1px solid rgba(226, 253, 255, 0.1)", marginTop: 8, paddingTop: 8 }}>
                  <div style={{ fontWeight: 700, marginBottom: 6, color: "rgba(226, 253, 255, 0.8)" }}>STATUS</div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: "#2ed573" }} />
                    <span style={{ color: "#2ed573" }}>Healthy</span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: "#ffa502" }} />
                    <span style={{ color: "#ffa502" }}>Degraded</span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: "#ff4757" }} />
                    <span style={{ color: "#ff4757" }}>Failed</span>
                  </div>
                  <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                    <span style={{ width: 8, height: 8, borderRadius: "50%", background: "#70a1ff" }} />
                    <span style={{ color: "#70a1ff" }}>Virtual</span>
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

export default SystemGraph;
