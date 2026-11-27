"""
Centralized Query Helpers for TradeRecordV2.
Provides unified filtering, joins with Country and Product, and guarantees
macro-level aggregate queries using ONLY the 'TOTAL' commodity code.
Zero double-counting between macro World aggregate ('W00') and bilateral partners.
"""
from typing import Optional
from sqlalchemy.orm import aliased, Session, Query
from sqlalchemy import and_, or_

from app.models import TradeRecordV2, Country, Product

ReporterCountry = aliased(Country, name="reporter_country")
PartnerCountry = aliased(Country, name="partner_country")
ProductEntity = aliased(Product, name="product_entity")

def _clean_str(val) -> Optional[str]:
    if isinstance(val, str):
        s = val.strip()
        if s and s.upper() != "ALL":
            return s
    return None

def _clean_int(val) -> Optional[int]:
    if isinstance(val, int):
        return val
    if isinstance(val, str) and val.strip().isdigit():
        return int(val.strip())
    return None

def get_trade_v2_base_query(
    db: Session,
    reporter: Optional[str] = None,
    flow: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
    partner: Optional[str] = None,
    product: Optional[str] = None,
    bilateral_only: bool = False,
) -> Query:
    """
    Builds a query on TradeRecordV2 joined with Country (reporter, partner) and Product.

    CRITICAL MACRO-LEVEL ANALYTICS CONSTRAINTS:
    - ALL active analytics queries retrieve ONLY product_code == 'TOTAL'.
      HS2 chapters (30, 84, 85, 87) and any non-TOTAL commodities are strictly isolated.
    - Zero double-counting between World ('W00') aggregate and bilateral partner records:
      - If partner is None, 'W00', or 'ALL' (and not bilateral_only):
        Filters PartnerCountry.iso_code == 'W00'.
      - If bilateral_only is True, or partner in ('BILATERAL', 'ALL_PARTNERS'):
        Filters PartnerCountry.iso_code != 'W00'.
      - If a specific partner ISO is requested (e.g. 'USA'):
        Filters PartnerCountry.iso_code == partner.
    """
    query = (
        db.query(TradeRecordV2)
        .join(ReporterCountry, TradeRecordV2.reporter_id == ReporterCountry.country_id)
        .join(PartnerCountry, TradeRecordV2.partner_id == PartnerCountry.country_id)
        .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
    )

    conditions = []

    # Clean & normalize parameters safely
    rep = _clean_str(reporter)
    fl = _clean_str(flow)
    if fl:
        fl = fl.upper()
    par = _clean_str(partner)
    if par:
        par = par.upper()
    prod = _clean_str(product)
    if prod:
        prod = prod.upper()

    sy = _clean_int(start_year)
    ey = _clean_int(end_year)

    if rep:
        conditions.append(or_(ReporterCountry.iso_code == rep, ReporterCountry.country_name == rep))
    if fl:
        conditions.append(TradeRecordV2.flow_code == fl)
    if sy is not None:
        conditions.append(TradeRecordV2.year >= sy)
    if ey is not None:
        conditions.append(TradeRecordV2.year <= ey)

    # UNCONDITIONAL MACRO RULE: Only TOTAL commodity aggregate records
    conditions.append(ProductEntity.product_code == "TOTAL")

    # If caller specifically requested a non-TOTAL product, enforce that filter
    # so that queries looking for decommissioned granular codes return 0 rows
    if prod is not None and prod != "TOTAL":
        conditions.append(ProductEntity.product_code == prod)

    # Partner routing and World aggregate isolation
    if bilateral_only or par in ("BILATERAL", "ALL_PARTNERS"):
        conditions.append(PartnerCountry.iso_code != "W00")
    elif par is not None and par not in ("ALL", "W00", "WORLD"):
        conditions.append(PartnerCountry.iso_code == par)
    else:
        # Default top-level view: World aggregate
        conditions.append(PartnerCountry.iso_code == "W00")

    if conditions:
        query = query.filter(and_(*conditions))
    return query
