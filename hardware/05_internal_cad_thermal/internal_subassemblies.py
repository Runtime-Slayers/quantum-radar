"""Stage S5: Internal Mated build123d B-Rep Sub-Assemblies for QEMWS Platforms.

Populates the interiors of the existing outer shells in cad_models/qemws_brep_cad.py:
1. Diamond-Hull Pod Internal Core (mated liquid cold plate, 3U OpenVPX backplane + blades,
   blind-mate VITA 67 SMP/optical, Vicor power module, auxiliary WR-90 manifold,
   SmCo 0.2544 T bias yoke + Helmholtz coils + mu-metal magnetic shield, auxiliary rails)
   with ZERO Boolean interference against build_diamond_hull_pod().
2. Naval Destroyer Mast Internal Bay (equipment rack, 4x cold plates, seated 440V PSU & RFSoC).
3. Submarine Periscope Mast Internal Pressure Assembly (bored 60-bar Ti-6Al-4V hull,
   seated CVD Diamond/Sapphire 60-bar window + retaining bezel, WR-90 cavity, bored end-cap + fiber penetrator).
4. Mobile 8x8 TEL C4ISR Shelter Internals (MIL-STD-810H shock racks, APU/24V PSU,
   WR-90 feed trunk strictly inside shelter envelope, operator console).

Verifies 100% watertight OpenCASCADE B-Rep solids (<0.1% mesh delta) AND zero B-Rep collisions.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import build123d as bd
import numpy as np

from cad_models import qemws_brep_cad as brep


STAGE_DIR = Path(__file__).resolve().parent


def _place(
    shape: bd.Shape,
    pos: Tuple[float, float, float] = (0, 0, 0),
    rot: Tuple[float, float, float] = (0, 0, 0),
) -> bd.Shape:
    return bd.Pos(*pos) * bd.Rot(*rot) * shape


def _box(dx: float, dy: float, dz: float) -> bd.Shape:
    return bd.Box(dx, dy, dz)


def _cyl_x(radius: float, length: float) -> bd.Shape:
    return bd.Rot(0, 90, 0) * bd.Cylinder(radius, length)


def _bbox_overlap(a: bd.Shape, b: bd.Shape, tol: float = 0.05) -> bool:
    ba, bb = a.bounding_box(), b.bounding_box()
    return (
        ba.min.X < bb.max.X - tol
        and ba.max.X > bb.min.X + tol
        and ba.min.Y < bb.max.Y - tol
        and ba.max.Y > bb.min.Y + tol
        and ba.min.Z < bb.max.Z - tol
        and ba.max.Z > bb.min.Z + tol
    )


def _intersection_volume(a: bd.Shape, b: bd.Shape) -> float:
    if not _bbox_overlap(a, b):
        return 0.0
    inter = a.intersect(b)
    if not inter:
        return 0.0
    return float(sum(float(s.volume) for s in inter))


def build_pod_internal_subassembly(p: Optional[brep.PodParams] = None) -> List[brep.PartSpec]:
    """Build mated internal sub-assemblies strictly inside Pod ID = 174.0 mm with zero collisions."""
    if p is None:
        p = brep.PodParams()
    parts: List[brep.PartSpec] = []

    # 1. Liquid-Cooled Copper Cold Plate mated flush beneath QTNSD_RFSoC_Tray (Z=-109), clearing Ring_110 (X_max=119)
    cp_base = _place(_box(186.0, 160.0, 14.0), pos=(214.0, 0.0, -116.5))
    inlet_pipe = _place(_cyl_x(7.0, 48.0), pos=(96.0, -48.0, -116.5))
    outlet_pipe = _place(_cyl_x(7.0, 48.0), pos=(96.0, 48.0, -116.5))
    parts.append(brep.PartSpec("Pod_Liquid_ColdPlate", bd.Compound(children=[cp_base, inlet_pipe, outlet_pipe]), "copper", mesh_tol=0.35))

    # 2. 3U OpenVPX Backplane + 4x AMC/VPX Processing Blades + Blind-Mate VITA 67 SMP/Optical
    # Mounted in upper aft bay Z=+57..+119 above QTNSD_RFSoC_ZU49DR_Chassis fins (Z_max=+53)
    backplane = _place(_box(10.0, 144.0, 62.0), pos=(128.0, 0.0, 88.0))
    blades = [
        _place(_box(144.0, 10.0, 58.0), pos=(206.0, -45.0 + k * 30.0, 88.0))
        for k in range(4)
    ]
    smp_blind = [
        _place(_cyl_x(5.0, 16.0), pos=(114.5, -45.0 + k * 30.0, 88.0))
        for k in range(4)
    ]
    parts.append(brep.PartSpec("Pod_OpenVPX_Backplane_Cage", bd.Compound(children=[backplane] + blades), "ptfe", mesh_tol=0.35))
    parts.append(brep.PartSpec("Pod_BlindMate_VITA67_SMP", bd.Compound(children=smp_blind), "gold", mesh_tol=0.25))

    # 3. Vicor 700 W DC-DC Power Conditioning Brick Assembly in free bay X=586..626
    vicor_mod = _place(_box(40.0, 148.0, 120.0), pos=(606.0, 0.0, 0.0))
    parts.append(brep.PartSpec("Pod_Vicor_Power_Module", vicor_mod, "qtnsd_chassis", mesh_tol=0.35))

    # 4. Auxiliary WR-90 Copper Waveguide Manifold in port upper bay (Y=-46, Z=+20, X=656..940)
    wg_main = _place(_box(260.0, 26.86, 14.16), pos=(788.0, -46.0, 20.0))
    wg_elbow = _place(_box(42.0, 26.86, 14.16), pos=(930.0, -46.0, 14.0), rot=(0, -18, 0))
    wg_flange = _place(_box(10.0, 40.0, 28.0), pos=(904.0, -46.0, 20.0))
    parts.append(brep.PartSpec("Pod_WR90_Waveguide_Manifold", bd.Compound(children=[wg_main, wg_elbow, wg_flange]), "copper", mesh_tol=0.30))

    # 5. Optical Sub-Bench Reinforcement & Kinematic Mirror Mounts in free aft-cavity bay (X=664..756, Y=-10..+82, Z=+16..+52)
    bench = _place(_box(92.0, 92.0, 10.0), pos=(710.0, 36.0, 21.0))
    mirrors = [
        _place(bd.Cylinder(14.0, 24.0), pos=(686.0, 12.0, 39.0)),
        _place(bd.Cylinder(14.0, 24.0), pos=(734.0, 56.0, 39.0)),
    ]
    parts.append(brep.PartSpec("Pod_Optical_Bench_Base", bench, "al_frame", mesh_tol=0.35))
    parts.append(brep.PartSpec("Pod_Optical_Kinematic_Mounts", bd.Compound(children=mirrors), "titanium", mesh_tol=0.25))

    # 6. SmCo 0.2544 T Halbach Pole Yoke + Copper Helmholtz Trim Coils + Mu-Metal Bias Shield
    # Brackets Diamond_NV_Crystal_Wafer (X=815..861, Y=5..51, Z=-13..+3) in upper bay Z=-5..+68
    pole_a = _place(_box(18.0, 46.0, 44.0), pos=(801.0, 28.0, 17.0))
    pole_b = _place(_box(18.0, 46.0, 44.0), pos=(875.0, 28.0, 17.0))
    yoke_top = _place(_box(92.0, 46.0, 14.0), pos=(838.0, 28.0, 46.5))
    helmholtz_a = _place(_box(10.0, 46.0, 44.0), pos=(785.0, 28.0, 17.0))
    helmholtz_b = _place(_box(10.0, 46.0, 44.0), pos=(891.0, 28.0, 17.0))

    # Outer Mu-Metal Flux Containment Shroud surrounding SmCo + Helmholtz poles without intersecting wafer/cavity
    mu_top = _place(_box(134.0, 74.0, 8.0), pos=(838.0, 28.0, 60.0))
    mu_side_p = _place(_box(134.0, 8.0, 60.0), pos=(838.0, -5.0, 26.0))
    mu_side_s = _place(_box(134.0, 8.0, 60.0), pos=(838.0, 61.0, 26.0))
    mu_end_a = _place(_box(8.0, 58.0, 60.0), pos=(774.0, 28.0, 26.0))
    mu_end_b = _place(_box(8.0, 58.0, 60.0), pos=(902.0, 28.0, 26.0))

    parts.append(brep.PartSpec("Pod_SmCo_Bias_Ring_0p254T", bd.Compound(children=[pole_a, pole_b, yoke_top]), "brass", mesh_tol=0.30))
    parts.append(brep.PartSpec("Pod_Helmholtz_Trim_Coils", bd.Compound(children=[helmholtz_a, helmholtz_b]), "copper", mesh_tol=0.30))
    parts.append(brep.PartSpec("Pod_MuMetal_Bias_Shield", bd.Compound(children=[mu_top, mu_side_p, mu_side_s, mu_end_a, mu_end_b]), "mu_metal", mesh_tol=0.30))

    # 7. Twin Auxiliary Lower Cold-Plate Support Rails (X=122..304, Y=+-74, Z=-130)
    rails = [
        _place(_box(182.0, 14.0, 12.0), pos=(213.0, sy * 72.0, -130.0))
        for sy in (-1.0, 1.0)
    ]
    parts.append(brep.PartSpec("Pod_Internal_Mounting_Rails", bd.Compound(children=rails), "titanium", mesh_tol=0.35))
    return parts


def build_naval_mast_internal_subassembly(p: Optional[brep.NavalMastParams] = None) -> List[brep.PartSpec]:
    """Build internal equipment rack, 4x liquid cold plates, WR-90 risers & seated PSU/RFSoC inside Naval Mast."""
    if p is None:
        p = brep.NavalMastParams()
    parts: List[brep.PartSpec] = []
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

    # 440VAC->48VDC Marine Power Shelf seated flush on Z=664 & RFSoC QTNSD Unit seated flush on Z=1364
    psu_box = _place(_box(560.0, 520.0, 260.0), pos=(0.0, 0.0, 794.5))
    rfsoc_box = _place(_box(540.0, 500.0, 280.0), pos=(0.0, 0.0, 1504.5))
    parts.append(brep.PartSpec("Naval_440V_PSU_And_RFSoC_Shelf", bd.Compound(children=[psu_box, rfsoc_box]), "qtnsd_chassis", mesh_tol=3.5))
    return parts


def build_submarine_mast_internal_subassembly() -> List[brep.PartSpec]:
    """Build 60-bar Ti-6Al-4V periscope pressure housing with bored window seat & fiber penetrator."""
    parts: List[brep.PartSpec] = []

    # Outer Ti-6Al-4V pressure cylinder (OD=360 mm, ID=304 mm -> 28 mm wall rated to 60 bar)
    with bd.BuildPart() as bp_hull:
        with bd.BuildSketch(bd.Plane.XY):
            bd.Circle(180.0)
            bd.Circle(152.0, mode=bd.Mode.SUBTRACT)
        bd.extrude(amount=1450.0)
    hull_raw = bp_hull.part

    # Boolean-cut circular aperture bore (R=110.5 mm) & counterbore (R=126.5 mm) at (X>0, Y=0, Z=980)
    win_bore = _place(_cyl_x(110.5, 60.0), pos=(160.0, 0.0, 980.0))
    bezel_cbore = _place(_cyl_x(126.5, 24.0), pos=(182.0, 0.0, 980.0))
    hull_bored = hull_raw.cut(win_bore).cut(bezel_cbore)
    parts.append(brep.PartSpec("SubMast_Ti6Al4V_Pressure_Hull", hull_bored, "titanium", mesh_tol=1.5))

    # Top & Bottom pressure end-caps (bottom cap bored for fiber hull penetrator)
    bot_cap_raw = _place(bd.Cylinder(180.0, 40.0), pos=(0.0, 0.0, -20.0))
    pen_bore = _place(bd.Cylinder(24.5, 60.0), pos=(0.0, 0.0, -20.0))
    bot_cap = bot_cap_raw.cut(pen_bore)
    top_cap = _place(bd.Cylinder(180.0, 42.0), pos=(0.0, 0.0, 1471.0))
    parts.append(brep.PartSpec("SubMast_Pressure_EndCaps", bd.Compound(children=[bot_cap, top_cap]), "titanium", mesh_tol=1.5))

    # 60-bar Hydrostatic CVD Diamond / Sapphire Radome Pressure Window (OD=220 mm, t=22 mm) seated X=148..170
    win = _place(_cyl_x(110.0, 22.0), pos=(159.0, 0.0, 980.0))
    with bd.BuildPart() as bp_bez:
        with bd.BuildSketch(bd.Plane.YZ):
            bd.Circle(126.0)
            bd.Circle(95.0, mode=bd.Mode.SUBTRACT)  # 190 mm clear aperture matching icd_sea.json
        bd.extrude(amount=16.0)
    bezel = _place(bp_bez.part, pos=(170.5, 0.0, 980.0))
    parts.append(brep.PartSpec("SubMast_60bar_Diamond_Window", win, "diamond_nv", mesh_tol=1.0))
    parts.append(brep.PartSpec("SubMast_Window_Retaining_Bezel", bezel, "brass", mesh_tol=1.0))

    # Internal RFSoC/Optical Core + WR-90 Cavity (flush behind window) + Hull-Penetrator Fiber Gland
    core = _place(_box(190.0, 190.0, 520.0), pos=(0.0, 0.0, 460.0))
    cavity = _place(_box(120.0, 120.0, 180.0), pos=(86.0, 0.0, 980.0))
    penetrator = _place(bd.Cylinder(24.0, 140.0), pos=(0.0, 0.0, -70.0))
    parts.append(brep.PartSpec("SubMast_Internal_RFSoC_Optical_Core", core, "qtnsd_chassis", mesh_tol=1.2))
    parts.append(brep.PartSpec("SubMast_WR90_NV_Cavity", cavity, "copper", mesh_tol=1.0))
    parts.append(brep.PartSpec("SubMast_Fiber_Hull_Penetrator", penetrator, "photonic_bus", mesh_tol=0.8))
    return parts


def build_tel_shelter_internal_subassembly(p: Optional[brep.TELParams] = None) -> List[brep.PartSpec]:
    """Build internal MIL-STD-810H equipment racks, APU power unit & waveguide trunk strictly inside TEL shelter."""
    if p is None:
        p = brep.TELParams()
    parts: List[brep.PartSpec] = []
    z_floor = p.rail_z_bottom + p.rail_height + 55.0 + 45.0

    # Twin 19-inch shock-isolated C4ISR racks + operator console + WR-90 trunk strictly inside X=4250..9350
    rack_a = _place(_box(800.0, 680.0, 1520.0), pos=(5800.0, -680.0, z_floor + 760.0))
    rack_b = _place(_box(800.0, 680.0, 1520.0), pos=(7100.0, -680.0, z_floor + 760.0))
    console = _place(_box(1400.0, 620.0, 960.0), pos=(6450.0, 680.0, z_floor + 480.0))
    wg_trunk = _place(_box(1560.0, 120.0, 90.0), pos=(5050.0, 0.0, z_floor + 1480.0))
    parts.append(brep.PartSpec("TEL_ShockIsolated_RFSoC_Rack", rack_a, "qtnsd_chassis", mesh_tol=4.0))
    parts.append(brep.PartSpec("TEL_24V_Power_Conditioning_Rack", rack_b, "al_frame", mesh_tol=4.0))
    parts.append(brep.PartSpec("TEL_C4ISR_Operator_Console", console, "steel_dark", mesh_tol=4.0))
    parts.append(brep.PartSpec("TEL_Internal_WR90_Feed_Trunk", wg_trunk, "copper", mesh_tol=3.5))
    return parts


def verify_all_internal_breps() -> Dict[str, object]:
    """Validate watertight B-Rep solids (<0.1% mesh delta), wall clearance, and zero B-Rep collisions."""
    builders = {
        "pod_internals": build_pod_internal_subassembly,
        "naval_mast_internals": build_naval_mast_internal_subassembly,
        "submarine_mast_internals": build_submarine_mast_internal_subassembly,
        "tel_shelter_internals": build_tel_shelter_internal_subassembly,
    }
    pod_outer_parts = brep.build_diamond_hull_pod()
    tel_p = brep.TELParams()
    summary: Dict[str, object] = {}

    for asm_name, fn in builders.items():
        parts = fn()
        asm_records = []

        # Self-collision check among internal parts
        for i, pa in enumerate(parts):
            for pb in parts[i + 1:]:
                vol_ov = _intersection_volume(pa.shape, pb.shape)
                assert vol_ov <= 1.0, f"{asm_name} self-collision {pa.name} <-> {pb.name}: {vol_ov:.2f} mm^3"

        for ps in parts:
            brep_vol = float(ps.shape.volume)
            assert brep_vol > 0.0, f"{asm_name}:{ps.name} non-positive B-Rep volume"
            mesh = brep._tessellate_part(ps)
            assert mesh.is_watertight, f"{asm_name}:{ps.name} mesh is not watertight!"
            mesh_vol = float(abs(mesh.volume))
            rel_delta_pct = abs(mesh_vol - brep_vol) / brep_vol * 100.0
            assert rel_delta_pct < 0.1, f"{asm_name}:{ps.name} mesh delta {rel_delta_pct:.4f}% >= 0.1%"

            if asm_name == "pod_internals":
                verts = mesh.vertices
                max_r = float(np.sqrt(verts[:, 1] ** 2 + verts[:, 2] ** 2).max())
                assert max_r <= 173.5, f"Pod internal {ps.name} pierces inner wall R={max_r:.2f} mm"
                for po in pod_outer_parts:
                    vol_ov = _intersection_volume(ps.shape, po.shape)
                    assert vol_ov <= 1.0, f"Pod collision {ps.name} <-> {po.name}: {vol_ov:.2f} mm^3"
            elif asm_name == "tel_shelter_internals":
                bb = ps.shape.bounding_box()
                assert bb.min.X >= tel_p.shelter_start_x + 10.0, f"TEL {ps.name} breaches rear wall X={bb.min.X:.1f}"
                assert bb.max.X <= tel_p.shelter_end_x - 10.0, f"TEL {ps.name} breaches front wall X={bb.max.X:.1f}"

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
            "zero_collisions": True,
            "parts": asm_records,
        }
    return summary
