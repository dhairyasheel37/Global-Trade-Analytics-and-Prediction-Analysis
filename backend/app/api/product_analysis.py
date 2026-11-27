"""
HS-2 Product Analysis API Router.
Provides dedicated endpoints for the 12 selected UN Comtrade HS-2 product chapters:
10 (Cereals), 27 (Mineral fuels), 29 (Organic chemicals), 30 (Pharmaceuticals),
39 (Plastics), 61 (Knitted apparel), 62 (Woven apparel), 71 (Precious stones/metals),
72 (Iron & steel), 84 (Machinery), 85 (Electronics), 87 (Vehicles).

Strict Isolation Rules:
- Enforces selected HS-2 chapter code.
- Rejects macro 'TOTAL' aggregate requests with HTTP 400.
- Completely isolated from Pipeline A macro trade records (trade_records_v2).
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import ProductProfileResponse
from app.dependencies import get_current_user, require_admin
from app.services.product_service import (
    validate_hs2_category,
    get_categories_list,
    get_summary_kpis,
    get_trend_series,
    get_top_countries_ranking,
    get_bilateral_partners,
    get_concentration_metrics,
    get_growth_analytics,
    get_paginated_records,
)
from app.services.product_sync_service import product_sync_service

router = APIRouter(prefix="/product-analysis", tags=["HS-2 Product Analysis"])


@router.get("/categories")
def get_product_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the official reference list of the 12 supported UN Comtrade HS-2 product chapters.
    """
    return get_categories_list(db)


