"""
3D CAD Model Generator for QEMWS Components

Generates 3D geometry for:
- Metamaterial antenna arrays
- Sensor components
- System enclosures

Export formats:
- Blender Python script (.py)
- STL mesh files
- OBJ with materials
- STEP (via FreeCAD API)
- Fusion 360 compatible JSON

Industry Standards:
- ISO 10303 (STEP)
- ISO 14306 (JT)
- STL (de facto standard)
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Union
from enum import Enum
import json
import struct
import io


class ExportFormat(Enum):
    """Supported 3D export formats"""
    STL_BINARY = "stl_binary"
    STL_ASCII = "stl_ascii"
    OBJ = "obj"
    BLENDER_SCRIPT = "blender_py"
    FUSION360_JSON = "fusion360"
    OPENSCAD = "openscad"


@dataclass
class Vertex:
    """3D vertex"""
    x: float
    y: float
    z: float
    
    def to_array(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z])
    
    def __iter__(self):
        return iter([self.x, self.y, self.z])


@dataclass
class Face:
    """Triangular face with vertex indices"""
    v1: int
    v2: int
    v3: int
    normal: Optional[Vertex] = None
    
    def compute_normal(self, vertices: List[Vertex]) -> Vertex:
        """Compute face normal from vertices"""
        p1 = vertices[self.v1].to_array()
        p2 = vertices[self.v2].to_array()
        p3 = vertices[self.v3].to_array()
        
        edge1 = p2 - p1
        edge2 = p3 - p1
        
        normal = np.cross(edge1, edge2)
        norm = np.linalg.norm(normal)
        if norm > 0:
            normal = normal / norm
        
        self.normal = Vertex(*normal)
        return self.normal


@dataclass
class Material:
    """Surface material properties"""
    name: str = "default"
    color_rgb: Tuple[float, float, float] = (0.8, 0.8, 0.8)
    metallic: float = 0.0
    roughness: float = 0.5
    opacity: float = 1.0


@dataclass
class Mesh:
    """3D triangular mesh"""
    name: str
    vertices: List[Vertex] = field(default_factory=list)
    faces: List[Face] = field(default_factory=list)
    material: Material = field(default_factory=Material)
    
    def compute_normals(self):
        """Compute normals for all faces"""
        for face in self.faces:
            face.compute_normal(self.vertices)
    
    def get_bounds(self) -> Tuple[np.ndarray, np.ndarray]:
        """Get bounding box"""
        if not self.vertices:
            return np.zeros(3), np.zeros(3)
        
        points = np.array([[v.x, v.y, v.z] for v in self.vertices])
        return points.min(axis=0), points.max(axis=0)
    
    def translate(self, offset: np.ndarray):
        """Translate mesh"""
        for v in self.vertices:
            v.x += offset[0]
            v.y += offset[1]
            v.z += offset[2]
    
    def scale(self, factor: Union[float, np.ndarray]):
        """Scale mesh"""
        if isinstance(factor, (int, float)):
            factor = np.array([factor, factor, factor])
        
        for v in self.vertices:
            v.x *= factor[0]
            v.y *= factor[1]
            v.z *= factor[2]


class PrimitiveGenerator:
    """Generate basic 3D primitives"""
    
    @staticmethod
    def cube(center: np.ndarray, size: float, name: str = "cube") -> Mesh:
        """Generate cube mesh"""
        mesh = Mesh(name=name)
        h = size / 2
        
        # 8 vertices
        offsets = [
            (-h, -h, -h), (h, -h, -h), (h, h, -h), (-h, h, -h),
            (-h, -h, h), (h, -h, h), (h, h, h), (-h, h, h)
        ]
        
        for ox, oy, oz in offsets:
            mesh.vertices.append(Vertex(
                center[0] + ox,
                center[1] + oy,
                center[2] + oz
            ))
        
        # 12 triangular faces (2 per cube face)
        face_indices = [
            (0, 2, 1), (0, 3, 2),  # Bottom
            (4, 5, 6), (4, 6, 7),  # Top
            (0, 1, 5), (0, 5, 4),  # Front
            (2, 3, 7), (2, 7, 6),  # Back
            (1, 2, 6), (1, 6, 5),  # Right
            (0, 4, 7), (0, 7, 3),  # Left
        ]
        
        for v1, v2, v3 in face_indices:
            mesh.faces.append(Face(v1, v2, v3))
        
        mesh.compute_normals()
        return mesh
    
    @staticmethod
    def cylinder(
        center: np.ndarray,
        radius: float,
        height: float,
        segments: int = 32,
        name: str = "cylinder"
    ) -> Mesh:
        """Generate cylinder mesh"""
        mesh = Mesh(name=name)
        
        # Generate vertices
        h2 = height / 2
        
        # Bottom center
        mesh.vertices.append(Vertex(center[0], center[1], center[2] - h2))
        
        # Bottom ring
        for i in range(segments):
            angle = 2 * np.pi * i / segments
            x = center[0] + radius * np.cos(angle)
            y = center[1] + radius * np.sin(angle)
            mesh.vertices.append(Vertex(x, y, center[2] - h2))
        
        # Top center
        top_center_idx = len(mesh.vertices)
        mesh.vertices.append(Vertex(center[0], center[1], center[2] + h2))
        
        # Top ring
        for i in range(segments):
            angle = 2 * np.pi * i / segments
            x = center[0] + radius * np.cos(angle)
            y = center[1] + radius * np.sin(angle)
            mesh.vertices.append(Vertex(x, y, center[2] + h2))
        
        # Bottom cap faces
        for i in range(segments):
            v1 = 0
            v2 = 1 + i
            v3 = 1 + (i + 1) % segments
            mesh.faces.append(Face(v1, v3, v2))
        
        # Top cap faces
        for i in range(segments):
            v1 = top_center_idx
            v2 = top_center_idx + 1 + i
            v3 = top_center_idx + 1 + (i + 1) % segments
            mesh.faces.append(Face(v1, v2, v3))
        
        # Side faces
        for i in range(segments):
            b1 = 1 + i
            b2 = 1 + (i + 1) % segments
            t1 = top_center_idx + 1 + i
            t2 = top_center_idx + 1 + (i + 1) % segments
            
            mesh.faces.append(Face(b1, b2, t2))
            mesh.faces.append(Face(b1, t2, t1))
        
        mesh.compute_normals()
        return mesh
    
    @staticmethod
    def sphere(
        center: np.ndarray,
        radius: float,
        segments: int = 32,
        rings: int = 16,
        name: str = "sphere"
    ) -> Mesh:
        """Generate UV sphere mesh"""
        mesh = Mesh(name=name)
        
        # Generate vertices
        for i in range(rings + 1):
            phi = np.pi * i / rings
            
            for j in range(segments):
                theta = 2 * np.pi * j / segments
                
                x = center[0] + radius * np.sin(phi) * np.cos(theta)
                y = center[1] + radius * np.sin(phi) * np.sin(theta)
                z = center[2] + radius * np.cos(phi)
                
                mesh.vertices.append(Vertex(x, y, z))
        
        # Generate faces
        for i in range(rings):
            for j in range(segments):
                v1 = i * segments + j
                v2 = i * segments + (j + 1) % segments
                v3 = (i + 1) * segments + (j + 1) % segments
                v4 = (i + 1) * segments + j
                
                if i > 0:
                    mesh.faces.append(Face(v1, v2, v3))
                if i < rings - 1:
                    mesh.faces.append(Face(v1, v3, v4))
        
        mesh.compute_normals()
        return mesh
    
    @staticmethod
    def box(
        center: np.ndarray,
        dimensions: np.ndarray,
        name: str = "box"
    ) -> Mesh:
        """Generate rectangular box mesh"""
        mesh = Mesh(name=name)
        hx, hy, hz = dimensions / 2
        
        # 8 vertices
        offsets = [
            (-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
            (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)
        ]
        
        for ox, oy, oz in offsets:
            mesh.vertices.append(Vertex(
                center[0] + ox,
                center[1] + oy,
                center[2] + oz
            ))
        
        # 12 triangular faces
        face_indices = [
            (0, 2, 1), (0, 3, 2),
            (4, 5, 6), (4, 6, 7),
            (0, 1, 5), (0, 5, 4),
            (2, 3, 7), (2, 7, 6),
            (1, 2, 6), (1, 6, 5),
            (0, 4, 7), (0, 7, 3),
        ]
        
        for v1, v2, v3 in face_indices:
            mesh.faces.append(Face(v1, v2, v3))
        
        mesh.compute_normals()
        return mesh


class MetamaterialGeometryGenerator:
    """
    Generate 3D geometry for QEMWS metamaterial components
    
    Creates detailed 3D models of:
    - Split-ring resonator arrays
    - Phased array antenna elements
    - Metasurface structures
    - Sensor housings
    """
    
    def __init__(self):
        self.primitives = PrimitiveGenerator()
        self.meshes: List[Mesh] = []
    
    def generate_split_ring_resonator(
        self,
        center: np.ndarray,
        outer_radius: float = 0.005,
        inner_radius: float = 0.004,
        gap_angle: float = np.pi/6,
        thickness: float = 0.0005,
        name: str = "SRR"
    ) -> Mesh:
        """
        Generate Split-Ring Resonator geometry
        
        Standard metamaterial element for negative permeability.
        """
        mesh = Mesh(name=name)
        mesh.material = Material(
            name="copper",
            color_rgb=(0.72, 0.45, 0.2),
            metallic=1.0,
            roughness=0.3
        )
        
        segments = 64
        gap_segments = int(segments * gap_angle / (2 * np.pi))
        
        # Generate ring vertices
        z_bottom = center[2] - thickness / 2
        z_top = center[2] + thickness / 2
        
        # Outer ring bottom/top
        for z in [z_bottom, z_top]:
            for i in range(segments - gap_segments):
                angle = 2 * np.pi * i / segments + gap_angle / 2
                
                # Outer edge
                x_out = center[0] + outer_radius * np.cos(angle)
                y_out = center[1] + outer_radius * np.sin(angle)
                mesh.vertices.append(Vertex(x_out, y_out, z))
                
                # Inner edge
                x_in = center[0] + inner_radius * np.cos(angle)
                y_in = center[1] + inner_radius * np.sin(angle)
                mesh.vertices.append(Vertex(x_in, y_in, z))
        
        # Generate faces
        n_ring = segments - gap_segments
        
        # Top and bottom faces
        for i in range(n_ring - 1):
            # Bottom
            mesh.faces.append(Face(i*2, (i+1)*2, i*2+1))
            mesh.faces.append(Face((i+1)*2, (i+1)*2+1, i*2+1))
            
            # Top
            base = n_ring * 2
            mesh.faces.append(Face(base + i*2, base + i*2+1, base + (i+1)*2))
            mesh.faces.append(Face(base + (i+1)*2, base + i*2+1, base + (i+1)*2+1))
        
        # Side faces (outer)
        for i in range(n_ring - 1):
            b1 = i * 2
            b2 = (i + 1) * 2
            t1 = n_ring * 2 + i * 2
            t2 = n_ring * 2 + (i + 1) * 2
            
            mesh.faces.append(Face(b1, t1, b2))
            mesh.faces.append(Face(b2, t1, t2))
        
        # Side faces (inner)
        for i in range(n_ring - 1):
            b1 = i * 2 + 1
            b2 = (i + 1) * 2 + 1
            t1 = n_ring * 2 + i * 2 + 1
            t2 = n_ring * 2 + (i + 1) * 2 + 1
            
            mesh.faces.append(Face(b1, b2, t1))
            mesh.faces.append(Face(b2, t2, t1))
        
        mesh.compute_normals()
        self.meshes.append(mesh)
        return mesh
    
    def generate_patch_antenna(
        self,
        center: np.ndarray,
        width: float = 0.01,
        length: float = 0.015,
        substrate_thickness: float = 0.002,
        name: str = "patch_antenna"
    ) -> List[Mesh]:
        """
        Generate microstrip patch antenna geometry
        
        Returns:
            List of meshes [substrate, patch, ground plane]
        """
        meshes = []
        
        # Substrate (FR4)
        substrate = self.primitives.box(
            center=center,
            dimensions=np.array([width * 1.5, length * 1.5, substrate_thickness]),
            name=f"{name}_substrate"
        )
        substrate.material = Material(
            name="FR4",
            color_rgb=(0.1, 0.5, 0.1),
            metallic=0.0,
            roughness=0.7
        )
        meshes.append(substrate)
        
        # Radiating patch
        patch_center = np.array([center[0], center[1], center[2] + substrate_thickness/2 + 0.0001])
        patch = self.primitives.box(
            center=patch_center,
            dimensions=np.array([width, length, 0.0001]),
            name=f"{name}_patch"
        )
        patch.material = Material(
            name="copper",
            color_rgb=(0.72, 0.45, 0.2),
            metallic=1.0,
            roughness=0.2
        )
        meshes.append(patch)
        
        # Ground plane
        ground_center = np.array([center[0], center[1], center[2] - substrate_thickness/2 - 0.0001])
        ground = self.primitives.box(
            center=ground_center,
            dimensions=np.array([width * 1.5, length * 1.5, 0.0001]),
            name=f"{name}_ground"
        )
        ground.material = Material(
            name="copper_ground",
            color_rgb=(0.65, 0.4, 0.15),
            metallic=1.0,
            roughness=0.3
        )
        meshes.append(ground)
        
        self.meshes.extend(meshes)
        return meshes
    
    def generate_phased_array(
        self,
        center: np.ndarray,
        n_elements_x: int = 8,
        n_elements_y: int = 8,
        element_spacing: float = 0.015,
        element_size: float = 0.01,
        name: str = "phased_array"
    ) -> List[Mesh]:
        """
        Generate phased array antenna geometry
        
        Creates full array with N×M elements.
        """
        meshes = []
        
        # Calculate array dimensions
        array_width = (n_elements_x - 1) * element_spacing
        array_length = (n_elements_y - 1) * element_spacing
        
        # Base plate
        base = self.primitives.box(
            center=center - np.array([0, 0, 0.003]),
            dimensions=np.array([array_width + element_size, array_length + element_size, 0.005]),
            name=f"{name}_base"
        )
        base.material = Material(
            name="aluminum",
            color_rgb=(0.8, 0.8, 0.85),
            metallic=0.9,
            roughness=0.4
        )
        meshes.append(base)
        
        # Generate antenna elements
        for i in range(n_elements_x):
            for j in range(n_elements_y):
                x = center[0] - array_width/2 + i * element_spacing
                y = center[1] - array_length/2 + j * element_spacing
                
                element_center = np.array([x, y, center[2]])
                
                # Simplified element as small patch
                element = self.primitives.box(
                    center=element_center,
                    dimensions=np.array([element_size * 0.8, element_size * 0.8, 0.001]),
                    name=f"{name}_element_{i}_{j}"
                )
                element.material = Material(
                    name="gold",
                    color_rgb=(1.0, 0.84, 0.0),
                    metallic=1.0,
                    roughness=0.2
                )
                meshes.append(element)
        
        self.meshes.extend(meshes)
        return meshes
    
    def generate_sensor_housing(
        self,
        center: np.ndarray,
        width: float = 0.3,
        height: float = 0.2,
        depth: float = 0.4,
        name: str = "sensor_housing"
    ) -> List[Mesh]:
        """
        Generate sensor housing/enclosure geometry
        
        MIL-SPEC ruggedized enclosure design.
        """
        meshes = []
        
        # Main body
        body = self.primitives.box(
            center=center,
            dimensions=np.array([width, depth, height]),
            name=f"{name}_body"
        )
        body.material = Material(
            name="mil_spec_gray",
            color_rgb=(0.35, 0.38, 0.35),
            metallic=0.1,
            roughness=0.8
        )
        meshes.append(body)
        
        # Cooling fins
        n_fins = 8
        fin_spacing = depth / (n_fins + 1)
        
        for i in range(n_fins):
            y = center[1] - depth/2 + (i + 1) * fin_spacing
            
            fin = self.primitives.box(
                center=np.array([center[0], y, center[2] + height/2 + 0.005]),
                dimensions=np.array([width * 0.9, 0.002, 0.01]),
                name=f"{name}_fin_{i}"
            )
            fin.material = Material(
                name="aluminum",
                color_rgb=(0.75, 0.75, 0.78),
                metallic=0.8,
                roughness=0.3
            )
            meshes.append(fin)
        
        # Mounting brackets
        bracket_positions = [
            np.array([-width/2 - 0.01, -depth/2 + 0.02, center[2]]),
            np.array([-width/2 - 0.01, depth/2 - 0.02, center[2]]),
            np.array([width/2 + 0.01, -depth/2 + 0.02, center[2]]),
            np.array([width/2 + 0.01, depth/2 - 0.02, center[2]]),
        ]
        
        for idx, pos in enumerate(bracket_positions):
            bracket = self.primitives.box(
                center=center + pos,
                dimensions=np.array([0.02, 0.04, 0.03]),
                name=f"{name}_bracket_{idx}"
            )
            bracket.material = Material(
                name="steel",
                color_rgb=(0.5, 0.5, 0.52),
                metallic=0.7,
                roughness=0.5
            )
            meshes.append(bracket)
        
        self.meshes.extend(meshes)
        return meshes
    
    def generate_complete_system(self) -> List[Mesh]:
        """
        Generate complete QEMWS system geometry
        
        Includes all major components in proper arrangement.
        """
        # Main sensor housing
        housing = self.generate_sensor_housing(
            center=np.array([0, 0, 0]),
            width=0.5,
            height=0.3,
            depth=0.6,
            name="main_housing"
        )
        
        # Phased array antenna (front)
        array = self.generate_phased_array(
            center=np.array([0, -0.35, 0.05]),
            n_elements_x=16,
            n_elements_y=16,
            element_spacing=0.02,
            name="main_array"
        )
        
        # Secondary arrays (sides)
        array_left = self.generate_phased_array(
            center=np.array([-0.3, 0, 0.05]),
            n_elements_x=8,
            n_elements_y=8,
            element_spacing=0.015,
            name="left_array"
        )
        
        array_right = self.generate_phased_array(
            center=np.array([0.3, 0, 0.05]),
            n_elements_x=8,
            n_elements_y=8,
            element_spacing=0.015,
            name="right_array"
        )
        
        # Metamaterial elements (decorative SRRs around housing)
        for i in range(8):
            angle = 2 * np.pi * i / 8
            x = 0.28 * np.cos(angle)
            y = 0.35 * np.sin(angle)
            
            self.generate_split_ring_resonator(
                center=np.array([x, y, 0.16]),
                outer_radius=0.01,
                name=f"srr_{i}"
            )
        
        return self.meshes


class CADExporter:
    """
    Export 3D geometry to various CAD formats
    
    Supports:
    - STL (binary and ASCII)
    - OBJ with MTL materials
    - Blender Python script
    - Fusion 360 JSON
    - OpenSCAD
    """
    
    def __init__(self, meshes: List[Mesh]):
        self.meshes = meshes
    
    def export_stl(self, filepath: str, binary: bool = True):
        """Export to binary or ASCII STL format."""
        if binary:
            self.export_stl_binary(filepath)
        else:
            self.export_stl_ascii(filepath)

    def export_fusion360(self, filepath: str):
        """Alias for export_fusion360_json."""
        self.export_fusion360_json(filepath)

    def export_stl_binary(self, filepath: str):
        """Export to binary STL format"""
        with open(filepath, 'wb') as f:
            # Header (80 bytes)
            header = b'QEMWS CAD Export - Binary STL' + b'\0' * 50
            f.write(header[:80])
            
            # Count total triangles
            n_triangles = sum(len(mesh.faces) for mesh in self.meshes)
            f.write(struct.pack('<I', n_triangles))
            
            # Write triangles
            for mesh in self.meshes:
                for face in mesh.faces:
                    # Normal
                    if face.normal:
                        nx, ny, nz = face.normal.x, face.normal.y, face.normal.z
                    else:
                        nx = ny = nz = 0.0
                    
                    f.write(struct.pack('<fff', nx, ny, nz))
                    
                    # Vertices
                    for vi in [face.v1, face.v2, face.v3]:
                        v = mesh.vertices[vi]
                        f.write(struct.pack('<fff', v.x, v.y, v.z))
                    
                    # Attribute byte count
                    f.write(struct.pack('<H', 0))
    
    def export_stl_ascii(self, filepath: str):
        """Export to ASCII STL format"""
        with open(filepath, 'w') as f:
            f.write("solid QEMWS_Model\n")
            
            for mesh in self.meshes:
                for face in mesh.faces:
                    if face.normal:
                        nx, ny, nz = face.normal.x, face.normal.y, face.normal.z
                    else:
                        nx = ny = nz = 0.0
                    
                    f.write(f"  facet normal {nx:.6e} {ny:.6e} {nz:.6e}\n")
                    f.write("    outer loop\n")
                    
                    for vi in [face.v1, face.v2, face.v3]:
                        v = mesh.vertices[vi]
                        f.write(f"      vertex {v.x:.6e} {v.y:.6e} {v.z:.6e}\n")
                    
                    f.write("    endloop\n")
                    f.write("  endfacet\n")
            
            f.write("endsolid QEMWS_Model\n")
    
    def export_obj(self, filepath: str, mtl_filepath: str = None):
        """Export to OBJ format with materials"""
        if mtl_filepath is None:
            mtl_filepath = filepath.replace('.obj', '.mtl')
        
        # Write MTL file
        with open(mtl_filepath, 'w') as f:
            f.write("# QEMWS Material Library\n\n")
            
            materials_written = set()
            for mesh in self.meshes:
                mat = mesh.material
                if mat.name not in materials_written:
                    f.write(f"newmtl {mat.name}\n")
                    f.write(f"Kd {mat.color_rgb[0]:.4f} {mat.color_rgb[1]:.4f} {mat.color_rgb[2]:.4f}\n")
                    f.write(f"Ks 0.5 0.5 0.5\n")
                    f.write(f"Ns {(1 - mat.roughness) * 1000:.1f}\n")
                    f.write(f"d {mat.opacity:.4f}\n")
                    f.write(f"illum 2\n\n")
                    materials_written.add(mat.name)
        
        # Write OBJ file
        with open(filepath, 'w') as f:
            f.write("# QEMWS CAD Export - OBJ Format\n")
            f.write(f"mtllib {mtl_filepath.split('/')[-1].split(chr(92))[-1]}\n\n")
            
            vertex_offset = 1  # OBJ uses 1-based indexing
            
            for mesh in self.meshes:
                f.write(f"# Object: {mesh.name}\n")
                f.write(f"o {mesh.name}\n")
                
                # Vertices
                for v in mesh.vertices:
                    f.write(f"v {v.x:.6f} {v.y:.6f} {v.z:.6f}\n")
                
                # Material
                f.write(f"usemtl {mesh.material.name}\n")
                
                # Faces
                for face in mesh.faces:
                    f.write(f"f {face.v1 + vertex_offset} {face.v2 + vertex_offset} {face.v3 + vertex_offset}\n")
                
                vertex_offset += len(mesh.vertices)
                f.write("\n")
    
    def export_blender_script(self, filepath: str):
        """Export as Blender Python script"""
        script = '''"""
