"""Upgrade docs/qemws_tactical_console.html with the live v3.0 3D Intercept & Fire-Control tab.

Idempotent: cleanly replaces previous v3.0 blocks (marked or legacy) while preserving
100% of v2.2 Track A UI, telemetry, and zero-CDN integrity checks.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
V3_DIR = Path(__file__).resolve().parent
V2A_DIR = REPO_ROOT / "hardware" / "09_v2a_closed_loop_console"
for _p in (str(V3_DIR), str(V2A_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from build_tactical_console import validate_html_self_contained  # noqa: E402
from latency_and_precision_benchmark import _plot_bullseye_summary  # noqa: E402

EVIDENCE_V3 = REPO_ROOT / "hardware" / "pdr_evidence" / "v3_fire_control_htk"
HTML_PATH = REPO_ROOT / "docs" / "qemws_tactical_console.html"
PREVIEW_V3_PNG = EVIDENCE_V3 / "tactical_console_v3_preview.png"

V3_TAB_CSS = """/* QEMWS_V3_CSS_START */
/* --- QEMWS v3.0 3D Intercept & Fire-Control Tab --- */
html, body { max-width: 100%; overflow-x: hidden; }
.app { width: 100%; max-width: 1540px; }
header, .brand, footer, .v3-shell .panel-hdr { flex-wrap: wrap; gap: 6px; min-width: 0; max-width: 100%; }
.brand h1, .brand .sub, footer span { overflow-wrap: anywhere; max-width: 100%; }
.app, .panel, header, .v3-shell, .v3-grid > *, .v3-kpi-row > * { min-width: 0; max-width: 100%; }
.top-nav-tabs { display:flex; gap:8px; margin:2px 0 4px; flex-wrap:wrap; }
.nav-tab {
  font-family:var(--mono); font-size:11.5px; letter-spacing:0.04em;
  padding:8px 14px; border-radius:8px; border:1px solid #26354d;
  background:#0e1726; color:#94a3b8; cursor:pointer; transition:all 0.15s ease;
}
.nav-tab:hover { color:#e2e8f0; border-color:#38bdf8; }
.nav-tab.active { background:#0c2538; color:#38bdf8; border-color:#38bdf8; box-shadow:0 0 12px rgba(56,189,248,0.18); }
.v3-shell { display:none; flex-direction:column; gap:12px; width:100%; }
.v3-shell.active { display:flex; }
.v3-shell .panel { overflow:hidden; }
.v3-grid { display:grid; grid-template-columns:minmax(0, 1.35fr) minmax(0, 1fr); gap:12px; width:100%; }
@media (max-width: 980px) { .v3-grid { grid-template-columns:minmax(0, 1fr); } }
.v3-canvas-wrap { position:relative; width:100%; aspect-ratio: 16 / 9; min-height:240px; }
.v3-bullseye-wrap { position:relative; width:100%; aspect-ratio: 4 / 3; min-height:240px; }
.v3-canvas-box, .v3-bullseye-box {
  width:100%; height:100%; display:block; background:#09101d;
  border-radius:8px; border:1px solid #1e2d44; touch-action:none;
}
.v3-wf-row { display:grid; grid-template-columns:minmax(115px, 190px) minmax(0, 1fr) minmax(68px, 90px); gap:8px; align-items:center; margin:7px 0; font-family:var(--mono); font-size:11px; color:#cbd5e1; }
@media (max-width: 600px) {
  .app { padding: 8px 10px 12px; }
  .v3-wf-row { grid-template-columns:92px minmax(0, 1fr) 58px; font-size:9.5px; gap:5px; }
  .v3-canvas-wrap { aspect-ratio: 4 / 3; min-height:210px; }
  .v3-kpi-row { grid-template-columns:repeat(2, minmax(0, 1fr)); }
}
.v3-wf-track { height:14px; background:#0b1322; border-radius:99px; border:1px solid #1e293b; overflow:hidden; position:relative; }
.v3-wf-fill { height:100%; border-radius:99px; }
.v3-wf-gate { position:absolute; top:0; bottom:0; width:2px; background:#ef4444; }
.v3-kpi-row { display:grid; grid-template-columns:repeat(auto-fit, minmax(160px, 1fr)); gap:8px; width:100%; }
.v3-kpi { background:#0c1424; border:1px solid #1e2d44; border-radius:8px; padding:10px 12px; }
.v3-kpi .k-lbl { font-family:var(--mono); font-size:10px; color:#64748b; text-transform:uppercase; }
.v3-kpi .k-val { font-family:var(--mono); font-size:16px; font-weight:700; color:#e2e8f0; margin-top:2px; overflow-wrap:anywhere; }
.v3-kpi .k-sub { font-family:var(--mono); font-size:10px; color:#94a3b8; margin-top:2px; }
.v3-scen-bar { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px; align-items:center; justify-content:space-between; }
.v3-scen-btns { display:flex; gap:6px; flex-wrap:wrap; align-items:center; }
.v3-scen-btn, .v3-mini-btn {
  font-family:var(--mono); font-size:11px; padding:5px 10px; border-radius:6px;
  border:1px solid #26354d; background:#0e1726; color:#94a3b8; cursor:pointer;
}
.v3-scen-btn.active, .v3-mini-btn.active { background:#102a43; color:#22d3ee; border-color:#22d3ee; }
/* QEMWS_V3_CSS_END */"""

V3_NAV_HTML = """<!-- QEMWS_V3_NAV_START -->
  <div class="top-nav-tabs" role="tablist" aria-label="QEMWS Console Views">
    <button id="tabV2aBtn" class="nav-tab active" type="button" role="tab" aria-selected="true">v2.2 Closed-Loop Modes 1&ndash;4</button>
    <button id="tabV3Btn" class="nav-tab" type="button" role="tab" aria-selected="false">v3.0 3D Intercept &amp; Fire-Control</button>
  </div>
<!-- QEMWS_V3_NAV_END -->"""

V3_TAB_HTML = """<!-- QEMWS_V3_HTML_START -->
  <section id="v3Panel" class="v3-shell" aria-label="QEMWS v3.0 3D Intercept and Fire-Control">
    <div class="v3-kpi-row">
      <div class="v3-kpi">
        <div class="k-lbl">Electronic Reaction (Mean / p99)</div>
        <div id="v3KpiLat" class="k-val" style="color:#10b981;">-- ms</div>
        <div class="k-sub">Gate: &le; 30.0 ms (N=200 live)</div>
      </div>
      <div class="v3-kpi">
        <div class="k-lbl">Verified Mode 4 RTL</div>
        <div id="v3KpiRtl" class="k-val" style="color:#22d3ee;">197.5 ns</div>
        <div class="k-sub">XCZU49DR @ 250 MHz (v2.1)</div>
      </div>
      <div class="v3-kpi">
        <div class="k-lbl">Physical Ignition / Exit</div>
        <div class="k-val" style="color:#f59e0b;">250&ndash;550 ms</div>
        <div class="k-sub">50&ndash;150 ign + 200&ndash;400 exit</div>
      </div>
      <div class="v3-kpi">
        <div class="k-lbl">Nominal HTK Precision</div>
        <div id="v3KpiNom" class="k-val" style="color:#38bdf8;">&lt; 2.0 mm</div>
        <div class="k-sub">Gate: &lt; 10.0 mm (S1&ndash;S4 max)</div>
      </div>
      <div class="v3-kpi">
        <div class="k-lbl">S5 20g HGV Body-Hit</div>
        <div id="v3KpiS5" class="k-val" style="color:#a78bfa;">100%</div>
        <div class="k-sub">R = 600 mm | tau = 0.8 ms</div>
      </div>
    </div>

    <div class="v3-grid">
      <section class="panel">
        <div class="panel-hdr">
          <span>3D Intercept Geometry &amp; PIP Replay (Drag to Orbit)</span>
          <span id="v3PhaseBadge" class="badge badge-ok">MIDCOURSE_APN</span>
        </div>
        <div style="padding:10px;">
          <div class="v3-scen-bar">
            <div class="v3-scen-btns" id="v3ScenBar"></div>
            <button id="v3ResetCamBtn" class="v3-mini-btn" type="button">Broadside View</button>
          </div>
          <div class="v3-canvas-wrap">
            <canvas id="intercept3dCanvas" class="v3-canvas-box"></canvas>
          </div>
          <div style="display:flex; gap:8px; align-items:center; margin-top:8px; flex-wrap:wrap;">
            <button id="v3PlayBtn" class="btn-play" type="button">&#9654; PLAY</button>
            <input id="v3Scrub" type="range" min="0" max="100" value="0" style="flex:1; min-width:120px;" />
            <span id="v3FrameTxt" style="font-family:var(--mono); font-size:11px; color:#cbd5e1;">t = 0.00 s</span>
          </div>
          <div id="v3ScenMeta" style="font-family:var(--mono); font-size:10.5px; color:#94a3b8; margin-top:6px; overflow-wrap:anywhere;"></div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-hdr">
          <span>Terminal B-Plane Bullseye (N=50 MC)</span>
          <span id="v3BullMeta" class="badge badge-ok">GATE &lt; 10.0 mm</span>
        </div>
        <div style="padding:10px;">
          <div style="display:flex; gap:6px; justify-content:flex-end; margin-bottom:6px; flex-wrap:wrap;">
            <button id="v3ZoomGateBtn" class="v3-mini-btn active" type="button">10 mm Gate View</button>
            <button id="v3ZoomFitBtn" class="v3-mini-btn" type="button">Auto-Zoom Data</button>
          </div>
          <div class="v3-bullseye-wrap">
            <canvas id="bullseyeCanvas" class="v3-bullseye-box"></canvas>
          </div>
          <div id="v3BullCaption" style="font-family:var(--mono); font-size:10.5px; color:#94a3b8; margin-top:8px; overflow-wrap:anywhere;">
            Green dashed ring: <strong style="color:#10b981;">10.0 mm nominal HTK gate</strong> &bull;
            True cross-LOS B-plane projection (radial distance = exact 3D CPA miss).
          </div>
        </div>
      </section>
    </div>

    <section class="panel">
      <div class="panel-hdr">
        <span>Electronic Reaction-Time Waterfall (&le; 30 ms) vs. Physical Booster Dynamics</span>
        <span class="badge badge-ok">HONEST SEPARATION</span>
      </div>
      <div id="v3Waterfall" style="padding:12px;"></div>
    </section>
  </section>
<!-- QEMWS_V3_HTML_END -->"""

V3_TAB_JS = """<script>
(function() {
  const V3 = (typeof window !== "undefined" && window.v3TelemetryJson) ? window.v3TelemetryJson : null;
  if (!V3) return;

  const tabV2 = document.getElementById("tabV2aBtn");
  const tabV3 = document.getElementById("tabV3Btn");
  const v2Main = document.querySelector("main.main-grid");
  const v2Ctrl = document.querySelector("section.controls-bar");
  const v3Panel = document.getElementById("v3Panel");
  const footerSrc = document.querySelector("footer");

  const c3d = document.getElementById("intercept3dCanvas");
  const ctx3 = c3d.getContext("2d");
  const cBull = document.getElementById("bullseyeCanvas");
  const ctxB = cBull.getContext("2d");
  const scrub = document.getElementById("v3Scrub");
  const playBtn = document.getElementById("v3PlayBtn");
  const resetCamBtn = document.getElementById("v3ResetCamBtn");
  const zoomGateBtn = document.getElementById("v3ZoomGateBtn");
  const zoomFitBtn = document.getElementById("v3ZoomFitBtn");

  function fitCanvas(canvas, ctx) {
    const rect = canvas.getBoundingClientRect();
    const cssW = Math.max(200, Math.round(rect.width || 640));
    const cssH = Math.max(180, Math.round(rect.height || 320));
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const pxW = Math.round(cssW * dpr);
    const pxH = Math.round(cssH * dpr);
    if (canvas.width !== pxW || canvas.height !== pxH) {
      canvas.width = pxW;
      canvas.height = pxH;
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    return { w: cssW, h: cssH };
  }

  function setTab(mode, updateHash) {
    const isV3 = (mode === "v3");
    if (tabV2) {
      tabV2.classList.toggle("active", !isV3);
      tabV2.setAttribute("aria-selected", String(!isV3));
    }
    if (tabV3) {
      tabV3.classList.toggle("active", isV3);
      tabV3.setAttribute("aria-selected", String(isV3));
    }
    if (v2Main) v2Main.style.display = isV3 ? "none" : "";
    if (v2Ctrl) v2Ctrl.style.display = isV3 ? "none" : "";
    if (v3Panel) v3Panel.classList.toggle("active", isV3);
    if (footerSrc && footerSrc.firstElementChild) {
      footerSrc.firstElementChild.textContent = isV3
        ? "OFFLINE ZERO-CDN BUILD • Source: htk_engagement_results.json + latency_precision_benchmark.json"
        : "OFFLINE ZERO-CDN BUILD • Source: engagement_telemetry.json";
    }
    if (updateHash && typeof history !== "undefined" && history.replaceState) {
      history.replaceState(null, "", isV3 ? "#v3" : "#v2a");
    }
    if (isV3) {
      window.requestAnimationFrame(() => { draw3D(); drawBullseye(); });
    }
  }
  if (tabV2) tabV2.addEventListener("click", () => setTab("v2a", true));
  if (tabV3) tabV3.addEventListener("click", () => setTab("v3", true));

  // KPIs
  const lat = V3.latency;
  const elMean = lat.total_electronic_ms.mean;
  const elP99 = lat.total_electronic_ms.p99;
  document.getElementById("v3KpiLat").textContent = elMean.toFixed(2) + " / " + elP99.toFixed(2) + " ms";
  document.getElementById("v3KpiRtl").textContent = lat.rtl_v21_latency_ns.max_frame_end_latency_ns.toFixed(1) + " ns";
  const nomMax = Math.max(
    V3.scenarios.S1.miss_max_mm,
    V3.scenarios.S2.miss_max_mm,
    V3.scenarios.S3.miss_max_mm,
    V3.scenarios.S4.miss_max_mm
  );
  document.getElementById("v3KpiNom").textContent = nomMax.toFixed(3) + " mm";
  document.getElementById("v3KpiS5").textContent =
    V3.scenarios.S5.body_hit_rate_pct.toFixed(0) + "% (" + V3.scenarios.S5.miss_mean_mm.toFixed(2) + " mm)";

  // Waterfall
  const wf = document.getElementById("v3Waterfall");
  const st = lat.stages_mean_ms;
  const maxBarMs = 550.0;
  const rows = [
    ["Mode 4 RTL (v2.1 max)", st.mode4_rtl_max_ms, "#22d3ee", lat.rtl_v21_latency_ns.max_frame_end_latency_ns.toFixed(1) + " ns"],
    ["IMM-UKF Track Lock (mean)", st.imm_ukf_track_lock_ms, "#38bdf8", st.imm_ukf_track_lock_ms.toFixed(2) + " ms"],
    ["PIP + Threat ID (mean)", st.pip_trajectory_solve_ms + st.threat_id_ms, "#60a5fa", (st.pip_trajectory_solve_ms + st.threat_id_ms).toFixed(2) + " ms"],
    ["QuantumGuard CNSA 2.0 AEAD", st.live_quantumguard_aead_bus_ms, "#818cf8", st.live_quantumguard_aead_bus_ms.toFixed(3) + " ms"],
    ["Total Electronic (p99)", elP99, "#10b981", elP99.toFixed(2) + " ms"],
    ["Motor Ignition (Phys.)", 150.0, "#f59e0b", "50-150 ms"],
    ["Canister Exit (Phys.)", 400.0, "#f97316", "200-400 ms"],
  ];
  const gatePct = (30.0 / maxBarMs) * 100.0;
  wf.innerHTML = rows.map(([lbl, ms, col, txt]) => {
    const pct = Math.max(0.8, Math.min(100, (ms / maxBarMs) * 100));
    return '<div class="v3-wf-row"><span>' + lbl + '</span>' +
      '<div class="v3-wf-track"><div class="v3-wf-fill" style="width:' + pct.toFixed(2) + '%;background:' + col + ';"></div>' +
      '<div class="v3-wf-gate" style="left:' + gatePct.toFixed(2) + '%;" title="30.0 ms Electronic Gate"></div></div>' +
      '<span style="text-align:right;color:#e2e8f0;">' + txt + '</span></div>';
  }).join("") +
  '<div style="font-family:var(--mono);font-size:10px;color:#94a3b8;margin-top:6px;">' +
  'Red vertical line = <strong style="color:#ef4444;">30.0 ms Electronic Fire-Control Gate</strong>. ' +
  'Physical propellant ignition (50&ndash;150 ms) &amp; canister exit (200&ndash;400 ms) are shown separately as worst-case bars for honest systems engineering.</div>';

  // Scenario state
  const sids = ["S1", "S2", "S3", "S4", "S5"];
  let curSid = "S5";
  let curIdx = 0;
  let playing = false;
  let timer = null;
  let yaw = 0.0;
  let pitch = 0.28;
  let bullZoomFit = false;

  function setBroadsideCamera() {
    const tr = V3.scenarios[curSid].sample_trajectory;
    if (!tr || !tr.target_enu_m.length) return;
    const pStart = tr.interceptor_enu_m[0];
    const pEnd = tr.target_enu_m[tr.target_enu_m.length - 1];
    const dx = pEnd[0] - pStart[0];
    const dy = pEnd[1] - pStart[1];
    // Set yaw so the engagement vector lies across the horizontal screen axis (broadside)
    yaw = -Math.atan2(dy, dx) + 0.16;
    pitch = 0.28;
  }

  const scenBar = document.getElementById("v3ScenBar");
  sids.forEach((sid) => {
    const btn = document.createElement("button");
    btn.className = "v3-scen-btn" + (sid === curSid ? " active" : "");
    btn.textContent = sid + ": " + V3.scenarios[sid].short;
    btn.addEventListener("click", () => {
      curSid = sid;
      const tr = V3.scenarios[sid].sample_trajectory;
      curIdx = Math.max(0, Math.floor(tr.t_s.length * 0.65));
      document.querySelectorAll(".v3-scen-btn").forEach((b, i) => b.classList.toggle("active", sids[i] === sid));
      setBroadsideCamera();
      syncScrub();
      draw3D();
      drawBullseye();
    });
    scenBar.appendChild(btn);
  });

  resetCamBtn.addEventListener("click", () => { setBroadsideCamera(); draw3D(); });
  zoomGateBtn.addEventListener("click", () => {
    bullZoomFit = false;
    zoomGateBtn.classList.add("active");
    zoomFitBtn.classList.remove("active");
    drawBullseye();
  });
  zoomFitBtn.addEventListener("click", () => {
    bullZoomFit = true;
    zoomFitBtn.classList.add("active");
    zoomGateBtn.classList.remove("active");
    drawBullseye();
  });

  let drag = null;
  c3d.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, yaw, pitch }; c3d.setPointerCapture(e.pointerId); });
  c3d.addEventListener("pointermove", (e) => {
    if (!drag) return;
    yaw = drag.yaw + (e.clientX - drag.x) * 0.008;
    pitch = Math.max(-0.25, Math.min(1.35, drag.pitch + (e.clientY - drag.y) * 0.006));
    draw3D();
  });
  c3d.addEventListener("pointerup", () => { drag = null; });

  function syncScrub() {
    const tr = V3.scenarios[curSid].sample_trajectory;
    scrub.max = String(Math.max(0, tr.t_s.length - 1));
    scrub.value = String(Math.min(curIdx, tr.t_s.length - 1));
  }

  function proj3(pt, center, scale, w, h) {
    const dx = pt[0] - center[0];
    const dy = pt[1] - center[1];
    const dz = pt[2] - center[2];
    const cy = Math.cos(yaw), sy = Math.sin(yaw);
    const cp = Math.cos(pitch), sp = Math.sin(pitch);
    const x1 = dx * cy - dy * sy;
    const y1 = dx * sy + dy * cy;
    const z2 = dz * cp - y1 * sp;
    return [w * 0.5 + x1 * scale, h * 0.54 - z2 * scale];
  }

  function draw3D() {
    if (!v3Panel.classList.contains("active")) return;
    const { w, h } = fitCanvas(c3d, ctx3);
    ctx3.fillStyle = "#09101d";
    ctx3.fillRect(0, 0, w, h);

    const sc = V3.scenarios[curSid];
    const tr = sc.sample_trajectory;
    const n = tr.t_s.length;
    if (n === 0) return;

    const allPts = tr.target_enu_m.concat(tr.interceptor_enu_m);
    let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity, minZ = Infinity, maxZ = -Infinity;
    allPts.forEach((p) => {
      if (p[0] < minX) minX = p[0]; if (p[0] > maxX) maxX = p[0];
      if (p[1] < minY) minY = p[1]; if (p[1] > maxY) maxY = p[1];
      if (p[2] < minZ) minZ = p[2]; if (p[2] > maxZ) maxZ = p[2];
    });
    const center = [(minX + maxX) * 0.5, (minY + maxY) * 0.5, (minZ + maxZ) * 0.5];
    const spanX = maxX - minX, spanY = maxY - minY, spanZ = maxZ - minZ;
    const span = Math.max(spanX, spanY, spanZ, 500);
    const padSpan = Math.max(1e-3, Math.hypot(spanX, spanY, spanZ));
    const scale = Math.min(w * 0.78, h * 0.74) / padSpan;

    // Ground reference grid (at z = minZ)
    ctx3.strokeStyle = "rgba(51,65,85,0.42)";
    ctx3.lineWidth = 1;
    const gHalf = span * 0.55;
    for (let g = -2; g <= 2; g++) {
      const off = g * gHalf * 0.5;
      const a = proj3([center[0] + off, center[1] - gHalf, minZ], center, scale, w, h);
      const b = proj3([center[0] + off, center[1] + gHalf, minZ], center, scale, w, h);
      ctx3.beginPath(); ctx3.moveTo(a[0], a[1]); ctx3.lineTo(b[0], b[1]); ctx3.stroke();
      const c = proj3([center[0] - gHalf, center[1] + off, minZ], center, scale, w, h);
      const d = proj3([center[0] + gHalf, center[1] + off, minZ], center, scale, w, h);
      ctx3.beginPath(); ctx3.moveTo(c[0], c[1]); ctx3.lineTo(d[0], d[1]); ctx3.stroke();
    }

    // Vertical drop lines at Launch, Target Start, and PIP
    const drawDrop = (pt, col) => {
      const top = proj3(pt, center, scale, w, h);
      const bot = proj3([pt[0], pt[1], minZ], center, scale, w, h);
      ctx3.save();
      ctx3.strokeStyle = col;
      ctx3.setLineDash([3, 3]);
      ctx3.lineWidth = 1;
      ctx3.beginPath(); ctx3.moveTo(top[0], top[1]); ctx3.lineTo(bot[0], bot[1]); ctx3.stroke();
      ctx3.restore();
    };
    drawDrop(tr.target_enu_m[0], "rgba(244,63,94,0.4)");
    drawDrop(tr.target_enu_m[n - 1], "rgba(16,185,129,0.5)");

    // Target path
    ctx3.strokeStyle = "#f43f5e";
    ctx3.lineWidth = 2.6;
    ctx3.beginPath();
    tr.target_enu_m.forEach((p, i) => {
      const q = proj3(p, center, scale, w, h);
      if (i === 0) ctx3.moveTo(q[0], q[1]); else ctx3.lineTo(q[0], q[1]);
    });
    ctx3.stroke();

    // Interceptor path (segment colored by phase)
    for (let i = 1; i < n; i++) {
      const q0 = proj3(tr.interceptor_enu_m[i - 1], center, scale, w, h);
      const q1 = proj3(tr.interceptor_enu_m[i], center, scale, w, h);
      const ph = tr.phase[i];
      ctx3.strokeStyle = ph === "TERMINAL_JINK_20G" ? "#f59e0b" : (ph === "TERMINAL_ZEM_SMG" ? "#22d3ee" : "#38bdf8");
      ctx3.lineWidth = ph === "MIDCOURSE_APN" ? 2.4 : 3.2;
      ctx3.beginPath(); ctx3.moveTo(q0[0], q0[1]); ctx3.lineTo(q1[0], q1[1]); ctx3.stroke();
    }

    // Launch site marker
    const launchPt = proj3(tr.interceptor_enu_m[0], center, scale, w, h);
    ctx3.fillStyle = "#38bdf8";
    ctx3.beginPath(); ctx3.arc(launchPt[0], launchPt[1], 4.5, 0, Math.PI * 2); ctx3.fill();
    ctx3.font = "10px monospace";
    ctx3.fillText("LAUNCH", launchPt[0] + 6, launchPt[1] + 4);

    // Target start marker
    const tStartPt = proj3(tr.target_enu_m[0], center, scale, w, h);
    ctx3.fillStyle = "#f43f5e";
    ctx3.beginPath(); ctx3.arc(tStartPt[0], tStartPt[1], 4.0, 0, Math.PI * 2); ctx3.fill();
    ctx3.fillText("T0", tStartPt[0] + 6, tStartPt[1] - 4);

    // Predicted Intercept Point (final CPA)
    const pipPt = proj3(tr.target_enu_m[n - 1], center, scale, w, h);
    ctx3.strokeStyle = "#10b981";
    ctx3.lineWidth = 2.0;
    ctx3.beginPath(); ctx3.arc(pipPt[0], pipPt[1], 8, 0, Math.PI * 2); ctx3.stroke();
    ctx3.fillStyle = "#10b981";
    ctx3.font = "10.5px monospace";
    ctx3.fillText("PIP / CPA", pipPt[0] + 10, pipPt[1] - 6);

    // Current animated markers
    const idx = Math.min(curIdx, n - 1);
    const tp = proj3(tr.target_enu_m[idx], center, scale, w, h);
    const ip = proj3(tr.interceptor_enu_m[idx], center, scale, w, h);
    ctx3.fillStyle = "#fb7185"; ctx3.beginPath(); ctx3.arc(tp[0], tp[1], 5.5, 0, Math.PI * 2); ctx3.fill();
    ctx3.fillStyle = "#22d3ee"; ctx3.beginPath(); ctx3.arc(ip[0], ip[1], 5.5, 0, Math.PI * 2); ctx3.fill();

    // Small ENU orientation triad in bottom-left
    const ox = 36, oy = h - 30, axLen = 22;
    const triad = [[1, 0, 0, "E", "#f87171"], [0, 1, 0, "N", "#4ade80"], [0, 0, 1, "U", "#60a5fa"]];
    const originP = proj3(center, center, 1, 0, 0);
    triad.forEach(([ex, ey, ez, lbl, col]) => {
      const tip = proj3([center[0] + ex, center[1] + ey, center[2] + ez], center, axLen, 0, 0);
      const tx = ox + (tip[0] - originP[0]);
      const ty = oy + (tip[1] - originP[1]);
      ctx3.strokeStyle = col; ctx3.lineWidth = 1.6;
      ctx3.beginPath(); ctx3.moveTo(ox, oy); ctx3.lineTo(tx, ty); ctx3.stroke();
      ctx3.fillStyle = col; ctx3.font = "9.5px monospace";
      ctx3.fillText(lbl, tx + 2, ty + 3);
    });

    // Legend + span readout
    ctx3.fillStyle = "#e2e8f0"; ctx3.font = "10.5px monospace";
    const leg = w < 460
      ? "Red: Target | Cyan: Int. | Green: PIP"
      : "TARGET (Red) | INTERCEPTOR (Cyan) | JINK (Amber) | PIP (Green)";
    ctx3.fillText(leg, 12, 18);
    ctx3.fillStyle = "#94a3b8"; ctx3.font = "10px monospace";
    ctx3.fillText("Extent: " + (padSpan / 1000).toFixed(1) + " km", 12, 33);

    document.getElementById("v3PhaseBadge").textContent = tr.phase[idx];
    document.getElementById("v3FrameTxt").textContent =
      "t = " + tr.t_s[idx].toFixed(3) + " s | a = " + tr.interceptor_accel_g[idx].toFixed(1) + " g";
    document.getElementById("v3ScenMeta").textContent =
      sc.name + " | Mach " + sc.nominal_mach.toFixed(2) +
      " | Mean: " + sc.miss_mean_mm.toFixed(3) + " mm | Max: " + sc.miss_max_mm.toFixed(3) +
      " mm | dV: " + sc.mean_divert_dv_used_mps.toFixed(1) + " m/s | Body-Hit: " + sc.body_hit_rate_pct.toFixed(0) + "%";
  }

  function getBPlanePts(sc) {
    if (sc.bplane_misses_mm && sc.bplane_misses_mm.length) {
      return { pts: sc.bplane_misses_mm, label: "B-Plane (Cross-LOS H vs V, mm)" };
    }
    return { pts: sc.cpa_misses_mm_xyz.map((p) => [p[0], Math.hypot(p[1], p[2]) * (p[1] >= 0 ? 1 : -1)]), label: "CPA Projection (mm)" };
  }

  function drawBullseye() {
    if (!v3Panel.classList.contains("active")) return;
    const { w, h } = fitCanvas(cBull, ctxB);
    ctxB.fillStyle = "#09101d";
    ctxB.fillRect(0, 0, w, h);
    const cx = w * 0.5, cy = h * 0.52;
    const sc = V3.scenarios[curSid];
    const maxRmm = bullZoomFit
      ? Math.max(0.05, sc.miss_max_mm * 1.35)
      : Math.max(12.0, sc.miss_max_mm * 1.25);
    const rScale = Math.min(w, h) * 0.39 / maxRmm;

    // Crosshairs
    ctxB.strokeStyle = "rgba(71,85,105,0.45)";
    ctxB.lineWidth = 1;
    ctxB.beginPath(); ctxB.moveTo(0, cy); ctxB.lineTo(w, cy); ctxB.moveTo(cx, 0); ctxB.lineTo(cx, h); ctxB.stroke();

    // Concentric rings (skip crowded inner labels when radii < 22 px apart)
    const rings = bullZoomFit
      ? [maxRmm * 0.25, maxRmm * 0.5, maxRmm * 0.75]
      : [2, 5, 10];
    let lastLblX = -999;
    rings.forEach((mm) => {
      if (mm > maxRmm * 1.05) return;
      const radPx = mm * rScale;
      const isGate = (!bullZoomFit && mm === 10);
      ctxB.save();
      ctxB.strokeStyle = isGate ? "#10b981" : "rgba(100,116,139,0.5)";
      ctxB.lineWidth = isGate ? 1.8 : 1;
      if (isGate) ctxB.setLineDash([5, 4]);
      ctxB.beginPath(); ctxB.arc(cx, cy, radPx, 0, Math.PI * 2); ctxB.stroke();
      ctxB.restore();
      if (isGate || radPx - lastLblX >= 28) {
        ctxB.fillStyle = isGate ? "#10b981" : "#64748b";
        ctxB.font = "10px monospace";
        const lbl = bullZoomFit ? (mm.toFixed(mm < 1 ? 2 : 1) + " mm") : (mm + " mm");
        const ly = isGate ? (cy - 6) : (cy + 12);
        ctxB.fillText(lbl, cx + radPx + 4, ly);
        lastLblX = radPx;
      }
    });

    // Plot all N=50 points (true B-plane so radius == exact 3D CPA miss)
    const colors = { S1: "#22d3ee", S2: "#38bdf8", S3: "#818cf8", S4: "#a78bfa", S5: "#f43f5e" };
    if (!bullZoomFit) {
      sids.forEach((sid) => {
        if (sid === curSid) return;
        const bp = getBPlanePts(V3.scenarios[sid]);
        ctxB.fillStyle = "rgba(148,163,184,0.26)";
        bp.pts.forEach((p) => {
          const px = cx + p[0] * rScale;
          const py = cy - p[1] * rScale;
          ctxB.beginPath(); ctxB.arc(px, py, 2.0, 0, Math.PI * 2); ctxB.fill();
        });
      });
    }
    const curBP = getBPlanePts(sc);
    ctxB.fillStyle = colors[curSid];
    curBP.pts.forEach((p) => {
      const px = cx + p[0] * rScale;
      const py = cy - p[1] * rScale;
      ctxB.beginPath(); ctxB.arc(px, py, 3.6, 0, Math.PI * 2); ctxB.fill();
    });

    ctxB.fillStyle = "#e2e8f0"; ctxB.font = "10.5px monospace";
    ctxB.fillText(curSid + " " + curBP.label, 12, 18);
    ctxB.fillStyle = "#94a3b8"; ctxB.font = "10px monospace";
    ctxB.fillText(
      "max " + sc.miss_max_mm.toFixed(3) + " mm | airframe R=" + sc.airframe_radius_mm.toFixed(0) + " mm",
      12,
      33
    );
    document.getElementById("v3BullMeta").textContent = curSid + ": mean " + sc.miss_mean_mm.toFixed(2) + " mm";
  }

  scrub.addEventListener("input", () => { curIdx = Number(scrub.value); draw3D(); });
  playBtn.addEventListener("click", () => {
    playing = !playing;
    playBtn.textContent = playing ? "PAUSE" : "PLAY";
    if (playing) {
      timer = setInterval(() => {
        const n = V3.scenarios[curSid].sample_trajectory.t_s.length;
        curIdx = (curIdx + 1) % n;
        scrub.value = String(curIdx);
        draw3D();
      }, 65);
    } else if (timer) {
      clearInterval(timer); timer = null;
    }
  });
  window.addEventListener("resize", () => {
    if (v3Panel.classList.contains("active")) { draw3D(); drawBullseye(); }
  });

  // Init landing frame & deep-link support (#v3)
  curIdx = Math.max(0, Math.floor(V3.scenarios[curSid].sample_trajectory.t_s.length * 0.65));
  setBroadsideCamera();
  syncScrub();
  if (typeof window !== "undefined" && window.location && window.location.hash === "#v3") {
    setTab("v3", false);
  }
})();
</script>"""


def _strip_existing_v3_blocks(html: str) -> str:
    """Remove either marked v3.0 blocks or legacy unmarked fda68a1 blocks."""
    # Marked blocks
    html = re.sub(
        r"\s*/\* QEMWS_V3_CSS_START \*/.*?/\* QEMWS_V3_CSS_END \*/\s*",
        "\n",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r"\s*<!-- QEMWS_V3_NAV_START -->.*?<!-- QEMWS_V3_NAV_END -->\s*",
        "\n",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r"\s*<!-- QEMWS_V3_HTML_START -->.*?<!-- QEMWS_V3_HTML_END -->\s*",
        "\n",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r"\s*<!-- QEMWS_V3_JS_START -->.*?<!-- QEMWS_V3_JS_END -->\s*",
        "\n",
        html,
        flags=re.DOTALL,
    )
    # Legacy unmarked blocks (from initial fda68a1 commit)
    html = re.sub(
        r"\s*/\* --- QEMWS v3\.0 3D Intercept & Fire-Control Tab --- \*/.*?(?=</style>)",
        "\n",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r'\s*<div class="top-nav-tabs"[^>]*>.*?</div>\s*',
        "\n",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r'\s*<section id="v3Panel" class="v3-shell".*?</section>\s*(?=\n*<footer|\n*<div class="footer"|\n*</div>)',
        "\n",
        html,
        flags=re.DOTALL,
    )
    html = re.sub(
        r"\s*<script>window\.v3TelemetryJson = .*?</script>\s*<script>\s*\(function\(\)\s*\{\s*const V3 = .*?</script>\s*",
        "\n",
        html,
        flags=re.DOTALL,
    )
    return html


def _capture_v3_tab_png(
    html_path: Path, out_png: Path, window_size: str = "1440,1080"
) -> tuple[bool, str]:
    """Capture headless Edge/Chrome screenshot of the ACTIVE v3.0 tab (#v3 hash)."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        shutil.which("chromium"),
        shutil.which("google-chrome"),
    ]
    browser = next((Path(c) for c in candidates if c and Path(c).exists()), None)
    if browser is None:
        return False, "browser_unavailable"
    url = html_path.resolve().as_uri() + "#v3"
    with tempfile.TemporaryDirectory() as td:
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            f"--user-data-dir={td}",
            f"--window-size={window_size}",
            "--virtual-time-budget=2500",
            f"--screenshot={out_png.resolve()}",
            url,
        ]
        try:
            proc = subprocess.run(  # noqa: S603
                cmd, capture_output=True, text=True, timeout=30, check=False
            )
        except subprocess.TimeoutExpired:
            return False, "capture_timeout"
        if (
            proc.returncode == 0
            and out_png.exists()
            and out_png.stat().st_size > 10_000
        ):
            return True, f"headless_browser ({browser.name}) #v3"
    return False, "capture_failed"


def upgrade_console() -> dict[str, Any]:
    htk = json.loads(
        (EVIDENCE_V3 / "htk_engagement_results.json").read_text(encoding="utf-8")
    )
    bench = json.loads(
        (EVIDENCE_V3 / "latency_precision_benchmark.json").read_text(encoding="utf-8")
    )

    # Re-render polished PNG summary from real JSON data
    _plot_bullseye_summary(
        htk, bench["latency_benchmark"], EVIDENCE_V3 / "htk_bullseye_summary.png"
    )

    short_names = {
        "S1": "Quad",
        "S2": "Cruise",
        "S3": "Ballistic",
        "S4": "F-35A",
        "S5": "HGV 20g",
    }
    embed_v3 = {
        "latency": bench["latency_benchmark"],
        "scenarios": {
            sid: {
                "short": short_names[sid],
                "name": htk["scenarios"][sid]["name"],
                "nominal_mach": htk["scenarios"][sid]["nominal_mach"],
                "airframe_radius_mm": htk["scenarios"][sid]["airframe_radius_mm"],
                "miss_mean_mm": htk["scenarios"][sid]["miss_mean_mm"],
                "miss_p95_mm": htk["scenarios"][sid]["miss_p95_mm"],
                "miss_max_mm": htk["scenarios"][sid]["miss_max_mm"],
                "body_hit_rate_pct": htk["scenarios"][sid]["body_hit_rate_pct"],
                "mean_divert_dv_used_mps": htk["scenarios"][sid][
                    "mean_divert_dv_used_mps"
                ],
                "cpa_misses_mm_xyz": htk["scenarios"][sid]["cpa_misses_mm_xyz"],
                "bplane_misses_mm": htk["scenarios"][sid].get("bplane_misses_mm"),
                "sample_trajectory": htk["scenarios"][sid]["sample_trajectory"],
            }
            for sid in ("S1", "S2", "S3", "S4", "S5")
        },
    }
    safe_v3_json = json.dumps(embed_v3, separators=(",", ":")).replace("</", "<\\/")

    html = _strip_existing_v3_blocks(HTML_PATH.read_text(encoding="utf-8"))
    if 'id="v3Panel"' in html:
        raise RuntimeError("Failed to strip existing v3Panel before idempotent rebuild")

    html = html.replace("</style>", "\n" + V3_TAB_CSS + "\n</style>", 1)
    html = html.replace("</header>", "</header>\n" + V3_NAV_HTML, 1)
    html = html.replace(
        "QEMWS v2.2 &mdash; Tactical Replay Console",
        "QEMWS v3.0 &mdash; Tactical Replay &amp; Fire-Control Console",
        1,
    )
    html = html.replace("</main>", "</main>\n" + V3_TAB_HTML, 1)
    v3_script_block = (
        f"<!-- QEMWS_V3_JS_START -->\n"
        f"<script>window.v3TelemetryJson = {safe_v3_json};</script>\n"
        f"{V3_TAB_JS}\n"
        f"<!-- QEMWS_V3_JS_END -->\n"
    )
    html = html.replace("</body>", v3_script_block + "</body>", 1)

    HTML_PATH.write_text(html, encoding="utf-8")
    check = validate_html_self_contained(html)
    shot_ok, shot_src = _capture_v3_tab_png(HTML_PATH, PREVIEW_V3_PNG)
    return {
        "html_path": str(HTML_PATH.relative_to(REPO_ROOT)).replace("\\", "/"),
        "html_size_kb": round(HTML_PATH.stat().st_size / 1024.0, 1),
        "preview_captured": shot_ok,
        "preview_method": shot_src,
        **check,
    }


def main() -> int:
    res = upgrade_console()
    print(json.dumps(res, indent=2))
    return (
        0 if (res["zero_cdn_verified"] and res["node_returncode"] in (None, 0)) else 1
    )


if __name__ == "__main__":
    raise SystemExit(main())
