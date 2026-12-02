"""Phase A tests: Authentication, RBAC, and Dashboard Date Filtering."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, username: str, password: str) -> str:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return res.json()["access_token"]


def test_unauthenticated_returns_401(client: TestClient):
    for path in ("/api/dashboard/overview", "/api/locations", "/api/maintenance", "/api/users", "/api/settings"):
        res = client.get(path)
        assert res.status_code == 401, f"Expected 401 for {path}, got {res.status_code}"


def test_invalid_jwt_returns_401(client: TestClient):
    res = client.get("/api/dashboard/overview", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert res.status_code == 401


def test_admin_permissions(client: TestClient):
    token = _login(client, "admin", "admin123")
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/users", headers=headers).status_code == 200
    assert client.put("/api/settings", json={"key": "voice_alerts_enabled", "value": "true"}, headers=headers).status_code == 200


def test_operator_permissions(client: TestClient):
    token = _login(client, "operator", "operator123")
    headers = {"Authorization": f"Bearer {token}"}
    # Operator can read and create maintenance
    assert client.get("/api/locations", headers=headers).status_code == 200
    assert client.post(
        "/api/maintenance",
        json={"location_id": 1, "title": "Operator Check", "priority": "Low", "scheduled_date": "2026-12-10"},
        headers=headers,
    ).status_code == 200
    # Operator cannot access Admin-only endpoints
    assert client.get("/api/users", headers=headers).status_code == 403
    assert client.put("/api/settings", json={"key": "data_source", "value": "SIMULATED"}, headers=headers).status_code == 403


def test_viewer_readonly_restrictions(client: TestClient):
    token = _login(client, "viewer", "viewer123")
    headers = {"Authorization": f"Bearer {token}"}
    # Viewer can read
    assert client.get("/api/dashboard/overview", headers=headers).status_code == 200
    assert client.get("/api/locations", headers=headers).status_code == 200
    # Viewer cannot mutate
    assert client.post(
        "/api/maintenance",
        json={"location_id": 1, "title": "Blocked", "priority": "Low", "scheduled_date": "2026-12-10"},
        headers=headers,
    ).status_code == 403
    assert client.post(
        "/api/simulator/run",
        json={"rainfall_mm_hr": 10, "water_level_pct": 30, "flow_rate_lpm": 100, "blockage_pct": 10, "capacity_lpm": 500},
        headers=headers,
    ).status_code == 403
    assert client.put("/api/settings", json={"key": "data_source", "value": "SIMULATED"}, headers=headers).status_code == 403


def test_dashboard_date_filtering(client: TestClient):
    token = _login(client, "admin", "admin123")
    headers = {"Authorization": f"Bearer {token}"}
    r1 = client.get("/api/dashboard/overview?range_days=1", headers=headers)
    assert r1.status_code == 200
    r30 = client.get("/api/dashboard/overview?range_days=30", headers=headers)
    assert r30.status_code == 200
    r_invalid = client.get("/api/dashboard/overview?range_days=0", headers=headers)
    assert r_invalid.status_code == 422
