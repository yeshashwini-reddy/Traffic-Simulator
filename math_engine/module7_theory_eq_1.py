"""Module 7: Theory of Equations I — Roots, Surds, Rationalization, Vieta, Symmetric Functions, AP/GP/HP."""

from __future__ import annotations

import cmath
import math
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


def _trim_leading_zeros(coeffs: List[float], tol: float = 1e-12) -> List[float]:
    c = [float(x) for x in coeffs]
    while len(c) > 1 and abs(c[0]) <= tol:
        c.pop(0)
    return c


def eval_poly(coeffs: List[float], x: complex) -> complex:
    acc = 0j
    for a in coeffs:
        acc = acc * x + a
    return acc


def durand_kerner_roots(coeffs: List[float], max_iter: int = 400, tol: float = 1e-11) -> List[complex]:
    """Manual Durand-Kerner simultaneous root finder for polynomials in descending powers."""
    c = _trim_leading_zeros(coeffs)
    n = len(c) - 1
    if n <= 0:
        return []
    if n == 1:
        return [complex(-c[1] / c[0])]
    if n == 2:
        a, b, cc = c[0], c[1], c[2]
        disc = b * b - 4.0 * a * cc
        sd = cmath.sqrt(disc)
        return [(-b + sd) / (2.0 * a), (-b - sd) / (2.0 * a)]

    # Normalize monic
    monic = [x / c[0] for x in c]
    radius = 1.0 + max(abs(x) for x in monic[1:])
    roots = [
        (0.4 + 0.9j) ** k if k == 0 else (radius * 0.5) * cmath.exp(2j * math.pi * k / n + 0.17j)
        for k in range(n)
    ]

    for _ in range(max_iter):
        max_delta = 0.0
        new_roots = roots[:]
        for i in range(n):
            p_val = eval_poly(monic, roots[i])
            denom = 1.0 + 0j
            for j in range(n):
                if i != j:
                    diff = roots[i] - roots[j]
                    if abs(diff) < 1e-14:
                        diff = 1e-14 + 1e-14j
                    denom *= diff
            step = p_val / denom
            new_roots[i] = roots[i] - step
            max_delta = max(max_delta, abs(step))
        roots = new_roots
        if max_delta < tol:
            break

    return roots


def simplify_square_root(radicand: int) -> Tuple[int, int]:
    """Return (k, s) such that sqrt(radicand) = k * sqrt(s) with s square-free (for radicand >= 0)."""
    if radicand == 0:
        return 0, 1
    sign = -1 if radicand < 0 else 1
    n = abs(radicand)
    k = 1
    d = 2
    while d * d <= n:
        while n % (d * d) == 0:
            k *= d
            n //= (d * d)
        d += 1
    return k, sign * n


def rationalize_surd_fraction(p: float, q: float, r: float, s: float, d: int) -> Dict[str, Any]:
    """
    Rationalize (p + q*sqrt(d)) / (r + s*sqrt(d)) by multiplying by (r - s*sqrt(d)).
    Requires d >= 0 and r^2 - s^2 * d != 0.
    """
    if d < 0:
        raise ValueError("Surd radicand d must be non-negative for real surd rationalization.")
    denom = r * r - s * s * d
    if abs(denom) < 1e-12:
        raise ValueError("Denominator vanishes (r^2 - s^2 * d = 0); cannot rationalize.")
    num_const = p * r - q * s * d
    num_surd = q * r - p * s
    k, sf = simplify_square_root(d)
    num_surd_simplified = num_surd * k
    approx_val = (num_const + num_surd_simplified * math.sqrt(sf)) / denom
    return {
        "expression": f"({p} + {q}*sqrt({d})) / ({r} + {s}*sqrt({d}))",
        "conjugate_multiplier": f"({r} - {s}*sqrt({d}))",
        "rationalized_numerator_const": num_const,
        "rationalized_numerator_surd_coeff": num_surd_simplified,
        "square_free_radicand": sf,
        "rationalized_denominator": denom,
        "decimal_value": approx_val,
        "simplified_form": f"({num_const:.6g} + {num_surd_simplified:.6g}*sqrt({sf})) / {denom:.6g}",
    }


