"""
QEMWS - Quantum-Enhanced Metamaterial Wave System
Professional 3D CAD Model Generator

This generates the complete QEMWS system structure for export to:
- Blender (.obj, .stl)
- Fusion 360 (.obj, .stl)
- Any 3D CAD software

UNIQUE INNOVATION:
Unlike traditional radar (S-400, etc.) that only shows blips/dots,
QEMWS uses quantum photon emissions to capture the ACTUAL SHAPE 
of targets by detecting where photons interact with metal bodies.

System Components:
1. Quantum Photon Emitter Array - Releases entangled photons
2. Metamaterial Lens Capture System - Captures reflected/refracted photons
3. Shape Reconstruction Processor - Converts photon data to 3D shape
4. DefenseNet AI Command Center - Analyzes shapes, predicts strategy

Author: QEMWS Research Team
"""

import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Optional
import math
import os


@dataclass
class Vertex:
    """3D vertex position"""
    x: float
    y: float
    z: float
    
    def to_tuple(self) -> Tuple[float, float, float]:
        return (self.x, self.y, self.z)


@dataclass
class Face:
    """Triangle or quad face (0-indexed vertices)"""
    vertices: List[int]


class Mesh:
    """3D mesh with vertices and faces"""
    def __init__(self, name: str = "mesh"):
        self.name = name
        self.vertices: List[Vertex] = []
        self.faces: List[Face] = []
        self.normals: List[Vertex] = []
    
    def add_vertex(self, x: float, y: float, z: float) -> int:
        """Add vertex, return index"""
        self.vertices.append(Vertex(x, y, z))
        return len(self.vertices) - 1
    
    def add_face(self, vertex_indices: List[int]):
        """Add face from vertex indices"""
        self.faces.append(Face(vertex_indices))
    
    def translate(self, dx: float, dy: float, dz: float):
        """Move entire mesh"""
        for v in self.vertices:
            v.x += dx
            v.y += dy
            v.z += dz
    
    def scale(self, sx: float, sy: float, sz: float):
        """Scale mesh"""
        for v in self.vertices:
            v.x *= sx
            v.y *= sy
            v.z *= sz


