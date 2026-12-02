"""Phase C tests: Admin User Management, Email/SMS Alerts, and MQTT Ingestion."""
import uuid
import pytest
from fastapi.testclient import TestClient

from app.alerts import _ALERT_CACHE, send_email_alert, send_sms_alert
from app.database import SessionLocal
from app.main import app
from app.mqtt_client import process_mqtt_payload


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, username: str = "admin", password: str = "admin123") -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_admin_create_and_update_user(client: TestClient):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    uname = f"tech_{uuid.uuid4().hex[:6]}"
    res = client.post(
        "/api/users",
        json={"username": uname, "email": f"{uname}@drainova.ai", "full_name": "Field Tech", "password": "secret123", "role": "OPERATOR"},
        headers=headers,
    )
    assert res.status_code == 200
    uid = res.json()["id"]

    upd = client.patch(f"/api/users/{uid}", json={"role": "VIEWER", "is_active": False}, headers=headers)
    assert upd.status_code == 200
    assert upd.json()["role"] == "VIEWER"
    assert upd.json()["is_active"] is False


def test_admin_cannot_deactivate_self(client: TestClient):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers).json()
    res = client.patch(f"/api/users/{me['id']}", json={"is_active": False}, headers=headers)
    assert res.status_code == 400


def test_non_admin_blocked_from_user_management(client: TestClient):
    token = _login(client, "operator", "operator123")
    res = client.post(
        "/api/users",
        json={"username": "x1", "email": "x1@drainova.ai", "full_name": "X", "password": "secret123", "role": "VIEWER"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 403


def test_email_and_sms_alerts_with_dedup(monkeypatch):
    _ALERT_CACHE.clear()
    monkeypatch.setenv("SMTP_HOST", "smtp.example.com")
    monkeypatch.setenv("ALERT_EMAIL_TO", "ops@drainova.ai")
    monkeypatch.setenv("TWILIO_ACCOUNT_SID", "AC123")
    monkeypatch.setenv("TWILIO_AUTH_TOKEN", "tok")
    monkeypatch.setenv("TWILIO_FROM_NUMBER", "+10000000000")
    monkeypatch.setenv("ALERT_SMS_TO", "+19999999999")

    class FakeSMTP:
        def __init__(self, *a, **kw): pass
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def send_message(self, msg): pass

    class FakeTwilioResp:
        status_code = 201

    monkeypatch.setattr("app.alerts.smtplib.SMTP", FakeSMTP)
    monkeypatch.setattr("app.alerts.httpx.post", lambda *a, **kw: FakeTwilioResp())

    with SessionLocal() as db:
        assert send_email_alert(db, "D-102", "Critical", "Blockage 80%") == "SENT"
        assert send_email_alert(db, "D-102", "Critical", "Blockage 80%") == "DEDUPLICATED"
        assert send_sms_alert(db, "D-102", "Critical", "Blockage 80%") == "SENT"
        assert send_sms_alert(db, "D-102", "Critical", "Blockage 80%") == "DEDUPLICATED"


def test_mqtt_payload_and_status(client: TestClient):
    token = _login(client)
    res = client.get("/api/mqtt/status", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert "broker" in res.json()

    with SessionLocal() as db:
        out = process_mqtt_payload(db, '{"location_code": "D-101", "water_level_pct": 33.5, "flow1_lpm": 140, "flow2_lpm": 132, "rainfall_mm_hr": 2.0}')
        assert out["status"] == "ingested"
        with pytest.raises(ValueError):
            process_mqtt_payload(db, "not-json")
