import React, { useState, useEffect } from "react";
import api from "../../api/client";
import { TrendingDown, TrendingUp, Zap } from "lucide-react";

export const HistoricalAnomalyBanner = ({
  reporter = "USA",
  flow = "X",
  onAnomaliesLoaded,
  onSelectAnomaly,
}) => {
  const [data, setData] = useState(null);
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);

  useEffect(() => {
    let cancelled = false;
    if (!reporter) return;
    api
      .get("/trade-analysis/anomalies", {
        params: { reporter, flow, threshold_z: 1.65 },
      })
      .then((res) => {
        if (cancelled) return;
        setData(res.data);
        const anoms = res.data.anomalies || [];
        if (onAnomaliesLoaded) onAnomaliesLoaded(anoms);
        if (anoms.length > 0) {
          setSelectedAnomaly(anoms[0]);
          if (onSelectAnomaly) onSelectAnomaly(anoms[0]);
        }
      })
      .catch((err) => {
        console.error("Failed to fetch historical anomalies:", err);
      });
    return () => {
      cancelled = true;
    };
  }, [reporter, flow, onAnomaliesLoaded, onSelectAnomaly]);

  if (!data || !data.anomalies || data.anomalies.length === 0) return null;

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div style={styles.titleGroup}>
          <div style={styles.iconBox}>
            <Zap size={18} color="#f59e0b" />
          </div>
          <div>
            <h4 style={styles.title}>Historical Shock & Anomaly Detection</h4>
            <p style={styles.subtitle}>
              Statistical YoY Z-score discontinuities mapped to macro economic shocks ({data.reporter} {data.flow_desc})
            </p>
          </div>
        </div>

        {/* Anomaly Year Pills */}
        <div style={styles.pillsRow}>
          {data.anomalies.map((anom) => {
            const isSelected = selectedAnomaly && selectedAnomaly.year === anom.year;
            const isDrop = anom.yoy_pct < 0;
            return (
              <button
                key={anom.year}
                onClick={() => {
                  setSelectedAnomaly(anom);
                  if (onSelectAnomaly) onSelectAnomaly(anom);
                }}
                style={{
                  ...styles.pillBtn,
                  backgroundColor: isSelected ? (isDrop ? "#ef4444" : "#10b981") : "#0f172a",
                  borderColor: isDrop ? "#ef4444" : "#10b981",
                  color: isSelected ? "#ffffff" : (isDrop ? "#f87171" : "#34d399"),
                }}
              >
                {isDrop ? <TrendingDown size={12} /> : <TrendingUp size={12} />}
                <span>
                  {anom.year}: {anom.yoy_pct > 0 ? `+${anom.yoy_pct}%` : `${anom.yoy_pct}%`}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Anomaly Card */}
      {selectedAnomaly && (
        <div style={styles.detailCard}>
          <div style={styles.detailHeader}>
            <div style={styles.detailTitleGroup}>
              <span style={styles.yearTag}>{selectedAnomaly.year}</span>
              <span style={styles.eventTitle}>{selectedAnomaly.event_title}</span>
              <span style={styles.categoryBadge}>{selectedAnomaly.category}</span>
            </div>
            <div style={styles.statsBadge}>
              <span>YoY Change: <strong>{selectedAnomaly.yoy_pct > 0 ? `+${selectedAnomaly.yoy_pct}%` : `${selectedAnomaly.yoy_pct}%`}</strong></span>
              <span> • </span>
              <span>Z-Score: <strong>{selectedAnomaly.z_score}σ</strong></span>
            </div>
          </div>
          <p style={styles.eventDesc}>{selectedAnomaly.description}</p>
        </div>
      )}
    </div>
  );
};

const styles = {
  container: {
    backgroundColor: "#1e293b",
    borderRadius: 10,
    padding: "16px",
    marginBottom: "20px",
    border: "1px solid #334155",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: "12px",
    marginBottom: "12px",
  },
  titleGroup: {
    display: "flex",
    alignItems: "center",
    gap: "10px",
  },
  iconBox: {
    width: 32,
    height: 32,
    borderRadius: 6,
    backgroundColor: "rgba(245, 158, 11, 0.15)",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
  },
  title: {
    fontSize: "14px",
    fontWeight: 600,
    color: "#f8fafc",
    margin: 0,
  },
  subtitle: {
    fontSize: "11px",
    color: "#94a3b8",
    margin: "1px 0 0 0",
  },
  pillsRow: {
    display: "flex",
    gap: "8px",
    flexWrap: "wrap",
  },
  pillBtn: {
    display: "flex",
    alignItems: "center",
    gap: "5px",
    padding: "4px 10px",
    borderRadius: 6,
    fontSize: "11px",
    fontWeight: 600,
    cursor: "pointer",
    border: "1px solid",
    transition: "all 0.2s ease",
  },
  detailCard: {
    backgroundColor: "#0f172a",
    borderRadius: 8,
    padding: "12px 14px",
    border: "1px solid #334155",
  },
  detailHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "6px",
    flexWrap: "wrap",
    gap: "8px",
  },
  detailTitleGroup: {
    display: "flex",
    alignItems: "center",
    gap: "8px",
  },
  yearTag: {
    fontSize: "11px",
    fontWeight: 700,
    backgroundColor: "#334155",
    color: "#f8fafc",
    padding: "2px 6px",
    borderRadius: 4,
  },
  eventTitle: {
    fontSize: "13px",
    fontWeight: 600,
    color: "#f8fafc",
  },
  categoryBadge: {
    fontSize: "10px",
    backgroundColor: "rgba(56, 189, 248, 0.15)",
    color: "#38bdf8",
    padding: "2px 6px",
    borderRadius: 4,
  },
  statsBadge: {
    fontSize: "11px",
    color: "#cbd5e1",
  },
  eventDesc: {
    fontSize: "12px",
    color: "#94a3b8",
    margin: 0,
    lineHeight: "1.4",
  },
};
