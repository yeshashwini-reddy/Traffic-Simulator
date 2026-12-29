import { api } from "/static/js/api.js";
import { TrafficCanvasRenderer } from "/static/js/canvas_sim.js";
import { drawBarChart, drawLineChart } from "/static/js/charts.js";

const VIEW_TITLES = {
  overview: ["Overview Dashboard", "Real-time traffic control, queue relief, and adaptive signal allocation"],
  simulation: ["Live Traffic Simulation", "2D microscopic traffic physics & signal control powered by C++17"],
  intersections: ["Intersection Management", "Junction queues, turning flows, and phase split controls"],
  analytics: ["Traffic Analytics", "Real-time directional density, delay, flow, and before/after charts"],
  optimization: ["Signal Optimization", "Demand-weighted cycle optimization and Fixed vs. Adaptive benchmark"],
  settings: ["Settings", "Safety constraints, clearance timings, and theme preferences"],
};

const appState = {
  simState: null,
  isPlaying: false,
  speedMultiplier: 1.0,
  tickTimer: null,
  tickInFlight: false,
  renderer: null,
  selectedVehicleId: null,
  selectedIntersectionId: "INT-0",
  lastPreview: null,
};

function switchView(target) {
  const buttons = document.querySelectorAll(".nav-item");
  buttons.forEach((b) => b.classList.toggle("active", b.dataset.view === target));
  document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
  const viewEl = document.getElementById(`view-${target}`);
  if (viewEl) viewEl.classList.add("active");
  const [title, sub] = VIEW_TITLES[target] || [target, ""];
  document.getElementById("pageTitle").textContent = title;
  document.getElementById("pageSubtitle").textContent = sub;
}

function setupNavigation() {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const target = btn.dataset.view;
      switchView(target);
      if (target === "simulation" && appState.renderer && appState.simState) {
        appState.renderer.render(appState.simState);
      } else if (target === "intersections") {
        await refreshIntersectionsView();
      } else if (target === "analytics") {
        await refreshAnalyticsView();
      } else if (target === "optimization") {
        await refreshOptimizationPreview();
      }
    });
  });
}

function setupThemeToggle() {
  document.getElementById("themeToggleBtn").addEventListener("click", () => {
    const html = document.documentElement;
    const next = html.getAttribute("data-theme") === "dark" ? "light" : "dark";
    html.setAttribute("data-theme", next);
  });
}

function congestionBadge(status) {
  const s = (status || "Low").toLowerCase();
  if (s === "severe") return `<span class="badge-pill badge-sev">Severe</span>`;
  if (s === "high") return `<span class="badge-pill badge-high">High</span>`;
  if (s === "moderate") return `<span class="badge-pill badge-mod">Moderate</span>`;
  return `<span class="badge-pill badge-low">Low</span>`;
}

function updateOverviewDirectionalTable(state) {
  const wrap = document.getElementById("overviewDirTableWrap");
  if (!wrap || !state) return;
  const m = state.metrics || {};
  const dirs = [
    { name: "North", cls: "dir-n" },
    { name: "South", cls: "dir-s" },
    { name: "East", cls: "dir-e" },
    { name: "West", cls: "dir-w" },
  ];
  const counts = m.direction_counts || [0, 0, 0, 0];
  const queues = m.direction_queues || [0, 0, 0, 0];
  const speeds = m.direction_speeds || [0, 0, 0, 0];
  const waits = m.direction_waits || [0, 0, 0, 0];
  const dens = m.direction_densities || [0, 0, 0, 0];

  wrap.innerHTML = `<table class="data-table">
    <thead><tr><th>Approach</th><th>Vehicles</th><th>Queued</th><th>Avg Speed</th><th>Avg Wait</th><th>Occupancy</th></tr></thead>
    <tbody>
      ${dirs
        .map((d, i) => {
          const pct = Math.max(0, Math.min(100, Number(dens[i] || 0)));
          return `<tr>
            <td><span class="dir-chip"><i class="dir-dot ${d.cls}"></i>${d.name}</span></td>
            <td>${counts[i]}</td>
            <td>${queues[i]}</td>
            <td>${Number(speeds[i]).toFixed(1)} m/s</td>
            <td>${Number(waits[i]).toFixed(1)} s</td>
            <td>
              <span class="mini-bar-track"><span class="mini-bar-fill" style="width:${pct.toFixed(0)}%"></span></span>
              ${pct.toFixed(1)}%
            </td>
          </tr>`;
        })
        .join("")}
    </tbody>
  </table>`;
}

