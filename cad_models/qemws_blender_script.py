"""
QEMWS Blender Script - Run directly in Blender
Quantum-Enhanced Metamaterial Wave System 3D Model

HOW TO USE:
1. Open Blender
2. Go to Scripting workspace (top menu)
3. Click "New" to create a new script
4. Paste this entire file
5. Click "Run Script" (▶ button)

The complete QEMWS system will be generated with:
- Materials and colors
- Proper hierarchy
- Ready for rendering

OUR UNIQUE INNOVATION:
- Traditional radar: Shows BLIPS (dots)
- QEMWS: Shows ACTUAL SHAPE via quantum photon interaction
- DefenseNet AI: Predicts strategy from shape recognition
"""

import bpy
import bmesh
import math
from mathutils import Vector, Matrix


def clear_scene():
    """Clear existing mesh objects"""
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def create_material(name, color, metallic=0.5, roughness=0.3, emission=0):
    """Create a material with given properties"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    principled = nodes.get("Principled BSDF")
    
    if principled:
        principled.inputs["Base Color"].default_value = (*color, 1.0)
        principled.inputs["Metallic"].default_value = metallic
        principled.inputs["Roughness"].default_value = roughness
        if emission > 0:
            principled.inputs["Emission Strength"].default_value = emission
            principled.inputs["Emission Color"].default_value = (*color, 1.0)
    
    return mat


def create_box(name, size, location, material=None):
    """Create a box/cube"""
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(scale=True)
    
    if material:
        obj.data.materials.append(material)
    
    return obj


def create_cylinder(name, radius, depth, location, segments=32, material=None):
    """Create a cylinder"""
    bpy.ops.mesh.primitive_cylinder_add(
        radius=radius, 
        depth=depth,
        vertices=segments,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    
    if material:
        obj.data.materials.append(material)
    
    return obj


def create_sphere(name, radius, location, segments=32, material=None):
    """Create a UV sphere"""
    bpy.ops.mesh.primitive_uv_sphere_add(
        radius=radius,
        segments=segments,
        ring_count=segments//2,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    
    if material:
        obj.data.materials.append(material)
    
    return obj


def create_cone(name, radius1, radius2, depth, location, segments=32, material=None):
    """Create a cone"""
    bpy.ops.mesh.primitive_cone_add(
        radius1=radius1,
        radius2=radius2,
        depth=depth,
        vertices=segments,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    
    if material:
        obj.data.materials.append(material)
    
    return obj


def create_torus(name, major_radius, minor_radius, location, 
                major_segments=48, minor_segments=12, material=None):
    """Create a torus"""
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_radius,
        minor_radius=minor_radius,
        major_segments=major_segments,
        minor_segments=minor_segments,
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    
    if material:
        obj.data.materials.append(material)
    
    return obj


def create_dish(name, radius, depth, location, segments=48, material=None):
    """Create a parabolic dish using mesh manipulation"""
    # Start with a circle, then extrude/modify
    bpy.ops.mesh.primitive_circle_add(
        radius=radius,
        vertices=segments,
        fill_type='NGON',
        location=location
    )
    obj = bpy.context.active_object
    obj.name = name
    
    # Enter edit mode to modify
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_edit_mesh(obj.data)
    
    # Subdivide to add more vertices
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=5, use_grid_fill=True)
    
    # Apply parabolic curve to Z based on distance from center
    for v in bm.verts:
        dist = math.sqrt(v.co.x**2 + v.co.y**2)
        normalized_dist = dist / radius
        v.co.z = depth * (1 - normalized_dist**2)
    
    bmesh.update_edit_mesh(obj.data)
    bpy.ops.object.mode_set(mode='OBJECT')
    
    if material:
        obj.data.materials.append(material)
    
    return obj


def parent_objects(children, parent):
    """Parent multiple objects to one parent"""
    for child in children:
        child.parent = parent


def create_empty(name, location=(0, 0, 0)):
    """Create an empty object for organization"""
    bpy.ops.object.empty_add(type='PLAIN_AXES', location=location)
    obj = bpy.context.active_object
    obj.name = name
    return obj


# ============================================================
# QEMWS SYSTEM COMPONENTS
# ============================================================

def create_mobile_platform(materials):
    """Create the 8x8 mobile vehicle platform"""
    parts = []
    mat_body = materials['body']
    mat_wheels = materials['wheels']
    mat_glass = materials['glass']
    
    # Main chassis
    chassis = create_box("Chassis_Main", (14.0, 2.0, 3.2), (0, 1.2 + 1.0, 0), mat_body)
    parts.append(chassis)
    
    # Side armor panels
    for side in [-1, 1]:
        armor = create_box(f"Side_Armor_{side}", (12.6, 0.3, 0.5), 
                          (0, 2.2, side * (1.6 + 0.3)), mat_body)
        parts.append(armor)
    
    # Cab section
    cab = create_box("Cab", (3.0, 1.8, 3.2), (-5.5, 2.3, 0), mat_body)
    parts.append(cab)
    
    # Windshield
    windshield = create_box("Windshield", (0.3, 1.2, 2.56), (-6.8, 2.7, 0), mat_glass)
    parts.append(windshield)
    
    # 8 Wheels
    wheel_positions = [
        (-5.0, 0.65, 1.8), (-5.0, 0.65, -1.8),
        (-2.0, 0.65, 1.8), (-2.0, 0.65, -1.8),
        (2.0, 0.65, 1.8), (2.0, 0.65, -1.8),
        (5.0, 0.65, 1.8), (5.0, 0.65, -1.8),
    ]
    
    for i, (wx, wy, wz) in enumerate(wheel_positions):
        wheel = create_cylinder(f"Wheel_{i}", 0.65, 0.5, (wx, wy, wz), 
                               segments=32, material=mat_wheels)
        wheel.rotation_euler[0] = math.radians(90)
        parts.append(wheel)
        
        # Wheel hub
        hub = create_cylinder(f"Wheel_Hub_{i}", 0.3, 0.6, (wx, wy, wz),
                             segments=16, material=mat_body)
        hub.rotation_euler[0] = math.radians(90)
        parts.append(hub)
    
    # Create parent
    platform = create_empty("Mobile_Platform")
    parent_objects(parts, platform)
    
    return platform, parts


def create_quantum_photon_array(materials):
    """
    Create the Quantum Photon Emitter Array
    THE CORE INNOVATION - releases entangled photons for shape detection
    """
    parts = []
    mat_metal = materials['metal']
    mat_quantum = materials['quantum']
    mat_crystal = materials['crystal']
    
    # Main tower
    tower = create_cylinder("Photon_Tower", 1.2, 4.0, (2.0, 3.2 + 2.0, 0),
                           segments=32, material=mat_metal)
    parts.append(tower)
    
    # Crystal housing
    crystal_housing = create_cylinder("Crystal_Housing", 1.56, 0.8, 
                                     (2.0, 7.6, 0), segments=32, material=mat_metal)
    parts.append(crystal_housing)
    
    # Quantum emission rings (3 levels - these glow!)
    ring_params = [(1.8, 0.1, 8.2), (1.4, 0.08, 8.5), (1.0, 0.06, 8.8)]
    for i, (major_r, minor_r, height) in enumerate(ring_params):
        ring = create_torus(f"Emission_Ring_{i}", major_r, minor_r, 
                           (2.0, height, 0), material=mat_quantum)
        parts.append(ring)
    
    # Central emitter sphere (the quantum core - GLOWS)
    emitter = create_sphere("Quantum_Core", 0.5, (2.0, 9.2, 0), 
                           segments=24, material=mat_crystal)
    parts.append(emitter)
    
    # Quantum waveguide pipes
    pipe_positions = [
        (2.8, 7.0, 0.6), (2.8, 7.0, -0.6),
        (1.2, 7.0, 0.6), (1.2, 7.0, -0.6),
    ]
    for i, (px, py, pz) in enumerate(pipe_positions):
        pipe = create_cylinder(f"Waveguide_{i}", 0.15, 1.5, 
                              (px, py, pz), segments=16, material=mat_metal)
        parts.append(pipe)
    
    # Cooling fins
    for i in range(8):
        angle = 2 * math.pi * i / 8
        fin_x = 2.0 + 1.32 * math.cos(angle)
        fin_z = 1.32 * math.sin(angle)
        fin = create_box(f"Cooling_Fin_{i}", (0.1, 2.8, 0.3), 
                        (fin_x, 5.5, fin_z), mat_metal)
        parts.append(fin)
    
    # Parent
    array = create_empty("Quantum_Photon_Array", (2.0, 0, 0))
    parent_objects(parts, array)
    
    return array, parts


def create_metamaterial_lens(materials):
    """
    Create the Metamaterial Lens Capture System
    CAPTURES photon interactions to reveal TARGET SHAPE
    """
    parts = []
    mat_dish = materials['dish']
    mat_lens = materials['lens']
    mat_detector = materials['detector']
    mat_metal = materials['metal']
    
    # Main collection dish
    main_dish = create_dish("Main_Dish", 3.5, 1.2, (-2.5, 6.0, 0), 
                           segments=48, material=mat_dish)
    parts.append(main_dish)
    
    # Secondary focus dish
    secondary_dish = create_dish("Secondary_Dish", 1.2, 0.4, (-2.5, 7.5, 0),
                                segments=32, material=mat_dish)
    parts.append(secondary_dish)
    
    # Metamaterial lens rings (these capture shape data!)
    for i in range(5):
        ring = create_torus(f"Lens_Ring_{i}", 0.4 + i * 0.3, 0.05,
                           (-2.5, 6.8, 0), material=mat_lens)
        parts.append(ring)
    
    # Photon detector array (honeycomb center)
    for ring in range(3):
        num_det = 1 if ring == 0 else 6 * ring
        for d in range(num_det):
            if ring == 0:
                dx, dz = 0, 0
            else:
                angle = 2 * math.pi * d / num_det
                dx = ring * 0.25 * math.cos(angle)
                dz = ring * 0.25 * math.sin(angle)
            det = create_cylinder(f"Detector_{ring}_{d}", 0.08, 0.15,
                                 (-2.5 + dx, 7.2, dz), segments=6, 
                                 material=mat_detector)
            parts.append(det)
    
    # Support arms
    for i in range(4):
        angle = 2 * math.pi * i / 4 + math.pi/4
        arm_x = 2.5 * math.cos(angle)
        arm_z = 2.5 * math.sin(angle)
        arm = create_box(f"Support_Arm_{i}", (3.0, 0.15, 0.2),
                        (-2.5 + arm_x/2, 6.5, arm_z/2), mat_metal)
        arm.rotation_euler[2] = angle
        parts.append(arm)
    
    # Mount base
    mount = create_cylinder("Dish_Mount", 0.8, 2.5, (-2.5, 4.0, 0),
                           segments=24, material=mat_metal)
    parts.append(mount)
    
    # Rotation ring
    rot_ring = create_torus("Rotation_Ring", 0.9, 0.15, (-2.5, 3.2, 0),
                           material=mat_metal)
    parts.append(rot_ring)
    
    # Parent
    lens_system = create_empty("Metamaterial_Lens_System", (-2.5, 0, 0))
    parent_objects(parts, lens_system)
    
    return lens_system, parts


def create_shape_processor(materials):
    """
    Create the Shape Reconstruction Processor
    Converts photon data into 3D shape visualization
    """
    parts = []
    mat_cabinet = materials['cabinet']
    mat_screen = materials['screen']
    mat_metal = materials['metal']
    
    # Main cabinet
    cabinet = create_box("Processor_Cabinet", (2.0, 1.5, 1.8), 
                        (5.0, 3.9, 0), mat_cabinet)
    parts.append(cabinet)
    
    # Cooling system
    cooling = create_box("Cooling_Unit", (1.8, 0.3, 1.6), 
                        (5.0, 4.8, 0), mat_metal)
    parts.append(cooling)
    
    # Cooling fans
    for i in range(3):
        fan = create_cylinder(f"Fan_{i}", 0.25, 0.1, 
                             (5.0 + (i-1) * 0.5, 5.0, 0), 
                             segments=16, material=mat_metal)
        parts.append(fan)
    
    # Display panel
    display_arm = create_box("Display_Arm", (0.6, 0.1, 0.4), 
                            (5.5, 4.5, 1.1), mat_metal)
    parts.append(display_arm)
    
    display = create_box("Display_Screen", (0.8, 0.6, 0.1), 
                        (5.5, 4.8, 1.3), mat_screen)
    parts.append(display)
    
    # Data cables
    cable1 = create_cylinder("Cable_Quantum", 0.08, 3.0, 
                            (3.5, 4.0, 0.3), segments=8, material=mat_metal)
    cable1.rotation_euler[1] = math.radians(90)
    parts.append(cable1)
    
    # Parent
    processor = create_empty("Shape_Processor", (5.0, 0, 0))
    parent_objects(parts, processor)
    
    return processor, parts


def create_defensenet_command(materials):
    """
    Create the DefenseNet AI Command Center
    GNN processes shape data → predicts strategy → commands response
    """
    parts = []
    mat_body = materials['body']
    mat_antenna = materials['metal']
    mat_lights = materials['indicator']
    mat_dish = materials['dish']
    
    # Main command housing
    command = create_box("Command_Center", (4.0, 2.2, 2.8), 
                        (-5.0, 3.3, 0), mat_body)
    parts.append(command)
    
    # Antenna base
    ant_base = create_cylinder("Antenna_Base", 0.15, 1.5, 
                              (-5.5, 5.2, 1.0), segments=12, material=mat_antenna)
    parts.append(ant_base)
    
    # Antenna dish
    ant_dish = create_dish("Antenna_Dish", 0.4, 0.15, 
                          (-5.5, 6.0, 1.0), segments=16, material=mat_dish)
    parts.append(ant_dish)
    
    # Whip antenna
    whip = create_cone("Whip_Antenna", 0.05, 0.01, 1.2, 
                      (-4.5, 5.4, 1.0), segments=8, material=mat_antenna)
    parts.append(whip)
    
    # Air vents
    for i in range(4):
        vent = create_box(f"Vent_{i}", (0.5, 0.15, 0.1), 
                         (-6.95, 3.0 + i * 0.4, 0), mat_body)
        parts.append(vent)
    
    # Status indicator lights (DefenseNet AI status)
    for i in range(6):
        light = create_sphere(f"Status_Light_{i}", 0.05, 
                             (-3.2, 4.2, 1.0 - i * 0.15), 
                             segments=8, material=mat_lights)
        parts.append(light)
    
    # Access panels
    for i in range(2):
        panel = create_box(f"Access_Panel_{i}", (0.8, 1.2, 0.05),
                          (-5.0 + i * 1.2, 3.3, 1.42), mat_body)
        parts.append(panel)
    
    # Parent
    command_center = create_empty("DefenseNet_Command", (-5.0, 0, 0))
    parent_objects(parts, command_center)
    
    return command_center, parts


def create_auxiliary_systems(materials):
    """Create auxiliary systems (stabilizers, power, etc.)"""
    parts = []
    mat_metal = materials['metal']
    mat_body = materials['body']
    
    # Hydraulic stabilizers
    stab_positions = [(-6, 0, 1.8), (-6, 0, -1.8), (6, 0, 1.8), (6, 0, -1.8)]
    for i, (sx, sy, sz) in enumerate(stab_positions):
        leg = create_box(f"Stabilizer_{i}", (0.3, 0.8, 0.3), 
                        (sx, 0.5, sz), mat_metal)
        parts.append(leg)
        
        pad = create_cylinder(f"Stab_Pad_{i}", 0.35, 0.1, 
                             (sx, 0.05, sz), segments=16, material=mat_metal)
        parts.append(pad)
    
    # Power generator
    generator = create_box("Generator", (1.5, 0.8, 1.2), 
                          (0, 2.6, 1.4), mat_body)
    parts.append(generator)
    
    # Fuel tank
    fuel = create_cylinder("Fuel_Tank", 0.4, 2.0, 
                          (0, 1.7, -1.6), segments=16, material=mat_body)
    fuel.rotation_euler[0] = math.radians(90)
    parts.append(fuel)
    
    # Parent
    aux = create_empty("Auxiliary_Systems")
    parent_objects(parts, aux)
    
    return aux, parts


# ============================================================
# MAIN GENERATION
# ============================================================

def generate_qemws_system():
    """Generate the complete QEMWS system"""
    
    print("\n" + "="*60)
    print("  GENERATING QEMWS 3D MODEL IN BLENDER")
    print("  Quantum-Enhanced Metamaterial Wave System")
    print("="*60)
    
    # Clear scene
    clear_scene()
    
    # Create materials
    print("\n  Creating materials...")
    materials = {
        'body': create_material("Vehicle_Body", (0.2, 0.25, 0.2), 
                               metallic=0.7, roughness=0.4),
        'metal': create_material("Metal", (0.5, 0.5, 0.5), 
                                metallic=0.9, roughness=0.2),
        'wheels': create_material("Rubber", (0.1, 0.1, 0.1), 
                                 metallic=0, roughness=0.8),
        'glass': create_material("Glass", (0.3, 0.4, 0.5), 
                                metallic=0.1, roughness=0.1),
        'quantum': create_material("Quantum_Glow", (0.0, 0.8, 1.0), 
                                  metallic=0.5, roughness=0.2, emission=5),
        'crystal': create_material("Crystal_Core", (0.2, 0.9, 1.0), 
                                  metallic=0.3, roughness=0.1, emission=10),
        'dish': create_material("Dish_Metal", (0.6, 0.65, 0.7), 
                               metallic=0.95, roughness=0.1),
        'lens': create_material("Metamaterial_Lens", (0.5, 0.0, 0.8), 
                               metallic=0.8, roughness=0.15, emission=2),
        'detector': create_material("Photon_Detector", (0.0, 1.0, 0.3), 
                                   metallic=0.6, roughness=0.2, emission=3),
        'cabinet': create_material("Cabinet", (0.3, 0.3, 0.35), 
                                  metallic=0.5, roughness=0.4),
        'screen': create_material("Display_Screen", (0.0, 0.5, 0.8), 
                                 metallic=0.2, roughness=0.3, emission=8),
        'indicator': create_material("Status_LED", (0.0, 1.0, 0.0), 
                                    metallic=0.3, roughness=0.2, emission=15),
    }
    
    # Create main empty for entire system
    qemws_root = create_empty("QEMWS_System")
    
    all_systems = []
    
    # Generate components
    print("  [1/5] Generating Mobile Platform...")
    platform, _ = create_mobile_platform(materials)
    platform.parent = qemws_root
    all_systems.append(platform)
    
    print("  [2/5] Generating Quantum Photon Array...")
    photon_array, _ = create_quantum_photon_array(materials)
    photon_array.parent = qemws_root
    all_systems.append(photon_array)
    
    print("  [3/5] Generating Metamaterial Lens System...")
    lens_system, _ = create_metamaterial_lens(materials)
    lens_system.parent = qemws_root
    all_systems.append(lens_system)
    
    print("  [4/5] Generating Shape Processor...")
    processor, _ = create_shape_processor(materials)
    processor.parent = qemws_root
    all_systems.append(processor)
    
    print("  [5/5] Generating DefenseNet Command Center...")
    command, _ = create_defensenet_command(materials)
    command.parent = qemws_root
    all_systems.append(command)
    
    print("  [6/6] Generating Auxiliary Systems...")
    aux, _ = create_auxiliary_systems(materials)
    aux.parent = qemws_root
    all_systems.append(aux)
    
    # Setup camera and lighting
    print("\n  Setting up camera and lights...")
    setup_scene_render()
    
    print("\n" + "="*60)
    print("  QEMWS GENERATION COMPLETE!")
    print("="*60)
    print("\n  SYSTEM COMPONENTS:")
    print("  • Quantum Photon Emitter Array (shape detection)")
    print("  • Metamaterial Lens Capture System")
    print("  • Shape Reconstruction Processor")
    print("  • DefenseNet AI Command Center")
    print("  • Mobile 8x8 Platform")
    print("\n  Ready for rendering!")
    print("="*60 + "\n")
    
    return qemws_root


def setup_scene_render():
    """Setup camera, lighting, and render settings"""
    
    # Add camera
    bpy.ops.object.camera_add(location=(20, -20, 12))
    camera = bpy.context.active_object
    camera.name = "QEMWS_Camera"
    camera.rotation_euler = (math.radians(60), 0, math.radians(45))
    
    # Set as active camera
    bpy.context.scene.camera = camera
    
    # Add key light
    bpy.ops.object.light_add(type='SUN', location=(10, -10, 20))
    key_light = bpy.context.active_object
    key_light.name = "Key_Light"
    key_light.data.energy = 3
    
    # Add fill light
    bpy.ops.object.light_add(type='AREA', location=(-15, 10, 8))
    fill_light = bpy.context.active_object
    fill_light.name = "Fill_Light"
    fill_light.data.energy = 200
    fill_light.data.size = 10
    
    # Add rim light
    bpy.ops.object.light_add(type='SPOT', location=(0, 15, 10))
    rim_light = bpy.context.active_object
    rim_light.name = "Rim_Light"
    rim_light.data.energy = 500
    rim_light.rotation_euler = (math.radians(-60), 0, math.radians(180))
    
    # Set world background
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")
    if bg_node:
        bg_node.inputs[0].default_value = (0.02, 0.02, 0.05, 1.0)  # Dark blue
    
    # Render settings
    bpy.context.scene.render.engine = 'CYCLES'
    bpy.context.scene.cycles.samples = 128
    bpy.context.scene.render.resolution_x = 1920
    bpy.context.scene.render.resolution_y = 1080


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    generate_qemws_system()