@router.get("/list")
def get_products_list_compat(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    List endpoint returning the 12 supported HS-2 product chapters.
    """
    cats = get_categories_list(db)
    return [
        {
            "cmd_code": c["hs2_code"],
            "cmd_desc": f"{c['category_name']} (HS {c['hs2_code']})",
            "total_records": c["total_records"],
        }
        for c in cats
    ]


@router.get("/summary")
def get_product_summary(
    product: str = Query(..., description="HS-2 commodity code (e.g. '84', '85', '30')"),
    reporter: Optional[str] = Query(None, description="Reporter ISO (e.g. 'USA', 'CHN') or 'ALL'"),
    partner: Optional[str] = Query(None, description="Partner ISO or 'ALL'"),
    start_year: Optional[int] = Query(None, description="Start year filter"),
    end_year: Optional[int] = Query(None, description="End year filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns global or country-level summary KPIs for the selected HS-2 chapter:
    total exports, total imports, trade balance, YoY growth, and national trade share.
    Strictly rejects code 'TOTAL'.
    """
    try:
        return get_summary_kpis(
            db,
            commodity_code=product,
            reporter=reporter,
            partner=partner,
            start_year=start_year,
            end_year=end_year,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/profile", response_model=ProductProfileResponse)
def get_product_profile(
    product: Optional[str] = Query(None, description="HS-2 commodity code (strictly rejects 'TOTAL')"),
    reporter: Optional[str] = Query(None, description="Reporter ISO"),
    partner: Optional[str] = Query(None, description="Partner ISO"),
    start_year: Optional[int] = Query(None, description="Start year filter"),
    end_year: Optional[int] = Query(None, description="End year filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    HS-2 product profile endpoint strictly isolated to Pipeline B (`product_trade_records`).
    Rejects macro 'TOTAL' with HTTP 400 (use Macro Trade Analysis or Reports for 'TOTAL').
    """
    if not product or not product.strip():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query parameter 'product' is required.")

    try:
        kpis = get_summary_kpis(
            db,
            commodity_code=product,
            reporter=reporter,
            partner=partner,
            start_year=start_year,
            end_year=end_year,
        )
        return ProductProfileResponse(
            cmd_code=kpis["commodity_code"],
            cmd_desc=kpis["commodity_desc"],
            total_exports=kpis["total_exports"],
            total_imports=kpis["total_imports"],
            total_trade_value=kpis["total_trade"],
            trade_balance=kpis["trade_balance"],
            trade_balance_status=kpis["trade_balance_status"],
            export_growth=kpis["export_growth"],
            import_growth=kpis["import_growth"],
            growth_note=None,
            start_year=kpis["start_year"],
            end_year=kpis["end_year"],
            no_data=kpis["no_data"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/trend")
def get_product_trend(
    product: str = Query(..., description="HS-2 commodity code"),
    reporter: Optional[str] = Query(None, description="Reporter ISO or 'ALL'"),
    partner: Optional[str] = Query(None, description="Partner ISO or 'ALL'"),
    start_year: Optional[int] = Query(None, description="Start year filter"),
    end_year: Optional[int] = Query(None, description="End year filter"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns annual historical trend series (exports, imports, balance) for the selected HS-2 chapter.
    """
    try:
        return get_trend_series(
            db,
            commodity_code=product,
            reporter=reporter,
            partner=partner,
            start_year=start_year,
            end_year=end_year,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/top-exporters")
def get_product_top_exporters(
    product: str = Query(..., description="HS-2 commodity code"),
    year: Optional[int] = Query(None, description="Reference year"),
    limit: Optional[int] = Query(10, ge=1, le=50, description="Max ranked items"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns top exporting countries for the selected HS-2 chapter with global category share.
    """
    try:
        return get_top_countries_ranking(db, commodity_code=product, flow_code="X", year=year, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/top-importers")
def get_product_top_importers(
    product: str = Query(..., description="HS-2 commodity code"),
    year: Optional[int] = Query(None, description="Reference year"),
    limit: Optional[int] = Query(10, ge=1, le=50, description="Max ranked items"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns top importing countries for the selected HS-2 chapter with global category share.
    """
    try:
        return get_top_countries_ranking(db, commodity_code=product, flow_code="M", year=year, limit=limit)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/partners")
def get_product_bilateral_partners(
    product: str = Query(..., description="HS-2 commodity code"),
    reporter: str = Query(..., description="Reporter country ISO code"),
    flow: Optional[str] = Query("X", description="Trade flow: 'X' for exports, 'M' for imports"),
    year: Optional[int] = Query(None, description="Reference year"),
    limit: Optional[int] = Query(10, ge=1, le=50, description="Max partner items"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns bilateral trading destinations or origins for a given country and HS-2 chapter.
    Excludes World aggregate records ('W00') to isolate genuine bilateral trade.
    """
    try:
        return get_bilateral_partners(
            db,
            commodity_code=product,
            reporter=reporter,
            flow_code=flow,
            year=year,
            limit=limit,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/country-comparison")
def get_product_country_comparison(
    product: str = Query(..., description="HS-2 commodity code"),
    countries: str = Query(..., description="Comma-separated country ISO codes (e.g. 'USA,CHN,DEU')"),
    start_year: Optional[int] = Query(None, description="Start year"),
    end_year: Optional[int] = Query(None, description="End year"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Compares trade metrics across multiple countries for the selected HS-2 product chapter.
    """
    try:
        code = validate_hs2_category(product)
        country_list = [c.strip().upper() for c in countries.split(",") if c.strip()]
        results = []
        for iso in country_list:
            summary = get_summary_kpis(
                db,
                commodity_code=code,
                reporter=iso,
                partner="W00",
                start_year=start_year,
                end_year=end_year,
            )
            results.append({
                "country_iso": iso,
                "commodity_code": code,
                "total_exports": summary["total_exports"],
                "total_imports": summary["total_imports"],
                "total_trade": summary["total_trade"],
                "trade_balance": summary["trade_balance"],
                "export_growth": summary["export_growth"],
                "import_growth": summary["import_growth"],
                "product_share_of_trade": summary["product_share_of_trade"],
            })
        return results
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/concentration")
def get_product_concentration(
    product: str = Query(..., description="HS-2 commodity code"),
    reporter: str = Query(..., description="Reporter country ISO code"),
    flow: Optional[str] = Query("X", description="Trade flow: 'X' for exports, 'M' for imports"),
    year: Optional[int] = Query(None, description="Reference year"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Computes partner concentration for the selected HS-2 chapter:
    Partner HHI (0-10,000 scale), CR1, CR3, and concentration tier.
    """
    try:
        return get_concentration_metrics(
            db,
            commodity_code=product,
            reporter=reporter,
            flow_code=flow or "X",
            year=year,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/growth")
def get_product_growth(
    product: str = Query(..., description="HS-2 commodity code"),
    reporter: Optional[str] = Query(None, description="Reporter ISO code"),
    start_year: Optional[int] = Query(None, description="Start year"),
    end_year: Optional[int] = Query(None, description="End year"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Calculates multi-year compound annual growth rate (CAGR) and annual momentum for the HS-2 chapter.
    """
    try:
        return get_growth_analytics(
            db,
            commodity_code=product,
            reporter=reporter,
            start_year=start_year,
            end_year=end_year,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/records")
def get_product_records(
    product: str = Query(..., description="HS-2 commodity code"),
    reporter: Optional[str] = Query(None, description="Reporter ISO filter"),
    partner: Optional[str] = Query(None, description="Partner ISO filter"),
    flow: Optional[str] = Query(None, description="Flow filter ('M' or 'X')"),
    year: Optional[int] = Query(None, description="Reference year filter"),
    page: Optional[int] = Query(1, ge=1, description="Page number"),
    page_size: Optional[int] = Query(15, ge=1, le=100, description="Records per page"),
    sort_by: Optional[str] = Query("trade_value_usd", description="Column to sort by"),
    sort_order: Optional[str] = Query("desc", description="Sort order: 'asc' or 'desc'"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns server-side paginated, searchable, sortable list of genuine HS-2 product trade records.
    """
    try:
        return get_paginated_records(
            db,
            commodity_code=product,
            reporter=reporter,
            partner=partner,
            flow=flow,
            year=year,
            page=page or 1,
            page_size=page_size or 15,
            sort_by=sort_by or "trade_value_usd",
            sort_order=sort_order or "desc",
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/coverage")
def get_product_coverage(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the comprehensive data availability and synchronization coverage matrix
    for all 12 HS-2 product chapters.
    """
    return product_sync_service.get_coverage_matrix(db)


@router.post("/sync")
async def trigger_product_sync(
    product: Optional[str] = Query(None, description="HS-2 code to sync, or omit for all 12"),
    year: Optional[int] = Query(None, description="Specific year to sync"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    """
    Admin-only endpoint to trigger asynchronous UN Comtrade data synchronization for HS-2 chapters.
    """
    if product and product.upper() == "TOTAL":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot sync macro 'TOTAL' via Product Analysis sync. Use Macro Data Management.",
        )
    log = await product_sync_service.execute_sync(db, commodity_code=product, year=year)
    return {
        "status": log.status,
        "sync_id": log.id,
        "commodity_code": log.commodity_code,
        "records_fetched": log.records_fetched,
        "records_inserted": log.records_inserted,
        "details": log.details,
    }
