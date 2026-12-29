"""Module 5: Systems of Linear Equations & Numerical Methods (Direct + Iterative)."""

from __future__ import annotations

import math
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from math_engine.module2_vector_spaces import rref
from math_engine.module4_transformations import compute_null_space_basis


def _validate_square_system(A: List[List[float]], b: List[float]) -> Tuple[int, List[List[float]], List[float]]:
    if not A or not A[0]:
        raise ValueError("Coefficient matrix A must be non-empty.")
    n = len(A)
    for row in A:
        if len(row) != n:
            raise ValueError("Direct/iterative solvers require a square coefficient matrix A.")
    if len(b) != n:
        raise ValueError(f"Right-hand side vector b must have length {n}, got {len(b)}.")
    return n, [[float(v) for v in row] for row in A], [float(v) for v in b]


def _residual_norm(A: List[List[float]], x: List[float], b: List[float]) -> float:
    res = [
        sum(A[i][j] * x[j] for j in range(len(x))) - b[i]
        for i in range(len(A))
    ]
    return math.sqrt(sum(r * r for r in res))


def gaussian_elimination_pivoting(A: List[List[float]], b: List[float], tol: float = 1e-9) -> Dict[str, Any]:
    t0 = time.perf_counter()
    n, M, rhs = _validate_square_system(A, b)
    U = [M[i][:] + [rhs[i]] for i in range(n)]
    steps: List[str] = []

    for col in range(n):
        best = max(range(col, n), key=lambda r: abs(U[r][col]))
        if abs(U[best][col]) <= tol:
            return {
                "method": "Gaussian Elimination (Partial Pivoting)",
                "converged": False,
                "status": "Singular or rank-deficient matrix (zero pivot encountered).",
                "execution_time_ms": (time.perf_counter() - t0) * 1000.0,
            }
        if best != col:
            U[col], U[best] = U[best], U[col]
            steps.append(f"Swap R{col+1} <-> R{best+1}")
        piv = U[col][col]
        for row in range(col + 1, n):
            if abs(U[row][col]) > tol:
                fac = U[row][col] / piv
                for j in range(col, n + 1):
                    U[row][j] -= fac * U[col][j]
                U[row][col] = 0.0
                steps.append(f"R{row+1} <- R{row+1} - ({fac:.4g}) * R{col+1}")

    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = U[i][n] - sum(U[i][j] * x[j] for j in range(i + 1, n))
        x[i] = s / U[i][i]

    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "Gaussian Elimination (Partial Pivoting)",
        "converged": True,
        "status": "Solved directly",
        "solution": x,
        "iterations": 1,
        "residual_norm": _residual_norm(M, x, rhs),
        "execution_time_ms": elapsed,
        "steps": steps[:20],
    }


def gauss_jordan_solve(A: List[List[float]], b: List[float], tol: float = 1e-9) -> Dict[str, Any]:
    t0 = time.perf_counter()
    n, M, rhs = _validate_square_system(A, b)
    aug = [M[i][:] + [rhs[i]] for i in range(n)]
    rref_aug, pivots, steps = rref(aug, tol=tol)
    if len(pivots) < n or n in pivots:
        return {
            "method": "Gauss-Jordan Elimination",
            "converged": False,
            "status": "Singular or inconsistent system.",
            "execution_time_ms": (time.perf_counter() - t0) * 1000.0,
        }
    x = [rref_aug[i][n] for i in range(n)]
    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "Gauss-Jordan Elimination",
        "converged": True,
        "status": "Solved directly",
        "solution": x,
        "iterations": 1,
        "residual_norm": _residual_norm(M, x, rhs),
        "execution_time_ms": elapsed,
        "steps": steps[:20],
    }


