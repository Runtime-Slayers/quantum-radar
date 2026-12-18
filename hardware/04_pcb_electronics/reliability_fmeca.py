"""Stage U5 MIL-HDBK-217F MTBF Reliability Prediction & FMECA Analyzer."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List


STAGE_DIR = Path(__file__).resolve().parent

# MIL-HDBK-217F Notice 2 Environment Stress Multipliers (pi_E) & Base Failure Rates (lambda_b, FPMH = per 1e6 hr)
ENV_FACTORS: Dict[str, float] = {
    "Airborne_Uninhabited_Fighter_AUF": 12.0,
    "Naval_Sheltered_Mast_NS": 4.0,
    "Subsea_Pressure_Hull_NU": 6.0,
    "Ground_Mobile_TEL_GM": 9.3,
}

# Serial reliability blocks for a single 700 W QEMWS transceiver channel/pod assembly
# Temperatures grounded in Stage U4 3D FEM steady state (+55 C ambient -> Max Tj=81.17 C)
RELIABILITY_BLOCKS: List[Dict[str, Any]] = [
    {"ref": "U_RFSOC", "name": "XCZU49DR RFSoC + DDR4 + LMK04828", "qty": 1, "lambda_b_fpmh": 0.42, "pi_T": 2.4, "pi_Q": 1.0, "criticality": "CAT-I"},
    {"ref": "U_PA", "name": "16x QPA1111 GaN PA MMICs (Parallel/Degraded)", "qty": 16, "lambda_b_fpmh": 0.14, "pi_T": 3.1, "pi_Q": 1.0, "redundancy_k_of_n": "12/16 (graceful -2.5dB deg)", "eff_series_mult": 2.0},
    {"ref": "U_LNA_SW", "name": "16x QPA2609 LNA + ADRF5020 T/R Switches", "qty": 16, "lambda_b_fpmh": 0.055, "pi_T": 1.8, "pi_Q": 1.0, "eff_series_mult": 2.0},
    {"ref": "U_MIX_PLL", "name": "HMC521ALC4 Mixers + ADF5355 LO", "qty": 5, "lambda_b_fpmh": 0.075, "pi_T": 1.9, "pi_Q": 1.0, "eff_series_mult": 5.0},
    {"ref": "D_VAR_DRV", "name": "256x Varactors + 8x AD5372 + 32x OPA211 Drivers", "qty": 296, "lambda_b_fpmh": 0.012, "pi_T": 1.5, "pi_Q": 1.0, "eff_series_mult": 40.0},
    {"ref": "D_PUMP", "name": "532 nm CW OBIS DPSS Laser + ADN8834 TEC", "qty": 1, "lambda_b_fpmh": 1.85, "pi_T": 2.8, "pi_Q": 1.5, "eff_series_mult": 1.0},
    {"ref": "U_BRICK", "name": "Vicor DCM3623 48V/24V ChiPs + LTC4364 + LTM4644 POLs", "qty": 10, "lambda_b_fpmh": 0.11, "pi_T": 1.7, "pi_Q": 1.0, "eff_series_mult": 6.0},
    {"ref": "PUMP_COOL", "name": "Micropump GA-T23 + Liquid Cold-Plate Loop", "qty": 1, "lambda_b_fpmh": 1.40, "pi_T": 1.4, "pi_Q": 1.5, "eff_series_mult": 1.0},
    {"ref": "J_OPT_SEAL", "name": "QSFP28 Optical Transceivers + Seals/Penetrators", "qty": 3, "lambda_b_fpmh": 0.18, "pi_T": 1.3, "pi_Q": 1.0, "eff_series_mult": 3.0},
]

FMECA_ITEMS: List[Dict[str, str]] = [
    {
        "id": "FM-01",
        "subsystem": "RF Front-End (QPA1111 / QPA2609)",
        "failure_mode": "GaN PA gate bias latch / LNA ESD overdrive from nearby emitter",
        "local_effect": "Single subarray tile RF output loss (-0.5 dB array gain)",
        "system_effect": "Graceful beam sidelobe +0.8 dB degradation (<12% range loss)",
        "severity": "III (Marginal)",
        "occurrence": "Occasional",
        "detection": "Built-in directional coupler VSWR + drain-current telemetry in ZU49DR",
        "mitigation": "ADRF5020 limiter protection + per-PA drain switch + Taylor weight recalibration",
    },
    {
        "id": "FM-02",
        "subsystem": "RFSoC & QTNSD Correlator (XCZU49DR)",
        "failure_mode": "SEU / DDR4 ECC double-bit upset at 15 km altitude",
        "local_effect": "Corrupted QTNSD filter weight or AXI-S DMA stall",
        "system_effect": "Temporary loss of track update (>16.5 us watchdog)",
        "severity": "II (Critical)",
        "occurrence": "Remote",
        "detection": "Xilinx SEM IP scrubber + AXI4-Stream tlast timeout watchdog",
        "mitigation": "TMR on QTNSD FSM + DDR4 inline ECC + <50 ms warm PL partial reconfiguration",
    },
    {
        "id": "FM-03",
        "subsystem": "532 nm Optical Pump & NV Cavity",
        "failure_mode": "LD thermal drift / mode-hop reducing NV spin polarization",
        "local_effect": "Loss of TMSV quantum correlation contrast",
        "system_effect": "Quantum layer offline; radar reverts autonomously to TRL 8 AESA mode",
        "severity": "III (Marginal)",
        "occurrence": "Occasional",
        "detection": "Timepix3 fluorescence photon-count drop + ADN8834 TEC thermistor",
        "mitigation": "Dual-loop TEC PID lock + zero-downtime classical AESA cueing fallback",
    },
    {
        "id": "FM-04",
        "subsystem": "Varactor Bias Rail (AD5372 / OPA211)",
        "failure_mode": "DAC rail short or 20 V ripple exceeding 50 mV",
        "local_effect": "Phase-shifter bank locked to fixed beam angle",
        "system_effect": "Loss of electronic +/-60 deg scan agility on affected 32-cell bank",
        "severity": "II (Critical)",
        "occurrence": "Remote",
        "detection": "DAC readback ADC loop + 10 GHz calibration tone monitor",
        "mitigation": "Current-limited 100 ohm + 10 nH choke bias-T + segmented 8-bank power switches",
    },
    {
        "id": "FM-05",
        "subsystem": "700 W Power Supply (Vicor DCM3623 / LTC4364)",
        "failure_mode": "MIL-STD-704F/1275E 100 V load-dump spike or brick over-temp",
        "local_effect": "Bus brownout or brick thermal shutdown above 100 C",
        "system_effect": "Complete radar shutdown unless backup rail switches cleanly",
        "severity": "I (Catastrophic to Mission)",
        "occurrence": "Improbable",
        "detection": "LTC4364 fault flag + PMBus brick status over I2C to ZU49DR",
        "mitigation": "N+1 shared 48V/24V ChiP architecture + TVS clamping + soft-shed optical pump first",
    },
    {
        "id": "FM-06",
        "subsystem": "Liquid Cold-Plate & Cooling Pump (GA-T23)",
        "failure_mode": "Coolant pump cavitation or EGW flow loss at +55 C ambient",
        "local_effect": "Cold-plate rises above 75 C; GaN PA Tj approaches 85 C limit",
        "system_effect": "Duty cycle derated from 25% to 10% to prevent thermal runaway",
        "severity": "II (Critical)",
        "occurrence": "Remote",
        "detection": "RTD array on Cu cold plate + flow-meter tach feedback to ZU49DR",
        "mitigation": "Closed-loop duty-cycle throttle (700 W -> 320 W safe mode) preserving track",
    },
    {
        "id": "FM-07",
        "subsystem": "60-Bar Submarine Window & Viton Seal",
        "failure_mode": "Extrusion / micro-weep across AS568 Viton gland at 600 m depth",
        "local_effect": "Internal Ti-6Al-4V hull pressure rise + condensation on optical core",
        "system_effect": "Mast transceiver flood risk if second barrier absent",
        "severity": "I (Critical Safety)",
        "occurrence": "Extremely Improbable",
        "detection": "Internal mast humidity/pressure MEMS sensor + Glenair penetrator interlock",
        "mitigation": "Dual concentric AS568 Viton seals + PTFE anti-extrusion rings + SF=5.00 22mm window",
    },
]


def compute_mtbf_and_fmeca(output_json: Path | None = None, output_md: Path | None = None) -> Dict[str, Any]:
    """Compute MIL-HDBK-217F failure rate & MTBF across all 4 tactical deployment environments."""
    env_results: Dict[str, Any] = {}
    for env_name, pi_e in ENV_FACTORS.items():
        block_details = []
        total_lambda_fpmh = 0.0
        for blk in RELIABILITY_BLOCKS:
            mult = float(blk.get("eff_series_mult", blk["qty"]))
            lam_blk = float(blk["lambda_b_fpmh"]) * float(blk["pi_T"]) * pi_e * float(blk["pi_Q"]) * mult
            total_lambda_fpmh += lam_blk
            block_details.append({
                "ref": blk["ref"],
                "name": blk["name"],
                "effective_serial_count": mult,
                "failure_rate_fpmh": round(lam_blk, 4),
            })
        mtbf_hr = 1.0e6 / total_lambda_fpmh
        mission_2hr_rel = math.exp(-total_lambda_fpmh * 1e-6 * 2.0)
        env_results[env_name] = {
            "pi_E": pi_e,
            "total_failure_rate_fpmh": round(total_lambda_fpmh, 3),
            "mtbf_hours": round(mtbf_hr, 1),
            "two_hour_mission_reliability": round(mission_2hr_rel, 6),
            "top_contributor": max(block_details, key=lambda b: b["failure_rate_fpmh"])["name"],
            "blocks": block_details,
        }

    report = {
        "standard": "MIL-HDBK-217F Notice 2 (Part-Stress Approximation at +55 C / Tj=81.17 C)",
        "environments": env_results,
        "fmeca": FMECA_ITEMS,
    }
    if output_json is not None:
        output_json.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if output_md is not None:
        lines = [
            "# QEMWS Stage U5: MIL-HDBK-217F Reliability & FMECA Report",
            "",
            "## 1. MIL-HDBK-217F Predicted MTBF Across Deployment Environments",
            "| Environment | pi_E | Total Failure Rate (FPMH) | MTBF (Hours) | 2-Hr Sortie Reliability | Top Failure Contributor |",
            "| :--- | ---: | ---: | ---: | ---: | :--- |",
        ]
        for ename, ed in env_results.items():
            lines.append(
                f"| `{ename}` | {ed['pi_E']} | {ed['total_failure_rate_fpmh']} | **{ed['mtbf_hours']:,.1f}** | {ed['two_hour_mission_reliability']:.6f} | {ed['top_contributor']} |"
            )
        lines.extend([
            "",
            "## 2. Failure Modes, Effects, and Criticality Analysis (FMECA)",
            "| ID | Subsystem | Failure Mode | System Effect | Severity | Detection & Mitigation |",
            "| :--- | :--- | :--- | :--- | :--- | :--- |",
        ])
        for item in FMECA_ITEMS:
            lines.append(
                f"| {item['id']} | {item['subsystem']} | {item['failure_mode']} | {item['system_effect']} | {item['severity']} | {item['detection']}; {item['mitigation']} |"
            )
        output_md.write_text("\n".join(lines), encoding="utf-8")

    return report


if __name__ == "__main__":
    res = compute_mtbf_and_fmeca(
        STAGE_DIR / "reliability_fmeca_report.json",
        STAGE_DIR / "reliability_fmeca_table.md",
    )
    print(json.dumps({k: v["mtbf_hours"] for k, v in res["environments"].items()}, indent=2))
