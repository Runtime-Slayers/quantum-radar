"""Pytest suite wrapping Stage S1 Silicon ASIC & ngspice RF Front-End verification."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


STAGE_DIR = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("s1_verify_silicon", STAGE_DIR / "verify_silicon.py")
assert _SPEC is not None and _SPEC.loader is not None
vs = importlib.util.module_from_spec(_SPEC)
sys.modules["s1_verify_silicon"] = vs
_SPEC.loader.exec_module(vs)


def test_s1_rtl_lint_synth_and_sim():
    assert vs.run_verilator_lint()["returncode"] == 0
    assert vs.run_yosys_synth()["cells"] > 1000
    assert "PASS" in vs.run_iverilog_tb()["output"]


def test_s1_openlane2_and_ngspice_circuits():
    ol = vs.verify_openlane_config()
    assert ol["design_name"] == "qtnsd_correlator"
    sp = vs.run_ngspice_suite()
    assert sp["lna"]["s21_db"] >= 24.0
    assert sp["lna"]["s11_db"] <= -10.0
    assert sp["lna"]["nf_db"] <= 1.5
    assert sp["lna"]["iip3_dbm"] >= -25.0
    assert sp["lna"]["oip3_dbm"] >= 0.0
    assert abs(sp["lna"]["oip3_dbm"] - sp["lna"]["iip3_dbm"] - sp["lna"]["s21_db"]) < 1e-9
    assert sp["iq_mixer"]["conv_gain_db"] >= 15.0
    assert sp["varactor_bias_driver"]["v_max"] >= 19.5
    assert sp["varactor_bias_driver"]["rf_choke_iso_10ghz_db"] >= 25.0
