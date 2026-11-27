"""
Commodity Benchmark Data & Trade Correlation Service.
Provides World Bank Pink Sheet benchmark price time-series (2014-2025) backed by
relational database storage (CommodityPriceRecord) and computes econometric correlation
(Pearson r, Spearman rho) with national trade flows.
"""
import math
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import TradeRecordV2, CommodityPriceRecord
from app.query_helpers import get_trade_v2_base_query
from app.utils.logger import logger

# Authoritative fallback catalog
COMMODITY_BENCHMARKS = {
    "crude_oil": {
        "id": "crude_oil",
        "name": "Crude Oil (Brent)",
        "category": "Energy",
        "unit": "USD / bbl",
        "description": "Global energy benchmark price per barrel of Brent crude.",
        "prices": {
            2014: 98.95,
            2015: 52.39,
            2016: 44.05,
            2017: 54.39,
            2018: 71.07,
            2019: 64.30,
            2020: 42.30,
            2021: 70.86,
            2022: 100.79,
            2023: 82.18,
            2024: 80.50,
            2025: 75.20,
        },
    },
    "wheat": {
        "id": "wheat",
        "name": "Wheat (US HRW)",
        "category": "Agriculture",
        "unit": "USD / metric ton",
        "description": "Global food grain benchmark price per metric ton of Hard Red Winter wheat.",
        "prices": {
            2014: 284.90,
            2015: 220.40,
            2016: 191.70,
            2017: 196.20,
            2018: 210.10,
            2019: 211.20,
            2020: 231.60,
            2021: 280.20,
            2022: 380.90,
            2023: 310.50,
            2024: 275.00,
            2025: 260.00,
        },
    },
    "copper": {
        "id": "copper",
        "name": "Copper (LME Grade A)",
        "category": "Metals & Minerals",
        "unit": "USD / metric ton",
        "description": "Industrial metal benchmark price per metric ton of high-grade copper.",
        "prices": {
            2014: 6863.0,
            2015: 5510.0,
            2016: 4868.0,
            2017: 6170.0,
            2018: 6530.0,
            2019: 6010.0,
            2020: 6174.0,
            2021: 9317.0,
            2022: 8822.0,
            2023: 8490.0,
            2024: 9150.0,
            2025: 9400.0,
        },
    },
    "gold": {
        "id": "gold",
        "name": "Gold",
        "category": "Precious Metals",
        "unit": "USD / troy oz",
        "description": "Safe-haven and reserve asset benchmark price per troy ounce.",
        "prices": {
            2014: 1266.1,
            2015: 1160.1,
            2016: 1249.0,
            2017: 1257.5,
            2018: 1269.0,
            2019: 1392.5,
            2020: 1770.3,
            2021: 1799.0,
            2022: 1801.0,
            2023: 1943.0,
            2024: 2380.0,
            2025: 2650.0,
        },
    },
}


def get_all_benchmarks(db: Optional[Session] = None) -> List[Dict[str, Any]]:
    """
    Returns all available commodity benchmarks with re-indexed timelines (2014 = 100),
    preferring relational database table `commodity_prices`.
    """
    if db:
        try:
            db_records = db.query(CommodityPriceRecord).order_by(CommodityPriceRecord.year.asc()).all()
            if db_records:
                grouped: Dict[str, Dict[str, Any]] = {}
                for r in db_records:
                    cid = r.commodity_id
                    if cid not in grouped:
                        grouped[cid] = {
                            "id": cid,
                            "name": r.commodity_name,
                            "category": r.category,
                            "unit": r.unit,
                            "source": r.source,
                            "description": COMMODITY_BENCHMARKS.get(cid, {}).get("description", f"World Bank {r.commodity_name} benchmark."),
                            "timeline": [],
                        }
                    grouped[cid]["timeline"].append({
                        "year": r.year,
                        "price": r.price_usd,
                        "index": r.index_base_2014,
                    })
                return list(grouped.values())
        except Exception as e:
            logger.warning(f"Failed to query commodity_prices table, falling back: {e}")

    # Fallback to local catalog
    result = []
    for cid, data in COMMODITY_BENCHMARKS.items():
        base_price = data["prices"].get(2014, 1.0)
        timeline = []
        for year in sorted(data["prices"].keys()):
            p = data["prices"][year]
            idx = round((p / base_price) * 100.0, 2)
            timeline.append({
                "year": year,
                "price": p,
                "index": idx,
            })
        result.append({
            "id": data["id"],
            "name": data["name"],
            "category": data["category"],
            "unit": data["unit"],
            "source": "WORLD_BANK_PINK_SHEET",
            "description": data["description"],
            "timeline": timeline,
        })
    return result


def _calculate_pearson(x: List[float], y: List[float]) -> float:
    """Calculates Pearson correlation coefficient r between two vectors."""
    n = len(x)
    if n < 3:
        return 0.0
    mean_x = sum(x) / n
    mean_y = sum(y) / n

    numerator = sum((xi - mean_x) * (yi - mean_y) for xi, yi in zip(x, y))
    denom_x = sum((xi - mean_x) ** 2 for xi in x)
    denom_y = sum((yi - mean_y) ** 2 for yi in y)

    denominator = math.sqrt(denom_x * denom_y)
    if denominator == 0:
        return 0.0
    return max(-1.0, min(1.0, round(numerator / denominator, 4)))


