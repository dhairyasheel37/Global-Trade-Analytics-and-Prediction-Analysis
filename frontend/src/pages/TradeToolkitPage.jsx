import React, { useState, useEffect, useCallback } from "react";
import api from "../api/client";
import { Calculator, Compass, ShieldCheck } from "lucide-react";

const HS2_OPTIONS = [
  { code: "85", name: "HS 85 — Electrical Machinery & Electronics" },
  { code: "84", name: "HS 84 — Industrial Machinery" },
  { code: "87", name: "HS 87 — Vehicles & Automotive" },
  { code: "30", name: "HS 30 — Pharmaceuticals" },
  { code: "27", name: "HS 27 — Mineral Fuels & Oils" },
  { code: "29", name: "HS 29 — Organic Chemicals" },
  { code: "39", name: "HS 39 — Plastics" },
  { code: "10", name: "HS 10 — Cereals" },
  { code: "61", name: "HS 61 — Knitted Apparel" },
  { code: "62", name: "HS 62 — Woven Apparel" },
  { code: "71", name: "HS 71 — Precious Metals & Stones" },
  { code: "72", name: "HS 72 — Iron & Steel" },
  { code: "TOTAL", name: "TOTAL — All Merchandise Commodities" },
];

const fmtUsd = (val) => {
  if (val === null || val === undefined) return "$0.00";
  const abs = Math.abs(val);
  if (abs >= 1e9) return `$${(val / 1e9).toFixed(2)} B`;
  if (abs >= 1e6) return `$${(val / 1e6).toFixed(2)} M`;
  return `$${Number(val).toLocaleString(undefined, { maximumFractionDigits: 2 })}`;
};

