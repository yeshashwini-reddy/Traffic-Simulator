"""Module 8: Theory of Equations II — Equation Formation and Root Transformations."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from math_engine.module7_theory_eq_1 import durand_kerner_roots, eval_poly


def form_polynomial_from_roots(
    roots: List[complex],
    auto_complete_conjugates: bool = True,
    leading_coeff: float = 1.0,
) -> Tuple[List[float], List[complex]]:
    """Form polynomial coefficients [a_n, ..., a_0] from roots via Vieta convolution."""
    completed: List[complex] = []
    for r in roots:
        completed.append(r)
        if auto_complete_conjugates and abs(r.imag) > 1e-9:
            conj = r.conjugate()
            if not any(abs(existing - conj) < 1e-8 for existing in roots) and not any(
                abs(existing - conj) < 1e-8 for existing in completed
            ):
                completed.append(conj)

    poly: List[complex] = [complex(leading_coeff)]
    for r in completed:
        nxt = [0j] * (len(poly) + 1)
        for i, c in enumerate(poly):
            nxt[i] += c
            nxt[i + 1] -= c * r
        poly = nxt

    real_poly = [float(c.real) for c in poly]
    return real_poly, completed


def transform_negate_roots(coeffs: List[float]) -> List[float]:
    """Transform P(x) -> P(-x) so new roots are -r_i."""
    n = len(coeffs) - 1
    out = [((-1) ** (n - k)) * coeffs[k] for k in range(len(coeffs))]
    # Normalize leading coeff positive if desired? Keep exact P(-x) or (-1)^n P(-x) so leading sign matches standard
    return [((-1) ** n) * v for v in out]


def transform_reciprocal_roots(coeffs: List[float]) -> List[float]:
    """Transform P(x) -> x^n P(1/x) so new roots are 1/r_i (requires constant term != 0)."""
    if abs(coeffs[-1]) < 1e-12:
        raise ValueError("Constant term is zero (x = 0 is a root); reciprocal root 1/0 is undefined.")
    return list(reversed([float(x) for x in coeffs]))


def transform_shift_roots(coeffs: List[float], h: float) -> List[float]:
    """
    Transform roots r -> r - h (i.e., P(y + h) = 0 where y = x - h)
    using repeated Horner synthetic division by h.
    """
    work = [float(x) for x in coeffs]
    n = len(work) - 1
    transformed_reversed: List[float] = []
    current = work[:]
    for _ in range(n + 1):
        # Synthetic division of `current` by (x - h)
        quotient: List[float] = []
        acc = 0.0
        for idx, c in enumerate(current):
            acc = acc * h + c
            if idx < len(current) - 1:
                quotient.append(acc)
        transformed_reversed.append(acc)
        current = quotient
    return list(reversed(transformed_reversed))


def transform_scale_roots(coeffs: List[float], k: float) -> List[float]:
    """Transform roots r -> k * r (i.e., y = k x, substitute x = y / k and clear denominator k^n)."""
    if abs(k) < 1e-12:
        raise ValueError("Scaling factor k must be non-zero.")
    return [coeffs[j] * (k ** j) for j in range(len(coeffs))]


def apply_transformation_analysis(
    coefficients: Optional[List[float]] = None,
    roots_input: Optional[List[Dict[str, float]]] = None,
    transformation: str = "shift",
    param_h: float = 2.0,
    param_k: float = 2.0,
    auto_complete_conjugates: bool = True,
) -> Dict[str, Any]:
    """
    Form or accept polynomial, apply chosen root transformation, compute & verify
    both original and transformed roots, and return comparative curve samples.
    """
    if roots_input:
        c_roots = [complex(float(r.get("real", 0.0)), float(r.get("imag", 0.0))) for r in roots_input]
        orig_coeffs, completed_roots = form_polynomial_from_roots(c_roots, auto_complete_conjugates)
        orig_roots = completed_roots
    elif coefficients:
        orig_coeffs = [float(x) for x in coefficients]
        if len(orig_coeffs) < 2 or abs(orig_coeffs[0]) < 1e-12:
            raise ValueError("Polynomial must have degree >= 1 and non-zero leading coefficient.")
        orig_roots = durand_kerner_roots(orig_coeffs)
    else:
        raise ValueError("Provide either polynomial coefficients or roots_input.")

    t = transformation.lower()
    if t == "negate":
        new_coeffs = transform_negate_roots(orig_coeffs)
        expected_roots = [-r for r in orig_roots]
        explanation = "Root negation y = -x: multiplies odd-degree terms by -1 (equivalently (-1)^n P(-y) = 0)."
    elif t == "reciprocal":
        new_coeffs = transform_reciprocal_roots(orig_coeffs)
        expected_roots = [1.0 / r for r in orig_roots]
        explanation = "Reciprocal transformation y = 1/x: reverses coefficient order x^n P(1/x) = 0."
    elif t == "shift":
        new_coeffs = transform_shift_roots(orig_coeffs, param_h)
        expected_roots = [r - param_h for r in orig_roots]
        explanation = f"Root shift y = x - ({param_h}): computed P(y + {param_h}) via repeated Horner synthetic division."
    elif t == "scale":
        new_coeffs = transform_scale_roots(orig_coeffs, param_k)
        expected_roots = [param_k * r for r in orig_roots]
        explanation = f"Root scaling y = {param_k}*x: scales coefficient a_{{n-j}} by ({param_k})^j."
    elif t == "affine":
        # y = k * x - h -> first scale by k (u = k*x), then shift by h (y = u - h)
        scaled = transform_scale_roots(orig_coeffs, param_k)
        new_coeffs = transform_shift_roots(scaled, param_h)
        expected_roots = [param_k * r - param_h for r in orig_roots]
        explanation = f"Affine substitution y = {param_k}*x - {param_h}: scales by {param_k} then shifts by {param_h}."
    else:
        raise ValueError("Unsupported transformation. Choose negate, reciprocal, shift, scale, or affine.")

    new_roots = durand_kerner_roots(new_coeffs)
    max_eval_err = max(abs(eval_poly(new_coeffs, r)) for r in expected_roots) if expected_roots else 0.0

    # Compare root sets sorted by real/imag
    s_new = sorted(new_roots, key=lambda z: (round(z.real, 5), round(z.imag, 5)))
    s_exp = sorted(expected_roots, key=lambda z: (round(z.real, 5), round(z.imag, 5)))
    root_match_err = max(abs(a - b) for a, b in zip(s_new, s_exp)) if s_new else 0.0

    xs = np.linspace(-6.0, 6.0, 61).tolist()
    y_orig = [float(eval_poly(orig_coeffs, x).real) for x in xs]
    y_new = [float(eval_poly(new_coeffs, x).real) for x in xs]

    return {
        "module": "Module 8 — Theory of Equations II: Formation and Transformation",
        "transformation": t,
        "explanation": explanation,
        "original_polynomial": orig_coeffs,
        "transformed_polynomial": new_coeffs,
        "original_roots": [{"real": float(r.real), "imag": float(r.imag)} for r in orig_roots],
        "expected_transformed_roots": [{"real": float(r.real), "imag": float(r.imag)} for r in s_exp],
        "calculated_transformed_roots": [{"real": float(r.real), "imag": float(r.imag)} for r in s_new],
        "verification": {
            "max_polynomial_residual_at_expected_roots": float(max_eval_err),
            "max_root_difference": float(root_match_err),
            "verified": float(max_eval_err) < 1e-6 and float(root_match_err) < 1e-5,
        },
        "comparison_plot": {"x": xs, "original_y": y_orig, "transformed_y": y_new},
    }
