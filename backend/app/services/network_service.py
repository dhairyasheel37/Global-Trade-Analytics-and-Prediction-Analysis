"""
Bilateral Trade Network Graph Service.
Constructs directed, weighted graph representations of global merchandise exchange
for interactive D3 force simulations and structural topology analysis.
"""
from typing import Dict, List, Any
from sqlalchemy.orm import Session, aliased
from sqlalchemy import func, desc

from app.models import TradeRecordV2, Country, Product

ReporterCountry = aliased(Country, name="rep_net")
PartnerCountry = aliased(Country, name="par_net")
ProductEntity = aliased(Product, name="prod_net")

G20_SET = {"USA", "CHN", "DEU", "JPN", "GBR", "FRA", "IND", "ITA", "BRA", "CAN", "KOR", "RUS", "AUS", "MEX", "IDN", "SAU", "TUR", "ARG", "ZAF"}
BRICS_SET = {"BRA", "RUS", "IND", "CHN", "ZAF", "EGY", "ETH", "IRN", "ARE"}


def get_bilateral_network_graph(
    db: Session,
    year: int = 2024,
    min_volume_b: float = 2.0,
    group: str = "all",
    limit_nodes: int = 35,
) -> Dict[str, Any]:
    """
    Builds nodes and directed edges purely from genuine bilateral TOTAL trade flows.
    Does NOT fabricate synthetic edges when bilateral partner records are absent.
    """
    group_clean = group.lower().strip()

    # Query genuine bilateral export flows between specific countries (excluding W00 World)
    query = (
        db.query(
            ReporterCountry.iso_code.label("source_iso"),
            ReporterCountry.country_name.label("source_name"),
            PartnerCountry.iso_code.label("target_iso"),
            PartnerCountry.country_name.label("target_name"),
            func.sum(TradeRecordV2.primary_value).label("flow_val"),
        )
        .join(ReporterCountry, TradeRecordV2.reporter_id == ReporterCountry.country_id)
        .join(PartnerCountry, TradeRecordV2.partner_id == PartnerCountry.country_id)
        .join(ProductEntity, TradeRecordV2.product_id == ProductEntity.product_id)
        .filter(
            TradeRecordV2.year == year,
            TradeRecordV2.flow_code == "X",
            PartnerCountry.iso_code != "W00",
            ReporterCountry.iso_code != PartnerCountry.iso_code,
            ProductEntity.product_code == "TOTAL",
        )
        .group_by(
            ReporterCountry.iso_code,
            ReporterCountry.country_name,
            PartnerCountry.iso_code,
            PartnerCountry.country_name,
        )
        .having(func.sum(TradeRecordV2.primary_value) >= (min_volume_b * 1e9))
        .order_by(desc("flow_val"))
    )

    rows = query.all()

    if group_clean == "g20":
        rows = [r for r in rows if r.source_iso in G20_SET and r.target_iso in G20_SET]
    elif group_clean == "brics":
        rows = [r for r in rows if r.source_iso in BRICS_SET and r.target_iso in BRICS_SET]

    if not rows:
        return {
            "year": year,
            "group": group_clean,
            "min_volume_b": min_volume_b,
            "bilateral_data_available": False,
            "is_synthetic_fallback": False,
            "message": f"No verified bilateral TOTAL corridors meet >= ${min_volume_b:.1f}B for {year} ({group_clean.upper()}).",
            "total_nodes": 0,
            "total_links": 0,
            "nodes": [],
            "links": [],
        }

    node_stats: Dict[str, Dict[str, Any]] = {}
    links = []

    for r in rows:
        val_b = round(float(r.flow_val or 0.0) / 1e9, 2)
        s_iso = r.source_iso
        t_iso = r.target_iso

        if s_iso not in node_stats:
            node_stats[s_iso] = {"id": s_iso, "name": r.source_name, "exports": 0.0, "imports": 0.0}
        node_stats[s_iso]["exports"] += val_b

        if t_iso not in node_stats:
            node_stats[t_iso] = {"id": t_iso, "name": r.target_name, "exports": 0.0, "imports": 0.0}
        node_stats[t_iso]["imports"] += val_b

        links.append({
            "source": s_iso,
            "target": t_iso,
            "value": val_b,
            "flow": "X",
        })

    sorted_nodes = sorted(
        node_stats.values(),
        key=lambda n: (n["exports"] + n["imports"]),
        reverse=True,
    )[:limit_nodes]

    allowed_ids = {n["id"] for n in sorted_nodes}
    filtered_links = [l for l in links if l["source"] in allowed_ids and l["target"] in allowed_ids]

    max_vol = max((n["exports"] + n["imports"] for n in sorted_nodes), default=1.0)
    final_nodes = []
    for n in sorted_nodes:
        exp = round(n["exports"], 2)
        imp = round(n["imports"], 2)
        bal = round(exp - imp, 2)
        vol = round(exp + imp, 2)
        status = "surplus" if bal >= 0 else "deficit"
        in_deg = sum(1 for l in filtered_links if l["target"] == n["id"])
        out_deg = sum(1 for l in filtered_links if l["source"] == n["id"])
        centrality = round(vol / max(1.0, max_vol), 3)

        final_nodes.append({
            "id": n["id"],
            "name": n["name"],
            "volume": vol,
            "exports": exp,
            "imports": imp,
            "balance": bal,
            "status": status,
            "in_degree": in_deg,
            "out_degree": out_deg,
            "degree": in_deg + out_deg,
            "centrality": centrality,
        })

    return {
        "year": year,
        "group": group_clean,
        "min_volume_b": min_volume_b,
        "bilateral_data_available": True,
        "is_synthetic_fallback": False,
        "message": None,
        "total_nodes": len(final_nodes),
        "total_links": len(filtered_links),
        "nodes": final_nodes,
        "links": filtered_links,
    }
