# Global Trade Analytics and Prediction System

[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.2+-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?style=flat&logo=docker&logoColor=white)](docker-compose.yml)
[![Vite](https://img.shields.io/badge/Vite-8.2+-646CFF?style=flat&logo=vite&logoColor=white)](https://vitejs.dev/)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?style=flat&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Backend Tests](https://img.shields.io/badge/Backend%20Pytest-213%20Passed-10b981?style=flat&logo=pytest&logoColor=white)](backend/tests/)
[![Frontend QA](https://img.shields.io/badge/Frontend%20Vitest%20%2B%20oxlint-5%20Passed%20%7C%200%20Warnings-10b981?style=flat&logo=vitest&logoColor=white)](frontend/src/__tests__/)

An institutional-grade macroeconomic merchandise trade analytics and predictive intelligence platform built with **FastAPI**, **React 19**, and **UN Comtrade data**. Strictly separates **Pipeline A** (Global World `W00 + TOTAL` macro aggregates across 190 sovereign nations, 2014–2025) from **Pipeline B** (12 Harmonized System HS-2 product chapters) to prevent double-counting, while combining formal international trade indices, aligned 4-model ML forecasting (2026–2030), an Armington what-if tariff simulator, commercial landed-cost/diversification tools, a grounded AI Trade Copilot, multi-tab executive PDF/Excel exports, and role-based enterprise security.

---

## Key Platform Modules

### 1. Executive Dashboard, Macro KPIs & Watchlists
- Real-time global trade aggregates strictly isolated to Pipeline A (`W00 + TOTAL`, 3,927 macro totals across 190 sovereign economies within `5,047` v2 rows).
- Worldwide trade turnover, leading exporters, top import markets, historical trajectories, and a **Pinned Watchlist** strip linked directly to user-persisted watchlist corridors.

### 2. Interactive Geospatial Trade Map
- Offline **D3 / TopoJSON vector choropleth map** rendering 190 sovereign economies.
- Trade balance classification: Surplus Powerhouse, Balanced Partner, or Net Importer.
- Slide-out **Country Dossier Drawer** displaying bilateral partners and multi-year balance trajectories.

### 3. Bilateral Trade Flow & Trade Balance Analysis
- Directional trade breakdown (`Exports`, `Imports`, `Net Balance`, Export Coverage Ratio) across verified bilateral corridors.
- Dynamic server-side sorting, filtering, pagination, and CSV export.

### 4. Country Profile & Comparative Analysis
- National economic profiles with zero-guarded YoY growth metrics, per-user **Pin to Watchlist** toggle, and historical charts.
- Side-by-side **Country Comparison Matrix** analyzing volume disparities and structural balance gaps.

### 5. Product & Commodity Analysis (Pipeline B)
- Dedicated HS-2 commodity intelligence across 12 Harmonized System chapters (`6,272` `product_trade_records`).
- Explicit HTTP `400` rejection of macro `TOTAL` inside Pipeline B and transparent data provenance badges separating verified UN Comtrade syncs (`UN_COMTRADE_API`, `UN_COMTRADE_API_V1`, `UN_COMTRADE_LEGACY_MIGRATION`) from seeded bilateral/annual benchmarks.

### 6. Machine Learning Forecasting Engine & Model Comparison Arena
- **Four Synchronized Forecasting Architectures** benchmarked over **aligned chronological train/test splits**:
  - **Ridge Regression (L2, `alpha=5.0`)**: Regularized autoregressive lag model (`lag_1`, `lag_2`, `lag_3`, `year_idx`) preventing high-variance extrapolations.
  - **Random Forest Regressor (50 trees)**: Non-linear shallow tree ensemble with bootstrap aggregation.
  - **Auto-ARIMA (Box-Jenkins)**: Univariate order search selecting parsimonious $(p, d, q)$ dynamics.
  - **Holt-Winters Exponential Smoothing (ETS)**: State-space damped trend formulation.
- Uniform out-of-sample benchmarking (`MAE`, `RMSE`, `MAPE`, `R²`, holdout `AIC`, `BIC`) against a Naive Historical Mean Baseline, thread-safe 900s prediction TTL cache (automatically invalidated on ingestion), and 2026–2030 projections with 95% confidence intervals.

### 7. Specialized Trade Economic Indices & Network Risk
- **Formalized Indices**: Lafay Trade Balance Index (`TBI`), Revealed Trade Advantage (`RTA`), Grubel-Lloyd Intra-Industry Index (`GLI`), and Hirschman-Herfindahl Index (`HHI`).
- **TCRI Concentration Risk, Hybrid Anomaly Engine & Network Graph**: Composite partner risk scoring, Z-score + historical macro event anomaly detection, multi-year interactive heatmaps, and cross-country synchronization matrices.

### 8. Executive Reporting Engine (PDF & 5-Tab Excel)
- **PDF Briefing Dossiers (ReportLab)**: Multi-page executive dossiers with KPIs, historical tables, ML outlook, **TCRI Risk Tiers**, and **HS-2 Commodity Sector** summaries.
- **Excel Financial Models (XlsxWriter)**: Up to **5 structured tabs** (`Executive Summary`, `Historical Trend`, `ML Predictive Outlook`, `Risk & HS-2 Sectors`, `Methodology & Notes`) with corporate formatting, frozen panes, and conditional styling.

### 9. Armington Scenario Simulator & Commercial Trade Toolkit
- **Armington Elasticity Simulator**: Models bilateral tariff shifts (`-30%` to `+75%`) and macro demand shocks across both macro `TOTAL` and all **12 HS-2 chapters**, computing price pass-through, import contraction, customs revenue, and third-party trade diversion, with **DB-persisted Saved Scenarios** (`GET/POST/DELETE /api/workspace/scenarios`).
- **Trade Intelligence Toolkit (`/toolkit`)**: Duty + freight **Landed-Cost Calculator** and **Alternative Supplier Diversification** finder.

### 10. Grounded AI Trade Copilot
- Global interactive **`TradeCopilotDrawer`** backed by `/api/copilot/ask` with multi-turn session history carry-over (`context_inherited`), zero hallucination guarantees, and structured provenance citations across `SIMULATION`, `FORECAST`, `RISK`, `RANKING`, `COMPARE`, `PRODUCT`, `COUNTRY_PROFILE`, and `GLOBAL_OVERVIEW` intents.

### 11. Live UN Comtrade Ingestion, Migrations & Admin Governance
- Asynchronous UN Comtrade v1 ingestion + CSV upload portal with **bi-directional `v1 <-> v2` macro mirroring** (`trade_records` and `trade_records_v2`), idempotent startup schema migrations (`schema_migrations`), `X-Request-ID` & `X-Process-Time-Ms` telemetry headers, and Admin Console for user provisioning (`POST/PATCH /api/admin/users`) and security audit log inspection (`GET /api/admin/audit-logs`).

### 12. Automated Email Briefings, Alerts & Security Lifecycle
- **Unified Background Scheduler**: Periodically executes due `BriefingSchedule` dispatches and evaluates active `AlertRule` thresholds cleanly inside FastAPI lifespan when `ENABLE_SYNC_SCHEDULER=1`.
- **Enterprise Auth & RBAC**: Bcrypt password hashing, HS256 JWT with `jti` claims revoked in `revoked_tokens` on `/api/auth/logout`, `User.is_active` enforcement, self-service `/api/auth/change-password`, login rate limiting (`429`), strict CORS, security response headers, and `401` React session synchronization.

---

## Architecture & Tech Stack

```
trade-system/
├── .github/workflows/ci.yml  # GitHub Actions (Pytest + oxlint + Vitest + Vite build)
├── backend/
│   ├── app/
│   │   ├── api/              # 22 FastAPI REST routers (incl. auth, admin, copilot, toolkit, workspace)
│   │   ├── ml/               # Aligned 4-model ML/Time-Series engine + TTL cache
│   │   ├── services/         # Pipeline A/B, migration_service, Armington, PDF/XlsxWriter, Copilot
│   │   ├── utils/            # JWT JTI revocation, bcrypt, shared formatters, logging
│   │   ├── config.py         # Environment-aware config (supports isolated ENV_FILE_PATH)
│   │   ├── models.py         # SQLAlchemy ORM (TradeRecordV2, ProductTradeRecord, AuditLog, etc.)
│   │   └── main.py           # FastAPI app factory, security headers, X-Request-ID & latency middleware
│   ├── tests/                # 23 Pytest suites (213 verified tests on isolated SQLite backups)
│   ├── requirements.txt      # Python dependencies
│   ├── Dockerfile            # Python 3.12 non-root container
│   └── run.py                # Server launcher CLI
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios client with 401 session expiration event & runtime URL resolver
│   │   ├── components/       # Layout, Sidebar (Password Rotation), TradeCopilotDrawer, Map, Modals
│   │   ├── context/          # AuthContext & useAuth hook
│   │   ├── pages/            # 16 route pages (15 protected analytics/admin views + LoginPage)
│   │   ├── utils/            # Shared formatters.js
│   │   ├── __tests__/        # Vitest + React Testing Library suite
│   │   └── App.jsx           # Code-split React.lazy routes & AdminRoute RBAC guards
│   ├── vitest.config.js      # Vitest + JSDOM configuration
│   ├── package.json          # React 19, Vite 8.2, Recharts 3, D3, oxlint, Vitest
│   ├── Dockerfile            # Multi-stage Node -> Nginx Alpine container
│   └── nginx.conf            # Nginx reverse proxy & SPA fallback
├── data/
│   ├── backups/              # Timestamped SQLite backup snapshots (gitignored)
│   └── trade_data.db         # SQLite DB (Pipeline A: 5,047 v2 rows / 3,927 W00+TOTAL; Pipeline B: 6,272 HS-2 rows)
├── docs/                     # Industry audit report, screenshots, architecture diagrams
├── docker-compose.yml        # Production-hardened multi-container orchestration
├── render.yaml               # Render infrastructure blueprint
└── fly.toml                  # Fly.io deployment manifest
```

---

## 1-Command Docker Deployment

```powershell
# Windows (PowerShell)
.\deploy.ps1 -Build
```

```bash
# Linux / macOS / Cloud VPS
chmod +x deploy.sh && ./deploy.sh --build
# Or directly:
docker compose up --build -d
```

Once running:
- **Web Interface**: [http://localhost](http://localhost) (or [http://localhost:5173](http://localhost:5173))
- **FastAPI Docs**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: [http://localhost:8000/api/health](http://localhost:8000/api/health)

---

## Manual Local Setup

### 1. Backend
```bash
cd backend
python -m venv venv
.\venv\Scripts\activate   # Windows (or source venv/bin/activate on Linux/macOS)
pip install -r requirements.txt
python run.py --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

### 3. Default Credentials
| Role | Username | Password |
| :--- | :--- | :--- |
| **System Administrator** | `admin` | `Admin@Trade2026!` |
| **Trade Analyst** | `trader` | `Trader@Trade2026!` |

---

## Verification & Quality Checks

### Backend Test Suite (`pytest`)
Runs against an automatically isolated temporary read-only `sqlite3.backup()` snapshot and temporary `.env` path (`tests/conftest.py`), leaving `data/trade_data.db` and workspace `.env` completely untouched:

```bash
cd backend
python -m pytest tests --tb=short -q
```
**Verified Result:** `213 passed in ~102s` (0 failures, 0 skipped across 23 test files).

### Frontend Linting, Unit Tests & Build
```bash
cd frontend
npm test        # Vitest + React Testing Library -> 5 passed (0 failed)
npm run lint    # oxlint across 40 files -> Found 0 warnings and 0 errors
npm run build   # Vite production bundle -> 2,579 modules built cleanly
```

---

## Author

**Dhairyasheel Gaikwad**
- GitHub: [@dhairyasheel37](https://github.com/dhairyasheel37)
- Email: [dhairyasheelgaikwad8@gmail.com](mailto:dhairyasheelgaikwad8@gmail.com)

## License

This project is licensed under the MIT License - see the `LICENSE` file for details.
