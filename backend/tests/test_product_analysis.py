import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import init_db, SessionLocal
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


def test_product_analysis_requires_auth(client):
    """All product analysis endpoints must return 401 when unauthenticated."""
    endpoints = [
        "/api/product-analysis/list",
        "/api/product-analysis/profile?product=TOTAL",
        "/api/product-analysis/trend?product=TOTAL",
        "/api/product-analysis/top-exporters?product=TOTAL",
        "/api/product-analysis/top-importers?product=TOTAL",
    ]
    for ep in endpoints:
        res = client.get(ep)
        assert res.status_code == 401, f"Expected 401 on unauthenticated {ep}"


def test_product_list_endpoint(client, auth_headers):
    """Product list returns the 12 selected UN Comtrade HS-2 product chapters."""
    res = client.get("/api/product-analysis/list", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    assert len(data) == 12
    codes = {d["cmd_code"] for d in data}
    expected_codes = {"10", "27", "29", "30", "39", "61", "62", "71", "72", "84", "85", "87"}
    assert codes == expected_codes


def test_product_granular_request_valid(client, auth_headers):
    """Granular product codes (30, 84, 85, 87) return 200 OK in dedicated product module."""
    for code in ["30", "84", "85", "87"]:
        res = client.get(f"/api/product-analysis/profile?product={code}", headers=auth_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["cmd_code"] == code
        assert data["total_trade_value"] > 0


def test_product_profile_missing_product_returns_400(client, auth_headers):
    """Missing or blank product parameter must return 400 Bad Request."""
    res = client.get("/api/product-analysis/profile", headers=auth_headers)
    assert res.status_code == 400

    res_empty = client.get("/api/product-analysis/profile?product=", headers=auth_headers)
    assert res_empty.status_code == 400


def test_product_profile_total_rejected_by_strict_pipeline_b(client, auth_headers):
    """Pipeline B /profile must strictly reject macro 'TOTAL' with HTTP 400 (Reports use macro_profile_service)."""
    res = client.get("/api/product-analysis/profile?product=TOTAL", headers=auth_headers)
    assert res.status_code == 400
    assert "total" in res.json()["detail"].lower()


def test_product_profile_single_year_growth_is_null(client, auth_headers):
    """When a single year is selected for a valid HS-2 product, growth rate safely returns null."""
    res = client.get("/api/product-analysis/profile?product=84&start_year=2020&end_year=2020", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    assert data["no_data"] is False
    assert data["cmd_code"] == "84"
    assert data["export_growth"] is None
    assert data["import_growth"] is None


def test_product_trend_endpoint(client, auth_headers):
    """Historical yearly trend for valid HS-2 chapter, and rejects TOTAL."""
    # Rejects TOTAL on product trend
    res_total = client.get("/api/product-analysis/trend?product=TOTAL", headers=auth_headers)
    assert res_total.status_code == 400

    # Accepts valid HS-2 chapter (84 Machinery)
    res = client.get("/api/product-analysis/trend?product=84", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    assert len(data) >= 10
    for item in data:
        assert item["export_value"] > 0
        assert item["import_value"] > 0
        assert item["total_value"] == pytest.approx(item["export_value"] + item["import_value"], rel=1e-5)


def test_product_top_exporters_endpoint(client, auth_headers):
    """Top exporters for HS-2 category and rejection of TOTAL."""
    # Rejects TOTAL
    res_total = client.get("/api/product-analysis/top-exporters?product=TOTAL", headers=auth_headers)
    assert res_total.status_code == 400

    # Accepts valid HS-2 code
    res = client.get("/api/product-analysis/top-exporters?product=85&limit=10", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    assert len(data) >= 3
    top_isos = [d["country_iso"] for d in data]
    assert "CHN" in top_isos or "USA" in top_isos or "DEU" in top_isos
    for i in range(len(data) - 1):
        assert data[i]["trade_value"] >= data[i + 1]["trade_value"]


def test_product_top_importers_endpoint(client, auth_headers):
    """Top importers for HS-2 category and rejection of TOTAL."""
    # Rejects TOTAL
    res_total = client.get("/api/product-analysis/top-importers?product=TOTAL", headers=auth_headers)
    assert res_total.status_code == 400

    # Accepts valid HS-2 code
    res = client.get("/api/product-analysis/top-importers?product=27&limit=10", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()

    assert len(data) >= 3
    top_isos = [d["country_iso"] for d in data]
    assert "USA" in top_isos or "CHN" in top_isos or "IND" in top_isos
    for i in range(len(data) - 1):
        assert data[i]["trade_value"] >= data[i + 1]["trade_value"]
