"""
Historical Trade Anomaly Detection & Macroeconomic Event Annotation Service.
Applies statistical Z-score thresholding on YoY percentage variations and maps
discontinuities to historical economic disruptions (COVID-19, tariff wars, commodity cycles).
"""
import math
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import TradeRecordV2, Country
from app.query_helpers import get_trade_v2_base_query

# Macroeconomic Historical Disruption Knowledge Base
HISTORICAL_MACRO_EVENTS = {
    2015: {
        "event_title": "Global Commodity Price Collapse",
        "category": "Terms of Trade Shock",
        "description": "Crude oil collapsed from >$100 to ~$50/bbl alongside steep industrial metal declines, sharply lowering nominal export values for resource-dependent economies.",
    },
    2016: {
        "event_title": "Emerging Market Currency Volatility",
        "category": "Monetary Shock",
        "description": "Sharp devaluations in commodity-exporting currencies and structural growth slowdown in industrial trade corridors.",
    },
    2018: {
        "event_title": "US-China Tariff Escalation (Section 301)",
        "category": "Trade Policy Shock",
        "description": "Bilateral tariff hikes on over $350B of merchandise prompted accelerated nearshoring and trade diversion toward Vietnam, Mexico, and Taiwan.",
    },
    2019: {
        "event_title": "Electronics & Tech Supply Chain Restructuring",
        "category": "Supply Chain Realignment",
        "description": "Heightened export controls and semiconductor tariff frictions reshaped Pacific tech trade.",
    },
    2020: {
        "event_title": "COVID-19 Pandemic Disruption",
        "category": "Global Pandemic & Lockdowns",
        "description": "Border closures, factory suspensions, and aviation grounding produced the steepest single-quarter contraction in post-war global trade.",
    },
    2021: {
        "event_title": "Post-Lockdown Stimulus & Freight Spike",
        "category": "Demand Surge & Bottlenecks",
        "description": "Unprecedented fiscal stimulus combined with port congestion drove container spot freight rates up 5x–8x and spurred rapid inventory restocking.",
    },
    2022: {
        "event_title": "Geopolitical Conflict & Energy Price Spike",
        "category": "Geopolitical & Commodity Shock",
        "description": "Russia-Ukraine war disrupted Black Sea grain exports and European pipeline gas, sending Brent crude above $100/bbl and triggering severe sanctions realignments.",
    },
    2023: {
        "event_title": "Monetary Tightening & Destocking Cycle",
        "category": "Macroeconomic Adjustment",
        "description": "Aggressive central bank rate hikes cooled global consumer goods demand, causing widespread retailer destocking across consumer electronics and apparel.",
    },
    2024: {
        "event_title": "Red Sea Shipping Disruptions & Industrial Reshoring",
        "category": "Maritime Route Realignment",
        "description": "Houthi maritime attacks diverted Suez Canal transit around the Cape of Good Hope, adding 10–14 transit days and bumping freight costs.",
    },
}