function updateOverviewSplitAndPreview(state, previewData = null) {
  const inter = (state?.intersections || [])[0];
  if (!inter || !inter.signal) return;
  const sig = inter.signal;
  const ns = Number(sig.ns_green || 24);
  const ew = Number(sig.ew_green || 24);
  const tot = Math.max(1, ns + ew);

  document.getElementById("overviewSplitNs").style.width = `${((ns / tot) * 100).toFixed(1)}%`;
  document.getElementById("overviewSplitNs").textContent = `N-S: ${ns.toFixed(1)}s`;
  document.getElementById("overviewSplitEw").style.width = `${((ew / tot) * 100).toFixed(1)}%`;
  document.getElementById("overviewSplitEw").textContent = `E-W: ${ew.toFixed(1)}s`;
  document.getElementById("overviewOptCycleBadge").textContent = `Cycle: ${Number(sig.cycle_duration || ns + ew + 10).toFixed(1)} s (${state.adaptive_mode ? "Adaptive" : "Fixed"})`;

  const rec = previewData?.recommendations?.[0];
  const pillsEl = document.getElementById("overviewSolverPills");
  if (rec) {
    pillsEl.innerHTML = `
      <div class="stat-pill-card"><div class="pk">N-S Demand Ratio</div><div class="pv" style="color:var(--azure)">${rec.critical_flow_ratios.y_ns}</div></div>
      <div class="stat-pill-card"><div class="pk">E-W Demand Ratio</div><div class="pv" style="color:var(--gold)">${rec.critical_flow_ratios.y_ew}</div></div>
      <div class="stat-pill-card"><div class="pk">Recommended Split</div><div class="pv" style="color:var(--emerald)">${rec.ns_green}s / ${rec.ew_green}s</div></div>
    `;
  } else {
    pillsEl.innerHTML = `
      <div class="stat-pill-card"><div class="pk">Active Phase</div><div class="pv" style="color:var(--emerald)">${sig.phase}</div></div>
      <div class="stat-pill-card"><div class="pk">Phase Remaining</div><div class="pv" style="color:var(--gold)">${Number(sig.remaining || 0).toFixed(1)}s</div></div>
      <div class="stat-pill-card"><div class="pk">Throughput</div><div class="pv" style="color:var(--teal)">${state.metrics?.throughput ?? 0}</div></div>
    `;
  }
}

function updatePhaseTimelineBar(state) {
  const inter =
    (state.intersections || []).find((x) => x.id === appState.selectedIntersectionId) ||
    (state.intersections || [])[0];
  if (!inter || !inter.signal) return;
  const sig = inter.signal;
  const dur = Math.max(0.5, Number(sig.duration || 24));
  const elapsed = Math.max(0, Math.min(dur, Number(sig.elapsed || 0)));
  const pct = (elapsed / dur) * 100;

  document.getElementById("simPhaseLabel").textContent = `${inter.id}: ${sig.phase}${sig.emergency_active ? " (EMERGENCY)" : ""}`;
  document.getElementById("simPhaseRemaining").textContent = `${Number(sig.remaining || 0).toFixed(1)} s / ${dur.toFixed(0)} s`;
  document.getElementById("simPhaseFill").style.width = `${pct.toFixed(1)}%`;

  const ns = Number(sig.ns_green || 24);
  const ew = Number(sig.ew_green || 24);
  const tot = Math.max(1, ns + ew);
  document.getElementById("simSplitNs").style.width = `${((ns / tot) * 100).toFixed(1)}%`;
  document.getElementById("simSplitNs").textContent = `N-S Green: ${ns.toFixed(1)}s`;
  document.getElementById("simSplitEw").style.width = `${((ew / tot) * 100).toFixed(1)}%`;
  document.getElementById("simSplitEw").textContent = `E-W Green: ${ew.toFixed(1)}s`;
}

function updateInspector(state) {
  const box = document.getElementById("simInspectorBox");
  if (!box || !state) return;
  if (appState.selectedVehicleId != null) {
    const v = (state.vehicles || []).find((x) => x.id === appState.selectedVehicleId);
    if (v) {
      box.innerHTML = `
        <div class="insp-item span-2"><span class="ik">Vehicle #${v.id}</span><strong class="iv" style="color:var(--gold)">${v.type.toUpperCase()} · ${v.state.toUpperCase()}</strong></div>
        <div class="insp-item"><div class="ik">Direction</div><div class="iv">${v.direction} &rarr; ${v.turn_intent}</div></div>
        <div class="insp-item"><div class="ik">Speed</div><div class="iv" style="color:var(--teal-bright)">${Number(v.speed).toFixed(1)} m/s</div></div>
        <div class="insp-item"><div class="ik">Wait Time</div><div class="iv" style="color:var(--gold)">${Number(v.waiting_time).toFixed(1)} s</div></div>
        <div class="insp-item"><div class="ik">Stops / Lane</div><div class="iv">${v.stops} / L${v.lane + 1}</div></div>
      `;
      return;
    }
  }
  const inter =
    (state.intersections || []).find((x) => x.id === appState.selectedIntersectionId) ||
    (state.intersections || [])[0];
  if (inter) {
    box.innerHTML = `
      <div class="insp-item span-2"><span class="ik">Junction ${inter.id}</span><strong class="iv" style="color:var(--emerald-bright)">${inter.phase}</strong></div>
      <div class="insp-item"><div class="ik">N-S / E-W</div><div class="iv" style="color:var(--gold)">${inter.signal?.ns_green ?? 24}s / ${inter.signal?.ew_green ?? 24}s</div></div>
      <div class="insp-item"><div class="ik">Remaining</div><div class="iv">${Number(inter.signal?.remaining || 0).toFixed(1)} s</div></div>
      <div class="insp-item"><div class="ik">Vehicles / Queue</div><div class="iv" style="color:var(--azure-bright)">${inter.vehicle_count} / ${inter.queue_length}</div></div>
      <div class="insp-item"><div class="ik">Avg Wait / Load</div><div class="iv">${Number(inter.avg_waiting_time || 0).toFixed(1)}s · ${Number(inter.density || 0).toFixed(0)}%</div></div>
    `;
  }
}

