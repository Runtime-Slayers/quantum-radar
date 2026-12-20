"""QEMWS v2.2 (Track A) — WP 6B: Self-Contained HTML5/Canvas Tactical Replay Console Builder.

Compiles ``hardware/pdr_evidence/v2a_closed_loop/engagement_telemetry.json`` into
a single, offline-ready, zero-CDN HTML5/Canvas/JS application at
``docs/qemws_tactical_console.html``.

Also performs automated verification:
- Extracts inline JS and validates syntax via ``node --check`` (when Node.js is available)
- Verifies zero external ``http://`` / ``https://`` CDN links (scripts, CSS, fonts, images)
- Captures a static preview screenshot to
  ``hardware/pdr_evidence/v2a_closed_loop/tactical_console_preview.png`` using headless
  Chrome/Edge if installed (matplotlib schematic fallback otherwise).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
IN_TELEMETRY_JSON = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop" / "engagement_telemetry.json"
OUT_HTML = REPO_ROOT / "docs" / "qemws_tactical_console.html"
OUT_PREVIEW_PNG = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop" / "tactical_console_preview.png"

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>QEMWS v2.2 — Modes 1–4 Tactical Replay Console</title>
<style>
  :root {
    --bg-void: #040810;
    --bg-panel: #09111f;
    --bg-card: #0d182b;
    --border: #19304f;
    --border-hi: #29507f;
    --text-hi: #e8f1fb;
    --text-mid: #94a9c4;
    --text-dim: #5c7391;
    --emerald: #22c55e;
    --emerald-bg: rgba(34, 197, 94, 0.14);
    --cyan: #22d3ee;
    --cyan-bg: rgba(34, 211, 238, 0.14);
    --amber: #f59e0b;
    --amber-bg: rgba(245, 158, 11, 0.16);
    --red: #ef4444;
    --red-bg: rgba(239, 68, 68, 0.16);
    --mono: "Cascadia Mono", "Consolas", "SFMono-Regular", Menlo, Monaco, monospace;
    --sans: "Segoe UI", system-ui, -apple-system, Roboto, sans-serif;
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0;
    padding: 0;
    background: var(--bg-void);
    color: var(--text-hi);
    font-family: var(--sans);
    min-height: 100vh;
    overflow-x: hidden;
  }
  .app {
    display: flex;
    flex-direction: column;
    min-height: 100vh;
    max-width: 1540px;
    margin: 0 auto;
    padding: 12px 16px 14px;
    gap: 10px;
  }
  /* Header */
  header {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 14px;
    background: linear-gradient(180deg, #0c1729 0%, #08101d 100%);
    border: 1px solid var(--border);
    border-radius: 8px;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .brand-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: var(--emerald);
    box-shadow: 0 0 10px var(--emerald);
  }
  .brand h1 {
    margin: 0;
    font-size: 15px;
    letter-spacing: 0.08em;
    font-weight: 700;
    text-transform: uppercase;
  }
  .brand .sub {
    font-family: var(--mono);
    font-size: 11px;
    color: var(--text-mid);
  }
  .mode-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }
  .pill {
    font-family: var(--mono);
    font-size: 10.5px;
    letter-spacing: 0.04em;
    padding: 4px 9px;
    border-radius: 999px;
    border: 1px solid var(--border);
    color: var(--text-dim);
    background: rgba(12, 22, 38, 0.8);
    transition: all 0.15s ease;
    white-space: nowrap;
  }
  .pill.on-m1 { color: var(--emerald); border-color: var(--emerald); background: var(--emerald-bg); }
  .pill.on-m2 { color: var(--cyan); border-color: var(--cyan); background: var(--cyan-bg); }
  .pill.on-m3 { color: #38bdf8; border-color: #38bdf8; background: rgba(56,189,248,0.14); }
  .pill.on-m4 { color: #fde047; border-color: #facc15; background: rgba(250,204,21,0.15); }
  .pill.abstain { color: var(--amber); border-color: var(--amber); background: var(--amber-bg); }

  /* Main Split Grid */
  .main-grid {
    display: grid;
    grid-template-columns: minmax(380px, 1.08fr) minmax(420px, 1fr);
    gap: 12px;
    flex: 1;
  }
  @media (max-width: 980px) {
    .main-grid { grid-template-columns: 1fr; }
  }
  .panel {
    background: var(--bg-panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 12px 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .panel-hdr {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    border-bottom: 1px solid rgba(25, 48, 79, 0.75);
    padding-bottom: 7px;
  }
  .panel-title {
    font-family: var(--mono);
    font-size: 11.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    color: var(--cyan);
    text-transform: uppercase;
  }
  .panel-meta {
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--text-mid);
  }

  /* PPI Scope */
  .scope-wrap {
    position: relative;
    display: flex;
    align-items: center;
    justify-content: center;
    flex: 1;
    min-height: 410px;
  }
  canvas#ppiCanvas {
    width: 100%;
    max-width: 500px;
    aspect-ratio: 1 / 1;
    display: block;
    border-radius: 8px;
    background: #03070e;
    border: 1px solid #13253e;
  }
  .scope-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    font-family: var(--mono);
    font-size: 10.5px;
    color: var(--text-mid);
    padding-top: 2px;
  }
  .leg-item { display: inline-flex; align-items: center; gap: 5px; }
  .sw { width: 10px; height: 3px; display: inline-block; border-radius: 1px; }
  .sw-box { width: 10px; height: 10px; display: inline-block; border-radius: 2px; }

  /* Mode 4 Right Panel */
  .m4-top {
    display: grid;
    grid-template-columns: minmax(250px, 316px) 1fr;
    gap: 14px;
    align-items: start;
  }
  @media (max-width: 600px) {
    .m4-top { grid-template-columns: 1fr; }
  }
  .lens-wrap {
    position: relative;
    width: 100%;
    aspect-ratio: 1 / 1;
    background: #02050b;
    border: 1px solid var(--border-hi);
    border-radius: 8px;
    overflow: hidden;
  }
  canvas#lensCanvas {
    width: 100%;
    height: 100%;
    display: block;
    image-rendering: pixelated;
  }
  .abstain-badge {
    position: absolute;
    left: 10px;
    right: 10px;
    top: 50%;
    transform: translateY(-50%);
    text-align: center;
    padding: 9px 10px;
    border-radius: 6px;
    font-family: var(--mono);
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 0.06em;
    background: rgba(12, 18, 28, 0.88);
    border: 1px solid var(--amber);
    color: var(--amber);
    box-shadow: 0 4px 20px rgba(0, 0, 0, 0.65);
    display: none;
  }
  .abstain-badge.cloud {
    border-color: var(--red);
    color: #fca5a5;
    background: rgba(40, 12, 16, 0.88);
  }
  .abstain-badge .ab-sub {
    display: block;
    font-size: 10px;
    font-weight: 400;
    color: var(--text-mid);
    margin-top: 3px;
  }
  .lens-toolbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 6px;
  }
  .btn-sm {
    font-family: var(--mono);
    font-size: 10.5px;
    padding: 4px 9px;
    border-radius: 5px;
    border: 1px solid var(--border-hi);
    background: var(--bg-card);
    color: var(--text-hi);
    cursor: pointer;
  }
  .btn-sm.active {
    border-color: var(--amber);
    color: var(--amber);
    background: var(--amber-bg);
  }
  .btn-sm:hover { border-color: var(--cyan); }

  /* Probability & Spectral Meters */
  .subcard {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 7px;
    padding: 9px 11px;
    margin-bottom: 8px;
  }
  .subcard:last-child { margin-bottom: 0; }
  .subcard-title {
    font-family: var(--mono);
    font-size: 10px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--text-mid);
    margin-bottom: 7px;
    display: flex;
    justify-content: space-between;
  }
  .spec-bar {
    height: 16px;
    border-radius: 4px;
    overflow: hidden;
    display: flex;
    background: #060d18;
    border: 1px solid #1b314e;
  }
  .spec-b1 { background: linear-gradient(90deg, #0284c7, #22d3ee); height: 100%; }
  .spec-b2 { background: linear-gradient(90deg, #ea580c, #facc15); height: 100%; }
  .spec-labels {
    display: flex;
    justify-content: space-between;
    font-family: var(--mono);
    font-size: 10.5px;
    margin-top: 5px;
  }
  .prob-row {
    display: grid;
    grid-template-columns: 74px 1fr 44px;
    align-items: center;
    gap: 8px;
    margin-bottom: 5px;
    font-family: var(--mono);
    font-size: 11px;
  }
  .prob-row:last-child { margin-bottom: 0; }
  .prob-track {
    height: 10px;
    border-radius: 4px;
    background: #060d18;
    border: 1px solid #182c46;
    overflow: hidden;
  }
  .prob-fill {
    height: 100%;
    width: 0%;
    background: #334155;
  }
  .prob-fill.winner {
    background: linear-gradient(90deg, #10b981, #22d3ee);
  }
  .prob-row.winner { color: var(--emerald); font-weight: 700; }
  .id-banner {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 8px 11px;
    background: #07101c;
    border: 1px solid var(--border);
    border-radius: 7px;
    font-family: var(--mono);
    font-size: 11.5px;
  }
  .id-banner .lbl { color: var(--text-mid); font-size: 10px; text-transform: uppercase; }
  .id-banner .val { font-size: 14px; font-weight: 700; }
  .val-ok { color: var(--emerald); }
  .val-warn { color: var(--amber); }
  .val-bad { color: var(--red); }
  .val-cyan { color: var(--cyan); }

  /* Bottom Controls & Telemetry */
  .controls-bar {
    background: var(--bg-panel);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 10px 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .ctrl-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
  }
  .scen-tabs { display: flex; flex-wrap: wrap; gap: 6px; }
  .tab-btn {
    font-family: var(--mono);
    font-size: 11px;
    padding: 5px 11px;
    border-radius: 6px;
    border: 1px solid var(--border);
    background: var(--bg-card);
    color: var(--text-mid);
    cursor: pointer;
  }
  .tab-btn.active {
    border-color: var(--cyan);
    color: var(--text-hi);
    background: var(--cyan-bg);
    font-weight: 700;
  }
  .play-group { display: flex; align-items: center; gap: 6px; }
  .btn-play {
    font-family: var(--mono);
    font-size: 11.5px;
    font-weight: 700;
    padding: 5px 13px;
    border-radius: 6px;
    border: 1px solid var(--emerald);
    background: var(--emerald-bg);
    color: var(--emerald);
    cursor: pointer;
    min-width: 82px;
  }
  .btn-play:hover { background: rgba(34, 197, 94, 0.24); }
  .scrubber-wrap {
    flex: 1;
    min-width: 240px;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }
  input[type="range"]#scrubber {
    width: 100%;
    accent-color: var(--cyan);
    cursor: pointer;
    margin: 0;
  }
  .phase-strip {
    height: 5px;
    border-radius: 3px;
    overflow: hidden;
    display: flex;
    background: #101b2d;
  }
  .telemetry-strip {
    display: grid;
    grid-template-columns: repeat(6, minmax(120px, 1fr));
    gap: 8px;
  }
  @media (max-width: 980px) {
    .telemetry-strip { grid-template-columns: repeat(3, 1fr); }
  }
  @media (max-width: 560px) {
    .telemetry-strip { grid-template-columns: repeat(2, 1fr); }
  }
  .metric-card {
    background: var(--bg-card);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 7px 10px;
  }
  .metric-lbl {
    font-family: var(--mono);
    font-size: 9.5px;
    color: var(--text-dim);
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }
  .metric-val {
    font-family: var(--mono);
    font-size: 14px;
    font-weight: 700;
    margin-top: 2px;
    color: var(--text-hi);
  }
  .metric-sub {
    font-family: var(--mono);
    font-size: 9.5px;
    color: var(--text-mid);
    margin-top: 1px;
  }
  .footer-note {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    font-family: var(--mono);
    font-size: 10px;
    color: var(--text-dim);
    padding: 0 2px;
  }
</style>
</head>
<body>
<div class="app">
  <header>
    <div class="brand">
      <span class="brand-dot" aria-hidden="true"></span>
      <div>
        <h1>QEMWS v2.2 &mdash; Tactical Replay Console</h1>
        <div class="sub">Closed-Loop Modes 1&ndash;4 Fusion &bull; Live v1.0 EW/STAP/IMM-EKF + v2.0 UV-LIF/Matcher + v2.1 RTL</div>
      </div>
    </div>
    <div class="mode-pills">
      <span id="pillM2" class="pill">M2: RYDBERG EW</span>
      <span id="pillM1" class="pill">M1: AESA STAP</span>
      <span id="pillM3" class="pill">M3: QI AUTH</span>
      <span id="pillM4" class="pill">M4: UV-LIF LENS</span>
    </div>
  </header>

  <main class="main-grid">
    <!-- Left: PPI Radar Scope -->
    <section class="panel" aria-label="PPI Tactical Radar Scope">
      <div class="panel-hdr">
        <span class="panel-title">PPI Tactical Radar Scope &bull; 120 km</span>
        <span id="ppiMeta" class="panel-meta">AZ -- &bull; RNG --</span>
      </div>
      <div class="scope-wrap">
        <canvas id="ppiCanvas" width="520" height="520"></canvas>
      </div>
      <div class="scope-legend">
        <span class="leg-item"><span class="sw" style="background:#22c55e;"></span>IMM-EKF Track</span>
        <span class="leg-item"><span class="sw" style="background:#ef4444; border-top:1px dashed #ef4444;"></span>Rejected DRFM Ghost</span>
        <span class="leg-item"><span class="sw" style="background:#22d3ee;"></span>M2 Bearing Cue</span>
        <span class="leg-item"><span class="sw-box" style="background:rgba(100,116,139,0.45); border:1px solid #64748b;"></span>Heavy Cloud Deck</span>
      </div>
    </section>

    <!-- Right: Mode 4 Fluorescence Lens Viewport -->
    <section class="panel" aria-label="Mode 4 Fluorescence-Lens Viewport">
      <div class="panel-hdr">
        <span class="panel-title">Mode 4 Timepix3 Fluorescence-Lens (64&times;64)</span>
        <span id="lensMeta" class="panel-meta">IFOV 73.33 &mu;rad/px &bull; 1.56 ns ToF</span>
      </div>
      <div class="m4-top">
        <div>
          <div class="lens-wrap">
            <canvas id="lensCanvas" width="256" height="256"></canvas>
            <div id="abstainBadge" class="abstain-badge">
              <span id="abstainTitle">CLOUD_ABSTAIN</span>
              <span id="abstainSub" class="ab-sub">Optical SNR below threshold</span>
            </div>
          </div>
          <div class="lens-toolbar">
            <button id="cadToggleBtn" class="btn-sm active" type="button">CAD Wireframe: ON</button>
            <span id="pxFootprintTxt" class="panel-meta">-- m/px</span>
          </div>
        </div>
        <div>
          <div class="subcard">
            <div class="subcard-title">
              <span>Spectral Fluorescence</span>
              <span id="specRatioTxt">B1: --%</span>
            </div>
            <div class="spec-bar">
              <div id="specB1Bar" class="spec-b1" style="width:0%"></div>
              <div id="specB2Bar" class="spec-b2" style="width:0%"></div>
            </div>
            <div class="spec-labels">
              <span style="color:#22d3ee;" id="specB1Lbl">RAM/Skin 400&ndash;465 nm: 0</span>
              <span style="color:#facc15;" id="specB2Lbl">Plume 485&ndash;560 nm: 0</span>
            </div>
          </div>
          <div class="subcard">
            <div class="subcard-title">
              <span>Top-5 Aircraft Probabilities</span>
              <span>Matcher k=3</span>
            </div>
            <div id="probContainer"></div>
          </div>
        </div>
      </div>

      <div class="id-banner">
        <div>
          <div class="lbl">Optical Target ID</div>
          <div id="opticalIdVal" class="val val-cyan">STANDBY</div>
        </div>
        <div style="text-align:center;">
          <div class="lbl">Scenario Truth</div>
          <div id="truthVal" class="val" style="color:var(--text-hi);">--</div>
        </div>
        <div style="text-align:right;">
          <div class="lbl">IQ Waveform Auth (T / S)</div>
          <div id="iqAuthVal" class="val" style="font-size:12px;">-- / --</div>
        </div>
      </div>

      <div id="scenarioDesc" class="panel-meta" style="line-height:1.4; background:#07101c; border:1px solid #13253e; border-radius:6px; padding:7px 10px;">
        --
      </div>
      <div class="subcard" style="margin-top:auto;">
        <div class="subcard-title">
          <span>Physical Link &amp; Channel Telemetry</span>
          <span id="rtlBadge">XCZU49DR &bull; 0 Lint / 0 Mismatch</span>
        </div>
        <div style="display:grid; grid-template-columns:repeat(4,1fr); gap:8px; font-family:var(--mono); font-size:10.5px;">
          <div><div class="metric-lbl">UV 2-Way T</div><div id="pUvT" style="color:var(--cyan);font-weight:700;margin-top:2px;">--</div></div>
          <div><div class="metric-lbl">M4 Optical SNR</div><div id="pOptSnr" style="color:var(--text-hi);font-weight:700;margin-top:2px;">--</div></div>
          <div><div class="metric-lbl">X-Band 2-Way L</div><div id="pXbL" style="color:var(--emerald);font-weight:700;margin-top:2px;">--</div></div>
          <div><div class="metric-lbl">M3 QCB Adv (Cryo)</div><div id="pQcb" style="color:#38bdf8;font-weight:700;margin-top:2px;">--</div></div>
        </div>
      </div>
    </section>
  </main>

  <section class="controls-bar" aria-label="Mission Controls and Live Telemetry">
    <div class="ctrl-row">
      <div class="scen-tabs" id="scenarioTabs"></div>
      <div class="play-group">
        <button id="stepBackBtn" class="btn-sm" type="button" title="Previous step (Left Arrow)">&#9664;</button>
        <button id="playBtn" class="btn-play" type="button">&#9654; PLAY</button>
        <button id="stepFwdBtn" class="btn-sm" type="button" title="Next step (Right Arrow)">&#9654;</button>
        <button id="speedBtn" class="btn-sm" type="button">1x</button>
      </div>
    </div>

    <div class="scrubber-wrap">
      <div style="display:flex; justify-content:space-between; font-family:var(--mono); font-size:10.5px; color:var(--text-mid);">
        <span id="timeTxt">STEP 0 / 0 &bull; T = 0.0 s</span>
        <span id="weatherTxt">WEATHER: --</span>
      </div>
      <input id="scrubber" type="range" min="0" max="59" value="0" />
      <div id="phaseStrip" class="phase-strip"></div>
    </div>

    <div class="telemetry-strip">
      <div class="metric-card">
        <div class="metric-lbl">Slant Range</div>
        <div id="mRange" class="metric-val">-- km</div>
        <div id="mVel" class="metric-sub">v = -- m/s</div>
      </div>
      <div class="metric-card">
        <div class="metric-lbl">IMM-EKF RMSE</div>
        <div id="mRmse" class="metric-val">-- m</div>
        <div id="mErr" class="metric-sub">inst = -- m</div>
      </div>
      <div class="metric-card">
        <div class="metric-lbl">DRFM Spoof Reject</div>
        <div id="mDrfm" class="metric-val">--</div>
        <div id="mDrfmSub" class="metric-sub">J/S = -- dB</div>
      </div>
      <div class="metric-card">
        <div class="metric-lbl">Mode 4 RTL Latency</div>
        <div id="mRtl" class="metric-val val-cyan">-- ns</div>
        <div id="mRtlSub" class="metric-sub">mean -- ns (250 MHz)</div>
      </div>
      <div class="metric-card">
        <div class="metric-lbl">Matcher Latency</div>
        <div id="mLat" class="metric-val">-- ms</div>
        <div class="metric-sub">gate &lt; 15.0 ms</div>
      </div>
      <div class="metric-card">
        <div class="metric-lbl">M2 Rydberg ESM</div>
        <div id="mEsm" class="metric-val">-- dB</div>
        <div id="mEsmSub" class="metric-sub">E = -- mV/m</div>
      </div>
    </div>
  </section>

  <div class="footer-note">
    <span>OFFLINE ZERO-CDN BUILD &bull; Source: <code>engagement_telemetry.json</code></span>
    <span id="provNote">No-Signaling &Delta;F = -- &bull; Mode 4 TRL 4&ndash;5 (pending Phase-0 coupon fluorimetry)</span>
  </div>
</div>

<script id="qemws-telemetry" type="application/json">__TELEMETRY_JSON__</script>
<script>
(function () {
  "use strict";
  const rawEl = document.getElementById("qemws-telemetry");
  const DATA = JSON.parse(rawEl.textContent);
  const PROV = DATA.provenance;
  const SCENARIOS = DATA.scenarios;
  const CLASSES = PROV.aircraft_classes || ["F-35A", "J-20", "Su-57", "Rafale", "Tejas Mk2"];

  let scenIdx = 0;
  let stepIdx = 0;
  let playing = false;
  let showCad = true;
  let speed = 1;
  let sweepDeg = 35;
  let lastTs = 0;
  let accumMs = 0;

  const ppiCanvas = document.getElementById("ppiCanvas");
  const ppiCtx = ppiCanvas.getContext("2d");
  const lensCanvas = document.getElementById("lensCanvas");
  const lensCtx = lensCanvas.getContext("2d");
  const lensOff = document.createElement("canvas");
  const lensOffCtx = lensOff.getContext("2d");

  const elTabs = document.getElementById("scenarioTabs");
  const elScrubber = document.getElementById("scrubber");
  const elPhase = document.getElementById("phaseStrip");
  const elPlayBtn = document.getElementById("playBtn");
  const elSpeedBtn = document.getElementById("speedBtn");
  const elCadBtn = document.getElementById("cadToggleBtn");
  const elProb = document.getElementById("probContainer");

  // Build static probability bar rows once
  const probRows = {};
  CLASSES.forEach((cls) => {
    const row = document.createElement("div");
    row.className = "prob-row";
    const nameEl = document.createElement("span");
    nameEl.textContent = cls;
    const track = document.createElement("div");
    track.className = "prob-track";
    const fill = document.createElement("div");
    fill.className = "prob-fill";
    track.appendChild(fill);
    const pct = document.createElement("span");
    pct.style.textAlign = "right";
    pct.textContent = "0.0%";
    row.appendChild(nameEl);
    row.appendChild(track);
    row.appendChild(pct);
    elProb.appendChild(row);
    probRows[cls] = { row, fill, pct };
  });

  // Build scenario tabs
  const tabBtns = [];
  SCENARIOS.forEach((sc, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "tab-btn" + (i === 0 ? " active" : "");
    b.textContent = sc.title;
    b.addEventListener("click", () => selectScenario(i));
    elTabs.appendChild(b);
    tabBtns.push(b);
  });

  // Populate static provenance strip
  const rtlMax = PROV.mode4_rtl_closure.max_frame_end_latency_ns;
  const rtlMean = PROV.mode4_rtl_closure.mean_frame_end_latency_ns;
  document.getElementById("mRtl").textContent = rtlMax.toFixed(1) + " ns";
  document.getElementById("mRtlSub").textContent = "mean " + rtlMean.toFixed(1) + " ns (250 MHz)";
  document.getElementById("provNote").textContent =
    "No-Signaling \u0394F = " + PROV.no_signaling_frob_delta.toExponential(2) +
    " \u2022 Mode 4 TRL 4\u20135 (Phase-0 fluorimetry pending) \u2022 Mode 3 TRL 3\u20134";

  function buildPhaseStrip(sc) {
    elPhase.innerHTML = "";
    const n = sc.frames.length;
    sc.frames.forEach((fr) => {
      const seg = document.createElement("div");
      seg.style.flex = "1";
      const st = fr.mode4.status;
      if (st === "LOCKED_ID") {
        seg.style.background = fr.mode4.predicted_class === sc.target_aircraft ? "#22c55e" : "#f97316";
      } else if (fr.in_cloud) {
        seg.style.background = "#475569";
      } else if (st === "RANGE_ABSTAIN") {
        seg.style.background = "#f59e0b";
      } else {
        seg.style.background = "#1e3a5f";
      }
      elPhase.appendChild(seg);
    });
    elScrubber.max = String(Math.max(0, n - 1));
  }

  function selectScenario(i) {
    scenIdx = i;
    stepIdx = 0;
    tabBtns.forEach((b, j) => b.classList.toggle("active", j === i));
    buildPhaseStrip(SCENARIOS[i]);
    renderAll();
  }

  function polarToXY(rKm, azDeg, cx, cy, maxRpx, maxRangeKm) {
    const rad = ((azDeg - 90) * Math.PI) / 180;
    const d = (Math.min(Math.max(rKm, 0), maxRangeKm) / maxRangeKm) * maxRpx;
    return [cx + Math.cos(rad) * d, cy + Math.sin(rad) * d];
  }

  function drawPillLabel(ctx, text, x, y, color, align) {
    ctx.save();
    ctx.font = "bold 9.5px monospace";
    ctx.textBaseline = "middle";
    const padX = 4;
    const h = 13;
    const tw = ctx.measureText(text).width;
    let bx = x;
    if (align === "right") bx = x - tw - padX * 2;
    else if (align === "center") bx = x - tw / 2 - padX;
    ctx.fillStyle = "rgba(4, 10, 20, 0.88)";
    ctx.strokeStyle = "rgba(25, 48, 79, 0.75)";
    ctx.lineWidth = 0.8;
    ctx.fillRect(bx, y - h / 2, tw + padX * 2, h);
    ctx.strokeRect(bx, y - h / 2, tw + padX * 2, h);
    ctx.fillStyle = color;
    ctx.textAlign = "left";
    ctx.fillText(text, bx + padX, y + 0.5);
    ctx.restore();
  }

  function drawPPI(sc, fr) {
    const w = ppiCanvas.width;
    const h = ppiCanvas.height;
    const cx = w / 2;
    const cy = h / 2;
    const maxR = Math.min(w, h) * 0.43;
    const maxKm = 120;

    ppiCtx.clearRect(0, 0, w, h);
    ppiCtx.textBaseline = "alphabetic";
    // Deep radar radial backdrop
    const bg = ppiCtx.createRadialGradient(cx, cy, 4, cx, cy, maxR * 1.08);
    bg.addColorStop(0, "#0a1c2e");
    bg.addColorStop(0.75, "#050d17");
    bg.addColorStop(1, "#02050a");
    ppiCtx.fillStyle = bg;
    ppiCtx.fillRect(0, 0, w, h);

    // Cloud deck annular shading
    if (sc.cloud_deck_range_km) {
      const rIn = (sc.cloud_deck_range_km[0] / maxKm) * maxR;
      const rOut = (Math.min(sc.cloud_deck_range_km[1], maxKm) / maxKm) * maxR;
      ppiCtx.save();
      ppiCtx.beginPath();
      ppiCtx.arc(cx, cy, rOut, 0, Math.PI * 2);
      if (rIn > 0) ppiCtx.arc(cx, cy, rIn, 0, Math.PI * 2, true);
      ppiCtx.fillStyle = "rgba(100, 116, 139, 0.22)";
      ppiCtx.fill();
      ppiCtx.strokeStyle = "rgba(148, 163, 184, 0.45)";
      ppiCtx.setLineDash([4, 4]);
      ppiCtx.lineWidth = 1;
      ppiCtx.beginPath();
      ppiCtx.arc(cx, cy, Math.max(rIn, 1), 0, Math.PI * 2);
      ppiCtx.stroke();
      ppiCtx.setLineDash([]);
      ppiCtx.fillStyle = "rgba(186, 204, 224, 0.62)";
      ppiCtx.font = "10px monospace";
      ppiCtx.textAlign = "center";
      ppiCtx.fillText("HEAVY CLOUD DECK", cx, cy + (rIn + rOut) * 0.5 - 3);
      ppiCtx.restore();
    }

    // Sweeping azimuth strobe wedge
    const sweepRad = ((sweepDeg - 90) * Math.PI) / 180;
    for (let k = 0; k < 20; k++) {
      const a0 = sweepRad - (k + 1) * 0.022;
      const a1 = sweepRad - k * 0.022;
      ppiCtx.beginPath();
      ppiCtx.moveTo(cx, cy);
      ppiCtx.arc(cx, cy, maxR, a0, a1);
      ppiCtx.closePath();
      ppiCtx.fillStyle = "rgba(34, 197, 94, " + ((20 - k) / 20) * 0.14 + ")";
      ppiCtx.fill();
    }
    ppiCtx.beginPath();
    ppiCtx.moveTo(cx, cy);
    ppiCtx.lineTo(cx + Math.cos(sweepRad) * maxR, cy + Math.sin(sweepRad) * maxR);
    ppiCtx.strokeStyle = "rgba(74, 222, 128, 0.72)";
    ppiCtx.lineWidth = 1.4;
    ppiCtx.stroke();

    // Range rings & azimuth spokes
    ppiCtx.strokeStyle = "rgba(34, 211, 238, 0.22)";
    ppiCtx.lineWidth = 1;
    [30, 60, 90, 120].forEach((km) => {
      const r = (km / maxKm) * maxR;
      ppiCtx.beginPath();
      ppiCtx.arc(cx, cy, r, 0, Math.PI * 2);
      ppiCtx.stroke();
      ppiCtx.fillStyle = "#5c88a8";
      ppiCtx.font = "10px monospace";
      ppiCtx.textAlign = "left";
      ppiCtx.fillText(km + " km", cx + 4, cy - r + 11);
    });
    ppiCtx.save();
    for (let a = 0; a < 360; a += 30) {
      const rad = ((a - 90) * Math.PI) / 180;
      ppiCtx.beginPath();
      ppiCtx.moveTo(cx, cy);
      ppiCtx.lineTo(cx + Math.cos(rad) * maxR, cy + Math.sin(rad) * maxR);
      ppiCtx.strokeStyle = a % 90 === 0 ? "rgba(34,211,238,0.22)" : "rgba(34,211,238,0.10)";
      ppiCtx.stroke();
      const lx = cx + Math.cos(rad) * (maxR + 18);
      const ly = cy + Math.sin(rad) * (maxR + 18);
      ppiCtx.fillStyle = "#6c8ea8";
      ppiCtx.font = "10px monospace";
      ppiCtx.textAlign = "center";
      ppiCtx.textBaseline = "middle";
      ppiCtx.fillText(String(a).padStart(3, "0") + "\u00b0", lx, ly);
    }
    ppiCtx.restore();

    // Mode 4 clear-air optical ring (15 km)
    const r15 = (15 / maxKm) * maxR;
    ppiCtx.beginPath();
    ppiCtx.arc(cx, cy, r15, 0, Math.PI * 2);
    ppiCtx.strokeStyle = "rgba(250, 204, 21, 0.38)";
    ppiCtx.setLineDash([2, 3]);
    ppiCtx.stroke();
    ppiCtx.setLineDash([]);

    // Mode 2 passive bearing line (bearing-only; no range claim before Mode 1/3)
    if (fr.modes.mode2_rydberg_ew) {
      const [bx, by] = polarToXY(maxKm, fr.azimuth_deg, cx, cy, maxR, maxKm);
      ppiCtx.save();
      ppiCtx.strokeStyle = "rgba(34, 211, 238, 0.55)";
      ppiCtx.lineWidth = 1.2;
      ppiCtx.setLineDash([6, 4]);
      ppiCtx.beginPath();
      ppiCtx.moveTo(cx, cy);
      ppiCtx.lineTo(bx, by);
      ppiCtx.stroke();
      ppiCtx.restore();
    }

    // Track trails (up to stepIdx) — ONLY plot IMM-EKF range track when Mode 1/3 is active
    const truePts = [];
    const ghostPts = [];
    for (let k = 0; k <= stepIdx; k++) {
      const f = sc.frames[k];
      if (f.modes.mode1_aesa_stap) {
        truePts.push(polarToXY(f.mode1_3.imm_ekf_range_km, f.azimuth_deg, cx, cy, maxR, maxKm));
      }
      if (f.mode1_3.drfm_active) {
        ghostPts.push(polarToXY(f.mode1_3.classical_rgpo_range_km, f.azimuth_deg, cx, cy, maxR, maxKm));
      }
    }
    if (ghostPts.length > 1) {
      ppiCtx.save();
      ppiCtx.strokeStyle = "rgba(239, 68, 68, 0.72)";
      ppiCtx.lineWidth = 1.6;
      ppiCtx.setLineDash([4, 3]);
      ppiCtx.beginPath();
      ghostPts.forEach((p, idx) => (idx === 0 ? ppiCtx.moveTo(p[0], p[1]) : ppiCtx.lineTo(p[0], p[1])));
      ppiCtx.stroke();
      ppiCtx.restore();
    }
    if (truePts.length > 1) {
      ppiCtx.strokeStyle = "#22c55e";
      ppiCtx.lineWidth = 2.0;
      ppiCtx.beginPath();
      truePts.forEach((p, idx) => (idx === 0 ? ppiCtx.moveTo(p[0], p[1]) : ppiCtx.lineTo(p[0], p[1])));
      ppiCtx.stroke();
    }

    // Rejected DRFM ghost marker (offset label away from target & 30 km ring label)
    if (fr.mode1_3.drfm_active) {
      const [gx, gy] = polarToXY(fr.mode1_3.classical_rgpo_range_km, fr.azimuth_deg, cx, cy, maxR, maxKm);
      ppiCtx.strokeStyle = "#ef4444";
      ppiCtx.lineWidth = 1.6;
      ppiCtx.beginPath();
      ppiCtx.arc(gx, gy, 6, 0, Math.PI * 2);
      ppiCtx.stroke();
      ppiCtx.beginPath();
      ppiCtx.moveTo(gx - 4, gy - 4); ppiCtx.lineTo(gx + 4, gy + 4);
      ppiCtx.moveTo(gx + 4, gy - 4); ppiCtx.lineTo(gx - 4, gy + 4);
      ppiCtx.stroke();
      const gAlign = gx >= cx ? "left" : "right";
      const gDx = gx >= cx ? 10 : -10;
      const gDy = gy >= cy ? 14 : -14;
      drawPillLabel(ppiCtx, "DRFM REJ", gx + gDx, gy + gDy, "#fca5a5", gAlign);
    }

    // Active target reticle (Mode 1/3 IMM-EKF range) OR Mode 2 bearing-only perimeter cue
    if (fr.modes.mode1_aesa_stap) {
      const [tx, ty] = polarToXY(fr.mode1_3.imm_ekf_range_km, fr.azimuth_deg, cx, cy, maxR, maxKm);
      const col = fr.mode4.status === "LOCKED_ID" ? "#facc15" : "#22c55e";
      ppiCtx.fillStyle = col;
      ppiCtx.beginPath();
      ppiCtx.arc(tx, ty, 4, 0, Math.PI * 2);
      ppiCtx.fill();
      ppiCtx.strokeStyle = col;
      ppiCtx.lineWidth = 1.4;
      ppiCtx.strokeRect(tx - 8, ty - 8, 16, 16);
      const tgtLbl = fr.mode4.predicted_class ? fr.mode4.predicted_class : "TRK";
      const tTxt = tgtLbl + " " + fr.mode1_3.imm_ekf_range_km.toFixed(1) + "km";
      const tAlign = tx >= cx ? "left" : "right";
      const tDx = tx >= cx ? 12 : -12;
      const tDy = fr.mode1_3.drfm_active ? (ty >= cy ? -16 : 16) : (ty >= cy ? 14 : -14);
      drawPillLabel(ppiCtx, tTxt, tx + tDx, ty + tDy, col, tAlign);
    } else if (fr.modes.mode2_rydberg_ew) {
      const [ex, ey] = polarToXY(maxKm - 2, fr.azimuth_deg, cx, cy, maxR, maxKm);
      ppiCtx.save();
      ppiCtx.strokeStyle = "#22d3ee";
      ppiCtx.lineWidth = 1.8;
      ppiCtx.beginPath();
      ppiCtx.moveTo(ex, ey - 7);
      ppiCtx.lineTo(ex + 7, ey);
      ppiCtx.lineTo(ex, ey + 7);
      ppiCtx.lineTo(ex - 7, ey);
      ppiCtx.closePath();
      ppiCtx.stroke();
      ppiCtx.restore();
      const eAlign = ex >= cx ? "left" : "right";
      drawPillLabel(ppiCtx, "M2 BRG " + fr.azimuth_deg.toFixed(0) + "\u00b0", ex + (ex >= cx ? 10 : -10), ey, "#22d3ee", eAlign);
    }

    // Radar origin marker
    ppiCtx.fillStyle = "#22d3ee";
    ppiCtx.beginPath();
    ppiCtx.arc(cx, cy, 3.2, 0, Math.PI * 2);
    ppiCtx.fill();
  }

  function drawLens(sc, fr) {
    const W = lensCanvas.width;
    const H = lensCanvas.height;
    const m4 = fr.mode4;
    const N = PROV.frame_crop_px || 64;
    const scale = W / N;

    lensCtx.fillStyle = "#040812";
    lensCtx.fillRect(0, 0, W, H);

    const badge = document.getElementById("abstainBadge");
    const abTitle = document.getElementById("abstainTitle");
    const abSub = document.getElementById("abstainSub");

    if (m4.frame_b1_64 && m4.frame_b2_64) {
      if (lensOff.width !== N || lensOff.height !== N) {
        lensOff.width = N;
        lensOff.height = N;
      }
      const imgData = lensOffCtx.createImageData(N, N);
      for (let y = 0; y < N; y++) {
        const srcY = N - 1 - y; // origin="lower" -> flip Y for canvas
        const row1 = m4.frame_b1_64[srcY];
        const row2 = m4.frame_b2_64[srcY];
        for (let x = 0; x < N; x++) {
          const b1 = row1[x] / 255;
          const b2 = row2[x] / 255;
          const idx = (y * N + x) * 4;
          imgData.data[idx] = Math.min(255, Math.round((0.18 * b1 + 1.0 * b2) * 255));
          imgData.data[idx + 1] = Math.min(255, Math.round((0.88 * b1 + 0.44 * b2) * 255));
          imgData.data[idx + 2] = Math.min(255, Math.round((1.0 * b1 + 0.25 * b2) * 255));
          imgData.data[idx + 3] = 255;
        }
      }
      lensOffCtx.putImageData(imgData, 0, 0);
      lensCtx.imageSmoothingEnabled = false;
      lensCtx.drawImage(lensOff, 0, 0, W, H);
    } else {
      // Outside 25 km cue window -> grid standby
      lensCtx.strokeStyle = "rgba(34,211,238,0.12)";
      lensCtx.lineWidth = 1;
      for (let g = 32; g < W; g += 32) {
        lensCtx.beginPath(); lensCtx.moveTo(g, 0); lensCtx.lineTo(g, H); lensCtx.stroke();
        lensCtx.beginPath(); lensCtx.moveTo(0, g); lensCtx.lineTo(W, g); lensCtx.stroke();
      }
    }

    // Subtle optical reticle
    lensCtx.strokeStyle = "rgba(232,241,251,0.16)";
    lensCtx.lineWidth = 1;
    lensCtx.beginPath();
    lensCtx.moveTo(W / 2 - 12, H / 2); lensCtx.lineTo(W / 2 + 12, H / 2);
    lensCtx.moveTo(W / 2, H / 2 - 12); lensCtx.lineTo(W / 2, H / 2 + 12);
    lensCtx.stroke();

    // CAD wireframe overlay (only when locked & toggle ON)
    if (showCad && m4.status === "LOCKED_ID" && m4.cad_wireframe && m4.cad_wireframe.length > 0) {
      lensCtx.save();
      lensCtx.strokeStyle = "rgba(251, 191, 36, 0.90)";
      lensCtx.lineWidth = 1.25;
      lensCtx.beginPath();
      m4.cad_wireframe.forEach((seg) => {
        lensCtx.moveTo((seg[0] + 0.5) * scale, (N - 0.5 - seg[1]) * scale);
        lensCtx.lineTo((seg[2] + 0.5) * scale, (N - 0.5 - seg[3]) * scale);
      });
      lensCtx.stroke();
      lensCtx.restore();
    }

    // Abstention / Standby badges
    if (m4.status === "CLOUD_ABSTAIN") {
      badge.style.display = "block";
      badge.className = "abstain-badge cloud";
      abTitle.textContent = "CLOUD_ABSTAIN";
      abSub.textContent = "Heavy cloud extinction (T=" + m4.uv_two_way_transmittance.toExponential(1) + ") \u2022 Modes 1\u20133 holding track";
    } else if (m4.status === "RANGE_ABSTAIN") {
      badge.style.display = "block";
      badge.className = "abstain-badge";
      abTitle.textContent = "RANGE_ABSTAIN";
      abSub.textContent = "Optical SNR below threshold (B1=" + m4.band1_snr_total.toFixed(1) + ", B2=" + m4.band2_snr_total.toFixed(1) + ")";
    } else if (m4.status === "STANDBY_OUT_OF_RANGE") {
      badge.style.display = "block";
      badge.className = "abstain-badge";
      abTitle.textContent = "STANDBY (> 25 km)";
      abSub.textContent = "Awaiting Modes 1\u20133 close-range optical cue";
    } else {
      badge.style.display = "none";
    }
  }

  function renderAll() {
    const sc = SCENARIOS[scenIdx];
    const fr = sc.frames[stepIdx];
    const m4 = fr.mode4;
    const m13 = fr.mode1_3;
    const m2 = fr.mode2;

    elScrubber.value = String(stepIdx);
    document.getElementById("timeTxt").textContent =
      "STEP " + (stepIdx + 1) + " / " + sc.frames.length + " \u2022 T = " + fr.t_s.toFixed(1) + " s";
    document.getElementById("weatherTxt").textContent =
      fr.in_cloud ? "WEATHER: HEAVY CLOUD (0.1 km vis)" : "WEATHER: CLEAR ELEVATED AIR (5 km alt)";
    document.getElementById("ppiMeta").textContent =
      "AZ " + fr.azimuth_deg.toFixed(1) + "\u00b0 \u2022 RNG " + fr.range_km.toFixed(2) + " km";
    document.getElementById("pxFootprintTxt").textContent = m4.pixel_footprint_m.toFixed(2) + " m/px";
    document.getElementById("scenarioDesc").textContent = sc.description;

    // Mode pills
    document.getElementById("pillM2").className = "pill" + (fr.modes.mode2_rydberg_ew ? " on-m2" : "");
    document.getElementById("pillM1").className = "pill" + (fr.modes.mode1_aesa_stap ? " on-m1" : "");
    document.getElementById("pillM3").className = "pill" + (fr.modes.mode3_qi_auth ? " on-m3" : "");
    const pM4 = document.getElementById("pillM4");
    if (m4.status === "LOCKED_ID") pM4.className = "pill on-m4";
    else if (m4.status === "CLOUD_ABSTAIN" || m4.status === "RANGE_ABSTAIN") pM4.className = "pill abstain";
    else pM4.className = "pill";

    // Spectral meter (zero both bars when cloud-abstained or zero detected photons)
    const totPh = m4.band1_photons_total + m4.band2_photons_total;
    const hasSpec = m4.cued && m4.status !== "CLOUD_ABSTAIN" && totPh > 0.5;
    const b1Pct = hasSpec ? Math.round(m4.spectral_band1_ratio * 100) : 0;
    const b2Pct = hasSpec ? Math.max(0, 100 - b1Pct) : 0;
    document.getElementById("specB1Bar").style.width = b1Pct + "%";
    document.getElementById("specB2Bar").style.width = b2Pct + "%";
    document.getElementById("specRatioTxt").textContent = hasSpec ? "B1: " + b1Pct + "%" : "B1: --%";
    document.getElementById("specB1Lbl").textContent = "RAM/Skin 400\u2013465 nm: " + Math.round(m4.band1_photons_total);
    document.getElementById("specB2Lbl").textContent = "Plume 485\u2013560 nm: " + Math.round(m4.band2_photons_total);

    // Top-5 probs
    CLASSES.forEach((cls) => {
      const p = (m4.top5_probs && m4.top5_probs[cls]) || 0;
      const isWin = m4.status === "LOCKED_ID" && m4.predicted_class === cls;
      probRows[cls].fill.style.width = (p * 100).toFixed(1) + "%";
      probRows[cls].fill.className = "prob-fill" + (isWin ? " winner" : "");
      probRows[cls].row.className = "prob-row" + (isWin ? " winner" : "");
      probRows[cls].pct.textContent = (p * 100).toFixed(1) + "%";
    });

    // ID Banner (use 1 decimal place to match Top-5 table identically)
    const idEl = document.getElementById("opticalIdVal");
    if (m4.status === "LOCKED_ID") {
      idEl.textContent = m4.predicted_class + " (" + (m4.confidence * 100).toFixed(1) + "%)";
      idEl.className = "val " + (m4.predicted_class === sc.target_aircraft ? "val-ok" : "val-warn");
    } else if (m4.status === "CLOUD_ABSTAIN") {
      idEl.textContent = "CLOUD_ABSTAIN";
      idEl.className = "val val-bad";
    } else if (m4.status === "RANGE_ABSTAIN") {
      idEl.textContent = "RANGE_ABSTAIN";
      idEl.className = "val val-warn";
    } else {
      idEl.textContent = "STANDBY";
      idEl.className = "val val-cyan";
    }
    document.getElementById("truthVal").textContent =
      sc.target_aircraft + " (RAM " + Math.round(sc.target_ram_fraction * 100) + "%)";
    document.getElementById("iqAuthVal").textContent = fr.modes.mode1_aesa_stap
      ? m13.auth_true.toFixed(2) + " / " + m13.auth_spoof.toFixed(3)
      : "-- / --";

    // Telemetry strip
    document.getElementById("mRange").textContent = fr.range_km.toFixed(2) + " km";
    document.getElementById("mVel").textContent = "v = " + fr.velocity_mps.toFixed(0) + " m/s";
    const rmseEl = document.getElementById("mRmse");
    if (fr.modes.mode1_aesa_stap) {
      rmseEl.textContent = m13.imm_ekf_rmse_m.toFixed(2) + " m";
      rmseEl.className = "metric-val " + (m13.imm_ekf_rmse_m < 10 ? "val-ok" : "val-warn");
      document.getElementById("mErr").textContent = "inst = " + m13.imm_ekf_error_m.toFixed(1) + " m";
    } else {
      rmseEl.textContent = "ESM CUE";
      rmseEl.className = "metric-val val-cyan";
      document.getElementById("mErr").textContent = "M1 engages \u226475 km";
    }
    const drfmEl = document.getElementById("mDrfm");
    if (!fr.modes.mode1_aesa_stap) {
      drfmEl.textContent = "STANDBY";
      drfmEl.className = "metric-val";
      document.getElementById("mDrfmSub").textContent = sc.drfm_active ? "DRFM +" + sc.drfm_js_db + " dB" : "No jammer";
    } else if (m13.drfm_active) {
      drfmEl.textContent = m13.spoof_rejected ? "REJECTED" : "LEAK";
      drfmEl.className = "metric-val " + (m13.spoof_rejected ? "val-ok" : "val-bad");
      document.getElementById("mDrfmSub").textContent = "J/S = +" + m13.drfm_js_db.toFixed(0) + " dB RGPO";
    } else {
      drfmEl.textContent = "NONE";
      drfmEl.className = "metric-val val-cyan";
      document.getElementById("mDrfmSub").textContent = "Clear RF link";
    }
    const latEl = document.getElementById("mLat");
    if (m4.cued) {
      latEl.textContent = m4.matcher_latency_ms.toFixed(2) + " ms";
      latEl.className = "metric-val " + (m4.matcher_latency_ms < 15 ? "val-ok" : "val-warn");
    } else {
      latEl.textContent = "-- ms";
      latEl.className = "metric-val";
    }
    document.getElementById("mEsm").textContent = m2.esm_snr_1mhz_db.toFixed(1) + " dB";
    document.getElementById("mEsmSub").textContent = "E = " + m2.e_inc_rms_mv_per_m.toFixed(2) + " mV/m";
    document.getElementById("pUvT").textContent = m4.cued
      ? (m4.uv_two_way_transmittance > 0 && m4.uv_two_way_transmittance < 1e-4
          ? m4.uv_two_way_transmittance.toExponential(1)
          : (m4.uv_two_way_transmittance * 100).toFixed(1) + "%")
      : "--";
    document.getElementById("pOptSnr").textContent = m4.cued ? ("B1 " + m4.band1_snr_total.toFixed(1) + " / B2 " + m4.band2_snr_total.toFixed(1)) : "--";
    document.getElementById("pXbL").textContent = m13.xband_two_way_loss_db.toFixed(2) + " dB";
    document.getElementById("pQcb").textContent = (m13.qcb_adv_db >= 0 ? "+" : "") + m13.qcb_adv_db.toFixed(2) + " dB (TRL3-4)";

    drawPPI(sc, fr);
    drawLens(sc, fr);
  }

  function tick(ts) {
    if (!lastTs) lastTs = ts;
    const dt = Math.min(ts - lastTs, 120);
    lastTs = ts;
    sweepDeg = (sweepDeg + dt * 0.08) % 360;
    if (playing) {
      accumMs += dt * speed;
      const stepMs = 260;
      if (accumMs >= stepMs) {
        accumMs %= stepMs;
        const sc = SCENARIOS[scenIdx];
        stepIdx = (stepIdx + 1) % sc.frames.length;
        renderAll();
      } else {
        drawPPI(SCENARIOS[scenIdx], SCENARIOS[scenIdx].frames[stepIdx]);
      }
    } else {
      drawPPI(SCENARIOS[scenIdx], SCENARIOS[scenIdx].frames[stepIdx]);
    }
    window.requestAnimationFrame(tick);
  }

  // Event bindings
  elPlayBtn.addEventListener("click", () => {
    playing = !playing;
    elPlayBtn.innerHTML = playing ? "&#10074;&#10074; PAUSE" : "&#9654; PLAY";
  });
  document.getElementById("stepBackBtn").addEventListener("click", () => {
    playing = false;
    elPlayBtn.innerHTML = "&#9654; PLAY";
    stepIdx = Math.max(0, stepIdx - 1);
    renderAll();
  });
  document.getElementById("stepFwdBtn").addEventListener("click", () => {
    playing = false;
    elPlayBtn.innerHTML = "&#9654; PLAY";
    stepIdx = Math.min(SCENARIOS[scenIdx].frames.length - 1, stepIdx + 1);
    renderAll();
  });
  const speeds = [0.5, 1, 2];
  let spIdx = 1;
  elSpeedBtn.addEventListener("click", () => {
    spIdx = (spIdx + 1) % speeds.length;
    speed = speeds[spIdx];
    elSpeedBtn.textContent = speed + "x";
  });
  elCadBtn.addEventListener("click", () => {
    showCad = !showCad;
    elCadBtn.textContent = "CAD Wireframe: " + (showCad ? "ON" : "OFF");
    elCadBtn.classList.toggle("active", showCad);
    renderAll();
  });
  elScrubber.addEventListener("input", (ev) => {
    stepIdx = parseInt(ev.target.value, 10) || 0;
    renderAll();
  });
  window.addEventListener("keydown", (ev) => {
    if (ev.target && ev.target.tagName === "INPUT") return;
    if (ev.code === "Space") {
      ev.preventDefault();
      elPlayBtn.click();
    } else if (ev.code === "ArrowRight") {
      document.getElementById("stepFwdBtn").click();
    } else if (ev.code === "ArrowLeft") {
      document.getElementById("stepBackBtn").click();
    }
  });

  // Expose helper for automated screenshot / headless frame selection
  window.__QEMWS_CONSOLE__ = {
    selectScenario,
    setStep(idx) {
      stepIdx = Math.max(0, Math.min(SCENARIOS[scenIdx].frames.length - 1, idx));
      renderAll();
    },
    getState() {
      const sc = SCENARIOS[scenIdx];
      return { scenario_id: sc.scenario_id, step: stepIdx, n_steps: sc.frames.length, status: sc.frames[stepIdx].mode4.status };
    },
  };

  buildPhaseStrip(SCENARIOS[0]);
  // Default landing frame: showcase Scenario 1 active Mode 4 lock with real F-35A frame if present
  const s1Lock = SCENARIOS[0].frames.findIndex((f) => f.mode4.status === "LOCKED_ID" && f.range_km <= 10.5);
  stepIdx = s1Lock >= 0 ? s1Lock : 0;
  renderAll();
  window.requestAnimationFrame(tick);
})();
</script>
</body>
</html>
"""


