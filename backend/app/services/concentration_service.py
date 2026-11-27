"""
Trade Concentration Risk Index (TCRI) & Economic Vulnerability Service.
Computes Bilateral Partner HHI, CR1/CR3 Dependency Ratios across Exports and Imports,
and a composite 0-100 Trade Concentration Risk Score using ONLY TOTAL trade observations.
"""
from collections import defaultdict
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session, aliased
from sqlalchemy import func, or_, desc

from app.models import TradeRecordV2, Country, Product

ReporterCountry = aliased(Country, name="reporter_country_risk")
PartnerCountry = aliased(Country, name="partner_country_risk")
ProductEntity = aliased(Product, name="product_entity_risk")


def _get_risk_tier(score: float, is_available: bool = True) -> Dict[str, str]:
    if not is_available:
        return {
            "tier": "Bilateral Data Unavailable",
            "color": "#64748b",
            "description": "Bilateral partner disaggregation is unavailable for this economy/year (World W00 aggregate only).",
        }
    if score >= 75.0:
        return {"tier": "Severe Risk", "color": "#ef4444", "description": "Hyper-dependent bilateral trade profile with critical vulnerability to external partner disruption."}
    elif score >= 50.0:
        return {"tier": "High Risk", "color": "#f97316", "description": "Elevated geographic trade concentration; significant exposure to counterparty shocks."}
    elif score >= 25.0:
        return {"tier": "Moderate Risk", "color": "#eab308", "description": "Balanced trade diversification with moderate bilateral partner clustering."}
    else:
        return {"tier": "Low Risk", "color": "#10b981", "description": "Highly diversified multi-market trade portfolio with resilient risk dispersion."}


def _compute_metrics_from_grouped_rows(
    rep_iso: str,
    rep_name: str,
    target_year: int,
    export_rows: List[tuple],
    import_rows: List[tuple],
) -> Dict[str, Any]:
    """Computes HHI, CR1, CR3, and composite TCRI purely from real bilateral rows (never fabricates fallbacks)."""
    export_sorted = sorted(export_rows, key=lambda r: float(r[2] or 0.0), reverse=True)
    import_sorted = sorted(import_rows, key=lambda r: float(r[2] or 0.0), reverse=True)

    total_export = sum(float(r[2] or 0.0) for r in export_sorted)
    total_import = sum(float(r[2] or 0.0) for r in import_sorted)
    is_bilateral_available = (total_export > 0.0) or (total_import > 0.0)

    top_partners = []
    partner_hhi = 0.0
    cr1_partner = 0.0
    cr3_partner = 0.0
    if total_export > 0:
        for idx, (p_iso, p_name, val) in enumerate(export_sorted):
            v = float(val or 0.0)
            share = v / total_export
            partner_hhi += (share * 100.0) ** 2
            if idx < 5:
                top_partners.append({
                    "partner_iso": p_iso,
                    "partner_name": p_name,
                    "value_usd_b": round(v / 1e9, 3),
                    "share_pct": round(share * 100.0, 2),
                })
        cr1_partner = round((float(export_sorted[0][2]) / total_export) * 100.0, 2)
        cr3_partner = round((sum(float(r[2]) for r in export_sorted[:3]) / total_export) * 100.0, 2)

    top_import_partners = []
    import_partner_hhi = 0.0
    import_cr1 = 0.0
    import_cr3 = 0.0
    if total_import > 0:
        for idx, (p_iso, p_name, val) in enumerate(import_sorted):
            v = float(val or 0.0)
            share = v / total_import
            import_partner_hhi += (share * 100.0) ** 2
            if idx < 5:
                top_import_partners.append({
                    "partner_iso": p_iso,
                    "partner_name": p_name,
                    "value_usd_b": round(v / 1e9, 3),
                    "share_pct": round(share * 100.0, 2),
                })
        import_cr1 = round((float(import_sorted[0][2]) / total_import) * 100.0, 2)
        import_cr3 = round((sum(float(r[2]) for r in import_sorted[:3]) / total_import) * 100.0, 2)

    # Composite TCRI over available bilateral side(s)
    eff_hhi = partner_hhi if total_export > 0 else import_partner_hhi
    eff_cr1 = cr1_partner if total_export > 0 else import_cr1
    eff_cr3 = cr3_partner if total_export > 0 else import_cr3

    if is_bilateral_available:
        norm_partner_hhi = min(100.0, eff_hhi / 100.0)
        tcri_score = round(0.55 * norm_partner_hhi + 0.30 * eff_cr1 + 0.15 * eff_cr3, 1)
        tcri_score = max(0.0, min(100.0, tcri_score))
    else:
        tcri_score = 0.0

    tier_info = _get_risk_tier(tcri_score, is_available=is_bilateral_available)

    return {
        "reporter": rep_iso,
        "reporter_name": rep_name,
        "year": target_year,
        "is_bilateral_available": is_bilateral_available,
        "tcri_score": tcri_score,
        "risk_tier": tier_info["tier"],
        "risk_color": tier_info["color"],
        "tier_description": tier_info["description"],
        "partner_hhi": round(partner_hhi, 1),
        "product_hhi": 0.0,
        "cr1_partner": cr1_partner,
        "cr3_partner": cr3_partner,
        "import_partner_hhi": round(import_partner_hhi, 1),
        "import_cr1": import_cr1,
        "import_cr3": import_cr3,
        "top_partners": top_partners,
        "top_import_partners": top_import_partners,
        "top_products": [],
    }


