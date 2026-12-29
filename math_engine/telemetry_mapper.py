"""Builds traffic vectors, feature matrices, and transition models from live C++ simulation state."""

from __future__ import annotations

from typing import Any, Dict, List


DIRS = ["N", "S", "E", "W"]


def _turn_exit_index(in_idx: int, turn: str) -> int:
    # 0=N, 1=S, 2=E, 3=W
    if turn == "straight":
        return in_idx
    if turn == "left":
        return {0: 3, 3: 1, 1: 2, 2: 0}[in_idx]
    return {0: 2, 2: 1, 1: 3, 3: 0}[in_idx]


def extract_live_math_inputs(sim_state: Dict[str, Any], history_snapshots: List[Dict[str, Any]]) -> Dict[str, Any]:
    metrics = sim_state.get("metrics", {})
    counts = [float(x) for x in metrics.get("direction_counts", [0, 0, 0, 0])]
    speeds = [float(x) for x in metrics.get("direction_speeds", [0, 0, 0, 0])]
    waits = [float(x) for x in metrics.get("direction_waits", [0, 0, 0, 0])]
    densities = [float(x) for x in metrics.get("direction_densities", [0, 0, 0, 0])]
    queues = [float(x) for x in metrics.get("direction_queues", [0, 0, 0, 0])]

    # Build 4x4 directional OD / routing proportion matrix from live vehicle turn intents
    vehicles = sim_state.get("vehicles", [])
    flow_counts = [[0.0] * 4 for _ in range(4)]
    dir_map = {"N": 0, "S": 1, "E": 2, "W": 3}

    for v in vehicles:
        in_d = dir_map.get(v.get("direction", "N"), 0)
        out_d = _turn_exit_index(in_d, v.get("turn_intent", "straight"))
        flow_counts[out_d][in_d] += 1.0

    # Column-stochastic transition matrix P (fallback to calibrated lane-turn ratios when approach has 0 vehicles)
    default_turns = {"straight": 0.70, "left": 0.15, "right": 0.15}
    transition_P = [[0.0] * 4 for _ in range(4)]
    for col in range(4):
        col_total = sum(flow_counts[row][col] for row in range(4))
        if col_total > 0:
            for row in range(4):
                transition_P[row][col] = flow_counts[row][col] / col_total
        else:
            for turn_name, prob in default_turns.items():
                transition_P[_turn_exit_index(col, turn_name)][col] += prob

    # Feature matrix for Module 2: rows = directions (or recent snapshots), cols = [count, avg_speed, avg_wait, density]
    feature_matrix = [
        [counts[i], speeds[i], waits[i], densities[i]]
        for i in range(4)
    ]
    if len(history_snapshots) >= 2:
        # Also provide temporal telemetry slice if available
        pass

    # Module 3 invertible flow-coupling matrix built from live approach counts + capacity weights
    flow_matrix = [
        [flow_counts[i][j] + (4.0 if i == j else 0.35) for j in range(4)]
        for i in range(4)
    ]

    # Module 5 diagonally dominant traffic equilibrium system A x = b:
    # Represents coupled green-pressure allocation where diagonal reflects self-clearance capacity
    # and off-diagonals reflect opposing/turning coupling from live counts & queues.
    b_demand = [max(5.0, counts[i] * 2.5 + queues[i] * 3.0 + waits[i] * 0.4) for i in range(4)]
    A_sys = [[0.0] * 4 for _ in range(4)]
    for i in range(4):
        for j in range(4):
            if i == j:
                A_sys[i][j] = 4.0 + 0.15 * queues[i]
            else:
                A_sys[i][j] = -0.35 * transition_P[i][j]

    # Multi-intersection flow & transition matrices when >1 intersections are present
    intersections = sim_state.get("intersections", [])
    network_flow_matrix = None
    network_transition_matrix = None
    intersection_ids = [inter.get("id", f"INT-{idx}") for idx, inter in enumerate(intersections)]
    if len(intersections) > 1:
        idx_map = {iid: idx for idx, iid in enumerate(intersection_ids)}
        n_inter = len(intersections)
        nf = [[0.0] * n_inter for _ in range(n_inter)]
        for col_idx, inter in enumerate(intersections):
            dirs_obj = inter.get("directions", {})
            stays_or_exits = 0.0
            for d_code in DIRS:
                d_info = dirs_obj.get(d_code, {})
                ds_id = d_info.get("downstream", "")
                dep = float(d_info.get("departures", 0.0)) + 1.0  # Laplace smoothing when early in sim
                if ds_id and ds_id in idx_map:
                    nf[idx_map[ds_id]][col_idx] += dep
                else:
                    stays_or_exits += dep
            nf[col_idx][col_idx] += stays_or_exits * 0.25

        nt = [[0.0] * n_inter for _ in range(n_inter)]
        for c_i in range(n_inter):
            csum = sum(nf[r_i][c_i] for r_i in range(n_inter))
            if csum > 0:
                for r_i in range(n_inter):
                    nt[r_i][c_i] = nf[r_i][c_i] / csum
        network_flow_matrix = nf
        network_transition_matrix = nt

    return {
        "directions": DIRS,
        "intersection_ids": intersection_ids,
        "vectors": {
            "counts": counts,
            "speeds": speeds,
            "waits": waits,
            "densities": densities,
            "queues": queues,
        },
        "feature_matrix": feature_matrix,
        "feature_names": ["vehicle_count", "avg_speed", "waiting_time", "density"],
        "flow_matrix": flow_matrix,
        "transition_matrix": transition_P,
        "network_flow_matrix": network_flow_matrix,
        "network_transition_matrix": network_transition_matrix,
        "linear_system": {"A": A_sys, "b": b_demand},
    }
