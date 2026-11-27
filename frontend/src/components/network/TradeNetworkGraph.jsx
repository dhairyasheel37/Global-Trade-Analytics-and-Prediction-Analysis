import React, { useState, useEffect, useMemo, useRef } from "react";
import api from "../../api/client";
import {
  Share2,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  Move,
} from "lucide-react";
import {
  forceSimulation,
  forceLink,
  forceManyBody,
  forceCenter,
  forceCollide,
} from "d3-force";

export const TradeNetworkGraph = () => {
  const [year, setYear] = useState(2024);
  const [group, setGroup] = useState("all");
  const [minVolume, setMinVolume] = useState(2.0);
  const [graphData, setGraphData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [selectedNode, setSelectedNode] = useState(null);
  const [hoveredNode, setHoveredNode] = useState(null);

  // Zoom & Pan transformation state
  const [transform, setTransform] = useState({ x: 0, y: 0, k: 1 });
  const [isPanning, setIsPanning] = useState(false);
  const [panStart, setPanStart] = useState({ x: 0, y: 0 });

  const svgRef = useRef(null);

  useEffect(() => {
    let cancelled = false;
    api
      .get("/trade-analysis/network-graph", {
        params: {
          year,
          min_volume_b: minVolume,
          group,
          limit_nodes: 35,
        },
      })
      .then((res) => {
        if (!cancelled) setGraphData(res.data);
      })
      .catch((err) => {
        console.error("Failed to load trade network graph:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [year, group, minVolume]);

  // Run D3 Force Simulation purely via useMemo (no cascading effect setState)
  const { simNodes, simLinks } = useMemo(() => {
    if (!graphData || !graphData.nodes || graphData.nodes.length === 0) {
      return { simNodes: [], simLinks: [] };
    }

    const width = 800;
    const height = 480;

    const nodes = graphData.nodes.map((d) => ({
      ...d,
      r: Math.max(14, Math.min(32, Math.log10(d.volume + 1) * 8 + 10)),
    }));

    const nodeIndexMap = new Map();
    nodes.forEach((n) => nodeIndexMap.set(n.id, n));

    const validLinks = graphData.links
      .filter((l) => nodeIndexMap.has(l.source) && nodeIndexMap.has(l.target))
      .map((l) => ({ ...l }));

    const sim = forceSimulation(nodes)
      .force(
        "link",
        forceLink(validLinks)
          .id((d) => d.id)
          .distance(150)
      )
      .force("charge", forceManyBody().strength(-380))
      .force("center", forceCenter(width / 2, height / 2))
      .force(
        "collide",
        forceCollide().radius((d) => d.r + 14)
      )
      .stop();

    for (let i = 0; i < 280; ++i) sim.tick();

    nodes.forEach((n) => {
      n.x = Math.max(n.r + 20, Math.min(width - n.r - 20, n.x));
      n.y = Math.max(n.r + 20, Math.min(height - n.r - 20, n.y));
    });

    return { simNodes: nodes, simLinks: validLinks };
  }, [graphData]);

  // Zoom controls
  const handleZoomIn = () => setTransform((t) => ({ ...t, k: Math.min(2.8, t.k * 1.25) }));
  const handleZoomOut = () => setTransform((t) => ({ ...t, k: Math.max(0.45, t.k / 1.25) }));
  const handleResetZoom = () => setTransform({ x: 0, y: 0, k: 1 });

  // Pan interactions
  const handleMouseDown = (e) => {
    if (e.button !== 0) return; // Only primary mouse button
    setIsPanning(true);
    setPanStart({ x: e.clientX - transform.x, y: e.clientY - transform.y });
  };

  const handleMouseMove = (e) => {
    if (!isPanning) return;
    setTransform((t) => ({
      ...t,
      x: e.clientX - panStart.x,
      y: e.clientY - panStart.y,
    }));
  };

  const handleMouseUp = () => setIsPanning(false);

  // Wheel zoom
  const handleWheel = (e) => {
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.1 : 0.9;
    setTransform((t) => ({
      ...t,
      k: Math.max(0.45, Math.min(2.8, t.k * factor)),
    }));
  };

  // Active node (either hovered or clicked)
  const activeNode = hoveredNode || selectedNode;

  // Active node's connected links
  const activeConnectedLinks = useMemo(() => {
    if (!activeNode || simLinks.length === 0) return [];
    return simLinks.filter((l) => {
      const sId = typeof l.source === "object" ? l.source.id : l.source;
      const tId = typeof l.target === "object" ? l.target.id : l.target;
      return sId === activeNode.id || tId === activeNode.id;
    });
  }, [activeNode, simLinks]);

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <div style={styles.titleGroup}>
          <div style={styles.iconBox}>
            <Share2 size={20} color="#a855f7" />
          </div>
          <div>
            <h3 style={styles.title}>Bilateral Trade Network Graph (D3 Force Simulation)</h3>
            <p style={styles.subtitle}>
              Interactive topological physics model of directed bilateral merchandise flows & sovereign balances
            </p>
          </div>
        </div>

        {/* Filter & Toolbar Controls */}
        <div style={styles.controlsRow}>
          <div style={styles.controlItem}>
            <span style={styles.controlLabel}>Year:</span>
            <select
              value={year}
              onChange={(e) => setYear(Number(e.target.value))}
              style={styles.select}
            >
              {[2025, 2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
          </div>

          <div style={styles.controlItem}>
            <span style={styles.controlLabel}>Bloc:</span>
            <select
              value={group}
              onChange={(e) => setGroup(e.target.value)}
              style={styles.select}
            >
              <option value="all">Global Top Network</option>
              <option value="g20">G20 Major Economies</option>
              <option value="brics">BRICS Bloc</option>
            </select>
          </div>

          <div style={styles.controlItem}>
            <span style={styles.controlLabel}>Min Flow:</span>
            <select
              value={minVolume}
              onChange={(e) => setMinVolume(Number(e.target.value))}
              style={styles.select}
            >
              <option value={1.0}>≥ $1.0B</option>
              <option value={2.0}>≥ $2.0B</option>
              <option value={5.0}>≥ $5.0B</option>
              <option value={10.0}>≥ $10.0B</option>
            </select>
          </div>

          {/* Zoom Buttons */}
          <div style={styles.zoomButtonsGroup}>
            <button onClick={handleZoomIn} style={styles.toolBtn} title="Zoom In">
              <ZoomIn size={14} />
            </button>
            <button onClick={handleZoomOut} style={styles.toolBtn} title="Zoom Out">
              <ZoomOut size={14} />
            </button>
            <button onClick={handleResetZoom} style={styles.toolBtn} title="Reset View">
              <RotateCcw size={14} />
            </button>
          </div>
        </div>
      </div>

      {/* Graph Visual Canvas */}
      <div
        style={styles.canvasContainer}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
        onWheel={handleWheel}
      >
        {loading ? (
          <div style={styles.loadingBox}>Simulating topological network equilibrium...</div>
        ) : simNodes.length > 0 ? (
          <div style={styles.svgWrapper}>
            <svg ref={svgRef} viewBox="0 0 800 480" style={styles.svg}>
              <defs>
                <marker
                  id="arrow-normal"
                  viewBox="0 0 10 10"
                  refX="22"
                  refY="5"
                  markerWidth="5"
                  markerHeight="5"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#64748b" />
                </marker>
                <marker
                  id="arrow-active"
                  viewBox="0 0 10 10"
                  refX="24"
                  refY="5"
                  markerWidth="6"
                  markerHeight="6"
                  orient="auto-start-reverse"
                >
                  <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#38bdf8" />
                </marker>
              </defs>

              {/* Transform Group for Zoom & Pan */}
              <g transform={`translate(${transform.x}, ${transform.y}) scale(${transform.k})`}>
                {/* Render Directed Links */}
                {simLinks.map((link, idx) => {
                  const s = typeof link.source === "object" ? link.source : simNodes.find((n) => n.id === link.source);
                  const t = typeof link.target === "object" ? link.target : simNodes.find((n) => n.id === link.target);
                  if (!s || !t) return null;

                  const isConnected =
                    activeNode && (activeNode.id === s.id || activeNode.id === t.id);

                  const strokeColor = isConnected
                    ? activeNode.id === s.id
                      ? "#38bdf8" // Outgoing from active
                      : "#a855f7" // Incoming to active
                    : "#334155";

                  return (
                    <line
                      key={`link-${idx}`}
                      x1={s.x}
                      y1={s.y}
                      x2={t.x}
                      y2={t.y}
                      stroke={strokeColor}
                      strokeWidth={isConnected ? Math.min(6, Math.max(2, link.value / 15)) : Math.min(3, Math.max(1, link.value / 35))}
                      strokeOpacity={isConnected ? 0.95 : 0.35}
                      markerEnd={isConnected ? "url(#arrow-active)" : "url(#arrow-normal)"}
                    />
                  );
                })}

                {/* Render Nodes */}
                {simNodes.map((node) => {
                  const isHovered = hoveredNode && hoveredNode.id === node.id;
                  const isSelected = selectedNode && selectedNode.id === node.id;
                  const isHighlighted = isHovered || isSelected;

                  const nodeColor =
                    node.status === "surplus"
                      ? "#10b981"
                      : node.status === "deficit"
                      ? "#ef4444"
                      : "#38bdf8";

                  return (
                    <g
                      key={`node-${node.id}`}
                      transform={`translate(${node.x}, ${node.y})`}
                      style={{ cursor: "pointer" }}
                      onMouseEnter={() => setHoveredNode(node)}
                      onMouseLeave={() => setHoveredNode(null)}
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedNode(selectedNode?.id === node.id ? null : node);
                      }}
                    >
                      <circle
                        r={node.r}
                        fill={nodeColor}
                        fillOpacity={isHighlighted ? 0.95 : 0.75}
                        stroke={isHighlighted ? "#ffffff" : nodeColor}
                        strokeWidth={isHighlighted ? 3 : 1.5}
                      />
                      <text
                        textAnchor="middle"
                        dy=".35em"
                        fill="#ffffff"
                        fontSize={node.r > 18 ? 12 : 10}
                        fontWeight={700}
                        pointerEvents="none"
                      >
                        {node.id}
                      </text>
                    </g>
                  );
                })}
              </g>
            </svg>

            {/* Hint Overlay */}
            <div style={styles.hintTag}>
              <Move size={11} />
              <span>Click & drag to pan • Scroll to zoom • Click node to pin details</span>
            </div>

            {/* Active Node Detail Card */}
            {activeNode && (
              <div style={styles.hoverCard}>
                <div style={styles.hoverTitleRow}>
                  <span style={styles.hoverCountry}>{activeNode.name} ({activeNode.id})</span>
                  <span
                    style={{
                      ...styles.hoverBadge,
                      backgroundColor: activeNode.status === "surplus" ? "#10b98125" : "#ef444425",
                      color: activeNode.status === "surplus" ? "#10b981" : "#ef4444",
                    }}
                  >
                    {activeNode.status === "surplus" ? "Trade Surplus" : "Trade Deficit"}
                  </span>
                </div>
                <div style={styles.hoverStatsRow}>
                  <div>
                    <span style={styles.hoverLabel}>Total Volume</span>
                    <span style={styles.hoverVal}>${activeNode.volume}B</span>
                  </div>
                  <div>
                    <span style={styles.hoverLabel}>Net Balance</span>
                    <span
                      style={{
                        ...styles.hoverVal,
                        color: activeNode.balance >= 0 ? "#10b981" : "#ef4444",
                      }}
                    >
                      {activeNode.balance >= 0 ? `+$${activeNode.balance}B` : `-$${Math.abs(activeNode.balance)}B`}
                    </span>
                  </div>
                  <div>
                    <span style={styles.hoverLabel}>Corridors</span>
                    <span style={styles.hoverVal}>{activeConnectedLinks.length} Active</span>
                  </div>
                </div>

                {/* Top Connected Flows list */}
                {activeConnectedLinks.length > 0 && (
                  <div style={styles.corridorList}>
                    <span style={styles.corridorHeader}>Connected Bilateral Corridors:</span>
                    {activeConnectedLinks.slice(0, 4).map((l, idx) => {
                      const sId = typeof l.source === "object" ? l.source.id : l.source;
                      const tId = typeof l.target === "object" ? l.target.id : l.target;
                      const isOut = sId === activeNode.id;
                      return (
                        <div key={`corr-${idx}`} style={styles.corridorRow}>
                          <span style={{ color: isOut ? "#38bdf8" : "#a855f7" }}>
                            {isOut ? `→ Export to ${tId}` : `← Import from ${sId}`}
                          </span>
                          <span style={{ fontWeight: 600 }}>${l.value}B</span>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
          </div>
        ) : (
          <div style={styles.loadingBox}>
            {graphData?.message || "No verified bilateral flows matching threshold."}
          </div>
        )}
      </div>
    </div>
  );
};

const styles = {
  card: {
    backgroundColor: "#1e293b",
    borderRadius: 12,
    padding: "20px",
    marginBottom: "24px",
    border: "1px solid #334155",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "16px",
    flexWrap: "wrap",
    gap: "12px",
  },
  titleGroup: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  iconBox: {
    width: 38,
    height: 38,
    borderRadius: 8,
    backgroundColor: "rgba(168, 85, 247, 0.15)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    fontSize: "16px",
    fontWeight: 600,
    color: "#f8fafc",
    margin: 0,
  },
  subtitle: {
    fontSize: "12px",
    color: "#94a3b8",
    margin: "2px 0 0 0",
  },
  controlsRow: {
    display: "flex",
    gap: "10px",
    alignItems: "center",
    flexWrap: "wrap",
  },
  controlItem: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  controlLabel: {
    fontSize: "12px",
    color: "#94a3b8",
    fontWeight: 500,
  },
  select: {
    backgroundColor: "#0f172a",
    color: "#f8fafc",
    border: "1px solid #334155",
    borderRadius: 6,
    padding: "5px 10px",
    fontSize: "12px",
  },
  zoomButtonsGroup: {
    display: "flex",
    gap: "4px",
    marginLeft: "4px",
  },
  toolBtn: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    width: 28,
    height: 28,
    borderRadius: 6,
    backgroundColor: "#0f172a",
    color: "#94a3b8",
    border: "1px solid #334155",
    cursor: "pointer",
  },
  canvasContainer: {
    position: "relative",
    backgroundColor: "#0f172a",
    borderRadius: 10,
    border: "1px solid #334155",
    overflow: "hidden",
    cursor: "grab",
    userSelect: "none",
  },
  svgWrapper: {
    width: "100%",
    height: "480px",
    position: "relative",
  },
  svg: {
    width: "100%",
    height: "100%",
  },
  hintTag: {
    position: "absolute",
    bottom: "10px",
    left: "14px",
    display: "flex",
    alignItems: "center",
    gap: "5px",
    backgroundColor: "rgba(15, 23, 42, 0.8)",
    padding: "4px 8px",
    borderRadius: 4,
    color: "#64748b",
    fontSize: "10px",
    pointerEvents: "none",
  },
  hoverCard: {
    position: "absolute",
    top: "14px",
    right: "14px",
    backgroundColor: "rgba(30, 41, 59, 0.96)",
    backdropFilter: "blur(6px)",
    borderRadius: 10,
    padding: "14px 16px",
    border: "1px solid #475569",
    width: "280px",
    boxShadow: "0 8px 24px rgba(0,0,0,0.4)",
    pointerEvents: "auto",
  },
  hoverTitleRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "10px",
    gap: "8px",
  },
  hoverCountry: {
    fontSize: "13px",
    fontWeight: 700,
    color: "#f8fafc",
  },
  hoverBadge: {
    fontSize: "10px",
    fontWeight: 700,
    padding: "2px 8px",
    borderRadius: 4,
  },
  hoverStatsRow: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr 1fr",
    gap: "6px",
    marginBottom: "10px",
    paddingBottom: "8px",
    borderBottom: "1px solid #334155",
  },
  hoverLabel: {
    fontSize: "10px",
    color: "#94a3b8",
    display: "block",
  },
  hoverVal: {
    fontSize: "12px",
    fontWeight: 700,
    color: "#f8fafc",
  },
  corridorList: {
    display: "flex",
    flexDirection: "column",
    gap: "4px",
  },
  corridorHeader: {
    fontSize: "10px",
    color: "#94a3b8",
    fontWeight: 600,
    textTransform: "uppercase",
    marginBottom: "2px",
  },
  corridorRow: {
    display: "flex",
    justifyContent: "space-between",
    fontSize: "11px",
    color: "#cbd5e1",
    padding: "2px 0",
  },
  loadingBox: {
    height: "480px",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    color: "#94a3b8",
    fontSize: "13px",
  },
};
