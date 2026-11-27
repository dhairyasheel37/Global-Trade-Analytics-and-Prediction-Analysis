"""
Commodity Price Index & Trade Overlay API.
Exposes World Bank benchmark price indices and econometric correlation metrics.
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models import User
from app.services.commodity_service import (
    get_all_benchmarks,
    compute_trade_commodity_correlation,
    sync_world_bank_commodity_data,
)

router = APIRouter(prefix="/commodities", tags=["Commodity Price Benchmarks & Overlay"])


@router.get("/benchmarks")
def get_benchmarks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the World Bank benchmark commodity price catalogue with re-indexed 2014-2025 timelines,
    queried from relational database table `commodity_prices`.
    """
    return get_all_benchmarks(db=db)


@router.get("/correlation")
def get_commodity_correlation(
    reporter: str = Query("USA", description="Reporter ISO code (e.g. 'USA', 'CHN', 'IND')"),
    flow: str = Query("X", description="Flow code: 'X' for Exports, 'M' for Imports"),
    commodity: str = Query("crude_oil", description="Benchmark ID: 'crude_oil', 'wheat', 'copper', 'gold'"),
    start_year: Optional[int] = Query(None, description="Start year filter"),
    end_year: Optional[int] = Query(None, description="End year filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Computes Pearson and Spearman co-movement between country's trade flow and the selected global commodity.
    """
    if not reporter or not reporter.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Reporter ISO code is required.",
        )
    return compute_trade_commodity_correlation(
        db,
        reporter_iso=reporter,
        flow_code=flow,
        commodity_id=commodity,
        start_year=start_year,
        end_year=end_year,
    )


@router.post("/sync")
def sync_commodity_benchmarks(
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    """
    Re-synchronizes curated World Bank Pink Sheet benchmark series into the relational cache (Admin only).
    """
    return sync_world_bank_commodity_data(db)
