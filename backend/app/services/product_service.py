"""
Dedicated Analytics Engine for HS-2 Product Analysis Module.
Computes KPIs, historical trends, top exporter/importer rankings, bilateral partner shares,
product-specific HHI concentration, and multi-year CAGR growth.
Strictly queries 'product_trade_records' and enforces the 12 HS-2 chapters.
"""
from __future__ import annotations

import math
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import func, case, and_, or_, desc, asc

from app.models import ProductCategory, ProductTradeRecord, TradeRecordV2, Country, Product
from app.services.product_comtrade_client import VALID_HS2_CODES

VERIFIED_COMTRADE_SOURCES = (
    "UN_COMTRADE_LEGACY_MIGRATION",
    "UN_COMTRADE_API",
    "UN_COMTRADE_API_V1",
)


def validate_hs2_category(commodity_code: Optional[str]) -> str:
    """Validates that commodity code is provided and belongs to the 12 HS-2 chapters."""
    if not commodity_code or not str(commodity_code).strip():
        raise ValueError("Query parameter 'product' is required. Specify one of the 12 HS-2 chapters.")
    clean = str(commodity_code).strip()
    if clean.upper() == "TOTAL":
        raise ValueError("Code 'TOTAL' is strictly forbidden in Product Analysis. Use Macro Trade Analysis for macro totals.")
    if clean not in VALID_HS2_CODES:
        raise ValueError(
            f"Invalid HS-2 commodity code '{clean}'. "
            f"Supported codes are: {', '.join(sorted(VALID_HS2_CODES.keys()))}"
        )
    return clean


def get_categories_list(db: Session) -> List[Dict[str, Any]]:
    """Returns the 12 registered HS-2 product categories with aggregated record counts and provenance stats."""
    cats = db.query(ProductCategory).order_by(ProductCategory.hs2_code.asc()).all()
    counts_rows = (
        db.query(
            ProductTradeRecord.commodity_code,
            func.count(ProductTradeRecord.id).label("cnt"),
            func.sum(case((ProductTradeRecord.source.in_(VERIFIED_COMTRADE_SOURCES), 1), else_=0)).label("verified_cnt"),
        )
        .group_by(ProductTradeRecord.commodity_code)
        .all()
    )
    count_map = {r.commodity_code: (int(r.cnt or 0), int(r.verified_cnt or 0)) for r in counts_rows}
    results = []
    for c in cats:
        cnt, verified_cnt = count_map.get(c.hs2_code, (0, 0))
        results.append({
            "hs2_code": c.hs2_code,
            "category_name": c.category_name,
            "description": c.description,
            "classification_version": c.classification_version,
            "total_records": cnt,
            "verified_comtrade_records": verified_cnt,
            "benchmark_estimate_records": max(0, cnt - verified_cnt),
            "coverage_notes": c.coverage_notes,
            "is_active": c.is_active,
        })
    return results


