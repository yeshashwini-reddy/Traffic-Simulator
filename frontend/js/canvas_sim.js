export class TrafficCanvasRenderer {
  constructor(canvas, onSelectVehicle = null, onSelectIntersection = null) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.onSelectVehicle = onSelectVehicle;
    this.onSelectIntersection = onSelectIntersection;

    this.prevState = null;
    this.lastState = null;
    this.lastUpdateMs = performance.now();
    this.interpDurationMs = 155;

    this.selectedVehicleId = null;
    this.selectedIntersectionId = "INT-0";
    this.transform = { scale: 4.0, cx: 0, cy: 0, w: canvas.width, h: canvas.height };

    this._setupPointerEvents();
    this._startAnimationLoop();
  }

  _startAnimationLoop() {
    const tick = (nowMs) => {
      if (this.lastState) {
        this._drawFrame(nowMs);
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }

  _setupPointerEvents() {
    this.canvas.addEventListener("click", (ev) => {
      if (!this.lastState) return;
      const rect = this.canvas.getBoundingClientRect();
      const sx = ((ev.clientX - rect.left) / rect.width) * this.canvas.width;
      const sy = ((ev.clientY - rect.top) / rect.height) * this.canvas.height;
      const { wx, wy } = this.screenToWorld(sx, sy);

      let bestVeh = null;
      let bestDist = 7.5;
      for (const v of this.lastState.vehicles || []) {
        const d = Math.hypot(v.x - wx, v.y - wy);
        if (d < bestDist) {
          bestDist = d;
          bestVeh = v;
        }
      }
      if (bestVeh) {
        this.selectedVehicleId = bestVeh.id;
        if (this.onSelectVehicle) this.onSelectVehicle(bestVeh);
        return;
      }

      for (const inter of this.lastState.intersections || []) {
        const half = (inter.box_half || 10) + 8;
        if (Math.abs(wx - inter.cx) <= half && Math.abs(wy - inter.cy) <= half) {
          this.selectedIntersectionId = inter.id;
          this.selectedVehicleId = null;
          if (this.onSelectIntersection) this.onSelectIntersection(inter);
          return;
        }
      }
      this.selectedVehicleId = null;
      if (this.onSelectVehicle) this.onSelectVehicle(null);
    });
  }

  computeTransform(state) {
    const w = this.canvas.width;
    const h = this.canvas.height;
    const geoms = state.geometry || [];
    if (geoms.length === 0) {
      this.transform = { scale: 4.0, cx: 0, cy: 0, w, h };
      return;
    }
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
    for (const g of geoms) {
      const span = (g.box_half || 10) + (g.approach_length || 90);
      minX = Math.min(minX, g.cx - span);
      maxX = Math.max(maxX, g.cx + span);
      minY = Math.min(minY, g.cy - span);
      maxY = Math.max(maxY, g.cy + span);
    }
    const worldW = Math.max(60, maxX - minX);
    const worldH = Math.max(60, maxY - minY);
    const pad = 12;
    const scale = Math.min((w - pad * 2) / worldW, (h - pad * 2) / worldH);
    this.transform = {
      scale,
      cx: (minX + maxX) * 0.5,
      cy: (minY + maxY) * 0.5,
      w,
      h,
    };
  }

  worldToScreen(wx, wy) {
    const { scale, cx, cy, w, h } = this.transform;
    return {
      x: w * 0.5 + (wx - cx) * scale,
      y: h * 0.5 + (wy - cy) * scale,
    };
  }

  screenToWorld(sx, sy) {
    const { scale, cx, cy, w, h } = this.transform;
    return {
      wx: (sx - w * 0.5) / scale + cx,
      wy: (sy - h * 0.5) / scale + cy,
    };
  }

  render(state) {
    if (!state) return;
    const sameScenario =
      this.lastState &&
      this.lastState.scenario === state.scenario &&
      (state.sim_time || 0) >= (this.lastState.sim_time || 0);
    this.prevState = sameScenario ? this.lastState : state;
    this.lastState = state;
    this.lastUpdateMs = performance.now();
    this._drawFrame(this.lastUpdateMs);
  }

  _lerpAngle(a, b, t) {
    let diff = b - a;
    while (diff > Math.PI) diff -= Math.PI * 2;
    while (diff < -Math.PI) diff += Math.PI * 2;
    return a + diff * t;
  }

  _interpolatedVehicles(alpha) {
    const curList = this.lastState.vehicles || [];
    if (!this.prevState || alpha >= 0.999) return curList;
    const prevMap = new Map();
    for (const pv of this.prevState.vehicles || []) {
      prevMap.set(pv.id, pv);
    }
    return curList.map((v) => {
      const pv = prevMap.get(v.id);
      if (!pv) return v;
      const jump = Math.hypot(v.x - pv.x, v.y - pv.y);
      if (jump > 18) return v;
      return {
        ...v,
        x: pv.x + (v.x - pv.x) * alpha,
        y: pv.y + (v.y - pv.y) * alpha,
        heading: this._lerpAngle(pv.heading, v.heading, alpha),
      };
    });
  }

  _drawFrame(nowMs) {
    const state = this.lastState;
    if (!state) return;
    this.computeTransform(state);
    const ctx = this.ctx;
    const { w, h, scale } = this.transform;
    const animSec = nowMs / 1000.0;
    const alpha = Math.max(0, Math.min(1, (nowMs - this.lastUpdateMs) / this.interpDurationMs));

    // Midnight smart-city gradient backdrop
    const bgGrad = ctx.createRadialGradient(w * 0.5, h * 0.5, 40, w * 0.5, h * 0.5, w * 0.78);
    bgGrad.addColorStop(0, "#101b33");
    bgGrad.addColorStop(0.65, "#090f1e");
    bgGrad.addColorStop(1, "#050811");
    ctx.fillStyle = bgGrad;
    ctx.fillRect(0, 0, w, h);

    // Subtle glowing urban grid
    ctx.strokeStyle = "rgba(148, 163, 184, 0.08)";
    ctx.lineWidth = 1;
    const gridStep = 20 * scale;
    if (gridStep > 12) {
      for (let gx = (w * 0.5) % gridStep; gx < w; gx += gridStep) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, h); ctx.stroke();
      }
      for (let gy = (h * 0.5) % gridStep; gy < h; gy += gridStep) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(w, gy); ctx.stroke();
      }
    }

    const intersections = state.intersections || [];
    for (const inter of intersections) {
      this._drawCityBlocks(inter);
    }
    for (const inter of intersections) {
      this._drawIntersectionRoads(inter);
    }
    for (const inter of intersections) {
      this._drawIntersectionMarkingsAndSignals(inter, animSec);
    }

    const vehicles = this._interpolatedVehicles(alpha);

    if (this.selectedVehicleId != null) {
      const selV = vehicles.find((x) => x.id === this.selectedVehicleId);
      if (selV) {
        const inter = intersections.find((i) => i.id === selV.intersection_id);
        if (inter) this._drawSelectedVehiclePath(selV, inter, animSec);
      }
    }

    for (const v of vehicles) {
      this._drawVehicle(v, animSec);
    }
    this._drawOverlayHUD(state, animSec);
  }

  _drawCityBlocks(inter) {
    const ctx = this.ctx;
    const { scale } = this.transform;
    const lw = inter.lane_width || 3.6;
    const lpd = inter.lanes_per_dir || 2;
    const halfRoad = lw * lpd;
    const boxHalf = inter.box_half || 10.0;
    const appLen = inter.approach_length || 90.0;
    const blockStart = boxHalf + 2.5;
    const blockLen = Math.max(24, appLen - 6.0);
    const c = this.worldToScreen(inter.cx, inter.cy);

    const drawQuadrant = (sx, sy, variant) => {
      const wx0 = inter.cx + sx * (halfRoad + 3.0);
      const wy0 = inter.cy + sy * (halfRoad + 3.0);
      const p0 = this.worldToScreen(wx0, wy0);
      const bw = blockLen * scale;
      const bh = blockLen * scale;
      const x = sx > 0 ? p0.x : p0.x - bw;
      const y = sy > 0 ? p0.y : p0.y - bh;

      // Urban sidewalk plaza
      ctx.fillStyle = "rgba(30, 41, 66, 0.58)";
      ctx.strokeStyle = "rgba(251, 191, 36, 0.16)";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.roundRect(x, y, bw, bh, 8);
      ctx.fill();
      ctx.stroke();

      // Landscaped green corner pocket near junction
      const pad = 6;
      const parkSz = Math.min(bw, bh) * 0.36;
      const px = sx > 0 ? x + pad : x + bw - pad - parkSz;
      const py = sy > 0 ? y + pad : y + bh - pad - parkSz;
      ctx.fillStyle = "rgba(16, 185, 129, 0.15)";
      ctx.strokeStyle = "rgba(16, 185, 129, 0.32)";
      ctx.beginPath();
      ctx.roundRect(px, py, parkSz, parkSz, 6);
      ctx.fill();
      ctx.stroke();

      // Stylised tree canopies along plaza
      const treeR = Math.max(3, 1.5 * scale);
      ctx.fillStyle = "rgba(52, 211, 153, 0.42)";
      [[0.3, 0.35], [0.7, 0.32], [0.45, 0.72]].forEach(([fx, fy]) => {
        ctx.beginPath();
        ctx.arc(px + parkSz * fx, py + parkSz * fy, treeR, 0, Math.PI * 2);
        ctx.fill();
      });

      // Architectural smart-city building footprint in outer block
      const bMargin = Math.max(10, parkSz * 0.32);
      const bx = sx > 0 ? x + parkSz * 0.55 + bMargin : x + pad;
      const by = sy > 0 ? y + parkSz * 0.55 + bMargin : y + pad;
      const rw = Math.max(16, bw - parkSz * 0.55 - bMargin - pad);
      const rh = Math.max(16, bh - parkSz * 0.55 - bMargin - pad);

      if (rw > 18 && rh > 18) {
        ctx.fillStyle = variant % 2 === 0 ? "rgba(15, 23, 42, 0.9)" : "rgba(22, 32, 56, 0.9)";
        ctx.strokeStyle = variant % 2 === 0 ? "rgba(56, 189, 248, 0.25)" : "rgba(251, 191, 36, 0.25)";
        ctx.beginPath();
        ctx.roundRect(bx, by, rw, rh, 6);
        ctx.fill();
        ctx.stroke();

        // Rooftop lit accents
        ctx.fillStyle = variant % 2 === 0 ? "rgba(56, 189, 248, 0.28)" : "rgba(251, 191, 36, 0.26)";
        ctx.fillRect(bx + rw * 0.18, by + rh * 0.22, rw * 0.26, rh * 0.18);
        ctx.fillRect(bx + rw * 0.56, by + rh * 0.22, rw * 0.26, rh * 0.18);
        ctx.fillRect(bx + rw * 0.18, by + rh * 0.56, rw * 0.64, rh * 0.16);
      }
    };

    if (blockStart * scale > 4) {
      drawQuadrant(-1, -1, 0);
      drawQuadrant(1, -1, 1);
      drawQuadrant(-1, 1, 2);
      drawQuadrant(1, 1, 3);
    }
    void c;
  }

  _drawIntersectionRoads(inter) {
    const ctx = this.ctx;
    const { scale } = this.transform;
    const lw = inter.lane_width || 3.6;
    const lpd = inter.lanes_per_dir || 2;
    const halfRoad = lw * lpd;
    const boxHalf = inter.box_half || 10.0;
    const appLen = inter.approach_length || 90.0;
    const span = boxHalf + appLen;

    const c = this.worldToScreen(inter.cx, inter.cy);
    const roadW = halfRoad * 2 * scale;
    const fullSpan = span * 2 * scale;

    // Outer shoulder curb
    ctx.fillStyle = "#26334c";
    ctx.fillRect(c.x - roadW * 0.5 - 4, c.y - span * scale, roadW + 8, fullSpan);
    ctx.fillRect(c.x - span * scale, c.y - roadW * 0.5 - 4, fullSpan, roadW + 8);

    // Asphalt
    ctx.fillStyle = "#162033";
    ctx.fillRect(c.x - roadW * 0.5, c.y - span * scale, roadW, fullSpan);
    ctx.fillRect(c.x - span * scale, c.y - roadW * 0.5, fullSpan, roadW);

    // Junction box
    const boxPx = boxHalf * 2 * scale;
    ctx.fillStyle = "#1e2c45";
    ctx.fillRect(c.x - boxHalf * scale, c.y - boxHalf * scale, boxPx, boxPx);

    if (inter.id === this.selectedIntersectionId) {
      ctx.strokeStyle = "rgba(251, 191, 36, 0.72)";
      ctx.lineWidth = 2;
      ctx.strokeRect(c.x - boxHalf * scale, c.y - boxHalf * scale, boxPx, boxPx);
    }
  }

  _drawIntersectionMarkingsAndSignals(inter, animSec) {
    const ctx = this.ctx;
    const { scale } = this.transform;
    const lw = inter.lane_width || 3.6;
    const lpd = inter.lanes_per_dir || 2;
    const halfRoad = lw * lpd;
    const boxHalf = inter.box_half || 10.0;
    const appLen = inter.approach_length || 90.0;
    const span = boxHalf + appLen;
    const c = this.worldToScreen(inter.cx, inter.cy);

    // Double gold centerlines
    ctx.strokeStyle = "#fbbf24";
    ctx.lineWidth = Math.max(1.3, 0.15 * scale);
    const sep = 0.22 * scale;

    const drawArmLines = (x1, y1, x2, y2, nx, ny) => {
      ctx.beginPath();
      ctx.moveTo(x1 + nx * sep, y1 + ny * sep);
      ctx.lineTo(x2 + nx * sep, y2 + ny * sep);
      ctx.moveTo(x1 - nx * sep, y1 - ny * sep);
      ctx.lineTo(x2 - nx * sep, y2 - ny * sep);
      ctx.stroke();
    };

    drawArmLines(c.x, c.y - span * scale, c.x, c.y - boxHalf * scale, 1, 0);
    drawArmLines(c.x, c.y + boxHalf * scale, c.x, c.y + span * scale, 1, 0);
    drawArmLines(c.x - span * scale, c.y, c.x - boxHalf * scale, c.y, 0, 1);
    drawArmLines(c.x + boxHalf * scale, c.y, c.x + span * scale, c.y, 0, 1);

    // Dashed white lane dividers
    ctx.save();
    ctx.strokeStyle = "rgba(226, 232, 240, 0.45)";
    ctx.lineWidth = Math.max(1, 0.11 * scale);
    ctx.setLineDash([Math.max(4, 2.5 * scale), Math.max(4, 2.5 * scale)]);
    for (let k = 1; k < lpd; ++k) {
      const off = k * lw * scale;
      for (const sx of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo(c.x + sx * off, c.y - span * scale);
        ctx.lineTo(c.x + sx * off, c.y - boxHalf * scale);
        ctx.moveTo(c.x + sx * off, c.y + boxHalf * scale);
        ctx.lineTo(c.x + sx * off, c.y + span * scale);
        ctx.stroke();
      }
      for (const sy of [-1, 1]) {
        ctx.beginPath();
        ctx.moveTo(c.x - span * scale, c.y + sy * off);
        ctx.lineTo(c.x - boxHalf * scale, c.y + sy * off);
        ctx.moveTo(c.x + boxHalf * scale, c.y + sy * off);
        ctx.lineTo(c.x + span * scale, c.y + sy * off);
        ctx.stroke();
      }
    }
    ctx.restore();

    // Stop lines
    ctx.strokeStyle = "#f8fafc";
    ctx.lineWidth = Math.max(2, 0.36 * scale);
    ctx.beginPath();
    ctx.moveTo(c.x + 0.3 * scale, c.y + boxHalf * scale);
    ctx.lineTo(c.x + halfRoad * scale, c.y + boxHalf * scale);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(c.x - halfRoad * scale, c.y - boxHalf * scale);
    ctx.lineTo(c.x - 0.3 * scale, c.y - boxHalf * scale);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(c.x - boxHalf * scale, c.y + 0.3 * scale);
    ctx.lineTo(c.x - boxHalf * scale, c.y + halfRoad * scale);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(c.x + boxHalf * scale, c.y - halfRoad * scale);
    ctx.lineTo(c.x + boxHalf * scale, c.y - 0.3 * scale);
    ctx.stroke();

    // Zebra crosswalk stripes
    ctx.fillStyle = "rgba(254, 240, 138, 0.25)";
    const cwDepth = 1.8 * scale;
    const stripeW = 0.8 * scale;
    for (let p = -halfRoad + 0.7; p < halfRoad - 0.5; p += 1.6) {
      ctx.fillRect(c.x + p * scale, c.y - (boxHalf - 0.4) * scale, stripeW, cwDepth);
      ctx.fillRect(c.x + p * scale, c.y + (boxHalf - 2.2) * scale, stripeW, cwDepth);
      ctx.fillRect(c.x - (boxHalf - 0.4) * scale, c.y + p * scale, cwDepth, stripeW);
      ctx.fillRect(c.x + (boxHalf - 2.2) * scale, c.y + p * scale, cwDepth, stripeW);
    }

    // Animated green-flow lane chevrons on currently green approaches
    const sig = inter.signal || {};
    const colors = sig.colors || { N: "red", S: "red", E: "red", W: "red" };

    const drawFlowChevron = (wx, wy, angleRad, isGreen, phaseShift) => {
      if (scale < 2.0) return;
      const p = this.worldToScreen(wx, wy);
      ctx.save();
      ctx.translate(p.x, p.y);
      ctx.rotate(angleRad);
      const pulse = isGreen ? (0.35 + 0.45 * Math.sin(animSec * 5.0 - phaseShift)) : 0.22;
      ctx.fillStyle = isGreen ? `rgba(16, 185, 129, ${pulse})` : "rgba(148, 163, 184, 0.22)";
      const sz = Math.max(4, 1.2 * scale);
      ctx.beginPath();
      ctx.moveTo(sz, 0);
      ctx.lineTo(-sz * 0.55, -sz * 0.65);
      ctx.lineTo(-sz * 0.2, 0);
      ctx.lineTo(-sz * 0.55, sz * 0.65);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    };

    const laneMid = lw * 0.9;
    [18, 34].forEach((offset, idx) => {
      const dist = boxHalf + Math.min(offset, appLen * 0.72);
      drawFlowChevron(inter.cx + laneMid, inter.cy + dist, -Math.PI / 2, colors.N === "green", idx * 1.3);
      drawFlowChevron(inter.cx - laneMid, inter.cy - dist, Math.PI / 2, colors.S === "green", idx * 1.3);
      drawFlowChevron(inter.cx - dist, inter.cy + laneMid, 0, colors.E === "green", idx * 1.3);
      drawFlowChevron(inter.cx + dist, inter.cy - laneMid, Math.PI, colors.W === "green", idx * 1.3);
    });

    // Signal heads: realistic 3-lens gantry housing (Red, Yellow, Green) + countdown badge
    const rem = sig.remaining != null ? Number(sig.remaining).toFixed(0) + "s" : "";
    const dur = Math.max(1, Number(sig.duration || 24));
    const frac = Math.max(0, Math.min(1, Number(sig.remaining || 0) / dur));

    const drawSignalHead = (wx, wy, color, label, isHorizontal) => {
      const pt = this.worldToScreen(wx, wy);
      const bulbR = Math.max(3.2, 0.85 * scale);
      const step = bulbR * 2.35;
      const boxW = isHorizontal ? step * 3 + 6 : bulbR * 2 + 8;
      const boxH = isHorizontal ? bulbR * 2 + 8 : step * 3 + 6;

      // Signal housing
      ctx.fillStyle = "#060913";
      ctx.strokeStyle = color === "green" ? "#fbbf24" : "#475569";
      ctx.lineWidth = color === "green" ? 1.8 : 1.2;
      ctx.beginPath();
      ctx.roundRect(pt.x - boxW * 0.5, pt.y - boxH * 0.5, boxW, boxH, 5);
      ctx.fill();
      ctx.stroke();

      const lenses = [
        { key: "red", hex: "#f43f5e", off: "#3b121c" },
        { key: "yellow", hex: "#fbbf24", off: "#3d2e0b" },
        { key: "green", hex: "#10b981", off: "#0a3326" },
      ];

      lenses.forEach((lens, idx) => {
        const offset = (idx - 1) * step;
        const lx = isHorizontal ? pt.x + offset : pt.x;
        const ly = isHorizontal ? pt.y : pt.y + offset;
        const active = color === lens.key;
        ctx.fillStyle = active ? lens.hex : lens.off;
        if (active) {
          ctx.shadowColor = lens.hex;
          ctx.shadowBlur = 11;
        }
        ctx.beginPath();
        ctx.arc(lx, ly, active ? bulbR * 1.08 : bulbR * 0.88, 0, Math.PI * 2);
        ctx.fill();
        ctx.shadowBlur = 0;
      });

      // Label + countdown timer pill
      ctx.fillStyle = color === "green" ? "#fef08a" : "#cbd5e1";
      ctx.font = "bold 10px Segoe UI, sans-serif";
      ctx.textAlign = "center";
      ctx.fillText(label, pt.x, pt.y - boxH * 0.5 - 5);
      void frac;
    };

    const off = halfRoad + 3.2;
    const stopDist = boxHalf + 2.4;
    drawSignalHead(inter.cx + off, inter.cy + stopDist, colors.N, `N ${colors.N !== "red" ? rem : ""}`, false);
    drawSignalHead(inter.cx - off, inter.cy - stopDist, colors.S, `S ${colors.S !== "red" ? rem : ""}`, false);
    drawSignalHead(inter.cx - stopDist, inter.cy + off, colors.E, `E ${colors.E !== "red" ? rem : ""}`, true);
    drawSignalHead(inter.cx + stopDist, inter.cy - off, colors.W, `W ${colors.W !== "red" ? rem : ""}`, true);

    // Subtle turning lane guide arcs inside intersection box
    ctx.save();
    ctx.strokeStyle = "rgba(251, 191, 36, 0.14)";
    ctx.lineWidth = 1;
    ctx.setLineDash([3, 4]);
    const rGuide = Math.max(4, (boxHalf - 2.0) * scale);
    ctx.beginPath(); ctx.arc(c.x - boxHalf * scale, c.y - boxHalf * scale, rGuide, 0, Math.PI * 0.5); ctx.stroke();
    ctx.beginPath(); ctx.arc(c.x + boxHalf * scale, c.y - boxHalf * scale, rGuide, Math.PI * 0.5, Math.PI); ctx.stroke();
    ctx.beginPath(); ctx.arc(c.x + boxHalf * scale, c.y + boxHalf * scale, rGuide, Math.PI, Math.PI * 1.5); ctx.stroke();
    ctx.beginPath(); ctx.arc(c.x - boxHalf * scale, c.y + boxHalf * scale, rGuide, Math.PI * 1.5, Math.PI * 2); ctx.stroke();
    ctx.restore();

    ctx.fillStyle = "rgba(251, 191, 36, 0.9)";
    ctx.font = "bold 10px Cascadia Code, monospace";
    ctx.textAlign = "center";
    ctx.fillText(inter.id, c.x, c.y + 3);
  }

  _drawSelectedVehiclePath(v, inter, animSec) {
    const ctx = this.ctx;
    const boxHalf = inter.box_half || 10.0;
    const lw = inter.lane_width || 3.6;
    const c = this.worldToScreen(inter.cx, inter.cy);
    const pStart = this.worldToScreen(v.x, v.y);

    ctx.save();
    ctx.strokeStyle = "rgba(251, 191, 36, 0.9)";
    ctx.lineWidth = 2.4;
    ctx.setLineDash([6, 4]);
    ctx.lineDashOffset = -animSec * 24;
    ctx.beginPath();
    ctx.moveTo(pStart.x, pStart.y);
    const outDir = v.exit_direction || v.direction;
    const lat = (v.lane + 0.5) * lw;
    let ex = inter.cx, ey = inter.cy;
    if (outDir === "N") { ex = inter.cx + lat; ey = inter.cy - boxHalf - 18; }
    if (outDir === "S") { ex = inter.cx - lat; ey = inter.cy + boxHalf + 18; }
    if (outDir === "E") { ex = inter.cx + boxHalf + 18; ey = inter.cy + lat; }
    if (outDir === "W") { ex = inter.cx - boxHalf - 18; ey = inter.cy - lat; }
    const pEnd = this.worldToScreen(ex, ey);
    ctx.quadraticCurveTo(c.x, c.y, pEnd.x, pEnd.y);
    ctx.stroke();
    ctx.restore();
  }

  _drawVehicle(v, animSec) {
    const ctx = this.ctx;
    const { scale } = this.transform;
    const pt = this.worldToScreen(v.x, v.y);
    const L = Math.max(7, v.length * scale);
    const W = Math.max(3.8, v.width * scale);

    ctx.save();
    ctx.translate(pt.x, pt.y);
    ctx.rotate(v.heading);

    // Subtle motion shadow
    ctx.fillStyle = "rgba(0, 0, 0, 0.48)";
    ctx.fillRect(-L - 1, -W * 0.5 + 1.8, L, W);

    let bodyColor = "#38bdf8";
    if (v.type === "bus") bodyColor = "#fbbf24";
    else if (v.type === "truck") bodyColor = "#a855f7";
    else if (v.type === "motorcycle") bodyColor = "#14b8a6";
    else if (v.type === "emergency") bodyColor = "#f8fafc";

    const x0 = -L;
    ctx.fillStyle = bodyColor;
    ctx.beginPath();
    ctx.roundRect(x0, -W * 0.5, L, W, Math.min(3.5, W * 0.28));
    ctx.fill();

    if (v.type === "car") {
      ctx.fillStyle = "#080f1d";
      ctx.fillRect(x0 + L * 0.54, -W * 0.36, L * 0.22, W * 0.72);
      ctx.fillRect(x0 + L * 0.16, -W * 0.34, L * 0.14, W * 0.68);
    } else if (v.type === "bus") {
      ctx.fillStyle = "#78350f";
      ctx.fillRect(x0 + L * 0.85, -W * 0.4, L * 0.1, W * 0.8);
      ctx.fillStyle = "#fef9c3";
      ctx.fillRect(x0 + L * 0.16, -W * 0.25, L * 0.24, W * 0.5);
      ctx.fillRect(x0 + L * 0.48, -W * 0.25, L * 0.24, W * 0.5);
    } else if (v.type === "truck") {
      ctx.fillStyle = "#6b21a8";
      ctx.fillRect(x0 + L * 0.7, -W * 0.48, L * 0.28, W * 0.96);
      ctx.fillStyle = "#e9d5ff";
      ctx.fillRect(x0 + 1, -W * 0.46, L * 0.66, W * 0.92);
    } else if (v.type === "motorcycle") {
      ctx.fillStyle = "#042f2e";
      ctx.beginPath();
      ctx.arc(x0 + L * 0.45, 0, W * 0.42, 0, Math.PI * 2);
      ctx.fill();
    } else if (v.type === "emergency") {
      ctx.fillStyle = "#f43f5e";
      ctx.fillRect(x0, -W * 0.5, L * 0.3, W);
      const flash = Math.floor(animSec * 8) % 2 === 0;
      const strobeCol = flash ? "#f43f5e" : "#38bdf8";
      // Rotating strobe halo
      ctx.fillStyle = flash ? "rgba(244, 63, 94, 0.24)" : "rgba(56, 189, 248, 0.24)";
      ctx.beginPath();
      ctx.arc(x0 + L * 0.55, 0, Math.max(L * 0.85, 16), 0, Math.PI * 2);
      ctx.fill();

      ctx.fillStyle = strobeCol;
      ctx.shadowColor = strobeCol;
      ctx.shadowBlur = 12;
      ctx.fillRect(x0 + L * 0.5, -W * 0.38, L * 0.16, W * 0.76);
      ctx.shadowBlur = 0;
    }

    // Headlight beam tint when moving
    if (v.speed > 1.5) {
      ctx.fillStyle = "rgba(254, 249, 195, 0.18)";
      ctx.beginPath();
      ctx.moveTo(0, -W * 0.4);
      ctx.lineTo(L * 0.7, -W * 0.7);
      ctx.lineTo(L * 0.7, W * 0.7);
      ctx.lineTo(0, W * 0.4);
      ctx.closePath();
      ctx.fill();
    }
    ctx.fillStyle = "#fef9c3";
    ctx.fillRect(-1.5, -W * 0.42, 1.5, W * 0.22);
    ctx.fillRect(-1.5, W * 0.2, 1.5, W * 0.22);

    // Brake lights when stopped/slowing
    if (v.state === "queued" || v.state === "slowing" || v.acceleration < -0.4) {
      ctx.fillStyle = "#f43f5e";
      ctx.shadowColor = "#f43f5e";
      ctx.shadowBlur = 8;
      ctx.fillRect(x0, -W * 0.44, 2.2, W * 0.28);
      ctx.fillRect(x0, W * 0.16, 2.2, W * 0.28);
      ctx.shadowBlur = 0;
    }

    // Pulsing gold selection halo
    if (v.id === this.selectedVehicleId) {
      const pad = 2.5 + 1.2 * Math.sin(animSec * 6);
      ctx.strokeStyle = "#fbbf24";
      ctx.lineWidth = 2.2;
      ctx.strokeRect(x0 - pad, -W * 0.5 - pad, L + pad * 2, W + pad * 2);
    }

    ctx.restore();
  }

  _drawOverlayHUD(state, animSec) {
    const ctx = this.ctx;
    const m = state.metrics || {};
    const anyEmergency = (state.intersections || []).some((i) => i.signal && i.signal.emergency_active);

    ctx.fillStyle = "rgba(7, 11, 20, 0.85)";
    ctx.fillRect(12, 12, 280, anyEmergency ? 86 : 68);
    ctx.strokeStyle = anyEmergency
      ? (Math.floor(animSec * 4) % 2 === 0 ? "#f43f5e" : "#fbbf24")
      : "#fbbf24";
    ctx.lineWidth = 1.6;
    ctx.strokeRect(12, 12, 280, anyEmergency ? 86 : 68);

    ctx.fillStyle = "#fef08a";
    ctx.font = "700 12px Segoe UI, sans-serif";
    ctx.textAlign = "left";
    ctx.fillText(`t = ${Number(state.sim_time || 0).toFixed(1)}s  |  Active Vehicles: ${m.total_vehicles ?? 0}`, 22, 32);

    ctx.fillStyle = "#cbd5e1";
    ctx.font = "11px Segoe UI, sans-serif";
    ctx.fillText(`Throughput: ${m.throughput ?? 0}  |  Avg Wait: ${Number(m.avg_waiting_time || 0).toFixed(1)}s`, 22, 50);

    ctx.fillStyle = state.adaptive_mode ? "#6ee7b7" : "#fbbf24";
    ctx.font = "700 11px Segoe UI, sans-serif";
    ctx.fillText(`Control: ${state.adaptive_mode ? "ADAPTIVE OPTIMIZER" : "FIXED TIMER"}  |  ${m.congestion_status || "Low"}`, 22, 68);

    if (anyEmergency) {
      ctx.fillStyle = "#fda4af";
      ctx.font = "700 11px Segoe UI, sans-serif";
      ctx.fillText("EMERGENCY PRIORITY CORRIDOR ACTIVE", 22, 87);
    }
  }
}
