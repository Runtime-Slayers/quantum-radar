"""QEMWS Blender 3.x / 4.x PBR Studio Scene Builder & B-Rep Importer (Z-Up).

Usage inside Blender:
    blender --background --python cad_models/qemws_blender_script.py -- --assembly pod_cutaway

Imports the verified B-Rep Wavefront OBJ/MTL or GLB assets exported by
``cad_models/qemws_brep_cad.py`` directly into a native Z-up studio scene
with Cycles/EEVEE PBR shaders, 3-point key/fill/rim lighting, and ground plane.
"""

from __future__ import annotations

import sys
from pathlib import Path

try:
    import bpy
except ImportError:
    print("This script runs inside Blender: blender -b -P cad_models/qemws_blender_script.py")
    bpy = None


REPO_ROOT = Path(__file__).resolve().parent.parent
CAD_OUTPUT_DIR = REPO_ROOT / "cad_output"

ASSEMBLIES = {
    "pod": ("QEMWS_Diamond_Hull_Pod", (2.4, -2.2, 1.3), (0.9, 0.0, 0.0)),
    "pod_cutaway": ("QEMWS_Diamond_Hull_Pod_Cutaway", (1.6, -2.5, 1.15), (0.9, 0.0, 0.0)),
    "unit_cell": ("QEMWS_Metamaterial_UnitCell", (0.08, -0.09, 0.075), (0.0, 0.0, 0.005)),
    "tel": ("QEMWS_Mobile_8x8_TEL", (16.5, -17.5, 7.8), (6.2, 0.0, 1.8)),
    "mast": ("QEMWS_Naval_Mast_Module", (6.2, -6.5, 4.2), (0.0, 0.0, 2.2)),
}


def _set_principled_socket(bsdf, names, value):
    for n in names:
        sock = bsdf.inputs.get(n)
        if sock is not None:
            sock.default_value = value
            return


def _upgrade_material_pbr(mat) -> None:
    if not mat or not mat.use_nodes:
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return
    name = mat.name
    if "Diamond" in name:
        _set_principled_socket(bsdf, ["Base Color"], (0.28, 0.88, 0.84, 1.0))
        _set_principled_socket(bsdf, ["Roughness"], 0.08)
        _set_principled_socket(bsdf, ["Transmission Weight", "Transmission"], 0.65)
        _set_principled_socket(bsdf, ["IOR"], 2.417)  # Real CVD diamond refractive index!
    elif "Copper" in name:
        _set_principled_socket(bsdf, ["Base Color"], (0.88, 0.48, 0.24, 1.0))
        _set_principled_socket(bsdf, ["Metallic"], 0.96)
        _set_principled_socket(bsdf, ["Roughness"], 0.20)
    elif "Gold" in name:
        _set_principled_socket(bsdf, ["Base Color"], (0.94, 0.75, 0.22, 1.0))
        _set_principled_socket(bsdf, ["Metallic"], 0.96)
        _set_principled_socket(bsdf, ["Roughness"], 0.18)
    elif "Photonic" in name or "Laser" in name:
        _set_principled_socket(bsdf, ["Emission Color", "Emission"], (0.15, 0.85, 0.95, 1.0))
        _set_principled_socket(bsdf, ["Emission Strength"], 2.5)


def build_blender_scene(assembly_key: str = "pod_cutaway", render_out: str | None = None) -> None:
    if bpy is None:
        return

    stem, cam_loc, target = ASSEMBLIES.get(assembly_key, ASSEMBLIES["pod_cutaway"])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Import verified B-Rep GLB or OBJ (Z-up: millimeter -> meter scaling 0.001)
    glb_path = CAD_OUTPUT_DIR / "glb" / f"{stem}.glb"
    obj_path = CAD_OUTPUT_DIR / "obj" / f"{stem}.obj"

    if glb_path.exists():
        bpy.ops.import_scene.gltf(filepath=str(glb_path))
        for obj in bpy.context.selected_objects:
            obj.scale = (0.001, 0.001, 0.001)
    elif obj_path.exists():
        if hasattr(bpy.ops.wm, "obj_import"):
            bpy.ops.wm.obj_import(filepath=str(obj_path), forward_axis="Y", up_axis="Z")
        else:
            bpy.ops.import_scene.obj(filepath=str(obj_path), axis_forward="Y", axis_up="Z")
        for obj in bpy.context.selected_objects:
            obj.scale = (0.001, 0.001, 0.001)
    else:
        raise FileNotFoundError(
            f"B-Rep exports missing for {stem}. Run `python cad_models/qemws_brep_cad.py` first."
        )

    for mat in bpy.data.materials:
        _upgrade_material_pbr(mat)

    # World dark aerospace studio background
    world = bpy.data.worlds.new("QEMWS_Studio")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.025, 0.038, 0.065, 1.0)
        bg.inputs[1].default_value = 0.7

    # 3-Point Aerospace Studio Lighting
    for l_name, l_loc, energy, color in [
        ("Key_Light", (cam_loc[0] * 1.4, cam_loc[1] * 0.6, cam_loc[2] * 2.2), 1200.0, (1.0, 0.98, 0.95)),
        ("Fill_Light", (-cam_loc[0] * 1.1, cam_loc[1] * 1.3, cam_loc[2] * 1.1), 450.0, (0.65, 0.82, 1.0)),
        ("Rim_Light", (-cam_loc[0] * 1.5, -cam_loc[1] * 1.2, cam_loc[2] * 1.5), 700.0, (0.35, 0.90, 0.98)),
    ]:
        ldata = bpy.data.lights.new(name=l_name, type="AREA")
        ldata.energy = energy
        ldata.color = color
        lobj = bpy.data.objects.new(l_name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = l_loc

    # Camera + Track-To Constraint
    cam_data = bpy.data.cameras.new("QEMWS_Camera")
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new("QEMWS_Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = cam_loc
    scene.camera = cam_obj

    tgt_empty = bpy.data.objects.new("Camera_Target", None)
    bpy.context.collection.objects.link(tgt_empty)
    tgt_empty.location = target
    cns = cam_obj.constraints.new(type="TRACK_TO")
    cns.target = tgt_empty
    cns.track_axis = "TRACK_NEGATIVE_Z"
    cns.up_axis = "UP_Y"

    if render_out:
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 96
        scene.render.resolution_x = 1920
        scene.render.resolution_y = 1080
        scene.render.filepath = str(render_out)
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    asm = "pod_cutaway"
    out = None
    if "--assembly" in argv:
        asm = argv[argv.index("--assembly") + 1]
    if "--render" in argv:
        out = argv[argv.index("--render") + 1]
    build_blender_scene(asm, out)
