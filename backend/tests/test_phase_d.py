"""Phase D tests: Global Backend Search and Custom Date-Range Filtering."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient) -> str:
    res = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_global_search_requires_auth(client: TestClient):
    assert client.get("/api/search?q=D-102").status_code == 401


def test_global_search_returns_categorized_results(client: TestClient):
    token = _login(client)
    res = client.get("/api/search?q=D-102", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert len(body["locations"]) >= 1
    assert len(body["sensors"]) >= 1
    assert body["locations"][0]["route"] == "/monitoring"


def test_dashboard_custom_date_range(client: TestClient):
    token = _login(client)
    headers = {"Authorization": f"Bearer {token}"}
    res = client.get("/api/dashboard/overview?start_date=2026-01-01&end_date=2026-12-31", headers=headers)
    assert res.status_code == 200
    assert res.json()["reporting_period"] == "2026-01-01 to 2026-12-31"
    bad = client.get("/api/dashboard/overview?start_date=invalid&end_date=2026-12-31", headers=headers)
    assert bad.status_code == 400


def test_root_cause_explicitly_rule_based(client: TestClient):
    token = _login(client)
    res = client.post(
        "/api/ai/root-cause",
        json={"location_id": 2, "water_level_pct": 80, "flow1_lpm": 200, "flow2_lpm": 70, "rainfall_mm_hr": 20},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["analysis_method"] == "RULE_BASED_HYDRAULIC"
    assert body["is_ml_prediction"] is False
