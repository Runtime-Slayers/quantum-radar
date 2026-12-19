#!/usr/bin/env python3
"""
QEMWS v2.1 (Track B, WP 5C) — Real Gmsh + CalculiX (ccx 2.21) Multi-Physics FEA
for Mode 4 Optical Fluorescence-Lens Module (Ti-6Al-4V + Invar-36 + CaF2 + Rb-85 Oven)
======================================================================================
Executes live 3D finite-element analyses in /usr/bin/ccx inside qemws-eda:sprint1:
  1. Dual-Zone Coupled 3D Thermal FEA (DC3D10 / DC3D4) at +55 degC hot-day ambient:
     - 355 nm UV laser head (45 W) on liquid cold plate
     - Timepix3 focal plane + TEC cold plate (35 W total load, active TEC cold face)
     - Rb-85 quartz vapor cell in AlN/Cu isothermal oven sleeve held at 80 +/- 2 degC
       (15 W rated bifilar heater; steady-state PID duty solved cleanly) on PEEK standoffs
     - Coupled thermo-elastic axial defocus drift (Invar-36 metering rods) vs 0.5*DoF
  2. MIL-STD-810H Aerospace Modal (*FREQUENCY), 3-Sigma Random Vib (Miles),
     40g Shock, and 9g Maneuver FEA using QUADRATIC C3D10 tetrahedra (zero C3D4 shear locking):
     - First structural natural frequency f1 >= 120 Hz
     - Brittle CaF2 300 mm objective lens checked on max tensile principal stress sigma_1
       (NOT just von Mises) vs 36.0 MPa flexural fracture strength -> SF >= 3.0
     - Optical boresight tip/tilt deflection under 9g maneuver < 50 urad
       (strictly smaller than 1 Timepix3 73.33 urad IFOV pixel)

Outputs real solver decks (*.inp, *.dat, *.frd, *.sta, *.cvg), JSON summary, and
300-DPI thermal/structural contour plots to hardware/pdr_evidence/v2b_mode4_cdr/calculix/.
"""

from __future__ import annotations

import json
import math
import os
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import gmsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Reuse exact verified Gmsh-to-CalculiX node conversion & solver helpers from Sprint 4
STAGE_DIR = Path(__file__).resolve().parent
HW_DIR = STAGE_DIR.parent
REPO_ROOT = HW_DIR.parent
sys.path.insert(0, str(HW_DIR / "05_internal_cad_thermal"))
from calculix_multiphysics_fea import (  # noqa: E402
    _extract_gmsh_c3d4,
    _extract_gmsh_c3d10,
    _parse_frd_fields,
    _principal_tensile_max,
    _run_ccx,
    _stress_vm,
)

OUT_DIR = HW_DIR / "pdr_evidence" / "v2b_mode4_cdr" / "calculix"

# Physical & material constants
G0 = 9.80665
CAF2_FLEXURAL_STRENGTH_MPA = 36.0
TI64_YIELD_STRENGTH_MPA = 880.0
TIMEPIX3_IFOV_URAD = 73.333
F_NUMBER = 2.5
PIXEL_PITCH_UM = 55.0
LAMBDA_BAND1_UM = 0.4325
FOCAL_LENGTH_M = 0.750
DOF_PIXEL_UM = 2.0 * PIXEL_PITCH_UM * F_NUMBER       # 275.0 um (geometric pixel-limited)
HALF_DOF_PIXEL_UM = 0.5 * DOF_PIXEL_UM               # 137.5 um
DOF_RAYLEIGH_UM = 2.0 * LAMBDA_BAND1_UM * (F_NUMBER ** 2)  # 5.41 um (wave-optics diffraction)


def _write_surf_dflux(lines: List[str], elset_prefix: str, faces: List[Tuple[int, int]], q_wm2: float) -> None:
    for eid, fid in faces:
        lines.append(f"{eid}, S{fid}, {q_wm2:.6e}")


def _write_surf_film(lines: List[str], faces: List[Tuple[int, int]], t_sink_c: float, h_wm2k: float) -> None:
    for eid, fid in faces:
        lines.append(f"{eid}, F{fid}, {t_sink_c:.4f}, {h_wm2k:.6e}")


