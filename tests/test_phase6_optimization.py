from fastapi.testclient import TestClient

from backend.main import app
from math_engine.optimizer import compute_adaptive_timings, compute_improvement_percent


def test_optimizer_constraints_and_nonzero_guard() -> None:
    assert compute_improvement_percent(0.0, 5.0, lower_is_better=True) is None
    assert abs(compute_improvement_percent(20.0, 15.0, lower_is_better=True) - 25.0) < 1e-9

    heavy_ns = {
        "id": "INT-0",
        "directions": {
            "N": {"arrivals": 45, "queue": 9, "count": 12, "avg_wait": 18.0, "density": 55.0},
            "S": {"arrivals": 18, "queue": 3, "count": 5, "avg_wait": 6.0, "density": 22.0},
            "E": {"arrivals": 6, "queue": 0, "count": 1, "avg_wait": 1.0, "density": 5.0},
            "W": {"arrivals": 5, "queue": 0, "count": 1, "avg_wait": 1.0, "density": 4.0},
        },
    }
    res = compute_adaptive_timings(
        heavy_ns,
        sim_time=90.0,
        min_green=10.0,
        max_green=45.0,
        pedestrian_min_green=12.0,
        include_pedestrian_constraint=True,
    )
    assert res["ns_green"] > res["ew_green"]
    assert 12.0 <= res["ns_green"] <= 45.0
    assert 12.0 <= res["ew_green"] <= 45.0
    assert res["linear_solver_residual"] < 1e-9


def test_paired_fixed_vs_adaptive_comparison() -> None:
    with TestClient(app) as client:
        resp = client.post(
            "/api/optimization/run",
            json={
                "scenario": "uneven",
                "seed": 42,
                "density_scale": 1.2,
                "duration_seconds": 90.0,
                "fixed_ns_green": 24.0,
                "fixed_ew_green": 24.0,
                "reoptimize_interval": 10.0,
                "apply_to_live": True,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["run_id"] >= 1
        assert data["fixed_metrics"]["throughput"] > 0
        assert data["adaptive_metrics"]["throughput"] > 0
        assert len(data["series"]["fixed"]) >= 9
        assert len(data["series"]["adaptive"]) >= 9
        # Under heavy Northbound uneven demand, adaptive should allocate more green to N-S than E-W
        final_t = data["adaptive_final_timings"][0]
        assert final_t["ns_green"] > final_t["ew_green"]
        # And reduce average waiting time vs equal 24/24 fixed split
        assert data["improvements"]["avg_waiting_time_pct"] is not None
        assert data["adaptive_metrics"]["avg_waiting_time"] < data["fixed_metrics"]["avg_waiting_time"]

        # Verify stored in SQLite
        hist = client.get("/api/optimization/results")
        assert hist.status_code == 200
        assert len(hist.json()["optimization_runs"]) >= 1
