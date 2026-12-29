from __future__ import annotations

import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.db import DatabaseManager
from backend.schemas import (
    AdaptiveModeRequest,
    DensityUpdateRequest,
    EigenRequest,
    LinearSystemRequest,
    ManualSignalRequest,
    MatrixMathRequest,
    OptimizationRunRequest,
    PolynomialLabRequest,
    ReciprocalRequest,
    ScenarioChangeRequest,
    SettingsUpdateRequest,
    SignalTimingsRequest,
    SimulationStartRequest,
    SimulationStepRequest,
    SpawnVehicleRequest,
    SvdRequest,
    TransformationRequest,
    VectorMathRequest,
    VectorSpaceRequest,
)
from backend.sim_bridge import CppSimulationBridge, SimulationBridgeError
from backend.telemetry import TelemetryRecorder
from math_engine.module1_vectors import analyze_vectors
from math_engine.module2_vector_spaces import analyze_vector_space
from math_engine.module3_matrices import analyze_matrices
from math_engine.module4_transformations import analyze_transformation
from math_engine.module5_linear_systems import solve_and_compare_linear_system
from math_engine.module6_eigen import analyze_eigen
from math_engine.module7_theory_eq_1 import analyze_polynomial_theory1
from math_engine.module8_theory_eq_2 import apply_transformation_analysis
from math_engine.module9_reciprocal import analyze_reciprocal_equation
from math_engine.module10_svd import analyze_svd
from math_engine.optimizer import compute_adaptive_timings, compute_improvement_percent
from math_engine.telemetry_mapper import extract_live_math_inputs

ROOT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

db = DatabaseManager()
bridge = CppSimulationBridge()
telemetry = TelemetryRecorder()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        if bridge.exe_path.exists():
            bridge.send_command({"cmd": "init", "scenario": "normal", "running": False})
    except SimulationBridgeError:
        pass
    yield
    bridge.close()


app = FastAPI(
    title="Intelligent Traffic Flow Optimization System",
    version="0.1.0",
    lifespan=lifespan,
)

