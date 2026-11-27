from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text

from ..database import get_db
from ..models import TradeRecord, TradeRecordV2, ProductTradeRecord
from ..schemas import HealthResponse
from ..services.sync_service import sync_service

router = APIRouter()

@router.get("/health", response_model=HealthResponse, tags=["System"])
def get_health(db: Session = Depends(get_db)):
    """
    Health check endpoint returning system status, database connectivity,
    and pipeline table counts across Pipeline A (TradeRecord / TradeRecordV2) and Pipeline B (HS-2).
    """
    db_status = "connected"
    record_count = 0
    v2_count = 0
    product_count = 0
    try:
        db.execute(text("SELECT 1"))
        record_count = db.query(TradeRecord).count()
        v2_count = db.query(TradeRecordV2).count()
        product_count = db.query(ProductTradeRecord).count()
    except Exception as e:
        db_status = f"error: {str(e)}"

    return HealthResponse(
        status="healthy" if db_status == "connected" else "degraded",
        timestamp=datetime.now(timezone.utc),
        database=db_status,
        total_records=record_count,
        v2_records=v2_count,
        product_records=product_count,
        scheduler_enabled=bool(sync_service.scheduler_enabled),
    )
