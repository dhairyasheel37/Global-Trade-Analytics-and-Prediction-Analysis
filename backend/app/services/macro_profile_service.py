"""
Pipeline A Macro Total Profile Service.
Decouples executive report macro summaries from Pipeline B (HS-2 product_analysis).
"""
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, case

from app.models import TradeRecordV2
from app.query_helpers import get_trade_v2_base_query
from app.schemas import ProductProfileResponse


def get_macro_total_profile(
    db: Session,
    reporter: Optional[str] = None,
    partner: Optional[str] = None,
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> ProductProfileResponse:
    """Computes macro 'TOTAL' commodity profile strictly via Pipeline A (trade_records_v2)."""
    base_query = get_trade_v2_base_query(
        db,
        reporter=reporter,
        partner=partner,
        start_year=start_year,
        end_year=end_year,
        product="TOTAL",
    )
    record_count = base_query.count()
    if record_count == 0:
        return ProductProfileResponse(
            cmd_code="TOTAL",
            cmd_desc="All Commodities (Macro Total)",
            total_exports=0.0,
            total_imports=0.0,
            total_trade_value=0.0,
            trade_balance=0.0,
            trade_balance_status="Balanced Trade",
            export_growth=None,
            import_growth=None,
            growth_note="No macro records found.",
            start_year=start_year,
            end_year=end_year,
            no_data=True,
        )

    agg = base_query.with_entities(
        func.coalesce(func.sum(case((TradeRecordV2.flow_code == "X", TradeRecordV2.primary_value), else_=0.0)), 0.0),
        func.coalesce(func.sum(case((TradeRecordV2.flow_code == "M", TradeRecordV2.primary_value), else_=0.0)), 0.0),
        func.coalesce(func.sum(TradeRecordV2.primary_value), 0.0),
    ).first()

    total_exports = float(agg[0] or 0.0)
    total_imports = float(agg[1] or 0.0)
    total_trade = float(agg[2] or 0.0)
    trade_balance = total_exports - total_imports

    if trade_balance > 0:
        balance_status = "Trade Surplus"
    elif trade_balance < 0:
        balance_status = "Trade Deficit"
    else:
        balance_status = "Balanced Trade"

    yearly_rows = (
        base_query.with_entities(
            TradeRecordV2.year,
            func.coalesce(func.sum(case((TradeRecordV2.flow_code == "X", TradeRecordV2.primary_value), else_=0.0)), 0.0).label("exp"),
            func.coalesce(func.sum(case((TradeRecordV2.flow_code == "M", TradeRecordV2.primary_value), else_=0.0)), 0.0).label("imp"),
        )
        .group_by(TradeRecordV2.year)
        .order_by(TradeRecordV2.year.asc())
        .all()
    )

    export_growth = None
    import_growth = None
    if len(yearly_rows) >= 2:
        prev_row, last_row = yearly_rows[-2], yearly_rows[-1]
        if prev_row.exp > 0:
            export_growth = round(((last_row.exp - prev_row.exp) / prev_row.exp) * 100.0, 2)
        if prev_row.imp > 0:
            import_growth = round(((last_row.imp - prev_row.imp) / prev_row.imp) * 100.0, 2)

    return ProductProfileResponse(
        cmd_code="TOTAL",
        cmd_desc="All Commodities (Macro Total)",
        total_exports=total_exports,
        total_imports=total_imports,
        total_trade_value=total_trade,
        trade_balance=trade_balance,
        trade_balance_status=balance_status,
        export_growth=export_growth,
        import_growth=import_growth,
        growth_note=None,
        start_year=start_year,
        end_year=end_year,
        no_data=False,
    )
