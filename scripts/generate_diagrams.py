"""
Generate High-Contrast, Pure-Dark-Ink System Modeling UML & Architecture Diagrams
Outputs directly to docs/screenshots/system_*.png (300 DPI, zero overlaps).
"""
import pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

SCREENSHOTS_DIR = pathlib.Path(__file__).resolve().parent.parent / "docs" / "screenshots"
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "Helvetica"]
plt.rcParams["text.color"] = "#000000"

INK = "#000000"
NAVY = "#020617"
DARK_BLUE = "#0A1E5E"
BLUE = "#1D4ED8"
SKY = "#EFF6FF"
INDIGO = "#2E1065"
INDIGO_EDGE = "#3730A3"
INDIGO_BG = "#EEF2FF"
TEAL = "#064E3B"
TEAL_EDGE = "#0F766E"
TEAL_BG = "#ECFDF5"
AMBER = "#78350F"
AMBER_EDGE = "#92400E"
AMBER_BG = "#FFFBEB"
PURPLE = "#4C1D95"
PURPLE_BG = "#F5F3FF"
ROSE = "#881337"
ROSE_BG = "#FFF1F2"
SLATE = "#0F172A"
GRAY_BG = "#F8FAFC"


def box(ax, x, y, w, h, title, body="", fc="#FFFFFF", ec=NAVY, tc=INK, lw=2.0,
        title_fs=12.0, body_fs=10.5, pad=0.06, title_y_off=0.14):
    """Draws a crisp rounded container with high-contrast bold black text."""
    p = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad={pad},rounding_size=0.15",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=3
    )
    ax.add_patch(p)
    if body:
        n_tlines = title.count("\n") + 1
        title_band = 0.24 * n_tlines + 0.10
        ax.text(x + w / 2, y + h - title_y_off, title, ha="center", va="top",
                fontsize=title_fs, fontweight="bold", color=tc, linespacing=1.18,
                zorder=4, parse_math=False)
        body_center_y = y + (h - title_band) / 2.0
        ax.text(x + w / 2, body_center_y, body, ha="center", va="center",
                fontsize=body_fs, fontweight="bold", color=INK, linespacing=1.28,
                zorder=4, parse_math=False)
    else:
        ax.text(x + w / 2, y + h / 2, title, ha="center", va="center",
                fontsize=title_fs, fontweight="bold", color=tc, linespacing=1.22,
                zorder=4, parse_math=False)


def arrow(ax, p1, p2, label="", color=SLATE, rad=0.0, lw=2.0, ls="-",
          lpos=None, lbg="#FFFFFF", label_fs=10.2, lec="#334155"):
    """Draws a crisp directional connector with opaque white black-ink pill label."""
    ax.annotate(
        "", xy=p2, xytext=p1,
        arrowprops=dict(
            arrowstyle="-|>,head_width=0.25,head_length=0.38",
            color=color, lw=lw, ls=ls,
            connectionstyle=f"arc3,rad={rad}",
            shrinkA=2, shrinkB=2,
        ),
        zorder=2
    )
    if label:
        mx, my = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2) if lpos is None else lpos
        ax.text(
            mx, my, label, ha="center", va="center", fontsize=label_fs,
            fontweight="bold", color=INK, zorder=6, parse_math=False,
            bbox=dict(boxstyle="round,pad=0.22", fc=lbg, ec=lec, lw=0.9, alpha=1.0)
        )


