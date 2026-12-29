from fastapi.testclient import TestClient

from backend.main import app
from math_engine.module7_theory_eq_1 import (
    analyze_polynomial_theory1,
    construct_polynomial_from_progression,
    rationalize_surd_fraction,
)
from math_engine.module8_theory_eq_2 import apply_transformation_analysis
from math_engine.module9_reciprocal import analyze_reciprocal_equation


def test_module7_vieta_surds_and_progressions() -> None:
    # (x-2)(x-4)(x-6) = x^3 - 12x^2 + 44x - 48 (roots in AP: 2, 4, 6)
    res = analyze_polynomial_theory1([1, -12, 44, -48])
    assert res["vieta_verification"]["verified"] is True
    assert res["progression_analysis"]["is_ap"] is True
    assert abs(res["progression_analysis"]["ap_common_difference"] - 2.0) < 1e-5
    assert abs(res["symmetric_functions"]["sum_r"] - 12.0) < 1e-5
    assert abs(res["symmetric_functions"]["sum_r_squared"] - (4 + 16 + 36)) < 1e-5

    # GP roots: 1, 3, 9 -> (x-1)(x-3)(x-9) = x^3 - 13x^2 + 39x - 27
    gp_built = construct_polynomial_from_progression("GP", 1.0, 3.0, 3)
    gp_res = analyze_polynomial_theory1(gp_built["coefficients"])
    assert gp_res["progression_analysis"]["is_gp"] is True
    assert abs(gp_res["progression_analysis"]["gp_common_ratio"] - 3.0) < 1e-5

    # HP roots: 1/2, 1/4, 1/6
    hp_built = construct_polynomial_from_progression("HP", 2.0, 2.0, 3)
    hp_res = analyze_polynomial_theory1(hp_built["coefficients"])
    assert hp_res["progression_analysis"]["is_hp"] is True

    # Surd rationalization: (1 + sqrt(3)) / (2 - sqrt(3)) = (1+sqrt(3))(2+sqrt(3))/1 = 5 + 3*sqrt(3)
    rat = rationalize_surd_fraction(1, 1, 2, -1, 3)
    assert abs(rat["decimal_value"] - (5.0 + 3.0 * (3.0 ** 0.5))) < 1e-9

    # Quadratic surd simplification
    q = analyze_polynomial_theory1([1, -4, 1])  # roots 2 +/- sqrt(3) -> disc = 12 = 2^2 * 3
    assert q["exact_quadratic_surd"]["surd_k"] == 2
    assert q["exact_quadratic_surd"]["square_free_radicand"] == 3


def test_module8_formation_and_transformations() -> None:
    # Complex root 1 + 2i with auto conjugate completion -> (x - (1+2i))(x - (1-2i))(x - 3)
    res_form = apply_transformation_analysis(
        roots_input=[{"real": 1.0, "imag": 2.0}, {"real": 3.0, "imag": 0.0}],
        transformation="shift",
        param_h=1.0,
    )
    assert len(res_form["original_roots"]) == 3
    assert res_form["verification"]["verified"] is True

    for tr in ["negate", "reciprocal", "shift", "scale", "affine"]:
        res = apply_transformation_analysis(
            coefficients=[1.0, -6.0, 11.0, -6.0],  # roots 1, 2, 3
            transformation=tr,
            param_h=2.0,
            param_k=3.0,
        )
        assert res["verification"]["verified"] is True


def test_module9_reciprocal_classification_and_reduction() -> None:
    # Type I Even Degree: 6x^4 - 35x^3 + 62x^2 - 35x + 6 = 0 -> roots 2, 1/2, 3, 1/3
    r1 = analyze_reciprocal_equation([6, -35, 62, -35, 6])
    assert r1["is_reciprocal"] is True
    assert "Type I, Even" in r1["classification"]
    assert r1["verification"]["all_roots_verified"] is True
    assert r1["verification"]["reciprocal_pair_property_verified"] is True

    # Type I Odd Degree: 2x^3 - 9x^2 - 9x + 2 = 0 -> wait: Type I odd needs a_k == a_{n-k}: 2x^3 + 9x^2 + 9x + 2 = 0 -> roots -1, -2, -1/2
    r2 = analyze_reciprocal_equation([2, 9, 9, 2])
    assert r2["is_reciprocal"] is True
    assert -1.0 in r2["forced_roots"]
    assert r2["verification"]["all_roots_verified"] is True

    # Type II Even Degree: 2x^4 - 5x^3 + 0x^2 + 5x - 2 = 0 -> roots 1, -1, 2, 1/2
    r3 = analyze_reciprocal_equation([2, -5, 0, 5, -2])
    assert r3["is_reciprocal"] is True
    assert 1.0 in r3["forced_roots"] and -1.0 in r3["forced_roots"]
    assert r3["verification"]["all_roots_verified"] is True

    # Non-reciprocal must NOT claim substitution works
    r4 = analyze_reciprocal_equation([1, 2, 3, 4])
    assert r4["is_reciprocal"] is False
    assert r4["substitution_applicable"] is False


def test_phase4_api_endpoints() -> None:
    with TestClient(app) as client:
        p1 = client.post(
            "/api/math/polynomial",
            json={"mode": "theory1", "coefficients": [1, -9, 26, -24]},
        )
        assert p1.status_code == 200 and p1.json()["vieta_verification"]["verified"] is True

        p2 = client.post(
            "/api/math/polynomial",
            json={
                "mode": "theory2",
                "coefficients": [1, -6, 11, -6],
                "transformation": "shift",
                "param_h": 1.0,
            },
        )
        assert p2.status_code == 200 and p2.json()["verification"]["verified"] is True

        rec = client.post("/api/math/reciprocal", json={"coefficients": [6, -35, 62, -35, 6]})
        assert rec.status_code == 200 and rec.json()["verification"]["all_roots_verified"] is True
