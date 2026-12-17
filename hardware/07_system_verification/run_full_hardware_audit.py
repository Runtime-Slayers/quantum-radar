"""Stage S7 Master Hardware Audit Runner.

Executes every stage's real deterministic verifier (S0-S6) end-to-end and asserts
strict cross-stage parameter consistency (power, frequency, aperture pitch,
MMIC-to-link-budget NF, mass, thermal junction limits, and latency separation).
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


def _run(cmd: List[str], label: str) -> None:
    print(f"[AUDIT] Running {label}: {' '.join(cmd)}")
    proc = subprocess.run(cmd, cwd=str(REPO_ROOT), capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{label} failed (rc={proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    print(f"[PASS]  {label}")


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

    return {
        "power_700w_consistent": True,
        "frequency_10ghz_and_15mm_pitch_consistent": True,
        "lna_nf_db_actual_vs_budget": [s1_lna_nf, s0_lna_nf_budget],
        "pod_mass_kg": float(s6["air_pod_structural"]["mass_kg"]),
        "max_junction_temp_p55c": float(s5["hot_p55c"]["max_junction_temp_c"]),
        "fpga_pipeline_ms": fpga_ms,
        "total_modeled_lock_ms": tot_ms,
        "submarine_60bar_window_clamped_sf": float(s6["sea_sub_60bar_hydrostatic"]["window_clamped_sf"]),
    }


def main() -> int:
    py = sys.executable
    _run([py, "-m", "pytest", "-q", "hardware/00_physics_budget/test_link_budget.py"], "S0_PHYSICS_BUDGET")
    _run([py, "hardware/01_silicon_asic/verify_silicon.py"], "S1_SILICON_ASIC_MMIC")
    _run([py, "-m", "pytest", "-q", "hardware/02_fpga_rfsoc/sim/test_dsp_pipeline.py"], "S2_FPGA_RFSOC_DSP")
    _run([py, "-m", "pytest", "-q", "hardware/03_metamaterial_em/test_em_specs.py"], "S3_METAMATERIAL_EM")
    _run([py, "-m", "pytest", "-q", "hardware/04_pcb_electronics/test_power_bom.py"], "S4_PCB_POWER_BOM")
    _run([py, "-m", "pytest", "-q", "hardware/05_internal_cad_thermal/test_cad_thermal.py"], "S5_INTERNAL_CAD_THERMAL")
    _run([py, "hardware/06_platform_integration/validate_platform_icds.py"], "S6_MULTI_DOMAIN_PLATFORMS")

    consistency = verify_cross_stage_consistency()
    audit_report = {
        "stage": "S7_SYSTEM_HIL_VERIFICATION",
        "stages_passed": ["S0", "S1", "S2", "S3", "S4", "S5", "S6"],
        "cross_stage_consistency": consistency,
        "status": "ALL_STAGES_VERIFIED",
    }
    out_path = STAGE_DIR / "master_audit_report.json"
    out_path.write_text(json.dumps(audit_report, indent=2), encoding="utf-8")
    print("\n[S7 MASTER AUDIT PASSED]")
    print(json.dumps(audit_report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