function updateStateUI(state) {
  if (!state) return;
  appState.simState = state;
  const m = state.metrics || {};
  document.getElementById("topSimTime").textContent = `${Number(state.sim_time || 0).toFixed(1)} s`;
  document.getElementById("topScenario").textContent = state.scenario || "normal";
  document.getElementById("topCongestion").innerHTML = congestionBadge(m.congestion_status);

  document.getElementById("kpiTotalVehicles").textContent = m.total_vehicles ?? 0;
  document.getElementById("kpiIntersections").textContent = m.active_intersections ?? 0;
  document.getElementById("kpiAvgSpeed").textContent = `${Number(m.avg_speed || 0).toFixed(1)} m/s`;
  document.getElementById("kpiAvgWait").textContent = `${Number(m.avg_waiting_time || 0).toFixed(1)} s`;
  document.getElementById("kpiWaitingVehicles").textContent = m.waiting_vehicles ?? 0;
  document.getElementById("kpiDensity").textContent = `${Number(m.traffic_density || 0).toFixed(1)} %`;
  document.getElementById("kpiCongestion").innerHTML = congestionBadge(m.congestion_status);
  document.getElementById("kpiSignalStatus").textContent =
    (state.intersections && state.intersections[0] && state.intersections[0].phase) || "Standby";

  document.getElementById("adaptiveToggle").checked = Boolean(state.adaptive_mode);
  if (state.scenario) {
    document.getElementById("scenarioSelect").value = state.scenario;
  }

  const modeTag = document.getElementById("simModeTag");
  if (modeTag) {
    modeTag.textContent = state.adaptive_mode ? "ADAPTIVE GOLD" : "FIXED";
    modeTag.classList.toggle("is-adaptive", Boolean(state.adaptive_mode));
  }
  const miniStats = document.getElementById("simMiniStats");
  if (miniStats) {
    miniStats.innerHTML = `
      <span class="mini-stat-pill">Vehicles: <strong>${m.total_vehicles ?? 0}</strong></span>
      <span class="mini-stat-pill">Speed: <strong>${Number(m.avg_speed || 0).toFixed(1)} m/s</strong></span>
      <span class="mini-stat-pill">Wait: <strong>${Number(m.avg_waiting_time || 0).toFixed(1)} s</strong></span>
      <span class="mini-stat-pill">Exits: <strong>${m.throughput ?? 0}</strong></span>
    `;
  }

  updateOverviewDirectionalTable(state);
  updateOverviewSplitAndPreview(state, appState.lastPreview);
  updatePhaseTimelineBar(state);
  if (appState.renderer) {
    appState.renderer.render(state);
  }
  updateInspector(state);
}

