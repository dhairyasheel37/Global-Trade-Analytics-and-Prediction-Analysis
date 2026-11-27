"""
Grounded AI Trade Copilot Service.
Parses analyst natural-language queries into verified database/engine calls
across Pipeline A (Macro W00 TOTAL), Pipeline B (12 HS-2 chapters),
4-Model Forecasting Arena, Armington Simulator, and TCRI Risk Analytics.
Never fabricates statistics: all reported numbers come directly from live queries.
"""
import re
from typing import Dict, List, Any, Optional, Tuple
from sqlalchemy.orm import Session, aliased
from sqlalchemy import func, case

from app.models import Country, Product, TradeRecordV2
from app.query_helpers import get_trade_v2_base_query
from app.services.product_service import (
    get_summary_kpis,
    get_bilateral_partners,
    get_top_countries_ranking,
)
from app.services.product_comtrade_client import VALID_HS2_CODES
from app.services.concentration_service import compute_country_concentration_risk
from app.services.anomaly_service import detect_historical_trade_anomalies
from app.services.simulation_engine import simulation_engine
from app.api.prediction import run_prediction_logic
from app.utils.formatting import format_usd_compact as _fmt_usd
from app.schemas import (
    CopilotMessageResponse,
    CopilotCitation,
    SimulationRequest,
)


COUNTRY_ALIASES: Dict[str, str] = {
    "us": "USA",
    "u.s.": "USA",
    "u.s.a": "USA",
    "usa": "USA",
    "united states": "USA",
    "america": "USA",
    "china": "CHN",
    "prc": "CHN",
    "india": "IND",
    "germany": "DEU",
    "uk": "GBR",
    "britain": "GBR",
    "united kingdom": "GBR",
    "japan": "JPN",
    "france": "FRA",
    "italy": "ITA",
    "brazil": "BRA",
    "canada": "CAN",
    "korea": "KOR",
    "south korea": "KOR",
    "vietnam": "VNM",
    "uae": "ARE",
    "mexico": "MEX",
    "russia": "RUS",
    "australia": "AUS",
    "singapore": "SGP",
    "netherlands": "NLD",
    "saudi arabia": "SAU",
    "indonesia": "IDN",
    "world": "W00",
}

HS2_KEYWORDS: List[Tuple[str, str]] = [
    ("cereals", "10"),
    ("wheat", "10"),
    ("rice", "10"),
    ("grain", "10"),
    ("mineral fuel", "27"),
    ("crude", "27"),
    ("petroleum", "27"),
    ("oil", "27"),
    ("coal", "27"),
    ("organic chemical", "29"),
    ("chemical", "29"),
    ("pharma", "30"),
    ("medicine", "30"),
    ("vaccine", "30"),
    ("drug", "30"),
    ("plastic", "39"),
    ("polymer", "39"),
    ("knitted", "61"),
    ("woven", "62"),
    ("apparel", "62"),
    ("clothing", "62"),
    ("garment", "62"),
    ("textile", "61"),
    ("precious metal", "71"),
    ("gold", "71"),
    ("diamond", "71"),
    ("jewel", "71"),
    ("iron", "72"),
    ("steel", "72"),
    ("machinery", "84"),
    ("industrial machine", "84"),
    ("boiler", "84"),
    ("electronics", "85"),
    ("electrical", "85"),
    ("semiconductor", "85"),
    ("chip", "85"),
    ("vehicle", "87"),
    ("auto", "87"),
    ("car", "87"),
]


