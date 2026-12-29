"""Module 1: Foundations of Linear Algebra (Scalars, Fields, Vectors, Operations)."""

from __future__ import annotations

import math
from typing import Any, Dict, List

import numpy as np


def vector_add(u: List[float], v: List[float]) -> List[float]:
    if len(u) != len(v):
        raise ValueError(f"Vector dimensions must match ({len(u)} vs {len(v)}).")
    return [float(a) + float(b) for a, b in zip(u, v)]


def scalar_multiply(alpha: float, u: List[float]) -> List[float]:
    a = float(alpha)
    return [a * float(x) for x in u]


def dot_product(u: List[float], v: List[float]) -> float:
    if len(u) != len(v):
        raise ValueError(f"Vector dimensions must match ({len(u)} vs {len(v)}).")
    return sum(float(a) * float(b) for a, b in zip(u, v))


def vector_magnitude(u: List[float]) -> float:
    return math.sqrt(sum(float(x) * float(x) for x in u))


def normalize_vector(u: List[float], tol: float = 1e-12) -> List[float]:
    mag = vector_magnitude(u)
    if mag <= tol:
        raise ValueError("Cannot normalize the zero vector (magnitude <= tolerance).")
    return [float(x) / mag for x in u]


def verify_field_axioms(alpha: float, beta: float, u: List[float], v: List[float], w: List[float]) -> Dict[str, Any]:
    """Verify real-field (R) scalar and vector space axioms on the supplied vectors."""
    lhs_assoc = vector_add(vector_add(u, v), w)
    rhs_assoc = vector_add(u, vector_add(v, w))
    assoc_err = vector_magnitude([a - b for a, b in zip(lhs_assoc, rhs_assoc)])

    lhs_dist_vec = scalar_multiply(alpha, vector_add(u, v))
    rhs_dist_vec = vector_add(scalar_multiply(alpha, u), scalar_multiply(alpha, v))
    dist_vec_err = vector_magnitude([a - b for a, b in zip(lhs_dist_vec, rhs_dist_vec)])

    lhs_dist_scalar = scalar_multiply(alpha + beta, u)
    rhs_dist_scalar = vector_add(scalar_multiply(alpha, u), scalar_multiply(beta, u))
    dist_scalar_err = vector_magnitude([a - b for a, b in zip(lhs_dist_scalar, rhs_dist_scalar)])

    scalar_assoc_err = vector_magnitude(
        [a - b for a, b in zip(scalar_multiply(alpha * beta, u), scalar_multiply(alpha, scalar_multiply(beta, u)))]
    )

    return {
        "field": "R (Real Numbers)",
        "associativity_of_addition_error": assoc_err,
        "distributivity_over_vector_sum_error": dist_vec_err,
        "distributivity_over_scalar_sum_error": dist_scalar_err,
        "scalar_multiplication_associativity_error": scalar_assoc_err,
        "axioms_verified": max(assoc_err, dist_vec_err, dist_scalar_err, scalar_assoc_err) < 1e-9,
    }


def analyze_vectors(
    vector_a: List[float],
    vector_b: List[float],
    scalar_alpha: float = 2.0,
    scalar_beta: float = 0.5,
    labels: List[str] | None = None,
) -> Dict[str, Any]:
    """Perform full Module 1 vector operations with NumPy verification."""
    if not vector_a or not vector_b:
        raise ValueError("Input vectors cannot be empty.")
    if len(vector_a) != len(vector_b):
        raise ValueError("Input vectors must have the same dimension.")

    u = [float(x) for x in vector_a]
    v = [float(x) for x in vector_b]
    alpha = float(scalar_alpha)
    beta = float(scalar_beta)
    axis_labels = labels if labels and len(labels) == len(u) else [f"x{i+1}" for i in range(len(u))]

    v_sum = vector_add(u, v)
    v_scaled = scalar_multiply(alpha, u)
    v_lin_comb = vector_add(scalar_multiply(alpha, u), scalar_multiply(beta, v))
    dot_uv = dot_product(u, v)
    mag_u = vector_magnitude(u)
    mag_v = vector_magnitude(v)

    unit_u = normalize_vector(u) if mag_u > 1e-12 else None
    unit_v = normalize_vector(v) if mag_v > 1e-12 else None

    if mag_u > 1e-12 and mag_v > 1e-12:
        cos_theta = max(-1.0, min(1.0, dot_uv / (mag_u * mag_v)))
        angle_deg = math.degrees(math.acos(cos_theta))
    else:
        cos_theta = 0.0
        angle_deg = 0.0

    # Independent NumPy verification
    np_u = np.array(u, dtype=float)
    np_v = np.array(v, dtype=float)
    np_sum = np_u + np_v
    np_scaled = alpha * np_u
    np_dot = float(np.dot(np_u, np_v))
    np_mag_u = float(np.linalg.norm(np_u))

    max_diff = max(
        float(np.max(np.abs(np.array(v_sum) - np_sum))),
        float(np.max(np.abs(np.array(v_scaled) - np_scaled))),
        abs(dot_uv - np_dot),
        abs(mag_u - np_mag_u),
    )

    zero_vec = [0.0] * len(u)
    axioms = verify_field_axioms(alpha, beta, u, v, zero_vec)

    return {
        "module": "Module 1 — Foundations of Linear Algebra",
        "labels": axis_labels,
        "inputs": {"u": u, "v": v, "alpha": alpha, "beta": beta},
        "results": {
            "addition_u_plus_v": v_sum,
            "scalar_mult_alpha_u": v_scaled,
            "linear_combination_alpha_u_plus_beta_v": v_lin_comb,
            "dot_product": dot_uv,
            "magnitude_u": mag_u,
            "magnitude_v": mag_v,
            "normalized_u": unit_u,
            "normalized_v": unit_v,
            "cosine_similarity": cos_theta,
            "angle_degrees": angle_deg,
        },
        "field_axioms": axioms,
        "numpy_verification": {
            "sum": np_sum.tolist(),
            "scaled_u": np_scaled.tolist(),
            "dot_product": np_dot,
            "magnitude_u": np_mag_u,
            "max_absolute_difference": max_diff,
            "verified": max_diff < 1e-9,
        },
    }
