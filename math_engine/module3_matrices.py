"""Module 3: Matrices, Determinants (Cofactor & Row-Ops), and Inverses (Adjoint & Gauss-Jordan)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np


def _validate_rect(M: List[List[float]], name: str = "Matrix") -> Tuple[int, int, List[List[float]]]:
    if not M or not M[0]:
        raise ValueError(f"{name} must be non-empty.")
    rows = len(M)
    cols = len(M[0])
    out: List[List[float]] = []
    for r in M:
        if len(r) != cols:
            raise ValueError(f"{name} rows must all have the same length.")
        out.append([float(x) for x in r])
    return rows, cols, out


def matrix_add(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    r1, c1, mA = _validate_rect(A, "A")
    r2, c2, mB = _validate_rect(B, "B")
    if r1 != r2 or c1 != c2:
        raise ValueError(f"Matrix addition requires matching shapes ({r1}x{c1} vs {r2}x{c2}).")
    return [[mA[i][j] + mB[i][j] for j in range(c1)] for i in range(r1)]


def matrix_multiply(A: List[List[float]], B: List[List[float]]) -> List[List[float]]:
    r1, c1, mA = _validate_rect(A, "A")
    r2, c2, mB = _validate_rect(B, "B")
    if c1 != r2:
        raise ValueError(f"Matrix multiplication requires cols(A)==rows(B) ({c1} vs {r2}).")
    return [
        [sum(mA[i][k] * mB[k][j] for k in range(c1)) for j in range(c2)]
        for i in range(r1)
    ]


def matrix_transpose(A: List[List[float]]) -> List[List[float]]:
    r, c, mA = _validate_rect(A, "A")
    return [[mA[i][j] for i in range(r)] for j in range(c)]


def _minor(M: List[List[float]], skip_row: int, skip_col: int) -> List[List[float]]:
    return [
        [M[i][j] for j in range(len(M)) if j != skip_col]
        for i in range(len(M))
        if i != skip_row
    ]


def determinant_cofactor(A: List[List[float]]) -> float:
    r, c, M = _validate_rect(A, "A")
    if r != c:
        raise ValueError("Determinant requires a square matrix.")
    if r > 6:
        raise ValueError("Cofactor expansion is capped at 6x6; use row-operation determinant for larger matrices.")
    if r == 1:
        return M[0][0]
    if r == 2:
        return M[0][0] * M[1][1] - M[0][1] * M[1][0]
    det = 0.0
    for j in range(r):
        sign = 1.0 if (j % 2 == 0) else -1.0
        det += sign * M[0][j] * determinant_cofactor(_minor(M, 0, j))
    return det


def determinant_row_ops(A: List[List[float]], tol: float = 1e-12) -> Tuple[float, List[str]]:
    r, c, M = _validate_rect(A, "A")
    if r != c:
        raise ValueError("Determinant requires a square matrix.")
    n = r
    U = [row[:] for row in M]
    swaps = 0
    steps: List[str] = []

    for col in range(n):
        best = max(range(col, n), key=lambda k: abs(U[k][col]))
        if abs(U[best][col]) <= tol:
            steps.append(f"Zero pivot at column {col + 1} -> determinant = 0")
            return 0.0, steps
        if best != col:
            U[col], U[best] = U[best], U[col]
            swaps += 1
            steps.append(f"Swap R{col + 1} <-> R{best + 1} (sign flip)")
        pivot = U[col][col]
        for row in range(col + 1, n):
            if abs(U[row][col]) > tol:
                factor = U[row][col] / pivot
                for j in range(col, n):
                    U[row][j] -= factor * U[col][j]
                U[row][col] = 0.0
                steps.append(f"R{row + 1} <- R{row + 1} - ({factor:.4g}) * R{col + 1}")

    det = -1.0 if (swaps % 2 == 1) else 1.0
    for i in range(n):
        det *= U[i][i]
    steps.append(f"det = (-1)^{swaps} * prod(diag(U)) = {det:.6g}")
    return det, steps


def inverse_adjoint(A: List[List[float]], tol: float = 1e-9) -> Dict[str, Any]:
    r, c, M = _validate_rect(A, "A")
    if r != c:
        raise ValueError("Inverse requires a square matrix.")
    n = r
    if n > 6:
        return {"invertible": False, "reason": "Adjoint method supported up to 6x6; use Gauss-Jordan."}
    det = determinant_cofactor(M)
    if abs(det) <= tol:
        return {
            "invertible": False,
            "determinant": det,
            "reason": f"Matrix is singular (|det| = {abs(det):.3e} <= {tol:.0e}); adjoint inverse does not exist.",
        }
    if n == 1:
        adj = [[1.0]]
    else:
        cof = [[0.0] * n for _ in range(n)]
        for i in range(n):
            for j in range(n):
                sign = 1.0 if ((i + j) % 2 == 0) else -1.0
                cof[i][j] = sign * determinant_cofactor(_minor(M, i, j))
        adj = matrix_transpose(cof)
    inv = [[adj[i][j] / det for j in range(n)] for i in range(n)]
    return {"invertible": True, "determinant": det, "adjoint": adj, "inverse": inv}


def inverse_gauss_jordan(A: List[List[float]], tol: float = 1e-9) -> Dict[str, Any]:
    r, c, M = _validate_rect(A, "A")
    if r != c:
        raise ValueError("Inverse requires a square matrix.")
    n = r
    aug = [M[i][:] + [1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    steps: List[str] = []

    for col in range(n):
        best = max(range(col, n), key=lambda k: abs(aug[k][col]))
        if abs(aug[best][col]) <= tol:
            steps.append(f"Zero/near-zero pivot at col {col + 1} (|{aug[best][col]:.3e}| <= {tol:.0e}) -> singular.")
            return {
                "invertible": False,
                "reason": "Matrix is singular or numerically rank-deficient; Gauss-Jordan inverse does not exist.",
                "steps": steps,
            }
        if best != col:
            aug[col], aug[best] = aug[best], aug[col]
            steps.append(f"Swap R{col + 1} <-> R{best + 1}")
        piv = aug[col][col]
        aug[col] = [x / piv for x in aug[col]]
        steps.append(f"Normalize R{col + 1} by {piv:.4g}")
        for row in range(n):
            if row != col and abs(aug[row][col]) > tol:
                fac = aug[row][col]
                aug[row] = [aug[row][j] - fac * aug[col][j] for j in range(2 * n)]
                aug[row][col] = 0.0
                steps.append(f"R{row + 1} <- R{row + 1} - ({fac:.4g}) * R{col + 1}")

    inv = [row[n:] for row in aug]
    return {"invertible": True, "inverse": inv, "steps": steps[:30]}


def analyze_matrices(
    matrix_a: List[List[float]],
    matrix_b: Optional[List[List[float]]] = None,
    operation: str = "full",
    tol: float = 1e-9,
) -> Dict[str, Any]:
    rA, cA, A = _validate_rect(matrix_a, "A")
    out: Dict[str, Any] = {
        "module": "Module 3 — Matrices, Determinants and Inverses",
        "operation": operation,
        "shape_a": [rA, cA],
        "matrix_a": A,
        "transpose_a": matrix_transpose(A),
    }

    if matrix_b is not None:
        rB, cB, B = _validate_rect(matrix_b, "B")
        out["shape_b"] = [rB, cB]
        out["matrix_b"] = B
        if rA == rB and cA == cB:
            out["addition_a_plus_b"] = matrix_add(A, B)
        else:
            out["addition_error"] = f"Cannot add {rA}x{cA} and {rB}x{cB}."
        if cA == rB:
            out["multiplication_a_times_b"] = matrix_multiply(A, B)
        else:
            out["multiplication_error"] = f"Cannot multiply {rA}x{cA} by {rB}x{cB}."

    if rA == cA:
        det_row, det_steps = determinant_row_ops(A, tol=tol)
        det_cof = determinant_cofactor(A) if rA <= 6 else None
        gj_res = inverse_gauss_jordan(A, tol=tol)
        adj_res = inverse_adjoint(A, tol=tol) if rA <= 6 else None

        np_A = np.array(A, dtype=float)
        np_det = float(np.linalg.det(np_A))
        np_cond = float(np.linalg.cond(np_A)) if abs(np_det) > tol else float("inf")
        np_inv = np.linalg.inv(np_A).tolist() if gj_res.get("invertible") and abs(np_det) > tol else None

        inv_diff = None
        if np_inv is not None and gj_res.get("invertible"):
            inv_diff = float(np.max(np.abs(np.array(gj_res["inverse"]) - np.array(np_inv))))

        out.update(
            {
                "is_square": True,
                "determinant_row_ops": det_row,
                "determinant_row_steps": det_steps,
                "determinant_cofactor": det_cof,
                "is_singular": not gj_res.get("invertible", False),
                "inverse_gauss_jordan": gj_res,
                "inverse_adjoint": adj_res,
                "numpy_verification": {
                    "determinant": np_det,
                    "determinant_diff": abs(det_row - np_det),
                    "condition_number": None if np.isinf(np_cond) else np_cond,
                    "inverse": np_inv,
                    "max_inverse_diff": inv_diff,
                },
            }
        )
    else:
        out["is_square"] = False

    return out
