"""Stage S5: Internal Mated build123d B-Rep Sub-Assemblies for QEMWS Platforms.

Populates the interiors of the existing outer shells in cad_models/qemws_brep_cad.py:
1. Diamond-Hull Pod Internal Core (cold plate, 3U VPX backplane, WR-90 manifold,
   532 nm optical bench, SmCo/Helmholtz + mu-metal shield, blind-mate SMP/optical).
2. Naval Destroyer Mast Internal Bay (equipment rack, 4x cold plates, WR-90 risers,
   440V->48V PSU shelf, chilled-water headers).
3. Submarine Periscope Mast Internal Pressure Assembly (60-bar Ti-6Al-4V hull,
   CVD Diamond/Sapphire 60-bar window, WR-90 cavity, hull-penetrator fiber gland).
4. Mobile 8x8 TEL C4ISR Shelter Internals (MIL-STD-810H shock racks, APU/24V PSU,
   WR-90 rotary feed trunk, operator console).

Verifies 100% watertight OpenCASCADE B-Rep solids with <0.1% tessellation volume delta.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List, Tuple

import build123d as bd
import numpy as np
import trimesh

from cad_models import qemws_brep_cad as brep


STAGE_DIR = Path(__file__).resolve().parent


def _place(shape: bd.Shape, pos: Tuple[float, float, float] = (0, 0, 0), rot: Tuple[float, float, float] = (0, 0, 0)) -> bd.Shape:
    return bd.Pos(*pos) * bd.Rot(*rot) * shape


def _box(dx: float, dy: float, dz: float) -> bd.Shape:
    return bd.Box(dx, dy, dz)


def _cyl_x(radius: float, length: float) -> bd.Shape:
    return bd.Rot(0, 90, 0) * bd.Cylinder(radius, length)


def build_pod_internal_subassembly(p: brep.PodParams = brep.PodParams()) -> List[brep.PartSpec]:
    """Build mated internal sub-assemblies strictly inside Pod ID = 174.0 mm."""
    parts: List[brep.PartSpec] = []

    # 1. Liquid-Cooled Al-6061 Cold Plate + Serpentine Manifold Channels (X=115..325, Z=-92..-76)
    cp_base = _place(_box(210.0, 176.0, 16.0), pos=(215.0, 0.0, -84.0))
    inlet_pipe = _place(_cyl_x(8.0, 120.0), pos=(155.0, -64.0, -68.0))
    outlet_pipe = _place(_cyl_x(8.0, 120.0), pos=(155.0, 64.0, -68.0))
    parts.append(brep.PartSpec("Pod_Liquid_ColdPlate", bd.Compound(children=[cp_base, inlet_pipe, outlet_pipe]), "al_frame", mesh_tol=0.35))

    # 2. 3U OpenVPX Backplane + 4x AMC/VPX Processing Blades + Blind-Mate VITA 67 SMP/Optical
    backplane = _place(_box(12.0, 170.0, 125.0), pos=(128.0, 0.0, -10.0))
    blades = [
        _place(_box(155.0, 10.0, 118.0), pos=(212.0, -54.0 + k * 36.0, -10.0))
        for k in range(4)
    ]
    smp_blind = [
        _place(_cyl_x(5.5, 22.0), pos=(116.0, -48.0 + k * 32.0, 32.0))
        for k in range(4)
    ]
    parts.append(brep.PartSpec("Pod_OpenVPX_Backplane_Cage", bd.Compound(children=[backplane] + blades), "ptfe", mesh_tol=0.35))
    parts.append(brep.PartSpec("Pod_BlindMate_VITA67_SMP", bd.Compound(children=smp_blind), "gold", mesh_tol=0.25))

    # 3. WR-90 Copper Waveguide Manifold (26.86 x 14.16 mm outer) routing cavity -> array
    wg_main = _place(_box(210.0, 26.86, 14.16), pos=(895.0, 28.0, -34.0))
    wg_elbow = _place(_box(72.0, 26.86, 14.16), pos=(985.0, 0.0, -12.0), rot=(0, -24, 0))
    wg_flange = _place(_box(12.0, 42.0, 30.0), pos=(955.0, 28.0, -34.0))
    parts.append(brep.PartSpec("Pod_WR90_Waveguide_Manifold", bd.Compound(children=[wg_main, wg_elbow, wg_flange]), "copper", mesh_tol=0.30))

    # 4. 532 nm Precision Optical Bench + Kinematic Mirror Mounts
    bench = _place(_box(230.0, 180.0, 12.0), pos=(790.0, 0.0, -90.0))
    mirrors = [
        _place(bd.Cylinder(16.0, 28.0), pos=(725.0, -42.0, -68.0)),
        _place(bd.Cylinder(16.0, 28.0), pos=(835.0, -42.0, -68.0)),
    ]
    parts.append(brep.PartSpec("Pod_Optical_Bench_Base", bench, "al_frame", mesh_tol=0.35))
    parts.append(brep.PartSpec("Pod_Optical_Kinematic_Mounts", bd.Compound(children=mirrors), "titanium", mesh_tol=0.25))

    # 5. SmCo Halbach Magnet Ring + Copper Helmholtz Trim Coils + Mu-Metal Magnetic Shield (0.2544 T)
    with bd.BuildPart() as bp_ring:
        with bd.BuildSketch(bd.Plane.YZ.offset(775.0)):
            bd.Circle(58.0)
            bd.Circle(40.0, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=60.0)
    smco_ring = bp_ring.part
    helmholtz_a = _place(bd.Rot(0, 90, 0) * bd.Cylinder(64.0, 12.0), pos=(768.0, 28.0, -42.0))
    helmholtz_b = _place(bd.Rot(0, 90, 0) * bd.Cylinder(64.0, 12.0), pos=(840.0, 28.0, -42.0))
    parts.append(brep.PartSpec("Pod_SmCo_Bias_Ring_0p254T", _place(smco_ring, pos=(0.0, 28.0, -42.0)), "brass", mesh_tol=0.30))
    parts.append(brep.PartSpec("Pod_Helmholtz_Trim_Coils", bd.Compound(children=[helmholtz_a, helmholtz_b]), "copper", mesh_tol=0.30))

    # 6. Twin Internal Mounting Rails (strictly inside R <= 165 mm)
    rails = [
        _place(_box(980.0, 18.0, 16.0), pos=(600.0, sy * 92.0, -104.0))
        for sy in (-1.0, 1.0)
    ]
    parts.append(brep.PartSpec("Pod_Internal_Mounting_Rails", bd.Compound(children=rails), "titanium", mesh_tol=0.35))
    return parts


def build_naval_mast_internal_subassembly(p: brep.NavalMastParams = brep.NavalMastParams()) -> List[brep.PartSpec]:
    """Build internal equipment rack, 4x liquid cold plates, WR-90 risers & PSU shelf inside Naval Mast."""
    parts: List[brep.PartSpec] = []
    # 4 vertical corner posts of internal 19-inch equipment bay (R_corner = 480 mm < 820 mm top radius)
    posts = [
        _place(_box(60.0, 60.0, 2600.0), pos=(sx * 320.0, sy * 320.0, 1500.0))
        for sx in (-1.0, 1.0)
        for sy in (-1.0, 1.0)
    ]
    shelves = [
        _place(_box(700.0, 700.0, 28.0), pos=(0.0, 0.0, z))
        for z in (650.0, 1350.0, 2050.0, 2750.0)
    ]
    parts.append(brep.PartSpec("Naval_Internal_Equipment_Rack", bd.Compound(children=posts + shelves), "al_frame", mesh_tol=4.0))

    # 4x Array Cold Plates behind the 4 conformal Diamond-Hull faces (Z=1995)
    cold_plates = [
        _place(bd.Rot(0, 0, az) * _place(_box(42.0, 560.0, 860.0), pos=(680.0, 0.0, 0.0)), pos=(0.0, 0.0, 1995.0))
        for az in (0.0, 90.0, 180.0, 270.0)
    ]
    parts.append(brep.PartSpec("Naval_4Face_Liquid_ColdPlates", bd.Compound(children=cold_plates), "copper", mesh_tol=3.5))

    # 440VAC->48VDC Marine Power Shelf + RFSoC QTNSD Processing Unit
    psu_box = _place(_box(560.0, 520.0, 260.0), pos=(0.0, 0.0, 800.0))
    rfsoc_box = _place(_box(540.0, 500.0, 280.0), pos=(0.0, 0.0, 1510.0))
    parts.append(brep.PartSpec("Naval_440V_PSU_And_RFSoC_Shelf", bd.Compound(children=[psu_box, rfsoc_box]), "qtnsd_chassis", mesh_tol=3.5))
    return parts


def build_submarine_mast_internal_subassembly() -> List[brep.PartSpec]:
    """Build 60-bar Ti-6Al-4V periscope pressure housing, Diamond/Sapphire window & internal core."""
    parts: List[brep.PartSpec] = []

    # Outer Ti-6Al-4V pressure cylinder (OD=360 mm, ID=304 mm -> 28 mm wall rated to 60 bar)
    with bd.BuildPart() as bp_hull:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Circle(180.0)
            bd.Circle(152.0, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=1450.0)
    parts.append(brep.PartSpec("SubMast_Ti6Al4V_Pressure_Hull", bp_hull.part, "titanium", mesh_tol=1.5))

    # Top & Bottom hemispherical/flat pressure end-caps
    bot_cap = _place(bd.Cylinder(180.0, 40.0), pos=(0.0, 0.0, -20.0))
    top_cap = _place(bd.Cylinder(180.0, 42.0), pos=(0.0, 0.0, 1471.0))
    parts.append(brep.PartSpec("SubMast_Pressure_EndCaps", bd.Compound(children=[bot_cap, top_cap]), "titanium", mesh_tol=1.5))

    # 60-bar Hydrostatic CVD Diamond / Sapphire Radome Pressure Window (OD=220 mm, t=22 mm)
    win = _place(bd.Rot(0, 90, 0) * bd.Cylinder(110.0, 22.0), pos=(168.0, 0.0, 980.0))
    bezel = _place(bd.Rot(0, 90, 0) * bd.Cylinder(126.0, 18.0), pos=(162.0, 0.0, 980.0))
    parts.append(brep.PartSpec("SubMast_60bar_Diamond_Window", win, "diamond_nv", mesh_tol=1.0))
    parts.append(brep.PartSpec("SubMast_Window_Retaining_Bezel", bezel, "brass", mesh_tol=1.0))

    # Internal RFSoC/Optical Core + WR-90 Cavity + Hull-Penetrator Fiber Gland
    core = _place(_box(190.0, 190.0, 520.0), pos=(0.0, 0.0, 460.0))
    cavity = _place(_box(120.0, 120.0, 180.0), pos=(40.0, 0.0, 980.0))
    penetrator = _place(bd.Cylinder(24.0, 140.0), pos=(0.0, 0.0, -90.0))
    parts.append(brep.PartSpec("SubMast_Internal_RFSoC_Optical_Core", core, "qtnsd_chassis", mesh_tol=1.2))
    parts.append(brep.PartSpec("SubMast_WR90_NV_Cavity", cavity, "copper", mesh_tol=1.0))
    parts.append(brep.PartSpec("SubMast_Fiber_Hull_Penetrator", penetrator, "photonic_bus", mesh_tol=0.8))
    return parts


def build_tel_shelter_internal_subassembly(p: brep.TELParams = brep.TELParams()) -> List[brep.PartSpec]:
    """Build internal MIL-STD-810H equipment racks, APU power unit & waveguide trunk inside TEL shelter."""
    parts: List[brep.PartSpec] = []
    z_floor = p.rail_z_bottom + p.rail_height + 55.0 + 45.0

    # Twin 19-inch shock-isolated C4ISR racks (inside X=4250..9350, Y=-1200..1200)
    rack_a = _place(_box(800.0, 680.0, 1520.0), pos=(5800.0, -680.0, z_floor + 760.0))
    rack_b = _place(_box(800.0, 680.0, 1520.0), pos=(7100.0, -680.0, z_floor + 760.0))
    console = _place(_box(1400.0, 620.0, 960.0), pos=(6450.0, 680.0, z_floor + 480.0))
    wg_trunk = _place(_box(2100.0, 120.0, 90.0), pos=(4850.0, 0.0, z_floor + 1480.0))
    parts.append(brep.PartSpec("TEL_ShockIsolated_RFSoC_Rack", rack_a, "qtnsd_chassis", mesh_tol=4.0))
    parts.append(brep.PartSpec("TEL_24V_Power_Conditioning_Rack", rack_b, "al_frame", mesh_tol=4.0))
    parts.append(brep.PartSpec("TEL_C4ISR_Operator_Console", console, "steel_dark", mesh_tol=4.0))
    parts.append(brep.PartSpec("TEL_Internal_WR90_Feed_Trunk", wg_trunk, "copper", mesh_tol=3.5))
    return parts


def verify_all_internal_breps() -> Dict[str, object]:
    """Validate every internal B-Rep part is valid, watertight, and has <0.1% tessellation delta."""
    builders = {
        "pod_internals": build_pod_internal_subassembly,
        "naval_mast_internals": build_naval_mast_internal_subassembly,
        "submarine_mast_internals": build_submarine_mast_internal_subassembly,
        "tel_shelter_internals": build_tel_shelter_internal_subassembly,
    }
    summary: Dict[str, object] = {}

    for asm_name, fn in builders.items():
        parts = fn()
        asm_records = []
        for ps in parts:
            brep_vol = float(ps.shape.volume)
            assert brep_vol > 0.0, f"{asm_name}:{ps.name} non-positive B-Rep volume"
            mesh = brep._tessellate_part(ps)
            assert mesh.is_watertight, f"{asm_name}:{ps.name} mesh is not watertight!"
            mesh_vol = float(abs(mesh.volume))
            rel_delta_pct = abs(mesh_vol - brep_vol) / brep_vol * 100.0
            assert rel_delta_pct < 0.1, f"{asm_name}:{ps.name} mesh delta {rel_delta_pct:.4f}% >= 0.1%"

            # Verify Pod internals strictly clear the inner fuselage wall (R <= 174.0 mm)
            if asm_name == "pod_internals":
                verts = mesh.vertices
                max_r = float(np.sqrt(verts[:, 1] ** 2 + verts[:, 2] ** 2).max())
                assert max_r <= 173.5, f"Pod internal {ps.name} pierces inner wall R={max_r:.2f} mm"

            asm_records.append({
                "part": ps.name,
                "brep_vol_mm3": round(brep_vol, 3),
                "mesh_vol_mm3": round(mesh_vol, 3),
                "delta_pct": round(rel_delta_pct, 5),
                "watertight": True,
            })
        summary[asm_name] = {
            "part_count": len(asm_records),
            "all_watertight": True,
            "parts": asm_records,
        }
    return summary