def draw_dfd():
    fig, ax = plt.subplots(figsize=(12.2, 8.2))
    ax.set_xlim(0, 14.0)
    ax.set_ylim(0, 9.4)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(7.0, 9.10, "Dual-Pipeline Data Flow Diagram (DFD Level 1) — Pipeline A / B Isolation",
            ha="center", va="center", fontsize=15.5, fontweight="bold", color=INK)
    ax.text(7.0, 8.70, "Separates Macro TOTAL Flows (trade_records_v2) from Dedicated 12-Chapter HS-2 Commodity Flows (product_trade_records)",
            ha="center", va="center", fontsize=11.0, fontweight="bold", color=SLATE)

    box(ax, 0.35, 6.95, 2.95, 1.30, "Trade Analyst (USER)",
        "JWT Bearer Auth\nDashboards, ML Arena,\nSimulator & Exports",
        fc=SKY, ec=DARK_BLUE, tc=DARK_BLUE, body_fs=10.4, title_fs=11.8)
    box(ax, 4.95, 6.95, 4.10, 1.30, "FastAPI Security & Router Hub",
        "19 APIRouters / 92 Operations\nJWT Auth + RBAC Guards\n(uvicorn ASGI /app)",
        fc=INDIGO_BG, ec=INDIGO_EDGE, tc=INDIGO, body_fs=10.4, title_fs=11.8)
    box(ax, 10.70, 6.95, 2.95, 1.30, "System Admin (ADMIN)",
        "CSV Upload Validation\nComtrade Macro Sync\nHS-2 Chapter Sync",
        fc=AMBER_BG, ec=AMBER_EDGE, tc=AMBER, body_fs=10.4, title_fs=11.8)

    arrow(ax, (3.40, 7.60), (4.85, 7.60), "HTTP/JSON + JWT", BLUE, lpos=(4.12, 7.98), lec=BLUE)
    arrow(ax, (10.60, 7.60), (9.15, 7.60), "Admin REST API", AMBER_EDGE, lpos=(9.88, 7.98), lec=AMBER_EDGE)

    pA_frame = FancyBboxPatch((0.30, 2.30), 6.10, 3.80, boxstyle="round,pad=0.06,rounding_size=0.16",
                              fc="#F8FAFC", ec=DARK_BLUE, lw=2.2, ls="--", zorder=1)
    ax.add_patch(pA_frame)
    ax.text(3.35, 5.88, "PIPELINE A: MACRO TOTAL ONLY (cmdCode = 'TOTAL')",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color=DARK_BLUE,
            bbox=dict(boxstyle="round,pad=0.18", fc="#FFFFFF", ec=DARK_BLUE, lw=1.0), zorder=5)

    box(ax, 0.50, 4.08, 2.65, 1.45, "Macro Services",
        "Country / Comparison\nBalassa RTA, Lafay TBI\nHHI & Network Graph",
        fc="#FFFFFF", ec=BLUE, tc=DARK_BLUE, body_fs=10.0, title_fs=11.4)
    box(ax, 3.45, 4.08, 2.75, 1.45, "ML & Armington Engine",
        "OLS, RF, ARIMA, ETS\nPolicy Shock Simulator\nAnomaly & PDF/XLSX",
        fc="#FFFFFF", ec=BLUE, tc=DARK_BLUE, body_fs=10.0, title_fs=11.4)
    box(ax, 0.50, 2.44, 5.70, 1.24, "D1: trade_records_v2 (5,047 rows)",
        "190 Sovereign Nations + W00 Aggregate\nget_trade_v2_base_query() Query Gate\nEnforces ProductEntity.product_code == 'TOTAL'",
        fc=SKY, ec=DARK_BLUE, tc=INK, body_fs=9.8, title_fs=11.5)

    pB_frame = FancyBboxPatch((7.60, 2.30), 6.10, 3.80, boxstyle="round,pad=0.06,rounding_size=0.16",
                              fc="#ECFDF5", ec=TEAL, lw=2.2, ls="--", zorder=1)
    ax.add_patch(pB_frame)
    ax.text(10.65, 5.88, "PIPELINE B: HS-2 PRODUCT MODULE (12 CHAPTERS)",
            ha="center", va="center", fontsize=10.5, fontweight="bold", color=TEAL,
            bbox=dict(boxstyle="round,pad=0.18", fc="#FFFFFF", ec=TEAL, lw=1.0), zorder=5)

    box(ax, 7.80, 4.08, 2.75, 1.45, "ProductAnalyticsService",
        "14 HS-2 Endpoints\nChapter KPIs, CAGRs, HHI\nRejects 'TOTAL' (400)",
        fc="#FFFFFF", ec=TEAL_EDGE, tc=TEAL, body_fs=10.0, title_fs=11.4)
    box(ax, 10.85, 4.08, 2.65, 1.45, "ProductComtradeClient",
        "Normalizes 12 Chapters\n(10,27,29,30,39,61,\n62,71,72,84,85,87)",
        fc="#FFFFFF", ec=TEAL_EDGE, tc=TEAL, body_fs=10.0, title_fs=11.4)
    box(ax, 7.80, 2.44, 5.70, 1.24, "D2: product_trade_records (6,272 rows)",
        "product_categories (12) + product_sync_logs (7)\n6 Core Economies x 12 Chapters (HS2017 / H5)",
        fc=TEAL_BG, ec=TEAL, tc=INK, body_fs=9.8, title_fs=11.5)

    ax.plot([7.0, 7.0], [2.35, 6.05], color=ROSE, lw=2.2, ls=":", zorder=2)
    ax.text(7.0, 4.20, "ZERO\nCROSS-\nFALLBACK", ha="center", va="center", fontsize=9.8, fontweight="bold", color=ROSE,
            bbox=dict(boxstyle="round,pad=0.28", fc=ROSE_BG, ec=ROSE, lw=1.8), zorder=6)

    arrow(ax, (5.45, 6.88), (1.82, 5.60), "Dashboard / Macro", DARK_BLUE, lpos=(2.75, 6.45), lec=DARK_BLUE)
    arrow(ax, (6.30, 6.88), (4.82, 5.60), "ML / Sim Routes", DARK_BLUE, lpos=(5.35, 6.45), lec=DARK_BLUE)
    arrow(ax, (7.70, 6.88), (9.18, 5.60), "HS-2 Product", TEAL, lpos=(8.65, 6.45), lec=TEAL)
    arrow(ax, (8.55, 6.88), (12.18, 5.60), "HS-2 Sync", TEAL, lpos=(11.30, 6.45), lec=TEAL)

    arrow(ax, (1.82, 3.98), (2.35, 3.74), "", DARK_BLUE)
    arrow(ax, (4.82, 3.98), (4.30, 3.74), "", DARK_BLUE)
    arrow(ax, (9.18, 3.98), (9.70, 3.74), "", TEAL)
    arrow(ax, (12.18, 3.98), (11.55, 3.74), "", TEAL)

    box(ax, 0.35, 0.28, 4.05, 1.38, "D3: Alerts & Audit Stores",
        "alert_rules (2) | alert_notifications (9)\ndata_sync_logs (7) | email_outbox (18)",
        fc=ROSE_BG, ec=ROSE, tc=ROSE, body_fs=10.2, title_fs=11.6)
    box(ax, 4.95, 0.28, 4.10, 1.38, "D4: commodity_prices (48 rows)",
        "Macro Benchmarks (2014–2025):\nBrent Crude, HRW Wheat, Copper, Gold",
        fc=PURPLE_BG, ec=PURPLE, tc=PURPLE, body_fs=10.2, title_fs=11.6)
    box(ax, 9.60, 0.28, 4.05, 1.38, "External: UN Comtrade v1 API",
        "Public Preview & Subscription APIs\nExponential Backoff & Deduplication",
        fc=AMBER_BG, ec=AMBER_EDGE, tc=AMBER, body_fs=10.2, title_fs=11.6)

    arrow(ax, (2.35, 2.38), (2.35, 1.74), "Anomaly & Sync Logs", ROSE, lpos=(2.05, 2.04), lec=ROSE)
    arrow(ax, (4.95, 2.38), (6.50, 1.74), "Pearson Correlation", PURPLE, lpos=(6.25, 2.04), lec=PURPLE)
    arrow(ax, (11.65, 1.74), (11.65, 2.38), "Verified Sync", AMBER_EDGE, lpos=(12.05, 2.04), lec=AMBER_EDGE)

    fig.tight_layout(pad=0.25)
    out_path = SCREENSHOTS_DIR / "system_dfd_diagram.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", out_path)