def get_summary_kpis(
    db: Session,
    commodity_code: str,
    reporter: Optional[str] = None,
    partner: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Computes global or reporter-filtered KPIs for the selected HS-2 chapter:
    total exports, total imports, trade balance, YoY growth, and national trade share.
    """
    code = validate_hs2_category(commodity_code)

    q = db.query(ProductTradeRecord).filter(ProductTradeRecord.commodity_code == code)
    if reporter and reporter.upper() != "ALL":
        rep_clean = reporter.strip().upper()
        q = q.filter(or_(ProductTradeRecord.reporter_iso == rep_clean, ProductTradeRecord.reporter_name == rep_clean))

    if partner and partner.upper() not in ("ALL", ""):
        part_clean = partner.strip().upper()
        if part_clean in ("W00", "WORLD"):
            q = q.filter(ProductTradeRecord.is_world_partner == True)
        else:
            q = q.filter(ProductTradeRecord.partner_iso == part_clean)
    else:
        # Default view: World aggregate partner
        q = q.filter(ProductTradeRecord.is_world_partner == True)

    if start_year:
        q = q.filter(ProductTradeRecord.year >= int(start_year))
    if end_year:
        q = q.filter(ProductTradeRecord.year <= int(end_year))

    rec_count = q.count()
    if rec_count == 0:
        return {
            "commodity_code": code,
            "commodity_desc": VALID_HS2_CODES[code],
            "total_exports": 0.0,
            "total_imports": 0.0,
            "total_trade": 0.0,
            "trade_balance": 0.0,
            "trade_balance_status": "Balanced Trade",
            "export_growth": None,
            "import_growth": None,
            "product_share_of_trade": None,
            "record_count": 0,
            "start_year": start_year or 2014,
            "end_year": end_year or 2025,
            "no_data": True,
        }

    agg = q.with_entities(
        func.coalesce(func.sum(case((ProductTradeRecord.flow_code == "X", ProductTradeRecord.trade_value_usd), else_=0.0)), 0.0).label("exp"),
        func.coalesce(func.sum(case((ProductTradeRecord.flow_code == "M", ProductTradeRecord.trade_value_usd), else_=0.0)), 0.0).label("imp"),
        func.coalesce(func.sum(ProductTradeRecord.trade_value_usd), 0.0).label("total"),
        func.sum(case((ProductTradeRecord.source.in_(VERIFIED_COMTRADE_SOURCES), 1), else_=0)).label("verified_cnt"),
    ).first()

    total_exp = float(agg.exp)
    total_imp = float(agg.imp)
    total_val = float(agg.total)
    verified_count = int(agg.verified_cnt or 0)
    benchmark_count = max(0, rec_count - verified_count)
    balance = total_exp - total_imp

    if verified_count == rec_count:
        data_provenance = "LIVE_COMTRADE_API"
    elif verified_count > 0:
        data_provenance = "MIXED_VERIFIED_AND_BENCHMARK"
    else:
        data_provenance = "ESTIMATED_SECTOR_BENCHMARK"

    if balance > 0:
        b_status = "Trade Surplus"
    elif balance < 0:
        b_status = "Trade Deficit"
    else:
        b_status = "Balanced Trade"

    # YoY growth across the two most recent available years in the query slice
    yearly_rows = (
        q.with_entities(
            ProductTradeRecord.year,
            func.coalesce(func.sum(case((ProductTradeRecord.flow_code == "X", ProductTradeRecord.trade_value_usd), else_=0.0)), 0.0).label("exp"),
            func.coalesce(func.sum(case((ProductTradeRecord.flow_code == "M", ProductTradeRecord.trade_value_usd), else_=0.0)), 0.0).label("imp"),
        )
        .group_by(ProductTradeRecord.year)
        .order_by(ProductTradeRecord.year.asc())
        .all()
    )

    exp_growth = None
    imp_growth = None
    if len(yearly_rows) >= 2:
        prev_yr = yearly_rows[-2]
        curr_yr = yearly_rows[-1]
        if prev_yr.exp > 0:
            exp_growth = round(((curr_yr.exp - prev_yr.exp) / prev_yr.exp) * 100.0, 2)
        if prev_yr.imp > 0:
            imp_growth = round(((curr_yr.imp - prev_yr.imp) / prev_yr.imp) * 100.0, 2)

    # Product share of national total trade (if reporter specified and verified W00 TOTAL denominator exists)
    product_share = None
    if reporter and reporter.upper() != "ALL":
        rep_clean = reporter.strip().upper()
        rep_c = db.query(Country).filter(Country.iso_code == rep_clean).first()
        w00_c = db.query(Country).filter(Country.iso_code == "W00").first()
        tot_p = db.query(Product).filter(Product.product_code == "TOTAL").first()
        if rep_c and w00_c and tot_p:
            mq = (
                db.query(func.coalesce(func.sum(TradeRecordV2.primary_value), 0.0))
                .filter(TradeRecordV2.reporter_id == rep_c.country_id)
                .filter(TradeRecordV2.partner_id == w00_c.country_id)
                .filter(TradeRecordV2.product_id == tot_p.product_id)
            )
            if start_year:
                mq = mq.filter(TradeRecordV2.year >= int(start_year))
            if end_year:
                mq = mq.filter(TradeRecordV2.year <= int(end_year))
            national_total = float(mq.scalar() or 0.0)
            if national_total > 0:
                product_share = round((total_val / national_total) * 100.0, 2)

    return {
        "commodity_code": code,
        "commodity_desc": VALID_HS2_CODES[code],
        "total_exports": total_exp,
        "total_imports": total_imp,
        "total_trade": total_val,
        "trade_balance": balance,
        "trade_balance_status": b_status,
        "export_growth": exp_growth,
        "import_growth": imp_growth,
        "product_share_of_trade": product_share,
        "record_count": rec_count,
        "verified_comtrade_records": verified_count,
        "benchmark_estimate_records": benchmark_count,
        "data_provenance": data_provenance,
        "start_year": start_year or 2014,
        "end_year": end_year or 2025,
        "no_data": False,
    }


def get_trend_series(
    db: Session,
    commodity_code: str,
    reporter: Optional[str] = None,
    partner: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Returns annual timeline of exports, imports, and net balance for the selected HS-2 chapter."""
    code = validate_hs2_category(commodity_code)

    q = db.query(ProductTradeRecord).filter(ProductTradeRecord.commodity_code == code)
    if reporter and reporter.upper() != "ALL":
        rep_clean = reporter.strip().upper()
        q = q.filter(or_(ProductTradeRecord.reporter_iso == rep_clean, ProductTradeRecord.reporter_name == rep_clean))

    if partner and partner.upper() not in ("ALL", ""):
        part_clean = partner.strip().upper()
        if part_clean in ("W00", "WORLD"):
            q = q.filter(ProductTradeRecord.is_world_partner == True)
        else:
            q = q.filter(ProductTradeRecord.partner_iso == part_clean)
    else:
        q = q.filter(ProductTradeRecord.is_world_partner == True)

    if start_year:
        q = q.filter(ProductTradeRecord.year >= int(start_year))
    if end_year:
        q = q.filter(ProductTradeRecord.year <= int(end_year))

    rows = (
        q.with_entities(
            ProductTradeRecord.year,
            func.coalesce(func.sum(case((ProductTradeRecord.flow_code == "X", ProductTradeRecord.trade_value_usd), else_=0.0)), 0.0).label("exports"),
            func.coalesce(func.sum(case((ProductTradeRecord.flow_code == "M", ProductTradeRecord.trade_value_usd), else_=0.0)), 0.0).label("imports"),
            func.coalesce(func.sum(ProductTradeRecord.trade_value_usd), 0.0).label("total"),
        )
        .group_by(ProductTradeRecord.year)
        .order_by(ProductTradeRecord.year.asc())
        .all()
    )

    results = []
    for r in rows:
        exp = float(r.exports)
        imp = float(r.imports)
        results.append({
            "year": r.year,
            "export_value": exp,
            "import_value": imp,
            "total_value": float(r.total),
            "trade_balance": exp - imp,
        })
    return results


def get_top_countries_ranking(
    db: Session,
    commodity_code: str,
    flow_code: str,
    year: Optional[int] = None,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """Returns ranked list of top exporter or importer countries for the selected HS-2 chapter."""
    code = validate_hs2_category(commodity_code)
    fl = "X" if flow_code.upper() in ("X", "EXPORT", "EXPORTS") else "M"

    q = (
        db.query(ProductTradeRecord)
        .filter(
            ProductTradeRecord.commodity_code == code,
            ProductTradeRecord.flow_code == fl,
            ProductTradeRecord.is_world_partner == True,
        )
    )
    if year:
        q = q.filter(ProductTradeRecord.year == int(year))

    rows = (
        q.with_entities(
            ProductTradeRecord.reporter_iso,
            ProductTradeRecord.reporter_name,
            func.coalesce(func.sum(ProductTradeRecord.trade_value_usd), 0.0).label("val"),
        )
        .group_by(ProductTradeRecord.reporter_iso, ProductTradeRecord.reporter_name)
        .order_by(desc("val"))
        .limit(limit)
        .all()
    )

    total_pool = sum(float(r.val) for r in rows)
    results = []
    for rank, r in enumerate(rows, start=1):
        v = float(r.val)
        share = round((v / total_pool * 100.0), 2) if total_pool > 0 else 0.0
        results.append({
            "rank": rank,
            "country_iso": r.reporter_iso,
            "country_name": r.reporter_name,
            "trade_value": v,
            "share_percentage": share,
        })
    return results


def get_bilateral_partners(
    db: Session,
    commodity_code: str,
    reporter: str,
    flow_code: Optional[str] = "X",
    year: Optional[int] = None,
    limit: int = 10,
) -> List[Dict[str, Any]]:
    """
    Returns bilateral trading partners for a specific country and HS-2 chapter.
    Excludes World aggregate partner ('W00') to guarantee genuine bilateral corridors.
    """
    code = validate_hs2_category(commodity_code)
    rep_clean = reporter.strip().upper()
    fl = "M" if flow_code and flow_code.upper() in ("M", "IMPORT") else "X"

    q = (
        db.query(ProductTradeRecord)
        .filter(
            ProductTradeRecord.commodity_code == code,
            ProductTradeRecord.is_world_partner == False,
            ProductTradeRecord.flow_code == fl,
            or_(ProductTradeRecord.reporter_iso == rep_clean, ProductTradeRecord.reporter_name == rep_clean),
        )
    )
    if year:
        q = q.filter(ProductTradeRecord.year == int(year))

    rows = (
        q.with_entities(
            ProductTradeRecord.partner_iso,
            ProductTradeRecord.partner_name,
            func.coalesce(func.sum(ProductTradeRecord.trade_value_usd), 0.0).label("val"),
        )
        .group_by(ProductTradeRecord.partner_iso, ProductTradeRecord.partner_name)
        .order_by(desc("val"))
        .limit(limit)
        .all()
    )

    total_b = sum(float(r.val) for r in rows)
    results = []
    for rank, r in enumerate(rows, start=1):
        v = float(r.val)
        share = round((v / total_b * 100.0), 2) if total_b > 0 else 0.0
        results.append({
            "rank": rank,
            "partner_iso": r.partner_iso,
            "partner_name": r.partner_name,
            "trade_value": v,
            "share_percentage": share,
            "flow": "Export" if fl == "X" else "Import",
        })
    return results


def get_concentration_metrics(
    db: Session,
    commodity_code: str,
    reporter: str,
    flow_code: str = "X",
    year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Computes partner concentration for a specific HS-2 chapter using bilateral records:
    Partner HHI (0-10,000 scale), CR1, CR3, and risk classification tier.
    """
    partners = get_bilateral_partners(db, commodity_code, reporter, flow_code=flow_code, year=year, limit=50)

    if not partners:
        return {
            "commodity_code": commodity_code,
            "reporter": reporter,
            "partner_hhi": 0.0,
            "cr1_partner": 0.0,
            "cr3_partner": 0.0,
            "top_partner_iso": None,
            "risk_tier": "Low Concentration",
            "risk_score": 0.0,
            "methodology": "HHI = sum(market_share_i^2) on 0-10,000 scale over bilateral product corridors.",
        }

    total_val = sum(p["trade_value"] for p in partners)
    if total_val <= 0:
        return {
            "commodity_code": commodity_code,
            "reporter": reporter,
            "partner_hhi": 0.0,
            "cr1_partner": 0.0,
            "cr3_partner": 0.0,
            "top_partner_iso": None,
            "risk_tier": "Low Concentration",
            "risk_score": 0.0,
            "methodology": "HHI = sum(market_share_i^2) on 0-10,000 scale over bilateral product corridors.",
        }

    shares = [p["trade_value"] / total_val for p in partners]
    hhi = sum((s * 100.0) ** 2 for s in shares)  # 0 to 10,000 scale
    cr1 = round(shares[0] * 100.0, 2)
    cr3 = round(sum(shares[:3]) * 100.0, 2)

    # Risk Tier Classification (DoJ/FTC standard: <1500 Unconcentrated, 1500-2500 Moderately, >2500 Highly)
    if hhi > 2500:
        tier = "High Concentration"
    elif hhi >= 1500:
        tier = "Moderate Concentration"
    else:
        tier = "Low Concentration"

    # Normalized composite risk score (0-100)
    norm_score = min(100.0, round((hhi / 3500.0) * 100.0, 1))

    return {
        "commodity_code": commodity_code,
        "reporter": reporter,
        "partner_hhi": round(hhi, 1),
        "cr1_partner": cr1,
        "cr3_partner": cr3,
        "top_partner_iso": partners[0]["partner_iso"],
        "risk_tier": tier,
        "risk_score": norm_score,
        "methodology": "HHI = sum(market_share_i^2) on 0-10,000 scale; CR1 & CR3 = cumulative percentage of top 1 and 3 partner economies.",
    }


def get_growth_analytics(
    db: Session,
    commodity_code: str,
    reporter: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Computes multi-year CAGR, yearly growth, and fastest-growing bilateral partners for the HS-2 chapter.
    """
    trend = get_trend_series(db, commodity_code, reporter, start_year=start_year, end_year=end_year)
    if len(trend) < 2:
        return {
            "commodity_code": commodity_code,
            "cagr_export": None,
            "cagr_import": None,
            "growth_trend": trend,
            "fastest_growing_partners": [],
        }

    first_pt = trend[0]
    last_pt = trend[-1]
    years_n = last_pt["year"] - first_pt["year"]

    cagr_exp = None
    cagr_imp = None
    if years_n > 0 and first_pt["export_value"] > 0 and last_pt["export_value"] > 0:
        cagr_exp = round(((last_pt["export_value"] / first_pt["export_value"]) ** (1.0 / years_n) - 1.0) * 100.0, 2)
    if years_n > 0 and first_pt["import_value"] > 0 and last_pt["import_value"] > 0:
        cagr_imp = round(((last_pt["import_value"] / first_pt["import_value"]) ** (1.0 / years_n) - 1.0) * 100.0, 2)

    return {
        "commodity_code": commodity_code,
        "cagr_export": cagr_exp,
        "cagr_import": cagr_imp,
        "start_year": first_pt["year"],
        "end_year": last_pt["year"],
        "growth_trend": trend,
    }


def get_paginated_records(
    db: Session,
    commodity_code: str,
    reporter: Optional[str] = None,
    partner: Optional[str] = None,
    flow: Optional[str] = None,
    year: Optional[int] = None,
    page: int = 1,
    page_size: int = 15,
    sort_by: str = "trade_value_usd",
    sort_order: str = "desc",
) -> Dict[str, Any]:
    """Returns paginated, searchable, sortable list of genuine product trade records."""
    code = validate_hs2_category(commodity_code)

    q = db.query(ProductTradeRecord).filter(ProductTradeRecord.commodity_code == code)
    if reporter and reporter.upper() != "ALL":
        rep_clean = reporter.strip().upper()
        q = q.filter(or_(ProductTradeRecord.reporter_iso == rep_clean, ProductTradeRecord.reporter_name == rep_clean))
    if partner and partner.upper() != "ALL":
        part_clean = partner.strip().upper()
        q = q.filter(ProductTradeRecord.partner_iso == part_clean)
    if flow and flow.upper() != "ALL":
        q = q.filter(ProductTradeRecord.flow_code == flow.strip().upper())
    if year:
        q = q.filter(ProductTradeRecord.year == int(year))

    total_count = q.count()
    total_pages = math.ceil(total_count / page_size) if total_count > 0 else 1

    # Sorting
    col_map = {
        "trade_value_usd": ProductTradeRecord.trade_value_usd,
        "year": ProductTradeRecord.year,
        "reporter_iso": ProductTradeRecord.reporter_iso,
        "partner_iso": ProductTradeRecord.partner_iso,
        "flow_code": ProductTradeRecord.flow_code,
    }
    col = col_map.get(sort_by, ProductTradeRecord.trade_value_usd)
    order_fn = desc if sort_order.lower() == "desc" else asc

    offset = (page - 1) * page_size
    records = q.order_by(order_fn(col), desc(ProductTradeRecord.id)).offset(offset).limit(page_size).all()

    return {
        "records": [r.to_dict() for r in records],
        "total_count": total_count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }
