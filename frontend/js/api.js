export async function apiRequest(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    throw new Error(`Invalid JSON response from ${path}`);
  }
  if (!res.ok) {
    const msg = (data && data.detail) || `HTTP ${res.status} on ${path}`;
    throw new Error(msg);
  }
  return data;
}

export const api = {
  health: () => apiRequest("/api/health"),
  simStart: (body) => apiRequest("/api/simulation/start", { method: "POST", body: JSON.stringify(body) }),
  simPause: () => apiRequest("/api/simulation/pause", { method: "POST" }),
  simResume: () => apiRequest("/api/simulation/resume", { method: "POST" }),
  simReset: () => apiRequest("/api/simulation/reset", { method: "POST" }),
  simStep: (dt = 0.1, steps = 10) =>
    apiRequest("/api/simulation/step", { method: "POST", body: JSON.stringify({ dt, steps }) }),
  simState: () => apiRequest("/api/simulation/state"),
  simMetrics: () => apiRequest("/api/simulation/metrics"),
  simScenario: (body) =>
    apiRequest("/api/simulation/scenario", { method: "POST", body: JSON.stringify(body) }),
  simDensity: (density_scale) =>
    apiRequest("/api/simulation/density", { method: "POST", body: JSON.stringify({ density_scale }) }),
  simAdaptive: (adaptive_mode) =>
    apiRequest("/api/simulation/adaptive", { method: "POST", body: JSON.stringify({ adaptive_mode }) }),
  simSpawn: (body) =>
    apiRequest("/api/simulation/spawn", { method: "POST", body: JSON.stringify(body) }),
  simSignal: (body) =>
    apiRequest("/api/simulation/signal", { method: "POST", body: JSON.stringify(body) }),
  simTimings: (body) =>
    apiRequest("/api/simulation/timings", { method: "POST", body: JSON.stringify(body) }),

  intersections: () => apiRequest("/api/intersections"),
  analyticsHistory: () => apiRequest("/api/analytics/history"),
  optRun: (body) => apiRequest("/api/optimization/run", { method: "POST", body: JSON.stringify(body) }),
  optResults: () => apiRequest("/api/optimization/results"),
  optPreview: () => apiRequest("/api/optimization/preview"),

  mathLiveInputs: () => apiRequest("/api/math/live-inputs"),
  mathVector: (body) => apiRequest("/api/math/vector", { method: "POST", body: JSON.stringify(body) }),
  mathVectorSpace: (body) =>
    apiRequest("/api/math/vector-space", { method: "POST", body: JSON.stringify(body) }),
  mathMatrix: (body) => apiRequest("/api/math/matrix", { method: "POST", body: JSON.stringify(body) }),
  mathTransform: (body) =>
    apiRequest("/api/math/transformation", { method: "POST", body: JSON.stringify(body) }),
  mathLinearSystems: (body) =>
    apiRequest("/api/math/linear-systems", { method: "POST", body: JSON.stringify(body) }),
  mathEigen: (body) => apiRequest("/api/math/eigen", { method: "POST", body: JSON.stringify(body) }),
  mathPolynomial: (body) =>
    apiRequest("/api/math/polynomial", { method: "POST", body: JSON.stringify(body) }),
  mathReciprocal: (body) =>
    apiRequest("/api/math/reciprocal", { method: "POST", body: JSON.stringify(body) }),
  mathSvd: (body) => apiRequest("/api/math/svd", { method: "POST", body: JSON.stringify(body) }),

  getSettings: () => apiRequest("/api/settings"),
  saveSettings: (body) => apiRequest("/api/settings", { method: "POST", body: JSON.stringify(body) }),
};