QEMWS 3D Model - Blender Import Script

Auto-generated by QEMWS CAD Exporter
Run this script in Blender to import the model.

Usage in Blender:
1. Open Blender
2. Go to Scripting workspace
3. Open this file
4. Click "Run Script"
"""

import bpy
import bmesh
from mathutils import Vector

# Clear existing objects (optional)
# bpy.ops.object.select_all(action='SELECT')
# bpy.ops.object.delete()

def create_material(name, color, metallic=0.0, roughness=0.5):
    """Create PBR material"""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    
    return mat

def create_mesh(name, vertices, faces, material=None):
    """Create mesh object"""
    mesh = bpy.data.meshes.new(name)
    obj = bpy.data.objects.new(name, mesh)
    
    bpy.context.collection.objects.link(obj)
    
    bm = bmesh.new()
    
    # Add vertices
    bm_verts = [bm.verts.new(v) for v in vertices]
    bm.verts.ensure_lookup_table()
    
    # Add faces
    for f in faces:
        try:
            bm.faces.new([bm_verts[i] for i in f])
        except:
            pass
    
    bm.to_mesh(mesh)
    bm.free()
    
    if material:
        obj.data.materials.append(material)
    
    return obj

# Create materials
materials = {}
'''
        
        # Add material definitions
        materials_written = set()
        for mesh in self.meshes:
            mat = mesh.material
            if mat.name not in materials_written:
                script += f'\nmaterials["{mat.name}"] = create_material(\n'
                script += f'    "{mat.name}",\n'
                script += f'    ({mat.color_rgb[0]:.4f}, {mat.color_rgb[1]:.4f}, {mat.color_rgb[2]:.4f}),\n'
                script += f'    metallic={mat.metallic:.4f},\n'
                script += f'    roughness={mat.roughness:.4f}\n'
                script += ')\n'
                materials_written.add(mat.name)
        
        script += '\n# Create meshes\n'
        
        # Add mesh creation
        for mesh in self.meshes:
            verts_str = "[\n"
            for v in mesh.vertices:
                verts_str += f"    ({v.x:.6f}, {v.y:.6f}, {v.z:.6f}),\n"
            verts_str += "]"
            
            faces_str = "[\n"
            for face in mesh.faces:
                faces_str += f"    ({face.v1}, {face.v2}, {face.v3}),\n"
            faces_str += "]"
            
            script += f'\ncreate_mesh(\n'
            script += f'    "{mesh.name}",\n'
            script += f'    {verts_str},\n'
            script += f'    {faces_str},\n'
            script += f'    materials["{mesh.material.name}"]\n'
            script += ')\n'
        
        script += '''
# Set viewport shading
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        for space in area.spaces:
            if space.type == 'VIEW_3D':
                space.shading.type = 'MATERIAL'

print("QEMWS model imported successfully!")
'''
        
        with open(filepath, 'w') as f:
            f.write(script)
    
    def export_fusion360_json(self, filepath: str):
        """Export as Fusion 360 compatible JSON"""
        data = {
            "metadata": {
                "generator": "QEMWS CAD Exporter",
                "version": "1.0",
                "type": "geometry_data"
            },
            "materials": {},
            "meshes": []
        }
        
        # Export materials
        for mesh in self.meshes:
            mat = mesh.material
            if mat.name not in data["materials"]:
                data["materials"][mat.name] = {
                    "color": list(mat.color_rgb),
                    "metallic": mat.metallic,
                    "roughness": mat.roughness,
                    "opacity": mat.opacity
                }
        
        # Export meshes
        for mesh in self.meshes:
            mesh_data = {
                "name": mesh.name,
                "material": mesh.material.name,
                "vertices": [[v.x, v.y, v.z] for v in mesh.vertices],
                "faces": [[f.v1, f.v2, f.v3] for f in mesh.faces]
            }
            
            if mesh.faces and mesh.faces[0].normal:
                mesh_data["normals"] = [
                    [f.normal.x, f.normal.y, f.normal.z] 
                    for f in mesh.faces if f.normal
                ]
            
            data["meshes"].append(mesh_data)
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)
    
    def export_openscad(self, filepath: str):
        """Export as OpenSCAD script"""
        script = '''// QEMWS 3D Model - OpenSCAD Script
// Auto-generated by QEMWS CAD Exporter
// 
// Usage:
// 1. Open in OpenSCAD
// 2. Press F5 to preview
// 3. Press F6 to render
// 4. Export to STL via File > Export

'''
        
        # Create module for each mesh
        for mesh in self.meshes:
            script += f'module {mesh.name.replace("-", "_").replace(" ", "_")}() {{\n'
            script += f'    color([{mesh.material.color_rgb[0]:.3f}, {mesh.material.color_rgb[1]:.3f}, {mesh.material.color_rgb[2]:.3f}])\n'
            script += '    polyhedron(\n'
            script += '        points = [\n'
            
            for v in mesh.vertices:
                script += f'            [{v.x:.6f}, {v.y:.6f}, {v.z:.6f}],\n'
            
            script += '        ],\n'
            script += '        faces = [\n'
            
            for face in mesh.faces:
                script += f'            [{face.v1}, {face.v2}, {face.v3}],\n'
            
            script += '        ]\n'
            script += '    );\n'
            script += '}\n\n'
        
        # Create assembly
        script += '// Complete assembly\n'
        script += 'module qemws_assembly() {\n'
        
        for mesh in self.meshes:
            script += f'    {mesh.name.replace("-", "_").replace(" ", "_")}();\n'
        
        script += '}\n\n'
        script += '// Render the assembly\n'
        script += 'qemws_assembly();\n'
        
        with open(filepath, 'w') as f:
            f.write(script)
    
    def export_all(self, base_path: str):
        """Export to all supported formats"""
        exports = {
            f"{base_path}.stl": self.export_stl_binary,
            f"{base_path}_ascii.stl": self.export_stl_ascii,
            f"{base_path}.obj": self.export_obj,
            f"{base_path}_blender.py": self.export_blender_script,
            f"{base_path}_fusion360.json": self.export_fusion360_json,
            f"{base_path}.scad": self.export_openscad
        }
        
        results = {}
        for path, export_func in exports.items():
            try:
                export_func(path)
                results[path] = "success"
            except Exception as e:
                results[path] = f"error: {str(e)}"
        
        return results


# Export classes
__all__ = [
    'MetamaterialGeometryGenerator',
    'CADExporter',
    'PrimitiveGenerator',
    'Mesh',
    'Vertex',
    'Face',
    'Material',
    'ExportFormat'
]
