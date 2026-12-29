"""Module 10: Singular Value Decomposition (SVD), Low-Rank Approximation, and Pattern Extraction."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np


def analyze_svd(
    matrix_a: List[List[float]],
    rank_k: Optional[int] = None,
    feature_names: Optional[List[str]] = None,
    center_columns: bool = False,
    source_label: str = "custom",
) -> Dict[str, Any]:
    """
    Compute A = U * Sigma * V^T using NumPy SVD, construct rank-k reconstruction A_k,
    and report reconstruction error, energy/variance retention, storage compression, and dominant patterns.
    """
    if not matrix_a or not matrix_a[0]:
        raise ValueError("Data matrix A for SVD must be non-empty.")
    rows = len(matrix_a)
    cols = len(matrix_a[0])
    for r in matrix_a:
        if len(r) != cols:
            raise ValueError("All rows of matrix A must have equal length.")

    A_raw = np.array(matrix_a, dtype=float)
    col_means = np.mean(A_raw, axis=0)
    A = (A_raw - col_means) if center_columns else A_raw.copy()

    U, S, Vt = np.linalg.svd(A, full_matrices=False)
    max_r = len(S)
    k = max_r if rank_k is None else max(1, min(max_r, int(rank_k)))

    U_k = U[:, :k]
    S_k = S[:k]
    Vt_k = Vt[:k, :]
    A_k = (U_k * S_k) @ Vt_k
    if center_columns:
        A_k = A_k + col_means

    orig_norm = float(np.linalg.norm(A_raw, ord="fro"))
    recon_err_fro = float(np.linalg.norm(A_raw - A_k, ord="fro"))
    rel_err = (recon_err_fro / orig_norm) if orig_norm > 1e-12 else 0.0
    rmse = float(np.sqrt(np.mean((A_raw - A_k) ** 2)))

    energy_sq = S ** 2
    total_energy = float(np.sum(energy_sq))
    if total_energy > 1e-15:
        cum_energy = (np.cumsum(energy_sq) / total_energy * 100.0).tolist()
        retained_energy_pct = float(np.sum(energy_sq[:k]) / total_energy * 100.0)
    else:
        cum_energy = [100.0] * len(S)
        retained_energy_pct = 100.0

    orig_scalars = rows * cols
    reduced_scalars = k * (rows + cols + 1)
    compression_ratio = orig_scalars / reduced_scalars if reduced_scalars > 0 else 1.0

    names = feature_names if feature_names and len(feature_names) == cols else [f"f{j+1}" for j in range(cols)]
    patterns: List[Dict[str, Any]] = []
    for idx in range(min(3, max_r)):
        v_vec = Vt[idx, :]
        # Orient dominant loading positive by largest magnitude component for interpretability
        lead_idx = int(np.argmax(np.abs(v_vec)))
        if v_vec[lead_idx] < 0:
            v_vec = -v_vec
        loadings = [
            {"feature": names[j], "weight": float(v_vec[j])}
            for j in range(cols)
        ]
        loadings_sorted = sorted(loadings, key=lambda x: abs(x["weight"]), reverse=True)
        patterns.append(
            {
                "mode": idx + 1,
                "singular_value": float(S[idx]),
                "energy_percent": float((energy_sq[idx] / total_energy * 100.0) if total_energy > 1e-15 else 0.0),
                "top_features": loadings_sorted[:4],
                "all_loadings": loadings,
            }
        )

    return {
        "module": "Module 10 — Singular Value Decomposition (SVD) and Applications",
        "source": source_label,
        "shape": [rows, cols],
        "centered": center_columns,
        "feature_names": names,
        "max_rank": max_r,
        "selected_rank_k": k,
        "singular_values": S.tolist(),
        "cumulative_energy_percent": cum_energy,
        "retained_energy_percent": retained_energy_pct,
        "reconstruction_frobenius_error": recon_err_fro,
        "relative_reconstruction_error": rel_err,
        "rmse": rmse,
        "storage": {
            "original_entries": orig_scalars,
            "reduced_entries": reduced_scalars,
            "storage_ratio": compression_ratio,
        },
        "dominant_patterns": patterns,
        "U_k_preview": U_k[:12, :].tolist(),
        "Vt_k": Vt_k.tolist(),
        "original_preview": A_raw[:12, :].tolist(),
        "reconstructed_preview": A_k[:12, :].tolist(),
        "note": (
            "SVD decomposes spatiotemporal simulation measurements A = U Σ V^T to uncover dominant "
            "correlated congestion/flow modes and compress telemetry; it provides diagnostic insight "
            "rather than directly setting signal green durations."
        ),
    }
