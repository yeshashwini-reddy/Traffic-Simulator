import numpy as np
from fastapi.testclient import TestClient

from backend.main import app
from math_engine.module1_vectors import analyze_vectors
from math_engine.module2_vector_spaces import analyze_vector_space
from math_engine.module3_matrices import analyze_matrices
from math_engine.module4_transformations import analyze_transformation
from math_engine.module5_linear_systems import solve_and_compare_linear_system
from math_engine.module6_eigen import analyze_eigen


def test_module1_vectors_against_numpy() -> None:
    res = analyze_vectors([20, 15, 30, 10], [8, 12, 18, 6], scalar_alpha=1.5, scalar_beta=0.25)
    assert res["numpy_verification"]["verified"] is True
    assert res["field_axioms"]["axioms_verified"] is True
    assert abs(res["results"]["dot_product"] - (160 + 180 + 540 + 60)) < 1e-9
    norm_u = res["results"]["normalized_u"]
    assert abs(np.linalg.norm(norm_u) - 1.0) < 1e-9


def test_module2_vector_spaces_rank_and_redundancy() -> None:
    # Feature 4 is intentionally 2 * Feature 1 (redundant!)
    features = [
        [10.0, 12.0, 3.0, 20.0],
        [15.0, 9.5, 6.0, 30.0],
        [8.0, 13.0, 1.5, 16.0],
        [20.0, 7.0, 11.0, 40.0],
    ]
    res = analyze_vector_space(
        features,
        feature_names=["count", "speed", "wait", "redundant_density"],
        target_vector=[10.0, 15.0, 8.0, 20.0],
    )
    assert res["rank"] == 3
    assert res["numpy_verification"]["matches_reference"] if "matches_reference" in res["numpy_verification"] else res["numpy_verification"]["matches_manual_rank"]
    assert res["columns_linearly_independent"] is False
    assert "redundant_density" in res["redundant_features"]
    assert res["span_analysis"]["in_column_span"] is True
    assert res["subspace_verification"]["verified"] is True


def test_module3_matrices_regular_and_singular() -> None:
    A = [[4.0, 1.0, 0.0], [1.0, 5.0, 1.0], [0.0, 1.0, 3.0]]
    res = analyze_matrices(A, A)
    assert res["is_singular"] is False
    assert res["numpy_verification"]["determinant_diff"] < 1e-9
    assert abs(res["determinant_cofactor"] - res["determinant_row_ops"]) < 1e-9
    assert res["numpy_verification"]["max_inverse_diff"] < 1e-9
    inv_adj = np.array(res["inverse_adjoint"]["inverse"])
    inv_gj = np.array(res["inverse_gauss_jordan"]["inverse"])
    assert np.max(np.abs(inv_adj - inv_gj)) < 1e-9

    # Singular matrix must NOT invert
    S = [[1.0, 2.0, 3.0], [2.0, 4.0, 6.0], [1.0, 1.0, 1.0]]
    s_res = analyze_matrices(S)
    assert s_res["is_singular"] is True
    assert abs(s_res["determinant_row_ops"]) < 1e-9
    assert s_res["inverse_gauss_jordan"]["invertible"] is False
    assert s_res["inverse_adjoint"]["invertible"] is False


def test_module4_linear_transformations_rank_nullity() -> None:
    # Rank 2, Nullity 2 in R^4
    A = [
        [1.0, 0.0, 1.0, 0.0],
        [0.0, 1.0, 0.0, 1.0],
        [1.0, 1.0, 1.0, 1.0],
        [0.0, 0.0, 0.0, 0.0],
    ]
    x = [10.0, 20.0, 5.0, 15.0]
    res = analyze_transformation(A, x)
    assert res["rank"] == 2
    assert res["nullity"] == 2
    assert res["rank_nullity_verified"] is True
    assert res["max_kernel_residual"] < 1e-9
    assert res["reference_verification"]["matches_reference"] is True


