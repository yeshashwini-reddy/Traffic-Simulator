"""Intelligent Traffic Signal Timing Optimizer (Webster Cycle + Constrained Linear Demand Allocation)."""

from __future__ import annotations

from typing import Any, Dict, Optional

from math_engine.module5_linear_systems import gaussian_elimination_pivoting


def compute_adaptive_timings(
    intersection: Dict[str, Any],
    sim_time: float,
    min_green: float = 10.0,
    max_green: float = 45.0,
    yellow_duration: float = 3.0,
    all_red_duration: float = 2.0,
    pedestrian_min_green: float = 12.0,
    include_pedestrian_constraint: bool = True,
    target_cycle_duration: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Compute safe, feasible N-S and E-W green durations from live intersection measurements:
    - Estimates directional critical flow ratios from arrival rates and bounded queue pressure
    - Computes Webster optimal cycle length C0 = (1.5 L + 5) / (1 - Y)
    - Solves coupled green conservation + demand proportionality linear system via Gaussian elimination
    - Enforces min_green, pedestrian floor, max_green, and clearance intervals without inflating light phases.
    """
    eff_min = max(float(min_green), float(pedestrian_min_green) if include_pedestrian_constraint else float(min_green))
    eff_max = max(eff_min + 2.0, float(max_green))
    lost_time = 2.0 * (float(yellow_duration) + float(all_red_duration))

    dirs = intersection.get("directions", {})
    elapsed = max(12.0, float(sim_time))
    sat_flow = 1.05  # veh/s nominal saturation flow across 2 lanes

    def _dir_pressure(code: str) -> Dict[str, float]:
        d = dirs.get(code, {})
        arrivals = float(d.get("arrivals", 0.0))
        queue = float(d.get("queue", 0.0))
        count = float(d.get("count", 0.0))
        wait = float(d.get("avg_wait", 0.0))
        arrival_rate = arrivals / elapsed
        # Bounded queue & wait feedback prevents Webster pole saturation while reacting strongly to queues
        queue_term = min(0.32, 0.028 * queue + 0.012 * count + 0.004 * wait)
        flow_ratio = min(0.68, (arrival_rate / sat_flow) + queue_term)
        return {
            "arrival_rate": arrival_rate,
            "queue": queue,
            "count": count,
            "wait": wait,
            "flow_ratio": flow_ratio,
        }

    pN = _dir_pressure("N")
    pS = _dir_pressure("S")
    pE = _dir_pressure("E")
    pW = _dir_pressure("W")

    y_ns = max(0.08, pN["flow_ratio"], pS["flow_ratio"])
    y_ew = max(0.08, pE["flow_ratio"], pW["flow_ratio"])
    w_ns = max(0.12, 0.70 * y_ns + 0.30 * (pN["flow_ratio"] + pS["flow_ratio"]) * 0.5)
    w_ew = max(0.12, 0.70 * y_ew + 0.30 * (pE["flow_ratio"] + pW["flow_ratio"]) * 0.5)

    Y_total = min(0.82, y_ns + y_ew)
    webster_cycle = (1.5 * lost_time + 5.0) / max(0.18, 1.0 - Y_total)

    min_cycle = 2.0 * eff_min + lost_time
    max_cycle = 2.0 * eff_max + lost_time
    if target_cycle_duration is not None and target_cycle_duration > min_cycle:
        chosen_cycle = max(min_cycle, min(max_cycle, float(target_cycle_duration)))
    else:
        # Cap baseline adaptive cycle at a responsive ceiling (e.g., 74s unless user specifies higher)
        chosen_cycle = max(min_cycle, min(min(max_cycle, 74.0), webster_cycle))

    available_green = max(2.0 * eff_min, chosen_cycle - lost_time)

    # Coupled linear system solved with Module 5 Gaussian elimination:
    # g_ns + g_ew = available_green
    # w_ew * g_ns - w_ns * g_ew = queue_bias
    q_ns = pN["queue"] + pS["queue"]
    q_ew = pE["queue"] + pW["queue"]
    queue_bias = max(-3.0, min(3.0, 0.25 * (q_ns - q_ew)))

    A_sys = [[1.0, 1.0], [w_ew, -w_ns]]
    b_sys = [available_green, queue_bias]
    solve_res = gaussian_elimination_pivoting(A_sys, b_sys)
    raw_ns, raw_ew = solve_res["solution"]

    # Box-constrained projection:
    # Do not dump excess green onto a light opposing phase if the heavy phase hits eff_max.
    ns_green = max(eff_min, min(eff_max, raw_ns))
    ew_green = max(eff_min, min(eff_max, raw_ew))

    if raw_ns < eff_min and raw_ew > eff_min:
        ew_green = max(eff_min, min(eff_max, available_green - eff_min))
    elif raw_ew < eff_min and raw_ns > eff_min:
        ns_green = max(eff_min, min(eff_max, available_green - eff_min))

    ns_green = round(ns_green, 2)
    ew_green = round(ew_green, 2)
    actual_cycle = round(ns_green + ew_green + lost_time, 2)

    return {
        "intersection_id": intersection.get("id", "INT-0"),
        "ns_green": ns_green,
        "ew_green": ew_green,
        "yellow_duration": float(yellow_duration),
        "all_red_duration": float(all_red_duration),
        "cycle_duration": actual_cycle,
        "webster_unclamped_cycle": round(webster_cycle, 2),
        "critical_flow_ratios": {"y_ns": round(y_ns, 4), "y_ew": round(y_ew, 4), "Y_sum": round(Y_total, 4)},
        "weights": {"w_ns": round(w_ns, 4), "w_ew": round(w_ew, 4)},
        "constraints_applied": {
            "effective_min_green": eff_min,
            "max_green": eff_max,
            "lost_time": lost_time,
            "pedestrian_enforced": include_pedestrian_constraint,
        },
        "linear_solver_residual": solve_res.get("residual_norm", 0.0),
    }


def compute_improvement_percent(baseline: float, optimized: float, lower_is_better: bool = True) -> Optional[float]:
    """Calculate percentage improvement ONLY when baseline metric is nonzero."""
    if abs(baseline) < 1e-9:
        return None
    if lower_is_better:
        return ((baseline - optimized) / baseline) * 100.0
    return ((optimized - baseline) / baseline) * 100.0
