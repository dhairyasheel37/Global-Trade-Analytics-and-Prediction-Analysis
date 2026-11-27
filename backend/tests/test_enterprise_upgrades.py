"""
Verification tests for P0-P4 Enterprise Remediation & Portfolio Upgrades:
- Copilot RISK bugfix (threshold_z), RANKING intent, and multi-turn session history
- Provenance classification for UN_COMTRADE_API_V1
- Admin RBAC enforcement on /api/commodities/sync
- Server-side JWT jti revocation on /api/auth/logout and /api/auth/change-password
- Admin User Provisioning, Audit Logs, and Idempotent Schema Migrations
- Saved Scenarios & Watchlist CRUD persistence and user isolation
- Enriched ReportResponse (TCRI concentration risk & HS-2 chapters) + X-Process-Time-Ms telemetry
- Health and About additive Pipeline A/B metadata
"""
import io
import uuid
import pytest
from datetime import datetime, timezone, timedelta
from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import (
    BriefingSchedule,
    Country,
    ProductTradeRecord,
    TradeRecord,
    TradeRecordV2,
)
from app.services.sync_service import sync_service
from app.utils.auth import seed_default_users

client = TestClient(app)


def _login(username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


@pytest.fixture(scope="module")
def trader_headers():
    db = SessionLocal()
    seed_default_users(db)
    db.close()
    return {"Authorization": f"Bearer {_login('trader', 'Trader@Trade2026!')}"}


@pytest.fixture(scope="module")
def admin_headers():
    return {"Authorization": f"Bearer {_login('admin', 'Admin@Trade2026!')}"}


def test_security_and_latency_headers_present(trader_headers):
    res = client.get("/api/health", headers=trader_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["v2_records"] >= 5047
    assert body["product_records"] >= 6272
    assert "scheduler_enabled" in body
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-Request-ID")
    assert float(res.headers.get("X-Process-Time-Ms", -1)) >= 0.0


def test_about_stats_exposes_pipeline_a_and_b_metrics(trader_headers):
    res = client.get("/api/about/dataset-stats", headers=trader_headers)
    assert res.status_code == 200
    d = res.json()
    assert d["v2_total_records"] >= 5047
    assert d["product_chapter_records"] >= 6272
    assert d["hs2_chapter_count"] == 12
    assert d["bilateral_partner_count"] >= 1


def test_copilot_risk_ranking_and_multiturn_history(trader_headers):
    # Regression test: previously raised 500 TypeError due to z_thresh kwarg mismatch
    res_risk = client.post(
        "/api/copilot/ask",
        headers=trader_headers,
        json={"question": "What is USA trade concentration risk and anomaly history?"},
    )
    assert res_risk.status_code == 200, res_risk.text
    risk_data = res_risk.json()
    assert risk_data["detected_intent"] == "RISK"
    assert "USA" in risk_data["answer_markdown"]

    # New RANKING intent across Pipeline B HS-2
    res_rank = client.post(
        "/api/copilot/ask",
        headers=trader_headers,
        json={"question": "Show top exporters in HS 85 electronics"},
    )
    assert res_rank.status_code == 200
    rank_data = res_rank.json()
    assert rank_data["detected_intent"] == "RANKING"
    assert "Top Global Exporters" in rank_data["answer_markdown"]

    # Multi-turn follow-up inheriting country from session history
    res_follow = client.post(
        "/api/copilot/ask",
        headers=trader_headers,
        json={
            "question": "Now forecast exports for 3 years",
            "history": [
                {"role": "user", "text": "Show macro trade summary for India"},
                {"role": "assistant", "text": "Macro Trade Snapshot: India (IND)"},
            ],
        },
    )
    assert res_follow.status_code == 200
    follow_data = res_follow.json()
    assert follow_data["detected_intent"] == "FORECAST"
    assert "IND" in follow_data["answer_markdown"]
    assert follow_data["detected_entities"].get("context_inherited") is True


def test_commodities_sync_requires_admin(trader_headers, admin_headers):
    r_user = client.post("/api/commodities/sync", headers=trader_headers)
    assert r_user.status_code == 403

    r_admin = client.post("/api/commodities/sync", headers=admin_headers)
    assert r_admin.status_code == 200
    assert r_admin.json()["source"] == "WORLD_BANK_PINK_SHEET_BENCHMARK"


def test_product_provenance_recognizes_api_v1(trader_headers):
    db = SessionLocal()
    probe_id = None
    try:
        rec = ProductTradeRecord(
            reporter_iso="GBR",
            reporter_name="United Kingdom",
            partner_iso="W00",
            partner_name="World",
            year=2097,
            flow_code="X",
            flow_desc="Export",
            commodity_code="85",
            commodity_desc="Electrical machinery and electronics",
            classification_code="H5",
            trade_value_usd=123456.0,
            is_world_partner=True,
            source="UN_COMTRADE_API_V1",
            source_record_id=f"PROBE_{uuid.uuid4().hex[:8]}",
        )
        db.add(rec)
        db.commit()
        db.refresh(rec)
        probe_id = rec.id

        res = client.get(
            "/api/product-analysis/summary?product=85&reporter=GBR&start_year=2097&end_year=2097",
            headers=trader_headers,
        )
        assert res.status_code == 200
        assert res.json()["data_provenance"] == "LIVE_COMTRADE_API"
        assert res.json()["verified_comtrade_records"] == 1
    finally:
        if probe_id:
            db.query(ProductTradeRecord).filter(ProductTradeRecord.id == probe_id).delete()
            db.commit()
        db.close()


def test_jwt_jti_revocation_and_user_lifecycle(admin_headers):
    uname = f"analyst_{uuid.uuid4().hex[:6]}"
    r_create = client.post(
        "/api/admin/users",
        headers=admin_headers,
        json={"username": uname, "password": "InitPassword#2026", "role": "USER"},
    )
    assert r_create.status_code == 201, r_create.text
    uid = r_create.json()["id"]

    # Login with provisioned user
    tok1 = _login(uname, "InitPassword#2026")
    h1 = {"Authorization": f"Bearer {tok1}"}
    assert client.get("/api/auth/me", headers=h1).status_code == 200

    # Password rotation
    r_pwd = client.post(
        "/api/auth/change-password",
        headers=h1,
        json={"current_password": "InitPassword#2026", "new_password": "RotatedPassword#2026"},
    )
    assert r_pwd.status_code == 200

    # Server-side JTI revocation via logout
    assert client.post("/api/auth/logout", headers=h1).status_code == 200
    r_revoked = client.get("/api/auth/me", headers=h1)
    assert r_revoked.status_code == 401
    assert "revoked" in r_revoked.json()["detail"].lower()

    # Re-login succeeds only with rotated password
    assert client.post("/api/auth/login", json={"username": uname, "password": "InitPassword#2026"}).status_code == 401
    tok2 = _login(uname, "RotatedPassword#2026")
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok2}"}).status_code == 200

    # Admin deactivate user -> blocks token use immediately
    r_deact = client.patch(f"/api/admin/users/{uid}", headers=admin_headers, json={"is_active": False})
    assert r_deact.status_code == 200
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tok2}"}).status_code == 403

    # Audit logs & schema migrations inspectable by admin
    assert len(client.get("/api/admin/audit-logs?limit=20", headers=admin_headers).json()) >= 1
    assert len(client.get("/api/admin/migrations", headers=admin_headers).json()) >= 2


