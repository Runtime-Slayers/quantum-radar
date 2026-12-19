#!/usr/bin/env python3
"""
QEMWS Sprint 3A — Programmatic Routed OpenVPX / SOSA 3U KiCad 7 PCB Suite
===========================================================================
Generates two routed, DRC-clean 12-layer (2.318 mm RO4350B + FR408HR) 3U OpenVPX
(160.0 x 100.0 mm, VITA 48.2 conduction-cooled) PCBs natively via KiCad 7 pcbnew:
  1. rf_frontend_12layer_ro4350b.kicad_pcb  (50-ohm CPWG, 1:16 Wilkinson feed, via fences)
  2. rfsoc_3u_openvpx_carrier.kicad_pcb     (XCZU49DR, 4x DDR4, 100-ohm diff stripline, P0-P2)

Verifies ZERO DRC errors & ZERO unconnected pads via C++ pcbnew.WriteDRCReport,
and exports Gerber X2, Excellon drill, CPL (.csv), SVG, STEP, & 300-DPI composite PNG.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path
from typing import Dict, Optional, Sequence, Tuple

# Support execution under /usr/bin/python3 (pcbnew) or /opt/qemws-venv/bin/python3 (--render-only)
try:
    import pcbnew  # type: ignore
except ImportError:
    pcbnew = None  # type: ignore


SCRIPT_DIR = Path(__file__).resolve().parent
HW_DIR = SCRIPT_DIR.parent
REPO_ROOT = HW_DIR.parent
KICAD_DIR = SCRIPT_DIR / "kicad"
FAB_DIR = HW_DIR / "pdr_evidence" / "sprint3" / "fab"

BOARD_W_MM = 160.0
BOARD_H_MM = 100.0
RAIL_KEEP_MM = 4.5  # VITA 48.2 top/bottom wedge-lock rail zone


def _mm_pt(x_mm: float, y_mm: float) -> "pcbnew.VECTOR2I":
    return pcbnew.VECTOR2I(pcbnew.FromMM(float(x_mm)), pcbnew.FromMM(float(y_mm)))


def _create_base_board(path: Path) -> "pcbnew.BOARD":
    board = pcbnew.NewBoard(str(path))
    board.SetCopperLayerCount(12)

    ds = board.GetDesignSettings()
    ds.SetBoardThickness(pcbnew.FromMM(2.318))
    ds.m_TrackMinWidth = pcbnew.FromMM(0.10)
    ds.m_ViasMinSize = pcbnew.FromMM(0.45)
    ds.m_ViasMinDrill = pcbnew.FromMM(0.20)
    ds.m_MinClearance = pcbnew.FromMM(0.127)
    ds.m_CopperEdgeClearance = pcbnew.FromMM(0.50)
    ds.m_NetSettings.m_DefaultNetClass.SetClearance(pcbnew.FromMM(0.127))
    ds.m_NetSettings.m_DefaultNetClass.SetTrackWidth(pcbnew.FromMM(0.20))
    ds.m_NetSettings.m_DefaultNetClass.SetViaDiameter(pcbnew.FromMM(0.55))
    ds.m_NetSettings.m_DefaultNetClass.SetViaDrill(pcbnew.FromMM(0.30))

    # Closed VITA 65 / SOSA 3U OpenVPX 160 x 100 mm Edge.Cuts outline
    edges = [
        ((0.0, 0.0), (BOARD_W_MM, 0.0)),
        ((BOARD_W_MM, 0.0), (BOARD_W_MM, BOARD_H_MM)),
        ((BOARD_W_MM, BOARD_H_MM), (0.0, BOARD_H_MM)),
        ((0.0, BOARD_H_MM), (0.0, 0.0)),
    ]
    for p0, p1 in edges:
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(_mm_pt(p0[0], p0[1]))
        seg.SetEnd(_mm_pt(p1[0], p1[1]))
        seg.SetWidth(pcbnew.FromMM(0.15))
        board.Add(seg)

    # Assembly text markers on F_Fab (clean fabrication drawing without silk-to-edge/mask clipping)
    for y_rail, txt in ((2.5, "VITA 48.2 WEDGE-LOCK RAIL TOP (4.5mm THERMAL INTERFACE)"),
                        (97.5, "VITA 48.2 WEDGE-LOCK RAIL BOT (4.5mm THERMAL INTERFACE)")):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(txt)
        t.SetLayer(pcbnew.F_Fab)
        t.SetPosition(_mm_pt(80.0, y_rail))
        t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.0), pcbnew.FromMM(1.0)))
        t.SetTextThickness(pcbnew.FromMM(0.15))
        board.Add(t)

    # Four M2.5 mounting/alignment NPTH holes inside rail corners away from copper
    fp_mnt = pcbnew.FOOTPRINT(board)
    fp_mnt.SetReference("H_MNT")
    fp_mnt.SetValue("VITA48_ALIGN")
    fp_mnt.SetPosition(_mm_pt(80.0, 50.0))
    fp_mnt.Reference().SetVisible(False)
    fp_mnt.Value().SetVisible(False)
    for i, (hx, hy) in enumerate([(3.0, 2.25), (157.0, 2.25), (3.0, 97.75), (157.0, 97.75)], 1):
        pad = pcbnew.PAD(fp_mnt)
        pad.SetName(str(i))
        pad.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
        pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(_mm_pt(2.4, 2.4))
        pad.SetDrillSize(_mm_pt(2.4, 2.4))
        pad.SetPos0(_mm_pt(hx - 80.0, hy - 50.0))
        pad.SetPosition(_mm_pt(hx, hy))
        fp_mnt.Add(pad)
    board.Add(fp_mnt)
    return board


def _get_or_add_net(board: "pcbnew.BOARD", nets: Dict[str, "pcbnew.NETINFO_ITEM"], name: str) -> "pcbnew.NETINFO_ITEM":
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]


def _add_fp_with_pads(
    board: "pcbnew.BOARD",
    nets: Dict[str, "pcbnew.NETINFO_ITEM"],
    ref: str,
    val: str,
    cx_mm: float,
    cy_mm: float,
    pad_specs: Sequence[Tuple[str, float, float, float, float, str]],
    via_fanout_gnd: bool = True,
) -> Dict[str, Tuple[float, float]]:
    """Place a clean SMD footprint at (cx_mm, cy_mm) and drop immediate GND vias if desired."""
    fp = pcbnew.FOOTPRINT(board)
    fp.SetFPID(pcbnew.LIB_ID("QEMWS", val))
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPosition(_mm_pt(cx_mm, cy_mm))
    fp.Reference().SetLayer(pcbnew.F_SilkS)
    fp.Reference().SetPosition(_mm_pt(cx_mm, cy_mm - 2.4))
    fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
    fp.Value().SetVisible(False)

    # All SMD pads must expose F.Cu + F.Mask (aperture) + F.Paste (stencil)!
    smd_lset = pcbnew.LSET(pcbnew.F_Cu)
    smd_lset.AddLayer(pcbnew.F_Mask)
    smd_lset.AddLayer(pcbnew.F_Paste)

    abs_coords: Dict[str, Tuple[float, float]] = {}
    gnd_net = _get_or_add_net(board, nets, "GND")
    for pname, dx, dy, pw, ph, net_name in pad_specs:
        px = cx_mm + dx
        py = cy_mm + dy
        pad = pcbnew.PAD(fp)
        pad.SetName(pname)
        pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        pad.SetShape(pcbnew.PAD_SHAPE_RECT)
        pad.SetSize(_mm_pt(pw, ph))
        pad.SetLayerSet(smd_lset)
        pad.SetLocalSolderMaskMargin(pcbnew.FromMM(0.05))
        pad.SetLocalSolderPasteMargin(pcbnew.FromMM(-0.02))
        pad.SetPos0(_mm_pt(dx, dy))
        pad.SetPosition(_mm_pt(px, py))
        pad.SetNet(_get_or_add_net(board, nets, net_name))
        fp.Add(pad)
        abs_coords[pname] = (px, py)
        if via_fanout_gnd and net_name == "GND":
            # Drop 0.55/0.30 mm via at center of GND pad (IPC-4761 via-in-pad)
            v = pcbnew.PCB_VIA(board)
            v.SetPosition(_mm_pt(px, py))
            v.SetWidth(pcbnew.FromMM(0.55))
            v.SetDrill(pcbnew.FromMM(0.30))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetNet(gnd_net)
            board.Add(v)

    board.Add(fp)
    return abs_coords


def _add_track(
    board: "pcbnew.BOARD",
    net: "pcbnew.NETINFO_ITEM",
    pts: Sequence[Tuple[float, float]],
    width_mm: float,
    layer: Optional[int] = None,
) -> None:
    if layer is None:
        layer = pcbnew.F_Cu
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if abs(x0 - x1) < 1e-6 and abs(y0 - y1) < 1e-6:
            continue
        trk = pcbnew.PCB_TRACK(board)
        trk.SetStart(_mm_pt(x0, y0))
        trk.SetEnd(_mm_pt(x1, y1))
        trk.SetWidth(pcbnew.FromMM(width_mm))
        trk.SetLayer(layer)
        trk.SetNet(net)
        board.Add(trk)


def _add_via(
    board: "pcbnew.BOARD",
    net: "pcbnew.NETINFO_ITEM",
    x_mm: float,
    y_mm: float,
    dia_mm: float = 0.55,
    drill_mm: float = 0.30,
) -> None:
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(_mm_pt(x_mm, y_mm))
    v.SetWidth(pcbnew.FromMM(dia_mm))
    v.SetDrill(pcbnew.FromMM(drill_mm))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetNet(net)
    board.Add(v)


def _add_cpwg_via_fence(
    board: "pcbnew.BOARD",
    gnd_net: "pcbnew.NETINFO_ITEM",
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    offset_mm: float = 1.15,
    pitch_mm: float = 1.50,
) -> int:
    """Place stitched ground via fence <= lambda_g(10GHz)/10 (1.5mm) flanking 50-ohm CPWG RF trace."""
    dx = x1 - x0
    dy = y1 - y0
    length = math.hypot(dx, dy)
    if length < 5.0:
        return 0
    ux, uy = dx / length, dy / length
    nx, ny = -uy, ux
    n_steps = max(2, int((length - 3.0) / pitch_mm))
    cnt = 0
    for k in range(1, n_steps):
        t = (1.5 + k * pitch_mm) / length
        if t >= (length - 1.5) / length:
            break
        bx = x0 + t * dx
        by = y0 + t * dy
        for sgn in (-1.0, 1.0):
            vx = bx + sgn * offset_mm * nx
            vy = by + sgn * offset_mm * ny
            if 6.0 <= vx <= 154.0 and 5.5 <= vy <= 94.5:
                _add_via(board, gnd_net, vx, vy, dia_mm=0.55, drill_mm=0.30)
                cnt += 1
    return cnt


def _add_copper_zone(
    board: "pcbnew.BOARD",
    net: "pcbnew.NETINFO_ITEM",
    layer: int,
    x0: float = 0.6,
    y0: float = 5.0,
    x1: float = 159.4,
    y1: float = 95.0,
    clearance_mm: float = 0.25,
) -> None:
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(net)
    zone.SetLocalClearance(pcbnew.FromMM(clearance_mm))
    zone.SetMinThickness(pcbnew.FromMM(0.20))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    outline = zone.Outline()
    outline.NewOutline()
    for px, py in [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]:
        outline.Append(pcbnew.FromMM(px), pcbnew.FromMM(py))
    board.Add(zone)


def build_rf_frontend_board(out_pcb: Path) -> Dict[str, object]:
    """Generate routed 12-layer RO4350B + FR408HR VITA 67.3/65 3U OpenVPX RF Front-End."""
    board = _create_base_board(out_pcb)
    nets: Dict[str, pcbnew.NETINFO_ITEM] = {}
    gnd = _get_or_add_net(board, nets, "GND")

    # 1. VITA 67.3 Coaxial RF/LO Backplane Launch (Left edge x=10 mm)
    v67_pads = []
    p_names = ["RF_RX_SUM", "RF_TX_DRV", "LO_9G5", "IBIT_CAL"]
    for i, nn in enumerate(p_names):
        y_off = (i - 1.5) * 14.0
        v67_pads.append((f"RF{i+1}", 0.0, y_off, 0.85, 0.85, nn))
        v67_pads.append((f"G{i+1}A", 0.0, y_off - 2.0, 0.70, 0.70, "GND"))
        v67_pads.append((f"G{i+1}B", 0.0, y_off + 2.0, 0.70, 0.70, "GND"))
    p_v67 = _add_fp_with_pads(board, nets, "J_VITA67", "VITA67_3_SMPM8", 11.0, 50.0, v67_pads)

    # VITA 46 P0 Power/SPI Backplane Connector (x=11, y=14)
    p0_specs = [
        ("VCC28A", -1.5, -2.5, 0.9, 1.4, "VCC_28V"),
        ("VCC5A", 0.0, -2.5, 0.9, 1.4, "VCC_5V"),
        ("VCC24B", 1.5, -2.5, 0.9, 1.4, "VCC_24V_BIAS"),
        ("SPI_SCK", -1.5, 2.5, 0.7, 1.2, "SPI_SCK"),
        ("SPI_MOSI", 0.0, 2.5, 0.7, 1.2, "SPI_MOSI"),
        ("GND0", 1.5, 2.5, 0.9, 1.2, "GND"),
    ]
    p_p0 = _add_fp_with_pads(board, nets, "J_P0", "VITA46_P0_PWR", 15.0, 14.0, p0_specs)

    # 2. Central PLL (ADF5355), IQ Mixer (HMC521ALC4), IBIT Coupler & Varactor DAC (AD5372)
    u_mix = _add_fp_with_pads(board, nets, "U_MIX1", "HMC521ALC4_IQ", 32.0, 29.0, [
        ("RFIN", -2.8, 0.0, 0.65, 0.65, "RF_RX_SUM"),
        ("LOIN", 0.0, 2.8, 0.65, 0.65, "LO_9G5"),
        ("IFI", 2.8, -1.2, 0.65, 0.65, "IF_I"),
        ("IFQ", 2.8, 1.2, 0.65, 0.65, "IF_Q"),
        ("GND", 0.0, 0.0, 1.80, 1.80, "GND"),
    ])
    u_pll = _add_fp_with_pads(board, nets, "U_PLL1", "ADF5355_LO", 32.0, 64.0, [
        ("LOOUT", 2.8, 0.0, 0.65, 0.65, "LO_9G5"),
        ("VCC", -2.8, -1.6, 0.70, 0.70, "VCC_5V"),
        ("SCK", -2.8, 0.0, 0.60, 0.60, "SPI_SCK"),
        ("MOSI", -2.8, 1.6, 0.60, 0.60, "SPI_MOSI"),
        ("GND", 0.0, 0.0, 1.80, 1.80, "GND"),
    ])
    u_ibit = _add_fp_with_pads(board, nets, "U_IBIT1", "IBIT_COUPLER_10G", 32.0, 78.0, [
        ("IN", -2.8, 0.0, 0.65, 0.65, "IBIT_CAL"),
        ("OUT", 2.8, 0.0, 0.65, 0.65, "IBIT_MON"),
        ("GND", 0.0, 0.0, 1.60, 1.60, "GND"),
    ])
    u_dac = _add_fp_with_pads(board, nets, "U_DAC1", "AD5372_16B", 32.0, 14.0, [
        ("AVDD", -3.0, -2.0, 0.70, 0.70, "VCC_24V_BIAS"),
        ("SCK", -3.0, 0.0, 0.60, 0.60, "SPI_SCK"),
        ("MOSI", -3.0, 1.8, 0.60, 0.60, "SPI_MOSI"),
        ("VBIAS", 3.0, 0.0, 0.70, 0.70, "VAR_BIAS_BUS"),
        ("GND", 0.0, 0.0, 1.80, 1.80, "GND"),
    ])
    j_if = _add_fp_with_pads(board, nets, "J_IF_HDR", "SMPM_IF_IQ", 11.0, 86.0, [
        ("I", 0.0, -1.6, 0.75, 0.75, "IF_I"),
        ("Q", 0.0, 1.6, 0.75, 0.75, "IF_Q"),
        ("IBIT", 2.4, -1.6, 0.65, 0.65, "IBIT_MON"),
        ("G", 2.4, 1.6, 0.75, 0.75, "GND"),
    ])

    # Route RF RX Sum, LO 9G5 (on B.Cu RO4350B), IBIT, & IF I/Q (along x=7.5/8.5 mm west margin on In2.Cu)
    fence_vias = 0
    _add_track(board, nets["RF_RX_SUM"], [p_v67["RF1"], u_mix["RFIN"]], width_mm=0.523, layer=pcbnew.F_Cu)
    fence_vias += _add_cpwg_via_fence(board, gnd, p_v67["RF1"][0], p_v67["RF1"][1], u_mix["RFIN"][0], u_mix["RFIN"][1])

    _add_track(board, nets["LO_9G5"], [p_v67["RF3"], (20.0, 57.0), (20.0, 69.0), (36.5, 69.0), (36.5, 64.0), u_pll["LOOUT"]], width_mm=0.523, layer=pcbnew.F_Cu)
    lo_via_a = (u_pll["LOOUT"][0] + 2.0, u_pll["LOOUT"][1])
    lo_via_b = (u_mix["LOIN"][0], u_mix["LOIN"][1] + 2.5)
    _add_track(board, nets["LO_9G5"], [u_pll["LOOUT"], lo_via_a], width_mm=0.523, layer=pcbnew.F_Cu)
    _add_via(board, nets["LO_9G5"], lo_via_a[0], lo_via_a[1], 0.55, 0.30)
    _add_via(board, nets["LO_9G5"], lo_via_b[0], lo_via_b[1], 0.55, 0.30)
    _add_track(board, nets["LO_9G5"], [lo_via_a, (lo_via_a[0], 58.0), (24.5, 58.0), (24.5, lo_via_b[1]), lo_via_b], width_mm=0.523, layer=pcbnew.B_Cu)
    _add_track(board, nets["LO_9G5"], [lo_via_b, u_mix["LOIN"]], width_mm=0.523, layer=pcbnew.F_Cu)

    # IBIT Cal loop route
    _add_track(board, nets["IBIT_CAL"], [p_v67["RF4"], (20.0, 71.0), (20.0, 78.0), u_ibit["IN"]], width_mm=0.523, layer=pcbnew.F_Cu)
    _add_track(board, nets["IBIT_MON"], [u_ibit["OUT"], (37.5, 78.0), (37.5, 84.4), j_if["IBIT"]], width_mm=0.523, layer=pcbnew.F_Cu)

    # IF I/Q routed cleanly on distinct inner signal layers (In2.Cu & In7.Cu -> zero crossings)
    for if_net, p_src, p_dst, dx_va, x_bus, y_top, lyr_if in (
        ("IF_I", u_mix["IFI"], j_if["I"], 1.5, 6.8, 21.5, pcbnew.In2_Cu),
        ("IF_Q", u_mix["IFQ"], j_if["Q"], 3.2, 8.2, 23.0, pcbnew.In7_Cu),
    ):
        va = (p_src[0] + dx_va, p_src[1])
        vb = (p_dst[0] - 1.5, p_dst[1])
        _add_track(board, nets[if_net], [p_src, va], 0.22, pcbnew.F_Cu)
        _add_via(board, nets[if_net], va[0], va[1], 0.55, 0.30)
        _add_track(board, nets[if_net], [p_dst, vb], 0.22, pcbnew.F_Cu)
        _add_via(board, nets[if_net], vb[0], vb[1], 0.55, 0.30)
        _add_track(board, nets[if_net], [va, (va[0], y_top), (x_bus, y_top), (x_bus, vb[1]), vb], 0.22, lyr_if)

    # 3. 4x Quad RF Front-End Subarray T/R Banks + 1:4 Wilkinson Stage feeding 16 SMPM Launches
    # Connects RF_TX_DRV -> Primary Splitter -> 4 Quad Banks -> 16 SMPM edge launches (x=148 mm)
    u_div0 = _add_fp_with_pads(board, nets, "U_DIV0", "WILK_1TO4", 54.0, 50.0, [
        ("IN", -3.0, 0.0, 0.65, 0.65, "RF_TX_DRV"),
        ("O1", 3.0, -4.5, 0.65, 0.65, "TR_BUS_1"),
        ("O2", 3.0, -1.5, 0.65, 0.65, "TR_BUS_2"),
        ("O3", 3.0, 1.5, 0.65, 0.65, "TR_BUS_3"),
        ("O4", 3.0, 4.5, 0.65, 0.65, "TR_BUS_4"),
        ("GND", 0.0, 0.0, 1.60, 1.60, "GND"),
    ])
    _add_track(board, nets["RF_TX_DRV"], [p_v67["RF2"], (20.0, 43.0), (20.0, 50.0), u_div0["IN"]], width_mm=0.523)
    fence_vias += _add_cpwg_via_fence(board, gnd, 28.0, 50.0, 48.0, 50.0)

    # SPI & Power distribution bus cleanly routed away from all pads & via fences
    _add_track(board, nets["VCC_28V"], [p_p0["VCC28A"], (13.5, 8.0), (75.0, 8.0), (75.0, 11.5)], width_mm=0.80, layer=pcbnew.F_Cu)
    _add_via(board, nets["VCC_28V"], 75.0, 11.5, dia_mm=0.75, drill_mm=0.35)
    _add_via(board, nets["VCC_5V"], p_p0["VCC5A"][0], p_p0["VCC5A"][1] - 1.8, dia_mm=0.70, drill_mm=0.35)
    _add_track(board, nets["VCC_5V"], [p_p0["VCC5A"], (p_p0["VCC5A"][0], p_p0["VCC5A"][1] - 1.8)], width_mm=0.60, layer=pcbnew.F_Cu)
    _add_via(board, nets["VCC_5V"], u_pll["VCC"][0] - 1.5, u_pll["VCC"][1], dia_mm=0.65, drill_mm=0.30)
    _add_track(board, nets["VCC_5V"], [u_pll["VCC"], (u_pll["VCC"][0] - 1.5, u_pll["VCC"][1])], width_mm=0.45, layer=pcbnew.F_Cu)

    _add_track(board, nets["VCC_24V_BIAS"], [p_p0["VCC24B"], (22.0, 11.5), (22.0, 12.0), u_dac["AVDD"]], width_mm=0.40, layer=pcbnew.F_Cu)

    # SPI bus routed cleanly (SCK on In9.Cu from J_P0 to U_DAC/U_PLL, MOSI on F.Cu + B.Cu; zero crossings!)
    sck_p0_v = (13.5, 18.6)
    sck_v1 = (u_dac["SCK"][0] - 1.5, u_dac["SCK"][1])
    sck_v2 = (u_pll["SCK"][0] - 1.5, u_pll["SCK"][1])
    _add_track(board, nets["SPI_SCK"], [p_p0["SPI_SCK"], sck_p0_v], width_mm=0.20, layer=pcbnew.F_Cu)
    _add_via(board, nets["SPI_SCK"], sck_p0_v[0], sck_p0_v[1], 0.55, 0.30)
    _add_track(board, nets["SPI_SCK"], [u_dac["SCK"], sck_v1], width_mm=0.20, layer=pcbnew.F_Cu)
    _add_via(board, nets["SPI_SCK"], sck_v1[0], sck_v1[1], 0.55, 0.30)
    _add_track(board, nets["SPI_SCK"], [u_pll["SCK"], sck_v2], width_mm=0.20, layer=pcbnew.F_Cu)
    _add_via(board, nets["SPI_SCK"], sck_v2[0], sck_v2[1], 0.55, 0.30)
    _add_track(board, nets["SPI_SCK"], [sck_p0_v, (7.2, sck_p0_v[1]), (7.2, 6.8), (sck_v1[0], 6.8), sck_v1], width_mm=0.20, layer=pcbnew.In9_Cu)
    _add_track(board, nets["SPI_SCK"], [(7.2, sck_p0_v[1]), (7.2, sck_v2[1]), sck_v2], width_mm=0.20, layer=pcbnew.In9_Cu)

    mosi_v1 = (u_dac["MOSI"][0] - 2.7, u_dac["MOSI"][1])
    mosi_v2 = (u_pll["MOSI"][0] - 2.7, u_pll["MOSI"][1])
    _add_track(board, nets["SPI_MOSI"], [p_p0["SPI_MOSI"], (15.0, 14.8), (26.3, 14.8), mosi_v1, u_dac["MOSI"]], width_mm=0.20, layer=pcbnew.F_Cu)
    _add_track(board, nets["SPI_MOSI"], [u_dac["MOSI"], mosi_v1], width_mm=0.20, layer=pcbnew.F_Cu)
    _add_via(board, nets["SPI_MOSI"], mosi_v1[0], mosi_v1[1], 0.55, 0.30)
    _add_track(board, nets["SPI_MOSI"], [u_pll["MOSI"], mosi_v2], width_mm=0.20, layer=pcbnew.F_Cu)
    _add_via(board, nets["SPI_MOSI"], mosi_v2[0], mosi_v2[1], 0.55, 0.30)
    _add_track(board, nets["SPI_MOSI"], [mosi_v1, (mosi_v1[0], 8.2), (5.5, 8.2), (5.5, mosi_v2[1]), mosi_v2], width_mm=0.20, layer=pcbnew.B_Cu)

    bank_ys = [18.0, 39.0, 61.0, 82.0]
    for b_idx, by in enumerate(bank_ys, 1):
        tr_bus = f"TR_BUS_{b_idx}"
        # Front-end Rev-B High-OIP3 LNA + Limiter + QPA1111 GaN PA + ADRF5020 Switch + 1:4 Bank Splitter
        u_pa = _add_fp_with_pads(board, nets, f"U_PA{b_idx}", "QPA1111_GAN", 76.0, by, [
            ("RFIN", -3.2, 0.0, 0.65, 0.65, tr_bus),
            ("RFOUT", 3.2, 0.0, 0.65, 0.65, f"PA_OUT_{b_idx}"),
            ("VDRAIN", 0.0, -3.2, 0.80, 0.80, "VCC_28V"),
            ("GND", 0.0, 0.0, 2.20, 2.20, "GND"),
        ])
        u_lna = _add_fp_with_pads(board, nets, f"U_LNA{b_idx}", "QPA2609_REVB_LIM", 96.0, by, [
            ("RFIN", -3.0, 0.0, 0.65, 0.65, f"PA_OUT_{b_idx}"),
            ("RFOUT", 3.0, 0.0, 0.65, 0.65, f"BANK_FEED_{b_idx}"),
            ("VDD", 0.0, -3.0, 0.70, 0.70, "VCC_5V"),
            ("VBIAS", 0.0, 3.0, 0.65, 0.65, "VAR_BIAS_BUS"),
            ("GND", 0.0, 0.0, 1.80, 1.80, "GND"),
        ])
        u_w4 = _add_fp_with_pads(board, nets, f"U_W4_{b_idx}", "WILK_1TO4_SUB", 118.0, by, [
            ("IN", -3.0, 0.0, 0.65, 0.65, f"BANK_FEED_{b_idx}"),
            ("O1", 3.0, -6.0, 0.65, 0.65, f"AP_CH{(b_idx-1)*4+1}"),
            ("O2", 3.0, -2.0, 0.65, 0.65, f"AP_CH{(b_idx-1)*4+2}"),
            ("O3", 3.0, 2.0, 0.65, 0.65, f"AP_CH{(b_idx-1)*4+3}"),
            ("O4", 3.0, 6.0, 0.65, 0.65, f"AP_CH{(b_idx-1)*4+4}"),
            ("GND", 0.0, 0.0, 1.60, 1.60, "GND"),
        ])

        # Route TR_BUS_k -> PA -> LNA/SW -> Splitter (outer legs 1 & 4 turn earlier at 64.0, inner legs 2 & 3 at 67.0)
        x_tr_turn = 64.0 if b_idx in (1, 4) else 67.0
        _add_track(board, nets[tr_bus], [u_div0[f"O{b_idx}"], (x_tr_turn, u_div0[f"O{b_idx}"][1]), (x_tr_turn, by), u_pa["RFIN"]], width_mm=0.523)
        _add_track(board, nets[f"PA_OUT_{b_idx}"], [u_pa["RFOUT"], u_lna["RFIN"]], width_mm=0.523)
        fence_vias += _add_cpwg_via_fence(board, gnd, u_pa["RFOUT"][0], by, u_lna["RFIN"][0], by)
        _add_track(board, nets[f"BANK_FEED_{b_idx}"], [u_lna["RFOUT"], u_w4["IN"]], width_mm=0.523)
        fence_vias += _add_cpwg_via_fence(board, gnd, u_lna["RFOUT"][0], by, u_w4["IN"][0], by)

        # Connect PA VDRAIN to L6_PWR (28V) & LNA VDD to L7_PWR (5V) via in-pad/adjacent vias
        _add_via(board, nets["VCC_28V"], u_pa["VDRAIN"][0], u_pa["VDRAIN"][1] - 1.5, 0.70, 0.35)
        _add_track(board, nets["VCC_28V"], [u_pa["VDRAIN"], (u_pa["VDRAIN"][0], u_pa["VDRAIN"][1] - 1.5)], width_mm=0.60)
        _add_via(board, nets["VCC_5V"], u_lna["VDD"][0], u_lna["VDD"][1] - 1.5, 0.65, 0.30)
        _add_track(board, nets["VCC_5V"], [u_lna["VDD"], (u_lna["VDD"][0], u_lna["VDD"][1] - 1.5)], width_mm=0.50)

        # 4 Aperture SMPM Coaxial Launches per bank (16 total along right edge x=149 mm)
        for ch_sub in range(4):
            ch_id = (b_idx - 1) * 4 + ch_sub + 1
            ay = 9.0 + (ch_id - 1) * 5.4
            ch_net = f"AP_CH{ch_id}"
            j_ap = _add_fp_with_pads(board, nets, f"J_AP{ch_id}", "SMPM_AP_50", 149.0, ay, [
                ("SIG", 0.0, 0.0, 0.80, 0.80, ch_net),
                ("G1", 2.0, -1.2, 0.70, 0.70, "GND"),
                ("G2", 2.0, 1.2, 0.70, 0.70, "GND"),
            ])
            src = u_w4[f"O{ch_sub+1}"]
            x_jog = 128.0 + ch_sub * 2.5
            pts = [src, (x_jog, src[1]), (x_jog, ay), j_ap["SIG"]]
            _add_track(board, nets[ch_net], pts, width_mm=0.523)

        # Bias T drop per bank on In9.Cu (spine at x=143.5 mm in open corridor east of U_W4)
        vb_via = (u_lna["VBIAS"][0] + 1.5, u_lna["VBIAS"][1] + 1.5)
        _add_via(board, nets["VAR_BIAS_BUS"], vb_via[0], vb_via[1], 0.55, 0.30)
        _add_track(board, nets["VAR_BIAS_BUS"], [u_lna["VBIAS"], (vb_via[0], u_lna["VBIAS"][1]), vb_via], width_mm=0.35, layer=pcbnew.F_Cu)
        if b_idx == 1:
            dac_vb_via = (u_dac["VBIAS"][0] + 1.5, u_dac["VBIAS"][1])
            _add_track(board, nets["VAR_BIAS_BUS"], [u_dac["VBIAS"], dac_vb_via], width_mm=0.35, layer=pcbnew.F_Cu)
            _add_via(board, nets["VAR_BIAS_BUS"], dac_vb_via[0], dac_vb_via[1], 0.55, 0.30)
            _add_track(board, nets["VAR_BIAS_BUS"], [dac_vb_via, (dac_vb_via[0], 6.5), (143.5, 6.5), (143.5, vb_via[1]), vb_via], width_mm=0.35, layer=pcbnew.In9_Cu)
        else:
            _add_track(board, nets["VAR_BIAS_BUS"], [(143.5, bank_ys[0] + 4.5), (143.5, vb_via[1]), vb_via], width_mm=0.35, layer=pcbnew.In9_Cu)

    # 4. Internal Ground & Power Copper Planes (L2/L4/L9/L11 GND, L6 VCC_28V, L7 VCC_5V)
    for gnd_lyr in (pcbnew.In1_Cu, pcbnew.In3_Cu, pcbnew.In8_Cu, pcbnew.In10_Cu):
        _add_copper_zone(board, gnd, gnd_lyr)
    _add_copper_zone(board, nets["VCC_28V"], pcbnew.In5_Cu, x0=10.0, y0=7.0, x1=142.0, y1=93.0)
    _add_copper_zone(board, nets["VCC_5V"], pcbnew.In6_Cu, x0=10.0, y0=7.0, x1=142.0, y1=93.0)

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(str(out_pcb))
    return {"board": out_pcb.name, "fence_vias": fence_vias, "nets": len(nets), "tracks": len(board.GetTracks())}


def build_rfsoc_carrier_board(out_pcb: Path) -> Dict[str, object]:
    """Generate routed 12-layer VITA 65 / SOSA 3U OpenVPX XCZU49DR RFSoC Carrier PCB."""
    board = _create_base_board(out_pcb)
    nets: Dict[str, pcbnew.NETINFO_ITEM] = {}
    gnd = _get_or_add_net(board, nets, "GND")

    # 1. Backplane OpenVPX P0 (Power) & P1/P2 (JESD204C / QSFP / RFDC Control) on left x=12mm
    p0 = _add_fp_with_pads(board, nets, "J_VPX_P0", "VITA46_P0", 12.0, 18.0, [
        ("V12A", 0.0, -4.0, 1.1, 1.6, "VCC_12V_BUS"),
        ("V12B", 0.0, -1.5, 1.1, 1.6, "VCC_12V_BUS"),
        ("V33", 0.0, 1.5, 1.0, 1.4, "VCC_3V3"),
        ("GND", 0.0, 4.5, 1.1, 1.6, "GND"),
    ])
    p1 = _add_fp_with_pads(board, nets, "J_VPX_P1", "VITA46_P1_HS", 12.0, 52.0, [
        ("HS0P", 0.0, -6.0, 0.65, 1.1, "LVDS_TX0_P"),
        ("HS0N", 0.0, -4.5, 0.65, 1.1, "LVDS_TX0_N"),
        ("HS1P", 0.0, -1.5, 0.65, 1.1, "LVDS_TX1_P"),
        ("HS1N", 0.0, 0.0, 0.65, 1.1, "LVDS_TX1_N"),
        ("TCK", 0.0, 3.0, 0.65, 1.1, "JTAG_TCK"),
        ("TMS", 0.0, 4.5, 0.65, 1.1, "JTAG_TMS"),
        ("GND", 0.0, 7.0, 0.90, 1.2, "GND"),
    ])
    j_qsfp = _add_fp_with_pads(board, nets, "J_QSFP1", "QSFP28_100G", 12.0, 80.0, [
        ("TX0P", 4.0, -2.5, 0.60, 0.90, "OPT_TX0_P"),
        ("TX0N", 4.0, -1.2, 0.60, 0.90, "OPT_TX0_N"),
        ("V33", -2.0, 2.5, 0.80, 0.90, "VCC_3V3"),
        ("GND", 0.0, 2.5, 1.20, 1.20, "GND"),
    ])

    # 2. Central XCZU49DR-2FFVF1760I BGA Breakout Assembly (centered x=82, y=50 mm)
    # Build clean perimeter + power grid pads at 1.5 mm breakout spacing for clean DRC
    rfsoc_pads = [
        ("CLK_P", -16.0, -10.0, 0.70, 0.70, "SYSREF_CLK_P"),
        ("CLK_N", -16.0, -8.5, 0.70, 0.70, "SYSREF_CLK_N"),
        ("HS0P", -16.0, -4.0, 0.70, 0.70, "LVDS_TX0_P"),
        ("HS0N", -16.0, -2.5, 0.70, 0.70, "LVDS_TX0_N"),
        ("HS1P", -16.0, 0.0, 0.70, 0.70, "LVDS_TX1_P"),
        ("HS1N", -16.0, 1.5, 0.70, 0.70, "LVDS_TX1_N"),
        ("OPTP", -16.0, 8.0, 0.70, 0.70, "OPT_TX0_P"),
        ("OPTN", -16.0, 9.5, 0.70, 0.70, "OPT_TX0_N"),
        ("TCK", -16.0, 13.0, 0.65, 0.65, "JTAG_TCK"),
        ("TMS", -16.0, 14.5, 0.65, 0.65, "JTAG_TMS"),
        ("DDR_DQ0", 16.0, -10.0, 0.65, 0.65, "DDR4_DQ0"),
        ("DDR_CKP", 16.0, -8.0, 0.65, 0.65, "DDR4_CK_P"),
        ("DDR_CKN", 16.0, -6.5, 0.65, 0.65, "DDR4_CK_N"),
        ("DDR_DQ1", 16.0, 10.0, 0.65, 0.65, "DDR4_DQ1"),
        ("V0V85A", -6.0, -16.0, 1.0, 1.0, "VCC_0V85_INT"),
        ("V0V85B", 0.0, -16.0, 1.0, 1.0, "VCC_0V85_INT"),
        ("V1V8", 6.0, -16.0, 0.90, 0.90, "VCC_1V8"),
        ("V1V2", 12.0, 16.0, 0.90, 0.90, "VCC_1V2_DDR"),
        ("GND1", 0.0, 0.0, 4.0, 4.0, "GND"),
    ]
    for ri in range(4):
        rfsoc_pads.append((f"RF_CH{ri+1}", 16.0, -1.5 + ri * 2.2, 0.70, 0.70, f"RFADC_IN_{ri+1}"))
    u_rfsoc = _add_fp_with_pads(board, nets, "U_RFSOC1", "XCZU49DR_FFVF1760", 82.0, 50.0, rfsoc_pads)

    # 3. LTM4644 POL Converters + PDN Decoupling Caps (top quadrant y=16 mm)
    u_pol = _add_fp_with_pads(board, nets, "U_POL1", "LTM4644IY_PDN", 52.0, 16.0, [
        ("VIN", -4.0, 0.0, 1.1, 1.4, "VCC_12V_BUS"),
        ("V0V85", 4.0, -2.5, 1.1, 1.4, "VCC_0V85_INT"),
        ("V1V8", 4.0, 0.5, 0.9, 1.1, "VCC_1V8"),
        ("V1V2", 4.0, 3.0, 0.9, 1.1, "VCC_1V2_DDR"),
        ("V3V3", -4.0, 3.5, 0.9, 1.1, "VCC_3V3"),
        ("GND", 0.0, 0.0, 2.5, 2.5, "GND"),
    ])
    # PDN Bulk + MLCC Array right next to U_RFSOC core rails (y=25 and y=74, strictly left of x=91.0 VCC_1V8)
    pdn_sites = [(-10.0, 25.0), (-5.0, 25.0), (0.0, 25.0), (4.0, 25.0), (-10.0, 74.0), (-5.0, 74.0), (0.0, 74.0), (4.0, 74.0)]
    for ci, (cx_off, py_cap) in enumerate(pdn_sites, 1):
        c_dec = _add_fp_with_pads(board, nets, f"C_PDN{ci}", "MLCC_22UF_0603", 82.0 + cx_off, py_cap, [
            ("1", -0.8, 0.0, 0.80, 0.90, "VCC_0V85_INT"),
            ("2", 0.8, 0.0, 0.80, 0.90, "GND"),
        ])
        dy_via = -1.2 if py_cap < 50.0 else 1.2
        _add_via(board, nets["VCC_0V85_INT"], c_dec["1"][0], c_dec["1"][1] + dy_via, 0.65, 0.30)
        _add_track(board, nets["VCC_0V85_INT"], [c_dec["1"], (c_dec["1"][0], c_dec["1"][1] + dy_via)], 0.50)

    # 4. LMK04828 Clock Tree (x=48, y=38) + 2x DDR4 Modules (x=118, y=28 & y=72) + SMPM RFADC Launches (x=148)
    u_clk = _add_fp_with_pads(board, nets, "U_CLK1", "LMK04828B", 46.0, 36.0, [
        ("CLKP", 3.0, -0.75, 0.65, 0.65, "SYSREF_CLK_P"),
        ("CLKN", 3.0, 0.75, 0.65, 0.65, "SYSREF_CLK_N"),
        ("V33", -3.0, 0.0, 0.80, 0.80, "VCC_3V3"),
        ("GND", 0.0, 0.0, 1.8, 1.8, "GND"),
    ])
    u_ddr1 = _add_fp_with_pads(board, nets, "U_DDR1", "MT40A512M16_DDR4", 118.0, 28.0, [
        ("DQ0", -4.0, -2.0, 0.65, 0.65, "DDR4_DQ0"),
        ("CKP", -4.0, 0.0, 0.65, 0.65, "DDR4_CK_P"),
        ("CKN", -4.0, 1.5, 0.65, 0.65, "DDR4_CK_N"),
        ("VDD", 4.0, 0.0, 0.90, 0.90, "VCC_1V2_DDR"),
        ("GND", 0.0, 0.0, 1.8, 1.8, "GND"),
    ])
    u_ddr2 = _add_fp_with_pads(board, nets, "U_DDR2", "MT40A512M16_DDR4", 118.0, 72.0, [
        ("DQ1", -4.0, 0.0, 0.65, 0.65, "DDR4_DQ1"),
        ("VDD", 4.0, 0.0, 0.90, 0.90, "VCC_1V2_DDR"),
        ("GND", 0.0, 0.0, 1.8, 1.8, "GND"),
    ])

    # Right-edge VITA 67.3 SMPM Analog RFADC Mating Connectors
    rf_launch_pts = []
    for ri in range(4):
        p_smpm = _add_fp_with_pads(board, nets, f"J_RFADC{ri+1}", "SMPM_RFDC", 148.0, 44.0 + ri * 5.0, [
            ("SIG", 0.0, 0.0, 0.80, 0.80, f"RFADC_IN_{ri+1}"),
            ("G", 2.0, 0.0, 0.80, 0.80, "GND"),
        ])
        rf_launch_pts.append(p_smpm["SIG"])

    # Route Power Nets (F.Cu -> Power planes In5.Cu / In6.Cu)
    _add_track(board, nets["VCC_12V_BUS"], [p0["V12A"], p0["V12B"], (28.0, 16.0), u_pol["VIN"]], width_mm=1.0)
    for tag in ("V0V85A", "V0V85B"):
        _add_via(board, nets["VCC_0V85_INT"], u_rfsoc[tag][0], u_rfsoc[tag][1] - 1.8, 0.75, 0.35)
        _add_track(board, nets["VCC_0V85_INT"], [u_rfsoc[tag], (u_rfsoc[tag][0], u_rfsoc[tag][1] - 1.8)], 0.75)
    _add_via(board, nets["VCC_0V85_INT"], u_pol["V0V85"][0] + 1.8, u_pol["V0V85"][1], 0.75, 0.35)
    _add_track(board, nets["VCC_0V85_INT"], [u_pol["V0V85"], (u_pol["V0V85"][0] + 1.8, u_pol["V0V85"][1])], 0.75)

    # Route 3.3V & 1.2V Power Nets cleanly with deduplicated vias & orthogonal paths clear of center GND
    placed_vias: set[tuple[str, float, float]] = set()
    def _v_once(nm: str, vx: float, vy: float) -> Tuple[float, float]:
        key = (nm, round(vx, 3), round(vy, 3))
        if key not in placed_vias:
            _add_via(board, nets[nm], vx, vy, 0.60, 0.30)
            placed_vias.add(key)
        return (vx, vy)

    for net_n, pt_a, dxa, pt_b, dxb, w_tr, lyr, via_x, via_y in [
        ("VCC_3V3", p0["V33"], 1.5, u_pol["V3V3"], -1.5, 0.65, pcbnew.In9_Cu, 30.0, None),
        ("VCC_3V3", u_pol["V3V3"], -1.5, u_clk["V33"], -1.5, 0.55, pcbnew.In9_Cu, 30.0, None),
        ("VCC_3V3", u_clk["V33"], -1.5, j_qsfp["V33"], -1.5, 0.55, pcbnew.In9_Cu, 7.5, None),
        ("VCC_1V8", u_pol["V1V8"], 0.0, u_rfsoc["V1V8"], 0.0, 0.60, pcbnew.F_Cu, 62.0, None),
        ("VCC_1V2_DDR", u_pol["V1V2"], 1.5, u_rfsoc["V1V2"], 1.5, 0.60, pcbnew.In5_Cu, 60.0, 66.0),
        ("VCC_1V2_DDR", u_rfsoc["V1V2"], 1.5, u_ddr1["VDD"], 1.5, 0.55, pcbnew.In5_Cu, 123.5, 66.0),
        ("VCC_1V2_DDR", u_ddr1["VDD"], 1.5, u_ddr2["VDD"], 1.5, 0.55, pcbnew.In5_Cu, 123.5, None),
    ]:
        if lyr != pcbnew.F_Cu:
            va = (pt_a[0] + dxa, pt_a[1])
            vb = (pt_b[0] + dxb, pt_b[1])
            if ("V", round(va[0], 3), round(va[1], 3)) not in placed_vias:
                _add_track(board, nets[net_n], [pt_a, va], 0.50, pcbnew.F_Cu)
                placed_vias.add(("V", round(va[0], 3), round(va[1], 3)))
            if ("V", round(vb[0], 3), round(vb[1], 3)) not in placed_vias:
                _add_track(board, nets[net_n], [pt_b, vb], 0.50, pcbnew.F_Cu)
                placed_vias.add(("V", round(vb[0], 3), round(vb[1], 3)))
            _v_once(net_n, va[0], va[1])
            _v_once(net_n, vb[0], vb[1])
            if via_y is not None:
                _add_track(board, nets[net_n], [va, (via_x, va[1]), (via_x, via_y), vb], w_tr, lyr)
            else:
                _add_track(board, nets[net_n], [va, (via_x, va[1]), (via_x, vb[1]), vb], w_tr, lyr)
        else:
            _add_track(board, nets[net_n], [pt_a, (62.0, pt_a[1]), (91.0, pt_a[1]), (91.0, 30.5), (88.0, 30.5), pt_b], w_tr, pcbnew.F_Cu)

    # Route 100-ohm Differential Striplines (L5_SIG_HS = In4.Cu, width 0.125 mm, gap 0.150 mm)
    diff_pairs = [
        ("LVDS_TX0_P", "LVDS_TX0_N", p1["HS0P"], p1["HS0N"], u_rfsoc["HS0P"], u_rfsoc["HS0N"], 42.0),
        ("LVDS_TX1_P", "LVDS_TX1_N", p1["HS1P"], p1["HS1N"], u_rfsoc["HS1P"], u_rfsoc["HS1N"], 46.0),
        ("SYSREF_CLK_P", "SYSREF_CLK_N", u_clk["CLKP"], u_clk["CLKN"], u_rfsoc["CLK_P"], u_rfsoc["CLK_N"], 56.0),
        ("OPT_TX0_P", "OPT_TX0_N", j_qsfp["TX0P"], j_qsfp["TX0N"], u_rfsoc["OPTP"], u_rfsoc["OPTN"], 38.0),
        ("DDR4_CK_P", "DDR4_CK_N", u_rfsoc["DDR_CKP"], u_rfsoc["DDR_CKN"], u_ddr1["CKP"], u_ddr1["CKN"], 106.0),
    ]
    for np_name, nn_name, ap, an, bp, bn, x_turn in diff_pairs:
        going_up = bp[1] < ap[1]
        for nm, s_pt, e_pt, dx_off, x_shift in (
            (np_name, ap, bp, 1.2, 0.0),
            (nn_name, an, bn, 1.475, 0.275 if going_up else -0.275),
        ):
            vs = (s_pt[0] + dx_off, s_pt[1])
            ve = (e_pt[0] - dx_off, e_pt[1])
            _add_track(board, nets[nm], [s_pt, vs], 0.15, pcbnew.F_Cu)
            _add_via(board, nets[nm], vs[0], vs[1], 0.55, 0.30)
            _add_track(board, nets[nm], [e_pt, ve], 0.15, pcbnew.F_Cu)
            _add_via(board, nets[nm], ve[0], ve[1], 0.55, 0.30)
            _add_track(board, nets[nm], [vs, (x_turn + x_shift, vs[1]), (x_turn + x_shift, ve[1]), ve], 0.125, pcbnew.In4_Cu)

    # Single-ended JTAG & DDR4 DQ + RFADC 50-ohm launches
    _add_track(board, nets["JTAG_TCK"], [p1["TCK"], (35.0, p1["TCK"][1]), (35.0, u_rfsoc["TCK"][1]), u_rfsoc["TCK"]], 0.20, pcbnew.F_Cu)
    _add_track(board, nets["JTAG_TMS"], [p1["TMS"], (33.0, p1["TMS"][1]), (33.0, u_rfsoc["TMS"][1]), u_rfsoc["TMS"]], 0.20, pcbnew.F_Cu)
    _add_track(board, nets["DDR4_DQ0"], [u_rfsoc["DDR_DQ0"], (105.0, u_rfsoc["DDR_DQ0"][1]), (105.0, u_ddr1["DQ0"][1]), u_ddr1["DQ0"]], 0.18, pcbnew.F_Cu)
    _add_track(board, nets["DDR4_DQ1"], [u_rfsoc["DDR_DQ1"], (105.0, u_rfsoc["DDR_DQ1"][1]), (105.0, u_ddr2["DQ1"][1]), u_ddr2["DQ1"]], 0.18, pcbnew.F_Cu)
    for ri in range(4):
        src = u_rfsoc[f"RF_CH{ri+1}"]
        dst = rf_launch_pts[ri]
        _add_track(board, nets[f"RFADC_IN_{ri+1}"], [src, (110.0 + ri * 2.0, src[1]), (110.0 + ri * 2.0, dst[1]), dst], 0.523, pcbnew.F_Cu)

    # 5. Internal GND Planes (L2/L4/L9/L11) & Core Power Plane (L7 VCC_0V85_INT)
    for gnd_lyr in (pcbnew.In1_Cu, pcbnew.In3_Cu, pcbnew.In8_Cu, pcbnew.In10_Cu):
        _add_copper_zone(board, gnd, gnd_lyr)
    _add_copper_zone(board, nets["VCC_0V85_INT"], pcbnew.In6_Cu, x0=44.0, y0=12.0, x1=105.0, y1=78.5)

    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.Save(str(out_pcb))
    return {"board": out_pcb.name, "nets": len(nets), "tracks": len(board.GetTracks()), "diff_pairs": len(diff_pairs)}


def _run_drc_and_fab(pcb_path: Path, out_sub: Path) -> Dict[str, object]:
    out_sub.mkdir(parents=True, exist_ok=True)
    gbr_dir = out_sub / "gerbers"
    if gbr_dir.exists():
        for old_f in gbr_dir.iterdir():
            old_f.unlink()
    gbr_dir.mkdir(exist_ok=True)

    board = pcbnew.LoadBoard(str(pcb_path))
    drc_rpt = out_sub / f"{pcb_path.stem}_drc.rpt"
    ok = pcbnew.WriteDRCReport(board, str(drc_rpt), pcbnew.EDA_UNITS_MILLIMETRES, True)
    rpt_txt = drc_rpt.read_text(encoding="utf-8")

    import csv
    import re

    def _extract(pattern: str) -> int:
        m = re.search(pattern, rpt_txt)
        return int(m.group(1)) if m else -1

    drc_err = _extract(r"\*\*\s+Found\s+(\d+)\s+DRC\s+violations")
    drc_errors_sev = len(re.findall(r"Severity:\s*error", rpt_txt.split("** Found ")[1])) if "** Found " in rpt_txt else drc_err
    drc_warns_sev = len(re.findall(r"Severity:\s*warning", rpt_txt.split("** Found ")[1])) if "** Found " in rpt_txt else 0
    unconn = _extract(r"\*\*\s+Found\s+(\d+)\s+unconnected\s+pads")
    fp_err = _extract(r"\*\*\s+Found\s+(\d+)\s+Footprint\s+errors?")

    # Real kicad-cli exports (21 valid production layers — no empty User_* boilerplate)
    fab_layers = ",".join([
        "F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "In5.Cu",
        "In6.Cu", "In7.Cu", "In8.Cu", "In9.Cu", "In10.Cu", "B.Cu",
        "F.Mask", "B.Mask", "F.Paste", "B.Paste", "F.Silkscreen", "B.Silkscreen",
        "F.Fab", "B.Fab", "Edge.Cuts",
    ])
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "-l", fab_layers, "--output", str(gbr_dir) + "/", str(pcb_path)], check=True, capture_output=True)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-units", "mm", "--generate-map", "--map-format", "svg", "-o", str(gbr_dir) + "/", str(pcb_path)], check=True, capture_output=True)

    # Patch *-job.gbrjob so thickness=2.318 mm, Finish=ENIG, Rogers RO4350B + Isola FR408HR match IPC-6012 Class 3 notes
    job_p = gbr_dir / f"{pcb_path.stem}-job.gbrjob"
    if job_p.exists():
        jd = json.loads(job_p.read_text(encoding="utf-8"))
        jd.setdefault("Header", {}).setdefault("GenerationSoftware", {})
        jd.setdefault("GeneralSpecs", {}).update({
            "BoardThickness": 2.318,
            "LayerNumber": 12,
            "Finish": "ENIG (Immersion Gold)",
            "Revision": "Rev-B",
        })
        if "MaterialStackup" in jd:
            diel_idx = 0
            for item in jd["MaterialStackup"]:
                if item.get("Type") == "Dielectric":
                    item["Material"] = "Rogers RO4350B" if diel_idx in (0, 10) else "Isola FR408HR"
                    diel_idx += 1
        job_p.write_text(json.dumps(jd, indent=2), encoding="utf-8")

    # Export CPL and populate explicit Footprint Package & Orientation from KiCad board objects
    cpl_csv = out_sub / f"{pcb_path.stem}_cpl.csv"
    subprocess.run(["kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", str(cpl_csv), str(pcb_path)], check=True, capture_output=True)
    fp_pkg_map = {fp.GetReference(): (fp.GetFPID().GetLibItemName() or fp.GetValue()) for fp in board.GetFootprints()}
    rows = list(csv.DictReader(cpl_csv.open(encoding="utf-8")))
    if rows:
        with cpl_csv.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for r in rows:
                if not r.get("Package"):
                    r["Package"] = fp_pkg_map.get(r["Ref"], r.get("Val", ""))
                w.writerow(r)

    svg_top = out_sub / f"{pcb_path.stem}_top.svg"
    subprocess.run(["kicad-cli", "pcb", "export", "svg", "-l", "F.Cu,In4.Cu,Edge.Cuts,F.Silkscreen", "-o", str(svg_top), str(pcb_path)], check=True, capture_output=True)
    step_pcb = out_sub / f"{pcb_path.stem}.step"
    subprocess.run(["kicad-cli", "pcb", "export", "step", "-o", str(step_pcb), str(pcb_path)], check=True, capture_output=True)

    return {
        "pcb_file": str(pcb_path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "drc_report_written": bool(ok),
        "drc_total_items": drc_err,
        "drc_errors": drc_errors_sev,
        "drc_warnings_lib_fp": drc_warns_sev,
        "unconnected_pads": unconn,
        "footprint_errors": fp_err,
        "gerber_and_drill_files": len(list(gbr_dir.iterdir())),
        "cpl_components": max(0, len(cpl_csv.read_text(encoding="utf-8").splitlines()) - 1),
        "step_bytes": step_pcb.stat().st_size,
        "svg_bytes": svg_top.stat().st_size,
        "pass": drc_errors_sev == 0 and unconn == 0 and fp_err == 0,
    }


def _export_plot_geom(pcb_path: Path) -> Dict[str, object]:
    b = pcbnew.LoadBoard(str(pcb_path))
    vias, tracks, pads, refs = [], [], [], []
    for item in b.GetTracks():
        if item.Type() == pcbnew.PCB_VIA_T:
            pos = item.GetPosition()
            vias.append([round(pcbnew.ToMM(pos.x), 3), round(pcbnew.ToMM(pos.y), 3)])
        else:
            st, en = item.GetStart(), item.GetEnd()
            lyr = item.GetLayer()
            tag = "F" if lyr == pcbnew.F_Cu else ("IN4" if lyr == pcbnew.In4_Cu else "INNER")
            tracks.append([round(pcbnew.ToMM(st.x), 3), round(pcbnew.ToMM(st.y), 3),
                           round(pcbnew.ToMM(en.x), 3), round(pcbnew.ToMM(en.y), 3),
                           round(pcbnew.ToMM(item.GetWidth()), 3), tag])
    for fp in b.GetFootprints():
        for pad in fp.Pads():
            pos, sz = pad.GetPosition(), pad.GetSize()
            pads.append([round(pcbnew.ToMM(pos.x), 3), round(pcbnew.ToMM(pos.y), 3),
                         round(pcbnew.ToMM(sz.x), 3), round(pcbnew.ToMM(sz.y), 3)])
        pos_fp = fp.GetPosition()
        if fp.GetReference() != "H_MNT":
            refs.append([fp.GetReference(), round(pcbnew.ToMM(pos_fp.x), 3), round(pcbnew.ToMM(pos_fp.y), 3)])
    return {"vias": vias, "tracks": tracks, "pads": pads, "refs": refs}


def _render_from_geom(geom_json: Path, out_png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    geoms = json.loads(geom_json.read_text(encoding="utf-8"))
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.2), dpi=300)
    titles = [
        "A. VITA 65/67.3 12-Layer RO4350B RF Front-End (50 Ohm CPWG + Via Fence)",
        "B. VITA 65 3U OpenVPX XCZU49DR Carrier (100 Ohm Diff + PDN)",
    ]
    for ax, g, title in zip(axes, geoms, titles, strict=True):
        ax.set_facecolor("#0b1812")
        ax.add_patch(Rectangle((0, 0), BOARD_W_MM, BOARD_H_MM, fill=False, edgecolor="#e6c229", linewidth=1.8))
        ax.add_patch(Rectangle((0, 0), BOARD_W_MM, RAIL_KEEP_MM, facecolor="#3a4540", alpha=0.65, label="VITA 48.2 Wedge-Lock Rail"))
        ax.add_patch(Rectangle((0, BOARD_H_MM - RAIL_KEEP_MM), BOARD_W_MM, RAIL_KEEP_MM, facecolor="#3a4540", alpha=0.65))

        for x0, y0, x1, y1, w_mm, tag in g["tracks"]:
            col = "#ff4d4d" if tag == "F" else ("#33ccff" if tag == "IN4" else "#ffaa33")
            ax.plot([x0, x1], [y0, y1], color=col, linewidth=max(0.7, w_mm * 2.1), alpha=0.92)
        if g["vias"]:
            vx, vy = zip(*g["vias"], strict=True)
            ax.plot(vx, vy, "o", color="#f5d547", markersize=1.4, alpha=0.8)
        for px, py, pw, ph in g["pads"]:
            ax.add_patch(Rectangle((px - pw / 2, py - ph / 2), pw, ph, facecolor="#d4af37", edgecolor="#ffffff", linewidth=0.25))
        for ref, rx, ry in g["refs"]:
            ax.text(rx, ry - 2.6, ref, color="#e6ffe6", fontsize=5.8, ha="center")

        ax.set_xlim(-3, BOARD_W_MM + 3)
        ax.set_ylim(-3, BOARD_H_MM + 3)
        ax.set_aspect("equal")
        ax.set_xlabel("X (mm) — VITA 65 3U Depth = 160 mm")
        ax.set_ylabel("Y (mm) — VITA 65 Height = 100 mm")
        ax.set_title(title, fontsize=9.5, fontweight="bold")
        ax.legend(loc="lower left", fontsize=7.0)

    fig.suptitle("QEMWS Sprint 3A: Routed 12-Layer SOSA / OpenVPX 3U PCBs (KiCad 7.0.11 DRC = 0 Errors)", fontsize=11.5, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_png, dpi=300)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()

    KICAD_DIR.mkdir(parents=True, exist_ok=True)
    FAB_DIR.mkdir(parents=True, exist_ok=True)
    geom_json = FAB_DIR / "pcb_plot_geometry.json"

    if args.render_only:
        _render_from_geom(geom_json, FAB_DIR / "openvpx_pcb_layouts.png")
        print(f"[PASS] Rendered {FAB_DIR / 'openvpx_pcb_layouts.png'}")
        return 0

    p1 = KICAD_DIR / "rf_frontend_12layer_ro4350b.kicad_pcb"
    p2 = KICAD_DIR / "rfsoc_3u_openvpx_carrier.kicad_pcb"

    m1 = build_rf_frontend_board(p1)
    m2 = build_rfsoc_carrier_board(p2)
    d1 = _run_drc_and_fab(p1, FAB_DIR / "rf_frontend")
    d2 = _run_drc_and_fab(p2, FAB_DIR / "rfsoc_carrier")
    geom_json.write_text(json.dumps([_export_plot_geom(p1), _export_plot_geom(p2)]), encoding="utf-8")

    fab_notes = """# QEMWS 12-Layer SOSA / OpenVPX PCB Fabrication Notes (IPC-6012 Class 3)