def draw_sequence():
    fig, ax = plt.subplots(figsize=(11.6, 7.2))
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 8.0)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(6.7, 7.68, "Sequence Diagram: Counterfactual Tariff Simulation (USA -> CHN, HS-85, +25%)",
            ha="center", va="center", fontsize=14.8, fontweight="bold", color=INK)

    actors = [
        (1.55, "Analyst SPA\n(ScenarioSimulatorPage)", SKY, DARK_BLUE),
        (4.85, "FastAPI Router\n(/api/simulator/run)", INDIGO_BG, INDIGO_EDGE),
        (8.30, "SimulationEngine\n(run_simulation)", TEAL_BG, TEAL),
        (11.75, "SQLite WAL DB\n(trade_records_v2)", AMBER_BG, AMBER_EDGE),
    ]
    for x, lbl, fc, ec in actors:
        box(ax, x - 1.38, 6.32, 2.76, 0.96, lbl, fc=fc, ec=ec, tc=INK, lw=2.2, title_fs=11.0)
        ax.plot([x, x], [0.40, 6.32], color="#1E293B", lw=1.9, ls="--", zorder=1)

    msgs = [
        (5.72, 1.55, 4.85, "1. POST /api/simulator/run {USA, CHN, hs='85', tariff=25%, eps=-1.5}", BLUE),
        (4.92, 4.85, 8.30, "2. simulation_engine.run_simulation(db=db, req=request)", INDIGO_EDGE),
        (4.12, 8.30, 11.75, "3. Query baseline_year (default 2023) imports & exports for HS-85", DARK_BLUE),
        (3.32, 11.75, 8.30, "4. Return base_imports=$126.68B, base_exports=$11.64B + Top 4 alts", TEAL),
        (1.80, 8.30, 4.85, "6. Return SimulationResult (sim=$90.64B, -28.45%, rev=$22.66B, div=$14.41B)", INDIGO_EDGE),
        (0.88, 4.85, 1.55, "7. 200 OK JSON (KPIs, 2018-2027 Trajectory, Sensitivity Curve, Briefing)", TEAL),
    ]
    for y, x1, x2, txt, col in msgs:
        ls_cur = "--" if x2 < x1 else "-"
        arrow(ax, (x1, y), (x2, y), txt, col, lw=2.1, ls=ls_cur,
              lpos=((x1 + x2) / 2, y + 0.25), label_fs=9.8, lec=col)

    ax.plot([8.30, 9.15, 9.15, 8.30], [2.84, 2.84, 2.26, 2.26], color=DARK_BLUE, lw=2.1, zorder=3)
    arrow(ax, (8.42, 2.26), (8.30, 2.26), "", DARK_BLUE, lw=2.1)
    ax.text(9.30, 2.55, "5. Armington (1+tau)^eps,\n    TR = tau * sim_imports,\n    40% Diversion Pro-Rata",
            ha="left", va="center", fontsize=10.0, fontweight="bold", color=INK,
            bbox=dict(boxstyle="round,pad=0.26", fc=SKY, ec=DARK_BLUE, lw=1.6), parse_math=False, zorder=6)

    fig.tight_layout(pad=0.25)
    out_path = SCREENSHOTS_DIR / "system_sequence_diagram.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", out_path)


