import os
import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_ENV, CORS_ORIGINS, IS_DEFAULT_SECRET

from app.api.health import router as health_router
from app.api.data import router as data_router
from app.api.auth import router as auth_router
from app.api.admin import router as admin_router
from app.api.dashboard import router as dashboard_router
from app.api.trade_analysis import router as trade_analysis_router
from app.api.country_analysis import router as country_analysis_router
from app.api.country_comparison import router as country_comparison_router
from app.api.product_analysis import router as product_analysis_router
from app.api.trade_balance import router as trade_balance_router
from app.api.prediction import router as prediction_router
from app.api.data_management import router as data_management_router
from app.api.reports import router as reports_router
from app.api.about import router as about_router
from app.api.map import router as map_router
from app.api.economic_metrics import router as economic_metrics_router
from app.api.simulator import router as simulator_router
from app.api.alerts import router as alerts_router
from app.api.commodities import router as commodities_router
from app.api.copilot import router as copilot_router
from app.api.toolkit import router as toolkit_router
from app.api.workspace import router as workspace_router
from app.database import init_db, SessionLocal
from app.services.sync_service import sync_service
from app.services.seed_analytics_data import seed_all_analytics_data
from app.services.seed_product_data import seed_product_module_data
from app.utils.auth import seed_default_users
from app.utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown procedures."""
    logger.info("Initializing Global Trade Analysis Backend Service...")
    init_db()
    
    # Seed default user accounts and analytics benchmark data
    db = SessionLocal()
    try:
        seed_default_users(db)
        seed_all_analytics_data(db)
        seed_product_module_data(db)
    finally:
        db.close()

    # Start automated UN Comtrade background sync scheduler only if enabled (default OFF)
    if os.getenv("ENABLE_SYNC_SCHEDULER") == "1":
        sync_service.start_scheduler()

    if IS_DEFAULT_SECRET and APP_ENV in ("production", "prod", "staging"):
        logger.warning(
            "[SECURITY] Default development JWT_SECRET_KEY is active in '%s' mode. "
            "Configure a strong random JWT_SECRET_KEY environment variable immediately.",
            APP_ENV,
        )

    logger.info("Application startup complete.")
    yield
    # Stop background sync scheduler cleanly
    sync_service.stop_scheduler()
    logger.info("Application shutdown.")

app = FastAPI(
    title="Global Trade Analysis & Prediction API",
    description="Data ingestion, validation, cleaning, storage, authentication, analytical dashboard, trade analysis, country profile, product analysis, trade balance, and machine learning prediction layer for global trade data.",
    version="1.12.0",
    lifespan=lifespan,
)

# Enable strict CORS for frontend integration (credentials disabled if wildcard configured)
_has_wildcard = "*" in CORS_ORIGINS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS if not _has_wildcard else ["*"],
    allow_credentials=not _has_wildcard,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)


@app.middleware("http")
async def add_security_and_timing_headers(request: Request, call_next):
    request_id = uuid.uuid4().hex[:12]
    start_ts = time.perf_counter()
    response = await call_next(request)
    elapsed_ms = round((time.perf_counter() - start_ts) * 1000.0, 2)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time-Ms"] = str(elapsed_ms)
    return response

# Mount API routers
app.include_router(health_router, prefix="/api")
app.include_router(data_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(dashboard_router, prefix="/api")
app.include_router(trade_analysis_router, prefix="/api")
app.include_router(country_analysis_router, prefix="/api")
app.include_router(country_comparison_router, prefix="/api")
app.include_router(product_analysis_router, prefix="/api")
app.include_router(trade_balance_router, prefix="/api")
app.include_router(prediction_router, prefix="/api")
app.include_router(data_management_router, prefix="/api")
app.include_router(reports_router, prefix="/api")
app.include_router(about_router, prefix="/api")
app.include_router(map_router, prefix="/api")
app.include_router(economic_metrics_router, prefix="/api")
app.include_router(simulator_router, prefix="/api")
app.include_router(alerts_router, prefix="/api")
app.include_router(commodities_router, prefix="/api")
app.include_router(copilot_router, prefix="/api")
app.include_router(toolkit_router, prefix="/api")
app.include_router(workspace_router, prefix="/api")

@app.get("/")
def root():
    return {
        "service": "Global Trade Analysis and Prediction System API",
        "phase": "Phase 12 - Final System Audit & Full Integration",
        "documentation": "/docs",
        "health_check": "/api/health",
        "data_summary": "/api/data/summary",
        "dashboard_kpis": "/api/dashboard/kpis",
        "prediction_predict": "/api/prediction/predict?reporter=USA&flow=X",
    }