def lu_decomposition_solve(A: List[List[float]], b: List[float], tol: float = 1e-9) -> Dict[str, Any]:
    """Doolittle LU decomposition with partial pivoting: P A = L U."""
    t0 = time.perf_counter()
    n, M, rhs = _validate_square_system(A, b)
    U = [row[:] for row in M]
    L = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    P = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]

    for k in range(n):
        best = max(range(k, n), key=lambda r: abs(U[r][k]))
        if abs(U[best][k]) <= tol:
            return {
                "method": "LU Decomposition (Doolittle PA=LU)",
                "converged": False,
                "status": "Singular matrix (zero pivot during factorization).",
                "execution_time_ms": (time.perf_counter() - t0) * 1000.0,
            }
        if best != k:
            U[k], U[best] = U[best], U[k]
            P[k], P[best] = P[best], P[k]
            for j in range(k):
                L[k][j], L[best][j] = L[best][j], L[k][j]
        for i in range(k + 1, n):
            factor = U[i][k] / U[k][k]
            L[i][k] = factor
            for j in range(k, n):
                U[i][j] -= factor * U[k][j]
            U[i][k] = 0.0

    # Pb
    pb = [sum(P[i][j] * rhs[j] for j in range(n)) for i in range(n)]
    # Forward substitution L y = Pb
    y = [0.0] * n
    for i in range(n):
        y[i] = pb[i] - sum(L[i][j] * y[j] for j in range(i))
    # Backward substitution U x = y
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (y[i] - sum(U[i][j] * x[j] for j in range(i + 1, n))) / U[i][i]

    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "LU Decomposition (Doolittle PA=LU)",
        "converged": True,
        "status": "Factorized and solved",
        "solution": x,
        "L": L,
        "U": U,
        "P": P,
        "iterations": 1,
        "residual_norm": _residual_norm(M, x, rhs),
        "execution_time_ms": elapsed,
    }


def _is_strictly_diagonally_dominant(M: List[List[float]]) -> bool:
    n = len(M)
    for i in range(n):
        diag = abs(M[i][i])
        off = sum(abs(M[i][j]) for j in range(n) if j != i)
        if diag <= off:
            return False
    return True


def jacobi_iteration(
    A: List[List[float]],
    b: List[float],
    max_iter: int = 500,
    tol: float = 1e-8,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    n, M, rhs = _validate_square_system(A, b)
    for i in range(n):
        if abs(M[i][i]) <= 1e-12:
            return {
                "method": "Jacobi Iteration",
                "converged": False,
                "status": f"Unsuitable matrix: zero diagonal entry at row {i + 1}.",
                "diagonally_dominant": False,
                "iterations": 0,
                "residual_history": [],
                "execution_time_ms": (time.perf_counter() - t0) * 1000.0,
            }

    dd = _is_strictly_diagonally_dominant(M)
    # Check spectral radius of Jacobi iteration matrix T_J = -D^{-1}(L+U)
    np_M = np.array(M, dtype=float)
    D_inv = np.diag(1.0 / np.diag(np_M))
    T_j = np.eye(n) - D_inv @ np_M
    rho = float(np.max(np.abs(np.linalg.eigvals(T_j))))

    x = [0.0] * n
    history: List[float] = []
    converged = False
    status = "Reached maximum iterations without converging."

    for it in range(1, max_iter + 1):
        x_next = [0.0] * n
        for i in range(n):
            sigma = sum(M[i][j] * x[j] for j in range(n) if j != i)
            x_next[i] = (rhs[i] - sigma) / M[i][i]
        if any(not math.isfinite(val) or abs(val) > 1e12 for val in x_next):
            status = f"Diverged at iteration {it} (spectral radius = {rho:.4f} >= 1)."
            break
        res = _residual_norm(M, x_next, rhs)
        history.append(res)
        diff = math.sqrt(sum((x_next[i] - x[i]) ** 2 for i in range(n)))
        x = x_next
        if res <= tol and diff <= tol:
            converged = True
            status = f"Converged in {it} iterations"
            break

    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "Jacobi Iteration",
        "converged": converged,
        "status": status,
        "diagonally_dominant": dd,
        "spectral_radius": rho,
        "solution": x if converged else None,
        "iterations": len(history),
        "residual_norm": history[-1] if history else None,
        "residual_history": history[:100],
        "execution_time_ms": elapsed,
    }


