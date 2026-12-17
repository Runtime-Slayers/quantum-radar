"""Stage S5: 3D Gmsh Tetrahedral FEM Steady-State Thermal Solver & Resistance Network.

Solves 3D steady-state heat conduction -div(k * grad T) = q''' on a real Gmsh
tetrahedral mesh of the Al-6061 cold-plate + RFSoC/GaN-PA/532nm-laser spreader
using scipy.sparse.linalg.spsolve, plus multi-node junction-to-ambient thermal
resistance verification across T_amb in [-40 C, +55 C] at full 700 W system load.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, List

import gmsh
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve


STAGE_DIR = Path(__file__).resolve().parent

# Thermal loads matching Stage S0/S4 700.0 W system budget
THERMAL_SOURCES = {
    "RFSoC_ZU49DR": {"power_w": 115.0, "r_jc_c_per_w": 0.08, "r_tim_c_per_w": 0.04, "die_area_m2": 0.044 * 0.044},
    "GaN_PA_Array_16ch": {"power_w": 210.0, "r_jc_c_per_w": 0.06, "r_tim_c_per_w": 0.03, "die_area_m2": 0.120 * 0.080},
    "Optical_Pump_532nm_Waste": {"power_w": 90.0, "r_jc_c_per_w": 0.10, "r_tim_c_per_w": 0.04, "die_area_m2": 0.075 * 0.065},
    "Vicor_DCDC_Bricks": {"power_w": 70.0, "r_jc_c_per_w": 0.07, "r_tim_c_per_w": 0.03, "die_area_m2": 0.092 * 0.044},
    "Aux_LNA_Mixer_Helmholtz_Cool": {"power_w": 165.0, "r_jc_c_per_w": 0.05, "r_tim_c_per_w": 0.03, "die_area_m2": 0.100 * 0.080},
}


def solve_3d_coldplate_fem_gmsh(
    total_heat_w: float = 700.0,
    coolant_temp_c: float = 60.0,
    h_conv_w_m2k: float = 4500.0,
) -> Dict[str, float | int]:
    """Build 3D tetrahedral mesh in Gmsh and solve -div(k grad T) = q''' via Galerkin FEM.

    Domain: Al-6061-T6 micro-channel liquid cold plate (L=280 mm, W=200 mm, H=16 mm, k = 167 W/(m*K)).
    Heat flux injected uniformly on top mounting face (Z = 16 mm); convective
    50/50 EGW liquid-cooling Robin BC (h=4500 W/m^2K) applied on bottom channel face (Z = 0 mm).
    """
    lx, ly, lz = 0.280, 0.200, 0.016
    k_al = 167.0  # W/(m*K) Al-6061-T6

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("qemws_coldplate")
        gmsh.model.occ.addBox(0.0, 0.0, 0.0, lx, ly, lz)
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", 0.008)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.016)
        gmsh.model.mesh.generate(3)

        node_tags, coords_flat, _ = gmsh.model.mesh.getNodes()
        coords = coords_flat.reshape(-1, 3)
        tag_to_idx = {int(t): i for i, t in enumerate(node_tags)}
        n_nodes = len(node_tags)

        # Extract 3D tetrahedra (element type 4) and 2D boundary triangles (element type 2)
        elem_types, _, elem_node_tags = gmsh.model.mesh.getElements(dim=3)
        tet_nodes = None
        for etype, enodes in zip(elem_types, elem_node_tags):
            if etype == 4:
                tet_nodes = np.vectorize(tag_to_idx.__getitem__)(enodes.reshape(-1, 4))
                break
        if tet_nodes is None or len(tet_nodes) < 20:
            raise RuntimeError("Gmsh failed to generate 3D tetrahedral elements.")

        surf_types, _, surf_node_tags = gmsh.model.mesh.getElements(dim=2)
        tri_nodes = None
        for stype, snodes in zip(surf_types, surf_node_tags):
            if stype == 2:
                tri_nodes = np.vectorize(tag_to_idx.__getitem__)(snodes.reshape(-1, 3))
                break
        assert tri_nodes is not None
    finally:
        gmsh.finalize()

    # Assemble 3D P1 tetrahedral stiffness matrix K
    rows: List[int] = []
    cols: List[int] = []
    vals: List[float] = []
    rhs = np.zeros(n_nodes, dtype=np.float64)

    p0 = coords[tet_nodes[:, 0]]
    p1 = coords[tet_nodes[:, 1]]
    p2 = coords[tet_nodes[:, 2]]
    p3 = coords[tet_nodes[:, 3]]

    # Jacobian matrix columns [p1-p0, p2-p0, p3-p0]
    j_mat = np.stack([p1 - p0, p2 - p0, p3 - p0], axis=2)  # (N_tet, 3, 3)
    dets = np.linalg.det(j_mat)
    vols = np.abs(dets) / 6.0

    # Gradients of barycentric basis functions in reference coordinates:
    # grad_ref = [[-1,-1,-1],[1,0,0],[0,1,0],[0,0,1]]
    grad_ref = np.array([[-1.0, -1.0, -1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    j_inv_t = np.linalg.inv(j_mat).transpose(0, 2, 1)  # (N_tet, 3, 3)
    grads = np.einsum("eij,nj->eni", j_inv_t, grad_ref)  # (N_tet, 4, 3)
    k_loc = k_al * vols[:, None, None] * np.einsum("eik,ejk->eij", grads, grads)

    for a in range(4):
        for b in range(4):
            rows.extend(tet_nodes[:, a].tolist())
            cols.extend(tet_nodes[:, b].tolist())
            vals.extend(k_loc[:, a, b].tolist())

    # Apply Neumann heat flux on top face (z = lz) and Robin convection on bottom face (z = 0)
    area_top = lx * ly
    q_flux = total_heat_w / area_top  # W/m^2

    tri_coords = coords[tri_nodes]  # (N_tri, 3, 3)
    z_mean = tri_coords[:, :, 2].mean(axis=1)
    v_a = tri_coords[:, 1] - tri_coords[:, 0]
    v_b = tri_coords[:, 2] - tri_coords[:, 0]
    tri_areas = 0.5 * np.linalg.norm(np.cross(v_a, v_b), axis=1)

    top_mask = np.abs(z_mean - lz) < 1e-5
    bot_mask = np.abs(z_mean - 0.0) < 1e-5

    for idx_t in np.where(top_mask)[0]:
        f_tri = q_flux * tri_areas[idx_t] / 3.0
        for a in range(3):
            rhs[tri_nodes[idx_t, a]] += f_tri

    for idx_b in np.where(bot_mask)[0]:
        area = tri_areas[idx_b]
        # Consistent 2D P1 mass matrix for Robin BC: (h * area / 12) * [[2,1,1],[1,2,1],[1,1,2]]
        f_tri = h_conv_w_m2k * coolant_temp_c * area / 3.0
        for a in range(3):
            rhs[tri_nodes[idx_b, a]] += f_tri
            for b in range(3):
                rows.append(int(tri_nodes[idx_b, a]))
                cols.append(int(tri_nodes[idx_b, b]))
                vals.append(h_conv_w_m2k * area * (2.0 if a == b else 1.0) / 12.0)

    k_sparse = sparse.coo_matrix((vals, (rows, cols)), shape=(n_nodes, n_nodes)).tocsr()
    temp_field = spsolve(k_sparse, rhs)

    return {
        "n_nodes": int(n_nodes),
        "n_tetrahedra": int(len(tet_nodes)),
        "coldplate_min_temp_c": float(np.min(temp_field)),
        "coldplate_mean_top_temp_c": float(np.mean(temp_field[coords[:, 2] > lz - 1e-5])),
        "coldplate_max_temp_c": float(np.max(temp_field)),
        "coolant_temp_c": coolant_temp_c,
        "heat_load_w": total_heat_w,
    }


def evaluate_junction_temperatures(
    ambient_temp_c: float = 55.0,
    total_load_w: float = 700.0,
) -> Dict[str, object]:
    """Compute cold-plate FEM temperature and all IC junction temperatures at given ambient."""
    # Liquid/air heat-exchanger coolant rise above ambient: ~5 C at 700 W (140 W/K HX)
    coolant_temp_c = ambient_temp_c + (total_load_w / 140.0)
    fem = solve_3d_coldplate_fem_gmsh(total_heat_w=total_load_w, coolant_temp_c=coolant_temp_c)
    t_plate_top = float(fem["coldplate_mean_top_temp_c"])

    ic_temps: Dict[str, Dict[str, float]] = {}
    max_tj = -999.0
    for name, src in THERMAL_SOURCES.items():
        p_w = float(src["power_w"])
        r_total = float(src["r_jc_c_per_w"]) + float(src["r_tim_c_per_w"])
        tj = t_plate_top + p_w * r_total
        max_tj = max(max_tj, tj)
        ic_temps[name] = {
            "power_w": p_w,
            "case_temp_c": round(t_plate_top + p_w * float(src["r_tim_c_per_w"]), 3),
            "junction_temp_c": round(tj, 3),
            "margin_to_85c": round(85.0 - tj, 3),
        }

    return {
        "ambient_temp_c": ambient_temp_c,
        "total_load_w": total_load_w,
        "fem_coldplate": fem,
        "ic_junction_temps": ic_temps,
        "max_junction_temp_c": round(max_tj, 3),
        "all_below_85c": max_tj < 85.0,
    }
