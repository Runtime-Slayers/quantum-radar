"""Sprint 3B Verification Tests: Rev-B LNA+Limiter, Rev-B Differential FDTD, ITAR-Free BOM & Phase-0 HIL."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
RF_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "sprint3" / "rf"
PCB_DIR = REPO_ROOT / "hardware" / "04_pcb_electronics"


def test_revb_lna_and_limiter_specs() -> None:
    rep = json.loads((RF_DIR / "lna_revb_report.json").read_text(encoding="utf-8"))
    assert rep["pass"] is True
    assert rep["s21_10g_db"] >= 20.0
    assert rep["s11_10g_db"] <= -10.0
    assert rep["s11_max_8_12g_db"] <= -10.0
    assert rep["nf_10g_ieee_db"] <= 1.40
    assert rep["oip3_dbm"] >= 15.0
    assert rep["limiter_clamp_at_40dbm_dbm"] <= 14.0
    assert (RF_DIR / "lna_revb_ac_nf.csv").exists()
    assert (RF_DIR / "lna_revb_limiter_sweep.csv").exists()
    assert (RF_DIR / "lna_revb_limiter_plots.png").stat().st_size > 50000


def test_revb_differential_and_2bit_fdtd() -> None:
    rep = json.loads((RF_DIR / "fdtd_revb_cell_report.json").read_text(encoding="utf-8"))
    assert rep["pass"] is True
    assert rep["differential_unit_cell_8v"]["s_dd11_10g_db"] <= -10.0
    assert rep["differential_unit_cell_8v"]["dmax_dbi"] <= 10.0
    assert rep["differential_unit_cell_8v"]["dplane_xpol_isolation_db"] >= 18.0
    assert rep["passivity_violations"] == 0
    assert rep["max_singular_or_s_mag_global"] <= 1.0001
    assert rep["composite_360_max_gap_deg"] <= 15.0
    assert len(rep["switched_2bit_fdtd_states"]) == 4
    assert (RF_DIR / "fdtd_revb_unit_cell_plots.png").stat().st_size > 50000


def test_itar_free_bom_and_phase0_hil() -> None:
    rows = list(csv.DictReader((PCB_DIR / "bom_complete.csv").open(encoding="utf-8")))
    assert len(rows) == 25
    req_cols = {
        "export_control_class",
        "itar_free_or_indian_alternate_mpn",
        "alternate_vendor_source",
        "lifecycle_status",
        "lead_time_weeks",
    }
    assert req_cols.issubset(set(rows[0].keys()))
    for r in rows:
        for c in req_cols:
            assert str(r[c]).strip(), f"Empty {c} in BOM row {r['ref_des']}"
    assert math.isclose(sum(float(r["power_budget_w"]) for r in rows), 700.0, abs_tol=1e-6)
    assert math.isclose(sum(float(r["extended_mass_kg"]) for r in rows), 72.0, abs_tol=1e-3)

    p0_rows = list(csv.DictReader((PCB_DIR / "phase0_benchtop_hil_bom.csv").open(encoding="utf-8")))
    assert len(p0_rows) >= 8
    total_inr = sum(float(r["extended_cost_inr"]) for r in p0_rows)
    assert 300000.0 <= total_inr <= 800000.0
    assert (REPO_ROOT / "docs" / "PHASE0_BENCHTOP_HIL_PLAN.md").exists()