if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.exception_handler(SimulationBridgeError)
async def bridge_exception_handler(_request: Request, exc: SimulationBridgeError) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def value_exception_handler(_request: Request, exc: ValueError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/")
async def serve_index() -> FileResponse:
    index_path = FRONTEND_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Frontend index.html not found")
    return FileResponse(str(index_path))


@app.get("/api/health")
async def get_health() -> Dict[str, Any]:
    cpp_status: Dict[str, Any]
    try:
        pong = bridge.ping()
        cpp_status = {
            "available": True,
            "binary": str(bridge.exe_path),
            "engine": pong.get("engine", "traffic_sim_cpp17"),
        }
    except SimulationBridgeError as exc:
        cpp_status = {
            "available": False,
            "binary": str(bridge.exe_path),
            "error": str(exc),
        }

    return {
        "status": "ok" if cpp_status["available"] else "degraded",
        "python_version": sys.version.split()[0],
        "cpp_engine": cpp_status,
        "database": db.check_health(),
    }


@app.post("/api/simulation/start")
async def start_simulation(req: SimulationStartRequest) -> Dict[str, Any]:
    state = bridge.send_command(
        {
            "cmd": "init",
            "scenario": req.scenario,
            "seed": req.seed,
            "density_scale": req.density_scale,
            "adaptive_mode": req.adaptive_mode,
            "ns_green": req.ns_green,
            "ew_green": req.ew_green,
            "yellow_duration": req.yellow_duration,
            "all_red_duration": req.all_red_duration,
            "running": True,
        }
    )
    telemetry.clear()
    telemetry.record(state)
    return state


@app.post("/api/simulation/pause")
async def pause_simulation() -> Dict[str, Any]:
    return bridge.send_command({"cmd": "pause"})


@app.post("/api/simulation/resume")
async def resume_simulation() -> Dict[str, Any]:
    return bridge.send_command({"cmd": "resume"})


@app.post("/api/simulation/reset")
async def reset_simulation() -> Dict[str, Any]:
    state = bridge.send_command({"cmd": "reset"})
    telemetry.clear()
    telemetry.record(state)
    return state


@app.post("/api/simulation/step")
async def step_simulation(req: SimulationStepRequest) -> Dict[str, Any]:
    state = bridge.send_command({"cmd": "step", "dt": req.dt, "steps": req.steps})
    # If adaptive mode is enabled, compute and push optimized timings from live intersection state
    if state.get("adaptive_mode", False):
        settings = db.get_settings()
        sim_t = float(state.get("sim_time", 0.0))
        prev_t = sim_t - req.dt * req.steps
        # Re-optimize every 8s of sim time
        if int(sim_t / 8.0) > int(max(0.0, prev_t) / 8.0):
            for inter in state.get("intersections", []):
                opt = compute_adaptive_timings(
                    inter,
                    sim_time=sim_t,
                    min_green=settings["min_green"],
                    max_green=settings["max_green"],
                    yellow_duration=settings["yellow_duration"],
                    all_red_duration=settings["all_red_duration"],
                    pedestrian_min_green=settings["pedestrian_min_green"],
                    include_pedestrian_constraint=settings["include_pedestrian_constraint"],
                )
                state = bridge.send_command(
                    {
                        "cmd": "set_signal_timings",
                        "intersection_id": inter["id"],
                        "ns_green": opt["ns_green"],
                        "ew_green": opt["ew_green"],
                    }
                )
                state["latest_optimization"] = opt
    telemetry.record(state)
    return state


@app.post("/api/simulation/scenario")
async def change_scenario(req: ScenarioChangeRequest) -> Dict[str, Any]:
    payload: Dict[str, Any] = {"cmd": "set_scenario", "scenario": req.scenario}
    if req.density_scale is not None:
        payload["density_scale"] = req.density_scale
    if req.seed is not None:
        payload["seed"] = req.seed
    state = bridge.send_command(payload)
    telemetry.clear()
    telemetry.record(state)
    return state


@app.post("/api/simulation/density")
async def update_density(req: DensityUpdateRequest) -> Dict[str, Any]:
    return bridge.send_command({"cmd": "set_density", "density_scale": req.density_scale})


@app.post("/api/simulation/adaptive")
async def toggle_adaptive_mode(req: AdaptiveModeRequest) -> Dict[str, Any]:
    return bridge.send_command({"cmd": "set_adaptive", "adaptive_mode": req.adaptive_mode})


@app.post("/api/simulation/spawn")
async def spawn_vehicle(req: SpawnVehicleRequest) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "cmd": "spawn_vehicle",
        "intersection_id": req.intersection_id,
        "direction": req.direction,
        "vehicle_type": req.vehicle_type,
        "turn_intent": req.turn_intent,
    }
    if req.lane_index is not None:
        payload["lane_index"] = req.lane_index
    return bridge.send_command(payload)


@app.post("/api/simulation/signal")
async def control_signal(req: ManualSignalRequest) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "cmd": "set_manual_signal",
        "intersection_id": req.intersection_id,
        "mode": req.mode,
    }
    if req.phase is not None:
        payload["phase"] = req.phase
    if req.ns_green is not None and req.ew_green is not None:
        payload["ns_green"] = req.ns_green
        payload["ew_green"] = req.ew_green
    return bridge.send_command(payload)


@app.post("/api/simulation/timings")
async def update_signal_timings(req: SignalTimingsRequest) -> Dict[str, Any]:
    return bridge.send_command(
        {
            "cmd": "set_signal_timings",
            "intersection_id": req.intersection_id,
            "ns_green": req.ns_green,
            "ew_green": req.ew_green,
        }
    )


@app.get("/api/simulation/state")
async def get_simulation_state() -> Dict[str, Any]:
    return bridge.send_command({"cmd": "get_state"})


@app.get("/api/simulation/metrics")
async def get_simulation_metrics() -> Dict[str, Any]:
    state = bridge.send_command({"cmd": "get_metrics"})
    return state.get("metrics", state)


@app.get("/api/intersections")
async def list_intersections() -> Dict[str, Any]:
    state = bridge.send_command({"cmd": "get_state"})
    return {
        "count": len(state.get("intersections", [])),
        "scenario": state.get("scenario", "normal"),
        "intersections": state.get("intersections", []),
    }