def _elementary_symmetric_from_roots(roots: List[complex]) -> List[complex]:
    """Compute e_1, e_2, ..., e_n via polynomial expansion prod(x - r_i)."""
    poly = [1.0 + 0j]
    for r in roots:
        nxt = [0j] * (len(poly) + 1)
        for i, c in enumerate(poly):
            nxt[i] += c
            nxt[i + 1] -= c * r
        poly = nxt
    # poly = [1, -e1, +e2, -e3, ...]
    n = len(roots)
    return [((-1) ** k) * poly[k] for k in range(1, n + 1)]


def _newton_power_sums(e_list: List[float], max_k: int = 3) -> Dict[str, Optional[float]]:
    """Compute symmetric power sums p_1 = sum r_i, p_2 = sum r_i^2, p_3 = sum r_i^3 using Newton's identities."""
    n = len(e_list)
    def e(k: int) -> float:
        return e_list[k - 1] if 1 <= k <= n else 0.0

    p: List[float] = []
    for k in range(1, max_k + 1):
        val = 0.0
        for j in range(1, k):
            val += ((-1) ** (j - 1)) * e(j) * p[k - 1 - j]
        val += ((-1) ** (k - 1)) * k * e(k)
        p.append(val)

    sum_recip = (e(n - 1) / e(n)) if (n >= 1 and abs(e(n)) > 1e-12) else None
    if n == 1 and abs(e(1)) > 1e-12:
        sum_recip = 1.0 / e(1)
    return {
        "sum_r": p[0] if len(p) >= 1 else 0.0,
        "sum_r_squared": p[1] if len(p) >= 2 else 0.0,
        "sum_r_cubed": p[2] if len(p) >= 3 else 0.0,
        "sum_reciprocals": sum_recip,
    }


def detect_progression(roots: List[complex], tol: float = 1e-5) -> Dict[str, Any]:
    """Detect AP, GP, or HP patterns when all roots are real."""
    if any(abs(r.imag) > tol for r in roots) or len(roots) < 3:
        return {
            "all_real": all(abs(r.imag) <= tol for r in roots),
            "is_ap": False,
            "is_gp": False,
            "is_hp": False,
            "note": "Requires >= 3 real roots to test AP, GP, or HP progression.",
        }

    reals = sorted(r.real for r in roots)
    diffs = [reals[i + 1] - reals[i] for i in range(len(reals) - 1)]
    is_ap = all(abs(d - diffs[0]) <= tol * max(1.0, abs(diffs[0])) for d in diffs)

    is_gp = False
    gp_ratio = None
    if all(abs(x) > tol for x in reals[:-1]):
        ratios = [reals[i + 1] / reals[i] for i in range(len(reals) - 1)]
        if all(abs(rt - ratios[0]) <= tol * max(1.0, abs(ratios[0])) for rt in ratios):
            is_gp = True
            gp_ratio = ratios[0]

    is_hp = False
    if all(abs(x) > tol for x in reals):
        inv_reals = sorted(1.0 / x for x in reals)
        inv_diffs = [inv_reals[i + 1] - inv_reals[i] for i in range(len(inv_reals) - 1)]
        is_hp = all(abs(d - inv_diffs[0]) <= tol * max(1.0, abs(inv_diffs[0])) for d in inv_diffs)

    return {
        "all_real": True,
        "sorted_real_roots": reals,
        "is_ap": is_ap,
        "ap_common_difference": diffs[0] if is_ap else None,
        "is_gp": is_gp,
        "gp_common_ratio": gp_ratio,
        "is_hp": is_hp,
    }


def construct_polynomial_from_progression(kind: str, start: float, param: float, count: int = 3) -> Dict[str, Any]:
    """Construct monic polynomial with roots in AP, GP, or HP."""
    if count < 2 or count > 6:
        raise ValueError("Progression root count must be between 2 and 6.")
    k = kind.upper()
    if k == "AP":
        roots = [start + i * param for i in range(count)]
    elif k == "GP":
        roots = [start * (param ** i) for i in range(count)]
    elif k == "HP":
        denom_terms = [start + i * param for i in range(count)]
        if any(abs(d) < 1e-12 for d in denom_terms):
            raise ValueError("Harmonic progression denominator became zero.")
        roots = [1.0 / d for d in denom_terms]
    else:
        raise ValueError("Progression kind must be 'AP', 'GP', or 'HP'.")

    poly = [1.0]
    for r in roots:
        nxt = [0.0] * (len(poly) + 1)
        for i, c in enumerate(poly):
            nxt[i] += c
            nxt[i + 1] -= c * r
        poly = nxt
    return {"kind": k, "roots": roots, "coefficients": poly}


