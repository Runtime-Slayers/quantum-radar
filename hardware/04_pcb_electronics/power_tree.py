"""Stage S4: 700 W Multi-Domain Power Tree & Controlled-Impedance Stackup Verifier."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict

import numpy as np
import skrf as rf


STAGE_DIR = Path(__file__).resolve().parent

# Canonical 700.0 W Power Allocation matching Stage S0 CANONICAL_POWER_BREAKDOWN_W
SUBSYSTEM_LOADS_W: Dict[str, Dict[str, float | str]] = {
    "RF_Frontend_256ch_AESA_PA_LNA": {"rail": "28V_PA / 5V_LNA", "load_w": 260.0, "efficiency": 0.90},
    "Optical_Pump_532nm_Laser": {"rail": "12V_TEC / 5V_LD", "load_w": 140.0, "efficiency": 0.90},
    "Helmholtz_Bias_Trim_Driver": {"rail": "12V_COIL", "load_w": 25.0, "efficiency": 0.90},
    "RFSoC_ZU49DR_QTNSD_DSP": {"rail": "0.85V_INT / 1.8V / 1.2V_DDR", "load_w": 115.0, "efficiency": 0.90},
    "Photonic_Bus_Timepix3_Optics": {"rail": "3.3V_OPT / 1.8V_TPX", "load_w": 35.0, "efficiency": 0.90},
    "Cooling_Fans_Pumps_Ancillary": {"rail": "24V_COOL", "load_w": 55.0, "efficiency": 0.90},
}


def compute_power_tree() -> Dict[str, object]:
    """Compute exact 700.0 W power tree across Air (28 VDC), Sea (440 VAC), and Land (24 VDC)."""
    useful_dc_w = sum(float(v["load_w"]) for v in SUBSYSTEM_LOADS_W.values())
    assert math.isclose(useful_dc_w, 630.0, abs_tol=1e-6)
    conversion_loss_w = 70.0  # 630 W / 0.90 - 630 W = 70.0 W
    total_input_w = useful_dc_w + conversion_loss_w

    domain_buses = {
        "airborne_mil_std_704f_28vdc": {
            "nominal_v": 28.0,
            "steady_range_v": [22.0, 29.0],
            "transient_clamp_v": 50.0,
            "input_current_nom_a": total_input_w / 28.0,
            "input_current_worst_22v_a": total_input_w / 22.0,
            "front_end_stage": "EMI Filter + TVS (58V clamp) + Vicor DCM3623T50M53C2T70/26C2T70 (16-50V->48V/24V) isolated ChiP",
        },
        "naval_mil_std_1399_440vac_60hz": {
            "nominal_v_ll": 440.0,
            "frequency_hz": 60.0,
            "phases": 3,
            "pf_assumed": 0.96,
            "line_current_rms_a": total_input_w / (math.sqrt(3.0) * 440.0 * 0.96),
            "front_end_stage": "3-phase Vienna PFC rectifier -> 300-400 VDC -> Vicor DCM4623TD2H53E0T00 (200-420V->48V) ChiP",
        },
        "land_mil_std_1275e_24vdc": {
            "nominal_v": 24.0,
            "steady_range_v": [18.0, 32.0],
            "surge_clamp_v": 100.0,
            "input_current_nom_a": total_input_w / 24.0,
            "input_current_worst_18v_a": total_input_w / 18.0,
            "front_end_stage": "MIL-STD-1275E surge stopper (LTC4364) + boost/buck pre-regulator",
        },
    }

    return {
        "useful_subsystem_dc_w": useful_dc_w,
        "dc_dc_conversion_loss_w": conversion_loss_w,
        "total_prime_input_w": total_input_w,
        "overall_conversion_efficiency": useful_dc_w / total_input_w,
        "subsystems": SUBSYSTEM_LOADS_W,
        "domain_input_buses": domain_buses,
    }


def verify_microstrip_impedance_skrf(stackup_path: Path | None = None) -> Dict[str, float]:
    """Verify L1/L12 Rogers RO4350B microstrip impedance using skrf.media.MLine at 10 GHz."""
    path = stackup_path or (STAGE_DIR / "stackup_12layer.json")
    stack = json.loads(path.read_text(encoding="utf-8"))
    ms = stack["controlled_impedances"]["L1_microstrip_50ohm"]

    freq = rf.Frequency(10.0, 10.0, 1, unit="GHz")
    mline = rf.media.MLine(
        frequency=freq,
        w=ms["trace_width_mm"] * 1e-3,
        h=ms["h_mm"] * 1e-3,
        t=ms["copper_thickness_mm"] * 1e-3,
        ep_r=ms["er"],
        tand=ms["tan_d"],
        rho=1.72e-8,
    )
    z0_calc = float(np.real(mline.z0[0]))
    eps_eff = float(np.real(mline.ep_reff[0]))
    # Conductor + dielectric attenuation in dB/m from gamma.real
    alpha_db_per_m = float(np.real(mline.gamma[0]) * 8.685889638)
    return {
        "z0_10ghz_ohm": z0_calc,
        "target_z0_ohm": float(ms["target_z0_ohm"]),
        "z0_error_ohm": abs(z0_calc - float(ms["target_z0_ohm"])),
        "eps_eff": eps_eff,
        "loss_db_per_cm": alpha_db_per_m / 100.0,
    }