async function refreshIntersectionsView() {
  const data = await api.intersections();
  const sel = document.getElementById("interSelect");
  const list = data.intersections || [];
  const prev = sel.value;
  sel.innerHTML = list.map((i) => `<option value="${i.id}">${i.id}</option>`).join("");
  if (list.some((i) => i.id === prev)) sel.value = prev;
  else if (list.length > 0) sel.value = list[0].id;

  const renderSelected = () => {
    const inter = list.find((i) => i.id === sel.value) || list[0];
    if (!inter) return;
    appState.selectedIntersectionId = inter.id;
    const ns = Number(inter.signal?.ns_green ?? 24);
    const ew = Number(inter.signal?.ew_green ?? 24);
    document.getElementById("interNsGreen").value = ns;
    document.getElementById("interEwGreen").value = ew;

    const tot = Math.max(1, ns + ew);
    document.getElementById("interSplitNs").style.width = `${((ns / tot) * 100).toFixed(1)}%`;
    document.getElementById("interSplitNs").textContent = `N-S Green: ${ns.toFixed(1)}s`;
    document.getElementById("interSplitEw").style.width = `${((ew / tot) * 100).toFixed(1)}%`;
    document.getElementById("interSplitEw").textContent = `E-W Green: ${ew.toFixed(1)}s`;

    document.getElementById("interKpiGrid").innerHTML = `
      <div class="kpi-card kpi-gold"><div class="kpi-label">Intersection</div><div class="kpi-value">${inter.id}</div></div>
      <div class="kpi-card kpi-emerald"><div class="kpi-label">Active Phase</div><div class="kpi-value">${inter.phase}</div></div>
      <div class="kpi-card kpi-azure"><div class="kpi-label">Vehicles / Queue</div><div class="kpi-value">${inter.vehicle_count} / ${inter.queue_length}</div></div>
      <div class="kpi-card kpi-violet"><div class="kpi-label">Avg Wait / Density</div><div class="kpi-value">${Number(inter.avg_waiting_time).toFixed(1)}s / ${Number(inter.density).toFixed(1)}%</div></div>
    `;

    const dirs = inter.directions || {};
    const dotCls = { N: "dir-n", S: "dir-s", E: "dir-e", W: "dir-w" };
    document.getElementById("interDirTableWrap").innerHTML = `<table class="data-table">
      <thead><tr><th>Approach</th><th>Count</th><th>Queue</th><th>Avg Wait</th><th>Density</th><th>Arrivals</th><th>Departures</th><th>Downstream</th></tr></thead>
      <tbody>
        ${["N", "S", "E", "W"]
          .map((d) => {
            const x = dirs[d] || {};
            return `<tr>
              <td><span class="dir-chip"><i class="dir-dot ${dotCls[d]}"></i>${d}</span></td>
              <td>${x.count ?? 0}</td><td>${x.queue ?? 0}</td>
              <td>${Number(x.avg_wait || 0).toFixed(1)} s</td><td>${Number(x.density || 0).toFixed(1)} %</td>
              <td>${x.arrivals ?? 0}</td><td>${x.departures ?? 0}</td><td>${x.downstream || "Boundary"}</td>
            </tr>`;
          })
          .join("")}
      </tbody>
    </table>`;
  };

  sel.onchange = renderSelected;
  renderSelected();
}

async function refreshAnalyticsView() {
  const payload = await api.analyticsHistory();
  const s = payload.series || [];
  const pillsEl = document.getElementById("analyticsSummaryPills");
  if (s.length < 2) {
    pillsEl.innerHTML = `<div class="stat-pill-card"><div class="pk">Telemetry Samples</div><div class="pv" style="color:var(--gold)">${s.length} (Click Advance +10s)</div></div>`;
  } else {
    const sum = payload.summary;
    pillsEl.innerHTML = `
      <div class="stat-pill-card"><div class="pk">Samples</div><div class="pv" style="color:var(--azure)">${sum.samples}</div></div>
      <div class="stat-pill-card"><div class="pk">Mean Speed</div><div class="pv" style="color:var(--teal)">${sum.mean_avg_speed.toFixed(2)} m/s</div></div>
      <div class="stat-pill-card"><div class="pk">Mean Wait</div><div class="pv" style="color:var(--gold)">${sum.mean_avg_wait.toFixed(2)} s</div></div>
      <div class="stat-pill-card"><div class="pk">Peak Density</div><div class="pv" style="color:var(--violet)">${sum.peak_density.toFixed(1)} %</div></div>
      <div class="stat-pill-card"><div class="pk">Throughput</div><div class="pv" style="color:var(--emerald)">${sum.latest_throughput}</div></div>
    `;
  }

  const labels = s.map((x) => `${x.sim_time.toFixed(0)}s`);
  drawLineChart(document.getElementById("chartDensity"), "Traffic Density by Direction (%)", labels, [
    { label: "North", color: "#0ea5e9", data: s.map((x) => x.N_density) },
    { label: "South", color: "#14b8a6", data: s.map((x) => x.S_density) },
    { label: "East", color: "#fbbf24", data: s.map((x) => x.E_density) },
    { label: "West", color: "#a855f7", data: s.map((x) => x.W_density) },
  ], "%");

  const waits = payload.summary?.direction_mean_waits || { N: 0, S: 0, E: 0, W: 0 };
  drawBarChart(document.getElementById("chartWait"), "Mean Waiting Time by Direction (s)", ["N", "S", "E", "W"], [
    { label: "Avg Wait (s)", color: "#fbbf24", data: [waits.N, waits.S, waits.E, waits.W] },
  ], "s");

  drawLineChart(document.getElementById("chartFlow"), "Vehicle Flow (Spawned vs Exited)", labels, [
    { label: "Spawned", color: "#0ea5e9", data: s.map((x) => x.total_spawned) },
    { label: "Throughput", color: "#10b981", data: s.map((x) => x.throughput) },
  ]);

  drawLineChart(document.getElementById("chartQueue"), "Queue Lengths Over Time", labels, [
    { label: "N Queue", color: "#0ea5e9", data: s.map((x) => x.N_queue) },
    { label: "E Queue", color: "#fbbf24", data: s.map((x) => x.E_queue) },
    { label: "Max Queue", color: "#f43f5e", data: s.map((x) => x.max_queue_length) },
  ]);

  try {
    const optData = await api.optResults();
    const latestOpt = (optData.optimization_runs || [])[0];
    if (latestOpt) {
      const rec = (latestOpt.recommended_timings?.intersections || [])[0] || { ns_green: 24, ew_green: 24 };
      drawBarChart(document.getElementById("chartSignalTiming"), `Signal Timing Comparison (${latestOpt.scenario})`, ["N-S Green", "E-W Green"], [
        { label: "Fixed", color: "#fbbf24", data: [24, 24] },
        { label: "Adaptive", color: "#10b981", data: [rec.ns_green ?? 24, rec.ew_green ?? 24] },
      ], "s");
      const fm = latestOpt.fixed_metrics || {};
      const am = latestOpt.adaptive_metrics || {};
      drawBarChart(document.getElementById("chartBeforeAfter"), "Before vs After Optimization (Same Seed)", ["Avg Wait (s)", "Max Queue", "Throughput"], [
        { label: "Fixed", color: "#fbbf24", data: [fm.avg_waiting_time || 0, fm.max_queue_length || 0, fm.throughput || 0] },
        { label: "Adaptive", color: "#10b981", data: [am.avg_waiting_time || 0, am.max_queue_length || 0, am.throughput || 0] },
      ]);
    } else {
      const latestSnap = s[s.length - 1] || { ns_green: 24, ew_green: 24 };
      drawBarChart(document.getElementById("chartSignalTiming"), "Current Live Signal Timings (s)", ["N-S Green", "E-W Green"], [
        { label: "Active", color: "#fbbf24", data: [latestSnap.ns_green || 24, latestSnap.ew_green || 24] },
      ], "s");
      drawBarChart(document.getElementById("chartBeforeAfter"), "Before vs After (Run Paired Comparison)", [], []);
    }
  } catch {
    // Keep existing charts intact if optimization history has not been queried yet
  }
}