class PrimitiveGenerator:
    """Generate basic 3D primitives"""
    
    @staticmethod
    def create_box(width: float, height: float, depth: float, 
                   center: Tuple[float, float, float] = (0, 0, 0)) -> Mesh:
        """Create a box/cuboid"""
        mesh = Mesh("box")
        cx, cy, cz = center
        w, h, d = width/2, height/2, depth/2
        
        # 8 vertices
        vertices = [
            (cx-w, cy-h, cz-d), (cx+w, cy-h, cz-d),
            (cx+w, cy+h, cz-d), (cx-w, cy+h, cz-d),
            (cx-w, cy-h, cz+d), (cx+w, cy-h, cz+d),
            (cx+w, cy+h, cz+d), (cx-w, cy+h, cz+d),
        ]
        for v in vertices:
            mesh.add_vertex(*v)
        
        # 6 faces (quads converted to triangles)
        faces = [
            [0, 1, 2, 3],  # front
            [5, 4, 7, 6],  # back
            [4, 0, 3, 7],  # left
            [1, 5, 6, 2],  # right
            [3, 2, 6, 7],  # top
            [4, 5, 1, 0],  # bottom
        ]
        for f in faces:
            mesh.add_face(f)
        
        return mesh
    
    @staticmethod
    def create_cylinder(radius: float, height: float, segments: int = 32,
                       center: Tuple[float, float, float] = (0, 0, 0)) -> Mesh:
        """Create a cylinder"""
        mesh = Mesh("cylinder")
        cx, cy, cz = center
        
        # Generate vertices
        bottom_center = mesh.add_vertex(cx, cy - height/2, cz)
        top_center = mesh.add_vertex(cx, cy + height/2, cz)
        
        bottom_ring = []
        top_ring = []
        
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x = cx + radius * math.cos(angle)
            z = cz + radius * math.sin(angle)
            bottom_ring.append(mesh.add_vertex(x, cy - height/2, z))
            top_ring.append(mesh.add_vertex(x, cy + height/2, z))
        
        # Bottom cap
        for i in range(segments):
            next_i = (i + 1) % segments
            mesh.add_face([bottom_center, bottom_ring[next_i], bottom_ring[i]])
        
        # Top cap
        for i in range(segments):
            next_i = (i + 1) % segments
            mesh.add_face([top_center, top_ring[i], top_ring[next_i]])
        
        # Side faces
        for i in range(segments):
            next_i = (i + 1) % segments
            mesh.add_face([bottom_ring[i], bottom_ring[next_i], top_ring[next_i], top_ring[i]])
        
        return mesh
    
    @staticmethod
    def create_sphere(radius: float, segments: int = 16, rings: int = 16,
                     center: Tuple[float, float, float] = (0, 0, 0)) -> Mesh:
        """Create a UV sphere"""
        mesh = Mesh("sphere")
        cx, cy, cz = center
        
        # Top vertex
        top_idx = mesh.add_vertex(cx, cy + radius, cz)
        
        # Ring vertices
        ring_indices = []
        for r in range(1, rings):
            phi = math.pi * r / rings
            ring = []
            for s in range(segments):
                theta = 2 * math.pi * s / segments
                x = cx + radius * math.sin(phi) * math.cos(theta)
                y = cy + radius * math.cos(phi)
                z = cz + radius * math.sin(phi) * math.sin(theta)
                ring.append(mesh.add_vertex(x, y, z))
            ring_indices.append(ring)
        
        # Bottom vertex
        bottom_idx = mesh.add_vertex(cx, cy - radius, cz)
        
        # Top cap triangles
        for s in range(segments):
            next_s = (s + 1) % segments
            mesh.add_face([top_idx, ring_indices[0][s], ring_indices[0][next_s]])
        
        # Middle quads
        for r in range(len(ring_indices) - 1):
            for s in range(segments):
                next_s = (s + 1) % segments
                mesh.add_face([
                    ring_indices[r][s], ring_indices[r+1][s],
                    ring_indices[r+1][next_s], ring_indices[r][next_s]
                ])
        
        # Bottom cap triangles
        last_ring = ring_indices[-1]
        for s in range(segments):
            next_s = (s + 1) % segments
            mesh.add_face([bottom_idx, last_ring[next_s], last_ring[s]])
        
        return mesh
    
    @staticmethod
    def create_cone(radius: float, height: float, segments: int = 32,
                   center: Tuple[float, float, float] = (0, 0, 0)) -> Mesh:
        """Create a cone"""
        mesh = Mesh("cone")
        cx, cy, cz = center
        
        # Apex
        apex = mesh.add_vertex(cx, cy + height/2, cz)
        
        # Base center
        base_center = mesh.add_vertex(cx, cy - height/2, cz)
        
        # Base ring
        base_ring = []
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            x = cx + radius * math.cos(angle)
            z = cz + radius * math.sin(angle)
            base_ring.append(mesh.add_vertex(x, cy - height/2, z))
        
        # Side faces
        for i in range(segments):
            next_i = (i + 1) % segments
            mesh.add_face([apex, base_ring[next_i], base_ring[i]])
        
        # Base cap
        for i in range(segments):
            next_i = (i + 1) % segments
            mesh.add_face([base_center, base_ring[i], base_ring[next_i]])
        
        return mesh
    
    @staticmethod
    def create_dish(radius: float, depth: float, segments: int = 32, rings: int = 8,
                   center: Tuple[float, float, float] = (0, 0, 0)) -> Mesh:
        """Create a parabolic dish (for antenna/capture lens)"""
        mesh = Mesh("dish")
        cx, cy, cz = center
        
        # Center point of dish
        center_idx = mesh.add_vertex(cx, cy + depth, cz)
        
        # Generate rings from center outward
        ring_indices = []
        for r in range(1, rings + 1):
            ring_radius = radius * r / rings
            ring_y = cy + depth * (1 - (r/rings)**2)  # Parabolic curve
            ring = []
            for s in range(segments):
                angle = 2 * math.pi * s / segments
                x = cx + ring_radius * math.cos(angle)
                z = cz + ring_radius * math.sin(angle)
                ring.append(mesh.add_vertex(x, ring_y, z))
            ring_indices.append(ring)
        
        # Center triangles
        for s in range(segments):
            next_s = (s + 1) % segments
            mesh.add_face([center_idx, ring_indices[0][next_s], ring_indices[0][s]])
        
        # Ring quads
        for r in range(len(ring_indices) - 1):
            for s in range(segments):
                next_s = (s + 1) % segments
                mesh.add_face([
                    ring_indices[r][s], ring_indices[r][next_s],
                    ring_indices[r+1][next_s], ring_indices[r+1][s]
                ])
        
        return mesh
    
    @staticmethod
    def create_torus(major_radius: float, minor_radius: float, 
                    major_segments: int = 32, minor_segments: int = 16,
                    center: Tuple[float, float, float] = (0, 0, 0)) -> Mesh:
        """Create a torus (donut shape for photon emitter ring)"""
        mesh = Mesh("torus")
        cx, cy, cz = center
        
        vertices_grid = []
        for i in range(major_segments):
            major_angle = 2 * math.pi * i / major_segments
            ring_center_x = cx + major_radius * math.cos(major_angle)
            ring_center_z = cz + major_radius * math.sin(major_angle)
            
            ring = []
            for j in range(minor_segments):
                minor_angle = 2 * math.pi * j / minor_segments
                x = ring_center_x + minor_radius * math.cos(minor_angle) * math.cos(major_angle)
                y = cy + minor_radius * math.sin(minor_angle)
                z = ring_center_z + minor_radius * math.cos(minor_angle) * math.sin(major_angle)
                ring.append(mesh.add_vertex(x, y, z))
            vertices_grid.append(ring)
        
        # Create faces
        for i in range(major_segments):
            next_i = (i + 1) % major_segments
            for j in range(minor_segments):
                next_j = (j + 1) % minor_segments
                mesh.add_face([
                    vertices_grid[i][j], vertices_grid[next_i][j],
                    vertices_grid[next_i][next_j], vertices_grid[i][next_j]
                ])
        
        return mesh


