import React, { useState, useEffect } from "react";
import api from "../../api/client";
import { ShieldAlert, Users, TrendingUp } from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip } from "recharts";

export const TradeConcentrationRiskCard = ({ reporter = "USA", year = 2024 }) => {
  const [overrideYear, setOverrideYear] = useState(null);
  const selectedYear = overrideYear ?? year;
  const [data, setData] = useState(null);
  const [trend, setTrend] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!reporter) return;
    let cancelled = false;
    Promise.all([
      api.get("/economic-metrics/concentration-risk", {
        params: { reporter, year: selectedYear },
      }),
      api.get("/economic-metrics/concentration-risk/trend", {
        params: { reporter, start_year: 2014, end_year: 2024 },
      }),
    ])
      .then(([resRisk, resTrend]) => {
        if (cancelled) return;
        setData(resRisk.data);
        setTrend(resTrend.data.timeline || []);
        setLoading(false);
      })
      .catch((err) => {
        console.error("Failed to load concentration risk:", err);
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [reporter, selectedYear]);

  if (loading && !data) {
    return (
      <div style={styles.card}>
        <div style={styles.loadingBox}>Calculating Trade Concentration Risk Index...</div>
      </div>
    );
  }

  if (!data) return null;

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <div style={styles.titleGroup}>
          <div style={{ ...styles.iconBox, backgroundColor: `${data.risk_color}25` }}>
            <ShieldAlert size={20} color={data.risk_color} />
          </div>
          <div>
            <h3 style={styles.title}>Trade Concentration Risk Index (TCRI)</h3>
            <p style={styles.subtitle}>
              Bilateral geographic trade partner dependency and counterparty vulnerability for {data.reporter_name}
            </p>
          </div>
        </div>

        <div style={styles.headerActions}>
          {/* Year Selector */}
          <div style={styles.yearSelectGroup}>
            <span style={styles.yearLabel}>Target Year:</span>
            <select
              value={selectedYear}
              onChange={(e) => {
                setLoading(true);
                setOverrideYear(Number(e.target.value));
              }}
              style={styles.yearSelect}
            >
              {[2024, 2023, 2022, 2021, 2020, 2019, 2018, 2017, 2016, 2015, 2014].map((y) => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
          </div>

          <div style={{ ...styles.badge, backgroundColor: `${data.risk_color}20`, borderColor: data.risk_color }}>
            <span style={{ color: data.risk_color, fontWeight: 700, fontSize: "14px" }}>
              {data.is_bilateral_available === false ? "N/A" : `${data.tcri_score} / 100`}
            </span>
            <span style={{ color: data.risk_color, fontSize: "11px", fontWeight: 600 }}>
              {data.risk_tier}
            </span>
          </div>
        </div>
      </div>

      <p style={styles.descriptionText}>{data.tier_description}</p>

      {data.is_bilateral_available === false ? (
        <div
          style={{
            padding: "16px",
            borderRadius: 8,
            backgroundColor: "#0f172a",
            border: "1px solid #334155",
            color: "#94a3b8",
            fontSize: "13px",
            marginBottom: "16px",
          }}
        >
          No bilateral partner records are available for <strong>{data.reporter_name}</strong> in{" "}
          <strong>{data.year}</strong> (World W00 aggregate only). HHI and CR ratios are not fabricated.
        </div>
      ) : (
        <div style={styles.grid}>
          <div style={styles.statBox}>
            <div style={styles.statLabelRow}>
              <Users size={14} color="#38bdf8" />
              <span style={styles.statLabel}>Export Partner HHI</span>
            </div>
            <span style={styles.statVal}>{data.partner_hhi}</span>
            <span style={styles.statSub}>
              Top-1 Destination: <strong>{data.cr1_partner}%</strong> • Top-3: <strong>{data.cr3_partner}%</strong>
            </span>
          </div>

          <div style={styles.statBox}>
            <div style={styles.statLabelRow}>
              <Users size={14} color="#10b981" />
              <span style={styles.statLabel}>Import Partner HHI</span>
            </div>
            <span style={styles.statVal}>{data.import_partner_hhi ?? data.partner_hhi}</span>
            <span style={styles.statSub}>
              Top-1 Origin: <strong>{data.import_cr1 ?? data.cr1_partner}%</strong> • Top-3: <strong>{data.import_cr3 ?? data.cr3_partner}%</strong>
            </span>
          </div>
        </div>
      )}

      {/* Historical TCRI Trend Sparkline */}
      {trend && trend.length > 0 && (
        <div style={styles.trendSection}>
          <div style={styles.trendHeader}>
            <div style={styles.trendTitleRow}>
              <TrendingUp size={14} color="#38bdf8" />
              <span style={styles.sectionLabel}>10-Year TCRI Historical Vulnerability Trajectory (2014–2024)</span>
            </div>
            <span style={styles.trendSubtitle}>Composite Vulnerability Score Evolution</span>
          </div>
          <div style={styles.sparklineContainer}>
            <ResponsiveContainer width="100%" height={90}>
              <LineChart data={trend} margin={{ top: 5, right: 15, left: -25, bottom: 0 }}>
                <XAxis dataKey="year" stroke="#64748b" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <YAxis domain={[0, 100]} stroke="#64748b" tick={{ fill: "#94a3b8", fontSize: 10 }} />
                <Tooltip
                  formatter={(val) => [`${val} / 100`, "TCRI Score"]}
                  labelFormatter={(lbl) => `Year: ${lbl}`}
                  contentStyle={styles.customTooltip}
                />
                <Line
                  type="monotone"
                  dataKey="tcri_score"
                  stroke={data.risk_color}
                  strokeWidth={2.5}
                  dot={{ r: 3, fill: data.risk_color }}
                  activeDot={{ r: 5 }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Dual Exposure Grid: Top 5 Export Destinations & Top 5 Import Origins */}
      <div style={styles.exposureGrid}>
        {/* Top 5 Export Partner Exposures */}
        {data.top_partners && data.top_partners.length > 0 && (
          <div style={styles.partnerSection}>
            <span style={styles.sectionLabel}>Top Export Destinations (Bilateral Partners)</span>
            <div style={styles.partnerList}>
              {data.top_partners.map((p, idx) => (
                <div key={p.partner_iso} style={styles.partnerRow}>
                  <div style={styles.partnerInfo}>
                    <span style={styles.partnerRank}>#{idx + 1}</span>
                    <span style={styles.partnerName} title={p.partner_name}>
                      {p.partner_name} ({p.partner_iso})
                    </span>
                  </div>
                  <div style={styles.progressContainer}>
                    <div
                      style={{
                        ...styles.progressBar,
                        width: `${Math.min(100, p.share_pct)}%`,
                        backgroundColor: data.risk_color,
                      }}
                    />
                  </div>
                  <div style={styles.partnerStats}>
                    <span style={styles.partnerPct}>{p.share_pct}%</span>
                    <span style={styles.partnerVal}>${p.value_usd_b}B</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Top 5 Import Partner Origins */}
        {data.top_import_partners && data.top_import_partners.length > 0 && (
          <div style={styles.partnerSection}>
            <span style={styles.sectionLabel}>Top Import Origins (Bilateral Partners)</span>
            <div style={styles.partnerList}>
              {data.top_import_partners.map((ip, idx) => (
                <div key={ip.partner_iso} style={styles.partnerRow}>
                  <div style={styles.partnerInfo}>
                    <span style={styles.partnerRank}>#{idx + 1}</span>
                    <span style={styles.partnerName} title={ip.partner_name}>
                      {ip.partner_name} ({ip.partner_iso})
                    </span>
                  </div>
                  <div style={styles.progressContainer}>
                    <div
                      style={{
                        ...styles.progressBar,
                        width: `${Math.min(100, ip.share_pct)}%`,
                        backgroundColor: "#10b981",
                      }}
                    />
                  </div>
                  <div style={styles.partnerStats}>
                    <span style={styles.partnerPct}>{ip.share_pct}%</span>
                    <span style={styles.partnerVal}>${ip.value_usd_b}B</span>
                  </div>
                </div>
              ))}
            </div>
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
    marginBottom: "12px",
    flexWrap: "wrap",
    gap: "12px",
  },
  titleGroup: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  headerActions: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  yearSelectGroup: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  yearLabel: {
    fontSize: "11px",
    color: "#94a3b8",
  },
  yearSelect: {
    backgroundColor: "#0f172a",
    color: "#f8fafc",
    border: "1px solid #334155",
    borderRadius: 6,
    padding: "4px 8px",
    fontSize: "12px",
  },
  iconBox: {
    width: 38,
    height: 38,
    borderRadius: 8,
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
  badge: {
    display: "flex",
    flexDirection: "column",
    alignItems: "flex-end",
    padding: "4px 12px",
    borderRadius: 8,
    border: "1px solid",
  },
  descriptionText: {
    fontSize: "12px",
    color: "#cbd5e1",
    lineHeight: "1.5",
    margin: "0 0 16px 0",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: "12px",
    marginBottom: "16px",
  },
  statBox: {
    backgroundColor: "#0f172a",
    borderRadius: 8,
    padding: "12px",
    border: "1px solid #334155",
  },
  statLabelRow: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
    marginBottom: "4px",
  },
  statLabel: {
    fontSize: "11px",
    color: "#94a3b8",
    textTransform: "uppercase",
    letterSpacing: "0.5px",
  },
  statVal: {
    fontSize: "20px",
    fontWeight: 700,
    color: "#f8fafc",
    display: "block",
  },
  statSub: {
    fontSize: "11px",
    color: "#94a3b8",
    marginTop: "2px",
    display: "block",
  },
  trendSection: {
    backgroundColor: "#0f172a",
    borderRadius: 8,
    padding: "12px 14px",
    border: "1px solid #334155",
    marginBottom: "16px",
  },
  trendHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: "6px",
  },
  trendTitleRow: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
  },
  trendSubtitle: {
    fontSize: "10px",
    color: "#64748b",
  },
  sparklineContainer: {
    width: "100%",
    height: 90,
  },
  customTooltip: {
    backgroundColor: "#0f172a",
    border: "1px solid #334155",
    borderRadius: 6,
    fontSize: "11px",
    color: "#f8fafc",
  },
  exposureGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
    gap: "14px",
  },
  partnerSection: {
    backgroundColor: "#0f172a",
    borderRadius: 8,
    padding: "12px",
    border: "1px solid #334155",
  },
  sectionLabel: {
    fontSize: "11px",
    color: "#94a3b8",
    textTransform: "uppercase",
    letterSpacing: "0.5px",
    marginBottom: "10px",
    display: "block",
  },
  partnerList: {
    display: "flex",
    flexDirection: "column",
    gap: "8px",
  },
  partnerRow: {
    display: "grid",
    gridTemplateColumns: "150px 1fr 90px",
    alignItems: "center",
    gap: "10px",
  },
  partnerInfo: {
    display: "flex",
    alignItems: "center",
    gap: "6px",
    overflow: "hidden",
  },
  partnerRank: {
    fontSize: "10px",
    fontWeight: 700,
    color: "#64748b",
  },
  partnerName: {
    fontSize: "12px",
    color: "#e2e8f0",
    whiteSpace: "nowrap",
    overflow: "hidden",
    textOverflow: "ellipsis",
  },
  progressContainer: {
    height: "6px",
    backgroundColor: "#1e293b",
    borderRadius: "3px",
    overflow: "hidden",
  },
  progressBar: {
    height: "100%",
    borderRadius: "3px",
    transition: "width 0.4s ease",
  },
  partnerStats: {
    display: "flex",
    justifyContent: "flex-end",
    gap: "8px",
  },
  partnerPct: {
    fontSize: "12px",
    fontWeight: 600,
    color: "#f8fafc",
  },
  partnerVal: {
    fontSize: "11px",
    color: "#94a3b8",
  },
  loadingBox: {
    padding: "30px",
    textAlign: "center",
    color: "#94a3b8",
    fontSize: "13px",
  },
};
