import { api } from "/static/js/api.js";
import { drawBarChart, drawLineChart } from "/static/js/charts.js";

const MODULE_TABS = [
  { id: "m1", label: "M1: Vectors & Fields" },
  { id: "m2", label: "M2: Vector Spaces" },
  { id: "m3", label: "M3: Matrices & Inv" },
  { id: "m4", label: "M4: Rank-Nullity" },
  { id: "m5", label: "M5: Linear Systems" },
  { id: "m6", label: "M6: Eigenvalues" },
  { id: "m7", label: "M7: Theory Eq I" },
  { id: "m8", label: "M8: Theory Eq II" },
  { id: "m9", label: "M9: Reciprocal Eq" },
  { id: "m10", label: "M10: SVD" },
];

function parseMatrixText(text) {
  return text
    .trim()
    .split(/\n+/)
    .map((line) =>
      line
        .trim()
        .split(/[\s,;]+/)
        .filter(Boolean)
        .map(Number)
    )
    .filter((r) => r.length > 0);
}

function parseVectorText(text) {
  return text
    .trim()
    .split(/[\s,;]+/)
    .filter(Boolean)
    .map(Number);
}

function formatMatrix(mat) {
  if (!mat) return "";
  return mat.map((r) => r.map((x) => (Number.isFinite(x) ? Number(x.toFixed(4)) : x)).join(", ")).join("\n");
}