def detect_historical_trade_anomalies(
    db: Session,
    reporter_iso: str,
    flow_code: str = "X",
    threshold_z: float = 1.65,
) -> Dict[str, Any]:
    """
    Scans a country's historical annual trade trajectory (2014-2025)
    to identify statistically anomalous YoY spikes, drops, or trend breaks.
    """
    rep_clean = reporter_iso.upper().strip()
    flow = flow_code.upper().strip()
    if flow not in ["X", "M"]:
        flow = "X"

    base_query = get_trade_v2_base_query(
        db,
        reporter=rep_clean,
        flow=flow,
    )

    rows = (
        base_query.with_entities(
            TradeRecordV2.year,
            func.sum(TradeRecordV2.primary_value).label("val"),
        )
        .group_by(TradeRecordV2.year)
        .order_by(TradeRecordV2.year.asc())
        .all()
    )

    if not rows:
        return {
            "reporter": rep_clean,
            "flow": flow,
            "total_years": 0,
            "anomaly_count": 0,
            "anomalies": [],
            "timeline": [],
        }

    # Build annual values
    series = []
    for r in rows:
        val_b = round(float(r.val or 0.0) / 1e9, 3)
        series.append({"year": r.year, "value_b": val_b})

    # Compute YoY changes
    yoy_changes = []
    for i in range(1, len(series)):
        prev_val = series[i - 1]["value_b"]
        curr_val = series[i]["value_b"]
        if prev_val > 0:
            pct = round(((curr_val - prev_val) / prev_val) * 100.0, 2)
        else:
            pct = 0.0
        yoy_changes.append(pct)

    # Compute mean and standard deviation of YoY changes
    if len(yoy_changes) >= 2:
        mean_yoy = sum(yoy_changes) / len(yoy_changes)
        variance = sum((x - mean_yoy) ** 2 for x in yoy_changes) / (len(yoy_changes) - 1)
        std_yoy = math.sqrt(variance) if variance > 0 else 1.0

        # Non-parametric IQR (Interquartile Range) calculation
        sorted_yoy = sorted(yoy_changes)
        n = len(sorted_yoy)
        q1 = sorted_yoy[int(n * 0.25)]
        q3 = sorted_yoy[int(n * 0.75)]
        iqr = q3 - q1
        iqr_lower_fence = q1 - 1.5 * iqr
        iqr_upper_fence = q3 + 1.5 * iqr
    else:
        mean_yoy = 0.0
        std_yoy = 1.0
        iqr_lower_fence = -25.0
        iqr_upper_fence = 25.0

    timeline = []
    anomalies = []

    # First year
    timeline.append({
        "year": series[0]["year"],
        "value_b": series[0]["value_b"],
        "yoy_pct": None,
        "z_score": 0.0,
        "is_anomaly": False,
        "anomaly_type": None,
        "severity_score": 0.0,
        "detection_method": None,
        "macro_event": None,
    })

    for i in range(1, len(series)):
        year = series[i]["year"]
        val = series[i]["value_b"]
        yoy = yoy_changes[i - 1]
        z_score = round((yoy - mean_yoy) / std_yoy, 2) if std_yoy > 0 else 0.0

        is_z = abs(z_score) >= threshold_z
        is_iqr = yoy < iqr_lower_fence or yoy > iqr_upper_fence
        is_threshold = abs(yoy) >= 25.0

        is_anomaly = is_z or is_iqr or is_threshold
        anomaly_type = None
        method = None
        severity = 0.0

        if is_anomaly:
            if is_z and is_iqr:
                method = "DUAL_Z_AND_IQR"
            elif is_z:
                method = "Z_SCORE_PARAMETRIC"
            elif is_iqr:
                method = "IQR_FENCE_NONPARAMETRIC"
            else:
                method = "ABSOLUTE_DISCONTINUITY"

            severity = round(min(100.0, abs(z_score) * 25.0 + min(50.0, abs(yoy))), 1)

            if yoy < -15.0:
                anomaly_type = "CONTRACTION_SPIKE"
            elif yoy > 20.0:
                anomaly_type = "EXPANSION_SPIKE"
            else:
                anomaly_type = "STATISTICAL_OUTLIER"

        macro_event = HISTORICAL_MACRO_EVENTS.get(year)

        item = {
            "year": year,
            "value_b": val,
            "yoy_pct": yoy,
            "z_score": z_score,
            "is_anomaly": is_anomaly,
            "anomaly_type": anomaly_type,
            "severity_score": severity,
            "detection_method": method,
            "macro_event": macro_event["event_title"] if macro_event else None,
            "macro_description": macro_event["description"] if macro_event else None,
        }
        timeline.append(item)

        if is_anomaly:
            anomalies.append({
                "year": year,
                "value_b": val,
                "yoy_pct": yoy,
                "z_score": z_score,
                "anomaly_type": anomaly_type,
                "severity_score": severity,
                "detection_method": method,
                "event_title": macro_event["event_title"] if macro_event else "Unclassified Volatility",
                "category": macro_event["category"] if macro_event else "Statistical Discontinuity",
                "description": macro_event["description"] if macro_event else f"Significant growth variation of {yoy}% (z={z_score}) observed.",
            })

    return {
        "reporter": rep_clean,
        "flow": flow,
        "flow_desc": "Exports" if flow == "X" else "Imports",
        "threshold_z": threshold_z,
        "mean_yoy_pct": round(mean_yoy, 2),
        "std_yoy_pct": round(std_yoy, 2),
        "total_years": len(series),
        "anomaly_count": len(anomalies),
        "anomalies": anomalies,
        "timeline": timeline,
    }