def _calculate_spearman(x: List[float], y: List[float]) -> float:
    """Calculates Spearman rank correlation coefficient rho."""
    n = len(x)
    if n < 3:
        return 0.0

    def _rank(vec):
        sorted_indices = sorted(range(len(vec)), key=lambda i: vec[i])
        ranks = [0.0] * len(vec)
        for rank, idx in enumerate(sorted_indices):
            ranks[idx] = rank + 1.0
        return ranks

    rank_x = _rank(x)
    rank_y = _rank(y)
    return _calculate_pearson(rank_x, rank_y)


def _interpret_correlation(r: float) -> str:
    abs_r = abs(r)
    sign = "Positive" if r >= 0 else "Negative"
    if abs_r >= 0.75:
        return f"Strong {sign}"
    elif abs_r >= 0.45:
        return f"Moderate {sign}"
    elif abs_r >= 0.20:
        return f"Weak {sign}"
    else:
        return "Negligible / Uncorrelated"


def compute_trade_commodity_correlation(
    db: Session,
    reporter_iso: str,
    flow_code: str = "X",
    commodity_id: str = "crude_oil",
    start_year: Optional[int] = None,
    end_year: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Computes annual co-movement between country's trade flow and chosen benchmark commodity,
    retrieving commodity prices directly from the database table `commodity_prices`.
    """
    cid = commodity_id.lower().strip()
    if cid not in COMMODITY_BENCHMARKS:
        cid = "crude_oil"

    # Query prices from DB first with safe fallback
    db_prices = None
    if db:
        try:
            db_prices = (
                db.query(CommodityPriceRecord)
                .filter(CommodityPriceRecord.commodity_id == cid)
                .order_by(CommodityPriceRecord.year.asc())
                .all()
            )
        except Exception as e:
            logger.warning(f"Failed to query commodity_prices for {cid}, using fallback: {e}")

    if db_prices:
        prices_dict = {r.year: r.price_usd for r in db_prices}
        bench_name = db_prices[0].commodity_name
        bench_cat = db_prices[0].category
        bench_unit = db_prices[0].unit
        source_name = db_prices[0].source
    else:
        benchmark = COMMODITY_BENCHMARKS[cid]
        prices_dict = benchmark["prices"]
        bench_name = benchmark["name"]
        bench_cat = benchmark["category"]
        bench_unit = benchmark["unit"]
        source_name = "WORLD_BANK_PINK_SHEET"

    base_price = prices_dict.get(2014, 1.0)

    # Query annual trade series
    flow = flow_code.upper().strip()
    if flow not in ["X", "M"]:
        flow = "X"

    base_query = get_trade_v2_base_query(
        db,
        reporter=reporter_iso.upper().strip(),
        flow=flow,
        start_year=start_year,
        end_year=end_year,
    )

    yearly_rows = (
        base_query.with_entities(
            TradeRecordV2.year,
            func.sum(TradeRecordV2.primary_value).label("val"),
        )
        .group_by(TradeRecordV2.year)
        .order_by(TradeRecordV2.year.asc())
        .all()
    )

    trade_by_year = {r.year: float(r.val or 0.0) for r in yearly_rows}

    # Intersect years
    available_years = set(prices_dict.keys())
    if start_year:
        available_years = {y for y in available_years if y >= start_year}
    if end_year:
        available_years = {y for y in available_years if y <= end_year}

    common_years = sorted(set(trade_by_year.keys()).intersection(available_years))

    aligned_trade_vals = [trade_by_year[y] / 1e9 for y in common_years]
    aligned_prices = [prices_dict[y] for y in common_years]

    pearson_r = _calculate_pearson(aligned_trade_vals, aligned_prices)
    spearman_rho = _calculate_spearman(aligned_trade_vals, aligned_prices)
    interpretation = _interpret_correlation(pearson_r)

    timeline = []
    for y in sorted(available_years):
        p = prices_dict[y]
        t_val = trade_by_year.get(y)
        t_val_b = round(t_val / 1e9, 3) if t_val is not None else None
        timeline.append({
            "year": y,
            "trade_value_b": t_val_b,
            "commodity_price": p,
            "commodity_index": round((p / base_price) * 100.0, 2),
        })

    flow_desc = "Exports" if flow == "X" else "Imports"
    narrative = (
        f"{reporter_iso.upper()} {flow_desc} exhibits a {interpretation.lower()} "
        f"correlation (r = {pearson_r}) with global {bench_name} prices."
    )

    return {
        "reporter": reporter_iso.upper().strip(),
        "flow": flow,
        "flow_desc": flow_desc,
        "commodity_id": cid,
        "commodity_name": bench_name,
        "category": bench_cat,
        "unit": bench_unit,
        "source": source_name,
        "start_year": start_year or 2014,
        "end_year": end_year or 2025,
        "pearson_r": pearson_r,
        "spearman_rho": spearman_rho,
        "correlation_strength": interpretation,
        "narrative": narrative,
        "timeline": timeline,
    }


def sync_world_bank_commodity_data(db: Session) -> Dict[str, Any]:
    """
    Synchronizes curated World Bank Pink Sheet benchmark prices into relational storage.
    """
    from app.services.seed_analytics_data import seed_commodity_price_benchmarks
    count = seed_commodity_price_benchmarks(db)
    return {
        "status": "SUCCESS",
        "source": "WORLD_BANK_PINK_SHEET_BENCHMARK",
        "synced_records": count,
        "message": f"Synchronized {count} curated World Bank Pink Sheet commodity benchmark observations.",
    }