def draw_activity():
    fig, ax = plt.subplots(figsize=(11.8, 8.0))
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 9.0)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(6.7, 8.70, "Activity Diagram: Leakage-Free Multi-Model Forecasting & Reliability Audit",
            ha="center", va="center", fontsize=15.0, fontweight="bold", color=INK)

    box(ax, 0.35, 6.85, 2.70, 1.25, "1. Query World Series",
        "SELECT year, sum(value)\nWHERE partner='W00'\nAND product='TOTAL'",
        fc=SKY, ec=DARK_BLUE, tc=DARK_BLUE, body_fs=10.0, title_fs=11.4)
    box(ax, 3.60, 6.85, 2.65, 1.25, "2. Min Data Gate",
        "Check count >= 8\nusable annual points\n(2014–2025 window)",
        fc=AMBER_BG, ec=AMBER_EDGE, tc=AMBER, body_fs=10.0, title_fs=11.4)
    box(ax, 7.05, 6.85, 2.75, 1.25, "3. Insufficient Exit",
        "success = False\nerror_message issued\n(Zero fabrication)",
        fc=ROSE_BG, ec=ROSE, tc=ROSE, body_fs=10.0, title_fs=11.4)
    box(ax, 10.35, 6.85, 2.70, 1.25, "4. Chronological Split",
        "Strict time order:\nTrain: [0 .. n-2]\nHoldout: Last 2 yrs",
        fc=INDIGO_BG, ec=INDIGO_EDGE, tc=INDIGO, body_fs=10.0, title_fs=11.4)

    arrow(ax, (3.12, 7.48), (3.52, 7.48), "", SLATE)
    arrow(ax, (6.32, 7.48), (6.97, 7.48), "No (<8)", ROSE, lpos=(6.64, 7.82), label_fs=9.6, lec=ROSE)
    arrow(ax, (4.92, 6.78), (11.70, 6.78), "Yes (>= 8 valid annual observations)", TEAL, rad=0.14, lpos=(8.30, 6.18), label_fs=10.0, lec=TEAL)

    ax.plot([11.70, 11.70], [6.78, 5.52], color=INDIGO_EDGE, lw=2.2, zorder=2)
    ax.plot([1.85, 11.70], [5.52, 5.52], color=INDIGO_EDGE, lw=2.2, zorder=2)
    ax.text(6.70, 5.20, "Parallel Model Training Arena (Leakage-Free Fitting Strictly on Training Fold)",
            ha="center", va="center", fontsize=11.0, fontweight="bold", color=INDIGO,
            bbox=dict(boxstyle="round,pad=0.20", fc="#FFFFFF", ec=INDIGO_EDGE, lw=1.2), zorder=5)

    box(ax, 0.35, 3.18, 2.95, 1.55, "OLS Linear Regression",
        "6 Lag/Trend Features\n(lag_1..lag_3, ma3,\npct_change_1, trend)",
        fc="#FFFFFF", ec=BLUE, tc=DARK_BLUE, body_fs=10.0, title_fs=11.3)
    box(ax, 3.60, 3.18, 2.95, 1.55, "Random Forest",
        "50 Shallow Trees\nmax_depth=3, seed=42\nBounded nonlinearity",
        fc="#FFFFFF", ec=BLUE, tc=DARK_BLUE, body_fs=10.0, title_fs=11.3)
    box(ax, 6.85, 3.18, 2.95, 1.55, "Box-Jenkins ARIMA",
        "AIC Grid Over 5 Orders:\n(1,1,0),(0,1,1),(1,1,1),\n(2,1,0),(0,1,0)",
        fc="#FFFFFF", ec=INDIGO_EDGE, tc=INDIGO, body_fs=10.0, title_fs=11.3)
    box(ax, 10.10, 3.18, 2.95, 1.55, "Holt-Winters ETS",
        "Additive Damped Trend\nState-Space ETS(A,Ad,N)\nSmall-sample robust",
        fc="#FFFFFF", ec=TEAL, tc=TEAL, body_fs=10.0, title_fs=11.3)

    for mx in [1.82, 5.08, 8.32, 11.58]:
        arrow(ax, (mx, 5.52), (mx, 4.82), "", INDIGO_EDGE, lw=1.9)

    ax.plot([1.82, 11.58], [2.62, 2.62], color=SLATE, lw=2.2, zorder=2)
    for mx in [1.82, 5.08, 8.32, 11.58]:
        ax.plot([mx, mx], [3.10, 2.62], color=SLATE, lw=1.9, zorder=2)
    arrow(ax, (2.35, 2.62), (2.35, 2.15), "", SLATE, lw=2.2)

    box(ax, 0.35, 0.45, 4.00, 1.62, "5. Holdout Metrics & Baseline",
        "Test MAE, RMSE, MAPE, R2, AIC, BIC\nCompare vs Naive Mean Baseline:\nbaseline_mae = mean(|y - mean_train|)",
        fc=GRAY_BG, ec=SLATE, tc=INK, body_fs=9.9, title_fs=11.4)
    box(ax, 4.88, 0.45, 3.65, 1.62, "6. Pick Winner & Audit",
        "min(MAE) -> is_best = True\nIf best_mae >= baseline_mae:\nemit low_confidence_warning",
        fc=AMBER_BG, ec=AMBER_EDGE, tc=AMBER, body_fs=9.9, title_fs=11.4)
    box(ax, 9.05, 0.45, 4.00, 1.62, "7. Refit & H-Yr Forecast",
        "Refit winner on full history\nRecursive multi-step horizon\n95% residual z=1.96 bounds",
        fc=TEAL_BG, ec=TEAL, tc=TEAL, body_fs=9.9, title_fs=11.4)

    arrow(ax, (4.42, 1.26), (4.80, 1.26), "Rank", SLATE, lpos=(4.61, 1.62), label_fs=9.6, lec=SLATE)
    arrow(ax, (8.60, 1.26), (8.98, 1.26), "Audit", TEAL, lpos=(8.79, 1.62), label_fs=9.6, lec=TEAL)

    fig.tight_layout(pad=0.25)
    out_path = SCREENSHOTS_DIR / "system_activity_diagram.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", out_path)


