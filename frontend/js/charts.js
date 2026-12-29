/** Lightweight Canvas 2D charting helpers with colourful gradients and gold highlights. */

function clearAndPrep(canvas) {
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  const grad = ctx.createLinearGradient(0, 0, 0, h);
  grad.addColorStop(0, "#0f172a");
  grad.addColorStop(1, "#090e1a");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, w, h);

  // Top gold accent hairline
  ctx.fillStyle = "rgba(251, 191, 36, 0.55)";
  ctx.fillRect(0, 0, w, 2);
  return { ctx, w, h };
}

function hexToRgba(hex, alpha) {
  if (!hex || !hex.startsWith("#") || hex.length !== 7) return `rgba(56,189,248,${alpha})`;
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return `rgba(${r},${g},${b},${alpha})`;
}

export function drawLineChart(canvas, title, labels, seriesList, yUnit = "") {
  const { ctx, w, h } = clearAndPrep(canvas);
  const pad = { left: 54, right: 20, top: 38, bottom: 32 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  ctx.fillStyle = "#fde68a";
  ctx.font = "700 13px Segoe UI, sans-serif";
  ctx.textAlign = "left";
  ctx.fillText(title, 14, 22);

  if (!labels || labels.length < 2) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Run simulation or click 'Advance +10s & Update' to plot live curves...", w / 2, h / 2);
    return;
  }

  let yMin = Infinity;
  let yMax = -Infinity;
  for (const s of seriesList) {
    for (const v of s.data) {
      if (Number.isFinite(v)) {
        yMin = Math.min(yMin, v);
        yMax = Math.max(yMax, v);
      }
    }
  }
  if (!Number.isFinite(yMin)) { yMin = 0; yMax = 1; }
  if (Math.abs(yMax - yMin) < 1e-6) { yMin -= 1; yMax += 1; }
  yMin = Math.min(0, yMin);
  const ySpan = yMax - yMin;

  // Grid lines
  ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
  ctx.lineWidth = 1;
  ctx.fillStyle = "#94a3b8";
  ctx.font = "10px Segoe UI, sans-serif";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; ++i) {
    const frac = i / 4;
    const py = pad.top + plotH * (1 - frac);
    ctx.beginPath(); ctx.moveTo(pad.left, py); ctx.lineTo(pad.left + plotW, py); ctx.stroke();
    const val = yMin + ySpan * frac;
    ctx.fillText(`${val.toFixed(1)}${yUnit}`, pad.left - 6, py + 3);
  }

  // Axes
  ctx.strokeStyle = "#475569";
  ctx.beginPath();
  ctx.moveTo(pad.left, pad.top);
  ctx.lineTo(pad.left, pad.top + plotH);
  ctx.lineTo(pad.left + plotW, pad.top + plotH);
  ctx.stroke();

  // X ticks
  ctx.textAlign = "center";
  ctx.fillStyle = "#94a3b8";
  const xStep = Math.max(1, Math.floor(labels.length / 5));
  for (let i = 0; i < labels.length; i += xStep) {
    const px = pad.left + (i / (labels.length - 1)) * plotW;
    ctx.fillText(String(labels[i]), px, h - 10);
  }

  seriesList.forEach((s, idx) => {
    const color = s.color || "#38bdf8";
    // Subtle area fill
    ctx.beginPath();
    s.data.forEach((val, i) => {
      const px = pad.left + (i / (labels.length - 1)) * plotW;
      const py = pad.top + plotH * (1 - (val - yMin) / ySpan);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    const lastX = pad.left + plotW;
    const baseY = pad.top + plotH;
    ctx.lineTo(lastX, baseY);
    ctx.lineTo(pad.left, baseY);
    ctx.closePath();
    ctx.fillStyle = hexToRgba(color, 0.1);
    ctx.fill();

    // Line stroke
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.2;
    ctx.beginPath();
    s.data.forEach((val, i) => {
      const px = pad.left + (i / (labels.length - 1)) * plotW;
      const py = pad.top + plotH * (1 - (val - yMin) / ySpan);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();

    // Legend chip
    const lx = w - 16 - (seriesList.length - 1 - idx) * 86;
    ctx.fillStyle = color;
    ctx.fillRect(lx - 72, 13, 10, 10);
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "11px Segoe UI, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(s.label, lx - 58, 22);
  });
}

export function drawBarChart(canvas, title, categories, barGroups, yUnit = "") {
  const { ctx, w, h } = clearAndPrep(canvas);
  const pad = { left: 54, right: 20, top: 40, bottom: 36 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  ctx.fillStyle = "#fde68a";
  ctx.font = "700 13px Segoe UI, sans-serif";
  ctx.textAlign = "left";
  ctx.fillText(title, 14, 22);

  if (!categories || categories.length === 0) {
    ctx.fillStyle = "#94a3b8";
    ctx.font = "12px Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("Run a comparison or simulation to populate chart.", w / 2, h / 2);
    return;
  }

  let yMax = 1e-6;
  for (const grp of barGroups) {
    for (const v of grp.data) {
      if (Number.isFinite(v)) yMax = Math.max(yMax, v);
    }
  }
  yMax *= 1.18;

  ctx.strokeStyle = "rgba(148, 163, 184, 0.14)";
  ctx.fillStyle = "#94a3b8";
  ctx.font = "10px Segoe UI, sans-serif";
  ctx.textAlign = "right";
  for (let i = 0; i <= 4; ++i) {
    const frac = i / 4;
    const py = pad.top + plotH * (1 - frac);
    ctx.beginPath(); ctx.moveTo(pad.left, py); ctx.lineTo(pad.left + plotW, py); ctx.stroke();
    ctx.fillText(`${(yMax * frac).toFixed(1)}${yUnit}`, pad.left - 6, py + 3);
  }

  const slotW = plotW / categories.length;
  const numGroups = Math.max(1, barGroups.length);
  const barW = Math.min(38, (slotW * 0.72) / numGroups);

  categories.forEach((cat, i) => {
    const baseX = pad.left + i * slotW + (slotW - barW * numGroups) * 0.5;
    barGroups.forEach((grp, gIdx) => {
      const val = Math.max(0, grp.data[i] || 0);
      const bh = (val / yMax) * plotH;
      const bx = baseX + gIdx * barW;
      const by = pad.top + plotH - bh;
      const col = grp.color || "#fbbf24";
      ctx.fillStyle = col;
      ctx.beginPath();
      ctx.roundRect(bx, by, Math.max(4, barW - 3), bh, [4, 4, 0, 0]);
      ctx.fill();

      // Value label above bar
      if (bh > 8) {
        ctx.fillStyle = "#e2e8f0";
        ctx.font = "600 10px Segoe UI, sans-serif";
        ctx.textAlign = "center";
        ctx.fillText(`${val.toFixed(1)}`, bx + (barW - 3) * 0.5, by - 4);
      }
    });
    ctx.fillStyle = "#cbd5e1";
    ctx.font = "600 11px Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(String(cat), pad.left + (i + 0.5) * slotW, h - 12);
  });

  barGroups.forEach((grp, idx) => {
    const lx = w - 14 - (barGroups.length - 1 - idx) * 98;
    ctx.fillStyle = grp.color || "#fbbf24";
    ctx.fillRect(lx - 86, 13, 10, 10);
    ctx.fillStyle = "#e2e8f0";
    ctx.font = "11px Segoe UI, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(grp.label, lx - 72, 22);
  });
}
