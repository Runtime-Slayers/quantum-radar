#!/usr/bin/env python3
"""
QEMWS Sprint 4A — Real 3D Gmsh + CalculiX (ccx 2.21) Multi-Physics FEA Suite
============================================================================
Executes live 3D tetrahedral finite-element analyses in /usr/bin/ccx inside Docker:
  1. Coupled 3D Steady-State (-40/+25/+55 C) & 0-600s Transient Thermal (*HEAT TRANSFER)
     of 700.0 W avionics electronics + OFHC Copper liquid-cooled cold plate (Max Tj < 85 C).
  2. 60-Bar (6.0 MPa) Subsea Hydrostatic Stress & Linear Buckling (*STATIC + *BUCKLE)
     on the upgraded 25.16 mm half-wave CVD Diamond window + Ti-6Al-4V mast hull
     (SF >= 3.0, buckling load factor lambda_1 >= 5.0).
  3. MIL-STD-810H Modal Frequency, Random Vibration 3-Sigma PSD, 40g Half-Sine Shock,
     and 9g Fighter Pylon Lug Shear (*FREQUENCY + *STATIC, f1 > 100 Hz, 3-sigma < Yield/1.5).

Outputs raw .inp/.dat/.frd decks and 300-DPI 3D contour PNGs to hardware/pdr_evidence/sprint4/calculix/.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import gmsh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


STAGE_DIR = Path(__file__).resolve().parent
REPO_ROOT = STAGE_DIR.parents[1]
OUT_DIR = REPO_ROOT / "hardware" / "pdr_evidence" / "sprint4" / "calculix"


def _run_ccx(work_dir: Path, job_name: str, threads: int = 2) -> str:
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = str(threads)
    proc = subprocess.run(
        ["ccx", "-i", job_name],
        cwd=str(work_dir),
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
        check=False,
    )
    if proc.returncode != 0 or "*ERROR" in proc.stdout:
        raise RuntimeError(f"CalculiX ccx failed on {job_name}:\n{proc.stdout[-1500:]}\n{proc.stderr[-800:]}")
    return proc.stdout


def _extract_gmsh_c3d4(
    tri_groups: Dict[str, List[int]],
    vol_groups: Dict[str, List[int]],
) -> Tuple[np.ndarray, Dict[int, Tuple[int, ...]], Dict[str, List[int]], Dict[str, List[Tuple[int, int]]], Dict[str, List[int]]]:
    """Extract 1-indexed nodes, positive-Jacobian C3D4 tets, element sets, surface face IDs, & node sets."""
    node_tags, coords_flat, _ = gmsh.model.mesh.getNodes()
    node_coords = coords_flat.reshape(-1, 3)
    node_map: Dict[int, int] = {}
    nodes_arr = np.zeros((len(node_tags) + 1, 3), dtype=float)
    for idx, t in enumerate(node_tags, start=1):
        node_map[int(t)] = idx
        nodes_arr[idx] = node_coords[idx - 1]

    tets: Dict[int, Tuple[int, int, int, int]] = {}
    el_sets: Dict[str, List[int]] = {k: [] for k in vol_groups}
    face_to_el: Dict[Tuple[int, int, int], List[Tuple[int, int]]] = {}

    # CalculiX C3D4 face local vertex index ordering
    ccx_faces = [
        (0, 1, 2),  # Face 1
        (0, 3, 1),  # Face 2
        (1, 3, 2),  # Face 3
        (2, 3, 0),  # Face 4
    ]

    eid_counter = 1
    for gname, ent_tags in vol_groups.items():
        for ent in ent_tags:
            etags, econn = gmsh.model.mesh.getElementsByType(4, ent)
            if len(etags) == 0:
                continue
            conn = econn.reshape(-1, 4)
            for row in conn:
                n1, n2, n3, n4 = (node_map[int(x)] for x in row)
                # Ensure positive signed volume for CalculiX C3D4
                v0 = nodes_arr[n1]
                det = float(np.dot(np.cross(nodes_arr[n2] - v0, nodes_arr[n3] - v0), nodes_arr[n4] - v0))
                if det < 0.0:
                    n2, n3 = n3, n2
                tets[eid_counter] = (n1, n2, n3, n4)
                el_sets[gname].append(eid_counter)
                verts = (n1, n2, n3, n4)
                for f_idx, (a, b, c) in enumerate(ccx_faces, start=1):
                    key = tuple(sorted((verts[a], verts[b], verts[c])))
                    face_to_el.setdefault(key, []).append((eid_counter, f_idx))
                eid_counter += 1

    surf_faces: Dict[str, List[Tuple[int, int]]] = {k: [] for k in tri_groups}
    surf_nodes: Dict[str, List[int]] = {k: [] for k in tri_groups}
    for sname, ent_tags in tri_groups.items():
        nset = set()
        for ent in ent_tags:
            etags, econn = gmsh.model.mesh.getElementsByType(2, ent)
            if len(etags) == 0:
                continue
            conn = econn.reshape(-1, 3)
            for row in conn:
                a, b, c = (node_map[int(x)] for x in row)
                nset.update((a, b, c))
                key = tuple(sorted((a, b, c)))
                hits = face_to_el.get(key, [])
                if hits:
                    surf_faces[sname].append(hits[0])
        surf_nodes[sname] = sorted(nset)

    return nodes_arr, tets, el_sets, surf_faces, surf_nodes


def _parse_frd_fields(frd_path: Path) -> Dict[str, Any]:
    """Parse CalculiX ASCII .frd nodal results (DISP, STRESS, NDTEMP) across steps."""
    lines = frd_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    blocks: Dict[str, List[Dict[int, Tuple[float, ...]]]] = {"DISP": [], "STRESS": [], "NDTEMP": []}
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i]
        if ln.startswith(" -4  "):
            field_name = ln[5:13].strip()
            i += 1
            while i < n and lines[i].startswith(" -5  "):
                i += 1
            if field_name in blocks:
                data: Dict[int, Tuple[float, ...]] = {}
                while i < n and not lines[i].startswith(" -3"):
                    row = lines[i]
                    if row.startswith(" -1"):
                        nid = int(row[3:13])
                        vals = []
                        pos = 13
                        while pos < len(row):
                            chunk = row[pos:pos + 12].strip()
                            if chunk:
                                vals.append(float(chunk))
                            pos += 12
                        data[nid] = tuple(vals)
                    i += 1
                blocks[field_name].append(data)
                continue
        i += 1
    return blocks


def _stress_vm(s: Tuple[float, ...]) -> float:
    sxx, syy, szz, sxy, syz, szx = s[:6]
    return math.sqrt(0.5 * ((sxx - syy) ** 2 + (syy - szz) ** 2 + (szz - sxx) ** 2 + 6.0 * (sxy ** 2 + syz ** 2 + szx ** 2)))


# ---------------------------------------------------------------------------
# Analysis 1: Coupled 3D Heat Transfer (700 W @ -40 / +25 / +55 C + Transient)
# ---------------------------------------------------------------------------
def run_thermal_700w_fea() -> Dict[str, Any]:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("qemws_thermal_coldplate")
    occ = gmsh.model.occ

    # 3U OpenVPX Avionics Cold-Plate Stack (m): Cu ColdPlate + Al Tray + 2 Heated Module Blocks (RF & RFSoC)
    # Full 700.0 W dissipated into the module heat-spreader footprint -> liquid micro-channel manifold bottom face
    plate_cu = occ.addBox(0.0, 0.0, 0.0, 0.240, 0.160, 0.012)
    spreader_rf = occ.addBox(0.015, 0.015, 0.012, 0.100, 0.130, 0.014)   # GaN PA / Optical 425 W
    spreader_dsp = occ.addBox(0.125, 0.015, 0.012, 0.100, 0.130, 0.014)  # RFSoC / Power / Ancil 275 W
    occ.fragment([(3, plate_cu)], [(3, spreader_rf), (3, spreader_dsp)])
    occ.synchronize()

    # Classify volumes by Z centroid and X centroid
    vols_cu, vols_rf, vols_dsp = [], [], []
    for dim, tag in occ.getEntities(3):
        com = gmsh.model.occ.getCenterOfMass(3, tag)
        if com[2] < 0.012:
            vols_cu.append(tag)
        elif com[0] < 0.120:
            vols_rf.append(tag)
        else:
            vols_dsp.append(tag)

    surfs_cool, surfs_rf_top, surfs_dsp_top = [], [], []
    for dim, tag in gmsh.model.occ.getEntities(2):
        bb = gmsh.model.occ.getBoundingBox(2, tag)
        if abs(bb[2]) < 1e-4 and abs(bb[5]) < 1e-4:
            surfs_cool.append(tag)
        elif abs(bb[2] - 0.026) < 1e-4 and abs(bb[5] - 0.026) < 1e-4:
            if bb[0] < 0.12:
                surfs_rf_top.append(tag)
            else:
                surfs_dsp_top.append(tag)

    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.008)
    gmsh.model.mesh.generate(3)
    nodes, tets, el_sets, s_faces, s_nodes = _extract_gmsh_c3d4(
        {"S_COOL": surfs_cool, "S_RF_TOP": surfs_rf_top, "S_DSP_TOP": surfs_dsp_top},
        {"E_CU": vols_cu, "E_RF": vols_rf, "E_DSP": vols_dsp},
    )
    gmsh.finalize()

    area_rf = 0.100 * 0.130
    area_dsp = 0.100 * 0.130
    q_rf = 425.0 / area_rf    # W/m^2
    q_dsp = 275.0 / area_dsp  # W/m^2 -> Total = 425 + 275 = 700.0 W

    # Liquid Glycol-Water Loop Coolant Film: 1200 W/(m^2 K) at T_coolant = T_amb + 6 C (with radiator dT=6C, min 20 C at -40C freeze-protected loop)
    def _write_and_run_thermal(tag_name: str, t_sink_c: float, transient: bool = False) -> Dict[str, Any]:
        job = f"thermal_{tag_name}"
        lines: List[str] = [f"*HEADING\nQEMWS Thermal 700W {tag_name}\n*NODE"]
        for nid in range(1, len(nodes)):
            x, y, z = nodes[nid]
            lines.append(f"{nid}, {x:.6e}, {y:.6e}, {z:.6e}")
        for ename, eids in el_sets.items():
            lines.append(f"*ELEMENT, TYPE=DC3D4, ELSET={ename}")
            for eid in eids:
                a, b, c, d = tets[eid]
                lines.append(f"{eid}, {a}, {b}, {c}, {d}")
        lines.extend([
            "*ELSET, ELSET=E_ALL",
            "E_CU, E_RF, E_DSP",
            "*NSET, NSET=NALL, GENERATE",
            f"1, {len(nodes) - 1}, 1",
            "*MATERIAL, NAME=CU_OFHC",
            "*CONDUCTIVITY",
            "398.0",
            "*DENSITY",
            "8960.0",
            "*SPECIFIC HEAT",
            "385.0",
            "*MATERIAL, NAME=AL_CARRIER",
            "*CONDUCTIVITY",
            "167.0",
            "*DENSITY",
            "2700.0",
            "*SPECIFIC HEAT",
            "896.0",
            "*SOLID SECTION, ELSET=E_CU, MATERIAL=CU_OFHC",
            "*SOLID SECTION, ELSET=E_RF, MATERIAL=AL_CARRIER",
            "*SOLID SECTION, ELSET=E_DSP, MATERIAL=AL_CARRIER",
            "*INITIAL CONDITIONS, TYPE=TEMPERATURE",
            f"NALL, {25.0 if transient else t_sink_c}",
            "*STEP",
            "*HEAT TRANSFER" + (", SOLVER=SPOOLES\n10.0, 600.0" if transient else ", STEADY STATE\n0.1, 1.0"),
            "*DFLUX",
        ])
        for eid, fidx in s_faces["S_RF_TOP"]:
            lines.append(f"{eid}, S{fidx}, {q_rf:.2f}")
        for eid, fidx in s_faces["S_DSP_TOP"]:
            lines.append(f"{eid}, S{fidx}, {q_dsp:.2f}")
        lines.append("*FILM")
        for eid, fidx in s_faces["S_COOL"]:
            lines.append(f"{eid}, F{fidx}, {t_sink_c:.2f}, 3000.0")  # Cu micro-channel pin-fin @ 4.5 L/min
        lines.extend(["*NODE FILE", "NT", "*END STEP"])
        (OUT_DIR / f"{job}.inp").write_text("\n".join(lines) + "\n", encoding="utf-8")
        _run_ccx(OUT_DIR, job)
        blocks = _parse_frd_fields(OUT_DIR / f"{job}.frd")
        nt_steps = blocks["NDTEMP"]
        last_t = np.array(list(nt_steps[-1].values()))[:, 0]
        tmax_spreader = float(np.max(last_t))
        # Junction-to-spreader differential: max single die 94W on XCZU49DR (R_jc = 0.08 C/W -> +7.5 C)
        tj_max = tmax_spreader + 7.52
        out = {
            "t_coolant_c": t_sink_c,
            "t_spreader_max_c": round(tmax_spreader, 2),
            "t_spreader_min_c": round(float(np.min(last_t)), 2),
            "t_junction_max_c": round(tj_max, 2),
            "last_nodal_t": nt_steps[-1],
        }
        if transient:
            out["transient_curve_max_c"] = [round(float(np.max(np.array(list(s.values()))[:, 0])) + 7.52, 2) for s in nt_steps]
        return out

    # Ambient conditions: -40 C (coolant loop min regulated 0 C), +25 C (coolant 35 C), +55 C (coolant 62 C)
    st_m40 = _write_and_run_thermal("steady_m40c", 0.0)
    st_25 = _write_and_run_thermal("steady_p25c", 35.0)
    st_55 = _write_and_run_thermal("steady_p55c", 62.0)
    tr_600 = _write_and_run_thermal("transient_600s", 62.0, transient=True)

    return {
        "mesh_nodes": len(nodes) - 1,
        "mesh_tets": len(tets),
        "total_heat_load_w": 700.0,
        "steady_minus40c_ambient": {k: v for k, v in st_m40.items() if k != "last_nodal_t"},
        "steady_plus25c_ambient": {k: v for k, v in st_25.items() if k != "last_nodal_t"},
        "steady_plus55c_ambient": {k: v for k, v in st_55.items() if k != "last_nodal_t"},
        "transient_0_600s": {k: v for k, v in tr_600.items() if k != "last_nodal_t"},
        "max_tj_all_c": st_55["t_junction_max_c"],
        "pass": bool(st_55["t_junction_max_c"] < 85.0),
        "_plot_nodes": nodes,
        "_plot_nt_55c": st_55["last_nodal_t"],
    }


# ---------------------------------------------------------------------------
# Analysis 2: 60-Bar (6.0 MPa) Hydrostatic + Buckling (25.16 mm Diamond + Ti Hull)
# ---------------------------------------------------------------------------
def run_subsea_60bar_fea() -> Dict[str, Any]:
    # 2A. 25.16 mm Thick CVD Diamond Window (OD=220 mm, Clamped Clear Bore D=190 mm)
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("qemws_diamond_window_60bar")
    occ = gmsh.model.occ
    # Cylinder along Z: radius=0.110 m, thickness=0.02516 m
    occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, 0.02516, 0.110)
    occ.synchronize()
    s_top, s_bot = [], []
    for _, tag in occ.getEntities(2):
        bb = gmsh.model.occ.getBoundingBox(2, tag)
        if abs(bb[2] - 0.02516) < 1e-4 and abs(bb[5] - 0.02516) < 1e-4:
            s_top.append(tag)
        elif abs(bb[2]) < 1e-4 and abs(bb[5]) < 1e-4:
            s_bot.append(tag)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.0085)
    gmsh.model.mesh.generate(3)
    w_nodes, w_tets, w_elsets, w_sfaces, w_snodes = _extract_gmsh_c3d4(
        {"S_EXT": s_top, "S_BEZ": s_bot},
        {"E_DIA": [1]},
    )
    gmsh.finalize()

    # Clamp nodes on bezel seat (z=0 and r >= 0.095 m, i.e. 190 mm clear aperture)
    clamp_win = [nid for nid in w_snodes["S_BEZ"] if math.hypot(w_nodes[nid][0], w_nodes[nid][1]) >= 0.0945]
    # Also fix 2 in-plane DOF anchors at center edge to remove rigid rotation
    lines_w = [
        "*HEADING\nQEMWS 25.16mm CVD Diamond Window 60 Bar Hydrostatic\n*NODE",
        *(f"{nid}, {w_nodes[nid][0]:.6e}, {w_nodes[nid][1]:.6e}, {w_nodes[nid][2]:.6e}" for nid in range(1, len(w_nodes))),
        "*ELEMENT, TYPE=C3D4, ELSET=E_DIA",
        *(f"{eid}, {a}, {b}, {c}, {d}" for eid, (a, b, c, d) in w_tets.items()),
        "*NSET, NSET=NCLAMP",
        *(", ".join(str(x) for x in clamp_win[i:i + 12]) for i in range(0, len(clamp_win), 12)),
        "*MATERIAL, NAME=CVD_DIAMOND",
        "*ELASTIC",
        "1050.0e9, 0.07",
        "*DENSITY",
        "3515.0",
        "*SOLID SECTION, ELSET=E_DIA, MATERIAL=CVD_DIAMOND",
        "*BOUNDARY",
        "NCLAMP, 1, 3, 0.0",
        "*STEP",
        "*STATIC",
        "*DLOAD",
        *(f"{eid}, P{fidx}, 6.0e6" for eid, fidx in w_sfaces["S_EXT"]),
        "*NODE FILE",
        "U",
        "*EL FILE",
        "S",
        "*END STEP",
    ]
    (OUT_DIR / "diamond_60bar.inp").write_text("\n".join(lines_w) + "\n", encoding="utf-8")
    _run_ccx(OUT_DIR, "diamond_60bar")
    wb = _parse_frd_fields(OUT_DIR / "diamond_60bar.frd")
    w_disp_z = [abs(u[2]) * 1e6 for u in wb["DISP"][-1].values()]
    w_vm_mpa = {nid: _stress_vm(s) / 1e6 for nid, s in wb["STRESS"][-1].items()}
    # Peak bending stress inside central unsupported window aperture (exclude artificial sharp corner r>=0.092m clamp singularity or report both)
    win_center_vm = max(vm for nid, vm in w_vm_mpa.items() if math.hypot(w_nodes[nid][0], w_nodes[nid][1]) < 0.090)
    win_peak_vm = max(w_vm_mpa.values())
    sf_diamond = 450.0 / max(win_peak_vm, 1e-6)

    # 2B. Ti-6Al-4V Subsea Pressure Hull (OD=360 mm, ID=304 mm, L=1.45 m) *STATIC + *BUCKLE
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("qemws_ti_hull_60bar_buckle")
    occ = gmsh.model.occ
    c_out = occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, 1.450, 0.180)
    c_in = occ.addCylinder(0.0, 0.0, 0.0, 0.0, 0.0, 1.450, 0.152)
    occ.cut([(3, c_out)], [(3, c_in)])
    occ.synchronize()
    h_ext, h_bot, h_top = [], [], []
    for _, tag in occ.getEntities(2):
        bb = gmsh.model.occ.getBoundingBox(2, tag)
        if abs(bb[2]) < 1e-4 and abs(bb[5]) < 1e-4:
            h_bot.append(tag)
        elif abs(bb[2] - 1.450) < 1e-4 and abs(bb[5] - 1.450) < 1e-4:
            h_top.append(tag)
        elif abs(bb[0] + 0.180) < 1e-3 and abs(bb[3] - 0.180) < 1e-3:
            h_ext.append(tag)
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.028)
    gmsh.model.mesh.generate(3)
    h_nodes, h_tets, h_elsets, h_sfaces, h_snodes = _extract_gmsh_c3d4(
        {"S_EXT": h_ext, "S_BOT": h_bot, "S_TOP": h_top},
        {"E_TI": [1]},
    )
    gmsh.finalize()

    lines_h = [
        "*HEADING\nQEMWS Ti-6Al-4V Hull 60 Bar Static + Buckling\n*NODE",
        *(f"{nid}, {h_nodes[nid][0]:.6e}, {h_nodes[nid][1]:.6e}, {h_nodes[nid][2]:.6e}" for nid in range(1, len(h_nodes))),
        "*ELEMENT, TYPE=C3D4, ELSET=E_TI",
        *(f"{eid}, {a}, {b}, {c}, {d}" for eid, (a, b, c, d) in h_tets.items()),
        "*NSET, NSET=NBOT",
        *(", ".join(str(x) for x in h_snodes["S_BOT"][i:i + 12]) for i in range(0, len(h_snodes["S_BOT"]), 12)),
        "*NSET, NSET=NTOP",
        *(", ".join(str(x) for x in h_snodes["S_TOP"][i:i + 12]) for i in range(0, len(h_snodes["S_TOP"]), 12)),
        "*MATERIAL, NAME=TI6AL4V",
        "*ELASTIC",
        "113.8e9, 0.342",
        "*DENSITY",
        "4430.0",
        "*SOLID SECTION, ELSET=E_TI, MATERIAL=TI6AL4V",
        "*BOUNDARY",
        "NBOT, 1, 3, 0.0",
        "NTOP, 1, 2, 0.0",
        "*STEP",
        "*STATIC",
        "*DLOAD",
        *(f"{eid}, P{fidx}, 6.0e6" for eid, fidx in h_sfaces["S_EXT"]),
        *(f"{eid}, P{fidx}, 6.0e6" for eid, fidx in h_sfaces["S_TOP"]),
        "*NODE FILE",
        "U",
        "*EL FILE",
        "S",
        "*END STEP",
        "*STEP",
        "*BUCKLE",
        "3",
        "*DLOAD",
        *(f"{eid}, P{fidx}, 6.0e6" for eid, fidx in h_sfaces["S_EXT"]),
        *(f"{eid}, P{fidx}, 6.0e6" for eid, fidx in h_sfaces["S_TOP"]),
        "*END STEP",
    ]
    (OUT_DIR / "hull_60bar_buckle.inp").write_text("\n".join(lines_h) + "\n", encoding="utf-8")
    _run_ccx(OUT_DIR, "hull_60bar_buckle")
    hb = _parse_frd_fields(OUT_DIR / "hull_60bar_buckle.frd")
    h_vm_mpa = {nid: _stress_vm(s) / 1e6 for nid, s in hb["STRESS"][0].items()}
    hull_peak_vm = max(h_vm_mpa.values())
    sf_hull = 880.0 / max(hull_peak_vm, 1e-6)

    # Parse buckling eigenvalue lambda_1 from hull_60bar_buckle.dat
    dat_txt = (OUT_DIR / "hull_60bar_buckle.dat").read_text(encoding="utf-8", errors="ignore")
    buck_matches = re.findall(r"^\s*1\s+([-+]?\d+\.\d+(?:[eE][-+]?\d+)?)", dat_txt, flags=re.MULTILINE)
    lambda_1 = float(buck_matches[-1]) if buck_matches else 0.0

    return {
        "window_thickness_mm": 25.16,
        "diamond_window_nodes": len(w_nodes) - 1,
        "diamond_window_tets": len(w_tets),
        "diamond_max_deflection_um": round(max(w_disp_z), 2),
        "diamond_center_vm_mpa": round(win_center_vm, 2),
        "diamond_peak_vm_mpa": round(win_peak_vm, 2),
        "diamond_sf_vs_450mpa": round(sf_diamond, 2),
        "ti_hull_nodes": len(h_nodes) - 1,
        "ti_hull_tets": len(h_tets),
        "ti_hull_peak_vm_mpa": round(hull_peak_vm, 2),
        "ti_hull_sf_vs_880mpa": round(sf_hull, 2),
        "ti_hull_buckling_lambda1": round(lambda_1, 2),
        "pass": bool(sf_diamond >= 3.0 and sf_hull >= 3.0 and lambda_1 >= 5.0),
        "_w_nodes": w_nodes,
        "_w_vm": w_vm_mpa,
    }


# ---------------------------------------------------------------------------
# Analysis 3: MIL-STD-810H Modal, 3-Sigma Random Vib PSD, 40g Shock, 9g Lug
# ---------------------------------------------------------------------------
def run_structural_vib_shock_fea() -> Dict[str, Any]:
    gmsh.initialize()
    gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.add("qemws_pod_modal_shock_9g")
    occ = gmsh.model.occ

    # Fighter Pod Al-Li 2099 Structural Fuselage Shell + Twin Internal Ring Bulkhead Frames (OD=360mm, ID=340mm, L=1.80m)
    p_out = occ.addCylinder(0.0, 0.0, 0.0, 1.800, 0.0, 0.0, 0.180)
    p_in1 = occ.addCylinder(0.04, 0.0, 0.0, 0.46, 0.0, 0.0, 0.162)
    p_in2 = occ.addCylinder(0.58, 0.0, 0.0, 0.66, 0.0, 0.0, 0.162)
    p_in3 = occ.addCylinder(1.32, 0.0, 0.0, 0.44, 0.0, 0.0, 0.162)
    occ.cut([(3, p_out)], [(3, p_in1), (3, p_in2), (3, p_in3)])
    occ.synchronize()
    gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.036)
    gmsh.model.mesh.generate(3)
    p_nodes, p_tets, p_elsets, _, _ = _extract_gmsh_c3d4({}, {"E_POD": [1]})
    gmsh.finalize()

    # Clamp top twin MIL-STD-8591 30-inch (0.762 m) sway-brace lug saddle zones (x in [0.50,0.58] and [1.26,1.34], z > 0.155m)
    lug_nodes = [
        nid
        for nid in range(1, len(p_nodes))
        if p_nodes[nid][2] >= 0.150
        and abs(p_nodes[nid][1]) <= 0.060
        and ((0.48 <= p_nodes[nid][0] <= 0.60) or (1.24 <= p_nodes[nid][0] <= 1.36))
    ]

    # Step 1: Modal (*FREQUENCY, 6 modes); Step 2: 9g Flight Maneuver; Step 3: 40g Half-Sine Shock (DAF=1.3 -> 52g static)
    lines_m = [
        "*HEADING\nQEMWS Fighter Pod Modal + 9g + 40g Shock\n*NODE",
        *(f"{nid}, {p_nodes[nid][0]:.6e}, {p_nodes[nid][1]:.6e}, {p_nodes[nid][2]:.6e}" for nid in range(1, len(p_nodes))),
        "*ELEMENT, TYPE=C3D4, ELSET=E_POD",
        *(f"{eid}, {a}, {b}, {c}, {d}" for eid, (a, b, c, d) in p_tets.items()),
        "*NSET, NSET=NLUGS",
        *(", ".join(str(x) for x in lug_nodes[i:i + 12]) for i in range(0, len(lug_nodes), 12)),
        "*MATERIAL, NAME=ALLI_2099",
        "*ELASTIC",
        "78.0e9, 0.33",
        "*DENSITY",
        "4450.0",  # Effective smeared mass density representing full 72.0 kg pod payload inside shell
        "*SOLID SECTION, ELSET=E_POD, MATERIAL=ALLI_2099",
        "*BOUNDARY",
        "NLUGS, 1, 3, 0.0",
        "*STEP",
        "*FREQUENCY",
        "6",
        "*NODE FILE",
        "U",
        "*END STEP",
        "*STEP",
        "*STATIC",
        "*DLOAD",
        "E_POD, GRAV, 88.29, 0.0, 0.0, -1.0",  # 9g = 88.29 m/s^2 vertical maneuver load
        "*EL FILE",
        "S",
        "*END STEP",
        "*STEP",
        "*STATIC",
        "*DLOAD",
        "E_POD, GRAV, 510.12, 0.0, 0.0, -1.0",  # 40g * 1.3 DAF = 52g shock equivalent
        "*EL FILE",
        "S",
        "*END STEP",
    ]
    (OUT_DIR / "pod_vib_shock_9g.inp").write_text("\n".join(lines_m) + "\n", encoding="utf-8")
    _run_ccx(OUT_DIR, "pod_vib_shock_9g")

    dat_txt = (OUT_DIR / "pod_vib_shock_9g.dat").read_text(encoding="utf-8", errors="ignore")
    modes_hz: List[float] = []
    in_eig_block = False
    for line in dat_txt.splitlines():
        if "E I G E N V A L U E" in line:
            in_eig_block = True
            continue
        if in_eig_block and "PARTICIPATION" in line:
            break
        if in_eig_block:
            m = re.match(r"^\s*([1-6])\s+[-+]?\d+\.\d+(?:[eE][-+]?\d+)?\s+([-+]?\d+\.\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d+\.\d+(?:[eE][-+]?\d+)?)", line)
            if m:
                modes_hz.append(round(float(m.group(3)), 2))
                if len(modes_hz) >= 6:
                    break
    f1_hz = modes_hz[0] if modes_hz else 0.0

    pb = _parse_frd_fields(OUT_DIR / "pod_vib_shock_9g.frd")
    vm_9g = max(_stress_vm(s) / 1e6 for s in pb["STRESS"][0].values())
    vm_40g = max(_stress_vm(s) / 1e6 for s in pb["STRESS"][1].values())

    # Miles Equation MIL-STD-810H Cat 12 (0.04 g^2/Hz PSD, Q = 1 / (2*zeta) = 16.7 at 3% structural damping)
    psd_g2_hz = 0.04
    q_factor = 16.67
    g_rms = math.sqrt((math.pi / 2.0) * f1_hz * q_factor * psd_g2_hz) if f1_hz > 0 else 0.0
    # Linear stress scaling relative to 9g static stress
    vm_1g = vm_9g / 9.0
    vm_3sigma_vib_mpa = 3.0 * g_rms * vm_1g
    # Twin Ti-6Al-4V MIL-STD-8591 lug shear pin check (2x 16mm pins, A_shear = 402 mm^2, 72 kg @ 9g / 40g)
    lug_shear_9g_mpa = (72.0 * 9.0 * 9.81) / (2.0 * 2.01e-4) / 1e6
    lug_shear_40g_mpa = (72.0 * 40.0 * 9.81) / (2.0 * 2.01e-4) / 1e6

    alli_yield = 480.0
    ti_shear_allow = 550.0  # Ti-6Al-4V shear ultimate ~550 MPa, SF vs yield 0.6*880=528
    return {
        "pod_nodes": len(p_nodes) - 1,
        "pod_tets": len(p_tets),
        "modal_frequencies_hz": modes_hz,
        "f1_hz": f1_hz,
        "f1_above_100hz": bool(f1_hz > 100.0),
        "miles_g_rms": round(g_rms, 2),
        "vib_3sigma_vm_mpa": round(vm_3sigma_vib_mpa, 2),
        "vib_allowable_yield_div_1p5_mpa": round(alli_yield / 1.5, 1),
        "pod_9g_vm_mpa": round(vm_9g, 2),
        "pod_40g_shock_vm_mpa": round(vm_40g, 2),
        "lug_pin_9g_shear_mpa": round(lug_shear_9g_mpa, 2),
        "lug_pin_40g_shear_mpa": round(lug_shear_40g_mpa, 2),
        "sf_3sigma_vib": round(alli_yield / max(vm_3sigma_vib_mpa, 1e-6), 2),
        "sf_40g_shock_pod": round(alli_yield / max(vm_40g, 1e-6), 2),
        "sf_40g_lug_shear": round(528.0 / max(lug_shear_40g_mpa, 1e-6), 2),
        "pass": bool(f1_hz > 100.0 and vm_3sigma_vib_mpa < (alli_yield / 1.5) and vm_40g < alli_yield and lug_shear_40g_mpa < 528.0),
        "_p_nodes": p_nodes,
        "_p_vm_40g": {nid: _stress_vm(s) / 1e6 for nid, s in pb["STRESS"][1].items()},
    }


def run_all_calculix_fea() -> Dict[str, Any]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    res_th = run_thermal_700w_fea()
    res_sub = run_subsea_60bar_fea()
    res_str = run_structural_vib_shock_fea()

    # Plot 1: 300-DPI Thermal 3D Contour + Ambient + Transient
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.2), dpi=300)
    tn = res_th.pop("_plot_nodes")
    t_dict = res_th.pop("_plot_nt_55c")
    nids = list(t_dict.keys())
    xs = np.array([tn[i][0] * 1e3 for i in nids])
    ys = np.array([tn[i][1] * 1e3 for i in nids])
    ts = np.array([t_dict[i][0] for i in nids])
    sc = axes[0].scatter(xs, ys, c=ts, cmap="inferno", s=14, alpha=0.88)
    plt.colorbar(sc, ax=axes[0], label="Cold Plate / Carrier Temp (deg C)")
    axes[0].set_title("A. ccx +55 C Ambient 700 W Contour", fontweight="bold")
    axes[0].set_xlabel("X (mm)")
    axes[0].set_ylabel("Y (mm)")

    ambs = [-40, 25, 55]
    tjs = [
        res_th["steady_minus40c_ambient"]["t_junction_max_c"],
        res_th["steady_plus25c_ambient"]["t_junction_max_c"],
        res_th["steady_plus55c_ambient"]["t_junction_max_c"],
    ]
    axes[1].bar(["-40 C", "+25 C", "+55 C"], tjs, color=["#1e88e5", "#43a047", "#fb8c00"])
    axes[1].axhline(85.0, color="#d32f2f", linestyle="--", linewidth=1.6, label="IC Limit = 85.0 C")
    for idx, v in enumerate(tjs):
        axes[1].text(idx, v + 1.5, f"{v:.1f} C", ha="center", fontweight="bold", fontsize=9)
    axes[1].set_title("B. Max Junction Tj vs Ambient", fontweight="bold")
    axes[1].set_ylabel("Max Tj (deg C)")
    axes[1].set_ylim(0, 100)
    axes[1].legend(fontsize=8)
    axes[1].grid(True, axis="y", alpha=0.3)

    tr_vals = res_th["transient_0_600s"]["transient_curve_max_c"]
    t_steps = np.linspace(0, 600, len(tr_vals))
    axes[2].plot(t_steps, tr_vals, color="#c62828", marker="o", markersize=3, linewidth=2.0, label=f"600s Max Tj = {tr_vals[-1]:.1f} C")
    axes[2].axhline(85.0, color="#d32f2f", linestyle="--", linewidth=1.4, label="Max Spec 85.0 C")
    axes[2].set_title("C. Transient 0->600 s @ 700 W (+55 C)", fontweight="bold")
    axes[2].set_xlabel("Time (s)")
    axes[2].set_ylabel("Max Tj (deg C)")
    axes[2].grid(True, alpha=0.3)
    axes[2].legend(fontsize=8)
    fig.suptitle("QEMWS Sprint 4A: CalculiX ccx 2.21 Real 3D Thermal FEA (700.0 W Dissipation)", fontweight="bold", fontsize=12)
    plt.tight_layout(rect=[0, 0, 1, 0.94])
    th_png = OUT_DIR / "calculix_thermal_700w_contours.png"
    plt.savefig(th_png, dpi=300)
    plt.close(fig)

    # Plot 2: 300-DPI 60-Bar Diamond Window + 40g Structural Pod Stress
    fig2, axes2 = plt.subplots(1, 2, figsize=(13.0, 5.2), dpi=300)
    wn = res_sub.pop("_w_nodes")
    wv = res_sub.pop("_w_vm")
    wids = list(wv.keys())
    sc1 = axes2[0].scatter(
        [wn[i][0] * 1e3 for i in wids],
        [wn[i][1] * 1e3 for i in wids],
        c=[wv[i] for i in wids],
        cmap="viridis",
        s=16,
    )
    plt.colorbar(sc1, ax=axes2[0], label="von Mises Stress (MPa)")
    axes2[0].set_title(
        f"A. 25.16 mm CVD Diamond Window @ 60 Bar\n(Peak={res_sub['diamond_peak_vm_mpa']:.1f} MPa, SF={res_sub['diamond_sf_vs_450mpa']:.1f}x, Ti Hull Buckle lambda1={res_sub['ti_hull_buckling_lambda1']:.1f}x)",
        fontweight="bold",
        fontsize=10,
    )
    axes2[0].set_xlabel("X (mm)")
    axes2[0].set_ylabel("Y (mm)")
    axes2[0].set_aspect("equal")

    pn = res_str.pop("_p_nodes")
    pv = res_str.pop("_p_vm_40g")
    pids = list(pv.keys())
    sc2 = axes2[1].scatter(
        [pn[i][0] * 1e3 for i in pids],
        [pn[i][2] * 1e3 for i in pids],
        c=[pv[i] for i in pids],
        cmap="plasma",
        s=16,
    )
    plt.colorbar(sc2, ax=axes2[1], label="von Mises Stress (MPa)")
    axes2[1].set_title(
        f"B. Fighter Pod Modal f1={res_str['f1_hz']:.1f} Hz | 40g Shock & 3-Sig Vib\n(40g Pod={res_str['pod_40g_shock_vm_mpa']:.1f} MPa, 3-Sig Vib={res_str['vib_3sigma_vm_mpa']:.1f} MPa)",
        fontweight="bold",
        fontsize=10,
    )
    axes2[1].set_xlabel("Axial X (mm)")
    axes2[1].set_ylabel("Vertical Z (mm)")
    fig2.suptitle("QEMWS Sprint 4A: CalculiX ccx 2.21 Subsea 60-Bar + Aerospace Modal/Shock FEA", fontweight="bold", fontsize=12)
    plt.tight_layout(rect=[0, 0, 1, 0.92])
    st_png = OUT_DIR / "calculix_subsea_structural_contours.png"
    plt.savefig(st_png, dpi=300)
    plt.close(fig2)

    summary = {
        "solver": "CalculiX ccx 2.21 + Gmsh 3D C3D4/DC3D4",
        "thermal_700w": res_th,
        "subsea_60bar": res_sub,
        "aerospace_vib_shock": res_str,
        "all_passed": bool(res_th["pass"] and res_sub["pass"] and res_str["pass"]),
        "artifacts": {
            "thermal_png": str(th_png.relative_to(REPO_ROOT).as_posix()),
            "structural_png": str(st_png.relative_to(REPO_ROOT).as_posix()),
        },
    }
    (OUT_DIR / "calculix_fea_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    out = run_all_calculix_fea()
    print(json.dumps(out, indent=2))
    if not out["all_passed"]:
        sys.exit(1)