def draw_component():
    fig, ax = plt.subplots(figsize=(12.2, 8.6))
    ax.set_xlim(0, 14.2)
    ax.set_ylim(0, 9.8)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(7.1, 9.52, "Software Component Architecture (React 19 SPA -> FastAPI 19 Routers -> SQLite 14 Tables)",
            ha="center", va="center", fontsize=15.0, fontweight="bold", color=INK)

    ax.add_patch(FancyBboxPatch((0.25, 7.02), 13.70, 2.15, boxstyle="round,pad=0.05,rounding_size=0.14",
                                fc="#F8FAFC", ec=DARK_BLUE, lw=2.0, zorder=1))
    ax.text(0.45, 8.95, "TIER 1 — PRESENTATION LAYER (React 19 + Vite 7 + Recharts + TailwindCSS)",
            fontsize=11.0, fontweight="bold", color=DARK_BLUE)
    box(ax, 0.40, 7.18, 3.15, 1.56, "Macro Explorers",
        "DashboardPage | GlobalMap\nTradeAnalysis | Balance\nCountry & Comparison UI",
        fc=SKY, ec=DARK_BLUE, tc=DARK_BLUE, body_fs=10.0, title_fs=11.5)
    box(ax, 3.80, 7.18, 3.30, 1.56, "Product & Econometrics",
        "ProductAnalysis (12 HS-2)\nEconomicMetrics (RTA/TBI)\nCommodity Benchmarks",
        fc=TEAL_BG, ec=TEAL, tc=TEAL, body_fs=10.0, title_fs=11.5)
    box(ax, 7.35, 7.18, 3.30, 1.56, "ML & Policy UI",
        "PredictionPage (4 Models)\nScenarioSimulator (Armington)\nReportsPage (PDF / Excel)",
        fc=INDIGO_BG, ec=INDIGO_EDGE, tc=INDIGO, body_fs=10.0, title_fs=11.5)
    box(ax, 10.90, 7.18, 2.90, 1.56, "Admin & Governance",
        "DataManagement (Sync)\nAlertsPage (Rules/Outbox)\nAboutPage | LoginPage",
        fc=AMBER_BG, ec=AMBER_EDGE, tc=AMBER, body_fs=10.0, title_fs=11.5)

    ax.add_patch(FancyBboxPatch((0.25, 3.68), 13.70, 2.42, boxstyle="round,pad=0.05,rounding_size=0.14",
                                fc="#FAFAFF", ec=INDIGO_EDGE, lw=2.0, zorder=1))
    ax.text(0.45, 5.90, "TIER 2 — APPLICATION & ANALYTICS SERVICES (FastAPI — 19 Routers, 92 Operations)",
            fontsize=11.0, fontweight="bold", color=INDIGO)
    box(ax, 0.40, 3.84, 4.25, 1.84, "API Routing & Security",
        "JWT Bearer (HS256, 480m expiry)\nRBAC: get_current_user & admin\nPydantic v2 Schema Contracts\nQuery Isolation (query_helpers.py)",
        fc="#FFFFFF", ec=INDIGO_EDGE, tc=INDIGO, body_fs=9.9, title_fs=11.4)
    box(ax, 4.92, 3.84, 4.40, 1.84, "Econometric & ML Engines",
        "ml/prediction.py (OLS/RF/ARIMA/ETS)\nsimulation_engine.py (Armington)\nconcentration & network services\nanomaly & commodity services",
        fc="#FFFFFF", ec=DARK_BLUE, tc=DARK_BLUE, body_fs=9.9, title_fs=11.4)
    box(ax, 9.60, 3.84, 4.20, 1.84, "Product, Export & Sync",
        "product_service.py (12 HS-2)\nproduct_comtrade_client & sync\npdf_report_generator (ReportLab)\nexcel_report_generator (Xlsx)",
        fc="#FFFFFF", ec=TEAL, tc=TEAL, body_fs=9.9, title_fs=11.4)

    arrow(ax, (1.98, 7.08), (1.98, 6.14), "Axios REST + JWT", BLUE, lpos=(1.98, 6.60), label_fs=9.8, lec=BLUE)
    arrow(ax, (5.45, 7.08), (10.80, 6.14), "/api/product-analysis", TEAL, lpos=(6.85, 6.72), label_fs=9.8, lec=TEAL)
    arrow(ax, (9.00, 7.08), (7.10, 6.14), "/prediction & /simulator", INDIGO_EDGE, lpos=(8.85, 6.38), label_fs=9.8, lec=INDIGO_EDGE)
    arrow(ax, (12.35, 7.08), (12.35, 6.14), "/admin & /alerts", AMBER_EDGE, lpos=(12.35, 6.60), label_fs=9.8, lec=AMBER_EDGE)

    ax.add_patch(FancyBboxPatch((0.25, 0.28), 13.70, 2.52, boxstyle="round,pad=0.05,rounding_size=0.14",
                                fc="#ECFDF5", ec=TEAL, lw=2.0, zorder=1))
    ax.text(0.45, 2.60, "TIER 3 — PERSISTENCE & EXTERNAL FEEDS (SQLite WAL — 14 Tables)",
            fontsize=11.0, fontweight="bold", color=TEAL)
    box(ax, 0.40, 0.44, 4.60, 1.94, "Pipeline A: Macro Warehouse",
        "trade_records_v2 (5,047 rows)\ncountries (191) | products (5)\ntrade_records (3,927) | comm (48)\nComposite Index (rep, par, year)",
        fc=SKY, ec=DARK_BLUE, tc=DARK_BLUE, body_fs=9.9, title_fs=11.4)
    box(ax, 5.25, 0.44, 4.55, 1.94, "Pipeline B: Isolated HS-2",
        "product_categories (12 chapters)\nproduct_trade_records (6,272 rows)\nproduct_sync_logs (7 entries)\nZero TOTAL fallback permitted",
        fc=TEAL_BG, ec=TEAL, tc=TEAL, body_fs=9.9, title_fs=11.4)
    box(ax, 10.05, 0.44, 3.75, 1.94, "Governance & Feeds",
        "users (2) | alert_rules (2)\nalert_notifications (9) | outbox (18)\ndata_sync_logs (7) | Comtrade v1",
        fc=ROSE_BG, ec=ROSE, tc=ROSE, body_fs=9.9, title_fs=11.4)

    arrow(ax, (2.40, 3.76), (2.40, 2.86), "SQLAlchemy ORM", DARK_BLUE, lpos=(1.90, 3.28), label_fs=9.8, lec=DARK_BLUE)
    arrow(ax, (6.50, 3.76), (3.40, 2.86), "TOTAL Queries", DARK_BLUE, lpos=(5.00, 3.28), label_fs=9.8, lec=DARK_BLUE)
    arrow(ax, (10.70, 3.76), (7.60, 2.86), "HS-2 Queries", TEAL, lpos=(9.20, 3.28), label_fs=9.8, lec=TEAL)
    arrow(ax, (12.25, 3.76), (12.25, 2.86), "Sync & SMTP Audit", ROSE, lpos=(12.25, 3.28), label_fs=9.8, lec=ROSE)

    fig.tight_layout(pad=0.25)
    out_path = SCREENSHOTS_DIR / "system_component_diagram.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", out_path)


