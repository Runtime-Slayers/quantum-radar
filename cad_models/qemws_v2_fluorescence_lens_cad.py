"""QEMWS v2 Mode 4 — Parametric Solid B-Rep Optical Fluorescence-Lens CAD Module.

Builds a watertight, zero-collision OpenCASCADE B-Rep assembly via build123d 0.14.0
containing all four core Mode 4 optical/atomic subsystems (zero electronic RF receiver):
  1. 300 mm F/2.5 CaF2 / PTFE dual-band objective lens + Ti-6Al-4V baffle barrel
  2. Co-axial 355 nm UV-LIF laser collimator + 45-deg dichroic beam-splitter cube
  3. Heated Rb-85 Rydberg atomic vapor cell (non-metallic PTFE oven + 780/480 nm pump ports)
  4. Narrowband fluorescence filter + Timepix3 single-photon camera + skived Cu TEC cold plate
  5. Machined Al-7075 optical bench baseplate & structural saddle cradles

Reuses studio PBR rendering & STEP/GLB/STL exporters from `cad_models/qemws_brep_cad.py`.
Runs exact OpenCASCADE `BRepAlgoAPI_Common` + `BRepCheck_Analyzer` audit directly on the
re-imported `.step` file, enforcing 0 open shells, 0 invalid solids, 0 collisions (> 0.001 mm^3).
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import build123d as bd
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from cad_models import qemws_brep_cad as base_cad
from cad_models.qemws_brep_cad import PartSpec

CAD_OUT_DIR = REPO_ROOT / "cad_output"
AUDIT_OUT_JSON = REPO_ROOT / "hardware" / "pdr_evidence" / "v2_fluorescence_lens" / "v2_cad_collision_audit.json"
ASSEMBLY_NAME = "QEMWS_V2_Fluorescence_Lens_Module"

# ---------------------------------------------------------------------------
# Parametric Dimensions (units: mm; optical axis = +X, up = +Z)
# ---------------------------------------------------------------------------
APERTURE_DIA_MM = 300.0
BARREL_IR_MM = 152.0
BARREL_OR_MM = 166.0
BARREL_X0 = 17.0
BARREL_X1 = 460.0

BS_CENTER_X = 582.0
BS_HALF = 100.0  # 200 x 200 x 200 mm beam-splitter cube

CELL_CENTER_Y = -160.0
CELL_LEN_X = 92.0
CELL_WID_Y = 54.0
CELL_HGT_Z = 54.0

BENCH_Z_TOP = -192.0
BENCH_THICK = 20.0


def _cyl_x(radius: float, length: float, x0: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    """Create a solid cylinder aligned along +X starting at x0."""
    return (
        bd.Pos(x0 + length / 2.0, y, z)
        * bd.Rot(0, 90, 0)
        * bd.Cylinder(radius=radius, height=length)
    )


def _tube_x(r_in: float, r_out: float, length: float, x0: float, y: float = 0.0, z: float = 0.0) -> bd.Solid:
    """Create a hollow cylindrical tube aligned along +X starting at x0."""
    return _cyl_x(r_out, length, x0, y, z) - _cyl_x(r_in, length + 2.0, x0 - 1.0, y, z)


def _cyl_z(radius: float, height: float, z0: float, x: float = 0.0, y: float = 0.0) -> bd.Solid:
    """Create a solid cylinder aligned along +Z starting at z0."""
    return bd.Pos(x, y, z0 + height / 2.0) * bd.Cylinder(radius=radius, height=height)


def _cyl_y(radius: float, length: float, y0: float, x: float = 0.0, z: float = 0.0) -> bd.Solid:
    """Create a solid cylinder aligned along +Y starting at y0."""
    return (
        bd.Pos(x, y0 + length / 2.0, z)
        * bd.Rot(-90, 0, 0)
        * bd.Cylinder(radius=radius, height=length)
    )


def _biconvex_lens_x(radius: float, edge_t: float, sag: float, x_center: float) -> bd.Solid:
    """Revolve a smooth biconvex optical lens profile centered at x_center along +X."""
    n = 18
    pts_front: List[Tuple[float, float]] = []
    pts_back: List[Tuple[float, float]] = []
    for i in range(n + 1):
        r = radius * (i / n)
        dx = sag * (1.0 - (r / radius) ** 2)
        pts_front.append((x_center - edge_t / 2.0 - dx, r))
    for i in range(n, -1, -1):
        r = radius * (i / n)
        dx = sag * (1.0 - (r / radius) ** 2)
        pts_back.append((x_center + edge_t / 2.0 + dx, r))
    # Build polyline in XZ plane (r mapped to Z), revolve around X-axis
    pts_2d = pts_front + pts_back
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(pts_2d, close=True)
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part.solids()[0]


def _meniscus_lens_x(radius: float, thick: float, sag_front: float, sag_back: float, x_front_apex: float) -> bd.Solid:
    """Revolve a smooth curved meniscus PTFE RF-dielectric lens element along +X."""
    n = 18
    pts: List[Tuple[float, float]] = []
    for i in range(n + 1):
        r = radius * (i / n)
        x = x_front_apex + sag_front * (r / radius) ** 2
        pts.append((x, r))
    for i in range(n, -1, -1):
        r = radius * (i / n)
        x = x_front_apex + thick + sag_back * (r / radius) ** 2
        pts.append((x, r))
    with bd.BuildPart() as bp:
        with bd.BuildSketch(bd.Plane.XZ):
            with bd.BuildLine():
                bd.Polyline(pts, close=True)
            bd.make_face()
        bd.revolve(axis=bd.Axis.X)
    return bp.part.solids()[0]


def build_v2_fluorescence_lens_parts() -> List[PartSpec]:
    """Construct complete parametric Mode 4 optical/atomic lens assembly."""
    parts: List[PartSpec] = []

    # ------------------------------------------------------------------
    # 1. 300 mm F/2.5 CaF2 / PTFE Objective Lens + Ti-6Al-4V Baffle Barrel
    # ------------------------------------------------------------------
    front_flange = _tube_x(152.0, 186.0, 15.0, 0.0)
    parts.append(PartSpec("Ti_Front_Aperture_Flange", front_flange, "titanium", 0.55))

    # 12x M8 titanium retaining bolts seated flush in front of flange (zero overlap!)
    bolt_solids = []
    for i in range(12):
        ang = math.radians(i * 30.0)
        by = 172.0 * math.cos(ang)
        bz = 172.0 * math.sin(ang)
        bolt_solids.append(_cyl_x(5.8, 7.5, -8.2, by, bz))
    bolts_compound = bolt_solids[0]
    for b in bolt_solids[1:]:
        bolts_compound = bolts_compound + b
    parts.append(PartSpec("Ti_M8_Flange_Bolts_x12", bolts_compound, "brass", 0.45, density_kg_mm3=4.43e-6))

    # Outer 300 mm PTFE RF-dielectric meniscus lens element (transparent to 10/94 GHz RF!)
    ptfe_lens = _meniscus_lens_x(radius=149.0, thick=18.0, sag_front=14.0, sag_back=8.0, x_front_apex=20.0)
    parts.append(PartSpec("PTFE_RF_300mm_Meniscus_Lens", ptfe_lens, "radome_white", 0.55))

    # Retaining bezel ring behind PTFE element
    bezel_1 = _tube_x(140.0, 150.5, 10.0, 56.0)
    parts.append(PartSpec("Al7075_PTFE_Retaining_Ring", bezel_1, "al_frame", 0.50))

    # CaF2 front biconvex UV/VIS optical objective lens element
    caf2_lens = _biconvex_lens_x(radius=148.5, edge_t=14.0, sag=12.0, x_center=92.0)
    parts.append(PartSpec("CaF2_Front_Objective_Doublet", caf2_lens, "diamond_nv", 0.50, density_kg_mm3=3.18e-6))

    # Spacer ring between CaF2 and Fused Silica corrector
    spacer = _tube_x(140.0, 150.5, 22.0, 118.0)
    parts.append(PartSpec("Al7075_Doublet_Spacer_Ring", spacer, "al_frame", 0.50))

    # Rear Fused-Silica corrector element
    fs_lens = _biconvex_lens_x(radius=148.0, edge_t=12.0, sag=7.5, x_center=164.0)
    parts.append(PartSpec("FusedSilica_Corrector_Element", fs_lens, "photonic_bus", 0.50))

    # Main Ti-6Al-4V baffle barrel with monolithic fused cooling ribs & internal stray-light vanes
    barrel = _tube_x(BARREL_IR_MM, BARREL_OR_MM, BARREL_X1 - BARREL_X0, BARREL_X0)
    for x_rib in (75.0, 185.0, 295.0, 405.0):
        barrel = barrel + _tube_x(BARREL_OR_MM - 1.0, BARREL_OR_MM + 11.0, 12.0, x_rib)
    for x_vane in (235.0, 325.0, 415.0):
        barrel = barrel + _tube_x(138.0, BARREL_IR_MM + 1.0, 5.0, x_vane)
    parts.append(PartSpec("Ti_Main_Baffle_Barrel_Monolith", barrel, "titanium", 0.65))

    # Rear barrel mounting flange collar
    rear_flange = _tube_x(102.0, 182.0, 16.0, 462.0)
    parts.append(PartSpec("Ti_Rear_Barrel_Flange", rear_flange, "titanium", 0.55))

    # ------------------------------------------------------------------
    # 2. Co-Axial 355 nm UV-LIF Laser Collimator + 45-Deg Dichroic Cube
    # ------------------------------------------------------------------
    outer_cube = bd.Pos(BS_CENTER_X, 0.0, 0.0) * bd.Box(2 * BS_HALF, 2 * BS_HALF, 2 * BS_HALF)
    inner_cube = bd.Pos(BS_CENTER_X, 0.0, 0.0) * bd.Box(2 * BS_HALF - 32.0, 2 * BS_HALF - 32.0, 2 * BS_HALF - 32.0)
    port_fx = _cyl_x(82.0, 40.0, BS_CENTER_X - BS_HALF - 10.0)  # front -X port
    port_rx = _cyl_x(72.0, 40.0, BS_CENTER_X + BS_HALF - 30.0)  # rear +X port
    port_tz = _cyl_z(48.0, 40.0, BS_HALF - 30.0, BS_CENTER_X, 0.0)  # top +Z laser port
    port_sy = _cyl_y(58.0, 40.0, -BS_HALF - 10.0, BS_CENTER_X, 0.0)  # -Y Rb-85 vapor port
    bs_housing = outer_cube - inner_cube - port_fx - port_rx - port_tz - port_sy
    parts.append(PartSpec("Ti_Dichroic_BeamSplitter_Housing", bs_housing, "titanium", 0.55))

    # 45-degree dichroic beam-splitter plate suspended cleanly inside hollow cube
    dichroic = (
        bd.Pos(BS_CENTER_X, 0.0, 0.0)
        * bd.Rot(0.0, 45.0, 0.0)
        * bd.Box(128.0, 110.0, 6.0)
    )
    parts.append(PartSpec("Dichroic_BeamSplitter_45deg", dichroic, "diamond_bulk", 0.35))

    # Left/right kinematic standoff rods inside cube (outside Y=+/-55 plate edges!)
    standoff_p = _cyl_z(5.0, 160.0, -80.0, BS_CENTER_X, 66.0)
    standoff_m = _cyl_z(5.0, 160.0, -80.0, BS_CENTER_X, -66.0)
    parts.append(PartSpec("Al7075_Dichroic_Standoff_PosY", standoff_p, "al_frame", 0.35))
    parts.append(PartSpec("Al7075_Dichroic_Standoff_NegY", standoff_m, "al_frame", 0.35))

    # Top co-axial 355 nm UV-LIF beam-expander & laser head
    uv_flange = (
        _cyl_z(68.0, 12.0, 102.0, BS_CENTER_X, 0.0)
        - _cyl_z(34.0, 16.0, 100.0, BS_CENTER_X, 0.0)
    )
    parts.append(PartSpec("UV355_Collimator_Mount_Flange", uv_flange, "al_frame", 0.45))

    uv_barrel = _cyl_z(44.0, 78.0, 116.0, BS_CENTER_X, 0.0)
    for z_fin in (130.0, 148.0, 166.0):
        uv_barrel = uv_barrel + _cyl_z(52.0, 6.0, z_fin, BS_CENTER_X, 0.0)
    parts.append(PartSpec("UV355_BeamExpander_Barrel", uv_barrel, "mu_metal", 0.45))

    uv_lens_optic = _cyl_z(30.0, 8.0, 86.0, BS_CENTER_X, 0.0)
    parts.append(PartSpec("UV355_Collimator_Optic_Lens", uv_lens_optic, "photonic_bus", 0.35))

    # Retaining bezel ring anchoring UV355 collimator lens inside top R=48 port bore (exact contact on r=30 lens & r=48 bore)
    uv_retainer_sleeve = _cyl_z(48.0, 8.0, 86.0, BS_CENTER_X, 0.0) - _cyl_z(30.0, 12.0, 84.0, BS_CENTER_X, 0.0)
    uv_retainer_lower = _cyl_z(48.0, 2.0, 84.0, BS_CENTER_X, 0.0) - _cyl_z(28.0, 6.0, 82.0, BS_CENTER_X, 0.0)
    uv_retainer_upper = _cyl_z(48.0, 2.0, 94.0, BS_CENTER_X, 0.0) - _cyl_z(28.0, 6.0, 92.0, BS_CENTER_X, 0.0)
    uv_retainer = uv_retainer_sleeve + uv_retainer_lower + uv_retainer_upper
    parts.append(PartSpec("Al7075_UV355_Lens_Retainer_Ring", uv_retainer, "al_frame", 0.40))

    uv_head = bd.Pos(BS_CENTER_X, 0.0, 232.0) * bd.Box(92.0, 84.0, 72.0)
    for x_off in (-36.0, -18.0, 0.0, 18.0, 36.0):
        uv_head = uv_head + bd.Pos(BS_CENTER_X + x_off, 0.0, 274.0) * bd.Box(5.0, 78.0, 14.0)
    parts.append(PartSpec("UV355_NdYAG_Laser_Head", uv_head, "qtnsd_chassis", 0.50))

    # ------------------------------------------------------------------
    # 3. Heated Rb-85 Rydberg Vapor Cell (-Y branch, RF-transparent PTFE!)
    # ------------------------------------------------------------------
    # Open-frame non-metallic PTFE oven housing (allows RF/mmWave entry without shielding)
    oven_outer = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, 0.0) * bd.Box(122.0, 96.0, 96.0)
    oven_inner = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, 0.0) * bd.Box(102.0, 76.0, 76.0)
    oven_win_y = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, 0.0) * bd.Box(86.0, 110.0, 62.0)
    oven_win_x = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, 0.0) * bd.Box(136.0, 48.0, 48.0)
    ptfe_oven = oven_outer - oven_inner - oven_win_y - oven_win_x
    parts.append(PartSpec("PTFE_Rb85_Oven_Frame", ptfe_oven, "radome_white", 0.45))

    # Fused-silica Rb-85 Rydberg vapor cell
    rb_cell = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, 0.0) * bd.Box(CELL_LEN_X, CELL_WID_Y, CELL_HGT_Z)
    parts.append(PartSpec("Rb85_Quartz_Rydberg_Vapor_Cell", rb_cell, "diamond_nv", 0.40))

    # Non-magnetic thin-film heater collar rings flanking cell top/bottom inside oven clearance
    heater_top = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, 31.0) * bd.Box(82.0, 46.0, 4.0)
    heater_bot = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, -31.0) * bd.Box(82.0, 46.0, 4.0)
    parts.append(PartSpec("Rb85_Heater_Plate_Top", heater_top, "gold", 0.35))
    parts.append(PartSpec("Rb85_Heater_Plate_Bottom", heater_bot, "gold", 0.35))

    # Counter-propagating 780 nm Probe (+X) & 480 nm Coupling (-X) optical pump ports + contacting flange collars
    probe_780 = _cyl_x(16.0, 46.0, BS_CENTER_X + CELL_LEN_X / 2.0 + 3.0, CELL_CENTER_Y, 0.0)
    parts.append(PartSpec("Rb85_780nm_Probe_Collimator", probe_780, "copper", 0.35))
    probe_collar = (
        bd.Pos(BS_CENTER_X + 67.0, CELL_CENTER_Y, 0.0) * bd.Box(12.0, 58.0, 58.0)
        - _cyl_x(16.0, 16.0, BS_CENTER_X + 59.0, CELL_CENTER_Y, 0.0)
    )
    parts.append(PartSpec("PTFE_Rb85_780_Mount_Collar", probe_collar, "radome_white", 0.40))

    coup_480 = _cyl_x(16.0, 46.0, BS_CENTER_X - CELL_LEN_X / 2.0 - 49.0, CELL_CENTER_Y, 0.0)
    parts.append(PartSpec("Rb85_480nm_Coupling_Collimator", coup_480, "pump_green", 0.35))
    coup_collar = (
        bd.Pos(BS_CENTER_X - 67.0, CELL_CENTER_Y, 0.0) * bd.Box(12.0, 58.0, 58.0)
        - _cyl_x(16.0, 16.0, BS_CENTER_X - 75.0, CELL_CENTER_Y, 0.0)
    )
    parts.append(PartSpec("PTFE_Rb85_480_Mount_Collar", coup_collar, "radome_white", 0.40))

    # ------------------------------------------------------------------
    # 4. Narrowband Filter + Timepix3 Camera + Skived Cu TEC Cold Plate
    # ------------------------------------------------------------------
    filter_ring = _tube_x(48.0, 76.0, 26.0, 686.0)
    parts.append(PartSpec("Al7075_Filter_Cell_Housing", filter_ring, "al_frame", 0.45))

    filter_glass = _cyl_x(45.5, 6.0, 696.0)
    parts.append(PartSpec("Narrowband_LIF_Bandpass_Filter", filter_glass, "sensor_lens", 0.35))

    cam_outer = bd.Pos(755.0, 0.0, 0.0) * bd.Box(78.0, 148.0, 148.0)
    cam_cavity = bd.Pos(734.0, 0.0, 0.0) * bd.Box(44.0, 94.0, 94.0)
    cam_port = _cyl_x(42.0, 30.0, 704.0)
    cam_body = cam_outer - cam_cavity - cam_port
    parts.append(PartSpec("Timepix3_Camera_Housing", cam_body, "qtnsd_chassis", 0.50))

    # Timepix3 single-photon focal-plane sensor die inside front aperture
    tpx_die = bd.Pos(736.0, 0.0, 0.0) * bd.Box(8.0, 46.0, 46.0)
    parts.append(PartSpec("Timepix3_FocalPlane_Sensor_Die", tpx_die, "sensor_lens", 0.35))

    # Side MIL-DTL-38999 power & fiber Ethernet connectors (+Y side wall, clear of TEC!)
    conn_pwr = _cyl_y(11.0, 28.0, 76.0, 755.0, 30.0)
    conn_eth = _cyl_y(11.0, 28.0, 76.0, 755.0, -30.0)
    parts.append(PartSpec("MIL_38999_28VDC_Connector", conn_pwr, "brass", 0.35))
    parts.append(PartSpec("MIL_38999_Fiber_Data_Connector", conn_eth, "gold", 0.35))

    # TEC Peltier ceramic cooler plate behind camera body
    tec = bd.Pos(800.0, 0.0, 0.0) * bd.Box(8.0, 96.0, 96.0)
    parts.append(PartSpec("TEC_Peltier_Cooler_Plate", tec, "ro4350b", 0.40))

    # Skived OFHC copper cold plate with monolithically fused cooling fins
    coldplate = bd.Pos(818.0, 0.0, 0.0) * bd.Box(24.0, 128.0, 128.0)
    for y_fin in (-54.0, -36.0, -18.0, 0.0, 18.0, 36.0, 54.0):
        coldplate = coldplate + bd.Pos(852.0, y_fin, 0.0) * bd.Box(46.0, 6.0, 122.0)
    parts.append(PartSpec("OFHC_Cu_TEC_ColdPlate_Finned", coldplate, "copper", 0.50))

    # ------------------------------------------------------------------
    # 5. Al-7075 Optical Bench Baseplate & Structural Saddle Cradles
    # ------------------------------------------------------------------
    # Widened to Y=[-225, +195] (420 mm) so main barrel (+/-177 mm) & Rb-85 oven (-208 mm) stay within footprint
    bench = bd.Pos(440.0, -15.0, BENCH_Z_TOP - BENCH_THICK / 2.0) * bd.Box(900.0, 420.0, BENCH_THICK)
    parts.append(PartSpec("Al7075_Optical_Bench_Baseplate", bench, "al_hull", 0.70))

    # Non-metallic PTFE structural pedestal contacting oven bottom (Z=-48) and bench top (Z=-192)
    rb_ped = bd.Pos(BS_CENTER_X, CELL_CENTER_Y, -120.0) * bd.Box(102.0, 82.0, 144.0)
    parts.append(PartSpec("PTFE_Rb85_Oven_Pedestal", rb_ped, "radome_white", 0.45))

    for idx, x_s in enumerate((130.0, 355.0)):
        # Curved saddle cradle contacting bench top (Z=-192) and matching exact barrel OD (R=166.0)
        # Blank Z in [-192, -156] width 110 mm ensures R=166 cutter carves a true curved arc seat
        saddle = (
            bd.Pos(x_s, 0.0, -174.0) * bd.Box(38.0, 110.0, 36.0)
            - _cyl_x(BARREL_OR_MM, 44.0, x_s - 22.0)
        )
        parts.append(PartSpec(f"Al7075_Barrel_Saddle_{idx+1}", saddle, "al_frame", 0.50))

    bs_ped = bd.Pos(BS_CENTER_X, 0.0, -146.0) * bd.Box(128.0, 152.0, 92.0)  # Z in [-192, -100]
    parts.append(PartSpec("Al7075_BeamSplitter_Pedestal", bs_ped, "al_frame", 0.50))

    cam_ped = bd.Pos(755.0, 0.0, -133.0) * bd.Box(64.0, 120.0, 118.0)  # Z in [-192, -74]
    parts.append(PartSpec("Al7075_Camera_Pedestal", cam_ped, "al_frame", 0.50))

    return parts


def _bbox(sol: bd.Solid) -> Tuple[float, float, float, float, float, float]:
    bb = sol.bounding_box()
    return (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)


def _overlaps(b1: Tuple[float, ...], b2: Tuple[float, ...]) -> bool:
    """Conservative axis-aligned bbox test; volume threshold applied only after Boolean common."""
    return not (
        b1[3] < b2[0] or b2[3] < b1[0]
        or b1[4] < b2[1] or b2[4] < b1[1]
        or b1[5] < b2[2] or b2[5] < b1[2]
    )


def _vol_mm3(shape: Any) -> float:
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape, props)
    return float(props.Mass())


def audit_step_file(step_path: Path) -> Dict[str, Any]:
    """Run exact OpenCASCADE BRepAlgoAPI_Common + BRepCheck_Analyzer audit on exported STEP."""
    t0 = time.monotonic()
    compound = bd.import_step(str(step_path))
    solids = list(compound.solids())
    shells = list(compound.shells())

    open_shells = sum(1 for sh in shells if not bool(sh.wrapped.Closed()))
    invalid_solids = sum(1 for sol in solids if not BRepCheck_Analyzer(sol.wrapped).IsValid())

    indexed = [(f"{sol.label or 'Solid'}[{i}]", sol.wrapped, _bbox(sol)) for i, sol in enumerate(solids)]
    colliding_pairs: List[Dict[str, Any]] = []
    n = len(indexed)
    for i in range(n):
        ni, si, bi = indexed[i]
        for j in range(i + 1, n):
            nj, sj, bj = indexed[j]
            if not _overlaps(bi, bj):
                continue
            common = BRepAlgoAPI_Common(si, sj)
            common.Build()
            if common.IsDone():
                vol = _vol_mm3(common.Shape())
                if vol > 1e-3:
                    colliding_pairs.append({"part_a": ni, "part_b": nj, "overlap_mm3": round(vol, 5)})

    return {
        "assembly": ASSEMBLY_NAME,
        "step_file": step_path.name,
        "tool": "OpenCASCADE BRepAlgoAPI_Common + BRepCheck_Analyzer",
        "threshold_overlap_mm3": 1e-3,
        "leaf_solids": n,
        "total_shells": len(shells),
        "open_shells": open_shells,
        "invalid_solids": invalid_solids,
        "colliding_pairs_count": len(colliding_pairs),
        "colliding_pairs": colliding_pairs,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "pass": open_shells == 0 and invalid_solids == 0 and len(colliding_pairs) == 0 and n > 0,
    }


def main() -> int:
    print(f"[4D] Building {ASSEMBLY_NAME} ...", flush=True)
    parts = build_v2_fluorescence_lens_parts()
    print(f"[4D] Constructed {len(parts)} parametric PartSpec entries.", flush=True)

    step_p = base_cad.export_step_assembly(parts, ASSEMBLY_NAME, CAD_OUT_DIR)
    glb_p, stl_p, obj_p, stats = base_cad.export_glb_and_stl(parts, ASSEMBLY_NAME, CAD_OUT_DIR)
    print(f"[4D] Running OpenCASCADE BRepAlgoAPI_Common + BRepCheck_Analyzer on {step_p.name} ...", flush=True)
    audit = audit_step_file(step_p)
    audit_badge = (
        f"STEP Audit: {audit['open_shells']} Open / {audit['colliding_pairs_count']} Coll."
        if audit["pass"]
        else f"STEP Audit: FAIL ({audit['open_shells']}O/{audit['invalid_solids']}I/{audit['colliding_pairs_count']}C)"
    )

    render_p = CAD_OUT_DIR / "renders" / "QEMWS_V2_Fluorescence_Lens_iso.png"
    base_cad.render_studio_png(
        parts,
        render_p,
        "QEMWS v2 Mode 4 — Optical Fluorescence-Lens Module",
        "300 mm F/2.5 CaF₂/PTFE • 355 nm UV-LIF • Heated Rb-85 Rydberg Cell • Timepix3 + TEC",
        eye_dir=(1.15, -1.25, 0.72),
        specs_badge=[
            "Aperture: 300 mm F/2.5",
            "Optics: CaF2 + PTFE",
            "UV-LIF Tx: 355 nm / 500 mJ",
            "Vapor Cell: Rb-85 (780/480)",
            "Detector: Timepix3 + TEC",
            "RF Chain: Zero LNA/Mix/ADC",
            audit_badge,
        ],
    )
    audit["mesh_stats"] = {
        "parts_count": stats.get("parts_count"),
        "watertight_parts": stats.get("watertight_parts"),
        "combined_watertight": stats.get("combined_watertight"),
        "total_triangles": stats.get("triangles"),
        "volume_agreement_err_pct": stats.get("volume_agreement_err_pct"),
        "dimensions_mm": stats.get("dimensions_mm"),
        "cad_mass_kg_solid_envelope": stats.get("cad_mass_kg"),
        "cg_mm": stats.get("cg_mm"),
        "principal_moi_kg_m2": stats.get("principal_moi_kg_m2"),
        "step_kb": round(step_p.stat().st_size / 1024.0, 1),
        "glb_kb": stats.get("glb_kb"),
        "stl_kb": stats.get("stl_kb"),
    }
    audit["outputs"] = {
        "step": step_p.relative_to(REPO_ROOT).as_posix(),
        "stl": stl_p.relative_to(REPO_ROOT).as_posix(),
        "glb": glb_p.relative_to(REPO_ROOT).as_posix(),
        "render": render_p.relative_to(REPO_ROOT).as_posix(),
    }

    AUDIT_OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_OUT_JSON.write_text(json.dumps(audit, indent=2), encoding="utf-8")

    print(
        f"[4D] AUDIT: solids={audit['leaf_solids']} open_shells={audit['open_shells']} "
        f"invalid={audit['invalid_solids']} collisions={audit['colliding_pairs_count']} "
        f"pass={audit['pass']} ({audit['elapsed_sec']}s)",
        flush=True,
    )
    if audit["colliding_pairs"]:
        for pair in audit["colliding_pairs"]:
            print(f"  [COLLISION] {pair}", flush=True)
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