class QEMWSSystemGenerator:
    """
    Generate the complete QEMWS (Quantum-Enhanced Metamaterial Wave System)
    
    This is our UNIQUE innovation - NOT an S-400 copy!
    
    Key Differentiator:
    - Traditional radar: Detects position (blip)
    - QEMWS: Captures ACTUAL SHAPE via quantum photon interactions
    
    How it works:
    1. Photon Emitter Array releases entangled photons
    2. Photons interact with metal bodies (reflect/refract/absorb)
    3. Metamaterial Lens captures returning photons
    4. Shape Processor reconstructs 3D shape from photon data
    5. DefenseNet AI analyzes shape, predicts threat, commands response
    """
    
    def __init__(self):
        self.primitives = PrimitiveGenerator()
        self.meshes: List[Mesh] = []
        
        # Scale factors (meters)
        self.unit_scale = 1.0  # 1 unit = 1 meter
    
    def _combine_meshes(self, meshes: List[Mesh], name: str) -> Mesh:
        """Combine multiple meshes into one"""
        combined = Mesh(name)
        vertex_offset = 0
        
        for mesh in meshes:
            # Add vertices
            for v in mesh.vertices:
                combined.add_vertex(v.x, v.y, v.z)
            
            # Add faces with offset
            for f in mesh.faces:
                combined.add_face([idx + vertex_offset for idx in f.vertices])
            
            vertex_offset += len(mesh.vertices)
        
        return combined
    
    def generate_mobile_platform(self) -> Mesh:
        """
        Generate the mobile platform (8x8 all-terrain vehicle chassis)
        Similar size to military TEL but with QEMWS-specific design
        """
        meshes = []
        
        # Main chassis body - sleek, angular design
        chassis_length = 14.0  # meters
        chassis_width = 3.2
        chassis_height = 2.0
        
        # Main body
        main_body = self.primitives.create_box(
            chassis_length, chassis_height, chassis_width,
            center=(0, chassis_height/2 + 1.2, 0)
        )
        meshes.append(main_body)
        
        # Angled armor plates on sides
        for side in [-1, 1]:
            side_armor = self.primitives.create_box(
                chassis_length * 0.9, 0.3, 0.5,
                center=(0, chassis_height + 1.0, side * (chassis_width/2 + 0.3))
            )
            meshes.append(side_armor)
        
        # Cab section (front)
        cab = self.primitives.create_box(
            3.0, 1.8, chassis_width,
            center=(-chassis_length/2 + 1.8, chassis_height + 1.1, 0)
        )
        meshes.append(cab)
        
        # Cab windshield frame
        windshield = self.primitives.create_box(
            0.3, 1.2, chassis_width * 0.8,
            center=(-chassis_length/2 + 0.4, chassis_height + 1.5, 0)
        )
        meshes.append(windshield)
        
        # 8 wheels (4 per side)
        wheel_radius = 0.65
        wheel_width = 0.5
        wheel_positions = [
            (-5.0, 0.65, 1.8), (-5.0, 0.65, -1.8),
            (-2.0, 0.65, 1.8), (-2.0, 0.65, -1.8),
            (2.0, 0.65, 1.8), (2.0, 0.65, -1.8),
            (5.0, 0.65, 1.8), (5.0, 0.65, -1.8),
        ]
        
        for wx, wy, wz in wheel_positions:
            wheel = self.primitives.create_cylinder(
                wheel_radius, wheel_width, segments=24,
                center=(wx, wy, wz)
            )
            # Rotate wheel to correct orientation
            for v in wheel.vertices:
                x, y, z = v.x - wx, v.y - wy, v.z - wz
                v.x = wx + x
                v.y = wy + z
                v.z = wz - y
            meshes.append(wheel)
        
        # Wheel hubs
        for wx, wy, wz in wheel_positions:
            hub = self.primitives.create_cylinder(
                0.3, 0.6, segments=16,
                center=(wx, wy, wz)
            )
            for v in hub.vertices:
                x, y, z = v.x - wx, v.y - wy, v.z - wz
                v.x = wx + x
                v.y = wy + z
                v.z = wz - y
            meshes.append(hub)
        
        return self._combine_meshes(meshes, "mobile_platform")
    
    def generate_quantum_photon_array(self) -> Mesh:
        """
        Generate the Quantum Photon Emitter Array
        
        This is the CORE innovation - releases entangled photons
        that interact with metal bodies to reveal their SHAPE
        """
        meshes = []
        
        # Main emitter housing - cylindrical tower
        tower_radius = 1.2
        tower_height = 4.0
        tower = self.primitives.create_cylinder(
            tower_radius, tower_height, segments=32,
            center=(2.0, tower_height/2 + 3.2, 0)
        )
        meshes.append(tower)
        
        # Quantum crystal housing (top of tower)
        crystal_housing = self.primitives.create_cylinder(
            tower_radius * 1.3, 0.8, segments=32,
            center=(2.0, tower_height + 3.6, 0)
        )
        meshes.append(crystal_housing)
        
        # Photon emission rings (3 concentric rings)
        ring_heights = [tower_height + 4.2, tower_height + 4.5, tower_height + 4.8]
        ring_radii = [(1.8, 0.1), (1.4, 0.08), (1.0, 0.06)]
        
        for h, (major_r, minor_r) in zip(ring_heights, ring_radii):
            ring = self.primitives.create_torus(
                major_r, minor_r, major_segments=32, minor_segments=12,
                center=(2.0, h, 0)
            )
            meshes.append(ring)
        
        # Central photon emitter sphere
        emitter_sphere = self.primitives.create_sphere(
            0.5, segments=24, rings=16,
            center=(2.0, tower_height + 5.2, 0)
        )
        meshes.append(emitter_sphere)
        
        # Quantum waveguide pipes (feed to emitter)
        pipe_positions = [
            (2.8, tower_height + 3.0, 0.6),
            (2.8, tower_height + 3.0, -0.6),
            (1.2, tower_height + 3.0, 0.6),
            (1.2, tower_height + 3.0, -0.6),
        ]
        for px, py, pz in pipe_positions:
            pipe = self.primitives.create_cylinder(
                0.15, 1.5, segments=16,
                center=(px, py, pz)
            )
            meshes.append(pipe)
        
        # Cooling fins on tower
        for i in range(8):
            angle = 2 * math.pi * i / 8
            fin_x = 2.0 + tower_radius * 1.1 * math.cos(angle)
            fin_z = tower_radius * 1.1 * math.sin(angle)
            fin = self.primitives.create_box(
                0.1, tower_height * 0.7, 0.3,
                center=(fin_x, tower_height/2 + 3.5, fin_z)
            )
            meshes.append(fin)
        
        return self._combine_meshes(meshes, "quantum_photon_array")
    
    def generate_metamaterial_lens_system(self) -> Mesh:
        """
        Generate the Metamaterial Lens Capture System
        
        This captures photons that have interacted with targets
        and allows us to see the ACTUAL SHAPE (not just a blip)
        
        Key innovation:
        - Photons hit metal → reflect/refract/absorb
        - Only metal bodies affect photons this way
        - Lens captures the interaction pattern
        - Processor reconstructs the 3D shape
        """
        meshes = []
        
        # Main parabolic collection dish
        main_dish = self.primitives.create_dish(
            radius=3.5, depth=1.2, segments=48, rings=12,
            center=(-2.5, 6.0, 0)
        )
        meshes.append(main_dish)
        
        # Secondary focus dish (smaller, inner)
        secondary_dish = self.primitives.create_dish(
            radius=1.2, depth=0.4, segments=32, rings=8,
            center=(-2.5, 7.5, 0)
        )
        meshes.append(secondary_dish)
        
        # Metamaterial lens array (concentric rings of special material)
        lens_center = (-2.5, 6.8, 0)
        for i in range(5):
            ring = self.primitives.create_torus(
                0.4 + i * 0.3, 0.05, major_segments=32, minor_segments=8,
                center=lens_center
            )
            meshes.append(ring)
        
        # Photon detector array (honeycomb pattern center)
        detector_positions = []
        for ring in range(3):
            num_detectors = 6 * (ring + 1) if ring > 0 else 1
            for d in range(num_detectors):
                if ring == 0:
                    dx, dz = 0, 0
                else:
                    angle = 2 * math.pi * d / num_detectors
                    dx = ring * 0.25 * math.cos(angle)
                    dz = ring * 0.25 * math.sin(angle)
                detector = self.primitives.create_cylinder(
                    0.08, 0.15, segments=6,
                    center=(-2.5 + dx, 7.2, dz)
                )
                meshes.append(detector)
        
        # Lens support structure
        support_arms = 4
        for i in range(support_arms):
            angle = 2 * math.pi * i / support_arms + math.pi/4
            arm_x = -2.5 + 2.5 * math.cos(angle)
            arm_z = 2.5 * math.sin(angle)
            arm = self.primitives.create_box(
                0.2, 0.15, 3.0,
                center=(-2.5 + (arm_x + 2.5)/2, 6.5, arm_z/2)
            )
            meshes.append(arm)
        
        # Dish mounting base
        mount_base = self.primitives.create_cylinder(
            0.8, 2.5, segments=24,
            center=(-2.5, 4.0, 0)
        )
        meshes.append(mount_base)
        
        # Rotation mechanism
        rotation_ring = self.primitives.create_torus(
            0.9, 0.15, major_segments=32, minor_segments=12,
            center=(-2.5, 3.2, 0)
        )
        meshes.append(rotation_ring)
        
        # Elevation actuators
        for side in [-1, 1]:
            actuator = self.primitives.create_cylinder(
                0.12, 1.5, segments=12,
                center=(-2.5 + side * 0.6, 4.5, side * 0.4)
            )
            meshes.append(actuator)
        
        return self._combine_meshes(meshes, "metamaterial_lens_system")
    
    def generate_shape_processor_unit(self) -> Mesh:
        """
        Generate the Shape Reconstruction Processor
        
        Converts photon interaction data into 3D shape visualization
        This is what makes QEMWS show SHAPES, not blips!
        """
        meshes = []
        
        # Main processing cabinet
        cabinet = self.primitives.create_box(
            2.0, 1.5, 1.8,
            center=(5.0, 3.9, 0)
        )
        meshes.append(cabinet)
        
        # Cooling system on top
        cooling = self.primitives.create_box(
            1.8, 0.3, 1.6,
            center=(5.0, 4.8, 0)
        )
        meshes.append(cooling)
        
        # Cooling fans (visible vents)
        for i in range(3):
            fan = self.primitives.create_cylinder(
                0.25, 0.1, segments=16,
                center=(5.0 + (i-1) * 0.5, 5.0, 0)
            )
            meshes.append(fan)
        
        # Data cables to quantum array
        cable = self.primitives.create_cylinder(
            0.08, 3.0, segments=8,
            center=(3.5, 4.0, 0.3)
        )
        meshes.append(cable)
        
        # Data cables to lens system
        cable2 = self.primitives.create_cylinder(
            0.08, 5.5, segments=8,
            center=(1.25, 4.0, -0.3)
        )
        meshes.append(cable2)
        
        # Display panel mount
        display_arm = self.primitives.create_box(
            0.6, 0.1, 0.4,
            center=(5.5, 4.5, 1.1)
        )
        meshes.append(display_arm)
        
        display = self.primitives.create_box(
            0.8, 0.6, 0.1,
            center=(5.5, 4.8, 1.3)
        )
        meshes.append(display)
        
        return self._combine_meshes(meshes, "shape_processor")
    
    def generate_defensenet_command_center(self) -> Mesh:
        """
        Generate the DefenseNet AI Command Center
        
        This is where DefenseNet GNN processes shape data to:
        1. Identify coordinated threat networks
        2. Predict enemy strategy from shape recognition
        3. Command optimal intercept sequence
        """
        meshes = []
        
        # Main command housing (rear of vehicle)
        command_box = self.primitives.create_box(
            4.0, 2.2, 2.8,
            center=(-5.0, 3.3, 0)
        )
        meshes.append(command_box)
        
        # Antenna array (communications with defense network)
        antenna_base = self.primitives.create_cylinder(
            0.15, 1.5, segments=12,
            center=(-5.5, 5.2, 1.0)
        )
        meshes.append(antenna_base)
        
        # Antenna dish
        antenna_dish = self.primitives.create_dish(
            radius=0.4, depth=0.15, segments=16, rings=4,
            center=(-5.5, 6.0, 1.0)
        )
        meshes.append(antenna_dish)
        
        # Secondary antenna (whip)
        whip = self.primitives.create_cone(
            0.05, 1.2, segments=8,
            center=(-4.5, 5.4, 1.0)
        )
        meshes.append(whip)
        
        # Air intake vents
        for i in range(4):
            vent = self.primitives.create_box(
                0.5, 0.15, 0.1,
                center=(-6.8, 3.0 + i * 0.4, 0)
            )
            meshes.append(vent)
        
        # Exhaust system
        exhaust = self.primitives.create_cylinder(
            0.15, 0.4, segments=12,
            center=(-7.0, 2.5, 0.8)
        )
        meshes.append(exhaust)
        
        # Access panels
        for i in range(2):
            panel = self.primitives.create_box(
                0.8, 1.2, 0.05,
                center=(-5.0 + i * 1.2, 3.3, 1.45)
            )
            meshes.append(panel)
        
        # DefenseNet AI indicator lights (status)
        for i in range(6):
            light = self.primitives.create_sphere(
                0.05, segments=8, rings=6,
                center=(-3.2, 4.2, 1.0 - i * 0.15)
            )
            meshes.append(light)
        
        return self._combine_meshes(meshes, "defensenet_command_center")
    
    def generate_auxiliary_systems(self) -> Mesh:
        """Generate auxiliary systems (power, stabilizers, etc.)"""
        meshes = []
        
        # Hydraulic stabilizer legs (4 corners)
        stab_positions = [
            (-6.0, 0, 1.8), (-6.0, 0, -1.8),
            (6.0, 0, 1.8), (6.0, 0, -1.8),
        ]
        for sx, sy, sz in stab_positions:
            # Main leg
            leg = self.primitives.create_box(
                0.3, 0.8, 0.3,
                center=(sx, 0.5, sz)
            )
            meshes.append(leg)
            # Foot pad
            pad = self.primitives.create_cylinder(
                0.35, 0.1, segments=16,
                center=(sx, 0.05, sz)
            )
            meshes.append(pad)
        
        # Power generator housing
        generator = self.primitives.create_box(
            1.5, 0.8, 1.2,
            center=(0, 2.6, 1.4)
        )
        meshes.append(generator)
        
        # Fuel tank
        fuel_tank = self.primitives.create_cylinder(
            0.4, 2.0, segments=16,
            center=(0, 1.7, -1.6)
        )
        # Rotate to horizontal
        for v in fuel_tank.vertices:
            x, y, z = v.x, v.y - 1.7, v.z + 1.6
            v.x = x
            v.y = 1.7 + z
            v.z = -1.6 + y
        meshes.append(fuel_tank)
        
        # Cable management boxes
        for i in range(3):
            cable_box = self.primitives.create_box(
                0.4, 0.3, 0.4,
                center=(i * 1.5 - 1.5, 3.0, 1.5)
            )
            meshes.append(cable_box)
        
        return self._combine_meshes(meshes, "auxiliary_systems")
    
    def generate_complete_system(self) -> Mesh:
        """Generate the complete QEMWS system"""
        print("Generating QEMWS - Quantum-Enhanced Metamaterial Wave System...")
        print("=" * 60)
        
        all_meshes = []
        
        print("  [1/6] Generating mobile platform (8x8 vehicle)...")
        all_meshes.append(self.generate_mobile_platform())
        
        print("  [2/6] Generating Quantum Photon Emitter Array...")
        all_meshes.append(self.generate_quantum_photon_array())
        
        print("  [3/6] Generating Metamaterial Lens Capture System...")
        all_meshes.append(self.generate_metamaterial_lens_system())
        
        print("  [4/6] Generating Shape Reconstruction Processor...")
        all_meshes.append(self.generate_shape_processor_unit())
        
        print("  [5/6] Generating DefenseNet AI Command Center...")
        all_meshes.append(self.generate_defensenet_command_center())
        
        print("  [6/6] Generating auxiliary systems...")
        all_meshes.append(self.generate_auxiliary_systems())
        
        print("=" * 60)
        complete_system = self._combine_meshes(all_meshes, "QEMWS_Complete_System")
        print(f"Total vertices: {len(complete_system.vertices)}")
        print(f"Total faces: {len(complete_system.faces)}")
        
        return complete_system


