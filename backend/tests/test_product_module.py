"""
Comprehensive Test Suite for Dedicated HS-2 Product Analysis Module.
Verifies all 12 HS-2 chapters, API endpoints, partner HHI concentration,
CAGR growth calculations, pagination, coverage reporting, and strict macro isolation.
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db, SessionLocal
from app.models import ProductCategory, ProductTradeRecord, TradeRecordV2
from app.services.product_comtrade_client import VALID_HS2_CODES, ProductComtradeClient
from app.utils.auth import seed_default_users

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    init_db()
    db = SessionLocal()
    seed_default_users(db)
    db.close()

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def auth_headers(client):
    res = client.post("/api/auth/login", json={"username": "trader", "password": "Trader@Trade2026!"})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_headers(client):
    res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin@Trade2026!"})
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_product_categories_registered(client, auth_headers):
    """Verify that all 12 official HS-2 product categories are registered in the database."""
    res = client.get("/api/product-analysis/categories", headers=auth_headers)
    assert res.status_code == 200
    cats = res.json()

    assert len(cats) == 12
    codes = {c["hs2_code"] for c in cats}
    expected_codes = {"10", "27", "29", "30", "39", "61", "62", "71", "72", "84", "85", "87"}
    assert codes == expected_codes

    for c in cats:
        assert c["category_name"]
        assert c["description"]
        assert "HS2017" in c["classification_version"] or "H5" in c["classification_version"]
        assert c["total_records"] > 0


def test_product_client_normalization_and_validation():
    """Verify that ProductComtradeClient rejects TOTAL and normalizes valid HS-2 codes."""
    client = ProductComtradeClient()

    # Rejects TOTAL
    with pytest.raises(ValueError):
        client.validate_commodity_code("TOTAL")

    # Rejects invalid code
    with pytest.raises(ValueError):
        client.validate_commodity_code("999")

    # Accepts valid HS-2 codes
    for code in ["10", "27", "84", "85", "87"]:
        assert client.validate_commodity_code(code) == code

    # Normalization test
    raw_record = {
        "period": "2024",
        "flowCode": "M",
        "reporterCodeIsoAlpha3": "USA",
        "reporterDesc": "United States",
        "partnerCodeIsoAlpha3": "CHN",
        "partnerDesc": "China",
        "cmdCode": "84",
        "primaryValue": 55000000.0,
        "qty": 12000.0,
        "netWgt": 45000.0,
    }
    norm = client.normalize_record(raw_record)
    assert norm is not None
    assert norm["commodity_code"] == "84"
    assert norm["flow_code"] == "M"
    assert norm["is_world_partner"] is False
    assert norm["trade_value_usd"] == 55000000.0

    # Normalization rejects TOTAL
    raw_total = dict(raw_record, cmdCode="TOTAL")
    assert client.normalize_record(raw_total) is None


def test_product_summary_kpis(client, auth_headers):
    """Verify summary KPIs endpoint for HS-2 chapters."""
    # Test Machinery (HS 84)
    res_84 = client.get("/api/product-analysis/summary?product=84", headers=auth_headers)
    assert res_84.status_code == 200
    data_84 = res_84.json()

    assert data_84["no_data"] is False
    assert data_84["commodity_code"] == "84"
    assert "Machinery" in data_84["commodity_desc"]
    assert data_84["total_exports"] > 0
    assert data_84["total_imports"] > 0
    assert data_84["total_trade"] == pytest.approx(data_84["total_exports"] + data_84["total_imports"], rel=1e-5)

    # Test Cereals (HS 10)
    res_10 = client.get("/api/product-analysis/summary?product=10&reporter=USA", headers=auth_headers)
    assert res_10.status_code == 200
    data_10 = res_10.json()
    assert data_10["commodity_code"] == "10"
    assert data_10["total_exports"] > 0
    assert data_10["product_share_of_trade"] is not None
    assert 0.0 < data_10["product_share_of_trade"] < 100.0

    # Test rejection of TOTAL with 400
    res_total = client.get("/api/product-analysis/summary?product=TOTAL", headers=auth_headers)
    assert res_total.status_code == 400

    # Test rejection of invalid code
    res_inv = client.get("/api/product-analysis/summary?product=UNKNOWN", headers=auth_headers)
    assert res_inv.status_code == 400


def test_product_trend_endpoint(client, auth_headers):
    """Verify annual trend timeline endpoint for HS-2 product."""
    res = client.get("/api/product-analysis/trend?product=85&reporter=USA", headers=auth_headers)
    assert res.status_code == 200
    trend = res.json()

    assert len(trend) >= 10
    years = [t["year"] for t in trend]
    assert 2014 in years
    assert 2024 in years
    for t in trend:
        assert t["export_value"] > 0
        assert t["import_value"] > 0
        assert t["total_value"] == pytest.approx(t["export_value"] + t["import_value"], rel=1e-5)


def test_product_top_exporters_and_importers(client, auth_headers):
    """Verify top exporting and importing countries rankings."""
    res_exp = client.get("/api/product-analysis/top-exporters?product=87&year=2024", headers=auth_headers)
    assert res_exp.status_code == 200
    exporters = res_exp.json()

    assert len(exporters) >= 3
    assert exporters[0]["trade_value"] >= exporters[1]["trade_value"]
    assert sum(e["share_percentage"] for e in exporters) == pytest.approx(100.0, rel=1e-2)

    res_imp = client.get("/api/product-analysis/top-importers?product=27&year=2024", headers=auth_headers)
    assert res_imp.status_code == 200
    importers = res_imp.json()
    assert len(importers) >= 3
    assert importers[0]["trade_value"] >= importers[1]["trade_value"]


def test_product_bilateral_partners(client, auth_headers):
    """Verify bilateral partner drill-down excludes World aggregate."""
    res = client.get("/api/product-analysis/partners?product=30&reporter=USA&flow=X", headers=auth_headers)
    assert res.status_code == 200
    partners = res.json()

    assert len(partners) >= 1
    partner_isos = [p["partner_iso"] for p in partners]
    assert "W00" not in partner_isos
    assert "WORLD" not in partner_isos


def test_product_country_comparison(client, auth_headers):
    """Verify multi-country comparison endpoint for product category."""
    res = client.get("/api/product-analysis/country-comparison?product=71&countries=USA,CHN,IND", headers=auth_headers)
    assert res.status_code == 200
    comparison = res.json()

    assert len(comparison) == 3
    isos = {c["country_iso"] for c in comparison}
    assert isos == {"USA", "CHN", "IND"}
    for c in comparison:
        assert c["total_exports"] > 0
        assert c["total_imports"] > 0


def test_product_concentration_risk(client, auth_headers):
    """Verify product-specific partner HHI, CR1, CR3 concentration calculation."""
    res = client.get("/api/product-analysis/concentration?product=84&reporter=USA&flow=X", headers=auth_headers)
    assert res.status_code == 200
    conc = res.json()

    assert conc["commodity_code"] == "84"
    assert conc["partner_hhi"] > 0.0
    assert 0.0 <= conc["cr1_partner"] <= 100.0
    assert conc["cr3_partner"] >= conc["cr1_partner"]
    assert conc["risk_tier"] in ("Low Concentration", "Moderate Concentration", "High Concentration")
    assert 0.0 <= conc["risk_score"] <= 100.0


def test_product_growth_analytics(client, auth_headers):
    """Verify multi-year CAGR and growth analytics endpoint."""
    res = client.get("/api/product-analysis/growth?product=85&reporter=CHN", headers=auth_headers)
    assert res.status_code == 200
    growth = res.json()

    assert growth["commodity_code"] == "85"
    assert growth["cagr_export"] is not None
    assert growth["cagr_import"] is not None
    assert len(growth["growth_trend"]) > 0


def test_product_records_explorer(client, auth_headers):
    """Verify paginated product trade records endpoint with sorting and filtering."""
    res = client.get("/api/product-analysis/records?product=84&page=1&page_size=10&sort_by=trade_value_usd&sort_order=desc", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    assert data["total_count"] > 0
    assert data["page"] == 1
    assert len(data["records"]) <= 10
    first_rec = data["records"][0]
    assert first_rec["commodity_code"] == "84"
    assert first_rec["trade_value_usd"] > 0


def test_product_coverage_matrix(client, auth_headers):
    """Verify coverage reporting endpoint across all 12 HS-2 categories."""
    res = client.get("/api/product-analysis/coverage", headers=auth_headers)
    assert res.status_code == 200
    matrix = res.json()

    assert len(matrix) == 12
    for item in matrix:
        assert item["hs2_code"] in VALID_HS2_CODES
        assert item["record_count"] > 0
        assert item["status"] == "SYNCHRONIZED"
        assert item["first_year"] == 2014
        assert item["latest_year"] == 2025


def test_product_sync_admin_protection(client, auth_headers, admin_headers):
    """Verify that product sync is strictly restricted to ADMIN role."""
    # Normal trader should be forbidden (403)
    res_trader = client.post("/api/product-analysis/sync?product=84", headers=auth_headers)
    assert res_trader.status_code == 403

    # Admin is authorized (200)
    res_admin = client.post("/api/product-analysis/sync?product=84", headers=admin_headers)
    assert res_admin.status_code == 200
    data = res_admin.json()
    assert "status" in data


def test_strict_macro_isolation():
    """
    CRITICAL ARCHITECTURAL PROOF:
    Verify that Macro trade records (trade_records_v2) remain completely isolated from product_trade_records.
    """
    db = SessionLocal()
    # 1. All records in trade_records_v2 preserved cleanly
    macro_total_count = db.query(TradeRecordV2).count()
    assert macro_total_count >= 5045

    # 2. Dedicated product_trade_records only contains the 12 HS-2 codes and zero 'TOTAL' records
    total_in_prod_table = (
        db.query(ProductTradeRecord)
        .filter(ProductTradeRecord.commodity_code == "TOTAL")
        .count()
    )
    assert total_in_prod_table == 0, "product_trade_records must NEVER contain 'TOTAL' aggregate records!"

    # 3. Product categories table contains exactly 12 categories
    assert db.query(ProductCategory).count() == 12
    db.close()
