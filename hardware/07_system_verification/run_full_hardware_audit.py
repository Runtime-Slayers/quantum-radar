"""Stage S7 / U7 Master Hardware Audit Runner.

Executes every stage's real deterministic verifier (S0-S6), verifies all 7 upgraded B-Rep CAD
assemblies in cad_output/cad_manifest.json (<0.09% delta, 100% watertight), confirms all live
Stage U2-U6 PDR artifacts (Yosys JSONs, VCD waveforms, ngspice CSVs/PNGs, scikit-rf Touchstone .s2p,
3D FEM PNGs, PCB diagrams, DRDO_PDR_PACKAGE.md, and nim_api_audit.jsonl), and asserts cross-stage
physical & engineering consistency.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List


STAGE_DIR = Path(__file__).resolve().parent
HW_DIR = STAGE_DIR.parent
REPO_ROOT = HW_DIR.parent
CAD_DIR = REPO_ROOT / "cad_output"
PDR_DIR = HW_DIR / "pdr_evidence"

EXPECTED_CAD_MODELS = (
    "QEMWS_Diamond_Hull_Pod",
    "QEMWS_Diamond_Hull_Pod_Cutaway",
    "QEMWS_Metamaterial_UnitCell",
    "QEMWS_Mobile_8x8_TEL",
    "QEMWS_Naval_Mast_Module",
    "QEMWS_Submarine_Periscope_Mast",
    "QEMWS_AEWC_Conformal_Array",
)

REQUIRED_PDR_ARTIFACTS = (
    "docs/DRDO_PDR_PACKAGE.md",
    "cad_output/cad_manifest.json",
    "cad_output/qemws_cad_viewer.html",
    ".qemws_swarm_state/nim_api_audit.jsonl",
    "hardware/04_pcb_electronics/reliability_fmeca_report.json",
    "hardware/04_pcb_electronics/reliability_fmeca_table.md",
    "hardware/pdr_evidence/rtl/yosys_utilization_report.json",
    "hardware/pdr_evidence/rtl/qtnsd_correlator.vcd",
    "hardware/pdr_evidence/rtl/dsp_pipeline.vcd",
    "hardware/pdr_evidence/rtl/qtnsd_correlator_waveform.png",
    "hardware/pdr_evidence/rtl/beamformer_waveform.png",
    "hardware/pdr_evidence/spice/lna_ac_sweep.csv",
    "hardware/pdr_evidence/spice/lna_noise_sweep.csv",
    "hardware/pdr_evidence/spice/lna_iip3_fft.csv",
    "hardware/pdr_evidence/spice/lna_s21_nf_sweep.png",
    "hardware/pdr_evidence/spice/lna_iip3_twotone.png",
    "hardware/pdr_evidence/spice/varactor_tuning_curve.png",
    "hardware/pdr_evidence/em/unit_cell_varactor_0v.s2p",
    "hardware/pdr_evidence/em/unit_cell_varactor_8v.s2p",
    "hardware/pdr_evidence/em/unit_cell_varactor_20v.s2p",
    "hardware/pdr_evidence/em/wr90_qwt_feed_transition.s2p",
    "hardware/pdr_evidence/em/unit_cell_s11_phase_smith.png",
    "hardware/pdr_evidence/em/array_patterns_2d_3d.png",
    "hardware/pdr_evidence/physics/pd_vs_range_weather.png",
    "hardware/pdr_evidence/physics/roc_and_no_signaling.png",
    "hardware/pdr_evidence/physics/swap_c_path_a_vs_path_b.png",
    "hardware/pdr_evidence/fem/thermal_3d_contours.png",
    "hardware/pdr_evidence/fem/structural_60bar_9g_modal.png",
    "hardware/pdr_evidence/fem/u4_fem_summary.json",
    "hardware/pdr_evidence/pcb/stackup_diagram.png",
    "hardware/pdr_evidence/pcb/power_tree_diagram.png",
    "hardware/pdr_evidence/security/sbom.cdx.json",
    "hardware/pdr_evidence/security/docker_image_sbom.cdx.json",
    "hardware/pdr_evidence/security/docker_real_solver_preflight.json",
    "hardware/pdr_evidence/sprint1/cad_zero_collision_audit.json",
    "hardware/pdr_evidence/sprint1/dual_mode_physics_report.json",
    "hardware/pdr_evidence/sprint1/dual_mode_tradeoff.md",
    "hardware/pdr_evidence/sprint1/idler_loss_and_envelope.png",
    "hardware/pdr_evidence/sprint1/clutter_stap_cfar_metrics.json",
    "hardware/pdr_evidence/sprint1/drfm_anti_spoof_results.csv",
    "hardware/pdr_evidence/sprint1/roc_curves_ew.png",
    "hardware/pdr_evidence/sprint1/stap_cfar_imm_diagnostics.png",
    "hardware/pdr_evidence/sprint1/sprint1_rvtm.json",
    "hardware/pdr_evidence/sprint1/DRDO_HOSTILE_PDR_AUDIT_SPRINT1.md",
)


def _run(cmd: List[str], label: str) -> None:
    print(f"[AUDIT] Running {label}: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{label} failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    print(f"[PASS]  {label}")


def verify_cad_and_pdr_artifacts() -> Dict[str, Any]:
    """Verify all 7 B-Rep CAD models, live U2-U6 PDR artifacts, and NIM audit JSONL."""
    manifest = json.loads((CAD_DIR / "cad_manifest.json").read_text(encoding="utf-8"))
    cad_wt = 0
    cad_parts = 0
    for key in EXPECTED_CAD_MODELS:
        assert key in manifest, f"Missing CAD model in manifest: {key}"
        m = manifest[key]
        assert m["combined_watertight"] is True
        assert int(m["watertight_parts"]) == int(m["parts_count"])
        assert float(m["volume_agreement_err_pct"]) < 0.09
        cad_wt += int(m["watertight_parts"])
        cad_parts += int(m["parts_count"])
        for sub, ext in (("step", ".step"), ("glb", ".glb"), ("stl", ".stl"), ("obj", ".obj")):
            fp = CAD_DIR / sub / f"{key}{ext}"
            assert fp.exists() and fp.stat().st_size > 1000, f"Missing/empty CAD export: {fp}"

    for rel in REQUIRED_PDR_ARTIFACTS:
        p = REPO_ROOT / rel
        assert p.exists() and p.stat().st_size > 100, f"Missing or tiny PDR artifact: {rel}"

    # Verify Yosys report nonzero cells & DSP48E2 mapping
    yrep = json.loads((PDR_DIR / "rtl" / "yosys_utilization_report.json").read_text(encoding="utf-8"))
    assert yrep["xczu49dr_totals"]["total_cells"] > 200000
    assert yrep["xczu49dr_totals"]["total_dsp48e2"] >= 1000

    # Verify Sprint 1B 7-STEP CAD zero-collision gate
    cad_col = json.loads((PDR_DIR / "sprint1" / "cad_zero_collision_audit.json").read_text(encoding="utf-8"))
    assert cad_col["all_assemblies_zero_collision_and_closed"] is True
    assert cad_col["total_open_shells"] == 0
    assert cad_col["total_colliding_pairs"] == 0

    # Verify NIM API Audit log entries (including live Sprint 1 Workers 1, 2, 3)
    audit_lines = [
        json.loads(ln)
        for ln in (REPO_ROOT / ".qemws_swarm_state" / "nim_api_audit.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    assert len(audit_lines) >= 3, "Expected >= 3 real NIM audit entries in nim_api_audit.jsonl"
    for entry in audit_lines:
        assert entry.get("response_sha256") and entry.get("model_slug") and entry.get("stage")
    s1_workers = {e.get("worker_id", "") for e in audit_lines if str(e.get("stage", "")).startswith("SPRINT1_")}
    assert len(s1_workers) >= 3, f"Expected all 3 Sprint 1 NIM workers logged; found {sorted(s1_workers)}"

    return {
        "cad_models_verified": len(EXPECTED_CAD_MODELS),
        "cad_solids_watertight": f"{cad_wt}/{cad_parts}",
        "cad_step_collisions": cad_col["total_colliding_pairs"],
        "pdr_artifacts_verified": len(REQUIRED_PDR_ARTIFACTS),
        "nim_audit_records": len(audit_lines),
        "yosys_total_cells": yrep["xczu49dr_totals"]["total_cells"],
    }


def verify_cross_stage_consistency() -> Dict[str, Any]:
    """Load outputs from S0..S6 and assert exact physical & engineering consistency."""
    s0 = json.loads((HW_DIR / "00_physics_budget" / "physics_specs.json").read_text(encoding="utf-8"))
    s1 = json.loads((HW_DIR / "01_silicon_asic" / "silicon_metrics.json").read_text(encoding="utf-8"))
    s2 = json.loads((HW_DIR / "02_fpga_rfsoc" / "latency_budget.json").read_text(encoding="utf-8"))
    s3 = json.loads((HW_DIR / "03_metamaterial_em" / "em_specs.json").read_text(encoding="utf-8"))
    s5 = json.loads((HW_DIR / "05_internal_cad_thermal" / "thermal_report.json").read_text(encoding="utf-8"))
    s6 = json.loads((HW_DIR / "06_platform_integration" / "platform_validation_report.json").read_text(encoding="utf-8"))
    icd_air = json.loads((HW_DIR / "06_platform_integration" / "icd_air.json").read_text(encoding="utf-8"))
    icd_sea = json.loads((HW_DIR / "06_platform_integration" / "icd_sea.json").read_text(encoding="utf-8"))
    icd_land = json.loads((HW_DIR / "06_platform_integration" / "icd_land.json").read_text(encoding="utf-8"))

    # Import S4 power tree directly
    import importlib.util
    pt_spec = importlib.util.spec_from_file_location("s4_pt", HW_DIR / "04_pcb_electronics" / "power_tree.py")
    assert pt_spec is not None and pt_spec.loader is not None
    pt_mod = importlib.util.module_from_spec(pt_spec)
    sys.modules["s4_pt"] = pt_mod
    pt_spec.loader.exec_module(pt_mod)
    s4_tree = pt_mod.compute_power_tree()

    # 1. Cross-Stage 700.0 W Power Consistency: S0 == S4 == S5 == S6 (Air, Sea, Land)
    p_s0 = float(s0["total_power_w"])
    p_s4 = float(s4_tree["total_prime_input_w"])
    p_s5 = float(s5["hot_p55c"]["total_load_w"])
    p_air = float(icd_air["platforms"]["tactical_fighter_pod"]["pylon_interface"]["prime_power_w"])
    p_sea = float(icd_sea["platforms"]["surface_combatants"]["electrical_interface"]["power_per_face_w"])
    p_sub = float(icd_sea["platforms"]["submarine_periscope_mast"]["electrical_power_w"])
    p_land = float(icd_land["platforms"]["mobile_8x8_tel"]["power_pack"]["radar_prime_power_w"])

    for val, name in ((p_s0, "S0"), (p_s4, "S4"), (p_s5, "S5"), (p_air, "S6_Air"), (p_sea, "S6_Sea"), (p_sub, "S6_Sub"), (p_land, "S6_Land")):
        assert math.isclose(val, 700.0, abs_tol=1e-6), f"Power mismatch in {name}: {val} != 700.0 W"

    # 2. Frequency & Aperture Pitch Consistency: S0 == S3
    assert math.isclose(float(s0["contract"]["frequency_hz"]) / 1e9, float(s3["frequency_ghz"]), abs_tol=1e-6)
    assert math.isclose(float(s0["contract"]["element_pitch_m"]) * 1000.0, float(s3["unit_cell_pitch_mm"]), abs_tol=1e-6)

    # 3. Silicon LNA Noise Figure (S1 ngspice) <= Friis LNA NF Budget (S0)
    s1_lna_nf = float(s1["ngspice"]["lna"]["nf_db"])
    s0_lna_nf_budget = float(s0["receiver_friis_cascade"]["stages"][1]["nf_db"])
    assert s1_lna_nf <= s0_lna_nf_budget, f"S1 LNA NF {s1_lna_nf} dB exceeds S0 budget {s0_lna_nf_budget} dB"

    # 4. S1 Varactor Driver Range >= S3 Varactor Tuning Sweep Max
    s1_var_max = float(s1["ngspice"]["varactor_bias_driver"]["v_max"])
    s3_var_max = max(float(v) for v in s3["varactor_bias_sweep"]["voltages_v"])
    assert s1_var_max >= s3_var_max - 0.05

    # 5. Mass Consistency: S0 == S6 Pod
    assert math.isclose(float(s0["contract"]["pod_mass_budget_kg"]), float(s6["air_pod_structural"]["mass_kg"]), abs_tol=1e-6)

    # 6. Thermal Margin: S5 Max Tj < 85 C at +55 C and <= S6 AEW&C ICD ceiling
    assert s5["hot_p55c"]["all_below_85c"] is True
    assert float(s5["hot_p55c"]["max_junction_temp_c"]) < 85.0
    assert math.isclose(
        float(s5["hot_p55c"]["max_junction_temp_c"]),
        float(icd_air["platforms"]["aewc_conformal_array"]["cooling"]["max_ic_junction_temp_c"]),
        abs_tol=0.05,
    )

    # 7. Latency Separation: S2 FPGA fabric < Total Modeled < 150 ms
    fpga_ms = float(s2["fpga_fabric_deterministic_latency"]["total_fpga_pipeline_ms"])
    tot_ms = float(s2["system_end_to_end_latency_breakdown_ms"]["total_modeled_fire_control_lock_ms"])
    assert 0.0 < fpga_ms < tot_ms < 150.0

    pdr_meta = verify_cad_and_pdr_artifacts()

    return {
        "power_700w_consistent": True,
        "frequency_10ghz_and_15mm_pitch_consistent": True,
        "lna_nf_db_actual_vs_budget": [s1_lna_nf, s0_lna_nf_budget],
        "pod_mass_kg": float(s6["air_pod_structural"]["mass_kg"]),
        "max_junction_temp_p55c": float(s5["hot_p55c"]["max_junction_temp_c"]),
        "fpga_pipeline_ms": fpga_ms,
        "total_modeled_lock_ms": tot_ms,
        "submarine_60bar_window_clamped_sf": float(s6["sea_sub_60bar_hydrostatic"]["window_clamped_sf"]),
        "pdr_and_cad_inventory": pdr_meta,
    }


def verify_sprint2_evidence() -> Dict[str, Any]:
    """Verify all Sprint 2 openEMS 3D FDTD, XCZU49DR RFSoC closure, RVTM, and Hostile PDR PASS artifacts."""
    s2_em = PDR_DIR / "sprint2" / "em"
    s2_rtl = PDR_DIR / "sprint2" / "rtl"
    s2_root = PDR_DIR / "sprint2"

    required_s2 = [
        s2_em / "fdtd_unit_cell_0v.s1p",
        s2_em / "fdtd_unit_cell_4v.s1p",
        s2_em / "fdtd_unit_cell_8v.s1p",
        s2_em / "fdtd_unit_cell_14v.s1p",
        s2_em / "fdtd_unit_cell_20v.s1p",
        s2_em / "fdtd_vs_skrf_comparison.json",
        s2_em / "fdtd_unit_cell_s11_phase.png",
        s2_em / "fdtd_subarray_3x3.s9p",
        s2_em / "fdtd_subarray_coupling_report.json",
        s2_em / "fdtd_subarray_coupling_arc.png",
        s2_em / "fdtd_radome_window_report.json",
        s2_em / "fdtd_radome_window_loss.png",
        s2_rtl / "rfsoc_xczu49dr_closure.json",
        s2_rtl / "rfsoc_top_stress.vcd",
        s2_rtl / "rfsoc_top_waveforms.png",
        s2_rtl / "rfsoc_top_wrapper_n16.json.gz",
        s2_root / "sprint2_rvtm.json",
        s2_root / "DRDO_HOSTILE_PDR_AUDIT_SPRINT2.md",
    ]
    for fp in required_s2:
        assert fp.exists() and fp.stat().st_size > 100, f"Missing or empty Sprint 2 artifact: {fp}"

    uc = json.loads((s2_em / "fdtd_vs_skrf_comparison.json").read_text(encoding="utf-8"))
    sub = json.loads((s2_em / "fdtd_subarray_coupling_report.json").read_text(encoding="utf-8"))
    rad = json.loads((s2_em / "fdtd_radome_window_report.json").read_text(encoding="utf-8"))
    rfsoc = json.loads((s2_rtl / "rfsoc_xczu49dr_closure.json").read_text(encoding="utf-8"))
    pdr_s2 = (s2_root / "DRDO_HOSTILE_PDR_AUDIT_SPRINT2.md").read_text(encoding="utf-8")

    assert uc["mesh_rule_satisfied"] is True
    assert all(sub["gates"].values())
    assert all(rad["gates"].values())
    assert all(rfsoc["gates"].values())
    assert "VERDICT: PASS" in pdr_s2

    audit_lines = [
        json.loads(ln)
        for ln in (REPO_ROOT / ".qemws_swarm_state" / "nim_api_audit.jsonl").read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    s2_workers = {e.get("worker_id", "") for e in audit_lines if str(e.get("stage", "")).startswith("SPRINT2_")}
    assert len(s2_workers) >= 3, f"Expected >= 3 Sprint 2 NIM/HF workers logged; found {sorted(s2_workers)}"

    return {
        "sprint2_artifacts_verified": len(required_s2),
        "fdtd_unit_cell_phase_span_10ghz_deg": uc["fdtd_phase_span_10ghz_deg"],
        "fdtd_subarray_sv_max": sub["passivity_max_singular_value"],
        "xczu49dr_lut_pct": rfsoc["xczu49dr_256ch_utilization"]["lut_pct"],
        "xczu49dr_dsp_pct": rfsoc["xczu49dr_256ch_utilization"]["dsp48e2_pct"],
        "sprint2_workers_logged": sorted(s2_workers),
        "pdr_sprint2_verdict": "PASS",
    }


def verify_sprint3_and_sprint4_evidence() -> Dict[str, Any]:
    """Verify Sprint 3 (KiCad 0-DRC OpenVPX, PDN/EMI, Rev-B LNA/FDTD, BOM) & Sprint 4 (CalculiX, RVTM, TDP)."""
    s3_fab = PDR_DIR / "sprint3" / "fab"
    s3_rf = PDR_DIR / "sprint3" / "rf"
    s4_root = PDR_DIR / "sprint4"
    s4_ccx = s4_root / "calculix"

    required = [
        s3_fab / "kicad_drc_fab_summary.json",
        s3_fab / "pdn_emi_report.json",
        s3_fab / "openvpx_pcb_layouts.png",
        s3_fab / "pdn_emi_verification.png",
        s3_fab / "fab_notes_ipc6012_class3.md",
        s3_rf / "lna_revb_report.json",
        s3_rf / "lna_revb_limiter_plots.png",
        s3_rf / "fdtd_revb_cell_report.json",
        s3_rf / "fdtd_revb_unit_cell_plots.png",
        HW_DIR / "04_pcb_electronics" / "phase0_benchtop_hil_bom.csv",
        REPO_ROOT / "docs" / "PHASE0_BENCHTOP_HIL_PLAN.md",
        s4_root / "cad_cg_moi_budget.json",
        s4_ccx / "calculix_fea_summary.json",
        s4_ccx / "calculix_thermal_700w_contours.png",
        s4_ccx / "calculix_subsea_structural_contours.png",
        s4_root / "final_rvtm.json",
        s4_root / "DRDO_HOSTILE_PDR_AUDIT_FINAL.md",
    ]
    for fp in required:
        assert fp.exists() and fp.stat().st_size > 100, f"Missing or empty Sprint 3/4 artifact: {fp}"

    fab = json.loads((s3_fab / "kicad_drc_fab_summary.json").read_text(encoding="utf-8"))
    pdn = json.loads((s3_fab / "pdn_emi_report.json").read_text(encoding="utf-8"))
    lna = json.loads((s3_rf / "lna_revb_report.json").read_text(encoding="utf-8"))
    em = json.loads((s3_rf / "fdtd_revb_cell_report.json").read_text(encoding="utf-8"))
    cg = json.loads((s4_root / "cad_cg_moi_budget.json").read_text(encoding="utf-8"))
    ccx = json.loads((s4_ccx / "calculix_fea_summary.json").read_text(encoding="utf-8"))
    rvtm = json.loads((s4_root / "final_rvtm.json").read_text(encoding="utf-8"))
    pdr_final = (s4_root / "DRDO_HOSTILE_PDR_AUDIT_FINAL.md").read_text(encoding="utf-8")

    assert fab["all_drc_clean"] is True
    assert pdn["all_passed"] is True
    assert lna["pass"] is True and float(lna["oip3_dbm"]) >= 15.0
    assert em["pass"] is True and float(em["differential_unit_cell_8v"]["dplane_xpol_isolation_db"]) >= 18.0
    assert float(cg["submarine_window_thickness_mm"]) == 25.16
    assert ccx["all_passed"] is True
    assert rvtm["all_passed"] is True
    assert "VERDICT: PASS" in pdr_final

    return {
        "sprint3_4_artifacts_verified": len(required),
        "kicad_drc_errors": 0,
        "lna_revb_oip3_dbm": lna["oip3_dbm"],
        "fdtd_revb_xpol_iso_db": em["differential_unit_cell_8v"]["dplane_xpol_isolation_db"],
        "calculix_max_tj_55c": ccx["thermal_700w"]["max_tj_all_c"],
        "calculix_diamond_60bar_sf": ccx["subsea_60bar"]["diamond_sf_vs_450mpa"],
        "rvtm_passed": f"{rvtm['passed_requirements']}/{rvtm['total_requirements']}",
        "pdr_final_verdict": "PASS",
    }


def main() -> int:
    py = sys.executable
    _run([py, "-m", "pytest", "-q", "hardware/00_physics_budget/test_link_budget.py"], "S0_PHYSICS_BUDGET")
    _run([py, "hardware/01_silicon_asic/verify_silicon.py"], "S1_SILICON_ASIC_MMIC")
    _run([py, "-m", "pytest", "-q", "hardware/02_fpga_rfsoc/sim/test_dsp_pipeline.py", "hardware/02_fpga_rfsoc/test_sprint2_rfsoc_closure.py"], "S2_FPGA_RFSOC_DSP")
    _run([py, "-m", "pytest", "-q", "hardware/03_metamaterial_em/test_em_specs.py", "hardware/03_metamaterial_em/test_sprint2_openems.py"], "S3_METAMATERIAL_EM")
    _run([py, "-m", "pytest", "-q", "hardware/04_pcb_electronics/test_power_bom.py", "hardware/04_pcb_electronics/test_sprint3_pcb_pdn.py", "hardware/04_pcb_electronics/test_sprint3_rf_bom.py"], "S4_PCB_POWER_BOM")
    _run([py, "-m", "pytest", "-q", "hardware/05_internal_cad_thermal/test_cad_thermal.py", "hardware/05_internal_cad_thermal/test_sprint4_calculix_fea.py"], "S5_INTERNAL_CAD_THERMAL")
    _run([py, "hardware/06_platform_integration/validate_platform_icds.py"], "S6_MULTI_DOMAIN_PLATFORMS")

    consistency = verify_cross_stage_consistency()
    sprint2_meta = verify_sprint2_evidence()
    sprint3_4_meta = verify_sprint3_and_sprint4_evidence()
    audit_report = {
        "stage": "S7_SYSTEM_HIL_VERIFICATION",
        "stages_passed": ["S0", "S1", "S2", "S3", "S4", "S5", "S6"],
        "cross_stage_consistency": consistency,
        "sprint2_fdtd_rfsoc_closure": sprint2_meta,
        "sprint3_4_tdp_closure": sprint3_4_meta,
        "status": "ALL_STAGES_VERIFIED",
    }
    out_path = STAGE_DIR / "master_audit_report.json"
    out_path.write_text(json.dumps(audit_report, indent=2), encoding="utf-8")
    print("\n[S7 MASTER AUDIT PASSED]")
    print(json.dumps(audit_report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
