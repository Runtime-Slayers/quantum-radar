"""Stage S6 Deterministic Platform ICD & Structural/Hydrostatic Stress Verifier."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict


STAGE_DIR = Path(__file__).resolve().parent


def verify_pod_structural_and_mass(icd_air: Dict[str, object]) -> Dict[str, float | bool]:
    """Verify Fighter Pod 72 kg mass rollup and 9g lug shear safety factor."""
    pod = icd_air["platforms"]["tactical_fighter_pod"]
    mass = pod["mass_budget_kg"]
    component_sum = sum(
        float(v) for k, v in mass.items() if k not in ("total_mass_kg", "limit_mass_kg")
    )
    assert math.isclose(component_sum, float(mass["total_mass_kg"]), abs_tol=1e-6)
    assert float(mass["total_mass_kg"]) <= float(mass["limit_mass_kg"])

    # 9g limit load * 1.5 ultimate FoS shared across 2 Ti-6Al-4V lug pins (double shear = 4 shear planes)
    sq = pod["structural_qualification"]
    g0 = 9.80665
    f_ult_n = float(mass["total_mass_kg"]) * g0 * float(sq["limit_load_factor_g"]) * float(sq["ultimate_factor_of_safety"])
    d_pin_m = float(sq["lug_pin_diameter_mm"]) * 1e-3
    area_pin_m2 = math.pi * (0.5 * d_pin_m) ** 2
    # 2 lugs in single shear (conservative) = 2 * area_pin_m2
    tau_actual_mpa = (f_ult_n / (2.0 * area_pin_m2)) / 1e6
    tau_allow_mpa = 508.0  # Ti-6Al-4V shear yield
    sf_lug = tau_allow_mpa / tau_actual_mpa
    assert sf_lug >= 2.0, f"Pod 9g lug safety factor too low: {sf_lug:.2f}"
    return {
        "mass_kg": component_sum,
        "f_ult_9g_n": f_ult_n,
        "lug_shear_stress_mpa": tau_actual_mpa,
        "lug_safety_factor": sf_lug,
    }


def verify_submarine_60bar_hydrostatic(icd_sea: Dict[str, object]) -> Dict[str, float | bool]:
    """Verify 60-bar (6.0 MPa) submarine mast pressure hull & sapphire/diamond window stress."""
    sub = icd_sea["platforms"]["submarine_periscope_mast"]
    hq = sub["hydrostatic_qualification"]
    p_mpa = float(hq["design_pressure_mpa"])

    # 1. Thick-walled Ti-6Al-4V cylinder Lame hoop stress at inner wall:
    # sigma_theta_max = -2 * P * b^2 / (b^2 - a^2)
    hull = hq["pressure_hull"]
    r_outer = float(hull["od_mm"]) * 0.5
    r_inner = float(hull["id_mm"]) * 0.5
    hoop_mag_mpa = (2.0 * p_mpa * (r_outer ** 2)) / ((r_outer ** 2) - (r_inner ** 2))
    hull_yield_mpa = float(hull["yield_strength_mpa"])
    sf_hull = hull_yield_mpa / hoop_mag_mpa
    assert sf_hull >= 5.0, f"Submarine Ti hull SF < 5.0: {sf_hull:.2f}"

    # 2. Roark circular plate stress for clamped/simply-supported 60-bar window:
    # Simply supported (conservative): sigma_max = (3*(3+nu)/8) * P * (a/t)^2 ~= 1.24 * P * (a/t)^2
    # Clamped edge: sigma_max = 0.75 * P * (a/t)^2
    win = hq["radome_window"]
    a_mm = float(win["clear_aperture_diameter_mm"]) * 0.5
    t_mm = float(win["thickness_mm"])
    sigma_clamped_mpa = 0.75 * p_mpa * ((a_mm / t_mm) ** 2)
    sigma_ss_mpa = 1.24 * p_mpa * ((a_mm / t_mm) ** 2)
    flex_mpa = float(win["flexural_strength_mpa"])
    sf_window_clamped = flex_mpa / sigma_clamped_mpa
    sf_window_ss = flex_mpa / sigma_ss_mpa
    assert sf_window_clamped >= float(win["min_safety_factor"]), (
        f"60-bar window clamped SF {sf_window_clamped:.2f} < {win['min_safety_factor']}"
    )
    assert sf_window_ss >= 2.5, f"60-bar window simply-supported SF < 2.5: {sf_window_ss:.2f}"

    return {
        "design_pressure_bar": float(hq["design_pressure_bar"]),
        "ti_hull_hoop_mpa": hoop_mag_mpa,
        "ti_hull_sf": sf_hull,
        "window_clamped_stress_mpa": sigma_clamped_mpa,
        "window_ss_stress_mpa": sigma_ss_mpa,
        "window_clamped_sf": sf_window_clamped,
        "window_ss_sf": sf_window_ss,
    }


def validate_all() -> Dict[str, object]:
    icd_air = json.loads((STAGE_DIR / "icd_air.json").read_text(encoding="utf-8"))
    icd_sea = json.loads((STAGE_DIR / "icd_sea.json").read_text(encoding="utf-8"))
    icd_land = json.loads((STAGE_DIR / "icd_land.json").read_text(encoding="utf-8"))

    # Verify canonical 700 W single-unit power across all 3 domains
    assert icd_air["platforms"]["tactical_fighter_pod"]["pylon_interface"]["prime_power_w"] == 700.0
    assert icd_air["platforms"]["aewc_conformal_array"]["electrical_power_per_face_w"] == 700.0
    assert icd_sea["platforms"]["surface_combatants"]["electrical_interface"]["power_per_face_w"] == 700.0
    assert icd_sea["platforms"]["submarine_periscope_mast"]["electrical_power_w"] == 700.0
    assert icd_land["platforms"]["mobile_8x8_tel"]["power_pack"]["radar_prime_power_w"] == 700.0

    # Verify environmental standards presence
    assert icd_sea["platforms"]["surface_combatants"]["environmental_qualification"]["ingress_protection"] == "IP67"
    assert icd_land["platforms"]["mobile_8x8_tel"]["environmental_qualification"]["ingress_protection"] == "IP66"

    pod_res = verify_pod_structural_and_mass(icd_air)
    sub_res = verify_submarine_60bar_hydrostatic(icd_sea)

    report = {
        "stage": "S6_MULTI_DOMAIN_PLATFORMS",
        "domains_verified": ["AIR", "SEA_SURFACE", "SEA_SUBSURFACE_60BAR", "LAND_8x8"],
        "air_pod_structural": pod_res,
        "sea_sub_60bar_hydrostatic": sub_res,
        "all_passed": True,
    }
    (STAGE_DIR / "platform_validation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    out = validate_all()
    print(json.dumps(out, indent=2))
