"""
Unit and integration tests for the Analytics Upgrades suite:
1. Commodity Price Index Overlay & Correlation
2. Trade Concentration Risk Score (TCRI) & Rankings
3. Bilateral Trade Network Graph
4. Historical Trade Anomaly Detection & Macroeconomic Events
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _login(username: str, password: str) -> str:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, f"Login failed: {r.text}"
    return r.json()["access_token"]


@pytest.fixture(scope="module")
def user_headers():
    token = _login("trader", "Trader@Trade2026!")
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="module")
def admin_headers():
    token = _login("admin", "Admin@Trade2026!")
    return {"Authorization": f"Bearer {token}"}


class TestCommodityOverlay:
    """Tests for World Bank commodity price indices and econometric correlation."""

    def test_benchmarks_requires_auth(self):
        res = client.get("/api/commodities/benchmarks")
        assert res.status_code in [401, 403]

    def test_benchmarks_returns_200_and_catalog(self, user_headers):
        res = client.get("/api/commodities/benchmarks", headers=user_headers)
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) >= 4
        ids = [c["id"] for c in data]
        assert "crude_oil" in ids
        assert "wheat" in ids
        assert "copper" in ids
        assert "gold" in ids

        oil = next(c for c in data if c["id"] == "crude_oil")
        assert len(oil["timeline"]) >= 10
        base_item = next(t for t in oil["timeline"] if t["year"] == 2014)
        assert base_item["index"] == 100.0

    def test_correlation_calculation(self, user_headers):
        res = client.get(
            "/api/commodities/correlation?reporter=USA&flow=X&commodity=crude_oil",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["reporter"] == "USA"
        assert data["flow"] == "X"
        assert data["commodity_id"] == "crude_oil"
        assert "pearson_r" in data
        assert -1.0 <= data["pearson_r"] <= 1.0
        assert "spearman_rho" in data
        assert -1.0 <= data["spearman_rho"] <= 1.0
        assert "correlation_strength" in data
        assert "timeline" in data
        assert len(data["timeline"]) >= 10


class TestTradeConcentrationRisk:
    """Tests for Partner HHI, Product HHI, and composite TCRI score."""

    def test_concentration_risk_requires_auth(self):
        res = client.get("/api/economic-metrics/concentration-risk?reporter=USA")
        assert res.status_code in [401, 403]

    def test_concentration_risk_returns_metrics(self, user_headers):
        res = client.get(
            "/api/economic-metrics/concentration-risk?reporter=USA",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["reporter"] == "USA"
        assert "tcri_score" in data
        assert 0.0 <= data["tcri_score"] <= 100.0
        assert "risk_tier" in data
        assert data["risk_tier"] in ["Low Risk", "Moderate Risk", "High Risk", "Severe Risk"]
        assert "partner_hhi" in data
        assert "product_hhi" in data
        assert "cr1_partner" in data
        assert "cr3_partner" in data

    def test_concentration_rankings(self, user_headers):
        res = client.get(
            "/api/economic-metrics/concentration-risk/rankings?limit=15",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert isinstance(data, list)
        assert len(data) > 0
        assert len(data) <= 15
        scores = [item["tcri_score"] for item in data]
        assert scores == sorted(scores, reverse=True)


class TestBilateralNetworkGraph:
    """Tests for D3 bilateral trade network graph generation."""

    def test_network_graph_requires_auth(self):
        res = client.get("/api/trade-analysis/network-graph")
        assert res.status_code in [401, 403]

    def test_network_graph_structure(self, user_headers):
        res = client.get(
            "/api/trade-analysis/network-graph?year=2024&min_volume_b=1.0&group=all",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert "nodes" in data
        assert "links" in data
        assert isinstance(data["nodes"], list)
        assert isinstance(data["links"], list)
        if len(data["nodes"]) > 0:
            first_node = data["nodes"][0]
            assert "id" in first_node
            assert "name" in first_node
            assert "volume" in first_node
            assert "status" in first_node


class TestHistoricalAnomalyDetection:
    """Tests for YoY Z-score anomaly detection and macro annotations."""

    def test_anomalies_requires_auth(self):
        res = client.get("/api/trade-analysis/anomalies?reporter=USA")
        assert res.status_code in [401, 403]

    def test_anomalies_detection_and_tagging(self, user_headers):
        res = client.get(
            "/api/trade-analysis/anomalies?reporter=USA&flow=X&threshold_z=1.5",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["reporter"] == "USA"
        assert data["flow"] == "X"
        assert "mean_yoy_pct" in data
        assert "std_yoy_pct" in data
        assert "anomaly_count" in data
        assert "timeline" in data
        assert len(data["timeline"]) >= 10

        # Check that timeline items contain macro events where appropriate
        covid_year = next((t for t in data["timeline"] if t["year"] == 2020), None)
        if covid_year:
            assert covid_year["macro_event"] is not None
            assert "COVID-19" in covid_year["macro_event"]

    def test_anomaly_multi_method_detection(self, user_headers):
        res = client.get(
            "/api/trade-analysis/anomalies?reporter=USA&flow=X&threshold_z=1.5",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        if data["anomaly_count"] > 0:
            anom = data["anomalies"][0]
            assert "detection_method" in anom
            assert "severity_score" in anom
            assert anom["severity_score"] >= 0.0


class TestRemediationsAndIntegrations:
    """Tests for new remediation endpoints and enriched corridors."""

    def test_commodity_sync_endpoint(self, user_headers, admin_headers):
        # Trader must be rejected with 403 (RBAC enforcement)
        forbidden = client.post("/api/commodities/sync", headers=user_headers)
        assert forbidden.status_code == 403

        # Admin can sync commodity price benchmarks cleanly
        res = client.post("/api/commodities/sync", headers=admin_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "SUCCESS"
        assert data["synced_records"] >= 40

    def test_concentration_historical_trend(self, user_headers):
        res = client.get(
            "/api/economic-metrics/concentration-risk/trend?reporter=USA&start_year=2018&end_year=2024",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        assert data["reporter"] == "USA"
        assert "timeline" in data
        assert len(data["timeline"]) == 7
        for item in data["timeline"]:
            assert "tcri_score" in item
            assert "partner_hhi" in item

    def test_enriched_bilateral_corridors_in_network(self, user_headers):
        res = client.get(
            "/api/trade-analysis/network-graph?year=2024&min_volume_b=1.0&group=all",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        node_ids = {n["id"] for n in data["nodes"]}
        link_pairs = {(l["source"], l["target"]) for l in data["links"]}

        # Check enriched nodes
        assert "IND" in node_ids
        assert "USA" in node_ids
        assert "CHN" in node_ids

        # Check presence of major corridors
        assert ("CHN", "USA") in link_pairs or ("USA", "CHN") in link_pairs
        assert ("IND", "USA") in link_pairs or ("USA", "IND") in link_pairs

    def test_node_topological_metrics(self, user_headers):
        res = client.get(
            "/api/trade-analysis/network-graph?year=2024&min_volume_b=1.0&group=all",
            headers=user_headers,
        )
        assert res.status_code == 200
        data = res.json()
        for node in data["nodes"]:
            assert "in_degree" in node
            assert "out_degree" in node
            assert "centrality" in node

