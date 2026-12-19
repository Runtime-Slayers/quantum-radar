"""Sprint 4A Verification Tests: 25.16 mm Diamond CAD CG/MoI & Real CalculiX (ccx) FEA."""

from __future__ import annotations

import json
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
CCX_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "sprint4" / "calculix"


def test_cad_25_16mm_diamond_and_cg_moi_zero_collisions() -> None:
    col_audit = json.loads((REPO_ROOT / "hardware" / "pdr_evidence" / "sprint1" / "cad_zero_collision_audit.json").read_text(encoding="utf-8"))
    assert col_audit["all_assemblies_zero_collision_and_closed"] is True
    assert col_audit["total_open_shells"] == 0
    assert col_audit["total_colliding_pairs"] == 0
    assert len(col_audit["assemblies"]) == 7

    cg = json.loads((REPO_ROOT / "hardware" / "pdr_evidence" / "sprint4" / "cad_cg_moi_budget.json").read_text(encoding="utf-8"))
    assert cg["submarine_window_thickness_mm"] == 25.16
    assert len(cg["assemblies"]) == 7
    for k, a in cg["assemblies"].items():
        assert a["cad_mass_kg"] > 0.0, f"Zero mass for {k}"
        assert len(a["principal_moi_kg_m2"]) == 3


def test_calculix_multiphysics_thermal_subsea_vib_shock() -> None:
    rep = json.loads((CCX_DIR / "calculix_fea_summary.json").read_text(encoding="utf-8"))
    assert rep["all_passed"] is True

    th = rep["thermal_700w"]
    assert th["total_heat_load_w"] == 700.0
    assert th["max_tj_all_c"] < 85.0
    assert th["pass"] is True

    sub = rep["subsea_60bar"]
    assert sub["window_thickness_mm"] == 25.16
    assert sub["diamond_peak_principal_s1_mpa"] < 150.0
    assert sub["diamond_sf_vs_450mpa"] >= 3.0
    assert sub["ti_hull_sf_vs_880mpa"] >= 3.0
    assert 5.0 <= sub["ti_hull_buckling_lambda1"] <= 60.0
    assert sub["pass"] is True

    st = rep["aerospace_vib_shock"]
    assert st["pod_fea_mass_kg"] == 72.0
    assert st["f1_hz"] > 100.0
    assert st["vib_3sigma_vm_mpa"] < st["vib_allowable_yield_div_1p5_mpa"]
    assert st["sf_40g_lug_shear"] >= 1.5
    assert st["pass"] is True

    for ext in ("thermal_steady_p25c.dat", "thermal_steady_p55c.frd", "thermal_transient_600s.frd", "diamond_60bar.frd", "hull_60bar_buckle.dat", "pod_vib_shock_9g.frd"):
        assert (CCX_DIR / ext).exists(), f"Missing CalculiX solver output: {ext}"
    assert (CCX_DIR / "calculix_thermal_700w_contours.png").stat().st_size > 50000
    assert (CCX_DIR / "calculix_subsea_structural_contours.png").stat().st_size > 50000
