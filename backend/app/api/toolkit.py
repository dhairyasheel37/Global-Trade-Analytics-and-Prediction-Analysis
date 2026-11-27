"""
Importer / Exporter Commercial Toolkit API Router:
1. Landed-Cost & Preferential FTA Duty Savings Calculator
2. Partner Diversification Finder (fast-growing alternate buyer/supplier corridors)
"""
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session, aliased
from sqlalchemy import func, desc

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User, ProductTradeRecord, TradeRecordV2, Country, Product
from app.schemas import LandedCostRequest, LandedCostResponse
from app.services.product_comtrade_client import VALID_HS2_CODES

router = APIRouter(prefix="/toolkit", tags=["Importer & Exporter Commercial Toolkit"])

ReporterC = aliased(Country, name="tk_rep")
PartnerC = aliased(Country, name="tk_par")
ProdE = aliased(Product, name="tk_prod")


@router.post("/landed-cost", response_model=LandedCostResponse)
def calculate_landed_cost(
    payload: LandedCostRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Computes exact CIF valuation, MFN vs Preferential (FTA) customs duty,
    border VAT/GST, unit landed cost, and FX stress alongside historical bilateral corridor context.
    """
    rep_iso = payload.reporter_iso.strip().upper()
    par_iso = payload.partner_iso.strip().upper()
    prod_code = payload.product_code.strip().upper()

    if prod_code != "TOTAL" and prod_code not in VALID_HS2_CODES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported product_code '{prod_code}'. Specify 'TOTAL' or a valid 2-digit HS chapter.",
        )

    prod_name = "All Commodities (Macro Total)" if prod_code == "TOTAL" else VALID_HS2_CODES[prod_code]

    freight_usd = payload.fob_value_usd * (payload.freight_pct / 100.0)
    insurance_usd = payload.fob_value_usd * (payload.insurance_pct / 100.0)
    cif_val = payload.fob_value_usd + freight_usd + insurance_usd

    mfn_duty = cif_val * (payload.mfn_tariff_pct / 100.0)
    pref_duty = cif_val * (payload.preferential_tariff_pct / 100.0)
    duty_savings = max(0.0, mfn_duty - pref_duty)

    mfn_vat = (cif_val + mfn_duty) * (payload.vat_gst_pct / 100.0)
    pref_vat = (cif_val + pref_duty) * (payload.vat_gst_pct / 100.0)

    total_mfn = cif_val + mfn_duty + mfn_vat
    total_pref = cif_val + pref_duty + pref_vat
    net_savings = max(0.0, total_mfn - total_pref)

    eff_tax_pct = ((mfn_duty + mfn_vat) / cif_val * 100.0) if cif_val > 0 else 0.0
    unit_mfn = total_mfn / payload.quantity
    unit_pref = total_pref / payload.quantity
    fx_adjusted_mfn = total_mfn * (1.0 + payload.fx_shock_pct / 100.0)

    # Enrich with latest historical corridor imports benchmark
    corridor_val = 0.0
    provenance = "NO_BILATERAL_CORRIDOR_RECORDED"
    if prod_code != "TOTAL":
        row = (
            db.query(ProductTradeRecord.trade_value_usd, ProductTradeRecord.source)
            .filter(
                ProductTradeRecord.reporter_iso == rep_iso,
                ProductTradeRecord.partner_iso == par_iso,
                ProductTradeRecord.commodity_code == prod_code,
                ProductTradeRecord.flow_code == "M",
            )
            .order_by(ProductTradeRecord.year.desc())
            .first()
        )
        if row:
            corridor_val = float(row[0] or 0.0)
            provenance = str(row[1])
    else:
        row = (
            db.query(TradeRecordV2.primary_value, TradeRecordV2.source)
            .join(ReporterC, TradeRecordV2.reporter_id == ReporterC.country_id)
            .join(PartnerC, TradeRecordV2.partner_id == PartnerC.country_id)
            .join(ProdE, TradeRecordV2.product_id == ProdE.product_id)
            .filter(
                ReporterC.iso_code == rep_iso,
                PartnerC.iso_code == par_iso,
                ProdE.product_code == "TOTAL",
                TradeRecordV2.flow_code == "M",
            )
            .order_by(TradeRecordV2.year.desc())
            .first()
        )
        if row:
            corridor_val = float(row[0] or 0.0)
            provenance = str(row[1] or "UN_COMTRADE_BILATERAL")

    return LandedCostResponse(
        reporter_iso=rep_iso,
        partner_iso=par_iso,
        product_code=prod_code,
        product_name=prod_name,
        fob_value_usd=round(payload.fob_value_usd, 2),
        freight_usd=round(freight_usd, 2),
        insurance_usd=round(insurance_usd, 2),
        cif_value_usd=round(cif_val, 2),
        mfn_duty_usd=round(mfn_duty, 2),
        preferential_duty_usd=round(pref_duty, 2),
        duty_savings_usd=round(duty_savings, 2),
        mfn_vat_usd=round(mfn_vat, 2),
        preferential_vat_usd=round(pref_vat, 2),
        total_landed_cost_mfn_usd=round(total_mfn, 2),
        total_landed_cost_pref_usd=round(total_pref, 2),
        net_savings_with_fta_usd=round(net_savings, 2),
        effective_tax_burden_pct=round(eff_tax_pct, 2),
        unit_landed_cost_mfn=round(unit_mfn, 4),
        unit_landed_cost_pref=round(unit_pref, 4),
        fx_adjusted_landed_cost_mfn=round(fx_adjusted_mfn, 2),
        historical_corridor_imports_usd=round(corridor_val, 2),
        corridor_data_provenance=provenance,
    )


@router.get("/diversification")
def find_partner_diversification(
    reporter: str = Query("USA", description="Reporter economy ISO"),
    product: str = Query("85", description="HS-2 product code or 'TOTAL'"),
    flow: str = Query("M", description="'M' for alternate supplier discovery, 'X' for buyer market discovery"),
    limit: int = Query(10, ge=1, le=25),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """
    Ranks bilateral partners by trade volume and multi-year CAGR growth momentum
    to help importers/exporters diversify away from single-country concentration.
    """
    rep_iso = reporter.strip().upper()
    prod_code = product.strip().upper()
    fl = "M" if flow.strip().upper() == "M" else "X"

    if prod_code != "TOTAL" and prod_code not in VALID_HS2_CODES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid HS-2 code '{prod_code}'.",
        )

    partner_series: Dict[str, Dict[str, Any]] = {}
    if prod_code != "TOTAL":
        rows = (
            db.query(
                ProductTradeRecord.partner_iso,
                ProductTradeRecord.partner_name,
                ProductTradeRecord.year,
                ProductTradeRecord.source,
                func.sum(ProductTradeRecord.trade_value_usd).label("val"),
            )
            .filter(
                ProductTradeRecord.reporter_iso == rep_iso,
                ProductTradeRecord.commodity_code == prod_code,
                ProductTradeRecord.flow_code == fl,
                ProductTradeRecord.is_world_partner == False,
                ProductTradeRecord.partner_iso != "W00",
            )
            .group_by(ProductTradeRecord.partner_iso, ProductTradeRecord.partner_name, ProductTradeRecord.year, ProductTradeRecord.source)
            .order_by(ProductTradeRecord.year.asc())
            .all()
        )
        for r in rows:
            entry = partner_series.setdefault(r.partner_iso, {"name": r.partner_name, "years": {}, "source": r.source})
            entry["years"][r.year] = entry["years"].get(r.year, 0.0) + float(r.val or 0.0)
    else:
        rows = (
            db.query(
                PartnerC.iso_code.label("partner_iso"),
                PartnerC.country_name.label("partner_name"),
                TradeRecordV2.year,
                func.sum(TradeRecordV2.primary_value).label("val"),
            )
            .join(ReporterC, TradeRecordV2.reporter_id == ReporterC.country_id)
            .join(PartnerC, TradeRecordV2.partner_id == PartnerC.country_id)
            .join(ProdE, TradeRecordV2.product_id == ProdE.product_id)
            .filter(
                ReporterC.iso_code == rep_iso,
                ProdE.product_code == "TOTAL",
                TradeRecordV2.flow_code == fl,
                PartnerC.iso_code != "W00",
            )
            .group_by(PartnerC.iso_code, PartnerC.country_name, TradeRecordV2.year)
            .order_by(TradeRecordV2.year.asc())
            .all()
        )
        for r in rows:
            entry = partner_series.setdefault(r.partner_iso, {"name": r.partner_name, "years": {}, "source": "UN_COMTRADE_BILATERAL"})
            entry["years"][r.year] = float(r.val or 0.0)

    candidates: List[Dict[str, Any]] = []
    total_latest = 0.0
    for p_iso, info in partner_series.items():
        yrs = sorted(info["years"].keys())
        if not yrs:
            continue
        first_yr, last_yr = yrs[0], yrs[-1]
        first_v, last_v = info["years"][first_yr], info["years"][last_yr]
        total_latest += last_v
        n_yrs = last_yr - first_yr
        cagr = None
        if n_yrs > 0 and first_v > 0 and last_v > 0:
            cagr = round(((last_v / first_v) ** (1.0 / n_yrs) - 1.0) * 100.0, 2)
        candidates.append({
            "partner_iso": p_iso,
            "partner_name": info["name"],
            "latest_year": last_yr,
            "latest_value_usd": round(last_v, 2),
            "cagr_pct": cagr,
            "years_tracked": len(yrs),
            "provenance": info["source"],
        })

    for c in candidates:
        c["corridor_share_pct"] = round((c["latest_value_usd"] / total_latest) * 100.0, 2) if total_latest > 0 else 0.0

    candidates.sort(key=lambda x: x["latest_value_usd"], reverse=True)
    return {
        "reporter_iso": rep_iso,
        "product_code": prod_code,
        "product_name": "All Commodities (Macro Total)" if prod_code == "TOTAL" else VALID_HS2_CODES[prod_code],
        "flow_code": fl,
        "candidates": candidates[:limit],
    }