def test_module5_linear_systems_all_five_methods_and_unsuitable_iterative() -> None:
    # Strictly diagonally dominant system -> all 5 methods must converge and match NumPy
    A = [
        [10.0, -1.0, 2.0, 0.0],
        [-1.0, 11.0, -1.0, 3.0],
        [2.0, -1.0, 10.0, -1.0],
        [0.0, 3.0, -1.0, 8.0],
    ]
    b = [6.0, 25.0, -11.0, 15.0]
    res = solve_and_compare_linear_system(A, b, max_iter=300, tol=1e-9)
    assert len(res["methods"]) == 5
    for m in res["methods"]:
        assert m["converged"] is True
        assert m["error_vs_numpy"] < 1e-7

    # Zero-diagonal matrix -> direct solvers succeed, iterative methods reject safely
    B = [[0.0, 2.0], [3.0, 1.0]]
    res_bad = solve_and_compare_linear_system(B, [4.0, 5.0])
    assert res_bad["methods"][0]["converged"] is True  # Gaussian with pivoting
    assert res_bad["methods"][3]["converged"] is False  # Jacobi rejects zero diagonal
    assert res_bad["methods"][4]["converged"] is False  # Gauss-Seidel rejects zero diagonal

    # Homogeneous system -> non-trivial null space basis
    H = [[1.0, -2.0], [2.0, -4.0]]
    res_h = solve_and_compare_linear_system(H, [0.0, 0.0])
    assert res_h["is_homogeneous"] is True
    assert len(res_h["homogeneous_solution_basis"]) == 1


def test_module6_eigen_and_diagonalization() -> None:
    # Symmetric positive matrix -> real eigenvalues and diagonalizable
    A = [[4.0, 1.0, 0.0], [1.0, 3.0, 1.0], [0.0, 1.0, 2.0]]
    res = analyze_eigen(A)
    assert res["has_complex_eigenvalues"] is False
    assert res["diagonalization"]["diagonalizable_over_R"] is True
    assert res["diagonalization"]["reconstruction_frobenius_error"] < 1e-5
    # Verify Faddeev-LeVerrier characteristic polynomial vanishes at eigenvalues
    coeffs = res["characteristic_polynomial_coeffs"]
    for pair in res["eigenpairs"]:
        val = np.polyval(coeffs, pair["eigenvalue_real"])
        assert abs(val) < 1e-6


def test_live_simulation_to_math_pipeline() -> None:
    with TestClient(app) as client:
        client.post("/api/simulation/start", json={"scenario": "peak_hour", "seed": 99})
        client.post("/api/simulation/step", json={"dt": 0.1, "steps": 40})
        live = client.get("/api/math/live-inputs").json()

        r1 = client.post(
            "/api/math/vector",
            json={
                "vector_a": live["vectors"]["counts"],
                "vector_b": live["vectors"]["waits"],
                "labels": live["directions"],
            },
        )
        assert r1.status_code == 200 and r1.json()["numpy_verification"]["verified"] is True

        r2 = client.post(
            "/api/math/vector-space",
            json={
                "feature_vectors": live["feature_matrix"],
                "feature_names": live["feature_names"],
            },
        )
        assert r2.status_code == 200 and r2.json()["numpy_verification"]["matches_manual_rank"] is True

        r3 = client.post("/api/math/matrix", json={"matrix_a": live["flow_matrix"]})
        assert r3.status_code == 200 and r3.json()["numpy_verification"]["determinant_diff"] < 1e-7

        r4 = client.post(
            "/api/math/transformation",
            json={"matrix_a": live["transition_matrix"], "vector_x": live["vectors"]["counts"]},
        )
        assert r4.status_code == 200 and r4.json()["rank_nullity_verified"] is True

        r5 = client.post(
            "/api/math/linear-systems",
            json={"matrix_a": live["linear_system"]["A"], "vector_b": live["linear_system"]["b"]},
        )
        assert r5.status_code == 200
        assert all(m["converged"] for m in r5.json()["methods"])

        r6 = client.post("/api/math/eigen", json={"matrix_a": live["transition_matrix"]})
        assert r6.status_code == 200
        assert r6.json()["dominant_pattern"]["is_column_stochastic"] is True
