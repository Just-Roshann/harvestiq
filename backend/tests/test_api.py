"""End-to-end API tests using FastAPI TestClient."""
from fastapi.testclient import TestClient

from app.main import app


def test_health_and_reference_endpoints():
    with TestClient(app) as client:
        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["status"] == "ok"
        assert h.json()["crops_loaded"] >= 5
        assert h.json()["mandis_loaded"] >= 10

        crops = client.get("/api/commodities")
        assert crops.status_code == 200
        assert any(c["code"] == "wheat" for c in crops.json())

        prices = client.get("/api/prices?crop=wheat")
        assert prices.status_code == 200
        assert len(prices.json()) >= 5
        assert prices.json()[0]["data_mode"] in ("demo", "live")

        hist = client.get("/api/prices/history?crop=wheat&mandi=indore&days=90")
        assert hist.status_code == 200
        assert len(hist.json()["points"]) > 30


def test_analysis_history_and_pdf_report():
    with TestClient(app) as client:
        resp = client.post(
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
                "risk_tolerance": "balanced",
                "language": "en",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        uid = body["analysis_uid"]
        assert len(body["strategies"]) == 3
        assert len(body["agent_logs"]) == 6

        pdf = client.get(f"/api/analysis/{uid}/report.pdf")
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF")

        # Cleanup test record
        deleted = client.delete(f"/api/analysis/{uid}")
        assert deleted.status_code == 200


def test_invalid_profit_and_analysis_rejected():
    with TestClient(app) as client:
        bad = client.post("/api/analysis", json={"crop_code": "unknowncrop", "quantity": 10, "origin_location": "Indore", "local_mandi_code": "indore"})
        assert bad.status_code == 400
        bad_short = client.post("/api/analysis", json={"crop_code": "wheat", "quantity": 10, "origin_location": "X", "local_mandi_code": "indore"})
        assert bad_short.status_code == 422
        bad_calc = client.post("/api/profit/calculate", json={"crop_code": "wheat", "quantity": -5, "current_local_price": 2400, "future_expected_price": 2600, "destination_price": 2700})
        assert bad_calc.status_code == 422
