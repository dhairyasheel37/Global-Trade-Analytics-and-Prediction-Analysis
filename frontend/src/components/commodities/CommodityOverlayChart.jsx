import React, { useState, useEffect, useCallback } from "react";
import api from "../../api/client";
import {
  Activity,
  Flame,
  Wheat,
  Boxes,
  Coins,
  CheckCircle2,
  Download,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from "recharts";

export const CommodityOverlayChart = ({ defaultReporter = "USA", defaultFlow = "X" }) => {
  const [overrideReporter] = useState(null);
  const [overrideFlow, setFlow] = useState(null);
  const reporter = overrideReporter ?? defaultReporter;
  const flow = overrideFlow ?? defaultFlow;
  const [commodity, setCommodity] = useState("crude_oil");
  const [useIndex, setUseIndex] = useState(true);
  const [startYear, setStartYear] = useState(2014);
  const [endYear, setEndYear] = useState(2025);
  const [loading, setLoading] = useState(false);
  const [syncing, setSyncing] = useState(false);
  const [data, setData] = useState(null);

  const fetchCorrelation = useCallback(() => {
    let cancelled = false;
    api
      .get("/commodities/correlation", {
        params: {
          reporter,
          flow,
          commodity,
          start_year: startYear,
          end_year: endYear,
        },
      })
      .then((res) => {
        if (!cancelled) setData(res.data);
      })
      .catch((err) => {
        console.error("Failed to load commodity correlation data:", err);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [reporter, flow, commodity, startYear, endYear]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await api.post("/commodities/sync");
      fetchCorrelation();
    } catch (err) {
      console.error("Failed to sync commodity benchmarks:", err);
    } finally {
      setSyncing(false);
    }
  };

  const handleExportCSV = () => {
    if (!data || !data.timeline) return;
    const headers = ["Year", `${reporter}_Trade_Value_B`, "Commodity_Spot_Price", "Commodity_Index_Base_2014"];
    const rows = data.timeline.map((t) => [
      t.year,
      t.trade_value_b !== null ? t.trade_value_b : "",
      t.commodity_price,
      t.commodity_index,
    ]);
    const csvContent = "data:text/csv;charset=utf-8," + [headers.join(","), ...rows.map((e) => e.join(","))].join("\n");
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement("a");
    link.setAttribute("href", encodedUri);
    link.setAttribute("download", `commodity_overlay_${reporter}_${commodity}_${startYear}_${endYear}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  useEffect(() => {
    return fetchCorrelation();
  }, [fetchCorrelation]);

  const benchmarkCards = [
    {
      id: "crude_oil",
      name: "Crude Oil (Brent)",
      bellwether: "Energy sector bellwether",
      unit: "USD / bbl",
      icon: Flame,
      color: "#f59e0b",
      category: "Energy",
    },
    {
      id: "wheat",
      name: "Wheat (US HRW)",
      bellwether: "Agricultural & food security bellwether",
      unit: "USD / metric ton",
      icon: Wheat,
      color: "#10b981",
      category: "Agriculture",
    },
    {
      id: "copper",
      name: "Copper (LME Grade A)",
      bellwether: "Industrial activity & electronics bellwether",
      unit: "USD / metric ton",
      icon: Boxes,
      color: "#38bdf8",
      category: "Metals & Minerals",
    },
    {
      id: "gold",
      name: "Gold",
      bellwether: "Safe-haven reserve & financial stress bellwether",
      unit: "USD / troy oz",
      icon: Coins,
      color: "#eab308",
      category: "Precious Metals",
    },
  ];

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <div style={styles.titleGroup}>
          <div style={styles.iconBox}>
            <Activity size={22} color="#38bdf8" />
          </div>
          <div>
            <h3 style={styles.title}>Global Commodity Price Index Overlay</h3>
            <p style={styles.subtitle}>
              Macroeconomic co-movement between {reporter} {flow === "X" ? "Exports" : "Imports"} and World Bank physical commodity benchmarks (2014–2025)
            </p>
          </div>
        </div>

        {/* Flow & Metric Mode Toggles */}
        <div style={styles.controlsRow}>
          <div style={styles.controlItem}>
            <span style={styles.controlLabel}>Flow:</span>
            <select
              value={flow}
              onChange={(e) => setFlow(e.target.value)}
              style={styles.select}
            >
              <option value="X">Exports (X)</option>
              <option value="M">Imports (M)</option>
            </select>
          </div>

          <div style={styles.controlItem}>
            <span style={styles.controlLabel}>Range:</span>
            <select
              value={startYear}
              onChange={(e) => setStartYear(Number(e.target.value))}
              style={styles.select}
            >
              {[2014, 2015, 2016, 2017, 2018, 2019, 2020].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
            <span style={{ color: "#64748b", fontSize: "12px" }}>to</span>
            <select
              value={endYear}
              onChange={(e) => setEndYear(Number(e.target.value))}
              style={styles.select}
            >
              {[2020, 2021, 2022, 2023, 2024, 2025].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
          </div>

          <div style={styles.controlItem}>
            <span style={styles.controlLabel}>Metric Mode:</span>
            <button
              onClick={() => setUseIndex(!useIndex)}
              style={{
                ...styles.toggleBtn,
                backgroundColor: useIndex ? "#0284c7" : "#334155",
              }}
            >
              {useIndex ? "Index (Base 2014=100)" : "Spot Price"}
            </button>
          </div>

          <button
            onClick={handleExportCSV}
            style={styles.actionBtn}
            title="Download CSV"
          >
            <Download size={14} />
            <span>CSV</span>
          </button>

          <button
            onClick={handleSync}
            disabled={syncing}
            style={{
              ...styles.actionBtn,
              backgroundColor: syncing ? "#334155" : "rgba(56, 189, 248, 0.15)",
              color: "#38bdf8",
              borderColor: "rgba(56, 189, 248, 0.3)",
            }}
            title="Sync World Bank Benchmarks"
          >
            <RefreshCw size={14} className={syncing ? "animate-spin" : ""} />
            <span>{syncing ? "Syncing..." : "Sync DB"}</span>
          </button>
        </div>
      </div>

      {/* Prominent 4 Benchmark Commodities Selection Cards */}
      <div style={styles.benchmarkGrid}>
        {benchmarkCards.map((bench) => {
          const isSelected = commodity === bench.id;
          const IconComp = bench.icon;
          return (
            <div
              key={bench.id}
              onClick={() => setCommodity(bench.id)}
              style={{
                ...styles.benchmarkCard,
                borderColor: isSelected ? bench.color : "#334155",
                backgroundColor: isSelected ? "rgba(30, 41, 59, 0.95)" : "#0f172a",
                boxShadow: isSelected ? `0 0 0 1px ${bench.color}, 0 4px 12px rgba(0,0,0,0.3)` : "none",
              }}
            >
              <div style={styles.benchmarkCardHeader}>
                <div style={styles.benchmarkCardTitleRow}>
                  <div style={{ ...styles.benchmarkIconWrap, backgroundColor: `${bench.color}20` }}>
                    <IconComp size={16} color={bench.color} />
                  </div>
                  <div>
                    <span style={styles.benchmarkName}>{bench.name}</span>
                    <span style={styles.benchmarkCategory}>{bench.category}</span>
                  </div>
                </div>
                {isSelected && <CheckCircle2 size={16} color={bench.color} />}
              </div>

              <div style={styles.bellwetherText}>{bench.bellwether}</div>
              <div style={styles.benchmarkUnitTag}>Unit: {bench.unit}</div>
            </div>
          );
        })}
      </div>

      {/* Correlation Scorecard */}
      {data && (
        <div style={styles.metricGrid}>
          <div style={styles.metricCard}>
            <span style={styles.metricLabel}>Pearson Correlation (r)</span>
            <span
              style={{
                ...styles.metricValue,
                color: data.pearson_r >= 0 ? "#10b981" : "#ef4444",
              }}
            >
              {data.pearson_r > 0 ? `+${data.pearson_r}` : data.pearson_r}
            </span>
            <span style={styles.metricSub}>{data.correlation_strength}</span>
          </div>

          <div style={styles.metricCard}>
            <span style={styles.metricLabel}>Spearman Rank (ρ)</span>
            <span
              style={{
                ...styles.metricValue,
                color: data.spearman_rho >= 0 ? "#38bdf8" : "#f59e0b",
              }}
            >
              {data.spearman_rho > 0 ? `+${data.spearman_rho}` : data.spearman_rho}
            </span>
            <span style={styles.metricSub}>Monotonic Rank Co-movement</span>
          </div>

          <div style={styles.metricCardWide}>
            <span style={styles.metricLabel}>Econometric Takeaway</span>
            <p style={styles.narrativeText}>{data.narrative}</p>
          </div>
        </div>
      )}

      {/* Dual Axis Chart */}
      <div style={styles.chartWrapper}>
        {loading ? (
          <div style={styles.loadingBox}>Synchronizing commodity benchmarks...</div>
        ) : data && data.timeline ? (
          <ResponsiveContainer width="100%" height={320}>
            <LineChart
              data={data.timeline}
              margin={{ top: 20, right: 30, left: 10, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
              <XAxis dataKey="year" stroke="#94a3b8" />
              <YAxis
                yAxisId="left"
                stroke="#38bdf8"
                tickFormatter={(v) => `$${v}B`}
                label={{
                  value: `${data.reporter} Trade Value ($B)`,
                  angle: -90,
                  position: "insideLeft",
                  fill: "#38bdf8",
                  style: { textAnchor: "middle", fontSize: 12 },
                }}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                stroke="#f59e0b"
                tickFormatter={(v) => (useIndex ? `${v}` : `$${v}`)}
                label={{
                  value: useIndex ? "Commodity Index (2014=100)" : `${data.unit}`,
                  angle: 90,
                  position: "insideRight",
                  fill: "#f59e0b",
                  style: { textAnchor: "middle", fontSize: 12 },
                }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: 8,
                }}
                formatter={(val, name) => {
                  if (name === "Trade Value") return [`$${val} Billion`, name];
                  if (name === "Commodity Price") return [`$${val} (${data.unit})`, name];
                  return [`${val} pts`, name];
                }}
              />
              <Legend />
              <Line
                yAxisId="left"
                type="monotone"
                dataKey="trade_value_b"
                name="Trade Value"
                stroke="#38bdf8"
                strokeWidth={3}
                dot={{ r: 4, fill: "#38bdf8" }}
              />
              <Line
                yAxisId="right"
                type="monotone"
                dataKey={useIndex ? "commodity_index" : "commodity_price"}
                name={useIndex ? "Commodity Index" : "Commodity Price"}
                stroke="#f59e0b"
                strokeWidth={2}
                strokeDasharray="4 4"
                dot={{ r: 4, fill: "#f59e0b" }}
              />
            </LineChart>
          </ResponsiveContainer>
        ) : null}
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
    flexWrap: "wrap",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "16px",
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
    backgroundColor: "rgba(56, 189, 248, 0.15)",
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
    gap: "12px",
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
  },
  select: {
    backgroundColor: "#0f172a",
    color: "#f8fafc",
    border: "1px solid #334155",
    borderRadius: 6,
    padding: "5px 10px",
    fontSize: "12px",
  },
  toggleBtn: {
    color: "#ffffff",
    border: "none",
    borderRadius: 6,
    padding: "5px 12px",
    fontSize: "11px",
    cursor: "pointer",
    fontWeight: 500,
  },
  actionBtn: {
    display: "flex",
    alignItems: "center",
    gap: "5px",
    backgroundColor: "#0f172a",
    color: "#f8fafc",
    border: "1px solid #334155",
    borderRadius: 6,
    padding: "5px 10px",
    fontSize: "11px",
    cursor: "pointer",
    fontWeight: 500,
  },
  benchmarkGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
    gap: "12px",
    marginBottom: "16px",
  },
  benchmarkCard: {
    borderRadius: 10,
    padding: "12px 14px",
    border: "1px solid #334155",
    cursor: "pointer",
    transition: "all 0.2s ease",
    display: "flex",
    flexDirection: "column",
    gap: "6px",
  },
  benchmarkCardHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
  },
  benchmarkCardTitleRow: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
  },
  benchmarkIconWrap: {
    width: 28,
    height: 28,
    borderRadius: 6,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  benchmarkName: {
    fontSize: "13px",
    fontWeight: 700,
    color: "#f8fafc",
    display: "block",
  },
  benchmarkCategory: {
    fontSize: "10px",
    color: "#94a3b8",
    textTransform: "uppercase",
    letterSpacing: "0.5px",
  },
  bellwetherText: {
    fontSize: "11px",
    color: "#cbd5e1",
    lineHeight: "1.3",
  },
  benchmarkUnitTag: {
    fontSize: "10px",
    color: "#94a3b8",
    marginTop: "2px",
    fontWeight: 500,
  },
  metricGrid: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr 2fr",
    gap: "12px",
    marginBottom: "16px",
  },
  metricCard: {
    backgroundColor: "#0f172a",
    borderRadius: 8,
    padding: "12px",
    border: "1px solid #334155",
    display: "flex",
    flexDirection: "column",
  },
  metricCardWide: {
    backgroundColor: "#0f172a",
    borderRadius: 8,
    padding: "12px",
    border: "1px solid #334155",
    display: "flex",
    flexDirection: "column",
    justifyContent: "center",
  },
  metricLabel: {
    fontSize: "11px",
    color: "#94a3b8",
    textTransform: "uppercase",
    letterSpacing: "0.5px",
    marginBottom: "4px",
  },
  metricValue: {
    fontSize: "20px",
    fontWeight: 700,
  },
  metricSub: {
    fontSize: "11px",
    color: "#cbd5e1",
    marginTop: "2px",
  },
  narrativeText: {
    fontSize: "12px",
    color: "#e2e8f0",
    margin: 0,
    lineHeight: "1.4",
  },
  chartWrapper: {
    marginTop: "10px",
  },
  loadingBox: {
    height: 300,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    color: "#94a3b8",
    fontSize: "14px",
  },
};
