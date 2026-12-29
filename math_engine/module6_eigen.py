"""Module 6: Eigenvalues, Eigenvectors, Characteristic Polynomial, and Diagonalization."""

from __future__ import annotations

import cmath
import math
from typing import Any, Dict, List, Tuple

import numpy as np

from math_engine.module3_matrices import inverse_gauss_jordan
from math_engine.module4_transformations import compute_null_space_basis


def faddeev_leverrier_charpoly(A: List[List[float]]) -> List[float]:
    """
    Compute characteristic polynomial coefficients [c_n, c_{n-1}, ..., c_0]
    for p(lambda) = det(lambda I - A) = lambda^n + c_{n-1} lambda^{n-1} + ... + c_0.
    """
    n = len(A)
    np_A = np.array(A, dtype=float)
    I = np.eye(n)
    M = np.zeros((n, n))
    coeffs = [1.0]
    c_k = 1.0
    for k in range(1, n + 1):
        M = (np_A @ M + c_k * I) if k > 1 else I.copy()
        AM = np_A @ M
        c_k = -float(np.trace(AM)) / k
        coeffs.append(c_k)
    return coeffs


def _qr_gram_schmidt(M: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    n = M.shape[0]
    Q = np.zeros((n, n), dtype=float)
    R = np.zeros((n, n), dtype=float)
    for j in range(n):
        v = M[:, j].copy()
        for i in range(j):
            R[i, j] = float(np.dot(Q[:, i], M[:, j]))
            v = v - R[i, j] * Q[:, i]
        norm_v = float(np.linalg.norm(v))
        if norm_v < 1e-14:
            # Pick orthogonal unit fallback vector if rank-deficient during step
            Q[:, j] = 0.0
            R[j, j] = 0.0
        else:
            R[j, j] = norm_v
            Q[:, j] = v / norm_v
    return Q, R


def manual_real_eigenvalues_qr(A: List[List[float]], max_iter: int = 300, tol: float = 1e-9) -> Tuple[List[float], bool]:
    """Manual shifted/unshifted QR algorithm for real eigenvalues."""
    n = len(A)
    if n == 1:
        return [float(A[0][0])], True
    if n == 2:
        tr = A[0][0] + A[1][1]
        det = A[0][0] * A[1][1] - A[0][1] * A[1][0]
        disc = tr * tr - 4.0 * det
        if disc >= -1e-12:
            sd = math.sqrt(max(0.0, disc))
            return sorted([0.5 * (tr + sd), 0.5 * (tr - sd)], key=abs, reverse=True), True
        return [], False

    Ak = np.array(A, dtype=float)
    for _ in range(max_iter):
        Q, R = _qr_gram_schmidt(Ak)
        Ak_next = R @ Q
        off_diag = np.tril(Ak_next, -1)
        if float(np.linalg.norm(off_diag)) < tol:
            Ak = Ak_next
            break
        Ak = Ak_next

    off_norm = float(np.linalg.norm(np.tril(Ak, -1)))
    all_real = off_norm < 1e-3
    eigs = sorted([float(Ak[i, i]) for i in range(n)], key=abs, reverse=True)
    return eigs, all_real


def analyze_eigen(
    matrix_a: List[List[float]],
    tol: float = 1e-7,
    model_note: str = "",
) -> Dict[str, Any]:
    """Full Module 6 eigenvalue, eigenvector, eigenspace, and diagonalization analysis."""
    if not matrix_a or not matrix_a[0]:
        raise ValueError("Matrix A must be non-empty.")
    n = len(matrix_a)
    for row in matrix_a:
        if len(row) != n:
            raise ValueError("Eigenvalue analysis requires a square matrix.")
    A = [[float(x) for x in row] for row in matrix_a]
    np_A = np.array(A, dtype=float)

    charpoly = faddeev_leverrier_charpoly(A) if n <= 6 else None
    qr_eigs, qr_real_converged = manual_real_eigenvalues_qr(A)

    # NumPy eigendecomposition as authoritative complex-aware reference
    np_vals, np_vecs = np.linalg.eig(np_A)
    order = np.argsort(-np.abs(np_vals))
    np_vals = np_vals[order]
    np_vecs = np_vecs[:, order]

    # Group nearly equal eigenvalues and compute eigenspace basis via manual RREF null-space for real eigenvalues
    eigenpairs: List[Dict[str, Any]] = []
    eigenspaces: List[Dict[str, Any]] = []
    seen_real: List[float] = []
    independent_real_vectors: List[List[float]] = []
    diag_eigenvalues: List[float] = []

    has_complex = any(abs(val.imag) > 1e-7 for val in np_vals)

    for idx, lam in enumerate(np_vals):
        is_complex = abs(lam.imag) > 1e-7
        vec_c = np_vecs[:, idx]
        pair_entry = {
            "eigenvalue_real": float(lam.real),
            "eigenvalue_imag": float(lam.imag),
            "magnitude": float(abs(lam)),
            "eigenvector_real": [float(v.real) for v in vec_c],
            "eigenvector_imag": [float(v.imag) for v in vec_c],
        }
        eigenpairs.append(pair_entry)

        if not is_complex:
            lam_r = float(lam.real)
            if not any(abs(lam_r - s) <= 1e-5 for s in seen_real):
                seen_real.append(lam_r)
                shifted = [
                    [A[i][j] - (lam_r if i == j else 0.0) for j in range(n)]
                    for i in range(n)
                ]
                basis = compute_null_space_basis(shifted, tol=max(tol, 1e-6))
                # Normalize each basis vector for readability
                norm_basis: List[List[float]] = []
                for bv in basis:
                    nm = math.sqrt(sum(x * x for x in bv))
                    if nm > 1e-12:
                        norm_vec = [x / nm for x in bv]
                        norm_basis.append(norm_vec)
                        independent_real_vectors.append(norm_vec)
                        diag_eigenvalues.append(lam_r)
                eigenspaces.append(
                    {
                        "eigenvalue": lam_r,
                        "geometric_multiplicity": len(norm_basis),
                        "basis": norm_basis,
                    }
                )

    # Diagonalization check (over R when all eigenvalues real and sum of geometric multiplicities == n)
    diagonalizable_real = False
    P_mat: List[List[float]] | None = None
    D_mat: List[List[float]] | None = None
    P_inv_mat: List[List[float]] | None = None
    diag_recon_error: float | None = None

    if not has_complex and len(independent_real_vectors) == n:
        P_mat = [[independent_real_vectors[col][row] for col in range(n)] for row in range(n)]
        D_mat = [[diag_eigenvalues[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
        inv_res = inverse_gauss_jordan(P_mat, tol=1e-8)
        if inv_res.get("invertible"):
            diagonalizable_real = True
            P_inv_mat = inv_res["inverse"]
            recon = np.array(P_mat) @ np.array(D_mat) @ np.array(P_inv_mat)
            diag_recon_error = float(np.linalg.norm(recon - np_A, ord="fro"))

    # Dominant eigenvalue / steady-state interpretation
    dom = eigenpairs[0]
    dom_mag = dom["magnitude"]
    # Check if column-stochastic (each column sums near 1 and entries >= 0)
    col_sums = [sum(A[i][j] for i in range(n)) for j in range(n)]
    nonneg = all(A[i][j] >= -1e-9 for i in range(n) for j in range(n))
    is_stochastic = nonneg and all(abs(cs - 1.0) <= 1e-3 for cs in col_sums)

    if not model_note:
        if is_stochastic:
            dom_vec = dom["eigenvector_real"]
            s_dom = sum(dom_vec)
            steady = [v / s_dom for v in dom_vec] if abs(s_dom) > 1e-9 else dom_vec
            model_note = (
                "Column-stochastic traffic transition model detected (non-negative proportions, columns sum to 1). "
                f"Dominant eigenvalue |lambda_1| = {dom_mag:.4f}. Under closed-network linear routing assumptions "
                "(fixed turn proportions and unsaturated capacity), normalized dominant eigenvector estimates steady-state "
                f"traffic distribution: {[round(x, 4) for x in steady]}."
            )
        else:
            model_note = (
                f"Dominant eigenvalue magnitude |lambda_1| = {dom_mag:.4f}. "
                + (
                    "All |lambda| < 1 indicates decaying transient flow under repeated linear transition x_{k+1} = A x_k."
                    if dom_mag < 1.0 - 1e-6
                    else (
                        "Spectral radius near 1 indicates persistent circulation under closed linear routing."
                        if abs(dom_mag - 1.0) <= 1e-3
                        else "Spectral radius > 1 indicates unbounded linear growth if interpreted as unnormalized inflow."
                    )
                )
            )

    return {
        "module": "Module 6 — Eigenvalues and Eigenvectors",
        "matrix_a": A,
        "characteristic_polynomial_coeffs": charpoly,
        "manual_qr_real_eigenvalues": qr_eigs if qr_real_converged else None,
        "qr_converged_real": qr_real_converged,
        "has_complex_eigenvalues": has_complex,
        "eigenpairs": eigenpairs,
        "eigenspaces": eigenspaces,
        "diagonalization": {
            "diagonalizable_over_R": diagonalizable_real,
            "P": P_mat,
            "D": D_mat,
            "P_inverse": P_inv_mat,
            "reconstruction_frobenius_error": diag_recon_error,
        },
        "dominant_pattern": {
            "dominant_eigenvalue": dom["eigenvalue_real"],
            "dominant_magnitude": dom_mag,
            "dominant_eigenvector": dom["eigenvector_real"],
            "is_column_stochastic": is_stochastic,
            "interpretation": model_note,
        },
    }
