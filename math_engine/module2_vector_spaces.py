"""Module 2: Vector Spaces, Subspaces, Basis, Rank, and Dimension."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np


def rref(matrix: List[List[float]], tol: float = 1e-9) -> Tuple[List[List[float]], List[int], List[str]]:
    """Compute Reduced Row Echelon Form manually with partial pivoting."""
    if not matrix or not matrix[0]:
        raise ValueError("Matrix must be non-empty.")
    m = len(matrix)
    n = len(matrix[0])
    A = [[float(val) for val in row] for row in matrix]
    pivots: List[int] = []
    steps: List[str] = []

    row_idx = 0
    for col in range(n):
        if row_idx >= m:
            break
        # Find row with maximum absolute value in column `col` at or below `row_idx`
        best_row = max(range(row_idx, m), key=lambda r: abs(A[r][col]))
        if abs(A[best_row][col]) <= tol:
            A[best_row][col] = 0.0
            continue

        if best_row != row_idx:
            A[row_idx], A[best_row] = A[best_row], A[row_idx]
            steps.append(f"Swap R{row_idx + 1} <-> R{best_row + 1}")

        pivot_val = A[row_idx][col]
        if abs(pivot_val - 1.0) > tol:
            A[row_idx] = [val / pivot_val for val in A[row_idx]]
            steps.append(f"Scale R{row_idx + 1} by 1/{pivot_val:.4g}")
        A[row_idx][col] = 1.0

        for r in range(m):
            if r != row_idx and abs(A[r][col]) > tol:
                factor = A[r][col]
                A[r] = [A[r][c] - factor * A[row_idx][c] for c in range(n)]
                A[r][col] = 0.0
                steps.append(f"R{r + 1} <- R{r + 1} - ({factor:.4g}) * R{row_idx + 1}")

        pivots.append(col)
        row_idx += 1

    # Clean tiny near-zero values
    for r in range(m):
        for c in range(n):
            if abs(A[r][c]) <= tol:
                A[r][c] = 0.0

    return A, pivots, steps


def analyze_vector_space(
    feature_vectors: List[List[float]],
    feature_names: Optional[List[str]] = None,
    target_vector: Optional[List[float]] = None,
    tol: float = 1e-9,
) -> Dict[str, Any]:
    """
    Analyze vectors as columns/observations in a vector space:
    - Linear independence
    - Basis for column space & row space
    - Dimension (numerical rank with documented tolerance)
    - Span membership test if target_vector is provided
    - Subspace axiom verification on the row-nullspace {x : M x = 0}
    """
    if not feature_vectors or not feature_vectors[0]:
        raise ValueError("Feature matrix must be non-empty.")
    num_rows = len(feature_vectors)
    num_cols = len(feature_vectors[0])
    for row in feature_vectors:
        if len(row) != num_cols:
            raise ValueError("All rows in feature_vectors must have equal length.")

    M = [[float(v) for v in row] for row in feature_vectors]
    names = feature_names if feature_names and len(feature_names) == num_cols else [f"f{i+1}" for i in range(num_cols)]

    rref_M, pivot_cols, rref_steps = rref(M, tol=tol)
    rank = len(pivot_cols)

    # Basis for column space = pivot columns from original matrix M
    col_basis = [[M[r][c] for r in range(num_rows)] for c in pivot_cols]
    # Basis for row space = non-zero rows of RREF
    row_basis = [row[:] for row in rref_M[:rank]]

    # Linear independence of columns (features) and rows (observations)
    cols_independent = (rank == num_cols)
    rows_independent = (rank == num_rows)

    redundant_features = [names[c] for c in range(num_cols) if c not in pivot_cols]

    # Span membership check: is target_vector in Col(M) (dimension num_rows)?
    span_analysis: Dict[str, Any]
    if target_vector is not None:
        if len(target_vector) != num_rows:
            raise ValueError(
                f"Target vector length ({len(target_vector)}) must match observation row count ({num_rows})."
            )
        aug = [M[r][:] + [float(target_vector[r])] for r in range(num_rows)]
        aug_rref, aug_pivots, _ = rref(aug, tol=tol)
        in_span = (num_cols not in aug_pivots)
        coeffs: Optional[List[float]] = None
        if in_span:
            coeffs = [0.0] * num_cols
            for r_i, p_col in enumerate(aug_pivots):
                if p_col < num_cols:
                    coeffs[p_col] = aug_rref[r_i][num_cols]
        span_analysis = {
            "target_vector": [float(x) for x in target_vector],
            "in_column_span": in_span,
            "linear_combination_coefficients": coeffs,
        }
    else:
        span_analysis = {
            "target_vector": None,
            "in_column_span": None,
            "linear_combination_coefficients": None,
        }

    # Subspace verification: nullspace W = {x in R^n : M x = 0}
    free_cols = [c for c in range(num_cols) if c not in pivot_cols]
    null_basis: List[List[float]] = []
    for fc in free_cols:
        vec = [0.0] * num_cols
        vec[fc] = 1.0
        for r_i, p_col in enumerate(pivot_cols):
            vec[p_col] = -rref_M[r_i][fc]
        null_basis.append(vec)

    def _matvec(A: List[List[float]], x: List[float]) -> List[float]:
        return [sum(row[j] * x[j] for j in range(len(x))) for row in A]

    if null_basis:
        u_sub = null_basis[0]
        v_sub = null_basis[-1]
        sum_sub = [a + b for a, b in zip(u_sub, v_sub)]
        scaled_sub = [2.5 * a for a in u_sub]
        zero_res = max(abs(val) for val in _matvec(M, [0.0] * num_cols))
        add_res = max(abs(val) for val in _matvec(M, sum_sub))
        scale_res = max(abs(val) for val in _matvec(M, scaled_sub))
    else:
        zero_res = 0.0
        add_res = 0.0
        scale_res = 0.0

    subspace_verification = {
        "subspace_definition": "W = {x in R^n : M x = 0} (homogeneous feature-dependency subspace)",
        "contains_zero": zero_res <= tol,
        "closed_under_addition": add_res <= tol,
        "closed_under_scalar_multiplication": scale_res <= tol,
        "subspace_dimension": len(null_basis),
        "verified": max(zero_res, add_res, scale_res) <= tol,
    }

    np_rank = int(np.linalg.matrix_rank(np.array(M, dtype=float), tol=tol))
    explanation = (
        f"Computed rank = {rank} out of {num_cols} features (tolerance = {tol:.0e}). "
        + (
            "All feature columns are linearly independent."
            if cols_independent
            else f"Detected {len(redundant_features)} linearly dependent/redundant feature(s): {', '.join(redundant_features)}."
        )
    )

    return {
        "module": "Module 2 — Vector Spaces, Basis and Dimension",
        "tolerance": tol,
        "feature_names": names,
        "matrix": M,
        "rref": rref_M,
        "rref_steps": rref_steps[:25],
        "rank": rank,
        "dimension_of_column_space": rank,
        "dimension_of_row_space": rank,
        "columns_linearly_independent": cols_independent,
        "rows_linearly_independent": rows_independent,
        "pivot_columns": pivot_cols,
        "column_space_basis": col_basis,
        "row_space_basis": row_basis,
        "redundant_features": redundant_features,
        "span_analysis": span_analysis,
        "subspace_verification": subspace_verification,
        "numpy_verification": {
            "numpy_rank": np_rank,
            "matches_manual_rank": np_rank == rank,
        },
        "explanation": explanation,
    }
