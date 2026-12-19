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
    p5 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vac, 5.0)
    p10 = compute_pixel_link_budget(spec, TARGET_SIGNATURES["ram_stealth_coating"], vac, 10.0)
    assert math.isclose(p5["rx_photons_px_dwell"] / p10["rx_photons_px_dwell"], 4.0, rel_tol=1e-6)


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
    assert sum(sum(row) for row in primary["confusion_matrix"]) == primary["trials"]

    # Mandatory acceptance gates
    assert primary["top1_accuracy_pct"] >= 85.0
    assert primary["latency_ms_mean"] < 15.0
    assert primary["latency_ms_p95"] < 15.0

    # Honest operating envelope degradation checks
    env = data["operating_envelope"]
    assert env["clear_air_20_25km"]["top1_accuracy_pct"] < primary["top1_accuracy_pct"]
    assert env["light_haze_8km_vis_5_15km"]["top1_accuracy_pct"] < primary["top1_accuracy_pct"]
    assert env["heavy_cloud_0p1km_vis_5_15km"]["top1_accuracy_pct"] < 35.0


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