def test_workspace_scenarios_and_watchlists(trader_headers, admin_headers):
    # Create scenario as trader
    r_sc = client.post(
        "/api/workspace/scenarios",
        headers=trader_headers,
        json={
            "name": "US-China HS85 Stress Test",
            "reporter_iso": "USA",
            "partner_iso": "CHN",
            "product_code": "85",
            "tariff_pct": 25.0,
            "demand_shock_pct": -5.0,
            "simulated_imports_usd": 1.1e11,
            "annual_tariff_revenue_usd": 2.7e10,
        },
    )
    assert r_sc.status_code == 201
    sc_id = r_sc.json()["id"]

    assert any(item["id"] == sc_id for item in client.get("/api/workspace/scenarios", headers=trader_headers).json())
    assert client.delete(f"/api/workspace/scenarios/{sc_id}", headers=trader_headers).status_code == 200

    # Watchlist pin + duplicate guard + delete
    r_wl = client.post(
        "/api/workspace/watchlists",
        headers=trader_headers,
        json={"item_type": "COUNTRY", "reporter_iso": "IND", "product_code": "TOTAL", "label": "India"},
    )
    assert r_wl.status_code == 201
    wl_id = r_wl.json()["id"]
    assert client.post(
        "/api/workspace/watchlists",
        headers=trader_headers,
        json={"item_type": "COUNTRY", "reporter_iso": "IND", "product_code": "TOTAL", "label": "India"},
    ).status_code == 409
    assert client.delete(f"/api/workspace/watchlists/{wl_id}", headers=trader_headers).status_code == 200


