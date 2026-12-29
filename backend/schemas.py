from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    python_version: str
    cpp_engine: Dict[str, Any]
    database: Dict[str, Any]


class SimulationStartRequest(BaseModel):
    scenario: Literal[
        "normal", "peak_hour", "uneven", "emergency", "traffic_surge", "multi_intersection"
    ] = "normal"
    seed: int = Field(default=42, ge=1, le=2_000_000_000)
    density_scale: float = Field(default=1.0, ge=0.1, le=4.0)
    adaptive_mode: bool = False
    ns_green: float = Field(default=24.0, ge=5.0, le=90.0)
    ew_green: float = Field(default=24.0, ge=5.0, le=90.0)
    yellow_duration: float = Field(default=3.0, ge=1.0, le=10.0)
    all_red_duration: float = Field(default=2.0, ge=0.5, le=10.0)


class SimulationStepRequest(BaseModel):
    dt: float = Field(default=0.1, gt=0.0, le=1.0)
    steps: int = Field(default=1, ge=1, le=500)


class ScenarioChangeRequest(BaseModel):
    scenario: Literal[
        "normal", "peak_hour", "uneven", "emergency", "traffic_surge", "multi_intersection"
    ]
    density_scale: Optional[float] = Field(default=None, ge=0.1, le=4.0)
    seed: Optional[int] = Field(default=None, ge=1, le=2_000_000_000)


class SpawnVehicleRequest(BaseModel):
    direction: Literal["N", "S", "E", "W"] = "N"
    vehicle_type: Literal["car", "bus", "truck", "motorcycle", "emergency"] = "car"
    turn_intent: Literal["straight", "left", "right"] = "straight"
    lane_index: Optional[int] = Field(default=None, ge=0, le=2)
    intersection_id: str = "INT-0"


class ManualSignalRequest(BaseModel):
    intersection_id: str = "INT-0"
    mode: Literal["auto", "manual"] = "manual"
    phase: Optional[Literal["NS_GREEN", "EW_GREEN"]] = None
    ns_green: Optional[float] = Field(default=None, ge=5.0, le=90.0)
    ew_green: Optional[float] = Field(default=None, ge=5.0, le=90.0)


class DensityUpdateRequest(BaseModel):
    density_scale: float = Field(ge=0.1, le=4.0)


class AdaptiveModeRequest(BaseModel):
    adaptive_mode: bool


class VectorMathRequest(BaseModel):
    vector_a: List[float] = Field(min_length=1, max_length=20)
    vector_b: List[float] = Field(min_length=1, max_length=20)
    scalar_alpha: float = 2.0
    scalar_beta: float = 0.5
    labels: Optional[List[str]] = None


class VectorSpaceRequest(BaseModel):
    feature_vectors: List[List[float]] = Field(min_length=1, max_length=30)
    feature_names: Optional[List[str]] = None
    target_vector: Optional[List[float]] = None
    tolerance: float = Field(default=1e-9, gt=0.0, le=1e-2)


class MatrixMathRequest(BaseModel):
    matrix_a: List[List[float]] = Field(min_length=1, max_length=10)
    matrix_b: Optional[List[List[float]]] = None
    operation: str = "full"
    tolerance: float = Field(default=1e-9, gt=0.0, le=1e-2)


class TransformationRequest(BaseModel):
    matrix_a: List[List[float]] = Field(min_length=1, max_length=10)
    vector_x: List[float] = Field(min_length=1, max_length=10)
    tolerance: float = Field(default=1e-9, gt=0.0, le=1e-2)
    description: str = ""


class LinearSystemRequest(BaseModel):
    matrix_a: List[List[float]] = Field(min_length=1, max_length=12)
    vector_b: List[float] = Field(min_length=1, max_length=12)
    max_iter: int = Field(default=500, ge=10, le=5000)
    tolerance: float = Field(default=1e-8, gt=0.0, le=1e-2)


class EigenRequest(BaseModel):
    matrix_a: List[List[float]] = Field(min_length=1, max_length=8)
    tolerance: float = Field(default=1e-7, gt=0.0, le=1e-2)
    model_note: str = ""


class PolynomialLabRequest(BaseModel):
    mode: Literal["theory1", "theory2"] = "theory1"
    coefficients: Optional[List[float]] = None
    roots_input: Optional[List[Dict[str, float]]] = None
    surd_query: Optional[Dict[str, Any]] = None
    progression_query: Optional[Dict[str, Any]] = None
    transformation: Literal["negate", "reciprocal", "shift", "scale", "affine"] = "shift"
    param_h: float = 2.0
    param_k: float = 2.0
    auto_complete_conjugates: bool = True


class ReciprocalRequest(BaseModel):
    coefficients: List[float] = Field(min_length=2, max_length=11)
    tolerance: float = Field(default=1e-7, gt=0.0, le=1e-2)


class SvdRequest(BaseModel):
    source: Literal["live", "custom"] = "live"
    matrix_a: Optional[List[List[float]]] = None
    rank_k: Optional[int] = Field(default=None, ge=1, le=20)
    feature_names: Optional[List[str]] = None
    center_columns: bool = False


class OptimizationRunRequest(BaseModel):
    scenario: Literal[
        "normal", "peak_hour", "uneven", "emergency", "traffic_surge", "multi_intersection"
    ] = "uneven"
    seed: int = Field(default=42, ge=1, le=2_000_000_000)
    density_scale: float = Field(default=1.0, ge=0.2, le=3.5)
    duration_seconds: float = Field(default=90.0, ge=20.0, le=300.0)
    fixed_ns_green: float = Field(default=24.0, ge=8.0, le=60.0)
    fixed_ew_green: float = Field(default=24.0, ge=8.0, le=60.0)
    reoptimize_interval: float = Field(default=10.0, ge=4.0, le=30.0)
    apply_to_live: bool = False


class SignalTimingsRequest(BaseModel):
    intersection_id: str = "INT-0"
    ns_green: float = Field(ge=5.0, le=90.0)
    ew_green: float = Field(ge=5.0, le=90.0)


class SettingsUpdateRequest(BaseModel):
    theme: Optional[Literal["dark", "light"]] = None
    default_cycle_duration: Optional[float] = Field(default=None, ge=20.0, le=180.0)
    min_green: Optional[float] = Field(default=None, ge=5.0, le=40.0)
    max_green: Optional[float] = Field(default=None, ge=15.0, le=120.0)
    yellow_duration: Optional[float] = Field(default=None, ge=1.0, le=10.0)
    all_red_duration: Optional[float] = Field(default=None, ge=0.5, le=10.0)
    pedestrian_min_green: Optional[float] = Field(default=None, ge=5.0, le=30.0)
    include_pedestrian_constraint: Optional[bool] = None
    simulation_dt: Optional[float] = Field(default=None, ge=0.02, le=0.5)
    numerical_tolerance: Optional[float] = Field(default=None, gt=0.0, le=1e-3)
