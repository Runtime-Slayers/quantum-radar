"""Upgrade docs/qemws_tactical_console.html with the live v3.0 3D Intercept & Fire-Control tab.

Preserves 100% of v2.2 Track A UI, telemetry, and zero-CDN integrity checks while embedding
real QEMWS v3.0 Monte Carlo trajectories, latency waterfall, and millimetre CPA bullseye
data from ``hardware/pdr_evidence/v3_fire_control_htk/``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
V3_DIR = Path(__file__).resolve().parent
V2A_DIR = REPO_ROOT / "hardware" / "09_v2a_closed_loop_console"
for _p in (str(V3_DIR), str(V2A_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from build_tactical_console import capture_preview_png, validate_html_self_contained
from latency_and_precision_benchmark import _plot_bullseye_summary

EVIDENCE_V3 = REPO_ROOT / "hardware" / "pdr_evidence" / "v3_fire_control_htk"
HTML_PATH = REPO_ROOT / "docs" / "qemws_tactical_console.html"
PREVIEW_V3_PNG = EVIDENCE_V3 / "tactical_console_v3_preview.png"

V3_TAB_CSS = """
/* --- QEMWS v3.0 3D Intercept & Fire-Control Tab --- */
.top-nav-tabs { display:flex; gap:8px; margin:10px 0 12px; flex-wrap:wrap; }
.nav-tab {
  font-family:var(--mono); font-size:11.5px; letter-spacing:0.04em;
  padding:8px 14px; border-radius:8px; border:1px solid #26354d;
  background:#0e1726; color:#94a3b8; cursor:pointer; transition:all 0.15s ease;
}
.nav-tab:hover { color:#e2e8f0; border-color:#38bdf8; }
.nav-tab.active { background:#0c2538; color:#38bdf8; border-color:#38bdf8; box-shadow:0 0 12px rgba(56,189,248,0.18); }
.v3-shell { display:none; flex-direction:column; gap:12px; }
.v3-shell.active { display:flex; }
.v3-grid { display:grid; grid-template-columns:1.35fr 1fr; gap:12px; }
@media (max-width: 980px) { .v3-grid { grid-template-columns:1fr; } }
.v3-canvas-box { width:100%; height:360px; display:block; background:#09101d; border-radius:8px; border:1px solid #1e2d44; touch-action:none; }
.v3-bullseye-box { width:100%; height:300px; display:block; background:#09101d; border-radius:8px; border:1px solid #1e2d44; }
.v3-wf-row { display:grid; grid-template-columns:165px 1fr 86px; gap:8px; align-items:center; margin:7px 0; font-family:var(--mono); font-size:11px; color:#cbd5e1; }
@media (max-width: 600px) { .v3-wf-row { grid-template-columns:120px 1fr 72px; font-size:10px; } }
.v3-wf-track { height:14px; background:#0b1322; border-radius:99px; border:1px solid #1e293b; overflow:hidden; position:relative; }
.v3-wf-fill { height:100%; border-radius:99px; }
.v3-wf-gate { position:absolute; top:0; bottom:0; width:2px; background:#ef4444; }
.v3-kpi-row { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:8px; }
.v3-kpi { background:#0c1424; border:1px solid #1e2d44; border-radius:8px; padding:10px 12px; }
.v3-kpi .k-lbl { font-family:var(--mono); font-size:10px; color:#64748b; text-transform:uppercase; }
.v3-kpi .k-val { font-family:var(--mono); font-size:17px; font-weight:700; color:#e2e8f0; margin-top:2px; }
.v3-kpi .k-sub { font-family:var(--mono); font-size:10px; color:#94a3b8; margin-top:2px; }
.v3-scen-bar { display:flex; gap:6px; flex-wrap:wrap; margin-bottom:8px; align-items:center; }
.v3-scen-btn {
  font-family:var(--mono); font-size:11px; padding:5px 10px; border-radius:6px;
  border:1px solid #26354d; background:#0e1726; color:#94a3b8; cursor:pointer;
}
.v3-scen-btn.active { background:#102a43; color:#22d3ee; border-color:#22d3ee; }
"""

V3_TAB_HTML = """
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
          <div class="v3-scen-bar" id="v3ScenBar"></div>
          <canvas id="intercept3dCanvas" class="v3-canvas-box" width="760" height="360"></canvas>
          <div style="display:flex; gap:10px; align-items:center; margin-top:8px; flex-wrap:wrap;">
            <button id="v3PlayBtn" class="btn-play" type="button">&#9654; PLAY</button>
            <input id="v3Scrub" type="range" min="0" max="100" value="0" style="flex:1; min-width:160px;" />
            <span id="v3FrameTxt" style="font-family:var(--mono); font-size:11px; color:#cbd5e1;">t = 0.00 s</span>
          </div>
          <div id="v3ScenMeta" style="font-family:var(--mono); font-size:10.5px; color:#94a3b8; margin-top:6px;"></div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-hdr">
          <span>Terminal Millimetre Bullseye (N=50 MC)</span>
          <span id="v3BullMeta" class="badge badge-ok">GATE &lt; 10.0 mm</span>
        </div>
        <div style="padding:10px;">
          <canvas id="bullseyeCanvas" class="v3-bullseye-box" width="520" height="300"></canvas>
          <div style="font-family:var(--mono); font-size:10.5px; color:#94a3b8; margin-top:8px;">
            Green dashed ring: <strong style="color:#10b981;">10.0 mm nominal HTK gate</strong> &bull;
            Plotted from exact <code>cpa_misses_mm_xyz</code> cross-section samples (no mocked points).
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
"""

V3_TAB_JS = """
<script>
(function() {
  const V3 = (typeof window !== "undefined" && window.v3TelemetryJson) ? window.v3TelemetryJson : null;
  if (!V3) return;

  const tabV2 = document.getElementById("tabV2aBtn");
  const tabV3 = document.getElementById("tabV3Btn");
  const v2Main = document.querySelector("main.main-grid");
  const v2Ctrl = document.querySelector("section.controls-bar");
  const v3Panel = document.getElementById("v3Panel");

  function setTab(mode) {
    const isV3 = (mode === "v3");
    if (tabV2) tabV2.classList.toggle("active", !isV3);
    if (tabV3) tabV3.classList.toggle("active", isV3);
    if (v2Main) v2Main.style.display = isV3 ? "none" : "";
    if (v2Ctrl) v2Ctrl.style.display = isV3 ? "none" : "";
    if (v3Panel) v3Panel.classList.toggle("active", isV3);
    if (isV3) { draw3D(); drawBullseye(); }
  }
  if (tabV2) tabV2.addEventListener("click", () => setTab("v2a"));
  if (tabV3) tabV3.addEventListener("click", () => setTab("v3"));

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
    ["Mode 4 RTL (v2.1)", st.mode4_rtl_max_ms, "#22d3ee", lat.rtl_v21_latency_ns.max_frame_end_latency_ns.toFixed(1) + " ns"],
    ["IMM-UKF Track Lock", st.imm_ukf_track_lock_ms, "#38bdf8", st.imm_ukf_track_lock_ms.toFixed(2) + " ms"],
    ["PIP + Threat ID", st.pip_trajectory_solve_ms + st.threat_id_ms, "#60a5fa", (st.pip_trajectory_solve_ms + st.threat_id_ms).toFixed(2) + " ms"],
    ["HMAC Auth Verify", st.hmac_auth_sign_verify_ms, "#818cf8", st.hmac_auth_sign_verify_ms.toFixed(3) + " ms"],
    ["Total Elec. (p99)", elP99, "#10b981", elP99.toFixed(2) + " ms"],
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
  'Physical propellant ignition &amp; canister exit delays are displayed separately for honest systems engineering.</div>';

  // Scenario buttons
  const sids = ["S1", "S2", "S3", "S4", "S5"];
  let curSid = "S5";
  let curIdx = 0;
  let playing = false;
  let timer = null;
  let yaw = 0.65;
  let pitch = 0.42;

  const scenBar = document.getElementById("v3ScenBar");
  sids.forEach((sid) => {
    const btn = document.createElement("button");
    btn.className = "v3-scen-btn" + (sid === curSid ? " active" : "");
    btn.textContent = sid + ": " + V3.scenarios[sid].short;
    btn.addEventListener("click", () => {
      curSid = sid;
      curIdx = 0;
      document.querySelectorAll(".v3-scen-btn").forEach((b, i) => b.classList.toggle("active", sids[i] === sid));
      syncScrub();
      draw3D();
      drawBullseye();
    });
    scenBar.appendChild(btn);
  });

  const c3d = document.getElementById("intercept3dCanvas");
  const ctx3 = c3d.getContext("2d");
  const cBull = document.getElementById("bullseyeCanvas");
  const ctxB = cBull.getContext("2d");
  const scrub = document.getElementById("v3Scrub");
  const playBtn = document.getElementById("v3PlayBtn");

  let drag = null;
  c3d.addEventListener("pointerdown", (e) => { drag = { x: e.clientX, y: e.clientY, yaw, pitch }; c3d.setPointerCapture(e.pointerId); });
  c3d.addEventListener("pointermove", (e) => {
    if (!drag) return;
    yaw = drag.yaw + (e.clientX - drag.x) * 0.008;
    pitch = Math.max(-0.2, Math.min(1.3, drag.pitch + (e.clientY - drag.y) * 0.006));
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
    return [w * 0.5 + x1 * scale, h * 0.56 - z2 * scale];
  }

  function draw3D() {
    const w = c3d.width, h = c3d.height;
    ctx3.clearRect(0, 0, w, h);
    ctx3.fillStyle = "#09101d";
    ctx3.fillRect(0, 0, w, h);

    const sc = V3.scenarios[curSid];
    const tr = sc.sample_trajectory;
    const n = tr.t_s.length;
    if (n === 0) return;
    const allPts = tr.target_enu_m.concat(tr.interceptor_enu_m);
    let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9, minZ = 1e9, maxZ = -1e9;
    allPts.forEach((p) => {
      if (p[0] < minX) minX = p[0]; if (p[0] > maxX) maxX = p[0];
      if (p[1] < minY) minY = p[1]; if (p[1] > maxY) maxY = p[1];
      if (p[2] < minZ) minZ = p[2]; if (p[2] > maxZ) maxZ = p[2];
    });
    const center = [(minX + maxX) * 0.5, (minY + maxY) * 0.5, (minZ + maxZ) * 0.5];
    const span = Math.max(maxX - minX, maxY - minY, maxZ - minZ, 500);
    const scale = Math.min(w, h) * 0.68 / span;

    // Ground reference grid
    ctx3.strokeStyle = "rgba(51,65,85,0.45)";
    ctx3.lineWidth = 1;
    for (let g = -2; g <= 2; g++) {
      const a = proj3([center[0] + g * span * 0.25, center[1] - span * 0.5, minZ], center, scale, w, h);
      const b = proj3([center[0] + g * span * 0.25, center[1] + span * 0.5, minZ], center, scale, w, h);
      ctx3.beginPath(); ctx3.moveTo(a[0], a[1]); ctx3.lineTo(b[0], b[1]); ctx3.stroke();
      const c = proj3([center[0] - span * 0.5, center[1] + g * span * 0.25, minZ], center, scale, w, h);
      const d = proj3([center[0] + span * 0.5, center[1] + g * span * 0.25, minZ], center, scale, w, h);
      ctx3.beginPath(); ctx3.moveTo(c[0], c[1]); ctx3.lineTo(d[0], d[1]); ctx3.stroke();
    }

    // Target path
    ctx3.strokeStyle = "#f43f5e";
    ctx3.lineWidth = 2.2;
    ctx3.beginPath();
    tr.target_enu_m.forEach((p, i) => {
      const q = proj3(p, center, scale, w, h);
      if (i === 0) ctx3.moveTo(q[0], q[1]); else ctx3.lineTo(q[0], q[1]);
    });
    ctx3.stroke();

    // Interceptor path
    ctx3.strokeStyle = "#38bdf8";
    ctx3.lineWidth = 2.2;
    ctx3.beginPath();
    tr.interceptor_enu_m.forEach((p, i) => {
      const q = proj3(p, center, scale, w, h);
      if (i === 0) ctx3.moveTo(q[0], q[1]); else ctx3.lineTo(q[0], q[1]);
    });
    ctx3.stroke();

    // Predicted Intercept Point (final CPA)
    const pipPt = proj3(tr.target_enu_m[n - 1], center, scale, w, h);
    ctx3.strokeStyle = "#10b981";
    ctx3.lineWidth = 2;
    ctx3.beginPath(); ctx3.arc(pipPt[0], pipPt[1], 8, 0, Math.PI * 2); ctx3.stroke();
    ctx3.fillStyle = "#10b981";
    ctx3.font = "11px monospace";
    ctx3.fillText("PIP / CPA", pipPt[0] + 10, pipPt[1] - 6);

    // Current animated markers
    const idx = Math.min(curIdx, n - 1);
    const tp = proj3(tr.target_enu_m[idx], center, scale, w, h);
    const ip = proj3(tr.interceptor_enu_m[idx], center, scale, w, h);
    ctx3.fillStyle = "#f43f5e"; ctx3.beginPath(); ctx3.arc(tp[0], tp[1], 5.5, 0, Math.PI * 2); ctx3.fill();
    ctx3.fillStyle = "#22d3ee"; ctx3.beginPath(); ctx3.arc(ip[0], ip[1], 5.5, 0, Math.PI * 2); ctx3.fill();

    // Legend
    ctx3.fillStyle = "#e2e8f0"; ctx3.font = "11px monospace";
    ctx3.fillText("TARGET (Red)  |  INTERCEPTOR (Cyan)  |  PIP (Green)", 12, 20);

    document.getElementById("v3PhaseBadge").textContent = tr.phase[idx];
    document.getElementById("v3FrameTxt").textContent =
      "t = " + tr.t_s[idx].toFixed(3) + " s | a = " + tr.interceptor_accel_g[idx].toFixed(1) + " g";
    document.getElementById("v3ScenMeta").textContent =
      sc.name + " | Mach " + sc.nominal_mach.toFixed(2) +
      " | Mean Miss: " + sc.miss_mean_mm.toFixed(3) + " mm | Max: " + sc.miss_max_mm.toFixed(3) +
      " mm | dV: " + sc.mean_divert_dv_used_mps.toFixed(1) + " m/s | Body-Hit: " + sc.body_hit_rate_pct.toFixed(0) + "%";
  }

  function drawBullseye() {
    const w = cBull.width, h = cBull.height;
    ctxB.clearRect(0, 0, w, h);
    ctxB.fillStyle = "#09101d";
    ctxB.fillRect(0, 0, w, h);
    const cx = w * 0.5, cy = h * 0.5;
    const sc = V3.scenarios[curSid];
    const maxRmm = Math.max(12.0, sc.miss_max_mm * 1.25);
    const rScale = Math.min(w, h) * 0.40 / maxRmm;

    // Crosshairs
    ctxB.strokeStyle = "rgba(71,85,105,0.45)";
    ctxB.lineWidth = 1;
    ctxB.beginPath(); ctxB.moveTo(0, cy); ctxB.lineTo(w, cy); ctxB.moveTo(cx, 0); ctxB.lineTo(cx, h); ctxB.stroke();

    // Concentric rings
    [2, 5, 10].forEach((mm) => {
      if (mm > maxRmm * 1.05) return;
      ctxB.save();
      ctxB.strokeStyle = (mm === 10) ? "#10b981" : "rgba(100,116,139,0.5)";
      ctxB.lineWidth = (mm === 10) ? 1.8 : 1;
      if (mm === 10) ctxB.setLineDash([5, 4]);
      ctxB.beginPath(); ctxB.arc(cx, cy, mm * rScale, 0, Math.PI * 2); ctxB.stroke();
      ctxB.restore();
      ctxB.fillStyle = (mm === 10) ? "#10b981" : "#64748b";
      ctxB.font = "10px monospace";
      ctxB.fillText(mm + " mm", cx + mm * rScale + 4, cy - 3);
    });

    // Plot all N=50 CPA points (real X/Y projections)
    const colors = { S1: "#22d3ee", S2: "#38bdf8", S3: "#818cf8", S4: "#a78bfa", S5: "#f43f5e" };
    sids.forEach((sid) => {
      const isCur = (sid === curSid);
      ctxB.fillStyle = isCur ? colors[sid] : "rgba(148,163,184,0.28)";
      V3.scenarios[sid].cpa_misses_mm_xyz.forEach((p) => {
        const px = cx + p[0] * rScale;
        const py = cy - p[1] * rScale;
        ctxB.beginPath(); ctxB.arc(px, py, isCur ? 3.5 : 2.0, 0, Math.PI * 2); ctxB.fill();
      });
    });

    ctxB.fillStyle = "#e2e8f0"; ctxB.font = "11px monospace";
    ctxB.fillText(curSid + " CPA Miss Scatter (dX vs dY, mm)", 12, 18);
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

  syncScrub();
  draw3D();
  drawBullseye();
})();
</script>
"""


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

    # Compact embedded JSON for v3.0 tab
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
                "miss_mean_mm": htk["scenarios"][sid]["miss_mean_mm"],
                "miss_p95_mm": htk["scenarios"][sid]["miss_p95_mm"],
                "miss_max_mm": htk["scenarios"][sid]["miss_max_mm"],
                "body_hit_rate_pct": htk["scenarios"][sid]["body_hit_rate_pct"],
                "mean_divert_dv_used_mps": htk["scenarios"][sid][
                    "mean_divert_dv_used_mps"
                ],
                "cpa_misses_mm_xyz": htk["scenarios"][sid]["cpa_misses_mm_xyz"],
                "sample_trajectory": htk["scenarios"][sid]["sample_trajectory"],
            }
            for sid in ("S1", "S2", "S3", "S4", "S5")
        },
    }
    safe_v3_json = json.dumps(embed_v3, separators=(",", ":")).replace("</", "<\\/")

    html = HTML_PATH.read_text(encoding="utf-8")
    # Avoid duplicating v3 injection if re-run
    if 'id="v3Panel"' in html:
        raise RuntimeError(
            "docs/qemws_tactical_console.html already contains v3Panel; regenerate from Track A build_tactical_console.py first."
        )

    nav_html = (
        '\n  <div class="top-nav-tabs" role="tablist" aria-label="QEMWS Console Views">\n'
        '    <button id="tabV2aBtn" class="nav-tab active" type="button">v2.2 Closed-Loop Modes 1&ndash;4</button>\n'
        '    <button id="tabV3Btn" class="nav-tab" type="button">v3.0 3D Intercept &amp; Fire-Control</button>\n'
        "  </div>\n"
    )
    html = html.replace("</style>", V3_TAB_CSS + "\n</style>", 1)
    html = html.replace("</header>", "</header>" + nav_html, 1)
    html = html.replace(
        "QEMWS v2.2 &mdash; Tactical Replay Console",
        "QEMWS v3.0 &mdash; Tactical Replay &amp; Fire-Control Console",
        1,
    )
    html = html.replace("</main>", "</main>\n" + V3_TAB_HTML, 1)
    v3_script_block = (
        f"\n<script>window.v3TelemetryJson = {safe_v3_json};</script>\n{V3_TAB_JS}\n"
    )
    html = html.replace("</body>", v3_script_block + "</body>", 1)

    HTML_PATH.write_text(html, encoding="utf-8")
    check = validate_html_self_contained(html)
    shot_ok, shot_src = capture_preview_png(HTML_PATH, PREVIEW_V3_PNG)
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
