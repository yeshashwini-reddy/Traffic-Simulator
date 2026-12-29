"""Real-time simulation telemetry recorder and Pandas analytics aggregator."""

from __future__ import annotations

from collections import deque
from typing import Any, Deque, Dict, List

import pandas as pd


class TelemetryRecorder:
    """Stores bounded simulation snapshots in memory for live analytics and Module 10 SVD."""

    def __init__(self, maxlen: int = 400) -> None:
        self._snapshots: Deque[Dict[str, Any]] = deque(maxlen=maxlen)

    def clear(self) -> None:
        self._snapshots.clear()

    def record(self, sim_state: Dict[str, Any]) -> None:
        m = sim_state.get("metrics", {})
        inters = sim_state.get("intersections", [])
        sig = inters[0].get("signal", {}) if inters else {}
        sim_time = float(sim_state.get("sim_time", 0.0))

        # Avoid duplicate consecutive timestamps
        if self._snapshots and abs(self._snapshots[-1]["sim_time"] - sim_time) < 1e-6:
            return

        counts = m.get("direction_counts", [0, 0, 0, 0])
        waits = m.get("direction_waits", [0.0, 0.0, 0.0, 0.0])
        dens = m.get("direction_densities", [0.0, 0.0, 0.0, 0.0])
        queues = m.get("direction_queues", [0, 0, 0, 0])
        speeds = m.get("direction_speeds", [0.0, 0.0, 0.0, 0.0])

        self._snapshots.append(
            {
                "sim_time": sim_time,
                "scenario": sim_state.get("scenario", "normal"),
                "adaptive_mode": bool(sim_state.get("adaptive_mode", False)),
                "total_vehicles": int(m.get("total_vehicles", 0)),
                "waiting_vehicles": int(m.get("waiting_vehicles", 0)),
                "avg_speed": float(m.get("avg_speed", 0.0)),
                "avg_waiting_time": float(m.get("avg_waiting_time", 0.0)),
                "traffic_density": float(m.get("traffic_density", 0.0)),
                "max_queue_length": int(m.get("max_queue_length", 0)),
                "throughput": int(m.get("throughput", 0)),
                "total_spawned": int(m.get("total_spawned", 0)),
                "total_stops": int(m.get("total_stops", 0)),
                "ns_green": float(sig.get("ns_green", 24.0)),
                "ew_green": float(sig.get("ew_green", 24.0)),
                "N_count": int(counts[0]),
                "S_count": int(counts[1]),
                "E_count": int(counts[2]),
                "W_count": int(counts[3]),
                "N_wait": float(waits[0]),
                "S_wait": float(waits[1]),
                "E_wait": float(waits[2]),
                "W_wait": float(waits[3]),
                "N_density": float(dens[0]),
                "S_density": float(dens[1]),
                "E_density": float(dens[2]),
                "W_density": float(dens[3]),
                "N_queue": int(queues[0]),
                "S_queue": int(queues[1]),
                "E_queue": int(queues[2]),
                "W_queue": int(queues[3]),
                "N_speed": float(speeds[0]),
                "S_speed": float(speeds[1]),
                "E_speed": float(speeds[2]),
                "W_speed": float(speeds[3]),
            }
        )

    def snapshots(self) -> List[Dict[str, Any]]:
        return list(self._snapshots)

    def build_analytics_payload(self) -> Dict[str, Any]:
        snaps = list(self._snapshots)
        if not snaps:
            return {
                "count": 0,
                "series": [],
                "summary": {},
            }
        df = pd.DataFrame(snaps)
        summary = {
            "samples": int(len(df)),
            "sim_time_span": float(df["sim_time"].max() - df["sim_time"].min()),
            "mean_avg_speed": float(df["avg_speed"].mean()),
            "mean_avg_wait": float(df["avg_waiting_time"].mean()),
            "peak_density": float(df["traffic_density"].max()),
            "peak_queue": int(df["max_queue_length"].max()),
            "latest_throughput": int(df["throughput"].iloc[-1]),
            "latest_total_spawned": int(df["total_spawned"].iloc[-1]),
            "direction_mean_waits": {
                "N": float(df["N_wait"].mean()),
                "S": float(df["S_wait"].mean()),
                "E": float(df["E_wait"].mean()),
                "W": float(df["W_wait"].mean()),
            },
        }
        return {
            "count": len(snaps),
            "series": snaps,
            "summary": summary,
        }

    def build_svd_matrix(self) -> Dict[str, Any]:
        snaps = list(self._snapshots)
        cols = [
            "N_count",
            "S_count",
            "E_count",
            "W_count",
            "avg_speed",
            "avg_waiting_time",
            "max_queue_length",
            "traffic_density",
        ]
        if not snaps:
            return {"matrix": [], "feature_names": cols, "timestamps": []}
        matrix = [[float(row[c]) for c in cols] for row in snaps]
        timestamps = [float(row["sim_time"]) for row in snaps]
        return {"matrix": matrix, "feature_names": cols, "timestamps": timestamps}