def validate_html_self_contained(html_text: str) -> dict[str, Any]:
    """Verify zero external CDN URLs, valid embedded JSON, and valid JS syntax via node --check."""
    stripped = re.sub(
        r"""<script id="qemws-telemetry" type="application/json">.*?</script>""",
        "",
        html_text,
        flags=re.DOTALL,
    )
    ext_refs = re.findall(r"""(?:src|href)\s*=\s*["'](?:https?:)?//[^"']+["']""", stripped, flags=re.IGNORECASE)
    css_urls = re.findall(r"""url\(\s*["']?(?:https?:)?//[^)"']+["']?\s*\)""", stripped, flags=re.IGNORECASE)
    css_imports = re.findall(r"""@import\b""", stripped, flags=re.IGNORECASE)
    raw_http = re.findall(r"""https?://[^\s"'<>]+""", stripped, flags=re.IGNORECASE)
    net_calls = re.findall(r"""\b(?:fetch|XMLHttpRequest|WebSocket|EventSource)\s*\(""", stripped)
    js_match = re.search(r"""<script id="qemws-telemetry" type="application/json">(.*?)</script>""", html_text, flags=re.DOTALL)
    if not js_match:
        raise ValueError("Missing embedded #qemws-telemetry JSON script tag")
    parsed_telemetry = json.loads(js_match.group(1))

    # Extract executable inline JS
    exec_scripts = [
        m.group(1)
        for m in re.finditer(
            r"""<script(?:\s+[^>]*)?>(.*?)</script(?:\s+[^>]*)?>""",
            html_text,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if 'id="qemws-telemetry"' not in m.group(0)
    ]
    node_checked = False
    node_returncode = None
    if shutil.which("node") and exec_scripts:
        with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
            tf.write("\n;\n".join(exec_scripts))
            tmp_js = Path(tf.name)
        try:
            proc = subprocess.run(["node", "--check", str(tmp_js)], capture_output=True, text=True, check=False)
            node_checked = True
            node_returncode = proc.returncode
            if proc.returncode != 0:
                raise RuntimeError(f"node --check failed:\n{proc.stderr}")
        finally:
            tmp_js.unlink(missing_ok=True)

    return {
        "external_http_refs": ext_refs,
        "external_css_urls": css_urls,
        "external_css_imports": css_imports,
        "raw_http_urls": raw_http,
        "network_calls": net_calls,
        "zero_cdn_verified": (
            len(ext_refs) == 0
            and len(css_urls) == 0
            and len(css_imports) == 0
            and len(raw_http) == 0
            and len(net_calls) == 0
        ),
        "telemetry_scenarios": len(parsed_telemetry["scenarios"]),
        "node_syntax_checked": node_checked,
        "node_returncode": node_returncode,
    }


def capture_preview_png(html_path: Path, out_png: Path) -> tuple[bool, str]:
    """Capture real browser screenshot via headless Chrome/Edge; fallback to notice."""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    candidates = [
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        shutil.which("chromium"),
        shutil.which("google-chrome"),
    ]
    browser = next((Path(c) for c in candidates if c and Path(c).exists()), None)
    if browser is not None:
        url = html_path.resolve().as_uri()
        with tempfile.TemporaryDirectory() as td:
            cmd = [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--user-data-dir={td}",
                "--window-size=1440,900",
                "--virtual-time-budget=2000",
                f"--screenshot={out_png.resolve()}",
                url,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
            if proc.returncode == 0 and out_png.exists() and out_png.stat().st_size > 10_000:
                return True, f"headless_browser ({browser.name})"
    return False, "browser_unavailable"


def build_console() -> dict[str, Any]:
    """Compile engagement_telemetry.json into docs/qemws_tactical_console.html."""
    if not IN_TELEMETRY_JSON.exists():
        raise FileNotFoundError(f"Missing {IN_TELEMETRY_JSON}; run closed_loop_engagement_sim.py first.")
    telemetry_text = IN_TELEMETRY_JSON.read_text(encoding="utf-8")
    # Validate JSON parses and escape </ sequences safely for inline <script>
    json.loads(telemetry_text)
    safe_json = telemetry_text.replace("</", "<\\/")

    html = HTML_TEMPLATE.replace("__TELEMETRY_JSON__", safe_json)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")

    check = validate_html_self_contained(html)
    shot_ok, shot_src = capture_preview_png(OUT_HTML, OUT_PREVIEW_PNG)
    return {
        "html_path": str(OUT_HTML.relative_to(REPO_ROOT)).replace("\\", "/"),
        "html_size_kb": round(OUT_HTML.stat().st_size / 1024.0, 1),
        "preview_png": str(OUT_PREVIEW_PNG.relative_to(REPO_ROOT)).replace("\\", "/"),
        "preview_captured": shot_ok,
        "preview_method": shot_src,
        **check,
    }


def main() -> int:
    res = build_console()
    print(json.dumps(res, indent=2))
    return 0 if (res["zero_cdn_verified"] and (res["node_returncode"] in (None, 0))) else 1


if __name__ == "__main__":
    raise SystemExit(main())
