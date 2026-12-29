# Intelligent Traffic Flow Optimization System (2D)

An interactive 2D Intelligent Transportation Management System combining a **C++17 microscopic traffic simulation engine**, a **Python mathematical & optimization engine** implementing all 10 Linear Algebra and Theory of Equations syllabus modules, a **FastAPI + SQLite backend**, and an **HTML5 Canvas frontend**.

## Architecture

- **C++17 Simulation Engine (`cpp_engine/`)**:
  - Independent classes: `Vehicle`, `Lane`, `Road`, `TrafficSignal`, `Intersection`, `TrafficNetwork`, `TrafficMetrics`, `TrafficSimulator`.
  - Physics & rules: IDM-inspired car-following, safe stopping at Red/Yellow lights, anti-overlap & anti-gridlock checks, quadratic Bezier turning paths, safe clearance intervals (`YELLOW` + `ALL_RED`), non-conflicting Emergency Vehicle preemption, and continuous multi-intersection vehicle propagation.
  - IPC: persistent `traffic_sim.exe --interactive` JSON-lines subprocess bridge managed by FastAPI.
- **Python Mathematical & Optimization Engine (`math_engine/`)**:
  - **Module 1 (`module1_vectors.py`)**: Scalars, real-field axiom verification, traffic count/speed/wait/density vectors, vector addition, scalar multiplication, dot product, norm, normalization, cosine angle.
  - **Module 2 (`module2_vector_spaces.py`)**: Manual RREF, linear combinations, linear independence, basis extraction, numerical rank & dimension, span membership, subspace verification, redundant feature detection.
  - **Module 3 (`module3_matrices.py`)**: Matrix addition/multiplication/transpose, cofactor & row-operation determinants, adjoint & Gauss-Jordan inverses, singularity detection, NumPy verification.
  - **Module 4 (`module4_transformations.py`)**: Grounded traffic transition transformation $y = Ax$, manual null space & range bases, Rank-Nullity Theorem verification ($\text{rank} + \text{nullity} = n$).
  - **Module 5 (`module5_linear_systems.py`)**: Manual Gaussian elimination with partial pivoting, Gauss-Jordan elimination, Doolittle $PA = LU$ decomposition, Jacobi iteration, Gauss-Seidel iteration, convergence/spectral-radius diagnostics, homogeneous solution basis.
  - **Module 6 (`module6_eigen.py`)**: Faddeev-LeVerrier characteristic polynomial, manual QR iteration, eigenspaces via RREF null space, diagonalization $A = P D P^{-1}$, dominant pattern steady-state analysis.
  - **Module 7 (`module7_theory_eq_1.py`)**: Polynomial roots (exact quadratic surds + Durand-Kerner), surd rationalization, Vieta verification, Newton power-sum symmetric functions, AP/GP/HP root detection and construction.
  - **Module 8 (`module8_theory_eq_2.py`)**: Formation of equations with complex-conjugate completion, negation, reciprocal, Horner synthetic-division shifting, scaling, and affine transformations.
  - **Module 9 (`module9_reciprocal.py`)**: Type I & Type II reciprocal classification, synthetic division of forced $\pm 1$ roots, $y = x + 1/x$ Chebyshev reduction, root residual & pair verification.
  - **Module 10 (`module10_svd.py`)**: $A = U \Sigma V^T$ decomposition on live simulation telemetry matrices, rank-$k$ low-rank reconstruction, Frobenius error, energy retention, storage ratio, dominant traffic modes.
  - **Optimizer (`optimizer.py`)**: Webster optimal cycle calculation + coupled green-split system solved via Gaussian elimination with `min_green`, `max_green`, pedestrian crossing floor, and clearance constraints.
- **Backend & Persistence (`backend/`)**: FastAPI REST API + SQLite (`data/traffic.db`).
- **Frontend (`frontend/`)**: HTML5/CSS3/ES6+ Canvas simulation viewport, live analytics charts, intersection inspector, paired Fixed vs. Adaptive comparison tool, and 10-module Mathematical Laboratory.

## Prerequisites & Setup

- MSYS2 UCRT64 `g++` (C++17)
- Python 3.14 virtual environment (`.venv`) with dependencies in `requirements.txt`

## Build, Test & Run

1. **Compile the C++17 simulation engine and C++ unit tests:**
   ```powershell
   .\build.ps1
   ```
2. **Run all C++ and Python verification tests:**
   ```powershell
   .\cpp_engine\build\test_cpp.exe
   .\.venv\Scripts\python.exe -m pytest -v tests
   ```
3. **Start the application server:**
   ```powershell
   .\run.ps1
   ```
   Then open `http://127.0.0.1:8000` in your browser.