def analyze_polynomial_theory1(
    coefficients: List[float],
    surd_query: Optional[Dict[str, Any]] = None,
    progression_query: Optional[Dict[str, Any]] = None,
    demand_domain: Tuple[float, float] = (0.0, 10.0),
) -> Dict[str, Any]:
    """Complete Module 7 analysis: roots, exact quadratic surd form, Vieta verification, symmetric functions, AP/GP/HP."""
    c = _trim_leading_zeros(coefficients)
    if len(c) < 2:
        raise ValueError("Polynomial degree must be at least 1.")
    n = len(c) - 1

    roots = durand_kerner_roots(c)
    np_roots = np.roots(c).tolist()

    # Exact surd display for quadratics with integer/near-integer coefficients
    exact_surd_info: Optional[Dict[str, Any]] = None
    if n == 2:
        a, b, cc = c[0], c[1], c[2]
        disc = b * b - 4.0 * a * cc
        if all(abs(v - round(v)) < 1e-9 for v in [a, b, cc]):
            ia, ib, ic = int(round(a)), int(round(b)), int(round(cc))
            idisc = ib * ib - 4 * ia * ic
            k, sf = simplify_square_root(idisc)
            exact_surd_info = {
                "discriminant": idisc,
                "surd_k": k,
                "square_free_radicand": sf,
                "formatted": f"({-ib} +/- {k}*sqrt({sf})) / {2 * ia}",
            }
        else:
            exact_surd_info = {"discriminant": disc, "formatted": f"({-b:.4g} +/- sqrt({disc:.4g})) / {2*a:.4g}"}

    # Vieta's formulas: theoretical e_k = (-1)^k * a_{n-k} / a_n
    vieta_from_coeffs = [((-1) ** k) * (c[k] / c[0]) for k in range(1, n + 1)]
    elem_from_roots = [float(val.real) for val in _elementary_symmetric_from_roots(roots)]
    vieta_error = max(abs(a - b) for a, b in zip(vieta_from_coeffs, elem_from_roots))

    sym_funcs = _newton_power_sums(vieta_from_coeffs)
    progression = detect_progression(roots)

    surd_rat_result = None
    if surd_query:
        surd_rat_result = rationalize_surd_fraction(
            float(surd_query.get("p", 1.0)),
            float(surd_query.get("q", 1.0)),
            float(surd_query.get("r", 2.0)),
            float(surd_query.get("s", -1.0)),
            int(surd_query.get("d", 3)),
        )

    prog_built = None
    if progression_query:
        prog_built = construct_polynomial_from_progression(
            str(progression_query.get("kind", "AP")),
            float(progression_query.get("start", 2.0)),
            float(progression_query.get("param", 2.0)),
            int(progression_query.get("count", 3)),
        )

    # Sample curve for graphical inspection & hypothetical demand scenario exploration
    x0, x1 = demand_domain
    xs = np.linspace(x0, x1, 61).tolist()
    ys = [float(eval_poly(c, x).real) for x in xs]

    formatted_roots = [
        {"real": float(r.real), "imag": float(r.imag), "residual": float(abs(eval_poly(c, r)))}
        for r in roots
    ]

    return {
        "module": "Module 7 — Theory of Equations I: Roots and Root Relationships",
        "model_disclaimer": (
            "Mathematical demonstration model: polynomial demand curves illustrate root/equilibrium behavior "
            "for analytical exploration and do not replace empirical traffic calibration."
        ),
        "degree": n,
        "coefficients": c,
        "roots": formatted_roots,
        "numpy_roots": [{"real": float(complex(r).real), "imag": float(complex(r).imag)} for r in np_roots],
        "exact_quadratic_surd": exact_surd_info,
        "vieta_verification": {
            "elementary_from_coefficients": vieta_from_coeffs,
            "elementary_from_roots": elem_from_roots,
            "max_discrepancy": vieta_error,
            "verified": vieta_error < 1e-6,
        },
        "symmetric_functions": sym_funcs,
        "progression_analysis": progression,
        "surd_rationalization": surd_rat_result,
        "constructed_progression": prog_built,
        "plot_samples": {"x": xs, "y": ys},
    }