async function refreshOptimizationPreview() {
  const pillsEl = document.getElementById("optPreviewPills");
  try {
    const p = await api.optPreview();
    appState.lastPreview = p;
    if (appState.simState) updateOverviewSplitAndPreview(appState.simState, p);
    const rec = (p.recommendations || [])[0];
    if (!rec || !pillsEl) return;
    pillsEl.innerHTML = `
      <div class="stat-pill-card"><div class="pk">N-S Pressure (y)</div><div class="pv" style="color:var(--azure)">${rec.critical_flow_ratios.y_ns}</div></div>
      <div class="stat-pill-card"><div class="pk">E-W Pressure (y)</div><div class="pv" style="color:var(--gold)">${rec.critical_flow_ratios.y_ew}</div></div>
      <div class="stat-pill-card"><div class="pk">Webster Cycle</div><div class="pv" style="color:var(--violet)">${rec.cycle_duration} s</div></div>
      <div class="stat-pill-card"><div class="pk">Safe N-S Green</div><div class="pv" style="color:var(--teal)">${rec.ns_green} s</div></div>
      <div class="stat-pill-card"><div class="pk">Safe E-W Green</div><div class="pv" style="color:var(--emerald)">${rec.ew_green} s</div></div>
      <div class="stat-pill-card"><div class="pk">Safety Floor / Cap</div><div class="pv" style="color:var(--coral)">${rec.constraints_applied.effective_min_green}–${rec.constraints_applied.max_green}s</div></div>
    `;
  } catch {
    // Ignore transient errors during background refresh
  }
}

async function applyAdaptiveRecommendationNow() {
  const p = await api.optPreview();
  appState.lastPreview = p;
  for (const rec of p.recommendations || []) {
    await api.simTimings({
      intersection_id: rec.intersection_id,
      ns_green: rec.ns_green,
      ew_green: rec.ew_green,
    });
  }
  const st = await api.simAdaptive(true);
  updateStateUI(st);
  await refreshOptimizationPreview();
}