class CADExporter:
    """Export meshes to various CAD formats"""
    
    @staticmethod
    def export_obj(mesh: Mesh, filepath: str):
        """Export to Wavefront OBJ format (for Blender, Fusion 360)"""
        with open(filepath, 'w') as f:
            f.write(f"# QEMWS 3D CAD Model\n")
            f.write(f"# Quantum-Enhanced Metamaterial Wave System\n")
            f.write(f"# Object: {mesh.name}\n")
            f.write(f"# Vertices: {len(mesh.vertices)}\n")
            f.write(f"# Faces: {len(mesh.faces)}\n\n")
            
            f.write(f"o {mesh.name}\n\n")
            
            # Vertices
            for v in mesh.vertices:
                f.write(f"v {v.x:.6f} {v.y:.6f} {v.z:.6f}\n")
            
            f.write("\n")
            
            # Faces (OBJ uses 1-indexed vertices)
            for face in mesh.faces:
                indices = " ".join([str(i + 1) for i in face.vertices])
                f.write(f"f {indices}\n")
        
        print(f"Exported OBJ: {filepath}")
    
    @staticmethod
    def export_stl(mesh: Mesh, filepath: str, binary: bool = False):
        """Export to STL format (for 3D printing, Fusion 360)"""
        if binary:
            CADExporter._export_stl_binary(mesh, filepath)
        else:
            CADExporter._export_stl_ascii(mesh, filepath)
    
    @staticmethod
    def _export_stl_ascii(mesh: Mesh, filepath: str):
        """Export ASCII STL"""
        def compute_normal(v1: Vertex, v2: Vertex, v3: Vertex) -> Tuple[float, float, float]:
            """Compute face normal from 3 vertices"""
            ux, uy, uz = v2.x - v1.x, v2.y - v1.y, v2.z - v1.z
            vx, vy, vz = v3.x - v1.x, v3.y - v1.y, v3.z - v1.z
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            length = math.sqrt(nx*nx + ny*ny + nz*nz)
            if length > 0:
                return (nx/length, ny/length, nz/length)
            return (0, 0, 1)
        
        with open(filepath, 'w') as f:
            f.write(f"solid {mesh.name}\n")
            
            for face in mesh.faces:
                # Triangulate if needed
                verts = [mesh.vertices[i] for i in face.vertices]
                
                # Create triangles from face
                triangles = []
                if len(verts) == 3:
                    triangles.append((verts[0], verts[1], verts[2]))
                elif len(verts) == 4:
                    triangles.append((verts[0], verts[1], verts[2]))
                    triangles.append((verts[0], verts[2], verts[3]))
                else:
                    # Fan triangulation
                    for i in range(1, len(verts) - 1):
                        triangles.append((verts[0], verts[i], verts[i+1]))
                
                for v1, v2, v3 in triangles:
                    nx, ny, nz = compute_normal(v1, v2, v3)
                    f.write(f"  facet normal {nx:.6f} {ny:.6f} {nz:.6f}\n")
                    f.write(f"    outer loop\n")
                    f.write(f"      vertex {v1.x:.6f} {v1.y:.6f} {v1.z:.6f}\n")
                    f.write(f"      vertex {v2.x:.6f} {v2.y:.6f} {v2.z:.6f}\n")
                    f.write(f"      vertex {v3.x:.6f} {v3.y:.6f} {v3.z:.6f}\n")
                    f.write(f"    endloop\n")
                    f.write(f"  endfacet\n")
            
            f.write(f"endsolid {mesh.name}\n")
        
        print(f"Exported STL (ASCII): {filepath}")
    
    @staticmethod
    def _export_stl_binary(mesh: Mesh, filepath: str):
        """Export binary STL"""
        import struct
        
        def compute_normal(v1: Vertex, v2: Vertex, v3: Vertex):
            ux, uy, uz = v2.x - v1.x, v2.y - v1.y, v2.z - v1.z
            vx, vy, vz = v3.x - v1.x, v3.y - v1.y, v3.z - v1.z
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            length = math.sqrt(nx*nx + ny*ny + nz*nz)
            if length > 0:
                return (nx/length, ny/length, nz/length)
            return (0.0, 0.0, 1.0)
        
        # Count triangles
        triangles = []
        for face in mesh.faces:
            verts = [mesh.vertices[i] for i in face.vertices]
            if len(verts) == 3:
                triangles.append((verts[0], verts[1], verts[2]))
            elif len(verts) == 4:
                triangles.append((verts[0], verts[1], verts[2]))
                triangles.append((verts[0], verts[2], verts[3]))
            else:
                for i in range(1, len(verts) - 1):
                    triangles.append((verts[0], verts[i], verts[i+1]))
        
        with open(filepath, 'wb') as f:
            # 80 byte header
            header = f"QEMWS 3D Model - {mesh.name}".encode('utf-8')
            header = header[:80].ljust(80, b'\0')
            f.write(header)
            
            # Number of triangles (4 bytes)
            f.write(struct.pack('<I', len(triangles)))
            
            # Write each triangle
            for v1, v2, v3 in triangles:
                nx, ny, nz = compute_normal(v1, v2, v3)
                # Normal
                f.write(struct.pack('<fff', nx, ny, nz))
                # Vertices
                f.write(struct.pack('<fff', v1.x, v1.y, v1.z))
                f.write(struct.pack('<fff', v2.x, v2.y, v2.z))
                f.write(struct.pack('<fff', v3.x, v3.y, v3.z))
                # Attribute byte count
                f.write(struct.pack('<H', 0))
        
        print(f"Exported STL (binary): {filepath}")


