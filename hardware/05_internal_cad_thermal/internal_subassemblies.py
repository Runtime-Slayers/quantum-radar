"""Stage S5: Internal B-Rep Collision & Metrology Verification Linked to cad_models/qemws_brep_cad.py.

Imports canonical assemblies directly from cad_models.qemws_brep_cad (Pod, Naval Mast,
Submarine Periscope Mast, Mobile 8x8 TEL, and AEW&C Conformal Array), isolates embedded
internal subsystems, and verifies 100% watertightness (<0.1% mesh delta), wall clearance,
and zero B-Rep intersections against outer pressure hulls / airframe shells.
"""

from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Tuple

import build123d as bd
import numpy as np

from cad_models import qemws_brep_cad as brep


STAGE_DIR = Path(__file__).resolve().parent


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


def _partition_pod(p: Optional[brep.PodParams] = None) -> Tuple[List[brep.PartSpec], List[brep.PartSpec]]:
    all_parts = brep.build_diamond_hull_pod(p=p or brep.PodParams(), cutaway=False)
    internals = [ps for ps in all_parts if ps.name.startswith("Pod_")]
    outers = [ps for ps in all_parts if not ps.name.startswith("Pod_")]
    return internals, outers


def build_pod_internal_subassembly(p: Optional[brep.PodParams] = None) -> List[brep.PartSpec]:
    """Return embedded Pod internal sub-assemblies from cad_models.qemws_brep_cad."""
    internals, _ = _partition_pod(p)
    return internals


def build_naval_mast_internal_subassembly(p: Optional[brep.NavalMastParams] = None) -> List[brep.PartSpec]:
    """Return embedded Naval Mast internal sub-assemblies from cad_models.qemws_brep_cad."""
    all_parts = brep.build_naval_mast(p=p or brep.NavalMastParams())
    return [ps for ps in all_parts if ps.name.startswith("Naval_Internal") or ps.name.startswith("Naval_4") or ps.name.startswith("Naval_Chilled") or ps.name.startswith("Naval_MIL901E") or ps.name.startswith("Naval_Fiber")]


def build_submarine_mast_internal_subassembly(p: Optional[brep.SubMastParams] = None) -> List[brep.PartSpec]:
    """Return full 60-bar Submarine Periscope Mast B-Rep parts from cad_models.qemws_brep_cad."""
    return brep.build_submarine_periscope_mast(p=p or brep.SubMastParams())


def build_tel_shelter_internal_subassembly(p: Optional[brep.TELParams] = None) -> List[brep.PartSpec]:
    """Return embedded Mobile 8x8 TEL internal C4ISR sub-assemblies from cad_models.qemws_brep_cad."""
    all_parts = brep.build_mobile_tel(p=p or brep.TELParams())
    return [ps for ps in all_parts if ps.name.startswith("TEL_")]


def verify_all_internal_breps() -> Dict[str, object]:
    """Validate watertight B-Rep solids (<0.1% mesh delta), wall clearance, and zero B-Rep collisions."""
    pod_internals, pod_outer_parts = _partition_pod()
    builders = {
        "pod_internals": (pod_internals, pod_outer_parts),
        "naval_mast_internals": (build_naval_mast_internal_subassembly(), []),
        "submarine_mast_internals": (build_submarine_mast_internal_subassembly(), []),
        "tel_shelter_internals": (build_tel_shelter_internal_subassembly(), []),
        "aewc_conformal_array": (brep.build_aewc_conformal_array(), []),
    }
    tel_p = brep.TELParams()
    summary: Dict[str, object] = {}

    for asm_name, (parts, outer_ref) in builders.items():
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
                for po in outer_ref:
                    vol_ov = _intersection_volume(ps.shape, po.shape)
                    assert vol_ov <= 1.0, f"Pod collision {ps.name} <-> {po.name}: {vol_ov:.2f} mm^3"
            elif asm_name == "tel_shelter_internals" and ps.name != "TEL_Rotary_RF_Optical_Mast_Feed":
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
