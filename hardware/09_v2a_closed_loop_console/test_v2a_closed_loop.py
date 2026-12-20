"""QEMWS v2.2 (Track A) — WP 6C Pytest Verification Suite.

Verifies:
1. Real live execution of closed-loop physics & matcher modules (zero mocked labels,
   wrapper parity with upstream ``aircraft_fluorescence_matcher.classify_frame``).
2. Scenario 1: Mode 2 -> Mode 1/3 -> Mode 4 handoff ordering, < 10 m IMM-EKF RMSE,
   100% / >= 95% DRFM spoof rejection, honest CLOUD_ABSTAIN above 15 km, and
   correct F-35A stealth classification below 15 km (< 15 ms CPU latency).
3. Scenario 2: Real RAM-vs-metallic spectral Band-1 fluorescence separation vs S1.
4. Scenario 3: >= 95% honest Mode 4 cloud abstention with 0 false IDs and
   uninterrupted Mode 1-3 track (< 10 m RMSE, >= 95% DRFM rejection).
5. Self-contained tactical HTML5/Canvas console integrity: exists, valid embedded
   JSON with real 64x64 uint8 fluorescence frames, zero external http/https CDN
   links, and clean ``node --check`` JS syntax validation.
6. Edge cases: pure-noise heavy-cloud frame triggers honest abstention in
   ``classify_frame_with_probs``; ``TwoModelIMMEKF`` rejects high-offset unauthenticated
   spoof candidate; ``_quantize_64x64_pair`` keeps blank noise frames dark.
7. Unified 18/18 RVTM (``unified_rvtm_v2a.json``) has RTM-01..18 all PASS.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
WP6_DIR = Path(__file__).resolve().parent
MODE4_DIR = REPO_ROOT / "hardware" / "08_v2_fluorescence_lens"
EVIDENCE_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v2a_closed_loop"
HTML_PATH = REPO_ROOT / "docs" / "qemws_tactical_console.html"

for _p in (str(WP6_DIR), str(MODE4_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


def test_artifacts_exist() -> None:
    for p in (
        EVIDENCE_DIR / "engagement_telemetry.json",
        EVIDENCE_DIR / "closed_loop_summary.json",
        EVIDENCE_DIR / "closed_loop_mission_timeline.png",
        EVIDENCE_DIR / "tactical_console_preview.png",
        EVIDENCE_DIR / "unified_rvtm_v2a.json",
        HTML_PATH,
    ):
        assert p.exists(), f"Missing required WP6 artifact: {p}"
        assert p.stat().st_size > 100, f"Artifact unexpectedly small: {p}"


def test_no_hardcoded_classification_outputs_in_sim() -> None:
    src = (WP6_DIR / "closed_loop_engagement_sim.py").read_text(encoding="utf-8")
    # Ensure simulator imports real upstream modules and never hardcodes predicted_class literals
    for mod_name in (
        "aircraft_fluorescence_matcher",
        "uv_lif_transceiver_sim",
        "rydberg_fluorescence_lens_sim",
        "dual_mode_physics_lock",
        "ew_clutter_simulator",
        "link_budget",
    ):
        assert f"from {mod_name} import" in src, f"Missing live import from {mod_name}"
    assert not re.search(r"""predicted_class\s*=\s*["'](F-35A|J-20|Su-57|Rafale|Tejas Mk2)["']""", src)
    assert not re.search(r"""top5_probs\s*=\s*\{["']F-35A["']\s*:\s*0?\.[5-9]""", src)


def test_scenario1_handoff_drfm_and_clear_air_id() -> None:
    telemetry = json.loads((EVIDENCE_DIR / "engagement_telemetry.json").read_text(encoding="utf-8"))
    assert len(telemetry["scenarios"]) == 3
    s1 = telemetry["scenarios"][0]
    assert s1["scenario_id"] == "Stealth_Cloud_Ingress_DRFM"
    assert s1["n_steps"] >= 40
    sm = s1["summary"]

    # Mode handoff order: Mode 2 -> Mode 1/3 -> Mode 4 ID
    assert sm["first_mode2_step"] is not None
    assert sm["first_mode13_step"] is not None
    assert sm["first_mode4_id_step"] is not None
    assert sm["first_mode2_step"] < sm["first_mode13_step"] < sm["first_mode4_id_step"]

    # Tracking & DRFM rejection
    assert sm["final_imm_ekf_rmse_m"] < 10.0
    assert (sm["drfm_reject_rate_pct"] or 0.0) >= 95.0

    # Cloud abstention above 15 km
    cloud_frames = [f for f in s1["frames"] if f["range_km"] >= 15.0]
    assert len(cloud_frames) >= 20
    assert all(f["in_cloud"] for f in cloud_frames)
    assert all(f["mode4"]["status"] == "CLOUD_ABSTAIN" for f in cloud_frames)
    assert all(f["mode4"]["predicted_class"] is None for f in cloud_frames)

    # Clear-air stealth aircraft classification below 15 km + real 64x64 frames & latency
    rtl_closure = json.loads(
        (REPO_ROOT / "hardware" / "pdr_evidence" / "v2b_mode4_cdr" / "rtl" / "mode4_rtl_closure.json").read_text(
            encoding="utf-8"
        )
    )
    expected_rtl_ns = float(rtl_closure["simulation"]["max_frame_end_latency_ns"])
    clear_frames = [f for f in s1["frames"] if f["range_km"] < 15.0]
    assert len(clear_frames) >= 3
    assert sm["clear_le15_accuracy_pct"] >= 85.0
    assert sm["mode4_mean_latency_ms"] < 15.0
    for f in clear_frames:
        m4 = f["mode4"]
        assert m4["rtl_latency_ns"] == expected_rtl_ns
        assert len(m4["frame_b1_64"]) == 64 and len(m4["frame_b1_64"][0]) == 64
        assert len(m4["frame_b2_64"]) == 64 and len(m4["frame_b2_64"][0]) == 64
        if m4["status"] == "LOCKED_ID":
            assert math.isclose(sum(m4["top5_probs"].values()), 1.0, abs_tol=0.01)
            assert len(m4["cad_wireframe"]) > 10


def test_scenario2_ram_vs_metal_spectral_separation() -> None:
    telemetry = json.loads((EVIDENCE_DIR / "engagement_telemetry.json").read_text(encoding="utf-8"))
    s1, s2 = telemetry["scenarios"][0], telemetry["scenarios"][1]
    assert s2["scenario_id"] == "NonStealth_ClearAir_Duel"
    assert s2["n_steps"] >= 40
    assert s2["summary"]["final_imm_ekf_rmse_m"] < 10.0

    b1_ram = s1["summary"]["mean_classified_band1_ratio"]
    b1_met = s2["summary"]["mean_classified_band1_ratio"]
    assert b1_ram is not None and b1_met is not None
    assert b1_ram > b1_met + 0.10, f"Expected strong RAM-vs-metal separation, got {b1_ram} vs {b1_met}"

    # Verify early far-range non-stealth frames honestly abstain before plume/airframe SNR clears threshold
    early_abstain = [f for f in s2["frames"] if f["mode4"]["status"] == "RANGE_ABSTAIN"]
    assert len(early_abstain) >= 1
    # Verify close-range frames (< 8 km) lock Rafale cleanly
    close_frames = [f for f in s2["frames"] if f["range_km"] <= 8.0]
    assert close_frames and all(f["mode4"]["predicted_class"] == "Rafale" for f in close_frames)


def test_scenario3_all_weather_cloud_fallback() -> None:
    telemetry = json.loads((EVIDENCE_DIR / "engagement_telemetry.json").read_text(encoding="utf-8"))
    s3 = telemetry["scenarios"][2]
    assert s3["scenario_id"] == "Heavy_Cloud_AllWeather_Fallback"
    assert s3["n_steps"] >= 40
    sm = s3["summary"]
    assert sm["cloud_abstain_rate_pct"] >= 95.0
    assert sm["false_ids_in_cloud"] == 0
    assert sm["final_imm_ekf_rmse_m"] < 10.0
    assert (sm["drfm_reject_rate_pct"] or 0.0) >= 95.0
    assert sm["first_mode4_id_step"] is None


def test_live_matcher_wrapper_parity_and_edge_cases() -> None:
    from aircraft_fluorescence_matcher import (
        AIRCRAFT_NAMES,
        build_aircraft_model,
        build_template_bank,
        classify_frame,
        render_two_band_frame,
    )
    from closed_loop_engagement_sim import (
        TwoModelIMMEKF,
        _quantize_64x64_pair,
        classify_frame_with_probs,
    )
    from uv_lif_transceiver_sim import TransceiverSpec, build_weather_regimes

    spec = TransceiverSpec()
    weathers = {w.key: w for w in build_weather_regimes()}
    clouds = {n: build_aircraft_model(n) for n in AIRCRAFT_NAMES}
    bank = build_template_bank(clouds, spec, weathers["clear_air_elevated_5km"])

    # 1. Exact parity with upstream classify_frame() on a real noisy frame
    rng = np.random.default_rng(1234)
    b1, b2, _ = render_two_band_frame(
        clouds["F-35A"], spec, weathers["clear_air_elevated_5km"], 9.0, 42.0, 22.0, 4.0, rng=rng, noisy=True
    )
    px_m = 9000.0 * spec.ifov_rad
    c_ref, conf_ref = classify_frame(b1, b2, px_m, *bank)
    c_new, conf_new, probs = classify_frame_with_probs(b1, b2, px_m, *bank)
    assert c_ref == c_new
    assert math.isclose(conf_ref, conf_new, rel_tol=1e-9)
    assert probs.shape == (len(AIRCRAFT_NAMES),)
    assert math.isclose(float(probs.sum()), 1.0, abs_tol=1e-9)

    # 2. Pure heavy-cloud noise frame must honestly abstain (-1, 0.0, all zeros)
    b1_c, b2_c, _ = render_two_band_frame(
        clouds["J-20"], spec, weathers["heavy_cloud_0p1km"], 10.0, 120.0, 25.0, -5.0, rng=rng, noisy=True
    )
    c_cl, conf_cl, probs_cl = classify_frame_with_probs(b1_c, b2_c, 10000.0 * spec.ifov_rad, *bank)
    assert c_cl == -1 and conf_cl == 0.0 and float(probs_cl.sum()) == 0.0

    # 3. Quantizer edge case: real cloud noise frame with real bg noise std stays dark (mean < 40)
    from uv_lif_transceiver_sim import TARGET_SIGNATURES, compute_pixel_link_budget

    lk1 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], weathers["heavy_cloud_0p1km"], 10.0, band=1)
    lk2 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["jet_exhaust_plume"], weathers["heavy_cloud_0p1km"], 10.0, band=2, target_area_m2=6.0)
    nb1 = math.sqrt(lk1["bg_photons_px_dwell"] + lk1["dark_counts_px_dwell"])
    nb2 = math.sqrt(lk2["bg_photons_px_dwell"] + lk2["dark_counts_px_dwell"])
    u1, u2 = _quantize_64x64_pair(b1_c, b2_c, has_detection=False, noise_floor_b1=nb1, noise_floor_b2=nb2)
    assert len(u1) == 64 and len(u2) == 64
    assert float(np.mean(u1)) < 40.0 and float(np.mean(u2)) < 40.0

    # Also verify exported telemetry cloud frames stay genuinely dark
    telemetry = json.loads((EVIDENCE_DIR / "engagement_telemetry.json").read_text(encoding="utf-8"))
    s3_cloud = [f for f in telemetry["scenarios"][2]["frames"] if f["mode4"]["frame_b1_64"] is not None]
    assert s3_cloud
    for f in s3_cloud:
        assert float(np.mean(f["mode4"]["frame_b1_64"])) < 40.0
        assert float(np.mean(f["mode4"]["frame_b2_64"])) < 40.0

    # 4. IMM-EKF rejects unauthenticated high-offset DRFM spoof candidate
    imm = TwoModelIMMEKF(r0_m=50_000.0, v0_mps=-500.0, dt_s=1.0)
    est_r, _ = imm.step([(49_502.0, 0.92), (55_000.0, 0.001)])
    assert abs(est_r - 49_500.0) < 25.0

    # 5. Blom-Bar-Shalom IMM mixing shifts toward maneuvering model on high-G accel & stays locked
    imm_man = TwoModelIMMEKF(r0_m=40_000.0, v0_mps=-400.0, dt_s=1.0)
    r_m, v_m = 40_000.0, -400.0
    for step_k in range(12):
        accel = 0.0 if step_k < 4 else 40.0  # ~4G pull-up maneuver
        v_m += accel * 1.0
        r_m += v_m * 1.0
        est_r, _ = imm_man.step([(r_m, 0.93)])
        assert abs(est_r - r_m) < 40.0
    assert float(imm_man.mu[1]) > 0.5, f"Expected maneuvering model dominance, got mu={imm_man.mu}"

    # 6. Live IQ DRFM step rejects +20 dB coherent replay while preserving true target
    from closed_loop_engagement_sim import _run_iq_drfm_step

    iq_res = _run_iq_drfm_step(np.random.default_rng(77), True, 20.0, rgpo_offset_bins=24, vgpo_norm_doppler=0.05)
    assert iq_res["spoof_rejected"] is True
    assert iq_res["true_target_preserved"] is True
    assert iq_res["auth_true"] > 0.5 and iq_res["auth_spoof"] < 0.02