def _extract_countries(question: str, db: Session) -> List[Tuple[str, str]]:
    """Extracts ordered unique (iso_code, country_name) mentioned in the query."""
    q_lower = question.lower()
    found: List[Tuple[str, int]] = []

    all_countries = db.query(Country.iso_code, Country.country_name).all()
    iso_to_name = {c.iso_code: c.country_name for c in all_countries}
    valid_isos = set(iso_to_name.keys()) - {"W00"}

    for c_iso, c_name in sorted(all_countries, key=lambda x: len(x.country_name), reverse=True):
        if c_iso == "W00":
            continue
        pos = q_lower.find(c_name.lower())
        if pos != -1:
            found.append((c_iso, pos))

    for alias, iso in sorted(COUNTRY_ALIASES.items(), key=lambda x: len(x[0]), reverse=True):
        if iso == "W00":
            continue
        m = re.search(rf"\b{re.escape(alias)}\b", q_lower)
        if m:
            found.append((iso, m.start()))

    for m in re.finditer(r"\b([A-Z]{3})\b", question):
        tok = m.group(1)
        if tok in valid_isos:
            found.append((tok, m.start()))

    found.sort(key=lambda item: item[1])
    unique_isos: List[Tuple[str, str]] = []
    seen = set()
    for iso, _ in found:
        if iso not in seen and iso in iso_to_name:
            seen.add(iso)
            unique_isos.append((iso, iso_to_name[iso]))
    return unique_isos


def _extract_hs2(question: str) -> Optional[str]:
    q_lower = question.lower()
    m_code = re.search(r"\bhs[-\s]?(\d{2})\b", q_lower)
    if m_code and m_code.group(1) in VALID_HS2_CODES:
        return m_code.group(1)
    for kw, code in HS2_KEYWORDS:
        if kw in q_lower:
            return code
    return None


def _extract_year(question: str) -> Optional[int]:
    m = re.search(r"\b(201[4-9]|202[0-5])\b", question)
    return int(m.group(1)) if m else None


def _extract_tariff_pct(question: str) -> Optional[float]:
    m = re.search(r"([+-]?\d+(?:\.\d+)?)\s*%", question)
    if m:
        val = float(m.group(1))
        if any(w in question.lower() for w in ["cut", "liberaliz", "reduc", "lower"]):
            val = -abs(val)
        return max(-30.0, min(100.0, val))
    return None


def _classify_intent(question: str, countries: List[Tuple[str, str]], hs2_code: Optional[str]) -> str:
    q = question.lower()
    if any(w in q for w in ["tariff", "simulat", "what if", "shock", "duty", "diversion", "elasticity"]):
        return "SIMULATION"
    if any(w in q for w in ["forecast", "predict", "projection", "arima", "holt", "future", "2026", "2027", "2028"]):
        return "FORECAST"
    if any(w in q for w in ["risk", "hhi", "tcri", "concentration", "dependency", "anomal", "vulnerability"]):
        return "RISK"
    if any(w in q for w in ["top exporter", "top importer", "top partner", "leading", "largest", "biggest", "rank"]):
        return "RANKING"
    if hs2_code is not None:
        return "PRODUCT"
    if len(countries) >= 2 and any(w in q for w in ["compar", " vs ", "versus", "difference", "between"]):
        return "COMPARE"
    if countries:
        return "COUNTRY_MACRO"
    return "GLOBAL_OVERVIEW"


def _recover_context_from_history(
    db: Session,
    history: Optional[List[Dict[str, str]]],
) -> Tuple[List[Tuple[str, str]], Optional[str]]:
    """Recovers recent countries and HS-2 chapter mentioned earlier in the session."""
    if not history:
        return [], None
    recovered_countries: List[Tuple[str, str]] = []
    recovered_hs2: Optional[str] = None
    for turn in reversed(history):
        text = str(turn.get("text") or turn.get("content") or "")
        if not recovered_countries:
            recovered_countries = _extract_countries(text, db)
        if not recovered_hs2:
            recovered_hs2 = _extract_hs2(text)
        if recovered_countries and recovered_hs2:
            break
    return recovered_countries, recovered_hs2


