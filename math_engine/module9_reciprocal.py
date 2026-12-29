"""Module 9: Reciprocal Equations — Recognition, Factorization, y = x + 1/x Reduction, and Verification."""

from __future__ import annotations

import cmath
from typing import Any, Dict, List, Tuple

import numpy as np

from math_engine.module7_theory_eq_1 import durand_kerner_roots, eval_poly


def _synthetic_divide_linear(coeffs: List[float], root: float) -> Tuple[List[float], float]:
    """Divide polynomial by (x - root); returns (quotient_coeffs, remainder)."""
    q: List[float] = []
    acc = 0.0
    for idx, c in enumerate(coeffs):
        acc = acc * root + c
        if idx < len(coeffs) - 1:
            q.append(acc)
    return q, acc


def _chebyshev_x_plus_inv_poly(k: int) -> List[float]:
    """
    Return polynomial coefficients in descending powers of y = x + 1/x representing (x^k + x^{-k}).
    T_0(y) = 2 (handled separately as 1 for middle term), T_1(y) = y, T_k(y) = y*T_{k-1}(y) - T_{k-2}(y).
    """
    if k == 0:
        return [2.0]
    if k == 1:
        return [1.0, 0.0]
    t_prev2 = [2.0]
    t_prev1 = [1.0, 0.0]
    for _ in range(2, k + 1):
        # y * t_prev1
        prod = t_prev1 + [0.0]
        # align t_prev2 on the right
        padded_prev2 = [0.0] * (len(prod) - len(t_prev2)) + t_prev2
        t_cur = [a - b for a, b in zip(prod, padded_prev2)]
        t_prev2, t_prev1 = t_prev1, t_cur
    return t_prev1