function esc(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

export class MathLabController {
  constructor(containerEl) {
    this.container = containerEl;
    this.activeTab = "m1";
    this.liveCache = null;
    this._renderShell();
  }

  async refreshLiveInputs() {
    this.liveCache = await api.mathLiveInputs();
    return this.liveCache;
  }

  _renderShell() {
    this.container.innerHTML = `
      <div class="math-tabs" id="mathTabsBar">
        ${MODULE_TABS.map(
          (t) => `<button class="math-tab ${t.id === this.activeTab ? "active" : ""}" data-tab="${t.id}">${t.label}</button>`
        ).join("")}
      </div>
      <div class="math-body" id="mathTabBody"></div>
    `;
    this.container.querySelectorAll(".math-tab").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.activeTab = btn.dataset.tab;
        this.container.querySelectorAll(".math-tab").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        this._renderActiveModule();
      });
    });
    this._renderActiveModule();
  }

  async _renderActiveModule() {
    const body = document.getElementById("mathTabBody");
    const t = this.activeTab;

    if (t === "m1") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <div class="panel-header"><h3>Module 1 — Vectors &amp; Real Field Operations</h3><button class="btn btn-sm btn-secondary" id="m1LoadLive">Load Live Traffic Vectors</button></div>
            <div class="form-grid">
              <label>Vector u (Counts [N,S,E,W])<input id="m1VecA" value="20, 15, 30, 10" /></label>
              <label>Vector v (Waits/Demand)<input id="m1VecB" value="8, 12, 18, 6" /></label>
              <label>Scalar &alpha;<input id="m1Alpha" type="number" step="0.5" value="1.5" /></label>
              <label>Scalar &beta;<input id="m1Beta" type="number" step="0.5" value="0.5" /></label>
            </div>
            <button class="btn btn-primary" id="m1RunBtn">Compute Vector Analysis</button>
            <canvas id="m1Chart" width="520" height="230"></canvas>
          </div>
          <div class="panel"><h3>Results &amp; Field Axiom Verification</h3><pre class="code-box tall" id="m1Out">Click Compute to run Module 1.</pre></div>
        </div>`;
      document.getElementById("m1LoadLive").onclick = async () => {
        const live = await this.refreshLiveInputs();
        document.getElementById("m1VecA").value = live.vectors.counts.join(", ");
        document.getElementById("m1VecB").value = live.vectors.waits.map((x) => x.toFixed(2)).join(", ");
      };
      document.getElementById("m1RunBtn").onclick = async () => {
        const out = document.getElementById("m1Out");
        try {
          const u = parseVectorText(document.getElementById("m1VecA").value);
          const v = parseVectorText(document.getElementById("m1VecB").value);
          const res = await api.mathVector({
            vector_a: u,
            vector_b: v,
            scalar_alpha: Number(document.getElementById("m1Alpha").value),
            scalar_beta: Number(document.getElementById("m1Beta").value),
            labels: u.length === 4 ? ["North", "South", "East", "West"] : undefined,
          });
          out.textContent = JSON.stringify(res, null, 2);
          drawBarChart(document.getElementById("m1Chart"), "Traffic Vector Comparison (u, v, u+v)", res.labels, [
            { label: "u", color: "#38bdf8", data: res.inputs.u },
            { label: "v", color: "#f59e0b", data: res.inputs.v },
            { label: "u+v", color: "#22c55e", data: res.results.addition_u_plus_v },
          ]);
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m2") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <div class="panel-header"><h3>Module 2 — Vector Spaces, Basis &amp; Dimension</h3><button class="btn btn-sm btn-secondary" id="m2LoadLive">Load Live Feature Matrix</button></div>
            <label class="ctrl-label">Feature Matrix (rows = approaches, cols = [count, speed, wait, density])
              <textarea class="matrix-input" id="m2Mat" rows="5">10, 12.0, 3.0, 20.0\n15, 9.5, 6.0, 30.0\n8, 13.0, 1.5, 16.0\n20, 7.0, 11.0, 40.0</textarea>
            </label>
            <label class="ctrl-label">Feature Names<input id="m2Names" value="vehicle_count, avg_speed, waiting_time, density" /></label>
            <label class="ctrl-label">Optional Target Vector in Span<input id="m2Target" value="10, 15, 8, 20" /></label>
            <button class="btn btn-primary" id="m2RunBtn">Analyze Vector Space</button>
          </div>
          <div class="panel"><h3>Rank, Basis, Independence &amp; Subspace Output</h3><pre class="code-box tall" id="m2Out">Click Analyze to compute RREF, rank, basis, and redundant features.</pre></div>
        </div>`;
      document.getElementById("m2LoadLive").onclick = async () => {
        const live = await this.refreshLiveInputs();
        document.getElementById("m2Mat").value = formatMatrix(live.feature_matrix);
        document.getElementById("m2Names").value = live.feature_names.join(", ");
        document.getElementById("m2Target").value = live.vectors.counts.join(", ");
      };
      document.getElementById("m2RunBtn").onclick = async () => {
        const out = document.getElementById("m2Out");
        try {
          const tVal = document.getElementById("m2Target").value.trim();
          const res = await api.mathVectorSpace({
            feature_vectors: parseMatrixText(document.getElementById("m2Mat").value),
            feature_names: document.getElementById("m2Names").value.split(",").map((s) => s.trim()).filter(Boolean),
            target_vector: tVal ? parseVectorText(tVal) : null,
          });
          out.textContent = JSON.stringify(res, null, 2);
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m3") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <div class="panel-header"><h3>Module 3 — Matrices, Determinants &amp; Inverses</h3><button class="btn btn-sm btn-secondary" id="m3LoadLive">Load Live Network Flow Matrix</button></div>
            <label class="ctrl-label">Matrix A<textarea class="matrix-input" id="m3MatA" rows="4">4, 1, 0, 0\n1, 5, 1, 0\n0, 1, 4, 1\n0, 0, 1, 3</textarea></label>
            <label class="ctrl-label">Matrix B (Optional for A+B, A*B)<textarea class="matrix-input" id="m3MatB" rows="4">1, 0, 0, 0\n0, 1, 0, 0\n0, 0, 1, 0\n0, 0, 0, 1</textarea></label>
            <button class="btn btn-primary" id="m3RunBtn">Run Matrix Operations</button>
          </div>
          <div class="panel"><h3>Cofactor/Row-Op Determinant, Adjoint &amp; Gauss-Jordan Inverse</h3><pre class="code-box tall" id="m3Out">Click Run to compare manual determinants and inverses against NumPy.</pre></div>
        </div>`;
      document.getElementById("m3LoadLive").onclick = async () => {
        const live = await this.refreshLiveInputs();
        const m = live.network_flow_matrix || live.flow_matrix;
        document.getElementById("m3MatA").value = formatMatrix(m);
      };
      document.getElementById("m3RunBtn").onclick = async () => {
        const out = document.getElementById("m3Out");
        try {
          const bTxt = document.getElementById("m3MatB").value.trim();
          const res = await api.mathMatrix({
            matrix_a: parseMatrixText(document.getElementById("m3MatA").value),
            matrix_b: bTxt ? parseMatrixText(bTxt) : null,
          });
          out.textContent = JSON.stringify(res, null, 2);
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m4") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <div class="panel-header"><h3>Module 4 — Linear Transformations &amp; Rank-Nullity</h3><button class="btn btn-sm btn-secondary" id="m4LoadLive">Load Live Transition Matrix</button></div>
            <label class="ctrl-label">Transformation Matrix A<textarea class="matrix-input" id="m4MatA" rows="4">0.70, 0.00, 0.15, 0.15\n0.00, 0.70, 0.15, 0.15\n0.15, 0.15, 0.70, 0.00\n0.15, 0.15, 0.00, 0.70</textarea></label>
            <label class="ctrl-label">Traffic State Vector x<input id="m4VecX" value="12, 8, 15, 6" /></label>
            <button class="btn btn-primary" id="m4RunBtn">Compute T(x) = Ax &amp; Rank-Nullity</button>
          </div>
          <div class="panel"><h3>Range, Null Space &amp; Rank-Nullity Theorem Verification</h3><pre class="code-box tall" id="m4Out">Click Compute to evaluate transformation, nullity, and kernel residuals.</pre></div>
        </div>`;
      document.getElementById("m4LoadLive").onclick = async () => {
        const live = await this.refreshLiveInputs();
        document.getElementById("m4MatA").value = formatMatrix(live.network_transition_matrix || live.transition_matrix);
        document.getElementById("m4VecX").value = live.vectors.counts.join(", ");
      };
      document.getElementById("m4RunBtn").onclick = async () => {
        const out = document.getElementById("m4Out");
        try {
          const res = await api.mathTransform({
            matrix_a: parseMatrixText(document.getElementById("m4MatA").value),
            vector_x: parseVectorText(document.getElementById("m4VecX").value),
          });
          out.textContent = JSON.stringify(res, null, 2);
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m5") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <div class="panel-header"><h3>Module 5 — Systems of Linear Equations (Direct &amp; Iterative)</h3><button class="btn btn-sm btn-secondary" id="m5LoadLive">Load Live Demand System</button></div>
            <label class="ctrl-label">Coefficient Matrix A<textarea class="matrix-input" id="m5MatA" rows="4">10, -1, 2, 0\n-1, 11, -1, 3\n2, -1, 10, -1\n0, 3, -1, 8</textarea></label>
            <label class="ctrl-label">Right-Hand Side Vector b<input id="m5VecB" value="6, 25, -11, 15" /></label>
            <div class="form-grid">
              <label>Max Iterations<input id="m5MaxIter" type="number" value="500" /></label>
              <label>Tolerance<input id="m5Tol" type="number" step="1e-8" value="1e-8" /></label>
            </div>
            <button class="btn btn-primary" id="m5RunBtn">Compare All 5 Numerical Solvers</button>
          </div>
          <div class="panel">
            <h3>Solver Benchmark Comparison</h3>
            <div id="m5TableWrap" class="table-wrap"></div>
            <pre class="code-box compact" id="m5Out">Click Compare to run Gaussian, Gauss-Jordan, LU, Jacobi, and Gauss-Seidel.</pre>
          </div>
        </div>`;
      document.getElementById("m5LoadLive").onclick = async () => {
        const live = await this.refreshLiveInputs();
        document.getElementById("m5MatA").value = formatMatrix(live.linear_system.A);
        document.getElementById("m5VecB").value = live.linear_system.b.map((x) => x.toFixed(3)).join(", ");
      };
      document.getElementById("m5RunBtn").onclick = async () => {
        const out = document.getElementById("m5Out");
        const wrap = document.getElementById("m5TableWrap");
        try {
          const res = await api.mathLinearSystems({
            matrix_a: parseMatrixText(document.getElementById("m5MatA").value),
            vector_b: parseVectorText(document.getElementById("m5VecB").value),
            max_iter: Number(document.getElementById("m5MaxIter").value),
            tolerance: Number(document.getElementById("m5Tol").value),
          });
          wrap.innerHTML = `<table class="data-table"><thead><tr><th>Method</th><th>Status</th><th>Iter</th><th>Time (ms)</th><th>Residual</th><th>Err vs NumPy</th></tr></thead><tbody>
            ${res.methods
              .map(
                (m) => `<tr>
                  <td>${esc(m.method)}</td>
                  <td>${esc(m.status)}</td>
                  <td>${m.iterations ?? "-"}</td>
                  <td>${Number(m.execution_time_ms || 0).toFixed(4)}</td>
                  <td>${m.residual_norm != null ? m.residual_norm.toExponential(2) : "-"}</td>
                  <td>${m.error_vs_numpy != null ? m.error_vs_numpy.toExponential(2) : "-"}</td>
                </tr>`
              )
              .join("")}
          </tbody></table>`;
          out.textContent = JSON.stringify({ solution_numpy: res.numpy_reference_solution, is_homogeneous: res.is_homogeneous, homogeneous_basis: res.homogeneous_solution_basis }, null, 2);
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m6") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <div class="panel-header"><h3>Module 6 — Eigenvalues, Eigenvectors &amp; Diagonalization</h3><button class="btn btn-sm btn-secondary" id="m6LoadLive">Load Live Transition Matrix</button></div>
            <label class="ctrl-label">Square Matrix A<textarea class="matrix-input" id="m6MatA" rows="4">0.70, 0.00, 0.15, 0.15\n0.00, 0.70, 0.15, 0.15\n0.15, 0.15, 0.70, 0.00\n0.15, 0.15, 0.00, 0.70</textarea></label>
            <button class="btn btn-primary" id="m6RunBtn">Compute Eigenvalues &amp; Diagonalization</button>
            <canvas id="m6Chart" width="520" height="220"></canvas>
          </div>
          <div class="panel"><h3>Spectrum, Eigenspaces &amp; Dominant Pattern</h3><pre class="code-box tall" id="m6Out">Click Compute to run Faddeev-LeVerrier, QR, and eigenspace analysis.</pre></div>
        </div>`;
      document.getElementById("m6LoadLive").onclick = async () => {
        const live = await this.refreshLiveInputs();
        document.getElementById("m6MatA").value = formatMatrix(live.network_transition_matrix || live.transition_matrix);
      };
      document.getElementById("m6RunBtn").onclick = async () => {
        const out = document.getElementById("m6Out");
        try {
          const res = await api.mathEigen({ matrix_a: parseMatrixText(document.getElementById("m6MatA").value) });
          out.textContent = JSON.stringify(res, null, 2);
          drawBarChart(
            document.getElementById("m6Chart"),
            "Dominant Eigenvector Steady-State Weights",
            res.dominant_pattern.dominant_eigenvector.map((_, i) => `Comp ${i + 1}`),
            [{ label: "Dominant Eigenvector", color: "#38bdf8", data: res.dominant_pattern.dominant_eigenvector.map(Math.abs) }]
          );
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m7") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <h3>Module 7 — Theory of Equations I (Roots, Surds, Vieta, AP/GP/HP)</h3>
            <label class="ctrl-label">Polynomial Coefficients [a_n ... a_0] (e.g. 1, -12, 44, -48 for roots 2,4,6 in AP)<input id="m7Coeffs" value="1, -12, 44, -48" /></label>
            <div class="form-grid">
              <label>Build Progression Type<select id="m7ProgKind"><option value="AP">AP</option><option value="GP">GP</option><option value="HP">HP</option></select></label>
              <label>Start Term<input id="m7ProgStart" type="number" value="2" /></label>
              <label>Diff / Ratio<input id="m7ProgParam" type="number" value="2" /></label>
            </div>
            <label class="ctrl-label">Surd Rationalization (p + q&radic;d) / (r + s&radic;d) as p,q,r,s,d<input id="m7Surd" value="1, 1, 2, -1, 3" /></label>
            <button class="btn btn-primary" id="m7RunBtn">Analyze Polynomial &amp; Vieta</button>
            <canvas id="m7Chart" width="520" height="220"></canvas>
          </div>
          <div class="panel"><h3>Roots, Vieta Check, Symmetric Functions &amp; Progression</h3><pre class="code-box tall" id="m7Out">Click Analyze to inspect roots, Vieta ratios, and demand model curve.</pre></div>
        </div>`;
      document.getElementById("m7RunBtn").onclick = async () => {
        const out = document.getElementById("m7Out");
        try {
          const sv = parseVectorText(document.getElementById("m7Surd").value);
          const res = await api.mathPolynomial({
            mode: "theory1",
            coefficients: parseVectorText(document.getElementById("m7Coeffs").value),
            surd_query: sv.length === 5 ? { p: sv[0], q: sv[1], r: sv[2], s: sv[3], d: sv[4] } : null,
            progression_query: {
              kind: document.getElementById("m7ProgKind").value,
              start: Number(document.getElementById("m7ProgStart").value),
              param: Number(document.getElementById("m7ProgParam").value),
              count: 3,
            },
          });
          out.textContent = JSON.stringify(res, null, 2);
          drawLineChart(
            document.getElementById("m7Chart"),
            "Polynomial Curve P(x) (Hypothetical Demand Demonstration)",
            res.plot_samples.x.map((x) => x.toFixed(1)),
            [{ label: "P(x)", color: "#38bdf8", data: res.plot_samples.y }]
          );
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m8") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <h3>Module 8 — Theory of Equations II (Formation &amp; Transformations)</h3>
            <label class="ctrl-label">Original Polynomial Coefficients [a_n ... a_0]<input id="m8Coeffs" value="1, -6, 11, -6" /></label>
            <div class="form-grid">
              <label>Transformation<select id="m8Transform">
                <option value="shift">Shift Roots (y = x - h)</option>
                <option value="scale">Scale Roots (y = k x)</option>
                <option value="negate">Negate Roots (y = -x)</option>
                <option value="reciprocal">Reciprocal Roots (y = 1/x)</option>
                <option value="affine">Affine (y = k x - h)</option>
              </select></label>
              <label>Shift h<input id="m8H" type="number" step="0.5" value="2" /></label>
              <label>Scale k<input id="m8K" type="number" step="0.5" value="2" /></label>
            </div>
            <button class="btn btn-primary" id="m8RunBtn">Transform &amp; Verify</button>
            <canvas id="m8Chart" width="520" height="220"></canvas>
          </div>
          <div class="panel"><h3>Original vs Transformed Polynomial &amp; Roots</h3><pre class="code-box tall" id="m8Out">Click Transform to verify Horner shift/scaling/reciprocal root mappings.</pre></div>
        </div>`;
      document.getElementById("m8RunBtn").onclick = async () => {
        const out = document.getElementById("m8Out");
        try {
          const res = await api.mathPolynomial({
            mode: "theory2",
            coefficients: parseVectorText(document.getElementById("m8Coeffs").value),
            transformation: document.getElementById("m8Transform").value,
            param_h: Number(document.getElementById("m8H").value),
            param_k: Number(document.getElementById("m8K").value),
          });
          out.textContent = JSON.stringify(res, null, 2);
          drawLineChart(
            document.getElementById("m8Chart"),
            "Original P(x) vs Transformed Q(y)",
            res.comparison_plot.x.map((x) => x.toFixed(1)),
            [
              { label: "Original", color: "#38bdf8", data: res.comparison_plot.original_y },
              { label: "Transformed", color: "#22c55e", data: res.comparison_plot.transformed_y },
            ]
          );
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m9") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <h3>Module 9 — Reciprocal Equations Analyzer</h3>
            <label class="ctrl-label">Coefficients [a_n ... a_0] (e.g. 6, -35, 62, -35, 6)<input id="m9Coeffs" value="6, -35, 62, -35, 6" /></label>
            <div class="btn-row">
              <button class="btn btn-primary" id="m9RunBtn">Analyze Reciprocal Symmetry</button>
              <button class="btn btn-sm btn-secondary" id="m9Preset2">Load Odd Type I</button>
              <button class="btn btn-sm btn-secondary" id="m9Preset3">Load Non-Reciprocal</button>
            </div>
            <canvas id="m9Chart" width="520" height="220"></canvas>
          </div>
          <div class="panel"><h3>Classification, y = x + 1/x Reduction &amp; Root Verification</h3><pre class="code-box tall" id="m9Out">Click Analyze to check Type I/II symmetry and solve reduced equation.</pre></div>
        </div>`;
      document.getElementById("m9Preset2").onclick = () => { document.getElementById("m9Coeffs").value = "2, 9, 9, 2"; };
      document.getElementById("m9Preset3").onclick = () => { document.getElementById("m9Coeffs").value = "1, 2, 3, 4"; };
      document.getElementById("m9RunBtn").onclick = async () => {
        const out = document.getElementById("m9Out");
        try {
          const res = await api.mathReciprocal({ coefficients: parseVectorText(document.getElementById("m9Coeffs").value) });
          out.textContent = JSON.stringify(res, null, 2);
          drawLineChart(
            document.getElementById("m9Chart"),
            `Reciprocal Polynomial P(x) — ${res.classification}`,
            res.plot_samples.x.map((x) => x.toFixed(1)),
            [{ label: "P(x)", color: res.is_reciprocal ? "#22c55e" : "#f59e0b", data: res.plot_samples.y }]
          );
        } catch (e) { out.textContent = e.message; }
      };
      return;
    }

    if (t === "m10") {
      body.innerHTML = `
        <div class="panel-grid">
          <div class="panel">
            <h3>Module 10 — Singular Value Decomposition (SVD)</h3>
            <div class="form-grid">
              <label>Dataset Source<select id="m10Source"><option value="live">Live Simulation Telemetry</option><option value="custom">Custom Matrix Below</option></select></label>
              <label>Retained Rank k<input id="m10Rank" type="number" min="1" max="8" value="2" /></label>
            </div>
            <label class="checkbox-row"><input type="checkbox" id="m10Center" checked /><span>Mean-center feature columns before SVD</span></label>
            <label class="ctrl-label">Custom Data Matrix (used only when Source = Custom)<textarea class="matrix-input" id="m10Mat" rows="4">10, 8, 14, 7\n14, 11, 18, 9\n22, 16, 26, 14\n12, 9, 15, 8</textarea></label>
            <button class="btn btn-primary" id="m10RunBtn">Compute SVD &amp; Low-Rank Reconstruction</button>
            <canvas id="m10Chart" width="520" height="220"></canvas>
          </div>
          <div class="panel"><h3>Singular Values, Energy Retention &amp; Dominant Patterns</h3><pre class="code-box tall" id="m10Out">Click Compute SVD to decompose live simulation telemetry A = U Σ V^T.</pre></div>
        </div>`;
      document.getElementById("m10RunBtn").onclick = async () => {
        const out = document.getElementById("m10Out");
        try {
          const source = document.getElementById("m10Source").value;
          const res = await api.mathSvd({
            source,
            rank_k: Number(document.getElementById("m10Rank").value),
            center_columns: document.getElementById("m10Center").checked,
            matrix_a: source === "custom" ? parseMatrixText(document.getElementById("m10Mat").value) : null,
          });
          out.textContent = JSON.stringify(res, null, 2);
          drawBarChart(
            document.getElementById("m10Chart"),
            `Singular Values & Energy (${res.retained_energy_percent.toFixed(1)}% retained at k=${res.selected_rank_k})`,
            res.singular_values.map((_, i) => `σ${i + 1}`),
            [{ label: "Singular Value", color: "#a78bfa", data: res.singular_values }]
          );
        } catch (e) { out.textContent = e.message; }
      };
    }
  }
}
