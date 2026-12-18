"""Deterministic verification tests for Stage S5_INTERNAL_CAD_THERMAL."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path


STAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = STAGE_DIR.parent.parent
sys.path.insert(0, str(REPO_ROOT))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


internal_sub = _load("s5_internal_sub", STAGE_DIR / "internal_subassemblies.py")
thermal_fea = _load("s5_thermal_fea", STAGE_DIR / "thermal_fea.py")


def test_s5_all_internal_breps_watertight_and_low_delta():
    summary = internal_sub.verify_all_internal_breps()
    assert set(summary.keys()) == {
        "pod_internals",
        "naval_mast_internals",
        "submarine_mast_internals",
        "tel_shelter_internals",
        "aewc_conformal_array",
    }
    for asm, info in summary.items():
        assert info["all_watertight"] is True
        assert info["zero_collisions"] is True
        assert info["part_count"] >= 3
        for p in info["parts"]:
            assert p["delta_pct"] < 0.1, f"{asm}:{p['part']} mesh delta {p['delta_pct']}%"


def test_s5_3d_fem_thermal_under_700w_across_ambient_extremes():
    # Cold extreme: -40 C
    res_cold = thermal_fea.evaluate_junction_temperatures(ambient_temp_c=-40.0, total_load_w=700.0)
    assert res_cold["all_below_85c"] is True
    assert res_cold["max_junction_temp_c"] < 0.0

    # Hot MIL-STD extreme: +55 C at full 700 W load
    res_hot = thermal_fea.evaluate_junction_temperatures(ambient_temp_c=55.0, total_load_w=700.0)
    assert res_hot["fem_coldplate"]["n_tetrahedra"] >= 200
    assert res_hot["all_below_85c"] is True, f"Max Tj exceeded 85 C: {res_hot['max_junction_temp_c']}"
    assert res_hot["max_junction_temp_c"] < 85.0

    # Save verified thermal & CAD summary report
    (STAGE_DIR / "thermal_report.json").write_text(
        json.dumps({"cold_m40c": res_cold, "hot_p55c": res_hot}, indent=2),
        encoding="utf-8",
    )