def gauss_seidel_iteration(
    A: List[List[float]],
    b: List[float],
    max_iter: int = 500,
    tol: float = 1e-8,
) -> Dict[str, Any]:
    t0 = time.perf_counter()
    n, M, rhs = _validate_square_system(A, b)
    for i in range(n):
        if abs(M[i][i]) <= 1e-12:
            return {
                "method": "Gauss-Seidel Iteration",
                "converged": False,
                "status": f"Unsuitable matrix: zero diagonal entry at row {i + 1}.",
                "diagonally_dominant": False,
                "iterations": 0,
                "residual_history": [],
                "execution_time_ms": (time.perf_counter() - t0) * 1000.0,
            }

    dd = _is_strictly_diagonally_dominant(M)
    np_M = np.array(M, dtype=float)
    DL = np.tril(np_M)
    U = np_M - DL
    T_gs = -np.linalg.inv(DL) @ U
    rho = float(np.max(np.abs(np.linalg.eigvals(T_gs))))

    x = [0.0] * n
    history: List[float] = []
    converged = False
    status = "Reached maximum iterations without converging."

    for it in range(1, max_iter + 1):
        x_prev = x[:]
        for i in range(n):
            s1 = sum(M[i][j] * x[j] for j in range(i))
            s2 = sum(M[i][j] * x_prev[j] for j in range(i + 1, n))
            x[i] = (rhs[i] - s1 - s2) / M[i][i]
        if any(not math.isfinite(val) or abs(val) > 1e12 for val in x):
            status = f"Diverged at iteration {it} (spectral radius = {rho:.4f} >= 1)."
            break
        res = _residual_norm(M, x, rhs)
        history.append(res)
        diff = math.sqrt(sum((x[i] - x_prev[i]) ** 2 for i in range(n)))
        if res <= tol and diff <= tol:
            converged = True
            status = f"Converged in {it} iterations"
            break

    elapsed = (time.perf_counter() - t0) * 1000.0
    return {
        "method": "Gauss-Seidel Iteration",
        "converged": converged,
        "status": status,
        "diagonally_dominant": dd,
        "spectral_radius": rho,
        "solution": x if converged else None,
        "iterations": len(history),
        "residual_norm": history[-1] if history else None,
        "residual_history": history[:100],
        "execution_time_ms": elapsed,
    }


def solve_and_compare_linear_system(
    A: List[List[float]],
    b: List[float],
    max_iter: int = 500,
    tol: float = 1e-8,
) -> Dict[str, Any]:
    """Run all 5 prescribed direct/iterative solvers + homogeneous analysis and compare vs NumPy."""
    n, M, rhs = _validate_square_system(A, b)
    is_homogeneous = all(abs(v) <= 1e-12 for v in rhs)

    results = [
        gaussian_elimination_pivoting(M, rhs),
        gauss_jordan_solve(M, rhs),
        lu_decomposition_solve(M, rhs),
        jacobi_iteration(M, rhs, max_iter=max_iter, tol=tol),
        gauss_seidel_iteration(M, rhs, max_iter=max_iter, tol=tol),
    ]

    np_A = np.array(M, dtype=float)
    np_b = np.array(rhs, dtype=float)
    det = float(np.linalg.det(np_A))
    np_sol: Optional[List[float]] = None
    if abs(det) > 1e-11:
        np_sol = np.linalg.solve(np_A, np_b).tolist()
        for r in results:
            if r.get("converged") and r.get("solution") is not None:
                r["error_vs_numpy"] = float(np.linalg.norm(np.array(r["solution"]) - np.array(np_sol)))
            else:
                r["error_vs_numpy"] = None
    else:
        for r in results:
            r["error_vs_numpy"] = None

    homogeneous_basis = compute_null_space_basis(M) if is_homogeneous else None

    return {
        "module": "Module 5 — Systems of Linear Equations and Numerical Methods",
        "size": n,
        "matrix_a": M,
        "vector_b": rhs,
        "is_homogeneous": is_homogeneous,
        "homogeneous_solution_basis": homogeneous_basis,
        "numpy_reference_solution": np_sol,
        "determinant": det,
        "methods": results,
    }
