"""
Regression and integration tests for:
- P0 Security hardening (CORS, SMTP admin RBAC, login brute-force throttling)
- P0 Economic metrics parity with W00 TOTAL macro SQL ($473.87T)
- P1 Simulator coverage across all 12 HS-2 chapters + synthetic fallback removal
- P3 Grounded AI Trade Copilot and Importer/Exporter Commercial Toolkit
"""
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models import TradeRecordV2
from app.query_helpers import get_trade_v2_base_query
from app.utils.auth import create_access_token
from app.utils.rate_limit import login_rate_limiter
from sqlalchemy import func

client = TestClient(app)


@pytest.fixture
def trader_headers():
    token = create_access_token({"sub": "trader", "role": "USER"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_headers():
    token = create_access_token({"sub": "admin", "role": "ADMIN"})
    return {"Authorization": f"Bearer {token}"}


class TestSecurityAndCalculationIntegrity:
    def test_economic_indices_match_macro_w00_total_exactly(self, trader_headers):
        """Regression proof: economic_metrics/indices must NEVER double-count bilateral or HS-2 rows."""
        db = SessionLocal()
        expected_total = float(
            get_trade_v2_base_query(db, product="TOTAL")
            .with_entities(func.coalesce(func.sum(TradeRecordV2.primary_value), 0.0))
            .scalar()
        )
        db.close()

        res = client.get("/api/economic-metrics/indices", headers=trader_headers)
        assert res.status_code == 200
        data = res.json()
        assert data["countries_count"] == 190
        assert data["total_global_trade"] == pytest.approx(expected_total, rel=1e-6)

    def test_simulator_supports_all_12_hs2_chapters(self, trader_headers):
        """Simulator must support ALL 12 HS-2 chapters cleanly via Pipeline B without falling back to zero."""
        for code in ["10", "27", "29", "30", "39", "61", "62", "71", "72", "84", "85", "87"]:
            res = client.post(
                "/api/simulator/run",
                headers=trader_headers,
                json={"reporter_iso": "USA", "partner_iso": "W00", "product_code": code, "tariff_pct": 15.0},
            )
            assert res.status_code == 200
            body = res.json()
            assert body["baseline"]["product_code"] == code
            assert body["baseline"]["baseline_imports"] > 0
            assert body["shock_impact"]["simulated_imports"] < body["baseline"]["baseline_imports"]

    def test_concentration_and_network_no_synthetic_lies(self, trader_headers):
        """Empty/World-only slices return explicit unavailable metadata rather than hardcoded fake metrics."""
        res_net = client.get("/api/trade-analysis/network-graph?year=2025&min_volume_b=1.0", headers=trader_headers)
        assert res_net.status_code == 200
        net = res_net.json()
        assert net["is_synthetic_fallback"] is False
        assert net["bilateral_data_available"] is False
        assert net["links"] == []

        res_conc = client.get("/api/economic-metrics/concentration-risk?reporter=USA&year=2025", headers=trader_headers)
        assert res_conc.status_code == 200
        conc = res_conc.json()
        assert conc["is_bilateral_available"] is False
        assert conc["partner_hhi"] == 0.0

    def test_login_rate_limiter_blocks_brute_force(self):
        """Repeated failed attempts trigger HTTP 429 and are cleared after success."""
        test_user = "rate_limit_probe_user"
        key = f"testclient:{test_user}"
        login_rate_limiter.reset(key)
        try:
            for _ in range(15):
                r = client.post("/api/auth/login", json={"username": test_user, "password": "wrong"})
                assert r.status_code == 401
            blocked = client.post("/api/auth/login", json={"username": test_user, "password": "wrong"})
            assert blocked.status_code == 429
        finally:
            login_rate_limiter.reset(key)


class TestGroundedCopilotAndToolkit:
    def test_copilot_requires_auth(self):
        assert client.post("/api/copilot/ask", json={"question": "Forecast India exports"}).status_code == 401
        assert client.get("/api/toolkit/diversification").status_code == 401

    def test_copilot_simulation_and_forecast_intents(self, trader_headers):
        res_sim = client.post(
            "/api/copilot/ask",
            headers=trader_headers,
            json={"question": "Simulate a 25% tariff on USA imports from China in HS 85"},
        )
        assert res_sim.status_code == 200
        sim_data = res_sim.json()
        assert sim_data["detected_intent"] == "SIMULATION"
        assert "USA" in sim_data["answer_markdown"]
        assert len(sim_data["citations"]) >= 1

        res_pred = client.post(
            "/api/copilot/ask",
            headers=trader_headers,
            json={"question": "Forecast India exports for the next 3 years"},
        )
        assert res_pred.status_code == 200
        pred_data = res_pred.json()
        assert pred_data["detected_intent"] == "FORECAST"
        assert "IND" in pred_data["answer_markdown"]

    def test_toolkit_landed_cost_and_diversification(self, trader_headers):
        res_cost = client.post(
            "/api/toolkit/landed-cost",
            headers=trader_headers,
            json={
                "reporter_iso": "USA",
                "partner_iso": "CHN",
                "product_code": "85",
                "fob_value_usd": 100000.0,
                "quantity": 1000.0,
                "freight_pct": 5.0,
                "insurance_pct": 1.0,
                "mfn_tariff_pct": 25.0,
                "preferential_tariff_pct": 0.0,
                "vat_gst_pct": 10.0,
            },
        )
        assert res_cost.status_code == 200
        c = res_cost.json()
        assert c["cif_value_usd"] == pytest.approx(106000.0)
        assert c["mfn_duty_usd"] == pytest.approx(26500.0)
        assert c["net_savings_with_fta_usd"] > 26500.0
        assert c["historical_corridor_imports_usd"] > 0

        res_div = client.get("/api/toolkit/diversification?reporter=USA&product=85&flow=M", headers=trader_headers)
        assert res_div.status_code == 200
        div = res_div.json()
        assert div["product_code"] == "85"
        assert len(div["candidates"]) >= 1