export const TradeToolkitPage = () => {
  const [activeTab, setActiveTab] = useState("landed");

  // Landed-cost calculator state
  const [form, setForm] = useState({
    reporter_iso: "USA",
    partner_iso: "CHN",
    product_code: "85",
    fob_value_usd: 100000,
    quantity: 2000,
    freight_pct: 5.0,
    insurance_pct: 1.0,
    mfn_tariff_pct: 25.0,
    preferential_tariff_pct: 0.0,
    vat_gst_pct: 8.0,
    fx_shock_pct: 5.0,
  });
  const [landedResult, setLandedResult] = useState(null);
  const [calcLoading, setCalcLoading] = useState(false);

  // Diversification finder state
  const [divParams, setDivParams] = useState({
    reporter: "USA",
    product: "85",
    flow: "M",
  });
  const [divData, setDivData] = useState(null);
  const [divLoading, setDivLoading] = useState(false);

  const runCalculation = useCallback(async (payload) => {
    setCalcLoading(true);
    try {
      const res = await api.post("/toolkit/landed-cost", payload);
      setLandedResult(res.data);
    } catch (err) {
      console.error("Failed to compute landed cost:", err);
    } finally {
      setCalcLoading(false);
    }
  }, []);

  const fetchDiversification = useCallback(async (params) => {
    setDivLoading(true);
    try {
      const res = await api.get("/toolkit/diversification", { params });
      setDivData(res.data);
    } catch (err) {
      console.error("Failed to load diversification partners:", err);
    } finally {
      setDivLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    api
      .post("/toolkit/landed-cost", {
        reporter_iso: "USA",
        partner_iso: "CHN",
        product_code: "85",
        fob_value_usd: 100000,
        quantity: 2000,
        freight_pct: 5.0,
        insurance_pct: 1.0,
        mfn_tariff_pct: 25.0,
        preferential_tariff_pct: 0.0,
        vat_gst_pct: 8.0,
        fx_shock_pct: 5.0,
      })
      .then((res) => {
        if (active) setLandedResult(res.data);
      })
      .catch((err) => {
        console.error("Initial landed-cost load failed:", err);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (activeTab !== "diversification") return undefined;
    let active = true;
    api
      .get("/toolkit/diversification", { params: divParams })
      .then((res) => {
        if (active) setDivData(res.data);
      })
      .catch((err) => {
        console.error("Diversification fetch failed:", err);
      });
    return () => {
      active = false;
    };
  }, [activeTab, divParams]);

  const handleField = (key, val) => {
    setForm((prev) => ({ ...prev, [key]: val }));
  };

  return (
    <div style={styles.page}>
      <div style={styles.header}>
        <h1 style={styles.title}>Importer &amp; Exporter Commercial Toolkit</h1>
        <p style={styles.subtitle}>
          Calculate shipment landed costs under MFN vs Preferential FTA rates and discover rapidly growing supply-chain diversification corridors.
        </p>
      </div>

      <div style={styles.tabsBar}>
        <button
          type="button"
          onClick={() => setActiveTab("landed")}
          style={activeTab === "landed" ? styles.tabActive : styles.tabBtn}
        >
          <Calculator size={16} />
          <span>Landed-Cost &amp; FTA Duty Calculator</span>
        </button>
        <button
          type="button"
          onClick={() => setActiveTab("diversification")}
          style={activeTab === "diversification" ? styles.tabActive : styles.tabBtn}
        >
          <Compass size={16} />
          <span>Partner Diversification Finder</span>
        </button>
      </div>

      {activeTab === "landed" && (
        <div style={styles.panel}>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              runCalculation(form);
            }}
            style={styles.formGrid}
          >
            <div>
              <label style={styles.label}>Importing Reporter ISO</label>
              <input
                style={styles.input}
                value={form.reporter_iso}
                onChange={(e) => handleField("reporter_iso", e.target.value.toUpperCase())}
              />
            </div>
            <div>
              <label style={styles.label}>Origin Partner ISO</label>
              <input
                style={styles.input}
                value={form.partner_iso}
                onChange={(e) => handleField("partner_iso", e.target.value.toUpperCase())}
              />
            </div>
            <div>
              <label style={styles.label}>HS Commodity Chapter</label>
              <select
                style={styles.input}
                value={form.product_code}
                onChange={(e) => handleField("product_code", e.target.value)}
              >
                {HS2_OPTIONS.map((o) => (
                  <option key={o.code} value={o.code}>{o.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label style={styles.label}>FOB Shipment Value ($ USD)</label>
              <input
                type="number"
                style={styles.input}
                value={form.fob_value_usd}
                onChange={(e) => handleField("fob_value_usd", Number(e.target.value) || 0)}
              />
            </div>
            <div>
              <label style={styles.label}>Units Quantity</label>
              <input
                type="number"
                style={styles.input}
                value={form.quantity}
                onChange={(e) => handleField("quantity", Number(e.target.value) || 1)}
              />
            </div>
            <div>
              <label style={styles.label}>Freight (% of FOB)</label>
              <input
                type="number"
                step="0.5"
                style={styles.input}
                value={form.freight_pct}
                onChange={(e) => handleField("freight_pct", Number(e.target.value) || 0)}
              />
            </div>
            <div>
              <label style={styles.label}>MFN Tariff Rate (%)</label>
              <input
                type="number"
                step="0.5"
                style={styles.input}
                value={form.mfn_tariff_pct}
                onChange={(e) => handleField("mfn_tariff_pct", Number(e.target.value) || 0)}
              />
            </div>
            <div>
              <label style={styles.label}>FTA / Preferential Tariff (%)</label>
              <input
                type="number"
                step="0.5"
                style={styles.input}
                value={form.preferential_tariff_pct}
                onChange={(e) => handleField("preferential_tariff_pct", Number(e.target.value) || 0)}
              />
            </div>
            <div>
              <label style={styles.label}>VAT / GST / Border Tax (%)</label>
              <input
                type="number"
                step="0.5"
                style={styles.input}
                value={form.vat_gst_pct}
                onChange={(e) => handleField("vat_gst_pct", Number(e.target.value) || 0)}
              />
            </div>
            <div>
              <label style={styles.label}>FX Stress Depreciation (%)</label>
              <input
                type="number"
                step="0.5"
                style={styles.input}
                value={form.fx_shock_pct}
                onChange={(e) => handleField("fx_shock_pct", Number(e.target.value) || 0)}
              />
            </div>
            <div style={{ display: "flex", alignItems: "flex-end" }}>
              <button type="submit" disabled={calcLoading} style={styles.primaryBtn}>
                {calcLoading ? "Calculating..." : "Calculate Landed Cost"}
              </button>
            </div>
          </form>

          {landedResult && (
            <div style={styles.resultsGrid}>
              <div style={styles.kpiCard}>
                <div style={styles.kpiLabel}>CIF Border Valuation</div>
                <div style={styles.kpiValue}>{fmtUsd(landedResult.cif_value_usd)}</div>
                <div style={styles.kpiSub}>
                  FOB {fmtUsd(landedResult.fob_value_usd)} + Freight &amp; Ins {fmtUsd(landedResult.freight_usd + landedResult.insurance_usd)}
                </div>
              </div>
              <div style={styles.kpiCard}>
                <div style={styles.kpiLabel}>Total Landed Cost (MFN Duty)</div>
                <div style={{ ...styles.kpiValue, color: "#f87171" }}>
                  {fmtUsd(landedResult.total_landed_cost_mfn_usd)}
                </div>
                <div style={styles.kpiSub}>
                  Unit Cost: ${landedResult.unit_landed_cost_mfn.toFixed(2)} | Tax Burden: {landedResult.effective_tax_burden_pct}%
                </div>
              </div>
              <div style={styles.kpiCard}>
                <div style={styles.kpiLabel}>Preferential FTA Landed Cost</div>
                <div style={{ ...styles.kpiValue, color: "#34d399" }}>
                  {fmtUsd(landedResult.total_landed_cost_pref_usd)}
                </div>
                <div style={styles.kpiSub}>
                  Net FTA Savings: <strong style={{ color: "#34d399" }}>{fmtUsd(landedResult.net_savings_with_fta_usd)}</strong>
                </div>
              </div>
              <div style={styles.kpiCard}>
                <div style={styles.kpiLabel}>Historical Corridor Volume</div>
                <div style={styles.kpiValue}>
                  {landedResult.historical_corridor_imports_usd > 0
                    ? fmtUsd(landedResult.historical_corridor_imports_usd)
                    : "No Corridor"}
                </div>
                <div style={styles.kpiSub}>
                  Source: {landedResult.corridor_data_provenance}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === "diversification" && (
        <div style={styles.panel}>
          <div style={styles.divControls}>
            <div>
              <label style={styles.label}>Reporter Country ISO</label>
              <input
                style={styles.input}
                value={divParams.reporter}
                onChange={(e) => setDivParams((p) => ({ ...p, reporter: e.target.value.toUpperCase() }))}
              />
            </div>
            <div>
              <label style={styles.label}>Sector / HS-2 Code</label>
              <select
                style={styles.input}
                value={divParams.product}
                onChange={(e) => setDivParams((p) => ({ ...p, product: e.target.value }))}
              >
                {HS2_OPTIONS.map((o) => (
                  <option key={o.code} value={o.code}>{o.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label style={styles.label}>Strategy Direction</label>
              <select
                style={styles.input}
                value={divParams.flow}
                onChange={(e) => setDivParams((p) => ({ ...p, flow: e.target.value }))}
              >
                <option value="M">Import Supplier Diversification (Origins)</option>
                <option value="X">Export Buyer Diversification (Markets)</option>
              </select>
            </div>
            <div style={{ display: "flex", alignItems: "flex-end" }}>
              <button type="button" onClick={() => fetchDiversification(divParams)} style={styles.primaryBtn}>
                Scan Corridors
              </button>
            </div>
          </div>

          {divLoading ? (
            <div style={{ color: "#94a3b8", padding: 24 }}>Scanning bilateral partner corridors...</div>
          ) : divData?.candidates?.length ? (
            <div style={{ overflowX: "auto", marginTop: 16 }}>
              <table style={styles.table}>
                <thead>
                  <tr>
                    <th style={styles.th}>Partner Market</th>
                    <th style={styles.th}>Latest Year</th>
                    <th style={styles.th}>Annual Volume</th>
                    <th style={styles.th}>Corridor Share</th>
                    <th style={styles.th}>Historical CAGR</th>
                    <th style={styles.th}>Data Provenance</th>
                  </tr>
                </thead>
                <tbody>
                  {divData.candidates.map((c) => (
                    <tr key={c.partner_iso} style={styles.tr}>
                      <td style={styles.td}>
                        <strong>{c.partner_name}</strong> ({c.partner_iso})
                      </td>
                      <td style={styles.td}>{c.latest_year}</td>
                      <td style={styles.td}>{fmtUsd(c.latest_value_usd)}</td>
                      <td style={styles.td}>{c.corridor_share_pct}%</td>
                      <td style={{ ...styles.td, color: c.cagr_pct >= 0 ? "#34d399" : "#f87171" }}>
                        {c.cagr_pct !== null ? `${c.cagr_pct > 0 ? "+" : ""}${c.cagr_pct}%` : "N/A"}
                      </td>
                      <td style={styles.td}>
                        <span style={styles.provBadge}>
                          <ShieldCheck size={12} /> {c.provenance}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div style={{ color: "#94a3b8", padding: 24 }}>
              No bilateral corridors found for {divParams.reporter} in {divParams.product}.
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const styles = {
  page: { padding: "24px 28px", color: "#e2e8f0" },
  header: { marginBottom: 20 },
  title: { fontSize: "24px", fontWeight: 700, color: "#f8fafc", margin: 0 },
  subtitle: { color: "#94a3b8", fontSize: "13.5px", marginTop: 6 },
  tabsBar: { display: "flex", gap: 10, marginBottom: 20 },
  tabBtn: {
    display: "flex", alignItems: "center", gap: 8, padding: "10px 16px",
    borderRadius: 10, border: "1px solid #334155", backgroundColor: "#0f172a",
    color: "#94a3b8", fontWeight: 600, fontSize: "13px", cursor: "pointer",
  },
  tabActive: {
    display: "flex", alignItems: "center", gap: 8, padding: "10px 16px",
    borderRadius: 10, border: "1px solid #0284c7", backgroundColor: "rgba(2,132,199,0.18)",
    color: "#38bdf8", fontWeight: 700, fontSize: "13px", cursor: "pointer",
  },
  panel: {
    backgroundColor: "#1e293b", border: "1px solid #334155",
    borderRadius: 14, padding: 20,
  },
  formGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fill, minmax(190px, 1fr))",
    gap: 14,
  },
  divControls: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
    gap: 14,
  },
  label: { display: "block", fontSize: "11px", color: "#94a3b8", marginBottom: 5, textTransform: "uppercase" },
  input: {
    width: "100%", boxSizing: "border-box", padding: "9px 11px",
    borderRadius: 8, border: "1px solid #334155", backgroundColor: "#0f172a",
    color: "#f8fafc", fontSize: "13px",
  },
  primaryBtn: {
    width: "100%", padding: "10px 14px", borderRadius: 8, border: "none",
    backgroundColor: "#0284c7", color: "#ffffff", fontWeight: 700, fontSize: "13px", cursor: "pointer",
  },
  resultsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
    gap: 14,
    marginTop: 22,
  },
  kpiCard: {
    backgroundColor: "#0f172a", border: "1px solid #334155",
    borderRadius: 10, padding: 14,
  },
  kpiLabel: { fontSize: "11px", color: "#94a3b8", textTransform: "uppercase" },
  kpiValue: { fontSize: "22px", fontWeight: 700, color: "#f8fafc", margin: "6px 0" },
  kpiSub: { fontSize: "11.5px", color: "#94a3b8" },
  table: { width: "100%", borderCollapse: "collapse", fontSize: "13px" },
  th: {
    textAlign: "left", padding: "10px 12px", borderBottom: "1px solid #334155",
    color: "#94a3b8", fontSize: "11px", textTransform: "uppercase",
  },
  tr: { borderBottom: "1px solid #334155" },
  td: { padding: "10px 12px", color: "#e2e8f0" },
  provBadge: {
    display: "inline-flex", alignItems: "center", gap: 5,
    fontSize: "11px", color: "#38bdf8",
    backgroundColor: "rgba(56,189,248,0.1)", padding: "2px 8px", borderRadius: 999,
  },
};