async function runOptimizationComparisonFlow() {
  const msg = document.getElementById("optStatusMsg");
  const impactEl = document.getElementById("optImpactBanner");
  msg.textContent = "Running paired simulations (Fixed vs Adaptive)...";
  try {
    const res = await api.optRun({
      scenario: document.getElementById("optScenario").value,
      seed: Number(document.getElementById("optSeed").value),
      duration_seconds: Number(document.getElementById("optDuration").value),
      fixed_ns_green: Number(document.getElementById("optFixedNs").value),
      fixed_ew_green: Number(document.getElementById("optFixedEw").value),
      density_scale: Number(document.getElementById("optDensity").value),
      apply_to_live: document.getElementById("optApplyLive").checked,
    });

    const f = res.fixed_metrics;
    const a = res.adaptive_metrics;
    const imp = res.improvements;
    const fmtPct = (v) => (v == null ? "N/A (0 baseline)" : `${v >= 0 ? "+" : ""}${v.toFixed(1)}%`);

    impactEl.innerHTML = `
      <div class="gold-impact-banner">
        <div class="impact-stat"><div class="impact-k">Wait Time Reduction</div><div class="impact-v">${fmtPct(imp.avg_waiting_time_pct)}</div></div>
        <div class="impact-stat"><div class="impact-k">Total Delay Reduction</div><div class="impact-v">${fmtPct(imp.total_delay_pct)}</div></div>
        <div class="impact-stat"><div class="impact-k">Peak Queue Reduction</div><div class="impact-v">${fmtPct(imp.max_queue_length_pct)}</div></div>
        <div class="impact-stat"><div class="impact-k">Stop Reduction</div><div class="impact-v">${fmtPct(imp.total_stops_pct)}</div></div>
      </div>
    `;

    document.getElementById("optResultsTableWrap").innerHTML = `
      <table class="data-table">
        <thead><tr><th>Metric</th><th>Fixed (${res.fixed_timings.ns_green}s / ${res.fixed_timings.ew_green}s)</th><th>Adaptive (${res.adaptive_final_timings.map((t) => `${t.intersection_id}: ${t.ns_green}s/${t.ew_green}s`).join(", ")})</th><th>Improvement</th></tr></thead>
        <tbody>
          <tr><td>Avg Waiting Time</td><td>${f.avg_waiting_time.toFixed(2)} s</td><td>${a.avg_waiting_time.toFixed(2)} s</td><td><strong>${fmtPct(imp.avg_waiting_time_pct)}</strong></td></tr>
          <tr><td>Total Delay</td><td>${f.total_delay.toFixed(1)} s</td><td>${a.total_delay.toFixed(1)} s</td><td><strong>${fmtPct(imp.total_delay_pct)}</strong></td></tr>
          <tr><td>Max Queue Length</td><td>${f.max_queue_length}</td><td>${a.max_queue_length}</td><td><strong>${fmtPct(imp.max_queue_length_pct)}</strong></td></tr>
          <tr><td>Throughput (Exited)</td><td>${f.throughput}</td><td>${a.throughput}</td><td><strong>${fmtPct(imp.throughput_pct)}</strong></td></tr>
          <tr><td>Total Vehicle Stops</td><td>${f.total_stops}</td><td>${a.total_stops}</td><td><strong>${fmtPct(imp.total_stops_pct)}</strong></td></tr>
        </tbody>
      </table>`;

    const labels = res.series.fixed.map((pt) => `${pt.sim_time.toFixed(0)}s`);
    drawLineChart(document.getElementById("optWaitChart"), "Average Waiting Time: Fixed vs Adaptive (s)", labels, [
      { label: "Fixed", color: "#f5b942", data: res.series.fixed.map((pt) => pt.avg_waiting_time) },
      { label: "Adaptive", color: "#22c55e", data: res.series.adaptive.map((pt) => pt.avg_waiting_time) },
    ], "s");

    drawBarChart(document.getElementById("optBarsChart"), "Fixed vs Adaptive Key Metrics", ["Avg Wait (s)", "Max Queue", "Throughput"], [
      { label: "Fixed", color: "#f5b942", data: [f.avg_waiting_time, f.max_queue_length, f.throughput] },
      { label: "Adaptive", color: "#22c55e", data: [a.avg_waiting_time, a.max_queue_length, a.throughput] },
    ]);

    msg.textContent = `Comparison #${res.run_id} completed on seed ${res.seed}.`;
    updateStateUI(await api.simState());
    await refreshOptimizationPreview();
  } catch (err) {
    msg.textContent = err.message;
  }
}

function startLoop() {
  if (appState.tickTimer) return;
  appState.isPlaying = true;
  document.getElementById("topSimBadge")?.classList.add("is-live");
  appState.tickTimer = setInterval(async () => {
    if (!appState.isPlaying || appState.tickInFlight) return;
    appState.tickInFlight = true;
    try {
      const steps = Math.max(1, Math.round(appState.speedMultiplier * 2));
      const state = await api.simStep(0.1, steps);
      updateStateUI(state);
    } catch {
      stopLoop();
    } finally {
      appState.tickInFlight = false;
    }
  }, 150);
}

function stopLoop() {
  appState.isPlaying = false;
  document.getElementById("topSimBadge")?.classList.remove("is-live");
  if (appState.tickTimer) {
    clearInterval(appState.tickTimer);
    appState.tickTimer = null;
  }
}