@app.get("/api/settings")
async def get_settings() -> Dict[str, Any]:
    return db.get_settings()


@app.post("/api/settings")
async def update_settings(req: SettingsUpdateRequest) -> Dict[str, Any]:
    updates = {k: v for k, v in req.model_dump().items() if v is not None}
    return db.update_settings(updates)


@app.get("/api/math/live-inputs")
async def get_live_math_inputs() -> Dict[str, Any]:
    state = bridge.send_command({"cmd": "get_state"})
    return extract_live_math_inputs(state, [])


@app.post("/api/math/vector")
async def math_vectors(req: VectorMathRequest) -> Dict[str, Any]:
    res = analyze_vectors(req.vector_a, req.vector_b, req.scalar_alpha, req.scalar_beta, req.labels)
    db.save_math_experiment("Module 1", "Vector Analysis", req.model_dump(), res)
    return res


@app.post("/api/math/vector-space")
async def math_vector_space(req: VectorSpaceRequest) -> Dict[str, Any]:
    res = analyze_vector_space(req.feature_vectors, req.feature_names, req.target_vector, req.tolerance)
    db.save_math_experiment("Module 2", "Vector Space Analysis", req.model_dump(), res)
    return res


@app.post("/api/math/matrix")
async def math_matrices(req: MatrixMathRequest) -> Dict[str, Any]:
    res = analyze_matrices(req.matrix_a, req.matrix_b, req.operation, req.tolerance)
    db.save_math_experiment("Module 3", "Matrix Analysis", req.model_dump(), res)
    return res


@app.post("/api/math/transformation")
async def math_transformation(req: TransformationRequest) -> Dict[str, Any]:
    res = analyze_transformation(req.matrix_a, req.vector_x, req.tolerance, req.description)
    db.save_math_experiment("Module 4", "Linear Transformation", req.model_dump(), res)
    return res


@app.post("/api/math/linear-systems")
async def math_linear_systems(req: LinearSystemRequest) -> Dict[str, Any]:
    res = solve_and_compare_linear_system(req.matrix_a, req.vector_b, req.max_iter, req.tolerance)
    db.save_math_experiment("Module 5", "Linear System Comparison", req.model_dump(), res)
    return res


@app.post("/api/math/eigen")
async def math_eigen(req: EigenRequest) -> Dict[str, Any]:
    res = analyze_eigen(req.matrix_a, req.tolerance, req.model_note)
    db.save_math_experiment("Module 6", "Eigenvalue Analysis", req.model_dump(), res)
    return res


@app.post("/api/math/polynomial")
async def math_polynomial(req: PolynomialLabRequest) -> Dict[str, Any]:
    if req.mode == "theory1":
        if not req.coefficients:
            raise ValueError("Polynomial coefficients are required for Theory of Equations I analysis.")
        res = analyze_polynomial_theory1(req.coefficients, req.surd_query, req.progression_query)
        db.save_math_experiment("Module 7", "Theory of Equations I", req.model_dump(), res)
        return res
    res = apply_transformation_analysis(
        coefficients=req.coefficients,
        roots_input=req.roots_input,
        transformation=req.transformation,
        param_h=req.param_h,
        param_k=req.param_k,
        auto_complete_conjugates=req.auto_complete_conjugates,
    )
    db.save_math_experiment("Module 8", f"Transformation ({req.transformation})", req.model_dump(), res)
    return res


@app.post("/api/math/reciprocal")
async def math_reciprocal(req: ReciprocalRequest) -> Dict[str, Any]:
    res = analyze_reciprocal_equation(req.coefficients, req.tolerance)
    db.save_math_experiment("Module 9", "Reciprocal Equation Analysis", req.model_dump(), res)
    return res


@app.get("/api/analytics/history")
async def get_analytics_history() -> Dict[str, Any]:
    return telemetry.build_analytics_payload()


