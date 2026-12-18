"""Verification suite for QEMWS Parametric Solid B-Rep CAD assets."""

from __future__ import annotations

import json
from pathlib import Path

import trimesh

from cad_models import qemws_brep_cad as brep


CAD_DIR = Path(__file__).resolve().parent.parent / "cad_output"
EXPECTED_MODELS = [
    "QEMWS_Diamond_Hull_Pod",
    "QEMWS_Diamond_Hull_Pod_Cutaway",
    "QEMWS_Metamaterial_UnitCell",
    "QEMWS_Mobile_8x8_TEL",
    "QEMWS_Naval_Mast_Module",
    "QEMWS_Submarine_Periscope_Mast",
    "QEMWS_AEWC_Conformal_Array",
]


def test_cad_exports_exist_and_nonempty():
    manifest_path = CAD_DIR / "cad_manifest.json"
    assert manifest_path.exists(), "cad_manifest.json missing; run cad_models/qemws_brep_cad.py"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    for key in EXPECTED_MODELS:
        assert key in manifest
        step_p = CAD_DIR / "step" / f"{key}.step"
        glb_p = CAD_DIR / "glb" / f"{key}.glb"
        stl_p = CAD_DIR / "stl" / f"{key}.stl"
        obj_p = CAD_DIR / "obj" / f"{key}.obj"
        mtl_p = CAD_DIR / "obj" / f"{key}.mtl"
        svg_p = CAD_DIR / "drawings" / f"{key}_drawing.svg"

        for p in (step_p, glb_p, stl_p, obj_p, svg_p):
            assert p.exists() and p.stat().st_size > 1000, f"Missing or tiny artifact: {p}"
        assert mtl_p.exists() and mtl_p.stat().st_size > 200, f"Missing or tiny MTL: {mtl_p}"

        for rel_png in manifest[key]["renders"]:
            png_p = Path(__file__).resolve().parent.parent / rel_png
            assert png_p.exists() and png_p.stat().st_size > 20_000, f"Missing render: {png_p}"


def test_stl_and_glb_meshes_watertight_and_valid_bounds():
    import numpy as np

    for key in EXPECTED_MODELS:
        stl_p = CAD_DIR / "stl" / f"{key}.stl"
        mesh = trimesh.load(str(stl_p), force="mesh", process=True)
        assert isinstance(mesh, trimesh.Trimesh)
        assert len(mesh.faces) > 100
        assert mesh.is_watertight, f"{key} unified STL is not watertight!"
        assert mesh.volume > 0.0, f"{key} unified STL has non-positive volume!"
        dims = mesh.bounds[1] - mesh.bounds[0]
        assert all(d > 5.0 for d in dims)

        glb_p = CAD_DIR / "glb" / f"{key}.glb"
        scene = trimesh.load(str(glb_p))
        assert isinstance(scene, trimesh.Scene)
        assert len(scene.geometry) >= 7
        for part_name, geom in scene.geometry.items():
            assert geom.is_watertight, f"{key}:{part_name} in GLB is not watertight!"
            assert geom.volume > 0.0, f"{key}:{part_name} has non-positive volume!"

        if key in ("QEMWS_Diamond_Hull_Pod", "QEMWS_Diamond_Hull_Pod_Cutaway"):
            for part_name, geom in scene.geometry.items():
                kl = part_name.lower()
                if any(t in kl for t in ("hull", "shell", "radome", "flange", "bolt", "lug", "pipe", "rail", "bulkhead", "boattail")):
                    continue
                verts = geom.vertices
                mask = (verts[:, 0] >= 10.0) & (verts[:, 0] <= 1350.0)
                if mask.any():
                    max_r = float(np.sqrt(verts[mask, 1] ** 2 + verts[mask, 2] ** 2).max())
                    assert max_r <= 174.5, f"{key}:{part_name} pierces pod inner wall (R={max_r:.2f} > 174.5 mm)"


def test_tel_grounded_at_z_zero_and_pod_envelope():
    tel_stl = trimesh.load(str(CAD_DIR / "stl" / "QEMWS_Mobile_8x8_TEL.stl"), force="mesh")
    assert abs(float(tel_stl.bounds[0][2])) < 0.5, "8x8 TEL tires/outriggers must touch Z=0 ground plane"

    pod_stl = trimesh.load(str(CAD_DIR / "stl" / "QEMWS_Diamond_Hull_Pod.stl"), force="mesh")
    dims = pod_stl.bounds[1] - pod_stl.bounds[0]
    assert 1790.0 <= float(dims[0]) <= 1850.0  # ~1800 mm nominal length + aft connectors
    assert float(dims[1]) >= 355.0

    # Verify all 7 manifest entries report < 0.09% B-Rep-to-mesh delta
    manifest = json.loads((CAD_DIR / "cad_manifest.json").read_text(encoding="utf-8"))
    for key in EXPECTED_MODELS:
        assert manifest[key]["combined_watertight"] is True
        assert float(manifest[key]["volume_agreement_err_pct"]) < 0.09


def test_brep_part_constructors_produce_watertight_solids():
    # Fast B-Rep sanity check directly via OpenCASCADE builders for UnitCell, SubMast & AEWC
    for fn in (
        brep.build_metamaterial_unit_cell,
        brep.build_submarine_periscope_mast,
        brep.build_aewc_conformal_array,
    ):
        parts = fn()
        assert len(parts) >= 7
        for ps in parts:
            assert ps.shape.volume > 0.0
            m = brep._tessellate_part(ps)
            assert m.is_watertight, f"Subpart {ps.name} failed watertight check"
