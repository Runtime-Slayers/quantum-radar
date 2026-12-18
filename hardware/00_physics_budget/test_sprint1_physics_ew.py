"""Sprint 1C Verification Tests: Dual-Mode Physics Lock & Raw IQ EW Simulator."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dual_mode_physics_lock import (
    compute_16subarray_feed_reconciliation,
    compute_idler_delay_loss_budget,
    compute_rydberg_passive_ew_receiver,
)
from ew_clutter_simulator import (
    generate_k_clutter_iq,
    sample_swerling_rcs,
    simulate_imm_ekf_rgpo_track,
    solve_stap_sinr_loss,
)
import numpy as np


def test_16subarray_feed_reconciliation_loss_and_nf() -> None:
    rec = compute_16subarray_feed_reconciliation()
    # Single-path 1:16 Wilkinson feed loss ~ 3.42 dB (never multiplied by 16 branches)
    assert 2.5 <= rec["l_feed_16way_db"] <= 4.5
    assert rec["rx_nf_reconciled_db"] > rec["rx_nf_ideal_db"]
    assert rec["tx_eirp_reconciled_dbw"] < rec["tx_eirp_ideal_dbw"]
    assert rec["two_way_corporate_feed_penalty_db"] > rec["l_feed_16way_db"]


def test_idler_delay_crossover_and_qcb_scaling() -> None:
    bud = compute_idler_delay_loss_budget()
    assert bud["qcb_crossover_eta_i"] == 0.25
    assert 5.0 <= bud["r_crossover_coax_lmr400_m"] <= 12.0
    assert bud["r_crossover_smf28_eom_fiber_m"] == 0.0
    assert bud["r_crossover_cryo_qmem_km"] > 100.0
    for row in bud["time_bandwidth_requirements"]:
        assert row["m_qi_qmem_1km"] < row["m_classical"]
        assert row["t_qi_500mhz_s"] < row["t_qi_100mhz_s"]


def test_rydberg_passive_ew_sensitivity_and_hpm_margin() -> None:
    ryd = compute_rydberg_passive_ew_receiver()
    assert ryd["frequency_coverage_ghz"] == [1.0, 40.0]
    assert 0.5 <= ryd["e_min_rms_nv_per_cm_rthz"] <= 100.0
    assert ryd["hpm_burnout_margin_db"] > 50.0


def test_swerling_k_clutter_stap_and_imm_ekf() -> None:
    rng = np.random.default_rng(1234)
    for sw in (0, 1, 2, 3, 4):
        rcs = sample_swerling_rcs(rng, sw, rcs_mean=0.05, n_pulses=32)
        assert rcs.shape == (32,)
        assert np.all(rcs > 0.0)

    k_iq = generate_k_clutter_iq(rng, shape_nu=1.2, n_pulses=16, n_cells=128, cnr_lin=100.0)
    assert k_iq.shape == (16, 128)
    assert np.iscomplexobj(k_iq)

    stap = solve_stap_sinr_loss()
    assert stap["notch_depth_db"] <= -25.0
    assert stap["median_passband_sinr_loss_db"] >= -2.5

    imm = simulate_imm_ekf_rgpo_track(seed=77)
    assert imm["imm_ekf_range_rmse_m"] < 20.0
    assert imm["classical_rgpo_pulloff_rmse_m"] > 200.0


def test_sprint1_pdr_artifacts_present_and_consistent() -> None:
    ev_dir = ROOT.parent / "pdr_evidence" / "sprint1"
    for fname in (
        "dual_mode_physics_report.json",
        "dual_mode_tradeoff.md",
        "idler_loss_and_envelope.png",
        "clutter_stap_cfar_metrics.json",
        "drfm_anti_spoof_results.csv",
        "roc_curves_ew.png",
        "stap_cfar_imm_diagnostics.png",
    ):
        fpath = ev_dir / fname
        assert fpath.exists(), f"Missing Sprint 1 evidence file: {fpath}"
        assert fpath.stat().st_size > 100

    report = json.loads((ev_dir / "dual_mode_physics_report.json").read_text(encoding="utf-8"))
    assert report["no_signaling_verified"] is True

    ew_metrics = json.loads((ev_dir / "clutter_stap_cfar_metrics.json").read_text(encoding="utf-8"))
    assert ew_metrics["cfar_metrics"]["target_detected_os_cfar"] is True
    p_s0_cl = ew_metrics["roc_summary_at_pfa_1e_6"]["Clean_Stealth_S0_SNR10dB_Classical"]
    p_s0_qm = ew_metrics["roc_summary_at_pfa_1e_6"]["Clean_Stealth_S0_SNR10dB_QuantumRydberg"]
    assert 0.05 <= p_s0_cl < p_s0_qm < 1.0
    assert ew_metrics["drfm_anti_spoofing"][0]["quantum_noise_drfm_reject_rate"] >= 0.80