def test_tactical_console_html_integrity() -> None:
    from build_tactical_console import validate_html_self_contained

    html_text = HTML_PATH.read_text(encoding="utf-8")
    res = validate_html_self_contained(html_text)
    assert res["zero_cdn_verified"] is True, f"External CDN refs found: {res}"
    assert res["external_css_imports"] == []
    assert res["raw_http_urls"] == []
    assert res["network_calls"] == []
    assert res["telemetry_scenarios"] == 3
    assert res["node_syntax_checked"] is True
    assert res["node_returncode"] == 0
    # Ensure validator catches protocol-relative, @import, and fetch leaks
    for bad_snip in (
        '<script src="//cdn.example.com/lib.js"></script>',
        "<style>@import 'other.css';</style>",
        "<script>fetch('https://example.com');</script>",
    ):
        bad_html = html_text.replace("</body>", f"{bad_snip}</body>")
        assert validate_html_self_contained(bad_html)["zero_cdn_verified"] is False
    uppercase_script = html_text.replace("</body>", "<SCRIPT>const = ;</script \n bar></body>")
    try:
        validate_html_self_contained(uppercase_script)
    except RuntimeError as exc:
        assert "node --check failed" in str(exc)
    else:
        raise AssertionError("Uppercase script tags must be included in JavaScript syntax validation")
    # Ensure core tactical HUD labels are present
    for marker in ("ppiCanvas", "lensCanvas", "CLOUD_ABSTAIN", "RANGE_ABSTAIN", "CAD Wireframe", "DRFM Spoof Reject"):
        assert marker in html_text, f"Missing UI element/marker: {marker}"


def test_unified_rvtm_v2a_18_of_18_pass() -> None:
    rvtm = json.loads((EVIDENCE_DIR / "unified_rvtm_v2a.json").read_text(encoding="utf-8"))
    assert rvtm["total_requirements"] == 18
    assert rvtm["passed_requirements"] == 18
    assert rvtm["all_passed"] is True
    ids = [r["req_id"] for r in rvtm["requirements"]]
    assert ids == [f"RTM-{i:02d}" for i in range(1, 19)]
    assert all(r["pass"] is True for r in rvtm["requirements"])