def main():
    """Generate QEMWS 3D model and export to CAD formats"""
    
    print("\n" + "="*70)
    print("   QEMWS - QUANTUM-ENHANCED METAMATERIAL WAVE SYSTEM")
    print("   3D CAD Model Generator for Blender / Fusion 360")
    print("="*70)
    print("\n   UNIQUE INNOVATION:")
    print("   Unlike traditional radar that shows only blips,")
    print("   QEMWS captures the ACTUAL SHAPE of targets via")
    print("   quantum photon interactions with metal bodies.")
    print("\n   Combined with DefenseNet AI for threat prediction.\n")
    print("="*70 + "\n")
    
    # Generate the complete system
    generator = QEMWSSystemGenerator()
    complete_mesh = generator.generate_complete_system()
    
    # Create output directory
    output_dir = os.path.join(os.path.dirname(__file__), "..", "cad_output")
    os.makedirs(output_dir, exist_ok=True)
    
    # Export to multiple formats
    print("\n" + "="*60)
    print("Exporting to CAD formats...")
    print("="*60)
    
    # OBJ (Blender, Fusion 360)
    obj_path = os.path.join(output_dir, "QEMWS_complete_system.obj")
    CADExporter.export_obj(complete_mesh, obj_path)
    
    # STL ASCII (3D printing, CAD)
    stl_ascii_path = os.path.join(output_dir, "QEMWS_complete_system_ascii.stl")
    CADExporter.export_stl(complete_mesh, stl_ascii_path, binary=False)
    
    # STL Binary (more compact)
    stl_binary_path = os.path.join(output_dir, "QEMWS_complete_system.stl")
    CADExporter.export_stl(complete_mesh, stl_binary_path, binary=True)
    
    print("\n" + "="*60)
    print("EXPORT COMPLETE!")
    print("="*60)
    print(f"\nFiles created in: {os.path.abspath(output_dir)}")
    print("\nTo use in Blender:")
    print("  1. Open Blender")
    print("  2. File → Import → Wavefront (.obj)")
    print(f"  3. Select: QEMWS_complete_system.obj")
    print("\nTo use in Fusion 360:")
    print("  1. Open Fusion 360")
    print("  2. Insert → Insert Mesh")
    print(f"  3. Select: QEMWS_complete_system.stl")
    print("\n" + "="*60 + "\n")
    
    return complete_mesh


if __name__ == "__main__":
    main()
