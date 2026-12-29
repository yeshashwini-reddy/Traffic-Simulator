from fastapi.testclient import TestClient

from backend.main import app


def test_phase2_simulation_scenarios_spawn_and_signals() -> None:
    with TestClient(app) as client:
        # 1. Start simulation under uneven scenario
        r = client.post(
            "/api/simulation/start",
            json={"scenario": "uneven", "seed": 123, "density_scale": 1.4},
        )
        assert r.status_code == 200
        st = r.json()
        assert st["scenario"] == "uneven"
        assert len(st["intersections"]) == 1
        assert len(st["vehicles"]) >= 1

        # 2. Spawn distinct vehicle types
        for vtype, direction, turn in [
            ("bus", "N", "straight"),
            ("truck", "E", "right"),
            ("motorcycle", "S", "left"),
            ("emergency", "W", "straight"),
        ]:
            sp = client.post(
                "/api/simulation/spawn",
                json={
                    "direction": direction,
                    "vehicle_type": vtype,
                    "turn_intent": turn,
                    "intersection_id": "INT-0",
                },
            )
            assert sp.status_code == 200
            assert sp.json()["spawned"] is True

        # 3. Advance simulation and check vehicle physics, metrics, and signal states
        step_r = client.post("/api/simulation/step", json={"dt": 0.1, "steps": 60})
        assert step_r.status_code == 200
        s2 = step_r.json()
        assert abs(s2["sim_time"] - 6.0) < 1e-6
        m = s2["metrics"]
        assert m["total_vehicles"] > 0
        assert len(m["direction_counts"]) == 4
        assert len(m["direction_speeds"]) == 4

        # 4. Manual signal control and safety check
        sig_r = client.post(
            "/api/simulation/signal",
            json={"intersection_id": "INT-0", "mode": "manual", "phase": "EW_GREEN"},
        )
        assert sig_r.status_code == 200
        client.post("/api/simulation/step", json={"dt": 0.1, "steps": 60})
        st_after = client.get("/api/simulation/state").json()
        colors = st_after["intersections"][0]["signal"]["colors"]
        # Never simultaneous green on orthogonal approaches
        assert not (colors["N"] == "green" and colors["E"] == "green")

        # 5. Pause & resume
        assert client.post("/api/simulation/pause").json()["running"] is False
        assert client.post("/api/simulation/resume").json()["running"] is True