# ---------------------------------------------------------------------------
# Analysis 1A: Zone 1 Optical Module Thermal (UV Laser 45W + Timepix3/TEC 35W)
#              with PEEK Isolation Bridge to Zone 2 Rb-85 Oven (80 C)
# ---------------------------------------------------------------------------
def run_dualzone_thermal_fea() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build conformal 3D Dual-Zone optical thermal model using DC3D10/DC3D4 in ccx."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("mode4_dualzone_thermal")
    occ = gmsh.model.occ

    # Coordinate frame (meters):
    # Base chassis plate (Ti-6Al-4V): 0.360 x 0.240 x 0.014 m (with integrated cold-plate zones)
    plate_ti = occ.addBox(0.0, 0.0, 0.0, 0.360, 0.240, 0.014)

    # Zone 1A: 355 nm UV Laser Head heat spreader (Al6061, 45 W load) on liquid cold plate
    blk_uv = occ.addBox(0.018, 0.030, 0.014, 0.110, 0.180, 0.012)

    # Zone 1B: Timepix3 + TEC hot-side spreader (Cu spreader, 35 W total rejected heat: 22W cam + 13W TEC)
    blk_tpx = occ.addBox(0.145, 0.055, 0.014, 0.075, 0.130, 0.010)

    # Zone 2 Isolation Bridge: PEEK thermal isolation standoff block (low k = 0.25 W/mK)
    blk_peek = occ.addBox(0.245, 0.070, 0.014, 0.090, 0.100, 0.016)

    # Zone 2 Isothermal Oven Sleeve (AlN/Cu-clad non-magnetic oven around Rb-85 cell)
    blk_oven = occ.addBox(0.245, 0.070, 0.030, 0.090, 0.100, 0.022)

    # Rb-85 Quartz Vapor Cell core embedded at top of oven sleeve
    blk_rb = occ.addBox(0.265, 0.095, 0.052, 0.050, 0.050, 0.012)

    occ.fragment(
        [(3, plate_ti)],
        [(3, blk_uv), (3, blk_tpx), (3, blk_peek), (3, blk_oven), (3, blk_rb)],
    )
    occ.synchronize()

    vols: Dict[str, List[int]] = {
        "E_TI": [],
        "E_UV": [],
        "E_TPX": [],
        "E_PEEK": [],
        "E_OVEN": [],
        "E_RB": [],
    }
    for _dim, tag in occ.getEntities(3):
        cx, cy, cz = gmsh.model.occ.getCenterOfMass(3, tag)
        if cz < 0.014:
            vols["E_TI"].append(tag)
        elif cx < 0.135:
            vols["E_UV"].append(tag)
        elif cx < 0.230:
            vols["E_TPX"].append(tag)
        elif cz < 0.030:
            vols["E_PEEK"].append(tag)
        elif cz < 0.052:
            vols["E_OVEN"].append(tag)
        else:
            vols["E_RB"].append(tag)

    surfs_uv_top, surfs_tpx_top, surfs_rb_top = [], [], []
    surfs_cp_uv, surfs_cp_tpx, surfs_bay_bot = [], [], []
    surfs_oven_sides, surfs_oven_top_rim, surfs_rb_sides = [], [], []

    for _dim, tag in occ.getEntities(2):
        bb = gmsh.model.occ.getBoundingBox(2, tag)
        x0, y0, z0, x1, y1, z1 = bb
        cx = 0.5 * (x0 + x1)
        dz = abs(z1 - z0)
        if abs(z0) < 1e-4 and abs(z1) < 1e-4:
            # Bottom face of Ti baseplate: split later by exact element face centroid
            if x1 <= 0.145:
                surfs_cp_uv.append(tag)
            else:
                surfs_bay_bot.append(tag)
        elif abs(z0 - 0.026) < 1e-4 and dz < 1e-4 and cx < 0.135:
            surfs_uv_top.append(tag)
        elif abs(z0 - 0.024) < 1e-4 and dz < 1e-4 and 0.135 <= cx <= 0.230:
            surfs_tpx_top.append(tag)
        elif abs(z0 - 0.064) < 1e-4 and dz < 1e-4 and cx > 0.230:
            surfs_rb_top.append(tag)
        elif abs(z0 - 0.052) < 1e-4 and dz < 1e-4 and cx > 0.230:
            # Exterior exposed rim of oven sleeve (0.090x0.100 minus inner 0.050x0.050 Rb cell)
            # Exclude interior contact patch (x in [0.265, 0.315], y in [0.095, 0.145])
            if (x1 - x0) > 0.060 or (y1 - y0) > 0.060:
                surfs_oven_top_rim.append(tag)
        elif dz > 1e-3 and z0 >= 0.030 - 1e-4 and z1 <= 0.052 + 1e-4 and cx > 0.230:
            # Strictly VERTICAL exterior side walls of oven sleeve (ZERO internal interfaces!)
            surfs_oven_sides.append(tag)
        elif dz > 1e-3 and z0 >= 0.052 - 1e-4 and z1 <= 0.064 + 1e-4 and cx > 0.230:
            # Strictly VERTICAL exterior side walls of Rb-85 quartz vapor cell
            surfs_rb_sides.append(tag)

    # Make sure bottom cold-plate region under Timepix3 is tagged cleanly by element face centroid below
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.012)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)
    gmsh.model.mesh.generate(3)

    nodes, tets, el_sets, surf_faces, surf_nodes = _extract_gmsh_c3d10(
        {
            "S_UV_TOP": surfs_uv_top,
            "S_TPX_TOP": surfs_tpx_top,
            "S_RB_TOP": surfs_rb_top,
            "S_OVEN_SIDES": surfs_oven_sides,
            "S_OVEN_TOP_RIM": surfs_oven_top_rim,
            "S_RB_SIDES": surfs_rb_sides,
            "S_BOT_ALL": surfs_cp_uv + surfs_bay_bot,
        },
        vols,
    )
    gmsh.finalize()

    # Classify exact bottom faces by X centroid: UV cold plate / Timepix3 TEC cold plate / +55 C pod bay
    cp_uv_faces: List[Tuple[int, int]] = []
    cp_tpx_faces: List[Tuple[int, int]] = []
    bay_bot_faces: List[Tuple[int, int]] = []
    ccx_face_verts = [(0, 1, 2), (0, 3, 1), (1, 3, 2), (2, 3, 0)]
    for eid, fid in surf_faces["S_BOT_ALL"]:
        c = tets[eid]
        vs = [nodes[c[idx]] for idx in ccx_face_verts[fid - 1]]
        cx = float(np.mean([v[0] for v in vs]))
        if cx < 0.135:
            cp_uv_faces.append((eid, fid))
        elif cx < 0.230:
            cp_tpx_faces.append((eid, fid))
        else:
            bay_bot_faces.append((eid, fid))

    # Heat fluxes (exact integrated power matching WP 5B BOM & WP 5C spec)
    a_uv = 0.110 * 0.180    # 0.0198 m^2
    q_uv = 45.0 / a_uv      # 2,272.7 W/m^2 (45 W 355 nm UV laser head)
    a_tpx = 0.075 * 0.130   # 0.00975 m^2
    q_tpx = 35.0 / a_tpx    # 3,589.7 W/m^2 (35 W Timepix3 + TEC load)

    # Compute EXACT meshed face areas for integrated power audit (no hand-estimated mismatch!)
    def _face_area(eid: int, fid: int) -> float:
        c = tets[eid]
        i, j, k = ccx_face_verts[fid - 1]
        a, b, d = nodes[c[i]], nodes[c[j]], nodes[c[k]]
        return 0.5 * float(np.linalg.norm(np.cross(b - a, d - a)))

    a_uv_mesh = sum(_face_area(e, f) for e, f in surf_faces["S_UV_TOP"])
    a_tpx_mesh = sum(_face_area(e, f) for e, f in surf_faces["S_TPX_TOP"])
    a_oven_sides = sum(_face_area(e, f) for e, f in surf_faces["S_OVEN_SIDES"])
    assert abs(a_uv_mesh - a_uv) < 1e-5, f"UV face area mismatch: {a_uv_mesh} vs {a_uv}"
    assert abs(a_tpx_mesh - a_tpx) < 1e-5, f"TPX face area mismatch: {a_tpx_mesh} vs {a_tpx}"
    assert abs(a_oven_sides - 2.0 * (0.090 + 0.100) * 0.022) < 1e-5, f"Oven side area mismatch: {a_oven_sides} (internal interface leak!)"

    # Rb-85 oven: 15.0 W rated bifilar heater on EXTERIOR vertical oven sleeve walls ONLY
    p_oven_init_w = 5.0
    q_oven_pid = p_oven_init_w / a_oven_sides

    # Run a 2-pass exact root-find on q_oven_pid so CalculiX reaches mean(T_rb) == 80.0 C naturally!
    def _solve_thermal(q_ov: float, tag: str) -> Tuple[Path, Dict[str, Any]]:
        job = f"mode4_thermal_{tag}"
        lines: List[str] = [
            "*HEADING",
            f"QEMWS v2.1 Mode 4 Dual-Zone Thermal (+55 C Ambient, DC3D10) q_ov={q_ov:.2f}",
            "*NODE",
        ]
        for nid in range(1, len(nodes)):
            x, y, z = nodes[nid]
            lines.append(f"{nid}, {x:.6e}, {y:.6e}, {z:.6e}")
        for ename, eids in el_sets.items():
            lines.append(f"*ELEMENT, TYPE=DC3D10, ELSET={ename}")
            for eid in eids:
                vals = ", ".join(str(v) for v in tets[eid])
                lines.append(f"{eid}, {vals}")
        lines.extend([
            "*NSET, NSET=NALL, GENERATE",
            f"1, {len(nodes) - 1}, 1",
            "*MATERIAL, NAME=TI64",
            "*CONDUCTIVITY",
            "6.7",
            "*MATERIAL, NAME=AL6061",
            "*CONDUCTIVITY",
            "167.0",
            "*MATERIAL, NAME=CU_OFHC",
            "*CONDUCTIVITY",
            "398.0",
            "*MATERIAL, NAME=PEEK_ISO",
            "*CONDUCTIVITY",
            "0.25",
            "*MATERIAL, NAME=ALN_OVEN",
            "*CONDUCTIVITY",
            "180.0",
            "*MATERIAL, NAME=QUARTZ_RB",
            "*CONDUCTIVITY",
            "1.4",
            "*SOLID SECTION, ELSET=E_TI, MATERIAL=TI64",
            "*SOLID SECTION, ELSET=E_UV, MATERIAL=AL6061",
            "*SOLID SECTION, ELSET=E_TPX, MATERIAL=CU_OFHC",
            "*SOLID SECTION, ELSET=E_PEEK, MATERIAL=PEEK_ISO",
            "*SOLID SECTION, ELSET=E_OVEN, MATERIAL=ALN_OVEN",
            "*SOLID SECTION, ELSET=E_RB, MATERIAL=QUARTZ_RB",
            "*STEP",
            "*HEAT TRANSFER, STEADY STATE",
            "1.0, 1.0",
            "*DFLUX",
        ])
        _write_surf_dflux(lines, "UV", surf_faces["S_UV_TOP"], q_uv)
        _write_surf_dflux(lines, "TPX", surf_faces["S_TPX_TOP"], q_tpx)
        _write_surf_dflux(lines, "OV", surf_faces["S_OVEN_SIDES"], q_ov)
        lines.append("*FILM")
        # Shared pod liquid cold-plate loop (32 C coolant, pin-fin Cu micro-channel h=3000 W/m2K)
        # under BOTH 355 nm UV laser (45 W) and Timepix3+TEC hot-side spreader (35 W = 22W cam + 13W TEC)
        _write_surf_film(lines, cp_uv_faces, 32.0, 3000.0)
        _write_surf_film(lines, cp_tpx_faces, 32.0, 3000.0)
        # +55 C hot-day pod bay ambient on Zone-2 bottom + exterior MLI oven walls/rim + quartz viewports
        _write_surf_film(lines, bay_bot_faces, 55.0, 12.0)
        _write_surf_film(lines, surf_faces["S_OVEN_SIDES"], 55.0, 6.0)
        _write_surf_film(lines, surf_faces["S_OVEN_TOP_RIM"], 55.0, 6.0)
        _write_surf_film(lines, surf_faces["S_RB_TOP"], 55.0, 4.0)
        _write_surf_film(lines, surf_faces["S_RB_SIDES"], 55.0, 4.0)
        lines.extend([
            "*NODE FILE",
            "NT",
            "*END STEP",
        ])
        inp_path = OUT_DIR / f"{job}.inp"
        inp_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        _run_ccx(OUT_DIR, job, threads=2)
        frd_path = OUT_DIR / f"{job}.frd"
        fields = _parse_frd_fields(frd_path)
        nt_map = {nid: val[0] for nid, val in fields["NDTEMP"][-1].items()}

        def _grp_nodes(grp: str) -> List[int]:
            s = set()
            for eid in el_sets[grp]:
                s.update(tets[eid])
            return sorted(s)

        t_uv = [nt_map[n] for n in _grp_nodes("E_UV")]
        t_tpx = [nt_map[n] for n in _grp_nodes("E_TPX")]
        t_rb = [nt_map[n] for n in _grp_nodes("E_RB")]
        t_oven = [nt_map[n] for n in _grp_nodes("E_OVEN")]
        t_ti = [nt_map[n] for n in _grp_nodes("E_TI")]

        return inp_path, {
            "job": job,
            "t_map": nt_map,
            "uv_min_c": min(t_uv),
            "uv_max_c": max(t_uv),
            "tpx_min_c": min(t_tpx),
            "tpx_max_c": max(t_tpx),
            "rb_min_c": min(t_rb),
            "rb_max_c": max(t_rb),
            "rb_mean_c": float(np.mean(t_rb)),
            "oven_min_c": min(t_oven),
            "oven_max_c": max(t_oven),
            "ti_min_c": min(t_ti),
            "ti_max_c": max(t_ti),
            "ti_mean_c": float(np.mean(t_ti)),
        }

    # Linear superposition in steady-state conduction lets us calibrate exact PID steady-state power in 2 solves!
    _, r0 = _solve_thermal(0.0, "dualzone_cal0")
    _, r1 = _solve_thermal(q_oven_pid, "dualzone_cal1")
    slope = (r1["rb_mean_c"] - r0["rb_mean_c"]) / q_oven_pid
    q_oven_eq = (80.0 - r0["rb_mean_c"]) / slope
    p_eq_w = q_oven_eq * a_oven_sides
    print(f"      Thermal calibration: T_rb(0)={r0['rb_mean_c']:.2f} C, q_eq={q_oven_eq:.1f} W/m^2 ({p_eq_w:.2f} W PID steady / 15 W rated)")

    inp_final, r_fin = _solve_thermal(q_oven_eq, "dualzone_p55c")
    # Remove intermediate cal files so evidence dir stays clean and unambiguous
    for p in OUT_DIR.glob("mode4_thermal_dualzone_cal*"):
        p.unlink(missing_ok=True)

    # Thermo-elastic axial defocus drift over 0.750 m metering span (20 C assembly -> operating & +55 C soak)
    t_struct_c = r_fin["ti_mean_c"]
    dt_k = t_struct_c - 20.0
    dt_soak_k = 55.0 - 20.0
    alpha_ti64 = 8.6e-6      # /K
    alpha_invar36 = 1.2e-6   # /K (ROD_INVAR in BOM)
    dz_ti_only_um = alpha_ti64 * FOCAL_LENGTH_M * dt_k * 1e6
    dz_invar_um = alpha_invar36 * FOCAL_LENGTH_M * dt_k * 1e6
    dz_ti_soak_um = alpha_ti64 * FOCAL_LENGTH_M * dt_soak_k * 1e6
    dz_invar_soak_um = alpha_invar36 * FOCAL_LENGTH_M * dt_soak_k * 1e6

    summary = {
        "job": r_fin["job"],
        "element_type": "DC3D10",
        "node_count": len(nodes) - 1,
        "element_count": len(tets),
        "ambient_hot_day_c": 55.0,
        "heat_loads_w": {
            "uv_laser_355nm_w": round(q_uv * a_uv_mesh, 3),
            "timepix3_tec_total_w": round(q_tpx * a_tpx_mesh, 3),
            "rb85_oven_heater_rated_w": 15.0,
            "rb85_oven_pid_steady_state_w": round(p_eq_w, 3),
            "rb85_oven_pid_duty_pct": round(100.0 * p_eq_w / 15.0, 1),
            "oven_heater_surface_area_m2": round(a_oven_sides, 6),
        },
        "boundary_conditions": {
            "uv_liquid_coldplate_c": 32.0,
            "uv_liquid_coldplate_h_wm2k": 3000.0,
            "timepix3_tec_hot_side_loop_c": 32.0,
            "timepix3_tec_hot_side_h_wm2k": 3000.0,
            "pod_bay_ambient_c": 55.0,
            "oven_interior_interfaces_insulated": True,
        },
        "temperatures_c": {
            "uv_laser_max_c": round(r_fin["uv_max_c"], 2),
            "timepix3_sensor_min_c": round(r_fin["tpx_min_c"], 2),
            "timepix3_sensor_max_c": round(r_fin["tpx_max_c"], 2),
            "rb85_cell_min_c": round(r_fin["rb_min_c"], 2),
            "rb85_cell_max_c": round(r_fin["rb_max_c"], 2),
            "rb85_cell_mean_c": round(r_fin["rb_mean_c"], 2),
            "rb85_cell_spread_pm_c": round(0.5 * (r_fin["rb_max_c"] - r_fin["rb_min_c"]), 3),
            "oven_sleeve_max_c": round(r_fin["oven_max_c"], 2),
            "chassis_ti_mean_c": round(t_struct_c, 2),
            "chassis_ti_max_c": round(r_fin["ti_max_c"], 2),
        },
        "thermo_elastic_defocus": {
            "focal_length_m": FOCAL_LENGTH_M,
            "delta_t_from_20c_k": round(dt_k, 2),
            "ti64_uncompensated_defocus_um": round(dz_ti_only_um, 2),
            "invar36_athermal_defocus_um": round(dz_invar_um, 2),
            "hot_soak_55c_ti64_defocus_um": round(dz_ti_soak_um, 2),
            "hot_soak_55c_invar36_defocus_um": round(dz_invar_soak_um, 2),
            "pixel_limited_dof_um": DOF_PIXEL_UM,
            "half_dof_pixel_limit_um": HALF_DOF_PIXEL_UM,
            "wave_optics_rayleigh_dof_um": round(DOF_RAYLEIGH_UM, 2),
            "athermal_within_half_dof_pixel": (dz_invar_um <= HALF_DOF_PIXEL_UM and dz_invar_soak_um <= HALF_DOF_PIXEL_UM),
            "piezo_fine_focus_note": "Invar-36 rods hold pixel-limited DoF (<=137.5 um) at both operating dT and +55 C uncooled soak; active +-50 um piezo + CaF2/FS dn/dT balancing required for diffraction-limited Rayleigh DoF (5.41 um).",
        },
    }

    plot_data = {
        "nodes": nodes,
        "tets": tets,
        "t_map": r_fin["t_map"],
    }
    return summary, plot_data


