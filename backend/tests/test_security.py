"""Security tests covering authentication, ownership checks, admin RBAC, CSRF origin, and tampered tokens."""
import time
from fastapi.testclient import TestClient

from app.config import get_settings, reload_settings
from app.main import app
from app.security import SESSION_COOKIE_NAME, create_session_token, verify_session_token


def test_security_unauthorized_writes_blocked(monkeypatch):
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-secret-key-99999")
    monkeypatch.setenv("SESSION_SECRET", "test-session-signing-secret-123456")
    reload_settings()

    try:
        with TestClient(app) as client:
            # 1. Owner creates an analysis (receives signed HttpOnly cookie)
            create_resp = client.post(
                "/api/analysis",
                json={
                    "crop_code": "wheat",
                    "quantity": 50,
                    "unit": "quintal",
                    "origin_location": "Indore, MP",
                    "local_mandi_code": "indore",
                    "destination_mandi_code": "azadpur",
                    "storage_days": 30,
                    "storage_type": "warehouse",
                },
            )
            assert create_resp.status_code == 201
            uid = create_resp.json()["analysis_uid"]
            owner_cookie = create_resp.cookies.get(SESSION_COOKIE_NAME)
            assert owner_cookie

            # 2. Anonymous DELETE -> 401
            anon_client = TestClient(app)
            assert anon_client.delete(f"/api/analysis/{uid}").status_code == 401

            # 3. Anonymous confirm -> 401
            assert anon_client.post(f"/api/analysis/{uid}/confirm").status_code == 401

            # 4. Anonymous settings modification -> 401
            assert anon_client.put("/api/settings", json={"language": "hi"}).status_code == 401
            assert anon_client.put("/api/admin/settings", json={"language": "hi"}).status_code == 401

            # 5. Different user's session cannot confirm or delete -> 403
            other_client = TestClient(app)
            other_client.get("/api/auth/session")
            assert other_client.post(f"/api/analysis/{uid}/confirm").status_code == 403
            assert other_client.delete(f"/api/analysis/{uid}").status_code == 403

            # 6. Invalid tampered signature -> 401
            bad_client = TestClient(app)
            bad_client.cookies.set(SESSION_COOKIE_NAME, owner_cookie[:-4] + "ZZZZ")
            assert bad_client.post(f"/api/analysis/{uid}/confirm").status_code == 401

            # 7. Expired token rejected
            _, exp_token, _ = create_session_token(ttl_seconds=-10)
            sid, err = verify_session_token(exp_token)
            assert sid is None and err == "expired_session"

            # 8. Invalid Origin CSRF check -> 403
            csrf_resp = client.post(
                f"/api/analysis/{uid}/confirm",
                headers={"Origin": "https://evil.example.com"},
            )
            assert csrf_resp.status_code == 403

            # 9. Valid owner confirmation -> 200
            ok_confirm = client.post(f"/api/analysis/{uid}/confirm")
            assert ok_confirm.status_code == 200
            assert ok_confirm.json()["farmer_confirmed"] is True

            # 10. Valid admin settings update -> 200
            admin_resp = anon_client.put(
                "/api/admin/settings",
                json={"default_unit": "quintal"},
                headers={"X-Admin-Token": "test-admin-secret-key-99999"},
            )
            assert admin_resp.status_code == 200

            # 11. Valid owner delete -> 200
            assert client.delete(f"/api/analysis/{uid}").status_code == 200
    finally:
        reload_settings()
