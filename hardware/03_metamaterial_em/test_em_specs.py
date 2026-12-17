"""Deterministic verification tests for Stage S3_METAMATERIAL_EM."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest


STAGE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(STAGE_DIR.parent.parent))

_UC_SPEC = importlib.util.spec_from_file_location("s3_unit_cell", STAGE_DIR / "unit_cell_sim.py")
assert _UC_SPEC is not None and _UC_SPEC.loader is not None
uc = importlib.util.module_from_spec(_UC_SPEC)
sys.modules["s3_unit_cell"] = uc
_UC_SPEC.loader.exec_module(uc)

_AF_SPEC = importlib.util.spec_from_file_location("s3_array_factor", STAGE_DIR / "array_factor.py")
assert _AF_SPEC is not None and _AF_SPEC.loader is not None
# Inject relative import package context cleanly
af = importlib.util.module_from_spec(
    importlib.util.spec_from_file_location(
        "hardware.s3_em.array_factor",
        STAGE_DIR / "array_factor.py",
    )
)


def _load_s3_modules():
    import types
    pkg = types.ModuleType("s3_em_pkg")
    pkg.__path__ = [str(STAGE_DIR)]
    sys.modules["s3_em_pkg"] = pkg

    spec_u = importlib.util.spec_from_file_location("s3_em_pkg.unit_cell_sim", STAGE_DIR / "unit_cell_sim.py")
    mod_u = importlib.util.module_from_spec(spec_u)
    sys.modules["s3_em_pkg.unit_cell_sim"] = mod_u
    spec_u.loader.exec_module(mod_u)

    spec_a = importlib.util.spec_from_file_location("s3_em_pkg.array_factor", STAGE_DIR / "array_factor.py")
    mod_a = importlib.util.module_from_spec(spec_a)
    sys.modules["s3_em_pkg.array_factor"] = mod_a
    spec_a.loader.exec_module(mod_a)
    return mod_u, mod_a


unit_cell_sim, array_factor = _load_s3_modules()


def test_unit_cell_s11_and_varactor_phase_agility():
    nom = unit_cell_sim.simulate_unit_cell_skrf(v_bias=8.0)
    assert nom["s11_10ghz_db"] <= -10.0, f"Unit cell S11 at 10 GHz failed: {nom['s11_10ghz_db']} dB"
    assert 9.5 <= nom["min_s11_freq_ghz"] <= 10.5

    sweep = unit_cell_sim.bias_sweep_phase_agility()
    assert sweep["phase_agility_deg"] >= 150.0

    with pytest.raises(ValueError):
        unit_cell_sim.varactor_capacitance_pf(-1.0)


def test_wr90_waveguide_single_mode_and_transition():
    wr = unit_cell_sim.simulate_wr90_transition_skrf()
    assert 6.4 < wr["fc_te10_ghz"] < 6.7
    assert 13.0 < wr["fc_te20_ghz"] < 13.3
    assert wr["s11_10ghz_db"] <= -15.0
    assert wr["s21_10ghz_db"] >= -0.5
    assert wr["worst_s11_9p5_10p5_db"] <= -12.0


def test_16x16_array_steering_and_grating_lobes():
    specs = array_factor.generate_em_specs(STAGE_DIR / "em_specs.json")
    pats = specs["array_16x16_patterns"]

    b0 = pats["broadside_0deg"]
    assert abs(b0["actual_peak_deg"]) < 0.2
    assert b0["grating_lobe_free_at_60deg"] is True
    assert b0["max_sidelobe_db"] <= -25.0

    p60 = pats["steered_plus_60deg"]
    m60 = pats["steered_minus_60deg"]
    assert 58.0 <= p60["actual_peak_deg"] <= 61.0
    assert -61.0 <= m60["actual_peak_deg"] <= -58.0
    assert p60["max_sidelobe_db"] <= -18.0
    assert (STAGE_DIR / "em_specs.json").exists()
