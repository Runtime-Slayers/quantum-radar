"""Stage S5: 3D Gmsh Tetrahedral FEM Steady-State Thermal Solver & Resistance Network.

Solves 3D steady-state heat conduction -div(k * grad T) = q''' on a real Gmsh
tetrahedral mesh of the OFHC Copper micro-channel cold-plate (280 x 200 x 16 mm)
with spatially localized Neumann heat-flux footprints for all 5 major thermal loads
(totaling 700.0 W conservative thermal dissipation) using scipy.sparse.linalg.spsolve,
plus multi-node junction-to-ambient thermal resistance verification across
T_amb in [-40 C, +55 C].
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List

import gmsh
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import spsolve


STAGE_DIR = Path(__file__).resolve().parent

# Localized component footprints on 280 x 200 mm cold plate (sum = 700.0 W conservative thermal load)
THERMAL_SOURCES: Dict[str, Dict[str, float | tuple]] = {
    "RFSoC_ZU49DR": {
        "power_w": 115.0,
        "r_jc_c_per_w": 0.08,
        "r_tim_c_per_w": 0.04,
        "footprint_m": (0.020, 0.064, 0.078, 0.122),
    },
    "GaN_PA_Array_16ch": {
        "power_w": 224.0,
        "r_jc_c_per_w": 0.055,
        "r_tim_c_per_w": 0.025,
        "footprint_m": (0.140, 0.260, 0.015, 0.095),
    },
    "Optical_Pump_532nm_Waste": {
        "power_w": 140.0,
        "r_jc_c_per_w": 0.07,
        "r_tim_c_per_w": 0.035,
        "footprint_m": (0.150, 0.225, 0.115, 0.180),
    },
    "Vicor_DCDC_Bricks": {
        "power_w": 70.0,
        "r_jc_c_per_w": 0.07,
        "r_tim_c_per_w": 0.03,
        "footprint_m": (0.020, 0.112, 0.015, 0.060),
    },
    "Aux_LNA_Mix_Helm_Cool": {
        "power_w": 151.0,
        "r_jc_c_per_w": 0.05,
        "r_tim_c_per_w": 0.03,
        "footprint_m": (0.020, 0.120, 0.130, 0.190),
    },
}


def solve_3d_coldplate_fem_gmsh(
    total_heat_w: float = 700.0,
    coolant_temp_c: float = 60.0,
    h_conv_w_m2k: float = 5500.0,
) -> Dict[str, object]:
    """Build 3D tetrahedral mesh in Gmsh and solve -div(k grad T) = 0 with localized footprints.

    Domain: OFHC Copper C11000 micro-channel liquid cold plate (L=280 mm, W=200 mm, H=16 mm, k = 385 W/(m*K)).
    Localized Neumann heat fluxes applied over each subsystem's real top-face footprint (Z = 16 mm);
    convective 50/50 EGW liquid-cooling Robin BC (h=5500 W/m^2K) applied on bottom channel face (Z = 0 mm).
    """
    lx, ly, lz = 0.280, 0.200, 0.016
    k_cu = 385.0  # W/(m*K) OFHC Copper C11000

    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.model.add("qemws_coldplate")
        gmsh.model.occ.addBox(0.0, 0.0, 0.0, lx, ly, lz)
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.CharacteristicLengthMin", 0.006)
        gmsh.option.setNumber("Mesh.CharacteristicLengthMax", 0.010)
        gmsh.model.mesh.generate(3)

        node_tags, coords_flat, _ = gmsh.model.mesh.getNodes()
        coords = coords_flat.reshape(-1, 3)
        tag_to_idx = {int(t): i for i, t in enumerate(node_tags)}
        n_nodes = len(node_tags)

        elem_types, _, elem_node_tags = gmsh.model.mesh.getElements(dim=3)
        tet_nodes = None
        for etype, enodes in zip(elem_types, elem_node_tags, strict=True):
            if etype == 4:
                tet_nodes = np.vectorize(tag_to_idx.__getitem__)(enodes.reshape(-1, 4))
                break
        if tet_nodes is None or len(tet_nodes) < 200:
            raise RuntimeError("Gmsh failed to generate 3D tetrahedral elements.")

        surf_types, _, surf_node_tags = gmsh.model.mesh.getElements(dim=2)
        tri_nodes = None
        for stype, snodes in zip(surf_types, surf_node_tags, strict=True):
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

    j_mat = np.stack([p1 - p0, p2 - p0, p3 - p0], axis=2)
    vols = np.abs(np.linalg.det(j_mat)) / 6.0
    grad_ref = np.array([[-1.0, -1.0, -1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    j_inv_t = np.linalg.inv(j_mat).transpose(0, 2, 1)
    grads = np.einsum("eij,nj->eni", j_inv_t, grad_ref)
    k_loc = k_cu * vols[:, None, None] * np.einsum("eik,ejk->eij", grads, grads)

    for a in range(4):
        for b in range(4):
            rows.extend(tet_nodes[:, a].tolist())
            cols.extend(tet_nodes[:, b].tolist())
            vals.extend(k_loc[:, a, b].tolist())

    tri_coords = coords[tri_nodes]
    xm = tri_coords[:, :, 0].mean(axis=1)
    ym = tri_coords[:, :, 1].mean(axis=1)
    zm = tri_coords[:, :, 2].mean(axis=1)
    v_a = tri_coords[:, 1] - tri_coords[:, 0]
    v_b = tri_coords[:, 2] - tri_coords[:, 0]
    tri_areas = 0.5 * np.linalg.norm(np.cross(v_a, v_b), axis=1)

    top_mask = np.abs(zm - lz) < 1e-5
    bot_mask = np.abs(zm - 0.0) < 1e-5

    base_sum = sum(float(s["power_w"]) for s in THERMAL_SOURCES.values())
    scale = total_heat_w / base_sum

    for name, src in THERMAL_SOURCES.items():
        x0, x1, y0, y1 = src["footprint_m"]  # type: ignore[misc]
        pmask = top_mask & (xm >= x0) & (xm <= x1) & (ym >= y0) & (ym <= y1)
        patch_area = float(np.sum(tri_areas[pmask]))
        assert patch_area > 0.0, f"Thermal patch {name} captured zero top triangles"
        q_flux = (float(src["power_w"]) * scale) / patch_area
        for idx_t in np.where(pmask)[0]:
            f_tri = q_flux * tri_areas[idx_t] / 3.0
            for a in range(3):
                rhs[tri_nodes[idx_t, a]] += f_tri

    for idx_b in np.where(bot_mask)[0]:
        area = tri_areas[idx_b]
        f_tri = h_conv_w_m2k * coolant_temp_c * area / 3.0
        for a in range(3):
            rhs[tri_nodes[idx_b, a]] += f_tri
            for b in range(3):
                rows.append(int(tri_nodes[idx_b, a]))
                cols.append(int(tri_nodes[idx_b, b]))
                vals.append(h_conv_w_m2k * area * (2.0 if a == b else 1.0) / 12.0)

    k_sparse = sparse.coo_matrix((vals, (rows, cols)), shape=(n_nodes, n_nodes)).tocsr()
    temp_field = spsolve(k_sparse, rhs)

    footprint_plate_temps: Dict[str, float] = {}
    for name, src in THERMAL_SOURCES.items():
        x0, x1, y0, y1 = src["footprint_m"]  # type: ignore[misc]
        nmask = (coords[:, 2] > lz - 1e-5) & (coords[:, 0] >= x0) & (coords[:, 0] <= x1) & (coords[:, 1] >= y0) & (coords[:, 1] <= y1)
        footprint_plate_temps[name] = float(np.mean(temp_field[nmask]))

    return {
        "n_nodes": int(n_nodes),
        "n_tetrahedra": int(len(tet_nodes)),
        "coldplate_min_temp_c": float(np.min(temp_field)),
        "coldplate_mean_top_temp_c": float(np.mean(temp_field[coords[:, 2] > lz - 1e-5])),
        "coldplate_max_temp_c": float(np.max(temp_field)),
        "footprint_plate_temps_c": footprint_plate_temps,
        "coolant_temp_c": coolant_temp_c,
        "heat_load_w": total_heat_w,
    }


def evaluate_junction_temperatures(
    ambient_temp_c: float = 55.0,
    total_load_w: float = 700.0,
) -> Dict[str, object]:
    """Compute localized 3D FEM cold-plate temps and all IC junction temperatures."""
    coolant_temp_c = ambient_temp_c + (total_load_w / 140.0)
    fem = solve_3d_coldplate_fem_gmsh(total_heat_w=total_load_w, coolant_temp_c=coolant_temp_c)
    fp_temps: Dict[str, float] = fem["footprint_plate_temps_c"]  # type: ignore[assignment]
    base_sum = sum(float(s["power_w"]) for s in THERMAL_SOURCES.values())
    scale = total_load_w / base_sum

    ic_temps: Dict[str, Dict[str, float]] = {}
    max_tj = -999.0
    for name, src in THERMAL_SOURCES.items():
        p_w = float(src["power_w"]) * scale
        t_local_plate = fp_temps[name]
        r_total = float(src["r_jc_c_per_w"]) + float(src["r_tim_c_per_w"])
        tj = t_local_plate + p_w * r_total
        max_tj = max(max_tj, tj)
        ic_temps[name] = {
            "power_w": round(p_w, 3),
            "local_plate_temp_c": round(t_local_plate, 3),
            "case_temp_c": round(t_local_plate + p_w * float(src["r_tim_c_per_w"]), 3),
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
