"""Deterministic verification tests for Stage S4_PCB_POWER_BOM."""

from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

import pytest


STAGE_DIR = Path(__file__).resolve().parent


def _load_module(name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(name, file_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


power_tree = _load_module("s4_power_tree", STAGE_DIR / "power_tree.py")
schematics = _load_module("s4_schematics", STAGE_DIR / "schematics_skidl.py")


def test_s4_controlled_impedance_ro4350b_50ohm():
    stack = json.loads((STAGE_DIR / "stackup_12layer.json").read_text(encoding="utf-8"))
    summed_mm = sum(float(l["thickness_mm"]) + float(l["dielectric_mm"]) for l in stack["layers"])
    assert stack["board_thickness_mm"] == pytest.approx(summed_mm, abs=1e-4)

    imp = power_tree.verify_microstrip_impedance_skrf()
    assert 48.0 <= imp["z0_10ghz_ohm"] <= 52.0, f"RO4350B microstrip Z0 out of tolerance: {imp['z0_10ghz_ohm']}"
    assert imp["z0_error_ohm"] <= 2.0
    assert 2.4 <= imp["eps_eff"] <= 3.1
    assert 0.01 < imp["loss_db_per_cm"] < 0.20


def test_s4_700w_multi_domain_power_tree():
    tree = power_tree.compute_power_tree()
    assert tree["total_prime_input_w"] == pytest.approx(700.0, abs=1e-6)
    assert tree["useful_subsystem_dc_w"] == pytest.approx(630.0, abs=1e-6)
    assert tree["dc_dc_conversion_loss_w"] == pytest.approx(70.0, abs=1e-6)
    buses = tree["domain_input_buses"]
    assert buses["airborne_mil_std_704f_28vdc"]["input_current_nom_a"] == pytest.approx(25.0, abs=1e-6)
    assert buses["land_mil_std_1275e_24vdc"]["input_current_nom_a"] == pytest.approx(700.0 / 24.0, abs=1e-6)
    assert 0.5 < buses["naval_mil_std_1399_440vac_60hz"]["line_current_rms_a"] < 2.0


def test_s4_skidl_generates_all_four_kicad_netlists(tmp_path):
    netlists = schematics.generate_all_netlists(tmp_path)
    assert set(netlists.keys()) == {
        "rf_frontend",
        "rfsoc_carrier",
        "optical_pump_driver",
        "power_management_700w",
    }
    for name, path_str in netlists.items():
        p = Path(path_str)
        assert p.exists() and p.stat().st_size > 1000, f"Netlist {name} missing or tiny"
        text = p.read_text(encoding="utf-8")
        assert "(export" in text and "(components" in text and "(nets" in text


def test_s4_bom_complete_integrity():
    bom_path = STAGE_DIR / "bom_complete.csv"
    with bom_path.open("r", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) >= 20
    total_bom_power = 0.0
    total_bom_mass_kg = 0.0
    for row in rows:
        mpn = row["mpn"].strip()
        ds = row["distributor_datasheet_ref"].strip()
        assert mpn and "TBD" not in mpn and "TODO" not in mpn
        assert ds and "TBD" not in ds and "TODO" not in ds
        qty = int(row["qty"])
        uc = float(row["unit_cost_usd"])
        ec = float(row["extended_cost_usd"])
        um = float(row["unit_mass_kg"])
        em = float(row["extended_mass_kg"])
        pw = float(row["power_budget_w"])
        assert qty >= 1
        assert uc > 0.0 and um > 0.0
        assert ec == pytest.approx(qty * uc, rel=1e-4)
        assert em == pytest.approx(qty * um, rel=1e-4)
        total_bom_power += pw
        total_bom_mass_kg += em
    # BOM components match the canonical 700.0 W system prime power tree & 72.0 kg Fighter Pod mass
    assert total_bom_power == pytest.approx(700.0, abs=1e-4)
    assert total_bom_mass_kg == pytest.approx(72.0, abs=1e-3)
    mpns = {r["mpn"].strip() for r in rows}
    assert "QPA1111" in mpns and "HMC521ALC4" in mpns
    assert "DCM3623T50M53C2T70" in mpns and "DCM3623T50M26C2T70" in mpns
