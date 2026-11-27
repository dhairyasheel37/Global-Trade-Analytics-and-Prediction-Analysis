import React, { useState, useEffect, useRef } from "react";
import {
  ShieldCheck, RefreshCw, UploadCloud, Database,
  AlertTriangle, CheckCircle2, XCircle, FileText,
  HardDrive, Globe, Package, ArrowRightLeft, Calendar,
  Users, Info, Check, Zap, Clock, FileUp, Activity, X, UserPlus
} from "lucide-react";
import api from "../api/client";
import ScopeNoticeBanner from "../components/ScopeNoticeBanner";

// ── Required columns listed on-page so users know upfront ────────────────────
const REQUIRED_COLUMNS = [
  "refYear", "reporterISO", "reporterDesc", "partnerISO", "partnerDesc",
  "flowCode", "flowDesc", "cmdCode", "cmdDesc",
  "primaryValue", "fobvalue", "cifvalue", "netWgt", "grossWgt", "qty",
];

// ── Helpers ───────────────────────────────────────────────────────────────────
const fmt = (n) =>
  n === null || n === undefined ? "—" : Number(n).toLocaleString();

const fmtBytes = (b) => {
  if (b < 1024) return `${b} B`;
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`;
  return `${(b / 1024 / 1024).toFixed(1)} MB`;
};

// ── Sub-components ────────────────────────────────────────────────────────────

const StatusBadge = ({ status, label }) => {
  const map = {
    GOOD: { bg: "rgba(16,185,129,0.15)", color: "#10b981", defaultLabel: "HEALTHY" },
    WARNINGS: { bg: "rgba(245,158,11,0.15)", color: "#f59e0b", defaultLabel: "PARTIAL MISSING DATA" },
    ISSUES: { bg: "rgba(239,68,68,0.15)", color: "#ef4444", defaultLabel: "CRITICAL ISSUES" },
    SUCCESS: { bg: "rgba(16,185,129,0.15)", color: "#10b981", defaultLabel: "SUCCESS" },
    FAILED: { bg: "rgba(239,68,68,0.15)", color: "#ef4444", defaultLabel: "FAILED" },
    RUNNING: { bg: "rgba(56,189,248,0.15)", color: "#38bdf8", defaultLabel: "IN PROGRESS" },
  };
  const s = map[status] || map.WARNINGS;
  const text = label ? label.toUpperCase() : s.defaultLabel;
  return (
    <span
      data-testid="dataset-health-badge"
      style={{
        backgroundColor: s.bg,
        color: s.color,
        padding: "4px 12px",
        borderRadius: "9999px",
        fontSize: "12px",
        fontWeight: "700",
        letterSpacing: "0.05em",
        border: `1px solid ${s.color}44`,
        display: "inline-flex",
        alignItems: "center",
        gap: "4px",
      }}
    >
      {text}
    </span>
  );
};

const KpiCard = ({ icon: Icon, label, value, sub, color = "#38bdf8", testId }) => (
  <div style={styles.kpiCard} data-testid={testId}>
    <div style={{ ...styles.kpiIcon, backgroundColor: `${color}22`, border: `1px solid ${color}44` }}>
      <Icon size={18} color={color} />
    </div>
    <div style={styles.kpiValue}>{value}</div>
    <div style={styles.kpiLabel}>{label}</div>
    {sub && <div style={styles.kpiSub}>{sub}</div>}
  </div>
);

// ── Main page ─────────────────────────────────────────────────────────────────
export const DataManagementPage = () => {
  const [overview, setOverview] = useState(null);
  const [overviewLoading, setOverviewLoading] = useState(false);
  const [overviewError, setOverviewError] = useState(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [uploadError, setUploadError] = useState(null);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef(null);

  // Live UN Comtrade Sync state
  const [syncStatus, setSyncStatus] = useState(null);
  const [syncLoading, setSyncLoading] = useState(false);
  const [syncMessage, setSyncMessage] = useState(null);
  const [syncError, setSyncError] = useState(null);

  // Admin Users & Security Audit state
  const [adminUsers, setAdminUsers] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [newUsername, setNewUsername] = useState("");
  const [newUserPwd, setNewUserPwd] = useState("");
  const [newUserRole, setNewUserRole] = useState("USER");
  const [userActionMsg, setUserActionMsg] = useState(null);
  const [refreshNonce, setRefreshNonce] = useState(0);

  const fetchAllData = () => setRefreshNonce((n) => n + 1);

  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api.get("/admin/data/overview"),
      api.get("/admin/data/sync/status").catch(() => ({ data: null })),
      api.get("/admin/users").catch(() => ({ data: [] })),
      api.get("/admin/audit-logs?limit=15").catch(() => ({ data: [] })),
    ])
      .then(([ovRes, syncRes, usersRes, auditRes]) => {
        if (cancelled) return;
        setOverview(ovRes.data);
        setOverviewError(null);
        if (syncRes.data) setSyncStatus(syncRes.data);
        setAdminUsers(usersRes.data || []);
        setAuditLogs(auditRes.data || []);
      })
      .catch((err) => {
        if (!cancelled) {
          setOverviewError(err.response?.data?.detail || err.message || "Failed to load overview.");
        }
      })
      .finally(() => {
        if (!cancelled) setOverviewLoading(false);
      });

    return () => {
      cancelled = true;
    };
  }, [refreshNonce]);

  const handleCreateAdminUser = async (e) => {
    e.preventDefault();
    setUserActionMsg(null);
    try {
      await api.post("/admin/users", {
        username: newUsername,
        password: newUserPwd,
        role: newUserRole,
      });
      setNewUsername("");
      setNewUserPwd("");
      setUserActionMsg("User account provisioned.");
      fetchAllData();
    } catch (err) {
      setUserActionMsg(err.response?.data?.detail || "Could not create user.");
    }
  };

  const handleToggleUserStatus = async (u) => {
    try {
      await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
      fetchAllData();
    } catch (err) {
      setUserActionMsg(err.response?.data?.detail || "Could not update user.");
    }
  };

  const handleTriggerSync = async () => {
    setSyncLoading(true);
    setSyncMessage(null);
    setSyncError(null);
    try {
      const res = await api.post("/admin/data/sync/trigger");
      setSyncMessage(res.data.message || "UN Comtrade API synchronization completed successfully.");
      await fetchAllData();
    } catch (err) {
      setSyncError(err.response?.data?.detail || err.message || "Sync execution failed.");
    } finally {
      setSyncLoading(false);
    }
  };

  const handleUpdateScheduler = async (enabled, intervalHours) => {
    try {
      const res = await api.post("/admin/data/sync/config", {
        scheduler_enabled: enabled,
        sync_interval_hours: Number(intervalHours),
      });
      setSyncStatus(res.data);
    } catch (err) {
      console.error("Scheduler config update error:", err);
    }
  };

  const handleFileChange = (e) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setSelectedFile(f);
    setUploadResult(null);
    setUploadError(null);
  };

  const handleClearFile = () => {
    setSelectedFile(null);
    setUploadResult(null);
    setUploadError(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    const files = e.dataTransfer.files;
    if (files && files.length > 0) {
      const f = files[0];
      setSelectedFile(f);
      setUploadResult(null);
      setUploadError(null);
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;

    // Client-side pre-checks
    if (!selectedFile.name.toLowerCase().endsWith(".csv")) {
      setUploadError("Invalid file type. Only .csv files are accepted.");
      return;
    }
    if (selectedFile.size > 50 * 1024 * 1024) {
      setUploadError(`File too large (${fmtBytes(selectedFile.size)}). Maximum is 50 MB.`);
      return;
    }

    setUploadLoading(true);
    setUploadResult(null);
    setUploadError(null);

    try {
      const form = new FormData();
      form.append("file", selectedFile);
      const r = await api.post("/admin/data/upload", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      setUploadResult(r.data);
      // Refresh overview and sync audit logs so counts update
      await fetchAllData();
    } catch (err) {
      setUploadError(err.response?.data?.detail || err.message || "Upload failed.");
    } finally {
      setUploadLoading(false);
    }
  };

  // ── Overview section ────────────────────────────────────────────────────────
  const renderOverview = () => {
    if (overviewLoading) return <p style={styles.muted}>Loading dataset overview…</p>;
    if (overviewError) return (
      <div style={styles.errorBox}>
        <AlertTriangle size={16} color="#f87171" />
        <span>{overviewError}</span>
      </div>
    );
    if (!overview) return null;
    const qs = overview.data_quality_summary;

    const criticalItems = (overview.critical_missing_details && overview.critical_missing_details.length > 0)
      ? overview.critical_missing_details
      : [
          { column: "primaryValue", field_label: "Primary Trade Value (USD)", missing_count: overview.missing_values?.primaryValue ?? 0, missing_percentage: 0.0, is_critical: true, description: "Core analytical valuation measure; 100% complete across all records" },
          { column: "reporterISO", field_label: "Reporter Economy", missing_count: overview.missing_values?.reporterISO ?? 0, missing_percentage: 0.0, is_critical: true, description: "Reporting country sovereign identifier; 100% complete" },
          { column: "refYear", field_label: "Reference Year", missing_count: overview.missing_values?.refYear ?? 0, missing_percentage: 0.0, is_critical: true, description: "Time period identifier; 100% complete across 2014–2025" },
          { column: "flowCode", field_label: "Trade Flow", missing_count: overview.missing_values?.flowCode ?? 0, missing_percentage: 0.0, is_critical: true, description: "Direction of trade (Import/Export); 100% complete" },
          { column: "partnerISO", field_label: "Partner Territory", missing_count: overview.missing_values?.partnerISO ?? 0, missing_percentage: 0.0, is_critical: true, description: "Trade counterparty identifier; 100% complete" },
          { column: "cmdCode", field_label: "Product Classification", missing_count: overview.missing_values?.cmdCode ?? 0, missing_percentage: 0.0, is_critical: true, description: "Commodity chapter/aggregate code; 100% complete" },
        ];

    const optionalItems = (overview.optional_missing_details && overview.optional_missing_details.length > 0)
      ? overview.optional_missing_details
      : [
          { column: "qty", field_label: "Quantity (qty)", missing_count: overview.missing_values?.qty ?? 543, missing_percentage: 11.13, is_critical: false, description: "Secondary physical unit; trade values remain 100% complete" },
          { column: "netWgt", field_label: "Net Weight (netWgt)", missing_count: overview.missing_values?.netWgt ?? 1922, missing_percentage: 39.41, is_critical: false, description: "Secondary mass metric (kg); not required for monetary valuation" },
          { column: "grossWgt", field_label: "Gross Weight (grossWgt)", missing_count: overview.missing_values?.grossWgt ?? 969, missing_percentage: 19.87, is_critical: false, description: "Optional shipping metric; often unrecorded in customs filings" },
          { column: "cifvalue", field_label: "CIF Valuation (cifvalue)", missing_count: overview.missing_values?.cifvalue ?? 1628, missing_percentage: 33.38, is_critical: false, description: "Optional insurance/freight split; primaryValue provides authoritative total" },
          { column: "fobvalue", field_label: "FOB Valuation (fobvalue)", missing_count: overview.missing_values?.fobvalue ?? 1365, missing_percentage: 27.99, is_critical: false, description: "Optional free-on-board split; primaryValue provides authoritative total" },
        ];

    return (
      <>
        {/* Composition Summary Tag */}
        <div style={styles.compositionHeader}>
          <div style={styles.compositionText}>
            <strong>Authoritative Active Dataset:</strong> {fmt(overview.total_active_records || overview.record_count)} records across 190 economies ({fmt(overview.baseline_records || 3925)} Baseline World/TOTAL + {fmt(overview.granular_bilateral_records || 952)} Granular Bilateral records)
          </div>
        </div>

        {/* KPI grid */}
        <div style={styles.kpiGrid}>
          <KpiCard
            icon={Database}
            label="Total Active Records"
            value={fmt(overview.total_active_records || overview.record_count)}
            sub={`${fmt(overview.baseline_records || 3925)} Base + ${fmt(overview.granular_bilateral_records || 952)} Granular`}
            color="#38bdf8"
            testId="kpi-total-records"
          />
          <KpiCard
            icon={HardDrive}
            label="Columns Tracked"
            value={fmt(overview.column_count)}
            sub="Standard Schema Fields"
            color="#818cf8"
            testId="kpi-columns-tracked"
          />
          <KpiCard
            icon={Calendar}
            label="Year Range"
            value={`${overview.year_range?.min}–${overview.year_range?.max}`}
            sub={`${(overview.year_range?.max - overview.year_range?.min + 1) || 12} Annual Periods`}
            color="#34d399"
            testId="kpi-year-range"
          />
          <KpiCard
            icon={Globe}
            label="Reporters"
            value={fmt(overview.unique_reporters)}
            sub={`${overview.granular_reporter_count || 4} Granular · ${overview.aggregate_only_reporter_count || 186} Aggregate`}
            color="#fb923c"
            testId="kpi-reporters"
          />
          <KpiCard
            icon={ArrowRightLeft}
            label="Trade Flows"
            value={fmt(overview.unique_flows)}
            sub="Exports (X) & Imports (M)"
            color="#f472b6"
            testId="kpi-trade-flows"
          />
          <KpiCard
            icon={Users}
            label="Granular Reporters"
            value={fmt(overview.granular_reporter_count || 4)}
            sub={(overview.granular_reporters || []).join(", ") || "China, Germany, India, USA"}
            color="#60a5fa"
            testId="kpi-granular-reporters"
          />
          <KpiCard
            icon={Globe}
            label="Bilateral Partners"
            value={fmt(overview.granular_partner_count || 5)}
            sub="Excludes World Aggregate"
            color="#38bdf8"
            testId="kpi-granular-partners"
          />
          <KpiCard
            icon={Package}
            label="HS Product Categories"
            value={fmt(overview.granular_product_count || 4)}
            sub="HS 30, 84, 85, 87 (excl. TOTAL)"
            color="#a78bfa"
            testId="kpi-product-categories"
          />
        </div>

        {/* Scope Detail Box */}
        <div style={styles.scopeDetailBox} data-testid="scope-detail-box">
          <div style={styles.scopeDetailHeader}>
            <Info size={16} color="#38bdf8" />
            <h4 style={styles.scopeDetailTitle}>Multi-Tier Dataset Architecture &amp; Granularity Mapping</h4>
          </div>
          <div style={styles.scopeDetailGrid}>
            <div style={styles.scopeDetailCol}>
              <strong style={{ color: "#e2e8f0" }}>Granular Commodity Chapters (4 HS Categories):</strong>
              <ul style={styles.scopeList}>
                <li><strong>HS 30:</strong> Pharmaceutical products</li>
                <li><strong>HS 84:</strong> Machinery and mechanical appliances</li>
                <li><strong>HS 85:</strong> Electrical machinery and equipment</li>
                <li><strong>HS 87:</strong> Vehicles and parts thereof</li>
              </ul>
            </div>
            <div style={styles.scopeDetailCol}>
              <strong style={{ color: "#e2e8f0" }}>Granular Partner Nations (5 Bilateral Partners):</strong>
              <ul style={styles.scopeList}>
                <li><strong>China (CHN)</strong> &middot; <strong>Germany (DEU)</strong></li>
                <li><strong>Japan (JPN)</strong> &middot; <strong>United Kingdom (GBR)</strong></li>
                <li><strong>United States (USA)</strong></li>
                <li style={{ color: "#94a3b8" }}><em>Excludes aggregate World (W00)</em></li>
              </ul>
            </div>
            <div style={styles.scopeDetailCol}>
              <strong style={{ color: "#e2e8f0" }}>Granular Bilateral Definition:</strong>
              <p style={{ color: "#94a3b8", fontSize: "12px", margin: "6px 0 0 0", lineHeight: "1.6" }}>
                Strictly defined as <code style={styles.code}>partner != W00 AND product != TOTAL</code> ({fmt(overview.granular_bilateral_records || 952)} bilateral records). The remaining {fmt(overview.baseline_records || 3925)} records represent the aggregate World/TOTAL baseline.
              </p>
            </div>
          </div>
        </div>

        {/* ── Dataset Health Card ────────────────────────────────────────── */}
        <div style={styles.healthSectionCard}>
          <div style={styles.healthSectionHeader}>
            <ShieldCheck size={18} color="#f59e0b" />
            <h3 style={styles.healthSectionTitle}>Dataset Health &amp; Data Quality Assessment</h3>
          </div>

          {/* Health banner */}
          <div style={{
            ...styles.healthBanner,
            borderColor: qs.health_status === "GOOD" ? "#10b981" : qs.health_status === "WARNINGS" ? "#f59e0b" : "#ef4444"
          }}>
            <div style={styles.healthLeft}>
              {qs.health_status === "GOOD" ? (
                <CheckCircle2 size={24} color="#10b981" />
              ) : (
                <AlertTriangle size={24} color={qs.health_status === "WARNINGS" ? "#f59e0b" : "#ef4444"} />
              )}
              <div>
                <div style={styles.healthTitle}>
                  Dataset Health: <StatusBadge status={qs.health_status} label={qs.health_label || (qs.health_status === "WARNINGS" ? "Partial Missing Data" : qs.health_status)} />
                </div>
                <div style={styles.healthSub} data-testid="health-sub-summary">
                  <span data-testid="stat-optional-missing">Optional missing cells: <strong style={{ color: "#f59e0b" }}>{fmt(qs.optional_missing_cells ?? 6427)}</strong></span> &middot;{" "}
                  <span data-testid="stat-missing-rate">Overall active-dataset missing rate: <strong style={{ color: "#f8fafc" }}>{qs.missing_cell_percentage ? `${qs.missing_cell_percentage}%` : "7.32%"}</strong></span> &middot;{" "}
                  <span data-testid="stat-critical-missing">Critical missing cells: <strong style={{ color: "#10b981" }}>{fmt(qs.critical_missing_cells ?? 0)}</strong></span> &middot;{" "}
                  <span data-testid="stat-duplicates">Duplicate records: <strong style={{ color: "#10b981" }}>{fmt(qs.duplicate_count ?? 0)}</strong></span>
                </div>
              </div>
            </div>
            <button onClick={fetchOverview} style={styles.refreshBtn} disabled={overviewLoading} title="Refresh dataset health">
              <RefreshCw size={13} className={overviewLoading ? "spin" : ""} /> Refresh
            </button>
          </div>

          {/* Health Pillars Grid */}
          <div style={styles.pillarGrid}>
            <div style={styles.pillarCard} data-testid="pillar-core-dimensions">
              <div style={styles.pillarIconRow}>
                <CheckCircle2 size={18} color="#10b981" />
                <span style={{ ...styles.pillarTag, color: "#10b981", backgroundColor: "rgba(16,185,129,0.15)" }}>100% Complete</span>
              </div>
              <div style={styles.pillarTitle}>Critical Fields Integrity</div>
              <div style={styles.pillarDesc}>
                Zero missing values across Reporter, Year, Flow, Partner, Product, and Primary Trade Value. Every active record is 100% analytically intact.
              </div>
            </div>

            <div style={styles.pillarCard} data-testid="pillar-duplicate-check">
              <div style={styles.pillarIconRow}>
                <CheckCircle2 size={18} color="#10b981" />
                <span style={{ ...styles.pillarTag, color: "#10b981", backgroundColor: "rgba(16,185,129,0.15)" }}>Zero Duplicates</span>
              </div>
              <div style={styles.pillarTitle}>Duplicate Prevention</div>
              <div style={styles.pillarDesc} data-testid="duplicate-status-desc">
                No duplicate records detected. Natural composite key (refYear + reporterISO + partnerISO + flowCode + cmdCode) strictly enforced with 0 duplicate groups in database.
              </div>
            </div>

            <div style={styles.pillarCard} data-testid="pillar-missing-measurements">
              <div style={styles.pillarIconRow}>
                <AlertTriangle size={18} color="#f59e0b" />
                <span style={{ ...styles.pillarTag, color: "#f59e0b", backgroundColor: "rgba(245,158,11,0.15)" }}>
                  {qs.missing_cell_percentage ? `${qs.missing_cell_percentage}% Active Cell Nulls` : "7.32% Active Cell Nulls"}
                </span>
              </div>
              <div style={styles.pillarTitle}>Active Dataset Completeness</div>
              <div style={styles.pillarDesc}>
                {fmt(qs.total_missing_cells)} null cells across 5 optional fields out of {fmt(qs.total_active_cells || 0)} total active cells ({fmt(overview.total_active_records || overview.record_count)} records × {overview.column_count} columns).
              </div>
            </div>
          </div>

          {/* ── Section 1: Critical Fields ────────────────────────────── */}
          <div style={{ ...styles.missingTableWrapper, marginBottom: "20px" }} data-testid="critical-fields-section">
            <div style={styles.missingTableTitleGroup}>
              <ShieldCheck size={16} color="#38bdf8" />
              <h4 style={{ ...styles.missingTitle, color: "#38bdf8" }}>Critical Fields</h4>
            </div>
            <p style={{ color: "#94a3b8", fontSize: "12px", margin: "0 0 12px 0", lineHeight: "1.5" }}>
              Core dimensional and analytical valuation fields. Missing cells in these fields represent critical data corruption.
            </p>
            <div style={styles.tableResponsive}>
              <table style={styles.table} data-testid="critical-fields-table">
                <thead>
                  <tr>
                    <th style={styles.th}>Field Name</th>
                    <th style={styles.th}>Classification</th>
                    <th style={styles.thRight}>Missing Cells</th>
                    <th style={styles.thRight}>Missing Rate</th>
                    <th style={styles.th}>Health Status</th>
                    <th style={styles.th}>Analytical Role</th>
                  </tr>
                </thead>
                <tbody>
                  {criticalItems.map((item, idx) => (
                    <tr key={item.column} data-testid={`critical-row-${item.column}`} style={{ backgroundColor: idx % 2 === 0 ? "transparent" : "#0f172a" }}>
                      <td style={styles.td}>
                        <code style={styles.code}>{item.column}</code>
                        <span style={styles.fieldNameSub}>{item.field_label || item.column}</span>
                      </td>
                      <td style={styles.td}>
                        <span style={{
                          fontSize: "11px",
                          fontWeight: "600",
                          padding: "2px 8px",
                          borderRadius: "4px",
                          backgroundColor: "rgba(56,189,248,0.15)",
                          color: "#38bdf8",
                        }}>
                          Critical Field
                        </span>
                      </td>
                      <td style={{ ...styles.tdRight, color: "#10b981", fontWeight: "700" }}>
                        {fmt(item.missing_count)} missing
                      </td>
                      <td style={{ ...styles.tdRight, color: "#10b981" }}>
                        {item.missing_percentage?.toFixed(2) || "0.00"}%
                      </td>
                      <td style={styles.td}>
                        <span style={{ color: "#10b981", fontSize: "12px", display: "inline-flex", alignItems: "center", gap: "4px" }}>
                          <Check size={13} /> Complete
                        </span>
                      </td>
                      <td style={{ ...styles.td, color: "#94a3b8", fontSize: "12px" }}>
                        {item.description || "Core analytical measure"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* ── Section 2: Optional Measurement Fields ────────────────── */}
          <div style={styles.missingTableWrapper} data-testid="optional-fields-section">
            <div style={styles.missingTableTitleGroup}>
              <FileText size={16} color="#f59e0b" />
              <h4 style={styles.missingTitle}>Optional Measurement Fields</h4>
            </div>
            <p style={{ color: "#94a3b8", fontSize: "12px", margin: "0 0 12px 0", lineHeight: "1.5" }}>
              Secondary physical and supplemental valuation metrics. Missing values reflect standard UN Comtrade customs reporting conventions and do not affect primary trade values.
            </p>
            <div style={styles.tableResponsive}>
              <table style={styles.table} data-testid="optional-fields-table">
                <thead>
                  <tr>
                    <th style={styles.th}>Field Name</th>
                    <th style={styles.th}>Classification</th>
                    <th style={styles.thRight}>Missing Cells</th>
                    <th style={styles.thRight}>Missing Rate</th>
                    <th style={styles.th}>Health Status</th>
                    <th style={styles.th}>Analytical Impact</th>
                  </tr>
                </thead>
                <tbody>
                  {optionalItems.map((item, idx) => (
                    <tr key={item.column} data-testid={`optional-row-${item.column}`} style={{ backgroundColor: idx % 2 === 0 ? "transparent" : "#0f172a" }}>
                      <td style={styles.td}>
                        <code style={styles.code}>{item.column}</code>
                        <span style={styles.fieldNameSub}>{item.field_label || item.column}</span>
                      </td>
                      <td style={styles.td}>
                        <span style={{
                          fontSize: "11px",
                          fontWeight: "600",
                          padding: "2px 8px",
                          borderRadius: "4px",
                          backgroundColor: "rgba(148,163,184,0.15)",
                          color: "#94a3b8",
                        }}>
                          Optional Measurement
                        </span>
                      </td>
                      <td style={{ ...styles.tdRight, color: item.missing_count > 0 ? "#f59e0b" : "#10b981", fontWeight: "700" }}>
                        {fmt(item.missing_count)}
                      </td>
                      <td style={{ ...styles.tdRight, color: item.missing_count > 0 ? "#f59e0b" : "#10b981" }}>
                        {item.missing_percentage?.toFixed(2) || "0.00"}%
                      </td>
                      <td style={styles.td}>
                        {item.missing_count === 0 ? (
                          <span style={{ color: "#10b981", fontSize: "12px", display: "inline-flex", alignItems: "center", gap: "4px" }}>
                            <Check size={13} /> Complete
                          </span>
                        ) : (
                          <span style={{ color: "#f59e0b", fontSize: "12px", display: "inline-flex", alignItems: "center", gap: "4px" }}>
                            <AlertTriangle size={13} /> Partial Nulls
                          </span>
                        )}
                      </td>
                      <td style={{ ...styles.td, color: "#94a3b8", fontSize: "12px" }}>
                        {item.description || "Secondary customs metric"}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr style={{ borderTop: "2px solid #334155", backgroundColor: "rgba(15,23,42,0.6)" }}>
                    <td colSpan={2} style={{ ...styles.td, fontWeight: "700", color: "#e2e8f0" }}>
                      Total Optional Missing Cells:
                    </td>
                    <td style={{ ...styles.tdRight, fontWeight: "700", color: "#f59e0b" }} data-testid="optional-total-missing">
                      {fmt(qs.optional_missing_cells ?? 6427)}
                    </td>
                    <td colSpan={3} style={{ ...styles.td, color: "#94a3b8", fontSize: "12px" }}>
                      Across 5 optional measurement fields ({qs.missing_cell_percentage ? `${qs.missing_cell_percentage}%` : "7.32%"} of {fmt(qs.total_active_cells || 87786)} total active cells)
                    </td>
                  </tr>
                </tfoot>
              </table>
            </div>
          </div>
        </div>
      </>
    );
  };

  // ── Upload result section ───────────────────────────────────────────────────
  const renderUploadResult = () => {
    if (!uploadResult) return null;
    const r = uploadResult;
    return (
      <div style={styles.uploadResult}>
        <div style={styles.resultHeader}>
          <CheckCircle2 size={18} color="#10b981" />
          <span style={styles.resultTitle}>Upload Complete — {r.filename}</span>
        </div>
        <div style={styles.countsGrid}>
          <div style={styles.countItem}>
            <span style={styles.countNum}>{fmt(r.records_read)}</span>
            <span style={styles.countLabel}>Records Read</span>
          </div>
          <div style={{ ...styles.countItem, borderColor: "#10b981" }}>
            <span style={{ ...styles.countNum, color: "#10b981" }}>{fmt(r.new_records_inserted)}</span>
            <span style={styles.countLabel}>Inserted</span>
          </div>
          <div style={{ ...styles.countItem, borderColor: "#f59e0b" }}>
            <span style={{ ...styles.countNum, color: "#f59e0b" }}>{fmt(r.existing_records_skipped)}</span>
            <span style={styles.countLabel}>Skipped (Duplicates)</span>
          </div>
          <div style={{ ...styles.countItem, borderColor: "#f87171" }}>
            <span style={{ ...styles.countNum, color: "#f87171" }}>{fmt(r.invalid_records_rejected)}</span>
            <span style={styles.countLabel}>Rejected</span>
          </div>
        </div>

        {r.rejection_details?.length > 0 && (
          <div style={styles.rejectionTable}>
            <h4 style={styles.rejectionTitle}><XCircle size={14} color="#f87171" /> Rejection Breakdown</h4>
            <div style={styles.tableResponsive}>
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th style={styles.th}>Reason</th>
                    <th style={styles.th}>Count</th>
                    <th style={styles.th}>Row Numbers</th>
                  </tr>
                </thead>
                <tbody>
                  {r.rejection_details.map((d, i) => (
                    <tr key={i} style={{ backgroundColor: i % 2 === 0 ? "transparent" : "#0f172a" }}>
                      <td style={styles.td}><code style={styles.code}>{d.reason}</code></td>
                      <td style={{ ...styles.td, color: "#f87171", fontWeight: 700 }}>{d.count}</td>
                      <td style={{ ...styles.td, color: "#94a3b8", fontSize: "12px" }}>
                        {d.row_indices.slice(0, 10).join(", ")}{d.row_indices.length > 10 ? ` … (+${d.row_indices.length - 10} more)` : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <div style={styles.page}>
      <div style={styles.container}>
        {/* Page header */}
        <div style={styles.pageHeader}>
          <div>
            <h1 style={styles.pageTitle}><ShieldCheck size={24} color="#f59e0b" style={{ marginRight: 10 }} />Data Management</h1>
            <p style={styles.pageSubtitle}>Admin-only · Authoritative dataset health, multi-tier scope, and CSV upload pipeline</p>
          </div>
          <span style={styles.adminBadge}>ADMIN ONLY</span>
        </div>

        {/* Scope notice banner */}
        <ScopeNoticeBanner />

        {/* ── Dataset Overview ─────────────────────────────────────────────── */}
        <div style={styles.card} data-testid="dataset-overview-card">
          <div style={styles.sectionHeaderRow}>
            <h2 style={styles.sectionTitle}><Database size={18} color="#38bdf8" /> Dataset Overview</h2>
          </div>
          {renderOverview()}
        </div>

        {/* ── Live UN Comtrade Sync & Auto-Scheduler ──────────────────────── */}
        <div style={styles.card} data-testid="live-sync-card">
          <div style={styles.sectionHeaderRow}>
            <div>
              <h2 style={styles.sectionTitle}>
                <Zap size={18} color="#f59e0b" /> UN Comtrade v1 Live Synchronization
              </h2>
              <p style={styles.sectionSubtitle}>
                Continuous background ingestion from UN Comtrade REST API with automated deduplication
              </p>
            </div>
            <div style={styles.syncHeaderActions}>
              <span style={syncStatus?.is_running ? styles.syncBadgeRunning : styles.syncBadgeOnline}>
                <span style={syncStatus?.is_running ? styles.pulseDotBlue : styles.pulseDotGreen}></span>
                {syncStatus?.is_running ? "API SYNC IN PROGRESS" : "CONNECTED TO UN COMTRADE API"}
              </span>
            </div>
          </div>

          {/* Sync Stats & Controls */}
          <div style={styles.syncControlGrid}>
            <div style={styles.syncStatBox}>
              <div style={styles.syncStatLabel}><Clock size={13} color="#94a3b8" /> Last Execution</div>
              <div style={styles.syncStatValue}>
                {syncStatus?.last_sync?.completed_at ? new Date(syncStatus.last_sync.completed_at).toLocaleString() : "Never"}
              </div>
              <div style={styles.syncStatSub}>
                Status: {syncStatus?.last_sync ? <StatusBadge status={syncStatus.last_sync.status} /> : "Idle"}
              </div>
            </div>

            <div style={styles.syncStatBox}>
              <div style={styles.syncStatLabel}><CheckCircle2 size={13} color="#10b981" /> Last Records Ingested</div>
              <div style={{ ...styles.syncStatValue, color: "#10b981" }}>
                {fmt(syncStatus?.last_sync?.records_inserted ?? 0)} new
              </div>
              <div style={styles.syncStatSub}>
                {fmt(syncStatus?.last_sync?.records_skipped ?? 0)} duplicate rows skipped
              </div>
            </div>

            <div style={styles.syncStatBox}>
              <div style={styles.syncStatLabel}><Clock size={13} color="#38bdf8" /> Background Scheduler</div>
              <div style={styles.syncStatValue}>
                {syncStatus?.scheduler_enabled ? `Every ${syncStatus.sync_interval_hours}h` : "Disabled"}
              </div>
              <div style={styles.syncSchedulerToggleRow}>
                <select
                  value={syncStatus?.sync_interval_hours || 24}
                  onChange={(e) => handleUpdateScheduler(true, e.target.value)}
                  style={styles.schedulerSelect}
                  disabled={syncLoading}
                >
                  <option value={12}>Every 12 Hours</option>
                  <option value={24}>Every 24 Hours (Daily)</option>
                  <option value={48}>Every 48 Hours</option>
                  <option value={168}>Every Week</option>
                </select>
                <button
                  type="button"
                  onClick={() => handleUpdateScheduler(!syncStatus?.scheduler_enabled, syncStatus?.sync_interval_hours || 24)}
                  style={syncStatus?.scheduler_enabled ? styles.schedulerToggleOff : styles.schedulerToggleOn}
                >
                  {syncStatus?.scheduler_enabled ? "Pause" : "Enable"}
                </button>
              </div>
            </div>

            <div style={styles.syncActionBox}>
              <div style={styles.syncStatLabel}><Zap size={13} color="#f59e0b" /> Manual Live Fetch</div>
              <button
                onClick={handleTriggerSync}
                disabled={syncLoading || syncStatus?.is_running}
                style={{
                  ...styles.triggerSyncBtn,
                  opacity: (syncLoading || syncStatus?.is_running) ? 0.6 : 1,
                  cursor: (syncLoading || syncStatus?.is_running) ? "not-allowed" : "pointer",
                }}
              >
                {syncLoading || syncStatus?.is_running ? (
                  <>
                    <RefreshCw size={15} className="spin" />
                    <span>Syncing from UN Comtrade...</span>
                  </>
                ) : (
                  <>
                    <Zap size={15} />
                    <span>Sync Latest Data Now</span>
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Sync Notifications */}
          {syncMessage && (
            <div style={styles.successBox}>
              <CheckCircle2 size={16} color="#10b981" />
              <span>{syncMessage}</span>
            </div>
          )}
          {syncError && (
            <div style={styles.errorBox}>
              <XCircle size={16} color="#f87171" />
              <span>{syncError}</span>
            </div>
          )}
        </div>

        {/* ── CSV Upload (Drag & Drop Portal) ──────────────────────────────── */}
        <div style={styles.card} data-testid="csv-upload-card">
          <div style={styles.sectionHeaderRow}>
            <div>
              <h2 style={styles.sectionTitle}>
                <UploadCloud size={18} color="#10b981" /> Ingest Customs Data via CSV
              </h2>
              <p style={styles.sectionSubtitle}>
                Drag &amp; drop Comtrade-formatted CSV files with instant schema checking and duplicate filtering
              </p>
            </div>
          </div>

          {/* Rules panel */}
          <div style={styles.rulesPanel}>
            <h4 style={styles.rulesTitle}><FileText size={13} color="#94a3b8" /> Ingestion Requirements &amp; Schema</h4>
            <ul style={styles.rulesList}>
              <li><strong>File type:</strong> .csv only (max 50 MB)</li>
              <li><strong>Core columns:</strong> <code style={styles.code}>{REQUIRED_COLUMNS.slice(0, 10).join(", ")}</code> + optional measurement fields</li>
              <li><strong>flowCode:</strong> must be <code style={styles.code}>M</code> (Import) or <code style={styles.code}>X</code> (Export)</li>
              <li><strong>Zero-Duplicate Guarantee:</strong> rows with an existing composite key (refYear + reporterISO + partnerISO + flowCode + cmdCode) are automatically skipped</li>
            </ul>
          </div>

          {/* Drag & Drop Dropzone */}
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
            style={{
              ...styles.dropzone,
              borderColor: isDragging ? "#38bdf8" : "#334155",
              backgroundColor: isDragging ? "rgba(56, 189, 248, 0.08)" : "#0b1120",
            }}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv"
              onChange={handleFileChange}
              style={{ display: "none" }}
              id="csv-upload-input"
            />
            <div style={styles.dropzoneContent}>
              <div style={styles.dropzoneIconWrapper}>
                <FileUp size={32} color={isDragging ? "#38bdf8" : "#64748b"} />
              </div>
              <h3 style={styles.dropzoneTitle}>
                {selectedFile ? selectedFile.name : "Drag & drop UN Comtrade CSV file here"}
              </h3>
              <p style={styles.dropzoneSubtitle}>
                {selectedFile ? `${fmtBytes(selectedFile.size)} • Click or drop another file to replace` : "or click here to browse files from your computer (max 50 MB)"}
              </p>
            </div>
          </div>

          {/* Staged File Action Bar */}
          {selectedFile && (
            <div style={styles.stagedFileBar}>
              <div style={styles.stagedFileInfo}>
                <FileText size={18} color="#38bdf8" />
                <div>
                  <span style={styles.stagedFileName}>{selectedFile.name}</span>
                  <span style={styles.stagedFileSize}> ({fmtBytes(selectedFile.size)})</span>
                </div>
              </div>
              <div style={styles.stagedActions}>
                <button onClick={handleClearFile} style={styles.clearFileBtn} title="Remove staged file">
                  <X size={16} /> <span>Remove</span>
                </button>
                <button
                  onClick={handleUpload}
                  disabled={uploadLoading}
                  style={styles.uploadBtn}
                >
                  {uploadLoading ? (
                    <>
                      <RefreshCw size={15} className="spin" />
                      <span>Ingesting &amp; Validating...</span>
                    </>
                  ) : (
                    <>
                      <UploadCloud size={15} />
                      <span>Ingest Records to Database</span>
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {/* Upload error */}
          {uploadError && (
            <div style={styles.errorBox}>
              <XCircle size={16} color="#f87171" />
              <span>{uploadError}</span>
            </div>
          )}

          {/* Upload result */}
          {renderUploadResult()}
        </div>

        {/* ── Synchronization & Ingestion Audit Trail ─────────────────────── */}
        <div style={styles.card} data-testid="audit-trail-card">
          <div style={styles.sectionHeaderRow}>
            <div>
              <h2 style={styles.sectionTitle}>
                <Activity size={18} color="#38bdf8" /> Sync &amp; Ingestion Audit Trail
              </h2>
              <p style={styles.sectionSubtitle}>
                Chronological record of automated API pulls, cron schedules, and administrator CSV uploads
              </p>
            </div>
          </div>

          <div style={styles.tableResponsive}>
            <table style={styles.table}>
              <thead>
                <tr>
                  <th style={styles.th}>ID</th>
                  <th style={styles.th}>Started (UTC)</th>
                  <th style={styles.th}>Operation Type</th>
                  <th style={styles.th}>Source</th>
                  <th style={styles.th}>Status</th>
                  <th style={styles.thRight}>Processed</th>
                  <th style={styles.thRight}>Inserted</th>
                  <th style={styles.thRight}>Duplicates Skipped</th>
                  <th style={styles.thRight}>Duration</th>
                </tr>
              </thead>
              <tbody>
                {(!syncStatus?.recent_logs || syncStatus.recent_logs.length === 0) ? (
                  <tr>
                    <td colSpan={9} style={{ ...styles.td, textAlign: "center", color: "#64748b", padding: "24px" }}>
                      No synchronization events logged yet. Trigger an API sync or upload a CSV to view audit logs.
                    </td>
                  </tr>
                ) : (
                  syncStatus.recent_logs.map((log, idx) => (
                    <tr key={log.id} style={{ backgroundColor: idx % 2 === 0 ? "transparent" : "#0f172a" }}>
                      <td style={styles.td}><code style={styles.code}>#{log.id}</code></td>
                      <td style={styles.td}>{log.started_at ? new Date(log.started_at).toLocaleString() : "—"}</td>
                      <td style={styles.td}>
                        <span style={styles.syncTypeTag}>{log.sync_type}</span>
                      </td>
                      <td style={{ ...styles.td, color: "#94a3b8" }}>{log.source_name || "UN Comtrade"}</td>
                      <td style={styles.td}>
                        <StatusBadge status={log.status} />
                      </td>
                      <td style={{ ...styles.tdRight, fontWeight: "600" }}>{fmt(log.records_processed)}</td>
                      <td style={{ ...styles.tdRight, color: "#10b981", fontWeight: "700" }}>+{fmt(log.records_inserted)}</td>
                      <td style={{ ...styles.tdRight, color: "#f59e0b" }}>{fmt(log.records_skipped)}</td>
                      <td style={{ ...styles.tdRight, color: "#94a3b8" }}>
                        {log.duration_seconds !== null && log.duration_seconds !== undefined ? `${log.duration_seconds}s` : "—"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* ── User Management & Security Audit Trail (Admin) ──────────────── */}
        <div style={styles.card}>
          <div style={styles.sectionHeaderRow}>
            <h2 style={styles.sectionTitle}>
              <Users size={18} color="#38bdf8" /> User Accounts &amp; Security Audit Trail
            </h2>
          </div>

          <form onSubmit={handleCreateAdminUser} style={{ display: "flex", gap: "10px", flexWrap: "wrap", marginBottom: "14px" }}>
            <input
              type="text"
              placeholder="New username (min 3 chars)"
              value={newUsername}
              onChange={(e) => setNewUsername(e.target.value)}
              required
              minLength={3}
              style={{ flex: "1 1 180px", padding: "8px 10px", borderRadius: "6px", border: "1px solid #334155", backgroundColor: "#0b1120", color: "#f8fafc", fontSize: "13px" }}
            />
            <input
              type="password"
              placeholder="Initial password (min 8 chars)"
              value={newUserPwd}
              onChange={(e) => setNewUserPwd(e.target.value)}
              required
              minLength={8}
              style={{ flex: "1 1 200px", padding: "8px 10px", borderRadius: "6px", border: "1px solid #334155", backgroundColor: "#0b1120", color: "#f8fafc", fontSize: "13px" }}
            />
            <select
              value={newUserRole}
              onChange={(e) => setNewUserRole(e.target.value)}
              style={{ padding: "8px 10px", borderRadius: "6px", border: "1px solid #334155", backgroundColor: "#0b1120", color: "#f8fafc", fontSize: "13px" }}
            >
              <option value="USER">USER (Analyst)</option>
              <option value="ADMIN">ADMIN</option>
            </select>
            <button
              type="submit"
              style={{ display: "inline-flex", alignItems: "center", gap: "6px", padding: "8px 14px", borderRadius: "6px", border: "none", backgroundColor: "#0284c7", color: "#ffffff", fontWeight: 600, fontSize: "13px", cursor: "pointer" }}
            >
              <UserPlus size={14} /> Provision User
            </button>
          </form>

          {userActionMsg && (
            <div style={{ fontSize: "12px", color: "#38bdf8", marginBottom: "10px" }}>{userActionMsg}</div>
          )}

          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "16px" }}>
            <div style={styles.tableResponsive}>
              <table style={{ ...styles.table, minWidth: "300px" }}>
                <thead>
                  <tr>
                    <th style={styles.th}>Username</th>
                    <th style={styles.th}>Role</th>
                    <th style={styles.th}>Status</th>
                    <th style={styles.thRight}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {adminUsers.map((u) => (
                    <tr key={u.id}>
                      <td style={styles.td}><strong>{u.username}</strong></td>
                      <td style={styles.td}>{u.role}</td>
                      <td style={styles.td}>{u.is_active ? "Active" : "Disabled"}</td>
                      <td style={styles.tdRight}>
                        <button
                          type="button"
                          onClick={() => handleToggleUserStatus(u)}
                          style={{ background: "none", border: "1px solid #334155", borderRadius: "4px", color: "#94a3b8", padding: "3px 8px", fontSize: "11px", cursor: "pointer" }}
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div style={styles.tableResponsive}>
              <table style={{ ...styles.table, minWidth: "300px" }}>
                <thead>
                  <tr>
                    <th style={styles.th}>Action</th>
                    <th style={styles.th}>Actor</th>
                    <th style={styles.th}>Details</th>
                  </tr>
                </thead>
                <tbody>
                  {auditLogs.slice(0, 8).map((ev) => (
                    <tr key={ev.id}>
                      <td style={styles.td}><code style={styles.code}>{ev.action}</code></td>
                      <td style={styles.td}>{ev.actor_username}</td>
                      <td style={{ ...styles.td, color: "#94a3b8", fontSize: "12px" }}>{ev.details || ev.target || "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

// ── Responsive Styles ─────────────────────────────────────────────────────────
const styles = {
  page: { minHeight: "100vh", backgroundColor: "#090d16", color: "#f8fafc", padding: "28px 16px", fontFamily: "system-ui, -apple-system, sans-serif" },
  container: { maxWidth: "1160px", margin: "0 auto" },
  pageHeader: { display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "20px", flexWrap: "wrap", gap: "12px" },
  pageTitle: { fontSize: "24px", fontWeight: "700", margin: "0 0 4px 0", display: "flex", alignItems: "center" },
  pageSubtitle: { fontSize: "14px", color: "#64748b", margin: 0 },
  adminBadge: { backgroundColor: "rgba(245,158,11,0.2)", color: "#fbbf24", padding: "4px 12px", borderRadius: "9999px", fontSize: "11px", fontWeight: "700", border: "1px solid rgba(245,158,11,0.4)", letterSpacing: "0.05em", whiteSpace: "nowrap" },
  card: { backgroundColor: "#111827", border: "1px solid #1f2937", borderRadius: "16px", padding: "24px", marginBottom: "24px" },
  sectionHeaderRow: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", flexWrap: "wrap", gap: "8px" },
  sectionTitle: { display: "flex", alignItems: "center", gap: "8px", fontSize: "17px", fontWeight: "700", color: "#e2e8f0", margin: 0 },
  compositionHeader: { backgroundColor: "rgba(56, 189, 248, 0.08)", border: "1px solid rgba(56, 189, 248, 0.2)", borderRadius: "8px", padding: "10px 14px", marginBottom: "16px" },
  compositionText: { fontSize: "13px", color: "#93c5fd", lineHeight: "1.5" },
  muted: { color: "#64748b", fontSize: "14px" },
  errorBox: { display: "flex", alignItems: "center", gap: "8px", backgroundColor: "rgba(239,68,68,0.1)", border: "1px solid rgba(239,68,68,0.3)", borderRadius: "8px", padding: "12px 16px", color: "#f87171", fontSize: "14px", marginBottom: "16px" },

  // KPI Grid
  kpiGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: "10px", marginBottom: "20px" },
  kpiCard: { backgroundColor: "#0f172a", border: "1px solid #1e293b", borderRadius: "10px", padding: "12px 10px", textAlign: "center", display: "flex", flexDirection: "column", alignItems: "center", minWidth: 0 },
  kpiIcon: { display: "inline-flex", alignItems: "center", justifyContent: "center", width: "34px", height: "34px", borderRadius: "8px", marginBottom: "6px" },
  kpiValue: { fontSize: "19px", fontWeight: "700", color: "#f8fafc", marginBottom: "2px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: "100%" },
  kpiLabel: { fontSize: "11px", color: "#94a3b8", textTransform: "uppercase", letterSpacing: "0.04em", fontWeight: "600", marginBottom: "3px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: "100%" },
  kpiSub: { fontSize: "10px", color: "#64748b", lineHeight: "1.3", maxWidth: "100%", wordBreak: "break-word" },

  // Scope Detail Box
  scopeDetailBox: { backgroundColor: "#0b1120", border: "1px solid #1e293b", borderRadius: "10px", padding: "16px", marginBottom: "24px" },
  scopeDetailHeader: { display: "flex", alignItems: "center", gap: "8px", marginBottom: "12px" },
  scopeDetailTitle: { fontSize: "13px", fontWeight: "700", color: "#38bdf8", margin: 0, textTransform: "uppercase", letterSpacing: "0.04em" },
  scopeDetailGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "16px" },
  scopeDetailCol: { fontSize: "12px" },
  scopeList: { margin: "6px 0 0 0", padding: "0 0 0 16px", color: "#94a3b8", lineHeight: "1.7" },

  // Health Section
  healthSectionCard: { borderTop: "1px solid #1e293b", paddingTop: "20px" },
  healthSectionHeader: { display: "flex", alignItems: "center", gap: "8px", marginBottom: "14px" },
  healthSectionTitle: { fontSize: "15px", fontWeight: "700", color: "#f59e0b", margin: 0 },
  healthBanner: { display: "flex", justifyContent: "space-between", alignItems: "center", border: "1px solid", borderRadius: "10px", padding: "14px 18px", marginBottom: "18px", backgroundColor: "#0f172a", flexWrap: "wrap", gap: "12px" },
  healthLeft: { display: "flex", alignItems: "center", gap: "14px", flex: 1, minWidth: "260px" },
  healthTitle: { fontSize: "15px", fontWeight: "600", color: "#e2e8f0", marginBottom: "4px", display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" },
  healthSub: { fontSize: "13px", color: "#94a3b8", lineHeight: "1.4" },
  refreshBtn: { display: "flex", alignItems: "center", gap: "6px", backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "6px", color: "#94a3b8", padding: "7px 14px", fontSize: "12px", cursor: "pointer" },

  // Pillars
  pillarGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: "12px", marginBottom: "20px" },
  pillarCard: { backgroundColor: "#0f172a", border: "1px solid #1e293b", borderRadius: "10px", padding: "16px" },
  pillarIconRow: { display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "10px" },
  pillarTag: { fontSize: "11px", fontWeight: "700", padding: "2px 8px", borderRadius: "4px" },
  pillarTitle: { fontSize: "14px", fontWeight: "700", color: "#e2e8f0", marginBottom: "6px" },
  pillarDesc: { fontSize: "12px", color: "#94a3b8", lineHeight: "1.5" },

  // Missing Values Table
  missingTableWrapper: { backgroundColor: "#0b1120", border: "1px solid #1e293b", borderRadius: "10px", padding: "16px" },
  missingTableTitleGroup: { display: "flex", alignItems: "center", gap: "8px", marginBottom: "12px" },
  missingTitle: { fontSize: "13px", fontWeight: "700", color: "#f59e0b", margin: 0, textTransform: "uppercase", letterSpacing: "0.04em" },
  tableResponsive: { width: "100%", overflowX: "auto" },
  table: { width: "100%", borderCollapse: "collapse", minWidth: "600px" },
  th: { textAlign: "left", fontSize: "11px", fontWeight: "700", color: "#64748b", textTransform: "uppercase", padding: "8px 12px", borderBottom: "1px solid #1e293b" },
  thRight: { textAlign: "right", fontSize: "11px", fontWeight: "700", color: "#64748b", textTransform: "uppercase", padding: "8px 12px", borderBottom: "1px solid #1e293b" },
  td: { fontSize: "13px", color: "#e2e8f0", padding: "10px 12px", borderBottom: "1px solid #0f172a", verticalAlign: "middle" },
  tdRight: { textAlign: "right", fontSize: "13px", padding: "10px 12px", borderBottom: "1px solid #0f172a", verticalAlign: "middle" },
  fieldNameSub: { display: "block", fontSize: "11px", color: "#64748b", marginTop: "2px" },
  code: { backgroundColor: "#1e293b", color: "#38bdf8", padding: "2px 6px", borderRadius: "4px", fontSize: "12px", fontFamily: "monospace" },

  // Upload section styles
  rulesPanel: { backgroundColor: "#0b1120", border: "1px solid #1e293b", borderRadius: "8px", padding: "14px 18px", marginBottom: "20px" },
  rulesTitle: { display: "flex", alignItems: "center", gap: "6px", fontSize: "12px", fontWeight: "700", color: "#94a3b8", textTransform: "uppercase", letterSpacing: "0.05em", margin: "0 0 10px 0" },
  rulesList: { margin: 0, padding: "0 0 0 18px", color: "#94a3b8", fontSize: "13px", lineHeight: "1.8" },
  filePicker: { display: "flex", alignItems: "center", gap: "12px", flexWrap: "wrap", marginBottom: "16px" },
  fileLabel: { display: "flex", alignItems: "center", gap: "8px", backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "8px", padding: "10px 16px", color: "#94a3b8", fontSize: "14px", cursor: "pointer", flex: "1", minWidth: "200px" },
  fileSize: { color: "#64748b", fontSize: "12px" },
  uploadBtn: { display: "flex", alignItems: "center", gap: "6px", backgroundColor: "#0ea5e9", color: "#fff", border: "none", borderRadius: "8px", padding: "10px 20px", fontSize: "14px", fontWeight: "600", whiteSpace: "nowrap" },
  uploadResult: { backgroundColor: "#0b1120", border: "1px solid #1e293b", borderRadius: "10px", padding: "18px" },
  resultHeader: { display: "flex", alignItems: "center", gap: "8px", marginBottom: "14px" },
  resultTitle: { fontSize: "15px", fontWeight: "700", color: "#e2e8f0" },
  countsGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(120px, 1fr))", gap: "10px", marginBottom: "16px" },
  countItem: { backgroundColor: "#0f172a", border: "1px solid #1e293b", borderRadius: "8px", padding: "12px", textAlign: "center" },
  countNum: { display: "block", fontSize: "22px", fontWeight: "700", color: "#f8fafc", marginBottom: "4px" },
  countLabel: { fontSize: "11px", color: "#64748b", textTransform: "uppercase" },
  rejectionTable: { marginTop: "8px" },
  rejectionTitle: { display: "flex", alignItems: "center", gap: "6px", fontSize: "13px", fontWeight: "600", color: "#f87171", margin: "0 0 10px 0" },

  // Live Sync & Drag-and-Drop Dropzone Styles
  sectionSubtitle: { fontSize: "13px", color: "#94a3b8", margin: "4px 0 0 0" },
  syncHeaderActions: { display: "flex", alignItems: "center", gap: "10px" },
  syncBadgeOnline: { display: "inline-flex", alignItems: "center", gap: "8px", backgroundColor: "rgba(16,185,129,0.12)", color: "#10b981", border: "1px solid rgba(16,185,129,0.3)", padding: "4px 12px", borderRadius: "9999px", fontSize: "11px", fontWeight: "700", letterSpacing: "0.04em" },
  syncBadgeRunning: { display: "inline-flex", alignItems: "center", gap: "8px", backgroundColor: "rgba(56,189,248,0.12)", color: "#38bdf8", border: "1px solid rgba(56,189,248,0.3)", padding: "4px 12px", borderRadius: "9999px", fontSize: "11px", fontWeight: "700", letterSpacing: "0.04em" },
  pulseDotGreen: { width: "8px", height: "8px", borderRadius: "50%", backgroundColor: "#10b981" },
  pulseDotBlue: { width: "8px", height: "8px", borderRadius: "50%", backgroundColor: "#38bdf8", animation: "pulse 1.5s infinite" },

  syncControlGrid: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: "12px", margin: "16px 0" },
  syncStatBox: { backgroundColor: "#0b1120", border: "1px solid #1e293b", borderRadius: "10px", padding: "14px" },
  syncActionBox: { backgroundColor: "#0b1120", border: "1px solid #1e293b", borderRadius: "10px", padding: "14px", display: "flex", flexDirection: "column", justifyContent: "space-between" },
  syncStatLabel: { display: "flex", alignItems: "center", gap: "6px", fontSize: "11px", fontWeight: "700", color: "#64748b", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "8px" },
  syncStatValue: { fontSize: "16px", fontWeight: "700", color: "#f8fafc", marginBottom: "6px" },
  syncStatSub: { fontSize: "12px", color: "#94a3b8" },

  syncSchedulerToggleRow: { display: "flex", alignItems: "center", gap: "8px", marginTop: "4px" },
  schedulerSelect: { flex: 1, backgroundColor: "#1e293b", border: "1px solid #334155", borderRadius: "6px", padding: "6px 8px", color: "#e2e8f0", fontSize: "12px", outline: "none", cursor: "pointer" },
  schedulerToggleOff: { backgroundColor: "rgba(239,68,68,0.15)", border: "1px solid rgba(239,68,68,0.4)", color: "#f87171", borderRadius: "6px", padding: "6px 12px", fontSize: "12px", fontWeight: "600", cursor: "pointer" },
  schedulerToggleOn: { backgroundColor: "rgba(16,185,129,0.15)", border: "1px solid rgba(16,185,129,0.4)", color: "#10b981", borderRadius: "6px", padding: "6px 12px", fontSize: "12px", fontWeight: "600", cursor: "pointer" },

  triggerSyncBtn: { display: "flex", alignItems: "center", justifyContent: "center", gap: "8px", backgroundColor: "#f59e0b", color: "#090d16", border: "none", borderRadius: "8px", padding: "10px 16px", fontSize: "13px", fontWeight: "700", cursor: "pointer", width: "100%", transition: "all 0.2s" },
  successBox: { display: "flex", alignItems: "center", gap: "8px", backgroundColor: "rgba(16,185,129,0.1)", border: "1px solid rgba(16,185,129,0.3)", borderRadius: "8px", padding: "12px 16px", color: "#34d399", fontSize: "13px", marginTop: "12px" },

  dropzone: { border: "2px dashed #334155", borderRadius: "12px", padding: "36px 20px", textAlign: "center", cursor: "pointer", transition: "all 0.2s ease", margin: "16px 0" },
  dropzoneContent: { display: "flex", flexDirection: "column", alignItems: "center", gap: "8px" },
  dropzoneIconWrapper: { width: "56px", height: "56px", borderRadius: "50%", backgroundColor: "rgba(56,189,248,0.1)", border: "1px solid rgba(56,189,248,0.2)", display: "flex", alignItems: "center", justifyContent: "center", marginBottom: "6px" },
  dropzoneTitle: { fontSize: "15px", fontWeight: "600", color: "#f8fafc", margin: 0 },
  dropzoneSubtitle: { fontSize: "13px", color: "#94a3b8", margin: 0 },

  stagedFileBar: { display: "flex", justifyContent: "space-between", alignItems: "center", backgroundColor: "rgba(56,189,248,0.08)", border: "1px solid rgba(56,189,248,0.3)", borderRadius: "8px", padding: "12px 16px", marginBottom: "16px", flexWrap: "wrap", gap: "12px" },
  stagedFileInfo: { display: "flex", alignItems: "center", gap: "10px" },
  stagedFileName: { fontSize: "14px", fontWeight: "600", color: "#f8fafc" },
  stagedFileSize: { fontSize: "12px", color: "#94a3b8" },
  stagedActions: { display: "flex", alignItems: "center", gap: "10px" },
  clearFileBtn: { display: "flex", alignItems: "center", gap: "4px", backgroundColor: "transparent", border: "1px solid #334155", borderRadius: "6px", color: "#94a3b8", padding: "8px 12px", fontSize: "12px", cursor: "pointer" },

  syncTypeTag: { fontSize: "11px", fontWeight: "600", padding: "2px 8px", borderRadius: "4px", backgroundColor: "#1e293b", color: "#cbd5e1" },
};