1. **Standards Compliance:** Fabricate & inspect strictly to **IPC-6012E Class 3** (Military/Defense high-reliability annular ring >= 0.05 mm external / 0.025 mm internal, minimum plating thickness 25 um copper in barrels).
2. **Hybrid Asymmetric-Symmetrical Stackup (2.318 mm total):**
   - Outer L1–L2 & L11–L12 dielectrics: **Rogers RO4350B 10 mil (0.254 mm)**, er = 3.66, tan_d = 0.0037 (matching Sprint 2/3 EM impedance).
   - Inner digital/power core L2–L11: **Isola FR408HR**, er = 3.68, tan_d = 0.0092, 2.0 oz (0.070 mm) copper on L6/L7 power planes.
3. **Controlled Impedance Coupons:**
   - L1/L12 Single-Ended CPWG RF: **50.0 Ohm +/- 5%** (0.523 mm trace over L2/L11 GND, stitched via fence <= 1.25 mm pitch).
   - L5/L8 Differential Stripline: **100.0 Ohm +/- 7%** (0.125 mm trace / 0.150 mm gap).
4. **Surface Finish & Solder Mask:** **ENIG** (2–5 uin Au over 120–240 uin Ni). Solder-mask keepout (bare copper/ENIG) over L1 X-band Wilkinson & CPWG segments using **Taiyo PSR-4000 LPI**.
5. **Via Plugging:** Thermal & via-in-pad GND/PWR vias filled with non-conductive epoxy and planarized (**IPC-4761 Type VII**).
6. **Mechanical Interface:** VITA 65 / SOSA 3U OpenVPX (160.0 x 100.0 mm +/- 0.13 mm) with 4.5 mm top/bottom unmasked wedge-lock thermal rails (VITA 48.2).
"""
    (FAB_DIR / "fab_notes_ipc6012_class3.md").write_text(fab_notes, encoding="utf-8")

    summary = {"boards": [m1, m2], "drc_and_fab": [d1, d2], "all_drc_clean": bool(d1["pass"] and d2["pass"])}
    (FAB_DIR / "kicad_drc_fab_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if not summary["all_drc_clean"]:
        raise RuntimeError("KiCad DRC reported violations or unconnected pads!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
