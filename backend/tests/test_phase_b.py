"""Phase B tests: WebSocket Telemetry, Weather API, and Configurable AI Assistant."""
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient) -> str:
    res = client.post("/api/auth/login", json={"username": "admin", "password": "admin123"})
    assert res.status_code == 200
    return res.json()["access_token"]


def test_websocket_rejects_unauthenticated(client: TestClient):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/ws/telemetry"):
            pass


def test_websocket_authenticated_snapshot(client: TestClient):
    token = _login(client)
    with client.websocket_connect(f"/api/ws/telemetry?token={token}") as ws:
        msg = ws.receive_json()
        assert msg["type"] == "snapshot"
        assert isinstance(msg["locations"], list)
        assert len(msg["locations"]) > 0


def test_weather_demo_mode_fallback(client: TestClient, monkeypatch):
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    token = _login(client)
    res = client.get("/api/weather", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["source"] == "DEMO_MODE"


def test_weather_live_api_mocked(client: TestClient, monkeypatch):
    monkeypatch.setenv("OPENWEATHER_API_KEY", "test-key")
    token = _login(client)
    client.put("/api/settings", json={"key": "weather_mode", "value": "LIVE_API"}, headers={"Authorization": f"Bearer {token}"})

    class FakeResp:
        status_code = 200
        def json(self):
            return {"name": "Chennai", "main": {"temp": 31.2, "humidity": 72}, "rain": {"1h": 4.5}, "weather": [{"description": "light rain"}]}

    monkeypatch.setattr("app.router_enterprise.httpx.get", lambda *a, **kw: FakeResp())
    res = client.get("/api/weather", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["source"] == "LIVE_API"
    assert res.json()["rainfall_mm_hr"] == 4.5
    client.put("/api/settings", json={"key": "weather_mode", "value": "DEMO_MODE"}, headers={"Authorization": f"Bearer {token}"})


def test_assistant_rule_engine_fallback(client: TestClient, monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    token = _login(client)
    res = client.post("/api/assistant/query", json={"question": "Which drainage location has the highest risk?"}, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "DATABASE_RULE_ENGINE"
    assert "D-" in body["answer"]


def test_assistant_llm_api_mocked(client: TestClient, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    token = _login(client)

    class FakeLLMResp:
        status_code = 200
        def json(self):
            return {"candidates": [{"content": {"parts": [{"text": "Verified: D-102 is highest risk."}]}}]}

    monkeypatch.setattr("app.router_enterprise.httpx.post", lambda *a, **kw: FakeLLMResp())
    res = client.post("/api/assistant/query", json={"question": "Summary?"}, headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["source"] == "LLM_API"