async function refreshHealth() {
  const dot = document.getElementById("engineStatusDot");
  const text = document.getElementById("engineStatusText");
  const diag = document.getElementById("healthDiagnostics");
  try {
    const h = await api.health();
    const cppOk = h.cpp_engine && h.cpp_engine.available;
    dot.className = `dot ${cppOk ? "ok" : "err"}`;
    text.textContent = cppOk ? "C++ Engine Connected" : "C++ Engine Offline";
    diag.innerHTML = `
      <div class="kv-row"><span>System Status</span><strong style="color:var(--emerald)">${h.status}</strong></div>
      <div class="kv-row"><span>C++17 Simulation Engine</span><strong style="color:var(--teal)">${cppOk ? h.cpp_engine.engine : "Unavailable"}</strong></div>
      <div class="kv-row"><span>Python Math Optimizer</span><strong style="color:var(--gold)">Python ${h.python_version}</strong></div>
      <div class="kv-row"><span>SQLite Storage</span><strong style="color:var(--violet)">${h.database.connected ? "Connected (" + h.database.table_count + " tables)" : "Disconnected"}</strong></div>
    `;
  } catch (err) {
    dot.className = "dot err";
    text.textContent = "Backend Unreachable";
    diag.innerHTML = `<div class="kv-row"><span>Error</span><strong>${err.message}</strong></div>`;
  }
}

async function loadSettings() {
  try {
    const s = await api.getSettings();
    document.getElementById("setCycleDuration").value = s.default_cycle_duration;
    document.getElementById("setMinGreen").value = s.min_green;
    document.getElementById("setMaxGreen").value = s.max_green;
    document.getElementById("setYellowDuration").value = s.yellow_duration;
    document.getElementById("setAllRedDuration").value = s.all_red_duration;
    document.getElementById("setPedMinGreen").value = s.pedestrian_min_green;
    document.getElementById("setIncludePed").checked = Boolean(s.include_pedestrian_constraint);
    document.getElementById("setSimDt").value = s.simulation_dt;
    document.getElementById("setTolerance").value = s.numerical_tolerance;
    if (s.theme) {
      document.documentElement.setAttribute("data-theme", s.theme);
    }
  } catch (err) {
    document.getElementById("settingsStatusMsg").textContent = err.message;
  }
}