@app.post("/api/optimization/run")
async def run_optimization_comparison(req: OptimizationRunRequest) -> Dict[str, Any]:
    """
    Execute paired comparison on an isolated C++ simulation engine instance under identical
    scenario, seed, and demand conditions:
      Scenario A: Fixed Signal Timings
      Scenario B: Adaptive Signal Timings (re-calculated from live simulation telemetry)
    """
    settings = db.get_settings()
    dt = float(settings.get("simulation_dt", 0.1))
    total_steps = int(round(req.duration_seconds / dt))
    chunk_steps = max(1, int(round(req.reoptimize_interval / dt)))

    comp_bridge = CppSimulationBridge(bridge.exe_path)
    try:
        # Scenario A — Fixed
        comp_bridge.send_command(
            {
                "cmd": "init",
                "scenario": req.scenario,
                "seed": req.seed,
                "density_scale": req.density_scale,
                "adaptive_mode": False,
                "ns_green": req.fixed_ns_green,
                "ew_green": req.fixed_ew_green,
                "yellow_duration": settings["yellow_duration"],
                "all_red_duration": settings["all_red_duration"],
                "running": True,
            }
        )
        fixed_series: List[Dict[str, Any]] = []
        done = 0
        while done < total_steps:
            batch = min(chunk_steps, total_steps - done)
            st_f = comp_bridge.send_command({"cmd": "step", "dt": dt, "steps": batch})
            done += batch
            mf = st_f["metrics"]
            fixed_series.append(
                {
                    "sim_time": st_f["sim_time"],
                    "avg_waiting_time": mf["avg_waiting_time"],
                    "max_queue_length": mf["max_queue_length"],
                    "throughput": mf["throughput"],
                }
            )
        fixed_final = st_f["metrics"]

        # Scenario B — Adaptive (identical seed & scenario)
        st_a = comp_bridge.send_command(
            {
                "cmd": "init",
                "scenario": req.scenario,
                "seed": req.seed,
                "density_scale": req.density_scale,
                "adaptive_mode": True,
                "ns_green": req.fixed_ns_green,
                "ew_green": req.fixed_ew_green,
                "yellow_duration": settings["yellow_duration"],
                "all_red_duration": settings["all_red_duration"],
                "running": True,
            }
        )
        adaptive_series: List[Dict[str, Any]] = []
        recommended_timings: List[Dict[str, Any]] = []
        done = 0
        while done < total_steps:
            batch = min(chunk_steps, total_steps - done)
            st_a = comp_bridge.send_command({"cmd": "step", "dt": dt, "steps": batch})
            done += batch
            recommended_timings = []
            for inter in st_a.get("intersections", []):
                opt = compute_adaptive_timings(
                    inter,
                    sim_time=st_a["sim_time"],
                    min_green=settings["min_green"],
                    max_green=settings["max_green"],
                    yellow_duration=settings["yellow_duration"],
                    all_red_duration=settings["all_red_duration"],
                    pedestrian_min_green=settings["pedestrian_min_green"],
                    include_pedestrian_constraint=settings["include_pedestrian_constraint"],
                )
                recommended_timings.append(opt)
                st_a = comp_bridge.send_command(
                    {
                        "cmd": "set_signal_timings",
                        "intersection_id": inter["id"],
                        "ns_green": opt["ns_green"],
                        "ew_green": opt["ew_green"],
                    }
                )
            ma = st_a["metrics"]
            adaptive_series.append(
                {
                    "sim_time": st_a["sim_time"],
                    "avg_waiting_time": ma["avg_waiting_time"],
                    "max_queue_length": ma["max_queue_length"],
                    "throughput": ma["throughput"],
                }
            )
        adaptive_final = st_a["metrics"]
    finally:
        comp_bridge.close()

    improvements = {
        "avg_waiting_time_pct": compute_improvement_percent(
            fixed_final["avg_waiting_time"], adaptive_final["avg_waiting_time"], lower_is_better=True
        ),
        "total_delay_pct": compute_improvement_percent(
            fixed_final["total_delay"], adaptive_final["total_delay"], lower_is_better=True
        ),
        "max_queue_length_pct": compute_improvement_percent(
            fixed_final["max_queue_length"], adaptive_final["max_queue_length"], lower_is_better=True
        ),
        "throughput_pct": compute_improvement_percent(
            fixed_final["throughput"], adaptive_final["throughput"], lower_is_better=False
        ),
        "total_stops_pct": compute_improvement_percent(
            fixed_final["total_stops"], adaptive_final["total_stops"], lower_is_better=True
        ),
    }

    if req.apply_to_live and recommended_timings:
        for opt in recommended_timings:
            bridge.send_command(
                {
                    "cmd": "set_signal_timings",
                    "intersection_id": opt["intersection_id"],
                    "ns_green": opt["ns_green"],
                    "ew_green": opt["ew_green"],
                }
            )
        bridge.send_command({"cmd": "set_adaptive", "adaptive_mode": True})

    run_id = db.save_optimization_run(
        scenario=req.scenario,
        seed=req.seed,
        fixed_metrics=fixed_final,
        adaptive_metrics=adaptive_final,
        improvements=improvements,
        recommended_timings={"intersections": recommended_timings},
    )
    db.save_simulation_run(
        scenario=req.scenario,
        control_mode="paired_comparison",
        seed=req.seed,
        config=req.model_dump(),
        summary={"fixed": fixed_final, "adaptive": adaptive_final, "improvements": improvements},
    )

    return {
        "run_id": run_id,
        "scenario": req.scenario,
        "seed": req.seed,
        "duration_seconds": req.duration_seconds,
        "fixed_timings": {"ns_green": req.fixed_ns_green, "ew_green": req.fixed_ew_green},
        "adaptive_final_timings": recommended_timings,
        "fixed_metrics": fixed_final,
        "adaptive_metrics": adaptive_final,
        "improvements": improvements,
        "series": {"fixed": fixed_series, "adaptive": adaptive_series},
    }