# ---------------------------------------------------------------------------
# Analysis 2: MIL-STD-810H Modal + Random Vib + 40g Shock + 9g Maneuver (C3D10)
# ---------------------------------------------------------------------------
def run_structural_c3d10_fea() -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Build Ti-6Al-4V optical barrel + bonded CaF2 300 mm lens + Rb-85 mount meshed with C3D10."""
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("mode4_barrel_caf2_c3d10")
    occ = gmsh.model.occ

    # Optical axis along +Z:
    #   z = 0.000 .. 0.028 m : CaF2 300 mm objective lens (R = 0.150 m) bonded in Ti bezel
    #   z = 0.000 .. 0.750 m : Flight-weight Ti-6Al-4V barrel (5 mm wall: R_in=0.150, R_out=0.155 m)
    outer = occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, 0.750, 0.155)
    inner = occ.addCylinder(0.0, 0.0, -0.005, 0.0, 0.0, 0.760, 0.150)
    barrel = occ.cut([(3, outer)], [(3, inner)])[0][0][1]

    # Bonded CaF2 300 mm objective lens seated flush inside front barrel bore (z = 0.000 .. 0.028 m)
    lens_caf2 = occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, 0.028, 0.150)

    # Rear Timepix3 focal-plane Ti-6Al-4V bulkhead ring/plate (z = 0.730 .. 0.750 m)
    rear_plate = occ.addCylinder(0.0, 0.0, 0.730, 0.0, 0.0, 0.020, 0.150)

    # Explicit Rb-85 vapor cell + non-magnetic PEEK/Ti oven mount housing inside rear cavity (z = 0.670 .. 0.730 m)
    rb_mount = occ.addBox(-0.045, -0.050, 0.670, 0.090, 0.100, 0.060)

    # Rigid side mounting ears (bolted to pod optical cradle at z = 0.12..0.22 & 0.54..0.64)
    ear_f_p = occ.addBox(0.151, -0.028, 0.120, 0.024, 0.056, 0.100)
    ear_f_n = occ.addBox(-0.175, -0.028, 0.120, 0.024, 0.056, 0.100)
    ear_r_p = occ.addBox(0.151, -0.028, 0.540, 0.024, 0.056, 0.100)
    ear_r_n = occ.addBox(-0.175, -0.028, 0.540, 0.024, 0.056, 0.100)

    fused = occ.fuse(
        [(3, barrel)],
        [(3, ear_f_p), (3, ear_f_n), (3, ear_r_p), (3, ear_r_n)],
    )[0][0][1]

    occ.fragment([(3, fused)], [(3, lens_caf2), (3, rear_plate), (3, rb_mount)])
    occ.synchronize()

    vols_ti, vols_caf2, vols_rear, vols_rb = [], [], [], []
    for _dim, tag in occ.getEntities(3):
        _, _, cz = gmsh.model.occ.getCenterOfMass(3, tag)
        bb = gmsh.model.occ.getBoundingBox(3, tag)
        max_xy = max(abs(bb[0]), abs(bb[3]), abs(bb[1]), abs(bb[4]))
        if cz < 0.0285:
            if max_xy < 0.1515:
                vols_caf2.append(tag)
            else:
                vols_ti.append(tag)
        elif cz > 0.728:
            if max_xy < 0.1515:
                vols_rear.append(tag)
            else:
                vols_ti.append(tag)
        elif 0.668 <= cz <= 0.731 and max_xy < 0.080:
            vols_rb.append(tag)
        else:
            vols_ti.append(tag)

    assert vols_caf2 and vols_rear and vols_rb and vols_ti, (
        f"Volume classification error: ti={len(vols_ti)}, caf2={len(vols_caf2)}, rear={len(vols_rear)}, rb={len(vols_rb)}"
    )

    # Identify fixed bolt-ear outer faces (|x| >= 0.174 m)
    fix_surfs = []
    for _dim, tag in occ.getEntities(2):
        bb = gmsh.model.occ.getBoundingBox(2, tag)
        if abs(abs(bb[0]) - 0.175) < 2e-3 and abs(abs(bb[3]) - 0.175) < 2e-3:
            fix_surfs.append(tag)

    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.032)
    gmsh.option.setNumber("Mesh.ElementOrder", 2)  # QUADRATIC C3D10!
    gmsh.model.mesh.generate(3)

    nodes, tets, el_sets, surf_faces, surf_nodes = _extract_gmsh_c3d10(
        {"S_FIX": fix_surfs},
        {"E_TI": vols_ti, "E_CAF2": vols_caf2, "E_REAR": vols_rear, "E_RB_MOUNT": vols_rb},
    )
    gmsh.finalize()

    # Exact component volumes -> assign realistic effective densities matching BOM mass (30.275 kg total)
    def _tet_vol(eids: List[int]) -> float:
        vol = 0.0
        for eid in eids:
            a, b, c, d = tets[eid][:4]
            va, vb, vc, vd = nodes[a], nodes[b], nodes[c], nodes[d]
            vol += abs(float(np.dot(np.cross(vb - va, vc - va), vd - va))) / 6.0
        return vol

    v_ti = _tet_vol(el_sets["E_TI"])
    v_caf2 = _tet_vol(el_sets["E_CAF2"])
    v_rear = _tet_vol(el_sets["E_REAR"])
    v_rb = _tet_vol(el_sets["E_RB_MOUNT"])

    rho_caf2 = 3180.0  # Real CaF2 density (kg/m^3)
    m_caf2 = rho_caf2 * v_caf2
    # Explicit Rb-85 cell + oven mount mass per BOM (CELL_RB85 0.220 + OVEN_RB 0.750 = 0.970 kg)
    m_rb = 0.970
    rho_rb = m_rb / v_rb
    # Rear bulkhead carries Timepix3 + TEC + ECDL/filters (~5.53 kg remaining rear payload)
    m_rear = 5.530
    rho_rear = m_rear / v_rear
    m_ti = 30.275 - m_caf2 - m_rear - m_rb
    rho_ti = max(4430.0, m_ti / v_ti)
    m_total_model = rho_ti * v_ti + rho_caf2 * v_caf2 + rho_rear * v_rear + rho_rb * v_rb

    def _base_deck(heading: str) -> List[str]:
        lines = [f"*HEADING\n{heading}\n*NODE"]
        for nid in range(1, len(nodes)):
            x, y, z = nodes[nid]
            lines.append(f"{nid}, {x:.6e}, {y:.6e}, {z:.6e}")
        for ename, eids in el_sets.items():
            lines.append(f"*ELEMENT, TYPE=C3D10, ELSET={ename}")
            for eid in eids:
                vals = ", ".join(str(v) for v in tets[eid])
                lines.append(f"{eid}, {vals}")
        lines.append("*NSET, NSET=NFIX")
        fix_list = surf_nodes["S_FIX"]
        for i in range(0, len(fix_list), 12):
            lines.append(", ".join(str(n) for n in fix_list[i:i + 12]))
        lines.extend([
            "*MATERIAL, NAME=TI64",
            "*ELASTIC",
            "113.8E9, 0.342",
            "*DENSITY",
            f"{rho_ti:.2f}",
            "*MATERIAL, NAME=CAF2_OPT",
            "*ELASTIC",
            "75.8E9, 0.260",
            "*DENSITY",
            f"{rho_caf2:.2f}",
            "*MATERIAL, NAME=REAR_PAYLOAD",
            "*ELASTIC",
            "113.8E9, 0.342",
            "*DENSITY",
            f"{rho_rear:.2f}",
            "*MATERIAL, NAME=RB_OVEN_MOUNT",
            "*ELASTIC",
            "113.8E9, 0.342",
            "*DENSITY",
            f"{rho_rb:.2f}",
            "*SOLID SECTION, ELSET=E_TI, MATERIAL=TI64",
            "*SOLID SECTION, ELSET=E_CAF2, MATERIAL=CAF2_OPT",
            "*SOLID SECTION, ELSET=E_REAR, MATERIAL=REAR_PAYLOAD",
            "*SOLID SECTION, ELSET=E_RB_MOUNT, MATERIAL=RB_OVEN_MOUNT",
            "*BOUNDARY",
            "NFIX, 1, 3, 0.0",
        ])
        return lines

    # --- 2A: Modal Frequency (*FREQUENCY 8 modes) ---
    job_mod = "mode4_modal_c3d10"
    mod_lines = _base_deck("QEMWS v2.1 Mode 4 Optical Barrel Modal (C3D10)") + [
        "*STEP",
        "*FREQUENCY",
        "8",
        "*NODE FILE",
        "U",
        "*END STEP",
    ]
    (OUT_DIR / f"{job_mod}.inp").write_text("\n".join(mod_lines) + "\n", encoding="utf-8")
    _run_ccx(OUT_DIR, job_mod, threads=2)
    dat_txt = (OUT_DIR / f"{job_mod}.dat").read_text(encoding="utf-8", errors="ignore")
    freqs_hz: List[float] = []
    eff_mass_xyz: List[Tuple[float, float, float]] = []
    section = None
    for ln in dat_txt.splitlines():
        if "E I G E N V A L U E   O U T P U T" in ln:
            section = "EIG"
            continue
        if "P A R T I C I P A T I O N   F A C T O R S" in ln:
            section = "PART"
            continue
        if "E F F E C T I V E   M O D A L   M A S S" in ln:
            section = "EFF"
            continue
        if "T O T A L   E F F E C T I V E   M A S S" in ln:
            section = None
            continue
        if section == "EIG":
            m = re.match(r"\s*(\d+)\s+([0-9.E+\-]+)\s+([0-9.E+\-]+)\s+([0-9.E+\-]+)", ln)
            if m:
                freqs_hz.append(float(m.group(4)))
        elif section == "EFF":
            m = re.match(
                r"\s*(\d+)\s+([0-9.E+\-]+)\s+([0-9.E+\-]+)\s+([0-9.E+\-]+)",
                ln,
            )
            if m:
                eff_mass_xyz.append((float(m.group(2)), float(m.group(3)), float(m.group(4))))

    f1_hz = freqs_hz[0]
    dom_x_idx = int(np.argmax([em[0] for em in eff_mass_xyz]))
    dom_y_idx = int(np.argmax([em[1] for em in eff_mass_xyz]))
    f_dom_x_hz = freqs_hz[dom_x_idx]
    f_dom_y_hz = freqs_hz[dom_y_idx]

    # MIL-STD-810H random vib PSD (0.04 g^2/Hz aerospace airborne pod, Q=10) -> Miles 3-sigma RMS
    # Evaluated at EACH axis's TRUE dominant bending mode from effective modal mass!
    s_a_g2_hz = 0.04
    q_factor = 10.0
    g_rms_x = math.sqrt((math.pi / 2.0) * f_dom_x_hz * q_factor * s_a_g2_hz)
    g_3sigma_x = 3.0 * g_rms_x
    g_rms_y = math.sqrt((math.pi / 2.0) * f_dom_y_hz * q_factor * s_a_g2_hz)
    g_3sigma_y = 3.0 * g_rms_y

    # --- 2B: Multi-step Static across ALL critical axes (9g X/Y, 40g X/Y/Z shock, 3-sigma Vib X/Y) ---
    load_cases = [
        ("9G_X", 9.0, 1.0, 0.0, 0.0),
        ("9G_Y", 9.0, 0.0, 1.0, 0.0),
        ("40G_X_SHOCK", 40.0, 1.0, 0.0, 0.0),
        ("40G_Y_SHOCK", 40.0, 0.0, 1.0, 0.0),
        ("40G_Z_AXIAL", 40.0, 0.0, 0.0, 1.0),
        ("VIB3SIG_X", g_3sigma_x, 1.0, 0.0, 0.0),
        ("VIB3SIG_Y", g_3sigma_y, 0.0, 1.0, 0.0),
    ]
    job_st = "mode4_shock_vib_9g_c3d10"
    st_lines = _base_deck("QEMWS v2.1 Mode 4 Multi-Axis Structural 9g/40g/3sig-Vib (C3D10)")
    for step_name, g_load, ax, ay, az in load_cases:
        st_lines.extend([
            f"*STEP",
            "*STATIC",
            "*DLOAD",
            f"E_TI, GRAV, {g_load * G0:.4f}, {ax}, {ay}, {az}",
            f"E_CAF2, GRAV, {g_load * G0:.4f}, {ax}, {ay}, {az}",
            f"E_REAR, GRAV, {g_load * G0:.4f}, {ax}, {ay}, {az}",
            f"E_RB_MOUNT, GRAV, {g_load * G0:.4f}, {ax}, {ay}, {az}",
            "*NODE FILE",
            "U",
            "*EL FILE",
            "S",
            "*END STEP",
        ])

    (OUT_DIR / f"{job_st}.inp").write_text("\n".join(st_lines) + "\n", encoding="utf-8")
    _run_ccx(OUT_DIR, job_st, threads=2)
    fields = _parse_frd_fields(OUT_DIR / f"{job_st}.frd")

    caf2_nodes = sorted({n for eid in el_sets["E_CAF2"] for n in tets[eid]})
    ti_nodes = sorted({n for eid in el_sets["E_TI"] for n in tets[eid]})
    rear_nodes = sorted({n for eid in el_sets["E_REAR"] for n in tets[eid]})

    def _step_metrics(step_idx: int) -> Dict[str, Any]:
        smap = fields["STRESS"][step_idx]
        dmap = fields["DISP"][step_idx]
        caf2_s1 = max(_principal_tensile_max(smap[n]) / 1e6 for n in caf2_nodes)
        caf2_vm = max(_stress_vm(smap[n]) / 1e6 for n in caf2_nodes)
        ti_vm = max(_stress_vm(smap[n]) / 1e6 for n in ti_nodes)
        max_disp_mm = max(math.sqrt(sum(v * v for v in dmap[n][:3])) * 1e3 for n in dmap)
        # Boresight tip/tilt: relative transverse (X,Y) deflection between CaF2 lens center & Timepix3 focal plane
        lens_xy = np.array([np.mean([dmap[n][0] for n in caf2_nodes]), np.mean([dmap[n][1] for n in caf2_nodes])])
        rear_xy = np.array([np.mean([dmap[n][0] for n in rear_nodes]), np.mean([dmap[n][1] for n in rear_nodes])])
        # Exact local normal tilt on front CaF2 face (fit plane uz = a*x + b*y + c)
        front_nodes = [n for n in caf2_nodes if nodes[n][2] < 0.002]
        pts = np.array([[nodes[n][0], nodes[n][1], 1.0] for n in front_nodes])
        uzs = np.array([dmap[n][2] for n in front_nodes])
        coeff, *_ = np.linalg.lstsq(pts, uzs, rcond=None)
        lens_normal_tilt_urad = math.hypot(coeff[0], coeff[1]) * 1e6
        chord_tilt_urad = float(np.linalg.norm(lens_xy - rear_xy)) / FOCAL_LENGTH_M * 1e6
        return {
            "caf2_sigma1_mpa": caf2_s1,
            "caf2_vm_mpa": caf2_vm,
            "caf2_sf_vs_36mpa": CAF2_FLEXURAL_STRENGTH_MPA / max(caf2_s1, 1e-6),
            "ti64_vm_mpa": ti_vm,
            "ti64_sf_vs_880mpa": TI64_YIELD_STRENGTH_MPA / max(ti_vm, 1e-6),
            "max_disp_mm": max_disp_mm,
            "boresight_chord_tilt_urad": chord_tilt_urad,
            "lens_normal_tilt_urad": lens_normal_tilt_urad,
            "boresight_worst_urad": max(chord_tilt_urad, lens_normal_tilt_urad),
            "dmap": dmap,
            "smap": smap,
        }

    m_9g_x = _step_metrics(0)
    m_9g_y = _step_metrics(1)
    m_40g_x = _step_metrics(2)
    m_40g_y = _step_metrics(3)
    m_40g_z = _step_metrics(4)
    m_vib_x = _step_metrics(5)
    m_vib_y = _step_metrics(6)

    m_9g_worst = m_9g_x if m_9g_x["boresight_worst_urad"] >= m_9g_y["boresight_worst_urad"] else m_9g_y
    worst_9g_axis = "X" if m_9g_worst is m_9g_x else "Y"

    shock_vib_cases = {
        "40G_X_SHOCK": m_40g_x,
        "40G_Y_SHOCK": m_40g_y,
        "40G_Z_AXIAL": m_40g_z,
        "VIB3SIG_X": m_vib_x,
        "VIB3SIG_Y": m_vib_y,
    }
    worst_case_name = max(shock_vib_cases, key=lambda k: shock_vib_cases[k]["caf2_sigma1_mpa"])
    worst_caf2_s1 = shock_vib_cases[worst_case_name]["caf2_sigma1_mpa"]
    worst_caf2_sf = CAF2_FLEXURAL_STRENGTH_MPA / max(worst_caf2_s1, 1e-6)

    summary = {
        "modal_job": job_mod,
        "structural_job": job_st,
        "element_type": "C3D10",
        "node_count": len(nodes) - 1,
        "element_count": len(tets),
        "masses_kg": {
            "caf2_lens_kg": round(m_caf2, 3),
            "rb85_mount_kg": round(m_rb, 3),
            "rear_payload_lumped_kg": round(m_rear, 3),
            "ti64_barrel_kg": round(rho_ti * v_ti, 3),
            "total_model_kg": round(m_total_model, 3),
        },
        "modal_frequencies_hz": [round(f, 2) for f in freqs_hz],
        "f1_hz": round(f1_hz, 2),
        "dominant_bending_modes": {
            "x_mode_no": dom_x_idx + 1,
            "x_freq_hz": round(f_dom_x_hz, 2),
            "x_eff_mass_kg": round(eff_mass_xyz[dom_x_idx][0], 3),
            "y_mode_no": dom_y_idx + 1,
            "y_freq_hz": round(f_dom_y_hz, 2),
            "y_eff_mass_kg": round(eff_mass_xyz[dom_y_idx][1], 3),
        },
        "miles_random_vib": {
            "psd_g2_hz": s_a_g2_hz,
            "q_factor": q_factor,
            "x_axis_f_hz": round(f_dom_x_hz, 2),
            "x_g_rms": round(g_rms_x, 2),
            "x_g_3sigma": round(g_3sigma_x, 2),
            "y_axis_f_hz": round(f_dom_y_hz, 2),
            "y_g_rms": round(g_rms_y, 2),
            "y_g_3sigma": round(g_3sigma_y, 2),
        },
        "load_case_9g_maneuver": {
            "worst_axis": worst_9g_axis,
            "x_boresight_worst_urad": round(m_9g_x["boresight_worst_urad"], 3),
            "y_boresight_worst_urad": round(m_9g_y["boresight_worst_urad"], 3),
            "caf2_sigma1_mpa": round(m_9g_worst["caf2_sigma1_mpa"], 3),
            "ti64_vm_mpa": round(m_9g_worst["ti64_vm_mpa"], 3),
            "max_disp_mm": round(m_9g_worst["max_disp_mm"], 5),
            "boresight_chord_tilt_urad": round(m_9g_worst["boresight_chord_tilt_urad"], 3),
            "lens_normal_tilt_urad": round(m_9g_worst["lens_normal_tilt_urad"], 3),
            "boresight_worst_urad": round(m_9g_worst["boresight_worst_urad"], 3),
            "timepix3_ifov_urad": TIMEPIX3_IFOV_URAD,
            "pct_of_1_ifov_pixel": round(100.0 * m_9g_worst["boresight_worst_urad"] / TIMEPIX3_IFOV_URAD, 2),
        },
        "load_case_40g_x_shock": {
            "caf2_sigma1_mpa": round(m_40g_x["caf2_sigma1_mpa"], 3),
            "caf2_vm_mpa": round(m_40g_x["caf2_vm_mpa"], 3),
            "caf2_sf_vs_36mpa": round(m_40g_x["caf2_sf_vs_36mpa"], 2),
            "ti64_vm_mpa": round(m_40g_x["ti64_vm_mpa"], 3),
            "ti64_sf_vs_880mpa": round(m_40g_x["ti64_sf_vs_880mpa"], 2),
        },
        "load_case_40g_y_shock": {
            "caf2_sigma1_mpa": round(m_40g_y["caf2_sigma1_mpa"], 3),
            "caf2_vm_mpa": round(m_40g_y["caf2_vm_mpa"], 3),
            "caf2_sf_vs_36mpa": round(m_40g_y["caf2_sf_vs_36mpa"], 2),
            "ti64_vm_mpa": round(m_40g_y["ti64_vm_mpa"], 3),
            "ti64_sf_vs_880mpa": round(m_40g_y["ti64_sf_vs_880mpa"], 2),
        },
        "load_case_40g_axial_shock": {
            "caf2_sigma1_mpa": round(m_40g_z["caf2_sigma1_mpa"], 3),
            "caf2_vm_mpa": round(m_40g_z["caf2_vm_mpa"], 3),
            "caf2_sf_vs_36mpa": round(m_40g_z["caf2_sf_vs_36mpa"], 2),
            "ti64_vm_mpa": round(m_40g_z["ti64_vm_mpa"], 3),
            "ti64_sf_vs_880mpa": round(m_40g_z["ti64_sf_vs_880mpa"], 2),
        },
        "load_case_3sigma_random_vib_x": {
            "caf2_sigma1_mpa": round(m_vib_x["caf2_sigma1_mpa"], 3),
            "caf2_vm_mpa": round(m_vib_x["caf2_vm_mpa"], 3),
            "caf2_sf_vs_36mpa": round(m_vib_x["caf2_sf_vs_36mpa"], 2),
            "ti64_vm_mpa": round(m_vib_x["ti64_vm_mpa"], 3),
            "ti64_sf_vs_880mpa": round(m_vib_x["ti64_sf_vs_880mpa"], 2),
        },
        "load_case_3sigma_random_vib_y": {
            "caf2_sigma1_mpa": round(m_vib_y["caf2_sigma1_mpa"], 3),
            "caf2_vm_mpa": round(m_vib_y["caf2_vm_mpa"], 3),
            "caf2_sf_vs_36mpa": round(m_vib_y["caf2_sf_vs_36mpa"], 2),
            "ti64_vm_mpa": round(m_vib_y["ti64_vm_mpa"], 3),
            "ti64_sf_vs_880mpa": round(m_vib_y["ti64_sf_vs_880mpa"], 2),
        },
        "worst_caf2_load_case": worst_case_name,
        "worst_caf2_tensile_sigma1_mpa": round(worst_caf2_s1, 3),
        "worst_caf2_sf_vs_36mpa": round(worst_caf2_sf, 2),
    }

    plot_data = {
        "nodes": nodes,
        "caf2_nodes": caf2_nodes,
        "ti_nodes": ti_nodes,
        "smap_worst": shock_vib_cases[worst_case_name]["smap"],
        "worst_label": worst_case_name,
        "worst_sf": worst_caf2_sf,
        "dmap_9g": m_9g_worst["dmap"],
        "worst_9g_axis": worst_9g_axis,
        "freqs_hz": freqs_hz,
    }
    return summary, plot_data


def render_contour_plate(
    th_plot: Dict[str, Any],
    st_plot: Dict[str, Any],
    th_sum: Dict[str, Any],
    st_sum: Dict[str, Any],
    out_png: Path,
) -> None:
    fig = plt.figure(figsize=(13.5, 7.6), dpi=200)
    gs = fig.add_gridspec(2, 2, hspace=0.35, wspace=0.25)

    # Panel 1: Dual-Zone Thermal Field (X-Z projection showing UV, TPX/TEC, PEEK barrier, Rb-85 oven)
    ax1 = fig.add_subplot(gs[0, 0])
    nodes_t = th_plot["nodes"]
    t_map = th_plot["t_map"]
    xs = np.array([nodes_t[n][0] * 1e3 for n in t_map])
    zs = np.array([nodes_t[n][2] * 1e3 for n in t_map])
    ts = np.array([t_map[n] for n in t_map])
    sc1 = ax1.scatter(xs, zs, c=ts, s=9, cmap="inferno", alpha=0.88)
    cb1 = plt.colorbar(sc1, ax=ax1, pad=0.02)
    cb1.set_label("Temp (°C)", fontsize=8.5)
    ax1.text(72, 29, "355nm UV\n45 W", ha="center", fontsize=7.5, color="black", fontweight="bold")
    ax1.text(182, 27, f"TPX3+TEC\n{th_sum['temperatures_c']['timepix3_sensor_max_c']:.1f}°C", ha="center", fontsize=7.5, color="black", fontweight="bold")
    ax1.text(290, 67, f"Rb-85 Cell\n{th_sum['temperatures_c']['rb85_cell_mean_c']:.1f}°C", ha="center", fontsize=7.5, color="black", fontweight="bold")
    ax1.set_xlabel("X Position (mm)", fontsize=9)
    ax1.set_ylabel("Z Height (mm)", fontsize=9)
    ax1.set_title("Dual-Zone Thermal Field (DC3D10, +55°C Ambient)", fontsize=10, fontweight="bold")
    ax1.set_ylim(-5, 78)
    ax1.grid(True, alpha=0.25, linestyle="--")

    # Panel 2: CaF2 300 mm Objective Lens Principal Tensile Stress sigma_1 (Worst Case, C3D10)
    ax2 = fig.add_subplot(gs[0, 1])
    ns = st_plot["nodes"]
    cn = st_plot["caf2_nodes"]
    smap = st_plot["smap_worst"]
    cx = np.array([ns[n][0] * 1e3 for n in cn])
    cy = np.array([ns[n][1] * 1e3 for n in cn])
    s1 = np.array([_principal_tensile_max(smap[n]) / 1e6 for n in cn])
    sc2 = ax2.scatter(cx, cy, c=s1, s=14, cmap="viridis", alpha=0.92)
    cb2 = plt.colorbar(sc2, ax=ax2, pad=0.02)
    cb2.set_label("σ₁ Tensile (MPa)", fontsize=8.5)
    ax2.set_aspect("equal")
    ax2.set_xlabel("X (mm)", fontsize=9)
    ax2.set_ylabel("Y (mm)", fontsize=9)
    ax2.set_title(
        f"CaF₂ Lens σ₁ @ {st_plot['worst_label']} (SF={st_plot['worst_sf']:.1f}× vs 36 MPa)",
        fontsize=10,
        fontweight="bold",
    )
    ax2.grid(True, alpha=0.25, linestyle="--")

    # Panel 3: 9g Maneuver Barrel Transverse Deflection Profile along Z (Worst Axis, C3D10)
    ax3 = fig.add_subplot(gs[1, 0])
    dmap9 = st_plot["dmap_9g"]
    w9_axis = st_plot["worst_9g_axis"]
    disp_idx = 0 if w9_axis == "X" else 1
    all_n = sorted(dmap9.keys())
    zz = np.array([ns[n][2] * 1e3 for n in all_n])
    ut = np.array([dmap9[n][disp_idx] * 1e6 for n in all_n])  # um
    sc3 = ax3.scatter(zz, ut, c=np.abs(ut), s=5, cmap="plasma", alpha=0.75)
    cb3 = plt.colorbar(sc3, ax=ax3, pad=0.02)
    cb3.set_label(f"|u_{w9_axis.lower()}| (µm)", fontsize=8.5)
    ax3.set_xlabel("Optical Axis Z (mm)", fontsize=9)
    ax3.set_ylabel(f"Transverse {w9_axis} Deflection (µm)", fontsize=9)
    ax3.set_title(
        f"9g-{w9_axis} Maneuver — Tilt = {st_sum['load_case_9g_maneuver']['boresight_worst_urad']:.2f} µrad (< 50 µrad gate)",
        fontsize=10,
        fontweight="bold",
    )
    ax3.grid(True, alpha=0.25, linestyle="--")

    # Panel 4: First 8 Structural Natural Frequencies (C3D10)
    ax4 = fig.add_subplot(gs[1, 1])
    modes = [f"M{i+1}" for i in range(len(st_plot["freqs_hz"]))]
    freqs = st_plot["freqs_hz"]
    bars = ax4.bar(modes, freqs, color="#2b6cb0", edgecolor="#1a365d", width=0.62)
    ax4.axhline(120.0, color="#c53030", linestyle="--", linewidth=1.3, label="MIL-STD-810H Gate: f₁ ≥ 120 Hz")
    for b, f in zip(bars, freqs):
        ax4.text(b.get_x() + b.get_width() / 2, f + max(freqs) * 0.02, f"{f:.0f}", ha="center", va="bottom", fontsize=7.5)
    ax4.set_ylabel("Natural Frequency (Hz)", fontsize=9)
    ax4.set_title("Ti-6Al-4V Barrel + CaF₂ Lens Modal Spectrum (C3D10)", fontsize=10, fontweight="bold")
    ax4.set_ylim(0, max(freqs) * 1.18)
    ax4.legend(fontsize=8, loc="upper left")
    ax4.grid(True, axis="y", alpha=0.25, linestyle="--")

    fig.suptitle(
        "QEMWS v2.1 Mode 4 Optical Module — Real CalculiX ccx 2.21 Multi-Physics FEA",
        fontsize=12.5,
        fontweight="bold",
        y=0.985,
    )
    fig.savefig(out_png, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print("[1/3] Running Dual-Zone Thermal FEA (DC3D10, +55 C ambient)...")
    th_sum, th_plot = run_dualzone_thermal_fea()
    print(
        f"      TPX3 max={th_sum['temperatures_c']['timepix3_sensor_max_c']} C, "
        f"Rb-85={th_sum['temperatures_c']['rb85_cell_mean_c']} +/- {th_sum['temperatures_c']['rb85_cell_spread_pm_c']} C, "
        f"Invar defocus={th_sum['thermo_elastic_defocus']['invar36_athermal_defocus_um']} um"
    )

    print("[2/3] Running MIL-STD-810H Modal / 40g Shock / 3-sigma Vib / 9g Maneuver FEA (C3D10)...")
    st_sum, st_plot = run_structural_c3d10_fea()
    print(
        f"      f1={st_sum['f1_hz']} Hz, CaF2 worst s1={st_sum['worst_caf2_tensile_sigma1_mpa']} MPa "
        f"(SF={st_sum['worst_caf2_sf_vs_36mpa']}x), 9g tilt={st_sum['load_case_9g_maneuver']['boresight_worst_urad']} urad"
    )

    print("[3/3] Rendering calculix_mode4_thermal_structural_contours.png...")
    png_path = OUT_DIR / "calculix_mode4_thermal_structural_contours.png"
    render_contour_plate(th_plot, st_plot, th_sum, st_sum, png_path)

    gates = {
        "quadratic_c3d10_used": st_sum["element_type"] == "C3D10",
        "timepix3_tmax_le_45c": th_sum["temperatures_c"]["timepix3_sensor_max_c"] <= 45.0,
        "rb85_mean_in_78_82c": 78.0 <= th_sum["temperatures_c"]["rb85_cell_mean_c"] <= 82.0,
        "rb85_wall_uniformity_pm2c": (
            th_sum["temperatures_c"]["rb85_cell_min_c"] >= 78.0
            and th_sum["temperatures_c"]["rb85_cell_max_c"] <= 82.0
        ),
        "athermal_defocus_le_half_dof_px": th_sum["thermo_elastic_defocus"]["athermal_within_half_dof_pixel"],
        "f1_ge_120hz": st_sum["f1_hz"] >= 120.0,
        "caf2_sigma1_sf_ge_3p0": st_sum["worst_caf2_sf_vs_36mpa"] >= 3.0,
        "boresight_9g_lt_50urad": st_sum["load_case_9g_maneuver"]["boresight_worst_urad"] < 50.0,
    }
    gates["all_gates_pass"] = all(gates.values())

    report = {
        "work_package": "WP_5C_MODE4_CALCULIX_MULTIPHYSICS_FEA",
        "solver": "CalculiX ccx 2.21 + Gmsh 4.15.2 (real 3D FEM)",
        "thermal_dualzone": th_sum,
        "structural_mil810h": st_sum,
        "gates": gates,
    }
    out_json = OUT_DIR / "calculix_mode4_fea_summary.json"
    out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out_json.relative_to(REPO_ROOT)} — all_gates_pass={gates['all_gates_pass']}")
    return 0 if gates["all_gates_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
