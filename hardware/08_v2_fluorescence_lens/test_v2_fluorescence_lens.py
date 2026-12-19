"""QEMWS v2 Mode 4 — Pytest Verification Suite.

Verifies:
1. Channel 4A (UV-LIF): No-signaling compliance, strictly Stokes-shifted emission,
   exact vacuum 1/R^2 scaling (1->10 km = 100x), monotonic decay across all weather
   regimes, daytime 1.56 ns TDC solar rejection, and honest heavy-cloud cutoff.
2. Channel 4B (Rydberg Lens): Real QuTiP steady-state Lindblad OBE trace preservation,
   positive Autler-Townes 780 nm fluorescence shift (delta_rho22 > 0), exact Rb-85
   transition frequencies, and honest Airy PSF diffraction-limit ordering.
3. Channel 4C (Aircraft Matcher): Zero hardcoded labels, 5x5 confusion matrix shape,
   Top-1 classification accuracy >= 85% at <= 15 km clear air, CPU inference latency
   < 15 ms/frame, and honest degradation at 20-25 km / haze / heavy cloud.
4. Channel 4D (V2 Optical Lens CAD): Exported STEP/STL/GLB/render exist, OpenCASCADE
   audit passes with 0 open shells, 0 invalid solids, 0 colliding pairs (> 0.001 mm^3).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
MODE4_DIR = Path(__file__).resolve().parent
EVIDENCE_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "v2_fluorescence_lens"
CAD_OUT_DIR = REPO_ROOT / "cad_output"

if str(MODE4_DIR) not in sys.path:
    sys.path.insert(0, str(MODE4_DIR))


def test_channel_4a_link_budget_and_no_signaling() -> None:
    json_path = EVIDENCE_DIR / "uv_lif_link_budget.json"
    png_path = EVIDENCE_DIR / "uv_lif_range_snr_curves.png"
    assert json_path.exists(), "Missing uv_lif_link_budget.json"
    assert png_path.exists(), "Missing uv_lif_range_snr_curves.png"

    data = json.loads(json_path.read_text(encoding="utf-8"))
    ns = data["no_signaling_compliance"]
    assert ns["requires_physical_returning_photons"] is True
    assert ns["zero_returning_photons_claim"] is False
    assert ns["stokes_shift_valid"] is True
    assert ns["electronic_rf_receiver_present"] is False

    checks = data["scaling_and_contrast_checks"]
    assert math.isclose(checks["vacuum_ratio_1km_to_10km"], 100.0, rel_tol=1e-4)
    assert math.isclose(checks["vacuum_ratio_10km_to_20km"], 4.0, rel_tol=1e-4)
    assert checks["all_regimes_monotonic_decreasing"] is True
    assert checks["ram_to_metal_band1_ratio"] > 5.0
    assert checks["solar_rejection_1p56ns_vs_1ms_db"] > 50.0

    # Honest heavy-cloud cutoff
    assert data["max_effective_ranges_km"]["heavy_cloud_0p1km"]["ram_total_snr_ge_5_km"] == 0.0
    assert data["max_effective_ranges_km"]["clear_air_elevated_5km"]["ram_total_snr_ge_5_km"] >= 12.0


def test_channel_4a_live_solver_sanity() -> None:
    from uv_lif_transceiver_sim import (
        TARGET_SIGNATURES,
        TransceiverSpec,
        WeatherRegime,
        compute_pixel_link_budget,
    )

    spec = TransceiverSpec()
    vac = WeatherRegime("vac", "Vacuum", 1e6, 0.0, 0.0, 0.0, "test")
    # Resolved target: exact 1/R^2 scaling (5 km -> 10 km = 4x)
    p5 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vac, 5.0)
    p10 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vac, 10.0)
    assert math.isclose(p5["rx_photons_px_dwell"] / p10["rx_photons_px_dwell"], 4.0, rel_tol=1e-6)
    # Unresolved target (fill_factor < 1): exact 1/R^4 radar scaling (100 km -> 200 km = 16x)
    p100 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vac, 100.0, target_area_m2=18.0)
    p200 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vac, 200.0, target_area_m2=18.0)
    assert p100["fill_factor"] < 1.0 and p200["fill_factor"] < 1.0
    assert math.isclose(p100["rx_photons_px_dwell"] / p200["rx_photons_px_dwell"], 16.0, rel_tol=1e-6)


def test_channel_4b_rydberg_qutip_obe_and_airy() -> None:
    json_path = EVIDENCE_DIR / "rydberg_lens_fluorescence.json"
    png_path = EVIDENCE_DIR / "rydberg_at_splitting_imaging.png"
    assert json_path.exists(), "Missing rydberg_lens_fluorescence.json"
    assert png_path.exists(), "Missing rydberg_at_splitting_imaging.png"

    data = json.loads(json_path.read_text(encoding="utf-8"))
    ns = data["no_signaling_compliance"]
    assert ns["requires_incoming_rf_field"] is True
    assert ns["electronic_rf_receiver_present"] is False
    assert ns["max_density_matrix_trace_error"] < 1e-12

    params = data["atomic_parameters"]
    assert 9.5 <= params["xband_freq_ghz"] <= 11.0
    assert 90.0 <= params["wband_freq_ghz"] <= 100.0

    at = data["autler_townes_results"]
    assert at["fluorescence_shift_delta_rho22"] > 0.01
    assert at["fluorescence_contrast_ratio"] > 2.0

    # Verify AC Stark shift sign matches Hamiltonian convention (drf < 0 => |2> shifts DOWN)
    stark = data["ac_stark_off_resonant_check"]
    assert stark["detuning_from_29D_30P_mhz"] < 0.0
    assert stark["ac_stark_shift_theory_mhz"] < 0.0
    assert math.isclose(stark["ac_stark_shift_measured_dc_dip_mhz"], stark["ac_stark_shift_theory_mhz"], abs_tol=1.0)
    assert stark["delta_rho_22_at_8mv_cm_94ghz_offres"] < 1e-5

    # Verify 2D imaging preview uses exact W-band dipole (NOT X-band 1800 e*a0!)
    img2d = data["imaging_2d_preview"]
    assert math.isclose(img2d["dipole_ea0"], params["wband_dipole_ea0"], rel_tol=1e-6)
    assert math.isclose(img2d["signal_freq_ghz"], params["wband_freq_ghz"], rel_tol=1e-3)

    # Verify Airy PSF diffraction ordering: 10 GHz > 94 GHz >> 355 nm
    audit = {row["band"]: row["cross_range_res_10km_m"] for row in data["diffraction_resolution_audit"]}
    res_10g = audit["X-band (10.0 GHz)"]
    res_94g = audit["W-band mmWave (94.0 GHz)"]
    res_uv = audit["UV-LIF Channel 4A (355 nm)"]
    assert res_10g > res_94g * 8.0
    assert res_94g > res_uv * 1000.0
    assert res_uv < 0.05  # < 5 cm diffraction limit at 10 km


def test_channel_4b_live_qutip_shift() -> None:
    from rydberg_fluorescence_lens_sim import rabi_mhz_from_e_field, solve_obe_point

    r_off, _, tr0 = solve_obe_point(0.0, 2.0, 6.0, 0.0)
    r_on, _, tr1 = solve_obe_point(0.0, 2.0, 6.0, rabi_mhz_from_e_field(5.0, 1800.0))
    assert tr0 < 1e-12 and tr1 < 1e-12
    assert r_on > r_off


def test_channel_4c_aircraft_matcher_gates() -> None:
    json_path = EVIDENCE_DIR / "aircraft_matcher_metrics.json"
    gal_path = EVIDENCE_DIR / "fluorescence_aircraft_gallery.png"
    cm_path = EVIDENCE_DIR / "aircraft_confusion_matrix.png"
    assert json_path.exists(), "Missing aircraft_matcher_metrics.json"
    assert gal_path.exists(), "Missing fluorescence_aircraft_gallery.png"
    assert cm_path.exists(), "Missing aircraft_confusion_matrix.png"

    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert data["zero_hardcoded_labels"] is True
    assert len(data["aircraft_classes"]) == 5

    primary = data["primary_clear_air_5_15km"]
    assert primary["trials"] >= 500
    assert len(primary["confusion_matrix"]) == 5
    assert all(len(row) == 5 for row in primary["confusion_matrix"])
    assert sum(sum(row) for row in primary["confusion_matrix"]) + primary["abstained_count"] == primary["trials"]
    assert primary["abstain_rate_pct"] < 5.0

    # Mandatory acceptance gates (single shared predicate)
    assert data["gates"]["latency_lt_15ms_p99"] is True
    assert data["gates"]["all_gates_pass"] is True
    assert primary["top1_accuracy_pct"] >= 85.0
    assert primary["latency_ms_mean"] < 15.0
    assert primary["latency_ms_p95"] < 15.0
    assert primary["latency_ms_p99"] < 15.0

    # Honest operating envelope degradation & cloud abstention checks
    env = data["operating_envelope"]
    assert env["clear_air_20_25km"]["top1_accuracy_pct"] < primary["top1_accuracy_pct"]
    assert env["clear_air_20_25km"]["abstain_rate_pct"] > 50.0
    assert env["light_haze_8km_vis_5_15km"]["top1_accuracy_pct"] < primary["top1_accuracy_pct"]
    assert env["light_haze_8km_vis_5_15km"]["abstain_rate_pct"] > 80.0
    assert env["heavy_cloud_0p1km_vis_5_15km"]["top1_accuracy_pct"] < 10.0
    assert env["heavy_cloud_0p1km_vis_5_15km"]["abstain_rate_pct"] >= 90.0


def test_channel_4c_live_cloud_rejection() -> None:
    import numpy as np
    from aircraft_fluorescence_matcher import (
        build_aircraft_model,
        extract_descriptors,
        render_two_band_frame,
    )
    from uv_lif_transceiver_sim import TransceiverSpec, build_weather_regimes

    spec = TransceiverSpec()
    cloud_w = {w.key: w for w in build_weather_regimes()}["heavy_cloud_0p1km"]
    c_f35 = build_aircraft_model("F-35A")
    rng = np.random.default_rng(1234)
    rejected = 0
    for _ in range(30):
        b1, b2, _ = render_two_band_frame(c_f35, spec, cloud_w, 10.0, 30.0, 20.0, 0.0, rng=rng, noisy=True)
        feat = extract_descriptors(b1, b2, 10000.0 * spec.ifov_rad)
        if not np.any(feat):
            rejected += 1
    assert rejected >= 27, f"Expected >=27/30 heavy-cloud frames rejected as noise, got {rejected}/30"


def test_channel_4d_v2_cad_artifacts_and_zero_collisions() -> None:
    audit_path = EVIDENCE_DIR / "v2_cad_collision_audit.json"
    step_path = CAD_OUT_DIR / "step" / "QEMWS_V2_Fluorescence_Lens_Module.step"
    stl_path = CAD_OUT_DIR / "stl" / "QEMWS_V2_Fluorescence_Lens_Module.stl"
    glb_path = CAD_OUT_DIR / "glb" / "QEMWS_V2_Fluorescence_Lens_Module.glb"
    iso_path = CAD_OUT_DIR / "renders" / "QEMWS_V2_Fluorescence_Lens_iso.png"

    for p in (audit_path, step_path, stl_path, glb_path, iso_path):
        assert p.exists(), f"Missing V2 CAD artifact: {p}"
        assert p.stat().st_size > 1000, f"Empty/tiny V2 CAD artifact: {p}"

    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    assert audit["leaf_solids"] >= 15
    assert audit["open_shells"] == 0
    assert audit["invalid_solids"] == 0
    assert audit["colliding_pairs_count"] == 0
    assert audit["pass"] is True

    # Live OpenCASCADE integrity verification on exported STEP file
    import build123d as bd
    from OCP.BRepCheck import BRepCheck_Analyzer

    comp = bd.import_step(str(step_path))
    solids = list(comp.solids())
    shells = list(comp.shells())
    assert len(solids) == audit["leaf_solids"]
    assert sum(1 for sh in shells if not bool(sh.wrapped.Closed())) == 0
    assert sum(1 for sol in solids if not BRepCheck_Analyzer(sol.wrapped).IsValid()) == 0
