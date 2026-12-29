from fastapi.testclient import TestClient

from backend.main import app


def test_health_and_cpp_bridge_roundtrip() -> None:
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        payload = health.json()
        assert payload["status"] == "ok"
        assert payload["cpp_engine"]["available"] is True
        assert payload["database"]["connected"] is True
        assert payload["database"]["table_count"] >= 4

        start_resp = client.post("/api/simulation/start", json={"scenario": "normal"})
        assert start_resp.status_code == 200
        assert start_resp.json()["initialized"] is True

        step_resp = client.post("/api/simulation/step", json={"dt": 0.1, "steps": 5})
        assert step_resp.status_code == 200
        data = step_resp.json()
        assert data["step_count"] == 5
        assert abs(data["sim_time"] - 0.5) < 1e-6

        reset_resp = client.post("/api/simulation/reset")
        assert reset_resp.status_code == 200
        assert reset_resp.json()["step_count"] == 0

        root_resp = client.get("/")
        assert root_resp.status_code == 200
        assert "ITMS Control" in root_resp.text

        settings_resp = client.get("/api/settings")
        assert settings_resp.status_code == 200
        assert settings_resp.json()["default_cycle_duration"] == 60.0