def analyze_reciprocal_equation(coefficients: List[float], tol: float = 1e-7) -> Dict[str, Any]:
    """
    Recognize reciprocal / anti-reciprocal symmetry, factor out forced +/-1 roots,
    apply y = x + 1/x substitution to even-degree Type I core, solve & verify all roots.
    """
    c = [float(x) for x in coefficients]
    while len(c) > 1 and abs(c[0]) <= tol:
        c.pop(0)
    if len(c) < 2:
        raise ValueError("Polynomial degree must be at least 1.")

    n = len(c) - 1
    is_type_1 = all(abs(c[k] - c[n - k]) <= tol * max(1.0, abs(c[k])) for k in range(n + 1))
    is_type_2 = all(abs(c[k] + c[n - k]) <= tol * max(1.0, abs(c[k])) for k in range(n + 1))

    if not is_type_1 and not is_type_2:
        all_roots = durand_kerner_roots(c)
        xs = np.linspace(-3.5, 3.5, 71).tolist()
        return {
            "module": "Module 9 — Reciprocal Equations",
            "coefficients": c,
            "degree": n,
            "is_reciprocal": False,
            "classification": "Non-reciprocal equation",
            "substitution_applicable": False,
            "explanation": (
                "Coefficients satisfy neither a_k = a_{n-k} (Type I) nor a_k = -a_{n-k} (Type II). "
                "The y = x + 1/x substitution is invalid because x^k and x^{-k} terms do not share matching magnitudes."
            ),
            "roots": [
                {"real": float(r.real), "imag": float(r.imag), "residual": float(abs(eval_poly(c, r)))}
                for r in all_roots
            ],
            "plot_samples": {"x": xs, "y": [float(eval_poly(c, x).real) for x in xs]},
        }

    # Special forced roots extraction to reduce to Even-Degree Type I core
    work = c[:]
    forced_roots: List[float] = []
    steps: List[str] = []

    if is_type_1:
        if n % 2 == 1:
            classification = "Standard Reciprocal (Type I, Odd Degree)"
            work, rem = _synthetic_divide_linear(work, -1.0)
            forced_roots.append(-1.0)
            steps.append(f"Odd-degree Type I guarantees x = -1 is a root (remainder = {rem:.2e}); divided out (x + 1).")
        else:
            classification = "Standard Reciprocal (Type I, Even Degree)"
    else:
        if n % 2 == 1:
            classification = "Anti-Reciprocal (Type II, Odd Degree)"
            work, rem = _synthetic_divide_linear(work, 1.0)
            forced_roots.append(1.0)
            steps.append(f"Odd-degree Type II guarantees x = 1 is a root (remainder = {rem:.2e}); divided out (x - 1).")
        else:
            classification = "Anti-Reciprocal (Type II, Even Degree)"
            work, rem1 = _synthetic_divide_linear(work, 1.0)
            work, rem2 = _synthetic_divide_linear(work, -1.0)
            forced_roots.extend([1.0, -1.0])
            steps.append(
                f"Even-degree Type II guarantees x = 1 and x = -1 are roots "
                f"(remainders {rem1:.2e}, {rem2:.2e}); divided out (x^2 - 1)."
            )

    # Now `work` is Even-Degree Type I of degree 2m
    core_deg = len(work) - 1
    m = core_deg // 2
    reduced_y_poly: Optional[List[float]] = None
    y_roots: List[complex] = []
    paired_roots: List[complex] = []

    if m >= 1:
        # Express sum_{k=1..m} work[m - k] * (x^k + x^{-k}) + work[m] = 0 in terms of y = x + 1/x
        reduced_y_poly = [0.0] * (m + 1)
        reduced_y_poly[-1] += work[m]
        for k in range(1, m + 1):
            coeff_k = work[m - k]
            tk = _chebyshev_x_plus_inv_poly(k)
            offset = len(reduced_y_poly) - len(tk)
            for idx, val in enumerate(tk):
                reduced_y_poly[offset + idx] += coeff_k * val

        steps.append(
            f"Divided degree-{core_deg} Type I core by x^{m} and substituted y = x + 1/x -> "
            f"degree-{m} polynomial R(y) with coeffs {[round(v, 5) for v in reduced_y_poly]}."
        )

        y_roots = durand_kerner_roots(reduced_y_poly)
        for yv in y_roots:
            # Solve x^2 - yv * x + 1 = 0
            disc = yv * yv - 4.0
            sd = cmath.sqrt(disc)
            r1 = 0.5 * (yv + sd)
            r2 = 0.5 * (yv - sd)
            paired_roots.extend([r1, r2])
        steps.append("Solved x^2 - y*x + 1 = 0 for each root y to recover reciprocal pairs (r, 1/r).")

    all_roots: List[complex] = [complex(r, 0.0) for r in forced_roots] + paired_roots
    residuals = [float(abs(eval_poly(c, r))) for r in all_roots]
    max_res = max(residuals) if residuals else 0.0

    # Verify reciprocal closure: for every root r, 1/r is also in root set
    recip_ok = all(
        abs(r) > 1e-12 and any(abs(other - (1.0 / r)) < 1e-4 for other in all_roots)
        for r in all_roots
    )

    np_roots = [{"real": float(complex(r).real), "imag": float(complex(r).imag)} for r in np.roots(c)]
    xs = np.linspace(-3.5, 3.5, 71).tolist()

    return {
        "module": "Module 9 — Reciprocal Equations",
        "coefficients": c,
        "degree": n,
        "is_reciprocal": True,
        "classification": classification,
        "substitution_applicable": True,
        "forced_roots": forced_roots,
        "even_type1_core": work,
        "reduced_y_polynomial": reduced_y_poly,
        "y_roots": [{"real": float(r.real), "imag": float(r.imag)} for r in y_roots],
        "roots": [
            {"real": float(r.real), "imag": float(r.imag), "residual": res}
            for r, res in zip(all_roots, residuals)
        ],
        "numpy_roots": np_roots,
        "verification": {
            "max_residual": max_res,
            "all_roots_verified": max_res < 1e-5,
            "reciprocal_pair_property_verified": recip_ok,
        },
        "steps": steps,
        "plot_samples": {"x": xs, "y": [float(eval_poly(c, x).real) for x in xs]},
    }
