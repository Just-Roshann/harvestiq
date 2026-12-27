"""Ten realistic capstone test scenarios (Problem Statement 12)."""
from datetime import date, timedelta
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app.main import app
from app.providers.datagovin_provider import DataGovInMandiProvider
from app.schemas import HistoricalPointOut
from app.services.forecasting import generate_price_forecast
from app.services.validation import validate_market_records


def test_01_normal_wheat_100q_analysis():
    with TestClient(app) as client:
        r = client.post(
            "/api/analysis",
            json={
                "crop_code": "wheat",
                "quantity": 100,
                "unit": "quintal",
                "origin_location": "Sanwer, Indore, MP",
                "local_mandi_code": "indore",
                "destination_mandi_code": "azadpur",
                "storage_days": 30,
                "storage_type": "warehouse",
            },
        )
        assert r.status_code == 201
        d = r.json()
        assert len(d["strategies"]) == 3
        assert len(d["agent_logs"]) == 6
        assert d["recommendation_payload"]["consistency_ok"] is True
        assert d["recommendation_payload"]["disclaimer"]
        assert client.delete(f"/api/analysis/{d['analysis_uid']}").status_code == 200


def test_02_alternative_crop_soybean():
    with TestClient(app) as client:
        r = client.post(
            "/api/analysis",
            json={
                "crop_code": "soybean",
                "quantity": 60,
                "unit": "quintal",
                "origin_location": "Ujjain, MP",
                "local_mandi_code": "ujjain",
                "destination_mandi_code": "indore",
                "storage_days": 30,
                "storage_type": "warehouse",
            },
        )
        assert r.status_code == 201
        d = r.json()
        assert d["crop_code"] == "soybean"
        storage_log = next(l for l in d["agent_logs"] if l["agent_id"] == "agent_04_storage_risk")
        assert storage_log["output_json"]["rag_citations_count"] >= 1
        client.delete(f"/api/analysis/{d['analysis_uid']}")


def test_03_incomplete_user_input_rejected():
    with TestClient(app) as client:
        r = client.post("/api/analysis", json={"crop_code": "wheat"})
        assert r.status_code == 422


def test_04_invalid_inputs_rejected():
    with TestClient(app) as client:
        assert client.post("/api/analysis", json={"crop_code": "wheat", "quantity": -10, "origin_location": "Indore", "local_mandi_code": "indore"}).status_code == 422
        assert client.post("/api/analysis", json={"crop_code": "unobtainium", "quantity": 10, "origin_location": "Indore", "local_mandi_code": "indore"}).status_code == 400
        assert client.post("/api/analysis", json={"crop_code": "wheat", "quantity": 10, "unit": "bushel", "origin_location": "Indore", "local_mandi_code": "indore"}).status_code == 422


def test_05_high_storage_risk_tomato_ambient():
    with TestClient(app) as client:
        r = client.post(
            "/api/analysis",
            json={
                "crop_code": "tomato",
                "quantity": 50,
                "unit": "quintal",
                "origin_location": "Nashik, MH",
                "local_mandi_code": "lasalgaon",
                "destination_mandi_code": "pune",
                "storage_days": 20,
                "storage_type": "ambient",
            },
        )
        assert r.status_code == 201
        d = r.json()
        storage_log = next(l for l in d["agent_logs"] if l["agent_id"] == "agent_04_storage_risk")
        assert storage_log["output_json"]["risk_level"] == "high"
        assert storage_log["status"] == "warning"
        client.delete(f"/api/analysis/{d['analysis_uid']}")


def test_06_external_market_api_failure_handled(monkeypatch):
    monkeypatch.setenv("DATA_GOV_IN_API_KEY", "dummy-key-for-mock-test")
    from app.config import reload_settings
    reload_settings()
    try:
        provider = DataGovInMandiProvider(allow_demo_fallback=False, max_retries=1)
        with patch("httpx.Client.get", side_effect=httpx.TimeoutException("timeout")):
            res = provider.get_latest_prices(None, crop_code="wheat")
            assert res == []
            assert "timed out" in (provider.last_error or "").lower()
    finally:
        monkeypatch.setenv("DATA_GOV_IN_API_KEY", "")
        reload_settings()


def test_07_gemini_unavailable_fallback_completes(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    from app.config import reload_settings
    reload_settings()
    with TestClient(app) as client:
        st = client.get("/api/ai/status").json()
        assert st["gemini_configured"] is False
        assert st["active_mode"] == "deterministic_demo"
        r = client.post(
            "/api/analysis",
            json={"crop_code": "mustard", "quantity": 40, "unit": "quintal", "origin_location": "Alwar, RJ", "local_mandi_code": "alwar", "storage_days": 30},
        )
        assert r.status_code == 201
        assert r.json()["ai_provider"] == "deterministic_demo"
        client.delete(f"/api/analysis/{r.json()['analysis_uid']}")


def test_08_conflicting_and_stale_market_data_detected():
    today = date.today()
    old = today - timedelta(days=10)
    records = [
        {"crop_code": "wheat", "mandi_code": "indore", "mandi_name": "Indore", "min_price": 2400, "modal_price": 2500, "max_price": 2600, "unit": "INR/quintal", "market_date": today},
        {"crop_code": "wheat", "mandi_code": "indore", "mandi_name": "Indore", "min_price": 2400, "modal_price": 2700, "max_price": 2800, "unit": "INR/quintal", "market_date": today},  # conflict
        {"crop_code": "wheat", "mandi_code": "ujjain", "mandi_name": "Ujjain", "min_price": 24, "modal_price": 25, "max_price": 26, "unit": "INR/kg", "market_date": today},  # wrong unit
        {"crop_code": "wheat", "mandi_code": "dewas", "mandi_name": "Dewas", "min_price": 2300, "modal_price": 2400, "max_price": 2500, "unit": "INR/quintal", "market_date": old},  # stale
    ]
    valid, issues, summary = validate_market_records(records)
    assert summary["conflicts_detected"] == 1
    assert summary["unit_mismatches"] == 1
    assert summary["stale_count"] == 1
    assert len(valid) == 2
    assert any("Conflicting" in i for i in issues)


def test_09_low_forecast_confidence_disclosed():
    start = date.today() - timedelta(days=12)
    pts = [HistoricalPointOut(date=start + timedelta(days=i), min_price=2400, max_price=2600, modal_price=2500 + (i % 3) * 15) for i in range(12)]
    fc = generate_price_forecast(pts, horizon_days=30, source_id="test_short", data_mode="demo")
    assert fc["data_sufficiency"] == "limited"
    assert fc["model_version"] == "2.0.0"
    assert fc["beats_baseline"] is False
    assert any("Insufficient" in l for l in fc["limitations"])


def test_10_validation_and_human_confirmation_audit():
    with TestClient(app) as client:
        r = client.post(
            "/api/analysis",
            json={"crop_code": "onion", "quantity": 80, "unit": "quintal", "origin_location": "Lasalgaon, MH", "local_mandi_code": "lasalgaon", "storage_days": 30, "storage_type": "warehouse"},
        )
        assert r.status_code == 201
        uid = r.json()["analysis_uid"]
        # Unauthenticated client rejected
        assert TestClient(app).post(f"/api/analysis/{uid}/confirm").status_code == 401
        # Owner confirms cleanly
        c = client.post(f"/api/analysis/{uid}/confirm")
        assert c.status_code == 200
        assert c.json()["confirmed_at"]
        assert client.delete(f"/api/analysis/{uid}").status_code == 200
