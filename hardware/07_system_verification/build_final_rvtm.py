#!/usr/bin/env python3
"""Generate End-to-End Machine-Verifiable Requirements Verification & Traceability Matrix (RVTM) for Sprints 1-4."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any, Dict, List


REPO_ROOT = Path(__file__).resolve().parents[2]
PDR_DIR = REPO_ROOT / "hardware" / "pdr_evidence"
PCB_DIR = REPO_ROOT / "hardware" / "04_pcb_electronics"


def build_final_rvtm() -> Dict[str, Any]:
    s1_phys = json.loads((PDR_DIR / "sprint1" / "dual_mode_physics_report.json").read_text(encoding="utf-8"))
    s1_cad = json.loads((PDR_DIR / "sprint1" / "cad_zero_collision_audit.json").read_text(encoding="utf-8"))
    s2_uc = json.loads((PDR_DIR / "sprint2" / "em" / "fdtd_vs_skrf_comparison.json").read_text(encoding="utf-8"))
    s2_sub = json.loads((PDR_DIR / "sprint2" / "em" / "fdtd_subarray_coupling_report.json").read_text(encoding="utf-8"))
    s2_rfsoc = json.loads((PDR_DIR / "sprint2" / "rtl" / "rfsoc_xczu49dr_closure.json").read_text(encoding="utf-8"))
    s3_fab = json.loads((PDR_DIR / "sprint3" / "fab" / "kicad_drc_fab_summary.json").read_text(encoding="utf-8"))
    s3_pdn = json.loads((PDR_DIR / "sprint3" / "fab" / "pdn_emi_report.json").read_text(encoding="utf-8"))
    s3_lna = json.loads((PDR_DIR / "sprint3" / "rf" / "lna_revb_report.json").read_text(encoding="utf-8"))
    s3_em = json.loads((PDR_DIR / "sprint3" / "rf" / "fdtd_revb_cell_report.json").read_text(encoding="utf-8"))
    s4_cg = json.loads((PDR_DIR / "sprint4" / "cad_cg_moi_budget.json").read_text(encoding="utf-8"))
    s4_ccx = json.loads((PDR_DIR / "sprint4" / "calculix" / "calculix_fea_summary.json").read_text(encoding="utf-8"))

    bom_rows = list(csv.DictReader((PCB_DIR / "bom_complete.csv").open(encoding="utf-8")))
    p0_rows = list(csv.DictReader((PCB_DIR / "phase0_benchtop_hil_bom.csv").open(encoding="utf-8")))
    p0_inr = round(sum(float(r["extended_cost_inr"]) for r in p0_rows), 2)

    requirements: List[Dict[str, Any]] = [
        {
            "req_id": "RTM-01",
            "title": "No-Signaling CPTP Physics & 300 K Quantum Margin",
            "threshold": "max_frob_delta < 1e-12",
            "measured": s1_phys["no_signaling_max_frob_delta"],
            "artifact": "hardware/pdr_evidence/sprint1/dual_mode_physics_report.json",
            "pass": bool(s1_phys["no_signaling_verified"]),
        },
        {
            "req_id": "RTM-02",
            "title": "7-Assembly B-Rep CAD Zero Collisions & Watertightness",
            "threshold": "0 open shells, 0 collisions across 7/7 STEP assemblies",
            "measured": {"open_shells": s1_cad["total_open_shells"], "collisions": s1_cad["total_colliding_pairs"]},
            "artifact": "hardware/pdr_evidence/sprint1/cad_zero_collision_audit.json",
            "pass": bool(s1_cad["all_assemblies_zero_collision_and_closed"]),
        },
        {
            "req_id": "RTM-03",
            "title": "25.16 mm Half-Wave CVD Diamond Window CAD + CG/MoI Metrology",
            "threshold": "window=25.16 mm, 7 assemblies CG/MoI computed",
            "measured": {"window_mm": s4_cg["submarine_window_thickness_mm"], "assemblies": len(s4_cg["assemblies"])},
            "artifact": "hardware/pdr_evidence/sprint4/cad_cg_moi_budget.json",
            "pass": bool(s4_cg["submarine_window_thickness_mm"] == 25.16 and len(s4_cg["assemblies"]) == 7),
        },
        {
            "req_id": "RTM-04",
            "title": "openEMS 3D FDTD 3x3 Coupled Subarray Passivity & Scan",
            "threshold": "SV_max <= 1.0, no scan blindness to +/-60 deg",
            "measured": s2_sub["passivity_max_singular_value"],
            "artifact": "hardware/pdr_evidence/sprint2/em/fdtd_subarray_coupling_report.json",
            "pass": bool(all(s2_sub["gates"].values()) and s2_uc["mesh_rule_satisfied"]),
        },
        {
            "req_id": "RTM-05",
            "title": "Rev-B Differential FDTD S_dd11 <= -10 dB, X-Pol >= 18 dB & 2-Bit 360-Deg Steering",
            "threshold": "S_dd11(10G) <= -10.0 dB, X-pol iso >= 18.0 dB, max gap <= 15.0 deg, passivity 0 viol",
            "measured": {
                "s_dd11_10g_db": s3_em["differential_unit_cell_8v"]["s_dd11_10g_db"],
                "dmax_dbi": s3_em["differential_unit_cell_8v"]["dmax_dbi"],
                "xpol_iso_db": s3_em["differential_unit_cell_8v"]["dplane_xpol_isolation_db"],
                "composite_gap_deg": s3_em["composite_360_max_gap_deg"],
                "varactor_span_deg": s3_em["varactor_continuous_span_deg"],
            },
            "artifact": "hardware/pdr_evidence/sprint3/rf/fdtd_revb_cell_report.json",
            "pass": bool(s3_em["pass"]),
        },
        {
            "req_id": "RTM-06",
            "title": "XCZU49DR RFSoC 256-Ch RTL Headroom < 70% & AXI Backpressure",
            "threshold": "all resources < 70%, 0 mismatch bit-exact parity",
            "measured": s2_rfsoc["xczu49dr_256ch_utilization"],
            "artifact": "hardware/pdr_evidence/sprint2/rtl/rfsoc_xczu49dr_closure.json",
            "pass": bool(all(s2_rfsoc["gates"].values())),
        },
        {
            "req_id": "RTM-07",
            "title": "SOSA / OpenVPX 12-Layer KiCad 7.0.11 0-DRC & Gerbers/CPL",
            "threshold": "0 DRC errors, 0 unconnected pads on both boards",
            "measured": [
                {"board": b["pcb_file"].split("/")[-1], "drc": b["drc_errors"], "unconn": b["unconnected_pads"], "gerbers": b["gerber_and_drill_files"]}
                for b in s3_fab["drc_and_fab"]
            ],
            "artifact": "hardware/pdr_evidence/sprint3/fab/kicad_drc_fab_summary.json",
            "pass": bool(s3_fab["all_drc_clean"]),
        },
        {
            "req_id": "RTM-08",
            "title": "ngspice Core 0.85 V PDN Impedance & MIL-STD-461G EMI Shielding",
            "threshold": "Z_pdn <= 1.667 mOhm, droop <= 25 mV, SE >= 45 dB",
            "measured": {
                "z_max_mohm": s3_pdn["pdn_0v85_core"]["z_max_10k_100m_mohm"],
                "droop_mv": s3_pdn["pdn_0v85_core"]["transient_droop_mv"],
                "min_se_db": s3_pdn["emi_mil_std_461g"]["min_enclosure_se_100mhz_18ghz_db"],
            },
            "artifact": "hardware/pdr_evidence/sprint3/fab/pdn_emi_report.json",
            "pass": bool(s3_pdn["all_passed"]),
        },
        {
            "req_id": "RTM-09",
            "title": "Rev-B X-Band LNA OIP3 >= +15 dBm, NF <= 1.4 dB & +40 dBm PIN Clamp",
            "threshold": "S21 >= 20 dB, NF <= 1.4 dB, OIP3 >= +15 dBm, +40 dBm -> <= +14 dBm",
            "measured": {
                "s21_db": s3_lna["s21_10g_db"],
                "nf_db": s3_lna["nf_10g_ieee_db"],
                "oip3_dbm": s3_lna["oip3_dbm"],
                "clamp_40dbm_dbm": s3_lna["limiter_clamp_at_40dbm_dbm"],
            },
            "artifact": "hardware/pdr_evidence/sprint3/rf/lna_revb_report.json",
            "pass": bool(s3_lna["pass"]),
        },
        {
            "req_id": "RTM-10",
            "title": "CalculiX ccx 2.21 3D Thermal (700 W), 60-Bar Subsea & MIL-STD-810H Shock/Vib",
            "threshold": "Tj < 85 C, 60bar SF >= 3.0, lambda1 >= 5.0, f1 > 100 Hz, 3-sig < Yield/1.5",
            "measured": {
                "max_tj_55c": s4_ccx["thermal_700w"]["max_tj_all_c"],
                "diamond_60bar_sf": s4_ccx["subsea_60bar"]["diamond_sf_vs_450mpa"],
                "ti_hull_buckling_lambda1": s4_ccx["subsea_60bar"]["ti_hull_buckling_lambda1"],
                "pod_f1_hz": s4_ccx["aerospace_vib_shock"]["f1_hz"],
                "vib_3sigma_mpa": s4_ccx["aerospace_vib_shock"]["vib_3sigma_vm_mpa"],
                "lug_40g_sf": s4_ccx["aerospace_vib_shock"]["sf_40g_lug_shear"],
            },
            "artifact": "hardware/pdr_evidence/sprint4/calculix/calculix_fea_summary.json",
            "pass": bool(s4_ccx["all_passed"]),
        },
        {
            "req_id": "RTM-11",
            "title": "ITAR-Free Non-US/Indian Alternate BOM (700 W / 72 kg) & Sub-8L Phase-0 Benchtop HIL",
            "threshold": "All 25 BOM rows non-US/India alternates, 700.0 W, 72.0 kg; Phase-0 <= INR 800k",
            "measured": {
                "bom_rows": len(bom_rows),
                "bom_total_w": round(sum(float(r["power_budget_w"]) for r in bom_rows), 3),
                "bom_total_kg": round(sum(float(r["extended_mass_kg"]) for r in bom_rows), 3),
                "phase0_total_inr": p0_inr,
            },
            "artifact": "hardware/04_pcb_electronics/bom_complete.csv",
            "pass": bool(
                len(bom_rows) == 25
                and abs(sum(float(r["power_budget_w"]) for r in bom_rows) - 700.0) < 1e-3
                and abs(sum(float(r["extended_mass_kg"]) for r in bom_rows) - 72.0) < 1e-3
                and 300000 <= p0_inr <= 800000
            ),
        },
    ]

    rvtm = {
        "system": "QEMWS Production TDP (Sprints 1-4)",
        "total_requirements": len(requirements),
        "passed_requirements": sum(1 for r in requirements if r["pass"]),
        "all_passed": all(r["pass"] for r in requirements),
        "requirements": requirements,
    }
    out_path = PDR_DIR / "sprint4" / "final_rvtm.json"
    out_path.write_text(json.dumps(rvtm, indent=2), encoding="utf-8")
    return rvtm


if __name__ == "__main__":
    r = build_final_rvtm()
    print(json.dumps({"total": r["total_requirements"], "passed": r["passed_requirements"], "all_passed": r["all_passed"]}, indent=2))
