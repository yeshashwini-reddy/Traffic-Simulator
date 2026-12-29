from fastapi.testclient import TestClient

from backend.main import app


def test_multi_intersection_network_and_math_matrices() -> None:
    with TestClient(app) as client:
        r = client.post(
            "/api/simulation/start",
            json={"scenario": "multi_intersection", "seed": 77, "density_scale": 1.1},
        )
        assert r.status_code == 200
        st = r.json()
        assert len(st["intersections"]) == 4
        assert st["metrics"]["active_intersections"] == 4

        # Advance 30 seconds so vehicles propagate across connecting roads
        client.post("/api/simulation/step", json={"dt": 0.1, "steps": 300})
        inters = client.get("/api/intersections").json()
        assert inters["count"] == 4
        assert all(i["arrivals"] > 0 for i in inters["intersections"])

        # Network-level transition matrix & eigenanalysis
        live = client.get("/api/math/live-inputs").json()
        assert len(live["intersection_ids"]) == 4
        assert live["network_transition_matrix"] is not None
        assert len(live["network_transition_matrix"]) == 4

        eig_net = client.post("/api/math/eigen", json={"matrix_a": live["network_transition_matrix"]})
        assert eig_net.status_code == 200
        assert eig_net.json()["dominant_pattern"]["is_column_stochastic"] is True

        # Paired optimization also works across all 4 intersections simultaneously
        opt = client.post(
            "/api/optimization/run",
            json={
                "scenario": "multi_intersection",
                "seed": 77,
                "duration_seconds": 60.0,
                "reoptimize_interval": 15.0,
            },
        )
        assert opt.status_code == 200
        assert len(opt.json()["adaptive_final_timings"]) == 4
