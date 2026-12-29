import numpy as np
from fastapi.testclient import TestClient

from backend.main import app
from math_engine.module10_svd import analyze_svd


def test_module10_svd_reconstruction_and_energy() -> None:
    # Exact rank-2 matrix of size 6x4
    u = np.array([[1, 2], [2, 1], [3, 4], [4, 3], [5, 2], [6, 5]], dtype=float)
    v = np.array([[1, 0, 2, 1], [0, 1, 1, 3]], dtype=float)
    A = (u @ v).tolist()

    r2 = analyze_svd(A, rank_k=2, feature_names=["N", "S", "E", "W"])
    assert r2["reconstruction_frobenius_error"] < 1e-10
    assert abs(r2["retained_energy_percent"] - 100.0) < 1e-9

    r1 = analyze_svd(A, rank_k=1, feature_names=["N", "S", "E", "W"])
    assert r1["reconstruction_frobenius_error"] > 0.1
    assert r1["retained_energy_percent"] < 100.0
    assert r1["singular_values"][0] >= r1["singular_values"][1]


def test_live_analytics_and_svd_endpoint() -> None:
    with TestClient(app) as client:
        client.post("/api/simulation/start", json={"scenario": "peak_hour", "seed": 55})
        for _ in range(10):
            client.post("/api/simulation/step", json={"dt": 0.1, "steps": 10})

        hist = client.get("/api/analytics/history")
        assert hist.status_code == 200
        hdata = hist.json()
        assert hdata["count"] >= 10
        assert hdata["summary"]["samples"] >= 10

        svd_resp = client.post("/api/math/svd", json={"source": "live", "rank_k": 2, "center_columns": True})
        assert svd_resp.status_code == 200
        sdata = svd_resp.json()
        assert sdata["shape"][0] >= 10
        assert sdata["shape"][1] == 8
        assert sdata["selected_rank_k"] == 2
        assert 0.0 < sdata["retained_energy_percent"] <= 100.0
        assert len(sdata["dominant_patterns"]) >= 1