def draw_deployment():
    fig, ax = plt.subplots(figsize=(11.8, 7.2))
    ax.set_xlim(0, 13.4)
    ax.set_ylim(0, 8.0)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    ax.text(6.7, 7.68, "Deployment Diagram: Multi-Container Docker Orchestration & Volume Persistence",
            ha="center", va="center", fontsize=15.0, fontweight="bold", color=INK)

    host = FancyBboxPatch((0.30, 0.30), 12.80, 6.95, boxstyle="round,pad=0.06,rounding_size=0.16",
                          fc="#F8FAFC", ec=INK, lw=2.3, zorder=1)
    ax.add_patch(host)
    ax.text(6.7, 6.98, "<<Host Execution Node>> Docker Engine (Linux / Windows WSL2)",
            ha="center", va="center", fontsize=11.8, fontweight="bold", color=INK)

    box(ax, 0.65, 2.75, 5.25, 3.75, "<<Container>> global_trade_frontend\n(nginx:1.27-alpine)",
        "Base Builder: node:20-alpine -> dist/\nPublished Ports: 80:80 & 5173:80\nReverse Proxy: /api/* -> http://backend:8000\nSPA Fallback: try_files -> index.html\nGzip + 1-Yr Static Asset Caching\nNon-privileged Worker & Zero Backend Code",
        fc=SKY, ec=DARK_BLUE, tc=DARK_BLUE, lw=2.2, body_fs=10.4, title_fs=11.6)

    box(ax, 7.50, 2.75, 5.25, 3.75, "<<Container>> global_trade_backend\n(python:3.12-slim)",
        "Non-Root Context: appuser\nASGI Server: uvicorn app.main:app :8000\n19 Routers | ML | ReportLab | XlsxWriter\nHealthcheck: GET /api/health (30s)\nEnv: CORS_ORIGINS, UN_COMTRADE_API_KEY\nSQLite URL: sqlite:////app/data/trade_data.db",
        fc=TEAL_BG, ec=TEAL, tc=TEAL, lw=2.2, body_fs=10.4, title_fs=11.6)

    box(ax, 7.65, 0.52, 4.95, 1.55, "<<Bind Mount>> ./data -> /app/data",
        "Persists trade_data.db (WAL journal mode)\n14 Tables (TOTAL + HS-2 + alerts)\nSurvives Container Restarts & Rebuilds",
        fc=AMBER_BG, ec=AMBER_EDGE, tc=AMBER, lw=2.1, body_fs=10.2, title_fs=11.3)

    box(ax, 0.80, 0.52, 4.95, 1.55, "<<External Services>> Browsers & APIs",
        "Analyst Browsers -> :80 / :5173\nUN Comtrade REST API v1 (HTTPS)\nOptional External SMTP Relay (TLS :587)",
        fc=INDIGO_BG, ec=INDIGO_EDGE, tc=INDIGO, lw=2.1, body_fs=10.2, title_fs=11.3)

    arrow(ax, (6.00, 4.62), (7.40, 4.62), "Bridge:\ntrade-network", INDIGO_EDGE, lpos=(6.70, 5.10), label_fs=9.8, lec=INDIGO_EDGE)
    arrow(ax, (10.12, 2.66), (10.12, 2.15), "rw Volume", AMBER_EDGE, lpos=(11.15, 2.40), label_fs=9.8, lec=AMBER_EDGE)
    arrow(ax, (3.28, 2.15), (3.28, 2.66), "HTTP :80/:5173", BLUE, lpos=(2.18, 2.40), label_fs=9.8, lec=BLUE)

    fig.tight_layout(pad=0.25)
    out_path = SCREENSHOTS_DIR / "system_deployment_diagram.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("Generated:", out_path)


if __name__ == "__main__":
    draw_dfd()
    draw_sequence()
    draw_activity()
    draw_component()
    draw_deployment()
    print("All 5 high-contrast UML & architecture diagrams successfully generated!")
