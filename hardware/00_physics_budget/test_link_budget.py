"""Deterministic verification tests for Stage S0_PHYSICS_BUDGET."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


STAGE_DIR = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("s0_link_budget", STAGE_DIR / "link_budget.py")
assert _SPEC is not None and _SPEC.loader is not None
lb = importlib.util.module_from_spec(_SPEC)
sys.modules["s0_link_budget"] = lb
_SPEC.loader.exec_module(lb)


def test_bose_einstein_xband_300k():
    nb_exact, nb_rj = lb.bose_einstein_thermal_photons(10.0e9, 300.0)
    assert 624.0 < nb_exact < 625.0
    assert nb_rj > nb_exact
    assert abs(nb_rj - nb_exact) / nb_exact < 1e-3

    with pytest.raises(ValueError):
        lb.bose_einstein_thermal_photons(-1.0, 300.0)
    with pytest.raises(ValueError):
        lb.bose_einstein_thermal_photons(10.0e9, 0.0)


def test_friis_cascade_and_system_noise_temperature():
    rx = lb.friis_cascade(lb.DEFAULT_RX_CHAIN, t_ant_k=150.0)
    assert 2.4 < rx["nf_rx_db"] < 3.2
    assert 210.0 < rx["t_rec_k"] < 320.0
    assert rx["t_sys_k"] == pytest.approx(150.0 + rx["t_rec_k"], rel=1e-9)
    assert rx["total_rf_gain_db"] == pytest.approx(-1.2 + 28.0 + 12.0, rel=1e-6)


def test_no_signaling_theorem_partial_trace_invariance():
    for kappa in (0.0, 0.01, 0.5, 1.0):
        res = lb.verify_no_signaling_partial_trace(ns=0.02, kappa_target=kappa)
        assert res["no_signaling_holds"] is True
        assert res["rho_i_frobenius_delta"] < 1e-12
        assert res["rho_si_trace_after_cptp"] == pytest.approx(1.0, abs=1e-10)


def test_quantum_illumination_6db_chernoff_advantage():
    nb_exact, _ = lb.bose_einstein_thermal_photons(10.0e9, 300.0)
    # Deep low-brightness regime (N_S = 1e-5, N_B*N_S << 1) converges to +6.02 dB (4x)
    qcb_low = lb.quantum_vs_classical_chernoff(ns=1e-5, nb=nb_exact, kappa=0.01)
    assert qcb_low["quantum_advantage_db"] == pytest.approx(6.02, abs=0.05)
    assert 3.95 < qcb_low["error_exponent_ratio"] < 4.05
    assert qcb_low["xi_qcb_exact"] > qcb_low["xi_class_exact"] > 0.0

    # Higher-brightness regime (N_S = 0.01) retains >5 dB exact advantage
    qcb_hi = lb.quantum_vs_classical_chernoff(ns=0.01, nb=nb_exact, kappa=0.01)
    assert qcb_hi["quantum_advantage_db"] > 5.0


def test_classical_aesa_r4_scaling_and_clutter():
    contract = lb.SystemBaselineContract()
    rx = lb.friis_cascade(lb.DEFAULT_RX_CHAIN, t_ant_k=contract.antenna_temp_k)
    t_sys = float(rx["t_sys_k"])

    lb_25 = lb.classical_aesa_link_budget(contract, t_sys, range_km=25.0, rcs_m2=1.0)
    lb_50 = lb.classical_aesa_link_budget(contract, t_sys, range_km=50.0, rcs_m2=1.0)
    delta_db = lb_25["snr_db"] - lb_50["snr_db"]
    assert 12.0 < delta_db < 13.5
    # Pod closes 25 km link in single 10 ms CPI (14.6 dB >= 13 dB); 50 km needs 150 ms coherent dwell
    assert lb_25["detectable_13db_threshold"] is True
    contract_150ms = lb.SystemBaselineContract(cpi_integration_s=0.150)
    lb_50_150ms = lb.classical_aesa_link_budget(contract_150ms, t_sys, range_km=50.0, rcs_m2=1.0)
    assert lb_50_150ms["detectable_13db_threshold"] is True

    lb_rain = lb.classical_aesa_link_budget(contract, t_sys, range_km=50.0, rcs_m2=1.0, rain_rate_mm_hr=25.0)
    assert lb_rain["two_way_atm_loss_db"] > lb_50["two_way_atm_loss_db"]
    assert lb_rain["snr_db"] < lb_50["snr_db"]

    clutter = lb.clutter_model_xband(contract, t_sys)
    assert clutter["land_rolling_terrain"]["cnr_db"] > clutter["sea_state_4"]["cnr_db"]


def test_diamond_nv_bias_and_canonical_700w_budget():
    contract = lb.SystemBaselineContract()
    paths = lb.quantum_path_comparison(contract)
    pa = paths["path_a_room_temp_diamond_nv"]
    pb = paths["path_b_cryogenic_jpa_twpa"]

    assert 0.250 < pa["required_bias_field_tesla"] < 0.260
    assert pa["pod_integration_viable"] is True
    assert pb["pod_integration_viable"] is False
    assert pb["thermal_photons_per_mode"] < 1e-3

    specs = lb.generate_physics_specs(STAGE_DIR / "physics_specs.json")
    assert specs["total_power_w"] == pytest.approx(700.0, abs=1e-6)
    loaded = json.loads((STAGE_DIR / "physics_specs.json").read_text(encoding="utf-8"))
    assert loaded["contract"]["n_elements"] == 256
    assert loaded["contract"]["pod_mass_budget_kg"] == 72.0