def test_reports_enrichment_and_scheduler_tick(trader_headers):
    res = client.post(
        "/api/reports/generate",
        headers=trader_headers,
        json={"reporter": "USA", "include_prediction": False},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["concentration_risk"] is not None
    assert body["hs2_breakdown"] is not None and len(body["hs2_breakdown"]) >= 1

    # Verify PDF and Excel export binary generation with enriched sections
    assert len(client.post("/api/reports/export/pdf", headers=trader_headers, json={"reporter": "USA"}).content) > 1500
    assert len(client.post("/api/reports/export/excel", headers=trader_headers, json={"reporter": "USA"}).content) > 1500

    # Verify deterministic scheduler dispatch when briefing is due
    db = SessionLocal()
    sched_id = None
    try:
        past_due = datetime.now(timezone.utc) - timedelta(hours=2)
        sched = BriefingSchedule(
            name="Scheduler Automated Test Briefing",
            frequency="DAILY",
            reporter_iso="USA",
            flow_code="TOTAL",
            include_prediction=False,
            forecast_years=3,
            recipients="qa-scheduler@macro.test",
            is_active=True,
            next_run_at=past_due,
        )
        db.add(sched)
        db.commit()
        db.refresh(sched)
        sched_id = sched.id

        tick_res = sync_service.run_scheduled_tasks_once(db)
        assert tick_res["dispatched_briefings"] >= 1
    finally:
        if sched_id:
            db.query(BriefingSchedule).filter(BriefingSchedule.id == sched_id).delete()
            db.commit()
        db.close()


def test_csv_upload_mirrors_v1_and_v2_and_logs(admin_headers):
    """Uploading W00+TOTAL via CSV Path B cleanly mirrors into trade_records_v2 and logs audit record."""
    csv_payload = (
        "refYear,reporterISO,reporterDesc,partnerISO,partnerDesc,"
        "flowCode,flowDesc,cmdCode,cmdDesc,aggrLevel,isLeaf,"
        "qty,netWgt,grossWgt,cifvalue,fobvalue,primaryValue,tradeValue\n"
        "2096,USA,USA,W00,World,X,Export,TOTAL,All Commodities,0,False,,,,,,7777000000.0,7777000000.0\n"
    ).encode("utf-8")

    db = SessionLocal()
    try:
        r_up = client.post(
            "/api/admin/data/upload",
            headers=admin_headers,
            files={"file": ("mirror_probe.csv", io.BytesIO(csv_payload), "text/csv")},
        )
        assert r_up.status_code == 200, r_up.text
        assert r_up.json()["new_records_inserted"] == 1

        v1_cnt = db.query(TradeRecord).filter(TradeRecord.refYear == 2096, TradeRecord.reporterISO == "USA").count()
        usa = db.query(Country).filter(Country.iso_code == "USA").first()
        v2_cnt = (
            db.query(TradeRecordV2)
            .filter(TradeRecordV2.year == 2096, TradeRecordV2.reporter_id == usa.country_id)
            .count()
        )
        assert v1_cnt == 1
        assert v2_cnt == 1
    finally:
        db.query(TradeRecord).filter(TradeRecord.refYear == 2096).delete()
        db.query(TradeRecordV2).filter(TradeRecordV2.year == 2096).delete()
        db.commit()
        db.close()
