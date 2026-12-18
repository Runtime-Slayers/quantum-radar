#!/usr/bin/env python3
"""
QEMWS Sprint 2A Deterministic openEMS 3D FDTD Verification Suite
==================================================================
Verifies all openEMS 0.37.0 3D FDTD outputs in hardware/pdr_evidence/sprint2/em/:
  - Touchstone (.s1p / .s9p) loading & passivity (max singular value <= 1.0)
  - Mesh criterion delta <= lambda_g(12 GHz)/20 across unit cell, 3x3 array & radomes
  - Scan blindness margin (Active |S11| <= -6.0 dB out to 60 deg in E/H planes)
  - Subsea 60-bar half-wave window & fighter pod radome two-way loss budgets
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import skrf as rf

SCRIPT_DIR = Path(__file__).resolve().parent
EM_DIR = SCRIPT_DIR.parent / "pdr_evidence" / "sprint2" / "em"


def test_sprint2a_artifacts_present() -> None:
    expected = [
        "fdtd_unit_cell_0v.s1p",
        "fdtd_unit_cell_4v.s1p",
        "fdtd_unit_cell_8v.s1p",
        "fdtd_unit_cell_14v.s1p",
        "fdtd_unit_cell_20v.s1p",
        "fdtd_vs_skrf_comparison.json",
        "fdtd_unit_cell_s11_phase.png",
        "fdtd_subarray_3x3.s9p",
        "fdtd_subarray_coupling_report.json",
        "fdtd_subarray_coupling_arc.png",
        "fdtd_radome_window_report.json",
        "fdtd_radome_window_loss.png",
    ]
    for name in expected:
        p = EM_DIR / name
        assert p.exists() and p.stat().st_size > 200, f"Missing or empty Sprint 2A artifact: {p}"


def test_unit_cell_fdtd_touchstone_passivity_and_agility() -> None:
    rep = json.loads((EM_DIR / "fdtd_vs_skrf_comparison.json").read_text(encoding="utf-8"))
    assert rep["mesh_rule_satisfied"] is True
    assert rep["mesh_ro4350b_xy_mm"] <= rep["lambda_g_12ghz_over_20_mm"]
    assert rep["fdtd_phase_span_10ghz_deg"] >= 70.0
    assert rep["fdtd_peak_xband_phase_span_deg"] >= 120.0

    for st in rep["fdtd_bias_states"]:
        s1p = rf.Network(str(EM_DIR / st["s1p_file"]))
        sv = np.max(np.abs(s1p.s))
        assert sv <= 1.0001, f"Non-passive S1P {st['s1p_file']}: max|S11|={sv}"
        assert st["passivity_violations"] == 0
        assert st["ohmic_dielectric_loss_10ghz_db"] < 1.0


def test_subarray_3x3_s9p_passivity_coupling_and_scan_blindness() -> None:
    rep = json.loads((EM_DIR / "fdtd_subarray_coupling_report.json").read_text(encoding="utf-8"))
    assert rep["mesh_ro4350b_mm"] <= rep["lambda_g_12ghz_over_20_mm"]
    assert rep["scan_blindness_detected"] is False
    assert all(rep["gates"].values()), f"Subarray gates failed: {rep['gates']}"

    net = rf.Network(str(EM_DIR / "fdtd_subarray_3x3.s9p"))
    assert net.nports == 9
    sv_max = max(float(np.linalg.svd(net.s[i], compute_uv=False)[0]) for i in range(len(net.f)))
    assert sv_max <= 1.0, f"Non-passive S9P network: sv_max={sv_max}"
    # Reciprocity sanity check across all frequencies
    rec_err = max(float(np.max(np.abs(net.s[i] - net.s[i].T))) for i in range(len(net.f)))
    assert rec_err < 1e-5, f"Non-reciprocal S9P matrix: err={rec_err}"

    m = rep["metrics_10ghz"]
    assert m["s55_center_db"] <= -10.0
    assert m["s21_e_plane_db"] <= -18.0
    assert m["s41_h_plane_db"] <= -18.0
    assert rep["scan_angles"]["60deg"]["active_s11_e_db"] <= -10.0
    assert rep["scan_angles"]["60deg"]["active_s11_h_db"] <= -10.0


def test_radome_and_60bar_subsea_window_fdtd() -> None:
    rep = json.loads((EM_DIR / "fdtd_radome_window_report.json").read_text(encoding="utf-8"))
    assert all(rep["gates"].values()), f"Radome gates failed: {rep['gates']}"
    cases = {(c["material"], float(c["angle_deg"])): c for c in rep["cases"]}
    for cname in ("CVD_Diamond_22mm", "Sapphire_22mm", "CVD_Diamond_Tuned_25.16mm", "Sapphire_Tuned_24.45mm", "FighterPod_QuartzEpoxy_3p5mm"):
        assert (cname, 0.0) in cases, f"Missing radome FDTD 0-deg case: {cname}"
        assert cases[(cname, 0.0)]["mesh_rule_satisfied"] is True

    # Half-wave tuned 60-bar CVD Diamond outperforms untuned 22 mm sapphire dramatically
    assert cases[("CVD_Diamond_Tuned_25.16mm", 0.0)]["two_way_loss_10ghz_db"] < 0.25
    assert cases[("Sapphire_22mm", 0.0)]["two_way_loss_10ghz_db"] > 6.0
    assert cases[("FighterPod_QuartzEpoxy_3p5mm", 0.0)]["two_way_loss_10ghz_db"] < 3.0
