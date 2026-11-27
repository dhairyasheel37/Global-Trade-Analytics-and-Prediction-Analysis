import React, { useState, useEffect } from "react";
import api from "../api/client";
import { useAuth } from "../context/useAuth";
import { formatCurrency as sharedFmt } from "../utils/formatters";
import {
  Package,
  TrendingUp,
  Globe2,
  Scale,
  Download,
  ShieldAlert,
  ArrowUpRight,
  ArrowDownRight,
  RefreshCw,
  Search,
  ChevronLeft,
  ChevronRight,
  Layers,
  Building2,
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

const formatCurrency = (val) => sharedFmt(val, { decimals: 2, spaced: true });

export const ProductAnalysisPage = () => {
  const { isAdmin } = useAuth();

  // Reference Metadata
  const [categories, setCategories] = useState([]);
  const [countriesList, setCountriesList] = useState([]);
  const [coverageData, setCoverageData] = useState([]);

  // Active Filters
  const [selectedProduct, setSelectedProduct] = useState("84"); // Default: Machinery
  const [selectedReporter, setSelectedReporter] = useState("ALL");
  const [selectedPartner, setSelectedPartner] = useState("ALL");
  const [startYear, setStartYear] = useState(2014);
  const [endYear, setEndYear] = useState(2025);
  const [tradeFlow] = useState("ALL");

  // Analytics States
  const [summary, setSummary] = useState(null);
  const [trendData, setTrendData] = useState([]);
  const [topExporters, setTopExporters] = useState([]);
  const [topImporters, setTopImporters] = useState([]);
  const [bilateralPartners, setBilateralPartners] = useState([]);
  const [concentration, setConcentration] = useState(null);

  // Country Comparison State
  const [compareCountries, setCompareCountries] = useState(["USA", "CHN", "DEU", "IND"]);
  const [comparisonResults, setComparisonResults] = useState([]);

  // Paginated Records State
  const [records, setRecords] = useState([]);
  const [recordCount, setRecordCount] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(10);
  const [totalPages, setTotalPages] = useState(1);

  // UI States
  const [error, setError] = useState(null);
  const [showAdminSync, setShowAdminSync] = useState(false);
  const [syncLoading, setSyncLoading] = useState(false);
  const [syncStatusMsg, setSyncStatusMsg] = useState(null);
  const [refreshNonce, setRefreshNonce] = useState(0);

  // Fetch initial categories & country filter options
  useEffect(() => {
    let cancelled = false;
    Promise.all([
      api.get("/product-analysis/categories"),
      api.get("/dashboard/filter-options"),
      api.get("/product-analysis/coverage"),
    ])
      .then(([catRes, filterRes, covRes]) => {
        if (cancelled) return;
        setCategories(catRes.data || []);
        setCountriesList(filterRes.data?.reporters || []);
        setCoverageData(covRes.data || []);
      })
      .catch((err) => {
        console.error("Failed to load initial product reference data:", err);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Fetch main analytics for active filters
  useEffect(() => {
    if (!selectedProduct) return;
    let cancelled = false;

    const params = {
      product: selectedProduct,
      reporter: selectedReporter,
      partner: selectedPartner,
      start_year: startYear,
      end_year: endYear,
    };

    Promise.all([
      api.get("/product-analysis/summary", { params }),
      api.get("/product-analysis/trend", { params }),
      api.get(`/product-analysis/top-exporters?product=${selectedProduct}&limit=8`),
      api.get(`/product-analysis/top-importers?product=${selectedProduct}&limit=8`),
    ])
      .then(async ([summaryRes, trendRes, expRes, impRes]) => {
        if (cancelled) return;
        setSummary(summaryRes.data);
        setTrendData(trendRes.data || []);
        setTopExporters(expRes.data || []);
        setTopImporters(impRes.data || []);
        setError(null);

        if (selectedReporter && selectedReporter !== "ALL") {
          const [partnerRes, concRes] = await Promise.all([
            api.get(`/product-analysis/partners?product=${selectedProduct}&reporter=${selectedReporter}&limit=8`),
            api.get(`/product-analysis/concentration?product=${selectedProduct}&reporter=${selectedReporter}&flow=X`),
          ]);
          if (cancelled) return;
          setBilateralPartners(partnerRes.data || []);
          setConcentration(concRes.data);
        } else {
          setBilateralPartners([]);
          setConcentration(null);
        }
      })
      .catch((err) => {
        if (!cancelled) {
          console.error("Error fetching product analytics:", err);
          setError("Failed to load product analytics. Please verify filter selections.");
        }
      });

    return () => {
      cancelled = true;
    };
  }, [selectedProduct, selectedReporter, selectedPartner, startYear, endYear, refreshNonce]);

  // Fetch comparison data
  useEffect(() => {
    if (!selectedProduct || compareCountries.length === 0) return;
    let cancelled = false;
    api
      .get(
        `/product-analysis/country-comparison?product=${selectedProduct}&countries=${compareCountries.join(",")}&start_year=${startYear}&end_year=${endYear}`
      )
      .then((res) => {
        if (!cancelled) setComparisonResults(res.data || []);
      })
      .catch((err) => {
        console.error("Failed to load country comparison:", err);
      });
    return () => {
      cancelled = true;
    };
  }, [selectedProduct, compareCountries, startYear, endYear]);

  // Fetch paginated records
  useEffect(() => {
    if (!selectedProduct) return;
    let cancelled = false;
    const p = {
      product: selectedProduct,
      page: currentPage,
      page_size: pageSize,
    };
    if (selectedReporter !== "ALL") p.reporter = selectedReporter;
    if (selectedPartner !== "ALL") p.partner = selectedPartner;
    if (tradeFlow !== "ALL") p.flow = tradeFlow;

    api
      .get("/product-analysis/records", { params: p })
      .then((res) => {
        if (cancelled) return;
        setRecords(res.data.records || []);
        setRecordCount(res.data.total_count || 0);
        setTotalPages(res.data.total_pages || 1);
      })
      .catch((err) => {
        console.error("Failed to load records table:", err);
      });

    return () => {
      cancelled = true;
    };
  }, [selectedProduct, selectedReporter, selectedPartner, tradeFlow, currentPage, pageSize, refreshNonce]);

  // CSV Exporters
  const downloadTrendCSV = () => {
    if (!trendData.length) return;
    const header = "Year,Export_Value_USD,Import_Value_USD,Total_Trade_USD,Trade_Balance_USD\n";
    const rows = trendData.map((d) => `${d.year},${d.export_value},${d.import_value},${d.total_value},${d.trade_balance}`).join("\n");
    const blob = new Blob([header + rows], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `HS2_${selectedProduct}_trend_${startYear}_${endYear}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadRecordsCSV = () => {
    if (!records.length) return;
    const header = "Reporter_ISO,Reporter_Name,Partner_ISO,Partner_Name,Year,Flow,Commodity_Code,Trade_Value_USD\n";
    const rows = records.map((r) => `${r.reporter_iso},"${r.reporter_name}",${r.partner_iso},"${r.partner_name}",${r.year},${r.flow_code},${r.commodity_code},${r.trade_value_usd}`).join("\n");
    const blob = new Blob([header + rows], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `HS2_${selectedProduct}_records_export.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  // Trigger Admin Sync
  const handleAdminSync = async () => {
    setSyncLoading(true);
    setSyncStatusMsg(null);
    try {
      const res = await api.post(`/product-analysis/sync?product=${selectedProduct}`);
      setSyncStatusMsg(`Sync initiated successfully! Fetched: ${res.data.records_fetched}, Inserted: ${res.data.records_inserted}`);
      setRefreshNonce((n) => n + 1);
    } catch {
      setSyncStatusMsg("Sync request failed. Ensure admin credentials.");
    } finally {
      setSyncLoading(false);
    }
  };

  const activeCategory = categories.find((c) => c.hs2_code === selectedProduct);

  return (
    <div style={styles.page}>
      {/* Scope Notice Banner */}
      <div style={styles.scopeNotice}>
        <div style={styles.scopeContent}>
          <Layers size={18} color="#10b981" />
          <span>
            <strong>Dedicated HS-2 Merchandise Product Analysis:</strong> Operating exclusively on 12 selected UN Comtrade commodity chapters.
            Macro Trade Analysis remains strictly isolated using the <code>TOTAL</code> aggregate dataset.
          </span>
        </div>
      </div>

      {/* Header */}
      <div style={styles.header}>
        <div>
          <h1 style={styles.title}>HS-2 Product Analysis</h1>
          <p style={styles.subtitle}>
            In-depth commodity intelligence, global market share, partner concentration, and bilateral corridors across 12 strategic HS-2 product categories.
          </p>
        </div>
        <div style={styles.headerActions}>
          {isAdmin && (
            <button
              style={{ ...styles.btnSecondary, borderColor: "#3b82f6", color: "#3b82f6" }}
              onClick={() => setShowAdminSync(!showAdminSync)}
            >
              <RefreshCw size={16} />
              {showAdminSync ? "Hide Admin Sync" : "Product Sync Manager"}
            </button>
          )}
          <button style={styles.btnSecondary} onClick={downloadTrendCSV}>
            <Download size={16} />
            Export Trend CSV
          </button>
        </div>
      </div>

      {/* Admin Sync Manager Drawer */}
      {showAdminSync && (
        <div style={styles.adminCard}>
          <div style={styles.adminHeader}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <RefreshCw size={20} color="#3b82f6" />
              <h3 style={styles.sectionTitle}>UN Comtrade Product Sync Dashboard</h3>
            </div>
            <button
              style={{ ...styles.btnPrimary, backgroundColor: "#3b82f6" }}
              disabled={syncLoading}
              onClick={handleAdminSync}
            >
              {syncLoading ? "Synchronizing..." : `Sync HS-${selectedProduct} Now`}
            </button>
          </div>
          {syncStatusMsg && <div style={styles.statusBox}>{syncStatusMsg}</div>}

          {/* Coverage Summary Grid */}
          <div style={styles.coverageGrid}>
            {coverageData.map((cov) => (
              <div
                key={cov.hs2_code}
                style={{
                  ...styles.coverageBadge,
                  borderColor: cov.hs2_code === selectedProduct ? "#3b82f6" : "#334155",
                  backgroundColor: cov.hs2_code === selectedProduct ? "#1e293b" : "#0f172a",
                }}
                onClick={() => setSelectedProduct(cov.hs2_code)}
              >
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                  <span style={{ fontWeight: 600, color: "#38bdf8" }}>HS {cov.hs2_code}</span>
                  <span style={{ fontSize: "0.75rem", color: "#10b981" }}>{cov.status}</span>
                </div>
                <div style={{ fontSize: "0.85rem", color: "#f8fafc", fontWeight: 500 }}>{cov.category_name}</div>
                <div style={{ fontSize: "0.75rem", color: "#94a3b8", marginTop: 4 }}>
                  {cov.record_count.toLocaleString()} records ({cov.first_year || 2014}–{cov.latest_year || 2025})
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Filter Toolbar */}
      <div style={styles.filterCard}>
        <div style={styles.filterRow}>
          {/* HS-2 Product Category Selector */}
          <div style={styles.filterGroup}>
            <label style={styles.filterLabel}>
              <Package size={14} /> Product Category (12 HS-2 Chapters)
            </label>
            <select
              style={styles.selectInput}
              value={selectedProduct}
              onChange={(e) => setSelectedProduct(e.target.value)}
            >
              {categories.map((c) => (
                <option key={c.hs2_code} value={c.hs2_code}>
                  HS {c.hs2_code}: {c.category_name}
                </option>
              ))}
            </select>
          </div>

          {/* Reporter Country Selector */}
          <div style={styles.filterGroup}>
            <label style={styles.filterLabel}>
              <Globe2 size={14} /> Reporter Country
            </label>
            <select
              style={styles.selectInput}
              value={selectedReporter}
              onChange={(e) => setSelectedReporter(e.target.value)}
            >
              <option value="ALL">All Reporting Economies (Global Aggregate)</option>
              {countriesList.map((c) => (
                <option key={c.iso} value={c.iso}>
                  {c.name} ({c.iso})
                </option>
              ))}
            </select>
          </div>

          {/* Partner Country Selector */}
          <div style={styles.filterGroup}>
            <label style={styles.filterLabel}>
              <Building2 size={14} /> Partner Destination / Origin
            </label>
            <select
              style={styles.selectInput}
              value={selectedPartner}
              onChange={(e) => setSelectedPartner(e.target.value)}
            >
              <option value="ALL">World Aggregate (W00)</option>
              {countriesList.map((c) => (
                <option key={c.iso} value={c.iso}>
                  {c.name} ({c.iso})
                </option>
              ))}
            </select>
          </div>

          {/* Year Range */}
          <div style={{ display: "flex", gap: 8 }}>
            <div style={styles.filterGroup}>
              <label style={styles.filterLabel}>Start Year</label>
              <select
                style={styles.selectInput}
                value={startYear}
                onChange={(e) => setStartYear(Number(e.target.value))}
              >
                {Array.from({ length: 12 }, (_, i) => 2014 + i).map((y) => (
                  <option key={y} value={y}>{y}</option>
                ))}
              </select>
            </div>
            <div style={styles.filterGroup}>
              <label style={styles.filterLabel}>End Year</label>
              <select
                style={styles.selectInput}
                value={endYear}
                onChange={(e) => setEndYear(Number(e.target.value))}
              >
                {Array.from({ length: 12 }, (_, i) => 2014 + i).map((y) => (
                  <option key={y} value={y}>{y}</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        {/* Category Description & Provenance Banner */}
        {activeCategory && (
          <div style={styles.categoryDescBanner}>
            <div>
              <span style={{ fontWeight: 600, color: "#38bdf8" }}>HS {activeCategory.hs2_code} Scope:</span> {activeCategory.description}
              <span style={{ marginLeft: 12, color: "#64748b" }}>({activeCategory.classification_version})</span>
            </div>
            {summary && (
              <div style={{ marginTop: 8, display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", fontSize: "0.8rem" }}>
                <span
                  style={{
                    padding: "3px 10px",
                    borderRadius: 999,
                    fontWeight: 600,
                    backgroundColor:
                      summary.data_provenance === "LIVE_COMTRADE_API"
                        ? "rgba(16,185,129,0.15)"
                        : summary.data_provenance === "MIXED_VERIFIED_AND_BENCHMARK"
                        ? "rgba(56,189,248,0.15)"
                        : "rgba(245,158,11,0.15)",
                    color:
                      summary.data_provenance === "LIVE_COMTRADE_API"
                        ? "#34d399"
                        : summary.data_provenance === "MIXED_VERIFIED_AND_BENCHMARK"
                        ? "#38bdf8"
                        : "#fbbf24",
                  }}
                >
                  {summary.data_provenance === "LIVE_COMTRADE_API"
                    ? "Verified UN Comtrade API Observations"
                    : summary.data_provenance === "MIXED_VERIFIED_AND_BENCHMARK"
                    ? "Mixed: Verified Comtrade + Estimated Sector Benchmarks"
                    : "Estimated Sector Benchmark (Share-Derived Proxy)"}
                </span>
                <span style={{ color: "#94a3b8" }}>
                  Verified rows: <strong>{summary.verified_comtrade_records ?? 0}</strong> &bull; Benchmark proxy rows:{" "}
                  <strong>{summary.benchmark_estimate_records ?? 0}</strong>
                </span>
              </div>
            )}
          </div>
        )}
      </div>

      {error && <div style={styles.errorBox}>{error}</div>}

      {/* Section A: Overview KPIs */}
      {summary && (
        <div style={styles.kpiGrid}>
          <div style={styles.kpiCard}>
            <div style={styles.kpiLabel}>Total Category Exports</div>
            <div style={styles.kpiValue}>{formatCurrency(summary.total_exports)}</div>
            <div style={styles.kpiSub}>
              {summary.export_growth !== null ? (
                <span style={{ color: summary.export_growth >= 0 ? "#10b981" : "#ef4444", display: "flex", alignItems: "center", gap: 4 }}>
                  {summary.export_growth >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
                  {summary.export_growth}% YoY Growth
                </span>
              ) : (
                <span style={{ color: "#64748b" }}>Annual base</span>
              )}
            </div>
          </div>

          <div style={styles.kpiCard}>
            <div style={styles.kpiLabel}>Total Category Imports</div>
            <div style={styles.kpiValue}>{formatCurrency(summary.total_imports)}</div>
            <div style={styles.kpiSub}>
              {summary.import_growth !== null ? (
                <span style={{ color: summary.import_growth >= 0 ? "#10b981" : "#ef4444", display: "flex", alignItems: "center", gap: 4 }}>
                  {summary.import_growth >= 0 ? <ArrowUpRight size={14} /> : <ArrowDownRight size={14} />}
                  {summary.import_growth}% YoY Growth
                </span>
              ) : (
                <span style={{ color: "#64748b" }}>Annual base</span>
              )}
            </div>
          </div>

          <div style={styles.kpiCard}>
            <div style={styles.kpiLabel}>Net Trade Balance</div>
            <div style={{ ...styles.kpiValue, color: summary.trade_balance >= 0 ? "#10b981" : "#ef4444" }}>
              {formatCurrency(summary.trade_balance)}
            </div>
            <div style={styles.kpiSub}>
              <span style={{ ...styles.badge, backgroundColor: summary.trade_balance >= 0 ? "rgba(16,185,129,0.15)" : "rgba(239,68,68,0.15)", color: summary.trade_balance >= 0 ? "#10b981" : "#ef4444" }}>
                {summary.trade_balance_status}
              </span>
            </div>
          </div>

          <div style={styles.kpiCard}>
            <div style={styles.kpiLabel}>Product Share of National Trade</div>
            <div style={styles.kpiValue}>
              {summary.product_share_of_trade !== null ? `${summary.product_share_of_trade}%` : "Global Pool"}
            </div>
            <div style={styles.kpiSub}>
              <span style={{ color: "#64748b" }}>
                {summary.product_share_of_trade !== null ? "Proportion of total sovereign trade" : "Select reporter for national share"}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Section B: Historical Product Trade Trend */}
      <div style={styles.card}>
        <div style={styles.cardHeader}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <TrendingUp size={20} color="#3b82f6" />
            <h3 style={styles.sectionTitle}>
              Historical Product Trade Trend: HS {selectedProduct} ({startYear}–{endYear})
            </h3>
          </div>
        </div>
        <div style={{ height: 320, width: "100%", marginTop: 16 }}>
          {trendData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData} margin={{ top: 10, right: 30, left: 20, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="year" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" tickFormatter={(v) => formatCurrency(v)} />
                <Tooltip
                  formatter={(value) => [formatCurrency(value), ""]}
                  contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", borderRadius: 8 }}
                />
                <Legend />
                <Line type="monotone" dataKey="export_value" name="Exports (USD)" stroke="#10b981" strokeWidth={2.5} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="import_value" name="Imports (USD)" stroke="#3b82f6" strokeWidth={2.5} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="trade_balance" name="Trade Balance (USD)" stroke="#a855f7" strokeWidth={1.5} strokeDasharray="5 5" />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div style={styles.emptyState}>No historical trend records found for this slice.</div>
          )}
        </div>
      </div>

      {/* Section C & D: Top Exporters and Top Importers */}
      <div style={styles.twoColGrid}>
        {/* Top Exporters */}
        <div style={styles.card}>
          <div style={styles.cardHeader}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <ArrowUpRight size={18} color="#10b981" />
              <h3 style={styles.sectionTitle}>Top Exporting Countries (HS {selectedProduct})</h3>
            </div>
          </div>
          <div style={{ marginTop: 12 }}>
            {topExporters.map((item) => (
              <div key={item.country_iso} style={styles.rankRow}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, width: "35%" }}>
                  <span style={styles.rankNumber}>#{item.rank}</span>
                  <span style={{ fontWeight: 500, color: "#f8fafc" }}>{item.country_name}</span>
                </div>
                <div style={{ width: "35%", textAlign: "right", fontWeight: 600, color: "#10b981" }}>
                  {formatCurrency(item.trade_value)}
                </div>
                <div style={{ width: "30%", paddingLeft: 12 }}>
                  <div style={styles.progressBarBg}>
                    <div style={{ ...styles.progressBarFill, width: `${Math.min(100, item.share_percentage * 2)}%`, backgroundColor: "#10b981" }} />
                  </div>
                  <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>{item.share_percentage}% share</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Top Importers */}
        <div style={styles.card}>
          <div style={styles.cardHeader}>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <ArrowDownRight size={18} color="#3b82f6" />
              <h3 style={styles.sectionTitle}>Top Importing Countries (HS {selectedProduct})</h3>
            </div>
          </div>
          <div style={{ marginTop: 12 }}>
            {topImporters.map((item) => (
              <div key={item.country_iso} style={styles.rankRow}>
                <div style={{ display: "flex", alignItems: "center", gap: 8, width: "35%" }}>
                  <span style={styles.rankNumber}>#{item.rank}</span>
                  <span style={{ fontWeight: 500, color: "#f8fafc" }}>{item.country_name}</span>
                </div>
                <div style={{ width: "35%", textAlign: "right", fontWeight: 600, color: "#38bdf8" }}>
                  {formatCurrency(item.trade_value)}
                </div>
                <div style={{ width: "30%", paddingLeft: 12 }}>
                  <div style={styles.progressBarBg}>
                    <div style={{ ...styles.progressBarFill, width: `${Math.min(100, item.share_percentage * 2)}%`, backgroundColor: "#38bdf8" }} />
                  </div>
                  <span style={{ fontSize: "0.75rem", color: "#94a3b8" }}>{item.share_percentage}% share</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Section E: Country Comparison Tool */}
      <div style={styles.card}>
        <div style={styles.cardHeader}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Scale size={20} color="#f59e0b" />
            <h3 style={styles.sectionTitle}>Multi-Country Merchandise Comparison (HS {selectedProduct})</h3>
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, marginTop: 12, flexWrap: "wrap" }}>
          {["USA", "CHN", "DEU", "IND", "JPN", "GBR"].map((c) => (
            <button
              key={c}
              style={{
                ...styles.chip,
                backgroundColor: compareCountries.includes(c) ? "#3b82f6" : "#1e293b",
                color: compareCountries.includes(c) ? "#ffffff" : "#94a3b8",
              }}
              onClick={() => {
                if (compareCountries.includes(c)) {
                  if (compareCountries.length > 1) setCompareCountries(compareCountries.filter((x) => x !== c));
                } else {
                  setCompareCountries([...compareCountries, c]);
                }
              }}
            >
              {c}
            </button>
          ))}
        </div>

        {/* Comparison Table */}
        <div style={{ overflowX: "auto", marginTop: 16 }}>
          <table style={styles.table}>
            <thead>
              <tr>
                <th style={styles.th}>Country</th>
                <th style={styles.th}>Total Exports</th>
                <th style={styles.th}>Total Imports</th>
                <th style={styles.th}>Net Balance</th>
                <th style={styles.th}>National Trade Share</th>
              </tr>
            </thead>
            <tbody>
              {comparisonResults.map((row) => (
                <tr key={row.country_iso} style={styles.tr}>
                  <td style={{ ...styles.td, fontWeight: 600 }}>{row.country_iso}</td>
                  <td style={{ ...styles.td, color: "#10b981" }}>{formatCurrency(row.total_exports)}</td>
                  <td style={{ ...styles.td, color: "#38bdf8" }}>{formatCurrency(row.total_imports)}</td>
                  <td style={{ ...styles.td, color: row.trade_balance >= 0 ? "#10b981" : "#ef4444" }}>
                    {formatCurrency(row.trade_balance)}
                  </td>
                  <td style={styles.td}>
                    {row.product_share_of_trade !== null ? `${row.product_share_of_trade}%` : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Section F & G: Bilateral Partners & Concentration Risk */}
      {selectedReporter !== "ALL" && (
        <div style={styles.twoColGrid}>
          {/* Bilateral Partners */}
          <div style={styles.card}>
            <div style={styles.cardHeader}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <Globe2 size={18} color="#3b82f6" />
                <h3 style={styles.sectionTitle}>
                  Bilateral Export Corridors: {selectedReporter} (HS {selectedProduct})
                </h3>
              </div>
            </div>
            <div style={{ marginTop: 12 }}>
              {bilateralPartners.length > 0 ? (
                bilateralPartners.map((bp) => (
                  <div key={bp.partner_iso} style={styles.rankRow}>
                    <div style={{ width: "35%", fontWeight: 500, color: "#f8fafc" }}>{bp.partner_name}</div>
                    <div style={{ width: "35%", textAlign: "right", fontWeight: 600, color: "#10b981" }}>
                      {formatCurrency(bp.trade_value)}
                    </div>
                    <div style={{ width: "30%", textAlign: "right", color: "#94a3b8" }}>
                      {bp.share_percentage}% corridor share
                    </div>
                  </div>
                ))
              ) : (
                <div style={styles.emptyState}>No bilateral partner records recorded for this slice.</div>
              )}
            </div>
          </div>

          {/* Product Concentration Card */}
          <div style={styles.card}>
            <div style={styles.cardHeader}>
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <ShieldAlert size={18} color="#a855f7" />
                <h3 style={styles.sectionTitle}>
                  Partner Concentration Risk (HHI)
                </h3>
              </div>
            </div>
            {concentration ? (
              <div style={{ marginTop: 16 }}>
                <div style={styles.kpiRow}>
                  <div style={styles.kpiMini}>
                    <div style={styles.kpiLabel}>Partner HHI Index</div>
                    <div style={{ fontSize: "1.5rem", fontWeight: 700, color: "#a855f7" }}>
                      {concentration.partner_hhi}
                    </div>
                    <div style={{ fontSize: "0.75rem", color: "#64748b" }}>0–10,000 Scale</div>
                  </div>
                  <div style={styles.kpiMini}>
                    <div style={styles.kpiLabel}>Top 1 Partner (CR1)</div>
                    <div style={{ fontSize: "1.5rem", fontWeight: 700, color: "#f8fafc" }}>
                      {concentration.cr1_partner}%
                    </div>
                    <div style={{ fontSize: "0.75rem", color: "#64748b" }}>Largest destination</div>
                  </div>
                  <div style={styles.kpiMini}>
                    <div style={styles.kpiLabel}>Top 3 Partners (CR3)</div>
                    <div style={{ fontSize: "1.5rem", fontWeight: 700, color: "#f8fafc" }}>
                      {concentration.cr3_partner}%
                    </div>
                    <div style={{ fontSize: "0.75rem", color: "#64748b" }}>Cumulative share</div>
                  </div>
                </div>
                <div style={{ marginTop: 16, padding: 12, backgroundColor: "#0f172a", borderRadius: 8 }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontWeight: 600, color: "#94a3b8" }}>Concentration Risk Tier:</span>
                    <span style={{ ...styles.badge, backgroundColor: concentration.risk_tier.includes("High") ? "rgba(239,68,68,0.2)" : "rgba(16,185,129,0.2)", color: concentration.risk_tier.includes("High") ? "#ef4444" : "#10b981" }}>
                      {concentration.risk_tier}
                    </span>
                  </div>
                  <p style={{ fontSize: "0.75rem", color: "#64748b", marginTop: 8 }}>
                    {concentration.methodology}
                  </p>
                </div>
              </div>
            ) : (
              <div style={styles.emptyState}>Select a reporter country to calculate product partner HHI.</div>
            )}
          </div>
        </div>
      )}

      {/* Section H: Product Trade Records Explorer */}
      <div style={styles.card}>
        <div style={styles.cardHeader}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <Search size={20} color="#3b82f6" />
            <h3 style={styles.sectionTitle}>
              Product Trade Records Explorer: HS {selectedProduct} ({recordCount.toLocaleString()} Observations)
            </h3>
          </div>
          <button style={styles.btnSecondary} onClick={downloadRecordsCSV}>
            <Download size={14} /> Download Records CSV
          </button>
        </div>

        {/* Records Table */}
        <div style={{ overflowX: "auto", marginTop: 16 }}>
          <table style={styles.table}>
            <thead>
              <tr>
                <th style={styles.th}>Year</th>
                <th style={styles.th}>Flow</th>
                <th style={styles.th}>Reporter</th>
                <th style={styles.th}>Partner</th>
                <th style={styles.th}>Commodity Chapter</th>
                <th style={{ ...styles.th, textAlign: "right" }}>Trade Value (USD)</th>
              </tr>
            </thead>
            <tbody>
              {records.map((r) => (
                <tr key={r.id} style={styles.tr}>
                  <td style={styles.td}>{r.year}</td>
                  <td style={styles.td}>
                    <span style={{ ...styles.badge, backgroundColor: r.flow_code === "X" ? "rgba(16,185,129,0.15)" : "rgba(59,130,246,0.15)", color: r.flow_code === "X" ? "#10b981" : "#38bdf8" }}>
                      {r.flow_desc}
                    </span>
                  </td>
                  <td style={{ ...styles.td, fontWeight: 500 }}>{r.reporter_name} ({r.reporter_iso})</td>
                  <td style={styles.td}>{r.partner_name} ({r.partner_iso})</td>
                  <td style={{ ...styles.td, color: "#94a3b8" }}>HS {r.commodity_code}: {r.commodity_desc}</td>
                  <td style={{ ...styles.td, textAlign: "right", fontWeight: 600 }}>{formatCurrency(r.trade_value_usd)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination Controls */}
        <div style={styles.pagination}>
          <span style={{ fontSize: "0.85rem", color: "#94a3b8" }}>
            Showing page {currentPage} of {totalPages} ({recordCount.toLocaleString()} total observations)
          </span>
          <div style={{ display: "flex", gap: 8 }}>
            <button
              style={{ ...styles.btnSecondary, padding: "6px 12px" }}
              disabled={currentPage <= 1}
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft size={16} /> Prev
            </button>
            <button
              style={{ ...styles.btnSecondary, padding: "6px 12px" }}
              disabled={currentPage >= totalPages}
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
            >
              Next <ChevronRight size={16} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

const styles = {
  page: {
    padding: "24px 32px",
    backgroundColor: "#0b1329",
    minHeight: "100vh",
    color: "#f8fafc",
    display: "flex",
    flexDirection: "column",
    gap: 24,
  },
  scopeNotice: {
    padding: "12px 16px",
    backgroundColor: "rgba(16, 185, 129, 0.1)",
    border: "1px solid rgba(16, 185, 129, 0.3)",
    borderRadius: 8,
  },
  scopeContent: {
    display: "flex",
    alignItems: "center",
    gap: 12,
    fontSize: "0.875rem",
    color: "#34d399",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    flexWrap: "wrap",
    gap: 16,
  },
  title: {
    fontSize: "1.75rem",
    fontWeight: 700,
    color: "#ffffff",
    letterSpacing: "-0.02em",
  },
  subtitle: {
    fontSize: "0.95rem",
    color: "#94a3b8",
    marginTop: 4,
    maxWidth: 800,
  },
  headerActions: {
    display: "flex",
    gap: 12,
  },
  btnPrimary: {
    display: "flex",
    alignItems: "center",
    gap: 8,
    padding: "8px 16px",
    backgroundColor: "#3b82f6",
    color: "#ffffff",
    borderRadius: 6,
    fontWeight: 500,
    fontSize: "0.875rem",
    border: "none",
    cursor: "pointer",
  },
  btnSecondary: {
    display: "flex",
    alignItems: "center",
    gap: 8,
    padding: "8px 16px",
    backgroundColor: "#1e293b",
    color: "#f8fafc",
    borderRadius: 6,
    fontWeight: 500,
    fontSize: "0.875rem",
    border: "1px solid #334155",
    cursor: "pointer",
  },
  adminCard: {
    padding: 20,
    backgroundColor: "#1e293b",
    border: "1px solid #3b82f6",
    borderRadius: 10,
    display: "flex",
    flexDirection: "column",
    gap: 16,
  },
  adminHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  coverageGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fill, minmax(220px, 1fr))",
    gap: 12,
  },
  coverageBadge: {
    padding: 12,
    borderRadius: 8,
    border: "1px solid #334155",
    cursor: "pointer",
    transition: "all 0.2s ease",
  },
  filterCard: {
    padding: 20,
    backgroundColor: "#111c44",
    border: "1px solid #1e293b",
    borderRadius: 10,
    display: "flex",
    flexDirection: "column",
    gap: 16,
  },
  filterRow: {
    display: "flex",
    flexWrap: "wrap",
    gap: 16,
  },
  filterGroup: {
    display: "flex",
    flexDirection: "column",
    gap: 6,
    minWidth: 180,
    flex: 1,
  },
  filterLabel: {
    fontSize: "0.75rem",
    fontWeight: 600,
    color: "#94a3b8",
    textTransform: "uppercase",
    letterSpacing: "0.05em",
    display: "flex",
    alignItems: "center",
    gap: 6,
  },
  selectInput: {
    padding: "8px 12px",
    backgroundColor: "#0b1329",
    border: "1px solid #334155",
    borderRadius: 6,
    color: "#ffffff",
    fontSize: "0.875rem",
    outline: "none",
  },
  categoryDescBanner: {
    padding: "8px 12px",
    backgroundColor: "rgba(56, 189, 248, 0.08)",
    borderLeft: "3px solid #38bdf8",
    borderRadius: 4,
    fontSize: "0.85rem",
    color: "#cbd5e1",
  },
  kpiGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
    gap: 16,
  },
  kpiCard: {
    padding: 20,
    backgroundColor: "#111c44",
    border: "1px solid #1e293b",
    borderRadius: 10,
    display: "flex",
    flexDirection: "column",
    gap: 6,
  },
  kpiLabel: {
    fontSize: "0.8rem",
    color: "#94a3b8",
    fontWeight: 500,
  },
  kpiValue: {
    fontSize: "1.75rem",
    fontWeight: 700,
    color: "#ffffff",
    letterSpacing: "-0.02em",
  },
  kpiSub: {
    fontSize: "0.8rem",
    marginTop: 4,
  },
  card: {
    padding: 24,
    backgroundColor: "#111c44",
    border: "1px solid #1e293b",
    borderRadius: 10,
  },
  cardHeader: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    flexWrap: "wrap",
    gap: 12,
  },
  sectionTitle: {
    fontSize: "1.1rem",
    fontWeight: 600,
    color: "#ffffff",
  },
  twoColGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(440px, 1fr))",
    gap: 20,
  },
  rankRow: {
    display: "flex",
    alignItems: "center",
    padding: "10px 0",
    borderBottom: "1px solid #1e293b",
    fontSize: "0.875rem",
  },
  rankNumber: {
    fontWeight: 700,
    color: "#64748b",
    width: 24,
  },
  progressBarBg: {
    height: 6,
    backgroundColor: "#1e293b",
    borderRadius: 3,
    overflow: "hidden",
    marginBottom: 4,
  },
  progressBarFill: {
    height: "100%",
    borderRadius: 3,
  },
  chip: {
    padding: "6px 14px",
    borderRadius: 20,
    border: "none",
    fontWeight: 600,
    fontSize: "0.8rem",
    cursor: "pointer",
  },
  table: {
    width: "100%",
    borderCollapse: "collapse",
    fontSize: "0.875rem",
  },
  th: {
    textAlign: "left",
    padding: "12px 16px",
    borderBottom: "1px solid #334155",
    color: "#94a3b8",
    fontWeight: 600,
    fontSize: "0.8rem",
    textTransform: "uppercase",
  },
  tr: {
    borderBottom: "1px solid #1e293b",
  },
  td: {
    padding: "12px 16px",
    color: "#e2e8f0",
  },
  badge: {
    display: "inline-block",
    padding: "3px 8px",
    borderRadius: 4,
    fontSize: "0.75rem",
    fontWeight: 600,
  },
  kpiRow: {
    display: "flex",
    gap: 16,
  },
  kpiMini: {
    flex: 1,
    padding: 12,
    backgroundColor: "#0f172a",
    borderRadius: 8,
  },
  pagination: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginTop: 16,
    paddingTop: 12,
    borderTop: "1px solid #1e293b",
  },
  emptyState: {
    padding: 32,
    textAlign: "center",
    color: "#64748b",
    fontSize: "0.9rem",
  },
  statusBox: {
    padding: 12,
    backgroundColor: "rgba(59, 130, 246, 0.15)",
    border: "1px solid #3b82f6",
    borderRadius: 6,
    color: "#60a5fa",
    fontSize: "0.875rem",
  },
  errorBox: {
    padding: 12,
    backgroundColor: "rgba(239, 68, 68, 0.15)",
    border: "1px solid #ef4444",
    borderRadius: 6,
    color: "#f87171",
    fontSize: "0.875rem",
  },
};