def compute_country_concentration_risk(
    db: Session,
    reporter_iso: str,
    year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Computes bilateral partner concentration metrics and composite TCRI score.
    Strictly uses TOTAL merchandise aggregate observations (cmdCode == 'TOTAL').
    """
    rep_clean = reporter_iso.upper().strip()

    rep_country = (
        db.query(Country)
        .filter(or_(Country.iso_code == rep_clean, Country.country_name == rep_clean))
        .first()
    )
    if not rep_country:
        return _compute_metrics_from_grouped_rows(rep_clean, rep_clean, year or 2024, [], [])

    if not year:
        latest_bilateral_year = (
            db.query(func.max(TradeRecordV2.year))
            .join(PartnerCountry, TradeRecordV2.partner_id == PartnerCountry.country_id)
            .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
            .filter(
                TradeRecordV2.reporter_id == rep_country.country_id,
                PartnerCountry.iso_code != "W00",
                ProductEntity.product_code == "TOTAL",
            )
            .scalar()
        )
        if latest_bilateral_year is not None:
            target_year = latest_bilateral_year
        else:
            latest_year = (
                db.query(func.max(TradeRecordV2.year))
                .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
                .filter(
                    TradeRecordV2.reporter_id == rep_country.country_id,
                    ProductEntity.product_code == "TOTAL",
                )
                .scalar()
            )
            target_year = latest_year or 2024
    else:
        target_year = year

    rows = (
        db.query(
            TradeRecordV2.flow_code,
            PartnerCountry.iso_code.label("iso"),
            PartnerCountry.country_name.label("name"),
            func.sum(TradeRecordV2.primary_value).label("val"),
        )
        .join(PartnerCountry, TradeRecordV2.partner_id == PartnerCountry.country_id)
        .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
        .filter(
            TradeRecordV2.reporter_id == rep_country.country_id,
            TradeRecordV2.year == target_year,
            TradeRecordV2.flow_code.in_(["X", "M"]),
            PartnerCountry.iso_code != "W00",
            ProductEntity.product_code == "TOTAL",
        )
        .group_by(TradeRecordV2.flow_code, PartnerCountry.iso_code, PartnerCountry.country_name)
        .order_by(desc("val"))
        .all()
    )

    export_rows = [(r.iso, r.name, float(r.val or 0.0)) for r in rows if r.flow_code == "X"]
    import_rows = [(r.iso, r.name, float(r.val or 0.0)) for r in rows if r.flow_code == "M"]
    return _compute_metrics_from_grouped_rows(
        rep_country.iso_code,
        rep_country.country_name,
        target_year,
        export_rows,
        import_rows,
    )


def get_concentration_risk_rankings(
    db: Session,
    year: Optional[int] = None,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    """
    Ranks countries with genuine bilateral partner records by Trade Concentration Risk Score (TCRI).
    Uses a single batched SQL aggregation query instead of N+1 loops.
    """
    target_year = year or 2024

    rows = (
        db.query(
            ReporterCountry.iso_code.label("rep_iso"),
            ReporterCountry.country_name.label("rep_name"),
            TradeRecordV2.flow_code,
            PartnerCountry.iso_code.label("par_iso"),
            PartnerCountry.country_name.label("par_name"),
            func.sum(TradeRecordV2.primary_value).label("val"),
        )
        .join(ReporterCountry, TradeRecordV2.reporter_id == ReporterCountry.country_id)
        .join(PartnerCountry, TradeRecordV2.partner_id == PartnerCountry.country_id)
        .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
        .filter(
            TradeRecordV2.year == target_year,
            TradeRecordV2.flow_code.in_(["X", "M"]),
            PartnerCountry.iso_code != "W00",
            ProductEntity.product_code == "TOTAL",
        )
        .group_by(
            ReporterCountry.iso_code,
            ReporterCountry.country_name,
            TradeRecordV2.flow_code,
            PartnerCountry.iso_code,
            PartnerCountry.country_name,
        )
        .all()
    )

    grouped: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        entry = grouped.setdefault(r.rep_iso, {"name": r.rep_name, "X": [], "M": []})
        entry[r.flow_code].append((r.par_iso, r.par_name, float(r.val or 0.0)))

    results = []
    for rep_iso, data in grouped.items():
        res = _compute_metrics_from_grouped_rows(rep_iso, data["name"], target_year, data["X"], data["M"])
        if res["is_bilateral_available"]:
            results.append(res)

    results.sort(key=lambda x: x["tcri_score"], reverse=True)
    return results[:limit]


def compute_historical_concentration_trend(
    db: Session,
    reporter_iso: str,
    start_year: int = 2014,
    end_year: int = 2024,
) -> Dict[str, Any]:
    """
    Computes multi-year concentration risk evolution (TCRI, Partner HHI) using a single SQL range query.
    """
    rep_clean = reporter_iso.upper().strip()
    rep_country = (
        db.query(Country)
        .filter(or_(Country.iso_code == rep_clean, Country.country_name == rep_clean))
        .first()
    )

    by_year: Dict[int, Dict[str, List[tuple]]] = defaultdict(lambda: {"X": [], "M": []})
    if rep_country:
        rows = (
            db.query(
                TradeRecordV2.year,
                TradeRecordV2.flow_code,
                PartnerCountry.iso_code.label("iso"),
                PartnerCountry.country_name.label("name"),
                func.sum(TradeRecordV2.primary_value).label("val"),
            )
            .join(PartnerCountry, TradeRecordV2.partner_id == PartnerCountry.country_id)
            .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
            .filter(
                TradeRecordV2.reporter_id == rep_country.country_id,
                TradeRecordV2.year >= start_year,
                TradeRecordV2.year <= end_year,
                TradeRecordV2.flow_code.in_(["X", "M"]),
                PartnerCountry.iso_code != "W00",
                ProductEntity.product_code == "TOTAL",
            )
            .group_by(TradeRecordV2.year, TradeRecordV2.flow_code, PartnerCountry.iso_code, PartnerCountry.country_name)
            .all()
        )
        for r in rows:
            by_year[r.year][r.flow_code].append((r.iso, r.name, float(r.val or 0.0)))

    rep_name = rep_country.country_name if rep_country else rep_clean
    timeline = []
    for y in range(start_year, end_year + 1):
        c_res = _compute_metrics_from_grouped_rows(rep_clean, rep_name, y, by_year[y]["X"], by_year[y]["M"])
        timeline.append({
            "year": y,
            "is_bilateral_available": c_res["is_bilateral_available"],
            "tcri_score": c_res["tcri_score"],
            "risk_tier": c_res["risk_tier"],
            "risk_color": c_res["risk_color"],
            "partner_hhi": c_res["partner_hhi"],
            "product_hhi": 0.0,
            "cr1_partner": c_res["cr1_partner"],
            "top_partner": c_res["top_partners"][0]["partner_name"] if c_res["top_partners"] else "N/A",
        })

    return {
        "reporter": rep_clean,
        "start_year": start_year,
        "end_year": end_year,
        "timeline": timeline,
    }