async function init() {
  setupNavigation();
  setupThemeToggle();

  const canvas = document.getElementById("trafficCanvas");
  appState.renderer = new TrafficCanvasRenderer(
    canvas,
    (veh) => {
      appState.selectedVehicleId = veh ? veh.id : null;
      updateInspector(appState.simState);
    },
    (inter) => {
      appState.selectedVehicleId = null;
      if (inter) appState.selectedIntersectionId = inter.id;
      updateInspector(appState.simState);
    }
  );

  // Instant Concept Action Tiles on Overview Dashboard
  document.getElementById("demoUnevenFixBtn").addEventListener("click", async () => {
    switchView("simulation");
    updateStateUI(await api.simStart({ scenario: "uneven", density_scale: 1.4, adaptive_mode: true }));
    startLoop();
  });
  document.getElementById("demoEmergencyBtn").addEventListener("click", async () => {
    switchView("simulation");
    updateStateUI(await api.simStart({ scenario: "emergency", density_scale: 1.0, adaptive_mode: true }));
    await api.simSpawn({ direction: "E", vehicle_type: "emergency", turn_intent: "straight", intersection_id: "INT-0" });
    updateStateUI(await api.simState());
    startLoop();
  });
  document.getElementById("demoMultiNetBtn").addEventListener("click", async () => {
    switchView("simulation");
    updateStateUI(await api.simStart({ scenario: "multi_intersection", density_scale: 1.1, adaptive_mode: true }));
    startLoop();
  });
  document.getElementById("demoRunProofBtn").addEventListener("click", async () => {
    switchView("optimization");
    document.getElementById("optScenario").value = "uneven";
    document.getElementById("optDuration").value = "60";
    await runOptimizationComparisonFlow();
  });

  document.getElementById("refreshHealthBtn").addEventListener("click", refreshHealth);
  document.getElementById("quickStepBtn").addEventListener("click", async () => {
    updateStateUI(await api.simStep(0.1, 10));
    await refreshOptimizationPreview();
  });
  document.getElementById("overviewApplyOptBtn").addEventListener("click", applyAdaptiveRecommendationNow);

  // Live Simulation Controls
  document.getElementById("btnStartSim").addEventListener("click", async () => {
    const scenario = document.getElementById("scenarioSelect").value;
    const density_scale = Number(document.getElementById("densitySlider").value);
    const adaptive_mode = document.getElementById("adaptiveToggle").checked;
    updateStateUI(await api.simStart({ scenario, density_scale, adaptive_mode }));
    startLoop();
  });
  document.getElementById("btnPauseSim").addEventListener("click", async () => {
    stopLoop();
    updateStateUI(await api.simPause());
  });
  document.getElementById("btnResumeSim").addEventListener("click", async () => {
    updateStateUI(await api.simResume());
    startLoop();
  });
  document.getElementById("btnResetSim").addEventListener("click", async () => {
    stopLoop();
    updateStateUI(await api.simReset());
  });
  document.getElementById("scenarioSelect").addEventListener("change", async (e) => {
    const density_scale = Number(document.getElementById("densitySlider").value);
    updateStateUI(await api.simScenario({ scenario: e.target.value, density_scale }));
  });
  document.getElementById("simSpeedSlider").addEventListener("input", (e) => {
    appState.speedMultiplier = Number(e.target.value);
    document.getElementById("speedMultiplierLabel").textContent = `${appState.speedMultiplier.toFixed(1)}x`;
  });
  document.getElementById("densitySlider").addEventListener("input", async (e) => {
    const val = Number(e.target.value);
    document.getElementById("densityScaleLabel").textContent = `${val.toFixed(1)}x`;
    updateStateUI(await api.simDensity(val));
  });
  document.getElementById("adaptiveToggle").addEventListener("change", async (e) => {
    updateStateUI(await api.simAdaptive(e.target.checked));
  });
  document.getElementById("btnSignalAuto").addEventListener("click", async () => {
    updateStateUI(await api.simSignal({ intersection_id: appState.selectedIntersectionId, mode: "auto" }));
  });
  document.getElementById("btnSignalNS").addEventListener("click", async () => {
    updateStateUI(await api.simSignal({ intersection_id: appState.selectedIntersectionId, mode: "manual", phase: "NS_GREEN" }));
  });
  document.getElementById("btnSignalEW").addEventListener("click", async () => {
    updateStateUI(await api.simSignal({ intersection_id: appState.selectedIntersectionId, mode: "manual", phase: "EW_GREEN" }));
  });
  document.getElementById("btnSpawnVehicle").addEventListener("click", async () => {
    const direction = document.getElementById("spawnDirSelect").value;
    const vehicle_type = document.getElementById("spawnTypeSelect").value;
    const turn_intent = document.getElementById("spawnTurnSelect").value;
    updateStateUI(await api.simSpawn({ direction, vehicle_type, turn_intent, intersection_id: appState.selectedIntersectionId }));
  });

  // Intersection Management
  document.getElementById("refreshIntersectionsBtn").addEventListener("click", refreshIntersectionsView);
  document.getElementById("switchMultiBtn").addEventListener("click", async () => {
    document.getElementById("scenarioSelect").value = "multi_intersection";
    updateStateUI(await api.simScenario({ scenario: "multi_intersection" }));
    await refreshIntersectionsView();
  });
  document.getElementById("applyInterTimingsBtn").addEventListener("click", async () => {
    const id = document.getElementById("interSelect").value || "INT-0";
    const ns_green = Number(document.getElementById("interNsGreen").value);
    const ew_green = Number(document.getElementById("interEwGreen").value);
    const st = await api.simTimings({ intersection_id: id, ns_green, ew_green });
    updateStateUI(st);
    await refreshIntersectionsView();
    document.getElementById("interTimingMsg").textContent = `Scheduled N-S=${ns_green}s, E-W=${ew_green}s for ${id}.`;
  });

  // Analytics
  document.getElementById("refreshAnalyticsBtn").addEventListener("click", refreshAnalyticsView);
  document.getElementById("sampleAnalyticsBtn").addEventListener("click", async () => {
    for (let i = 0; i < 5; ++i) {
      updateStateUI(await api.simStep(0.1, 20));
    }
    await refreshAnalyticsView();
  });

  // Optimization
  document.getElementById("previewOptimizerBtn").addEventListener("click", refreshOptimizationPreview);
  document.getElementById("applyPreviewTimingsBtn").addEventListener("click", applyAdaptiveRecommendationNow);
  document.getElementById("runOptComparisonBtn").addEventListener("click", runOptimizationComparisonFlow);

  // Settings
  document.getElementById("saveSettingsBtn").addEventListener("click", async () => {
    const msg = document.getElementById("settingsStatusMsg");
    try {
      await api.saveSettings({
        theme: document.documentElement.getAttribute("data-theme"),
        default_cycle_duration: Number(document.getElementById("setCycleDuration").value),
        min_green: Number(document.getElementById("setMinGreen").value),
        max_green: Number(document.getElementById("setMaxGreen").value),
        yellow_duration: Number(document.getElementById("setYellowDuration").value),
        all_red_duration: Number(document.getElementById("setAllRedDuration").value),
        pedestrian_min_green: Number(document.getElementById("setPedMinGreen").value),
        include_pedestrian_constraint: document.getElementById("setIncludePed").checked,
        simulation_dt: Number(document.getElementById("setSimDt").value),
        numerical_tolerance: Number(document.getElementById("setTolerance").value),
      });
      msg.textContent = "Settings saved.";
    } catch (err) {
      msg.textContent = err.message;
    }
  });

  await refreshHealth();
  await loadSettings();
  try {
    updateStateUI(await api.simState());
    await refreshOptimizationPreview();
  } catch {
    // Wait until C++ binary is ready
  }
}

init();