@app.get("/api/optimization/results")
async def get_optimization_results() -> Dict[str, Any]:
    return {
        "optimization_runs": db.list_optimization_runs(),
        "simulation_runs": db.list_simulation_runs(),
        "math_experiments": db.list_math_experiments(),
    }


@app.get("/api/optimization/preview")
async def preview_live_optimization() -> Dict[str, Any]:
    state = bridge.send_command({"cmd": "get_state"})
    settings = db.get_settings()
    sim_t = float(state.get("sim_time", 0.0))
    recommendations = [
        compute_adaptive_timings(
            inter,
            sim_time=sim_t,
            min_green=settings["min_green"],
            max_green=settings["max_green"],
            yellow_duration=settings["yellow_duration"],
            all_red_duration=settings["all_red_duration"],
            pedestrian_min_green=settings["pedestrian_min_green"],
            include_pedestrian_constraint=settings["include_pedestrian_constraint"],
        )
        for inter in state.get("intersections", [])
    ]
    return {
        "sim_time": sim_t,
        "scenario": state.get("scenario", "normal"),
        "adaptive_mode": state.get("adaptive_mode", False),
        "recommendations": recommendations,
    }


@app.post("/api/math/svd")
async def math_svd(req: SvdRequest) -> Dict[str, Any]:
    if req.source == "live":
        svd_data = telemetry.build_svd_matrix()
        matrix_a = svd_data["matrix"]
        if len(matrix_a) < 2:
            # Automatically sample 8 one-second steps from current C++ state if buffer is still tiny
            for _ in range(8):
                st = bridge.send_command({"cmd": "step", "dt": 0.1, "steps": 10})
                telemetry.record(st)
            svd_data = telemetry.build_svd_matrix()
            matrix_a = svd_data["matrix"]
        names = svd_data["feature_names"]
        src_label = f"live_simulation ({len(matrix_a)} snapshots)"
    else:
        if not req.matrix_a:
            raise ValueError("Custom SVD mode requires matrix_a.")
        matrix_a = req.matrix_a
        names = req.feature_names
        src_label = "custom_matrix"

    res = analyze_svd(
        matrix_a=matrix_a,
        rank_k=req.rank_k,
        feature_names=names,
        center_columns=req.center_columns,
        source_label=src_label,
    )
    db.save_math_experiment("Module 10", "SVD Analysis", {"source": src_label, "rank_k": req.rank_k}, res)
    return res
