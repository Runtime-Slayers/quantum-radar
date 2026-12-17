"""Pytest wrapper for Stage S6 Multi-Domain Platform ICD validation."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


STAGE_DIR = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location("s6_validate", STAGE_DIR / "validate_platform_icds.py")
assert _SPEC is not None and _SPEC.loader is not None
val = importlib.util.module_from_spec(_SPEC)
sys.modules["s6_validate"] = val
_SPEC.loader.exec_module(val)


def test_s6_all_platform_icds_and_hydrostatic_stress():
    rep = val.validate_all()
    assert rep["all_passed"] is True
    assert rep["air_pod_structural"]["mass_kg"] == 72.0
    assert rep["air_pod_structural"]["lug_safety_factor"] > 10.0
    assert rep["sea_sub_60bar_hydrostatic"]["window_clamped_sf"] >= 3.0
    assert rep["sea_sub_60bar_hydrostatic"]["ti_hull_sf"] >= 10.0