def answer_trade_question(
    db: Session,
    question: str,
    history: Optional[List[Dict[str, str]]] = None,
) -> CopilotMessageResponse:
    """Routes user question strictly to verified analytical engines with optional multi-turn context."""
    q_clean = question.strip()
    countries = _extract_countries(q_clean, db)
    hs2_code = _extract_hs2(q_clean)
    prior_countries, prior_hs2 = _recover_context_from_history(db, history)

    used_follow_up_context = False
    if not countries and prior_countries:
        countries = prior_countries
        used_follow_up_context = True
    if not hs2_code and prior_hs2 and any(w in q_clean.lower() for w in ["sector", "product", "chapter", "tariff", "top"]):
        hs2_code = prior_hs2

    target_year = _extract_year(q_clean)
    tariff_pct = _extract_tariff_pct(q_clean)
    intent = _classify_intent(q_clean, countries, hs2_code)

    primary_iso, primary_name = countries[0] if countries else ("USA", "United States")
    partner_iso = countries[1][0] if len(countries) >= 2 else "W00"
    flow_pref = "M" if ("import" in q_clean.lower() and "export" not in q_clean.lower()) else "X"

    citations: List[CopilotCitation] = []
    entities: Dict[str, Any] = {
        "reporters": [c[0] for c in countries],
        "hs2_code": hs2_code,
        "year": target_year,
        "flow": flow_pref,
        "context_inherited": used_follow_up_context,
    }

    if intent == "SIMULATION":
        eff_tariff = tariff_pct if tariff_pct is not None else 25.0
        eff_partner = countries[1][0] if len(countries) >= 2 else ("CHN" if primary_iso != "CHN" else "USA")
        eff_product = hs2_code or "85"
        sim = simulation_engine.run_simulation(
            db,
            SimulationRequest(
                reporter_iso=primary_iso,
                partner_iso=eff_partner,
                product_code=eff_product,
                tariff_pct=eff_tariff,
            ),
        )
        b = sim.baseline
        s = sim.shock_impact
        top_div = (
            ", ".join(f"{d.partner_name} (+{_fmt_usd(d.diverted_value)})" for d in sim.trade_diversion[:2])
            or "None reported in baseline corridor"
        )
        answer = (
            f"### Armington Policy Simulation ({b.reporter_iso} <- {b.partner_iso}, HS {b.product_code}: {b.product_name})\n"
            f"- **Scenario**: `{s.tariff_pct:+.1f}%` tariff using price elasticity `{s.effective_elasticity}` (Baseline year `{b.year}`)\n"
            f"- **Baseline Imports**: `{_fmt_usd(b.baseline_imports)}` -> **Simulated Imports**: `{_fmt_usd(s.simulated_imports)}` (`{s.import_delta_pct:+.1f}%`)\n"
            f"- **Projected Tariff Revenue**: `{_fmt_usd(s.annual_tariff_revenue)}/yr`\n"
            f"- **Estimated Trade Diversion**: `{_fmt_usd(s.total_diverted_volume)}` redirected toward {top_div}"
        )
        citations.append(CopilotCitation(
            source_engine="Armington Simulation Engine",
            pipeline="Pipeline B (HS-2)" if eff_product != "TOTAL" else "Pipeline A (Macro W00 TOTAL)",
            summary=f"Baseline {b.year} imports={_fmt_usd(b.baseline_imports)}, tariff={eff_tariff:+.1f}%",
            data_provenance="LIVE_ENGINE_COMPUTATION",
        ))
        followups = [
            f"Forecast {b.reporter_iso} imports for the next 3 years",
            f"What is {b.reporter_iso}'s trade concentration risk score?",
            f"Show HS {eff_product} top exporters globally",
        ]

    elif intent == "FORECAST":
        pred = run_prediction_logic(primary_iso, flow_pref, 3, None, None, db)
        if not pred.success:
            answer = f"Insufficient historical observations (`{pred.usable_observations}` usable; requires `8`) to run forecasts for **{primary_name} ({primary_iso})**."
        else:
            best_m = pred.models[pred.best_model]
            pts = " | ".join(f"**{f.year}**: `{_fmt_usd(f.predicted)}`" for f in best_m.forecast_series)
            warn_line = f"\n- **Confidence Note**: {pred.low_confidence_warning}" if pred.low_confidence_warning else ""
            answer = (
                f"### 4-Model Forecasting Arena: {pred.reporter_name} ({pred.reporter}) — {pred.flow_desc}\n"
                f"- **Winning Model**: `{best_m.display_name}` (Test MAE: `{_fmt_usd(best_m.metrics.mae)}` vs Naive Baseline MAE: `{_fmt_usd(pred.baseline_mae)}`)\n"
                f"- **Forecast Horizon**: {pts}{warn_line}"
            )
            citations.append(CopilotCitation(
                source_engine="ML & Econometric Forecasting Arena",
                pipeline="Pipeline A (Macro W00 TOTAL)",
                summary=f"Best={pred.best_model}, Train={pred.training_years[0]}-{pred.training_years[-1]}, Test={pred.test_years}",
                data_provenance="UN_COMTRADE_W00_TOTAL",
            ))
        followups = [
            f"Check historical anomalies for {primary_iso} exports",
            f"Simulate a +15% tariff shock for {primary_iso}",
            f"Compare {primary_iso} with China trade balance",
        ]

    elif intent == "RISK":
        conc = compute_country_concentration_risk(db, primary_iso, year=target_year)
        anom = detect_historical_trade_anomalies(db, reporter_iso=primary_iso, flow_code=flow_pref, threshold_z=1.65)
        if conc["is_bilateral_available"]:
            top_p = conc["top_partners"][0]["partner_name"] + f" ({conc['top_partners'][0]['share_pct']}%)" if conc["top_partners"] else "N/A"
            conc_txt = f"TCRI `{conc['tcri_score']}/100` (**{conc['risk_tier']}**), Export HHI `{conc['partner_hhi']}`, Top Partner: **{top_p}**"
        else:
            conc_txt = f"**{conc['risk_tier']}** — {conc['tier_description']}"
        anom_list = ", ".join(f"{a['year']} ({a['yoy_pct']:+.1f}% YoY)" for a in anom.get("anomalies", [])[:3]) or "No major statistical outliers detected"
        answer = (
            f"### Trade Risk & Anomaly Brief: {conc['reporter_name']} ({conc['reporter']}, Year {conc['year']})\n"
            f"- **Concentration Vulnerability**: {conc_txt}\n"
            f"- **Historical Flow Shocks (`{flow_pref}`)**: {anom_list}"
        )
        citations.append(CopilotCitation(
            source_engine="TCRI Concentration & Hybrid Anomaly Engine",
            pipeline="Pipeline A (TOTAL)",
            summary=f"Bilateral available={conc['is_bilateral_available']}, Mean YoY={anom.get('mean_yoy_pct')}%",
            data_provenance="UN_COMTRADE_TOTAL",
        ))
        followups = [
            f"Show macro trade summary for {primary_iso}",
            f"Forecast {primary_iso} exports for 3 years",
            "Show global macroeconomic overview",
        ]

    elif intent == "RANKING":
        if hs2_code is not None:
            ranked = get_top_countries_ranking(
                db,
                commodity_code=hs2_code,
                flow_code=flow_pref,
                year=target_year,
                limit=5,
            )
            flow_label = "Importers" if flow_pref == "M" else "Exporters"
            period_label = str(target_year) if target_year else "2014–2025 Cumulative"
            top_lines = "\n".join(
                f"{idx + 1}. **{r['country_name']} ({r['country_iso']})**: `{_fmt_usd(r['trade_value'])}` (`{r['share_percentage']}%` share)"
                for idx, r in enumerate(ranked[:5])
            ) or "No ranked records found."
            answer = (
                f"### Top Global {flow_label} — HS {hs2_code} ({VALID_HS2_CODES[hs2_code]}, {period_label})\n"
                f"{top_lines}"
            )
            citations.append(CopilotCitation(
                source_engine="Pipeline B HS-2 Ranking Engine",
                pipeline="Pipeline B (product_trade_records)",
                summary=f"Top {len(ranked)} {flow_label.lower()} for HS {hs2_code}",
                data_provenance="PIPELINE_B_HS2_RANKING",
            ))
        else:
            ReporterC = aliased(Country, name="copilot_rank_rep")
            PartnerC = aliased(Country, name="copilot_rank_par")
            ProdE = aliased(Product, name="copilot_rank_prod")
            q = (
                db.query(
                    ReporterC.iso_code,
                    ReporterC.country_name,
                    func.sum(TradeRecordV2.primary_value).label("val"),
                )
                .join(ReporterC, TradeRecordV2.reporter_id == ReporterC.country_id)
                .join(PartnerC, TradeRecordV2.partner_id == PartnerC.country_id)
                .join(ProdE, TradeRecordV2.product_id == ProdE.product_id)
                .filter(
                    PartnerC.iso_code == "W00",
                    ProdE.product_code == "TOTAL",
                    TradeRecordV2.flow_code == flow_pref,
                )
            )
            if target_year:
                q = q.filter(TradeRecordV2.year == target_year)
            top_rows = q.group_by(ReporterC.iso_code, ReporterC.country_name).order_by(func.sum(TradeRecordV2.primary_value).desc()).limit(5).all()
            flow_label = "Importers" if flow_pref == "M" else "Exporters"
            period_label = str(target_year) if target_year else "2014–2025 Cumulative"
            top_lines = "\n".join(
                f"{idx + 1}. **{row[1]} ({row[0]})**: `{_fmt_usd(float(row[2] or 0.0))}`"
                for idx, row in enumerate(top_rows)
            )
            answer = f"### Top Global Merchandise {flow_label} ({period_label}, World W00 TOTAL)\n{top_lines}"
            citations.append(CopilotCitation(
                source_engine="Pipeline A Macro Ranking Engine",
                pipeline="Pipeline A (W00 + TOTAL)",
                summary=f"Top 5 global {flow_label.lower()} ({period_label})",
                data_provenance="UN_COMTRADE_W00_TOTAL",
            ))
        followups = [
            f"Forecast {primary_iso} exports for 3 years",
            f"Simulate a +20% tariff on USA imports from CHN in HS {hs2_code or '85'}",
            f"Check concentration risk for {primary_iso}",
        ]

    elif intent == "PRODUCT":
        eff_hs2 = hs2_code or "85"
        eff_rep = primary_iso if countries else "ALL"
        kpis = get_summary_kpis(db, commodity_code=eff_hs2, reporter=eff_rep, start_year=target_year, end_year=target_year)
        scope_label = f"{primary_name} ({primary_iso})" if countries else "Global Reporting Pool"
        share_str = f" ({kpis['product_share_of_trade']}% of national trade)" if kpis.get("product_share_of_trade") is not None else ""
        answer = (
            f"### HS {eff_hs2} ({kpis['commodity_desc']}) — {scope_label}\n"
            f"- **Total Exports**: `{_fmt_usd(kpis['total_exports'])}` | **Total Imports**: `{_fmt_usd(kpis['total_imports'])}`\n"
            f"- **Net Balance**: `{_fmt_usd(kpis['trade_balance'])}` (**{kpis['trade_balance_status']}**){share_str}\n"
            f"- **Data Provenance**: `{kpis['data_provenance']}` ({kpis['verified_comtrade_records']} Comtrade API/migrated rows, {kpis['benchmark_estimate_records']} benchmark proxy rows)"
        )
        citations.append(CopilotCitation(
            source_engine="Pipeline B HS-2 Product Engine",
            pipeline="Pipeline B (product_trade_records)",
            summary=f"HS {eff_hs2}, records={kpis['record_count']}",
            data_provenance=kpis["data_provenance"],
        ))
        followups = [
            f"Simulate a +20% tariff on {eff_rep if countries else 'USA'} imports of HS {eff_hs2}",
            f"Show HS 30 pharmaceutical trade for {eff_rep if countries else 'India'}",
            f"Forecast {eff_rep if countries else 'USA'} total exports",
        ]

    elif intent == "COMPARE" and len(countries) >= 2:
        c1_iso, c1_name = countries[0]
        c2_iso, c2_name = countries[1]
        lines = []
        for iso, name in [(c1_iso, c1_name), (c2_iso, c2_name)]:
            q = get_trade_v2_base_query(db, reporter=iso, product="TOTAL", start_year=target_year, end_year=target_year)
            agg = q.with_entities(
                func.coalesce(func.sum(case((TradeRecordV2.flow_code == "X", TradeRecordV2.primary_value), else_=0.0)), 0.0),
                func.coalesce(func.sum(case((TradeRecordV2.flow_code == "M", TradeRecordV2.primary_value), else_=0.0)), 0.0),
            ).first()
            exp, imp = float(agg[0]), float(agg[1])
            lines.append(f"- **{name} ({iso})**: Exports `{_fmt_usd(exp)}`, Imports `{_fmt_usd(imp)}`, Balance `{_fmt_usd(exp - imp)}`")
        period = str(target_year) if target_year else "2014-2025 Cumulative"
        answer = f"### Bilateral Macro Comparison ({period}, World W00 TOTAL)\n" + "\n".join(lines)
        citations.append(CopilotCitation(
            source_engine="Pipeline A Country Comparison",
            pipeline="Pipeline A (W00 + TOTAL)",
            summary=f"Compared {c1_iso} vs {c2_iso} over {period}",
            data_provenance="UN_COMTRADE_W00_TOTAL",
        ))
        followups = [
            f"Simulate a +25% tariff between {c1_iso} and {c2_iso} on HS 85",
            f"Check concentration risk for {c1_iso}",
            f"Forecast {c2_iso} exports",
        ]

    else:
        rep_filter = primary_iso if countries else None
        q = get_trade_v2_base_query(db, reporter=rep_filter, product="TOTAL", start_year=target_year, end_year=target_year)
        agg = q.with_entities(
            func.coalesce(func.sum(case((TradeRecordV2.flow_code == "X", TradeRecordV2.primary_value), else_=0.0)), 0.0),
            func.coalesce(func.sum(case((TradeRecordV2.flow_code == "M", TradeRecordV2.primary_value), else_=0.0)), 0.0),
            func.coalesce(func.sum(TradeRecordV2.primary_value), 0.0),
        ).first()
        exp, imp, tot = float(agg[0]), float(agg[1]), float(agg[2])
        title = f"{primary_name} ({primary_iso})" if countries else "Global Economy (190 Reporters)"
        period = str(target_year) if target_year else "2014-2025 Verified History"
        answer = (
            f"### Macro Trade Snapshot: {title} ({period})\n"
            f"- **Total Exports**: `{_fmt_usd(exp)}` | **Total Imports**: `{_fmt_usd(imp)}`\n"
            f"- **Total Trade Turnover**: `{_fmt_usd(tot)}` | **Net Balance**: `{_fmt_usd(exp - imp)}`"
        )
        citations.append(CopilotCitation(
            source_engine="Pipeline A Macro Aggregation",
            pipeline="Pipeline A (W00 + TOTAL)",
            summary=f"Scope={title}, Period={period}",
            data_provenance="UN_COMTRADE_W00_TOTAL",
        ))
        followups = [
            f"Forecast {primary_iso} exports for 3 years",
            f"What is {primary_iso}'s trade concentration risk?",
            f"Show HS 85 electronics trade for {primary_iso}",
        ]

    return CopilotMessageResponse(
        question=q_clean,
        detected_intent=intent,
        detected_entities=entities,
        answer_markdown=answer,
        citations=citations,
        suggested_followups=followups,
    )
