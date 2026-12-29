"""Module 4: Linear Transformations, Null Space, Range, and Rank-Nullity Theorem."""

from __future__ import annotations

from typing import Any, Dict, List

import numpy as np
from scipy.linalg import null_space as scipy_null_space

from math_engine.module2_vector_spaces import rref


def matvec(A: List[List[float]], x: List[float]) -> List[float]:
    if not A or not A[0]:
        raise ValueError("Transformation matrix must be non-empty.")
    if len(A[0]) != len(x):
        raise ValueError(f"Dimension mismatch: matrix has {len(A[0])} columns, vector has {len(x)} entries.")
    return [sum(float(A[i][j]) * float(x[j]) for j in range(len(x))) for i in range(len(A))]


def compute_null_space_basis(A: List[List[float]], tol: float = 1e-9) -> List[List[float]]:
    rref_A, pivot_cols, _ = rref(A, tol=tol)
    n = len(A[0])
    free_cols = [c for c in range(n) if c not in pivot_cols]
    basis: List[List[float]] = []
    for fc in free_cols:
        vec = [0.0] * n
        vec[fc] = 1.0
        for r_i, p_col in enumerate(pivot_cols):
            vec[p_col] = -rref_A[r_i][fc]
            if abs(vec[p_col]) <= tol:
                vec[p_col] = 0.0
        basis.append(vec)
    return basis


def analyze_transformation(
    matrix_a: List[List[float]],
    vector_x: List[float],
    tol: float = 1e-9,
    description: str = "",
) -> Dict[str, Any]:
    """Analyze linear transformation T(x) = A x, range, null space, and Rank-Nullity Theorem."""
    if not matrix_a or not matrix_a[0]:
        raise ValueError("Matrix A must be non-empty.")
    m = len(matrix_a)
    n = len(matrix_a[0])
    for row in matrix_a:
        if len(row) != n:
            raise ValueError("All rows of matrix A must have equal length.")
    if len(vector_x) != n:
        raise ValueError(f"Input vector x must have length {n}, got {len(vector_x)}.")

    A = [[float(v) for v in row] for row in matrix_a]
    x = [float(v) for v in vector_x]

    y = matvec(A, x)
    rref_A, pivot_cols, steps = rref(A, tol=tol)
    rank = len(pivot_cols)
    null_basis = compute_null_space_basis(A, tol=tol)
    nullity = len(null_basis)

    # Range (column space) basis from original A columns corresponding to pivots
    range_basis = [[A[r][c] for r in range(m)] for c in pivot_cols]

    # Verify A * v = 0 for every basis vector in kernel
    kernel_residuals = [
        float(np.linalg.norm(np.array(matvec(A, v), dtype=float)))
        for v in null_basis
    ]
    max_kernel_res = max(kernel_residuals) if kernel_residuals else 0.0

    # Independent SciPy/NumPy verification
    np_A = np.array(A, dtype=float)
    np_y = (np_A @ np.array(x, dtype=float)).tolist()
    np_rank = int(np.linalg.matrix_rank(np_A, tol=tol))
    sp_null = scipy_null_space(np_A, rcond=tol)
    sp_nullity = int(sp_null.shape[1])

    theorem_holds = (rank + nullity == n)

    if not description:
        description = (
            "Input x represents current directional vehicle counts [N, S, E, W] (veh). "
            "Matrix A maps directional inflows to predicted exit/downstream proportions per cycle, "
            "and output y = A x represents the resulting predicted directional distribution."
        )

    return {
        "module": "Module 4 — Linear Transformations and Rank-Nullity",
        "tolerance": tol,
        "model_documentation": description,
        "dimensions": {"rows_m": m, "cols_n": n},
        "matrix_a": A,
        "input_x": x,
        "output_y": y,
        "rref_a": rref_A,
        "rref_steps": steps[:20],
        "rank": rank,
        "nullity": nullity,
        "rank_plus_nullity": rank + nullity,
        "rank_nullity_verified": theorem_holds,
        "range_basis": range_basis,
        "null_space_basis": null_basis,
        "max_kernel_residual": max_kernel_res,
        "reference_verification": {
            "numpy_y": np_y,
            "numpy_rank": np_rank,
            "scipy_nullity": sp_nullity,
            "matches_reference": (np_rank == rank and sp_nullity == nullity),
        },
    }
