"""Shared PyVista PBR + PIL HUD rendering utilities for QEMWS platform showcases.

Provides consistent aerospace-grade 3D CAD rendering, real OpenCASCADE ``.glb``
assembly mounting with PBR materials, parametric loft/airfoil geometry builders,
and crisp anti-aliased HUD/blueprint compositing for all five tactical domain
integration scenes in ``cad_simulations/``.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import pyvista as pv
import trimesh

REPO_ROOT = Path(__file__).resolve().parent.parent
GLB_DIR = REPO_ROOT / "cad_output" / "glb"


# ---------------------------------------------------------------------------
# Color palette (aligned with QEMWS dark aerospace CAD studio theme)
# ---------------------------------------------------------------------------

BG_DEEP = (6, 11, 22)
BG_TOP = "#040812"
BG_BOT = "#0d1a2e"
PANEL_BG = (9, 15, 28, 238)
PANEL_BORDER = (46, 98, 148, 175)
ACCENT_CYAN = (56, 189, 248)
ACCENT_CYAN_SOFT = (103, 232, 249)
ACCENT_GOLD = (250, 204, 21)
ACCENT_EMERALD = (52, 211, 153)
ACCENT_AMBER = (251, 146, 60)
ACCENT_RED = (248, 113, 113)
ACCENT_MAGENTA = (232, 121, 249)
TEXT_PRIMARY = (241, 245, 249)
TEXT_MUTED = (148, 163, 184)
TEXT_DIM = (100, 116, 139)


# ---------------------------------------------------------------------------
# Typography loader
# ---------------------------------------------------------------------------

def load_fonts() -> Dict[str, ImageFont.ImageFont]:
    """Load crisp system fonts with clean cross-platform DejaVu fallback."""
    specs = {
        "title": (("C:/Windows/Fonts/segoeuib.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), 29),
        "subtitle": (("C:/Windows/Fonts/consola.ttf", "DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), 14),
        "badge": (("C:/Windows/Fonts/consolab.ttf", "DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"), 13),
        "card_title": (("C:/Windows/Fonts/segoeuib.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), 16),
        "sec_hdr": (("C:/Windows/Fonts/consolab.ttf", "DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"), 12),
        "label": (("C:/Windows/Fonts/consola.ttf", "DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), 12),
        "label_bold": (("C:/Windows/Fonts/consolab.ttf", "DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"), 12),
        "small": (("C:/Windows/Fonts/consola.ttf", "DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), 11),
        "small_bold": (("C:/Windows/Fonts/consolab.ttf", "DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"), 11),
        "callout": (("C:/Windows/Fonts/segoeuib.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"), 13),
        "callout_sub": (("C:/Windows/Fonts/consola.ttf", "DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), 11),
        "dim": (("C:/Windows/Fonts/consolab.ttf", "DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"), 13),
        "footer": (("C:/Windows/Fonts/consola.ttf", "DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"), 12),
    }
    out: Dict[str, ImageFont.ImageFont] = {}
    for key, (candidates, size) in specs.items():
        loaded = None
        for path in candidates:
            try:
                loaded = ImageFont.truetype(path, size)
                break
            except OSError:
                continue
        out[key] = loaded if loaded is not None else ImageFont.load_default()
    return out


# ---------------------------------------------------------------------------
# Transform & PyVista mesh conversion helpers
# ---------------------------------------------------------------------------

def make_transform(
    scale: float | Tuple[float, float, float] = 1.0,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
    rot_z_deg: float = 0.0,
    translate: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """Build a 4x4 homogeneous transform: translate * Rz * Ry * Rx * scale."""
    sx, sy, sz = (scale, scale, scale) if isinstance(scale, (int, float)) else scale
    S = np.diag([sx, sy, sz, 1.0]).astype(np.float64)

    rx, ry, rz = np.radians([rot_x_deg, rot_y_deg, rot_z_deg])
    Rx = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, math.cos(rx), -math.sin(rx), 0.0],
        [0.0, math.sin(rx), math.cos(rx), 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    Ry = np.array([
        [math.cos(ry), 0.0, math.sin(ry), 0.0],
        [0.0, 1.0, 0.0, 0.0],
        [-math.sin(ry), 0.0, math.cos(ry), 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    Rz = np.array([
        [math.cos(rz), -math.sin(rz), 0.0, 0.0],
        [math.sin(rz), math.cos(rz), 0.0, 0.0],
        [0.0, 0.0, 1.0, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ])
    T = np.eye(4, dtype=np.float64)
    T[:3, 3] = translate
    return T @ Rz @ Ry @ Rx @ S


def trimesh_to_polydata(
    mesh: trimesh.Trimesh,
    feature_angle: float = 35.0,
) -> pv.PolyData:
    """Convert a Trimesh into a PyVista PolyData with crease-preserving normals."""
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    if len(faces) == 0:
        return pv.PolyData()
    pv_faces = np.column_stack([np.full(len(faces), 3, dtype=np.int64), faces]).ravel()
    pd = pv.PolyData(verts, pv_faces)
    if feature_angle > 0:
        pd = pd.compute_normals(
            cell_normals=False,
            point_normals=True,
            split_vertices=True,
            feature_angle=feature_angle,
            consistent_normals=True,
            auto_orient_normals=False,
        )
    else:
        pd = pd.compute_normals(cell_normals=False, point_normals=True, consistent_normals=True)
    return pd


def create_plotter(
    window_size: Tuple[int, int] = (1220, 944),
    bg_bottom: str = BG_BOT,
    bg_top: str = BG_TOP,
    off_screen: bool = True,
    bright_studio: bool = False,
) -> pv.Plotter:
    """Create a configured PBR studio PyVista plotter with 3-point + rim lighting."""
    pl = pv.Plotter(off_screen=off_screen, window_size=window_size)
    pl.set_background(bg_bottom, top=bg_top)
    try:
        pl.enable_anti_aliasing("ssaa")
    except Exception:
        try:
            pl.enable_anti_aliasing("msaa")
        except Exception:
            pass

    pl.remove_all_lights()
    mul = 1.45 if bright_studio else 1.15
    # Warm-neutral studio key light
    key = pv.Light(position=(18.0, 22.0, 28.0), focal_point=(0.0, 0.0, 0.0), color="#fff7ed", intensity=1.28 * mul)
    key.positional = False
    pl.add_light(key)
    # Cool sky fill light
    fill = pv.Light(position=(-24.0, -18.0, 14.0), focal_point=(0.0, 0.0, 0.0), color="#bfdbfe", intensity=0.82 * mul)
    fill.positional = False
    pl.add_light(fill)
    # Crisp cyan rim backlight for silhouette separation
    rim = pv.Light(position=(-18.0, 20.0, 12.0), focal_point=(0.0, 0.0, 0.0), color="#38bdf8", intensity=0.68 * mul)
    rim.positional = False
    pl.add_light(rim)
    # Strong soft upward bounce light so undersides (pods, belly, windows) read clearly
    bounce = pv.Light(position=(8.0, -16.0, -22.0), focal_point=(0.0, 0.0, 0.0), color="#cbd5e1", intensity=0.72 * mul)
    bounce.positional = False
    pl.add_light(bounce)

    return pl


def add_pbr_mesh(
    pl: pv.Plotter,
    mesh: trimesh.Trimesh | pv.PolyData,
    color: str | Tuple[float, float, float] = "#64748b",
    metallic: float = 0.5,
    roughness: float = 0.38,
    opacity: float = 1.0,
    feature_angle: float = 35.0,
    specular: float = 0.4,
    smooth_shading: bool = True,
    pbr: bool = True,
    show_edges: bool = False,
    edge_color: str = "#1e293b",
) -> None:
    """Add a mesh with consistent PBR shading to a PyVista plotter."""
    pd = trimesh_to_polydata(mesh, feature_angle=feature_angle) if isinstance(mesh, trimesh.Trimesh) else mesh
    if pd.n_cells == 0:
        return
    kwargs = dict(
        color=color,
        opacity=opacity,
        smooth_shading=smooth_shading,
        show_edges=show_edges,
        edge_color=edge_color,
    )
    if pbr and opacity >= 0.99:
        kwargs.update(pbr=True, metallic=metallic, roughness=roughness)
    else:
        kwargs.update(specular=specular, specular_power=24.0 + (1.0 - roughness) * 60.0)
    pl.add_mesh(pd, **kwargs)


def add_glb_assembly(
    pl: pv.Plotter,
    glb_name: str,
    transform: Optional[np.ndarray] = None,
    glow_radome: bool = True,
    opacity_override: Optional[float] = None,
    highlight_gold: bool = False,
) -> np.ndarray:
    """Load a real QEMWS OpenCASCADE B-Rep ``.glb`` and add every part with PBR materials.

    Returns the transformed world-space bounding box ``(2, 3)``.
    """
    glb_path = GLB_DIR / glb_name
    scene = trimesh.load(str(glb_path))
    if isinstance(scene, trimesh.Trimesh):
        items = [("part", scene)]
    else:
        items = list(scene.geometry.items())

    all_min = np.array([np.inf, np.inf, np.inf], dtype=np.float64)
    all_max = np.array([-np.inf, -np.inf, -np.inf], dtype=np.float64)

    for part_name, geom in items:
        g = geom.copy()
        if transform is not None:
            g.apply_transform(transform)
        b = g.bounds
        all_min = np.minimum(all_min, b[0])
        all_max = np.maximum(all_max, b[1])

        mat = getattr(g.visual, "material", None)
        bc = getattr(mat, "baseColorFactor", None)
        mf = getattr(mat, "metallicFactor", None)
        rf = getattr(mat, "roughnessFactor", None)

        if bc is not None and len(bc) >= 4:
            rgb = (float(bc[0]) / 255.0, float(bc[1]) / 255.0, float(bc[2]) / 255.0)
            alpha = float(bc[3]) / 255.0
        else:
            rgb = (0.55, 0.62, 0.70)
            alpha = 1.0

        metallic = float(mf) if mf is not None else 0.72
        roughness = float(rf) if rf is not None else 0.34
        name_l = part_name.lower()

        if highlight_gold and ("hull" in name_l or "shell" in name_l):
            rgb = (0.30, 0.37, 0.46)
            metallic = 0.85
            roughness = 0.28

        if glow_radome and ("diamond" in name_l or "radome" in name_l):
            rgb = (0.18, 0.94, 0.88)
            alpha = min(alpha, 0.62)
            metallic = 0.12
            roughness = 0.10

        if opacity_override is not None:
            alpha = opacity_override

        add_pbr_mesh(
            pl,
            g,
            color=rgb,
            metallic=metallic,
            roughness=roughness,
            opacity=alpha,
            feature_angle=38.0,
            pbr=(alpha >= 0.99),
        )

    return np.vstack([all_min, all_max])


def project_world_to_pixel(
    pl: pv.Plotter,
    pt: Sequence[float],
    canvas_size: Tuple[int, int],
) -> Tuple[float, float]:
    """Project a 3D world coordinate into exact PIL image pixel coordinates."""
    import vtk  # local import keeps startup clean

    ren = pl.renderer
    coord = vtk.vtkCoordinate()
    coord.SetCoordinateSystemToWorld()
    coord.SetValue(float(pt[0]), float(pt[1]), float(pt[2]))
    disp = coord.GetComputedDoubleDisplayValue(ren)
    _w, h = canvas_size
    return (float(disp[0]), float(h - disp[1]))


# ---------------------------------------------------------------------------
# Parametric watertight 3D CAD geometry builders
# ---------------------------------------------------------------------------

def loft_sections(
    sections: Sequence[np.ndarray],
    cap_start: bool = True,
    cap_end: bool = True,
) -> trimesh.Trimesh:
    """Loft a sequence of closed 3D contour rings ``(M, 3)`` into a manifold mesh."""
    rings = [np.asarray(s, dtype=np.float64) for s in sections]
    n_sec = len(rings)
    m = len(rings[0])
    verts = np.vstack(rings)
    faces: List[List[int]] = []

    for i in range(n_sec - 1):
        b0 = i * m
        b1 = (i + 1) * m
        for j in range(m):
            jn = (j + 1) % m
            faces.append([b0 + j, b1 + j, b1 + jn])
            faces.append([b0 + j, b1 + jn, b0 + jn])

    extra_verts = []
    if cap_start:
        c0 = rings[0].mean(axis=0)
        idx0 = len(verts) + len(extra_verts)
        extra_verts.append(c0)
        for j in range(m):
            jn = (j + 1) % m
            faces.append([idx0, jn, j])
    if cap_end:
        c1 = rings[-1].mean(axis=0)
        idx1 = len(verts) + len(extra_verts)
        extra_verts.append(c1)
        base = (n_sec - 1) * m
        for j in range(m):
            jn = (j + 1) % m
            faces.append([idx1, base + j, base + jn])

    if extra_verts:
        verts = np.vstack([verts, np.asarray(extra_verts)])
    mesh = trimesh.Trimesh(vertices=verts, faces=np.asarray(faces, dtype=np.int64), process=True)
    trimesh.repair.fix_normals(mesh)
    return mesh


def superellipse_ring(
    x: float,
    ry: float,
    rz: float,
    z_center: float = 0.0,
    y_center: float = 0.0,
    power: float = 2.0,
    n: int = 48,
    flat_bottom: float = 1.0,
) -> np.ndarray:
    """Create a closed YZ cross-section ring at station ``x``."""
    theta = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    ct = np.cos(theta)
    st = np.sin(theta)
    exp = 2.0 / power
    y = y_center + np.sign(ct) * (np.abs(ct) ** exp) * ry
    z_raw = np.sign(st) * (np.abs(st) ** exp) * rz
    z = np.where(z_raw < 0, z_raw * flat_bottom, z_raw) + z_center
    xs = np.full(n, x, dtype=np.float64)
    return np.column_stack([xs, y, z])


def naca_airfoil_points(chord: float, thickness_ratio: float = 0.10, n: int = 24) -> np.ndarray:
    """Return symmetric NACA 4-digit airfoil contour ``(2*n-2, 2)`` in (x, t)."""
    beta = np.linspace(0.0, np.pi, n)
    xc = 0.5 * (1.0 - np.cos(beta))
    yt = 5.0 * thickness_ratio * (
        0.2969 * np.sqrt(np.clip(xc, 0.0, 1.0))
        - 0.1260 * xc
        - 0.3516 * xc**2
        + 0.2843 * xc**3
        - 0.1036 * xc**4
    )
    upper = np.column_stack([xc * chord, yt * chord])
    lower = np.column_stack([xc[-2:0:-1] * chord, -yt[-2:0:-1] * chord])
    return np.vstack([upper, lower])


def make_airfoil_wing(
    root_le: Sequence[float],
    tip_le: Sequence[float],
    root_chord: float,
    tip_chord: float,
    thickness_root: float = 0.09,
    thickness_tip: float = 0.06,
    twist_tip_deg: float = 0.0,
    vertical: bool = False,
    n_profile: int = 20,
) -> trimesh.Trimesh:
    """Build a crisp closed airfoil wing/stabilizer/fin between root and tip stations."""
    r0 = np.asarray(root_le, dtype=np.float64)
    t0 = np.asarray(tip_le, dtype=np.float64)
    prof_r = naca_airfoil_points(root_chord, thickness_root, n=n_profile)
    prof_t = naca_airfoil_points(tip_chord, thickness_tip, n=n_profile)

    if abs(twist_tip_deg) > 1e-4:
        a = math.radians(twist_tip_deg)
        c, s = math.cos(a), math.sin(a)
        R = np.array([[c, -s], [s, c]])
        prof_t = prof_t @ R.T

    def _place(origin: np.ndarray, prof: np.ndarray) -> np.ndarray:
        pts = np.zeros((len(prof), 3), dtype=np.float64)
        pts[:, 0] = origin[0] + prof[:, 0]
        if vertical:
            pts[:, 1] = origin[1] + prof[:, 1]
            pts[:, 2] = origin[2]
        else:
            pts[:, 1] = origin[1]
            pts[:, 2] = origin[2] + prof[:, 1]
        return pts

    # Intermediate rib keeps shading crisp across long swept spans
    pm = 0.5 * (_place(r0, prof_r) + _place(t0, prof_t))
    return loft_sections([_place(r0, prof_r), pm, _place(t0, prof_t)], cap_start=True, cap_end=True)


def make_translucent_beam_cone(
    origin: Sequence[float],
    direction: Sequence[float],
    length: float,
    half_angle_deg: float,
    resolution: int = 48,
) -> pv.PolyData:
    """Create a smooth open-ended volumetric scan cone mesh directed from ``origin``."""
    orig = np.asarray(origin, dtype=np.float64)
    d = np.asarray(direction, dtype=np.float64)
    d /= np.linalg.norm(d)
    r_end = length * math.tan(math.radians(half_angle_deg))
    center = orig + d * (length * 0.5)
    # PyVista cone points from tip at +direction to base at -direction, so negate direction
    cone = pv.Cone(
        center=center,
        direction=-d,
        height=length,
        radius=r_end,
        resolution=resolution,
        capping=False,
    )
    return cone


def make_ocean_surface(
    x_range: Tuple[float, float],
    y_range: Tuple[float, float],
    z_level: float = 0.0,
    nx: int = 100,
    ny: int = 70,
    wave_amp: float = 0.14,
    wake_center: Optional[Tuple[float, float]] = None,
    wake_dir: Tuple[float, float] = (1.0, 0.0),
) -> pv.StructuredGrid:
    """Create a rippling ocean surface mesh with optional Kelvin V-wake shading scalar."""
    xs = np.linspace(x_range[0], x_range[1], nx)
    ys = np.linspace(y_range[0], y_range[1], ny)
    X, Y = np.meshgrid(xs, ys)
    Z = (
        z_level
        + wave_amp * np.sin(X * 0.24 + Y * 0.11)
        + wave_amp * 0.55 * np.cos(X * 0.58 - Y * 0.42)
        + wave_amp * 0.25 * np.sin(X * 1.15 + Y * 0.90)
    )
    foam = np.zeros_like(X)
    if wake_center is not None:
        dx = (X - wake_center[0]) * wake_dir[0] + (Y - wake_center[1]) * wake_dir[1]
        dy = -(X - wake_center[0]) * wake_dir[1] + (Y - wake_center[1]) * wake_dir[0]
        # Classic narrow Kelvin wake behind stern
        behind = dx > 0
        expected_w = 0.55 + 0.28 * np.maximum(dx, 0.0)
        dist_edge = np.abs(np.abs(dy) - expected_w)
        foam = np.where(
            behind,
            np.exp(-(dist_edge**2) / 1.4) * np.exp(-dx / 22.0) * 0.72
            + np.exp(-(dy**2) / (0.8 + 0.05 * np.maximum(dx, 0.0))) * np.exp(-dx / 12.0) * 0.85,
            0.0,
        )
        Z += foam * wave_amp * 0.85
    grid = pv.StructuredGrid(X, Y, Z)
    grid["foam"] = foam.ravel(order="F")
    grid = grid.extract_surface(algorithm="dataset_surface")
    return grid


# ---------------------------------------------------------------------------
# Crisp PIL HUD, Blueprint & Callout Compositing
# ---------------------------------------------------------------------------

def make_canvas(width: int = 1920, height: int = 1080) -> Image.Image:
    """Create a deep aerospace studio canvas with subtle radial depth gradient."""
    y = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, width, dtype=np.float32)[None, :]
    r = np.zeros((height, width), dtype=np.float32) + 5.0 + 9.0 * y
    g = np.zeros((height, width), dtype=np.float32) + 9.0 + 16.0 * y
    b = np.zeros((height, width), dtype=np.float32) + 19.0 + 27.0 * y
    glow = np.exp(-2.6 * ((x + 0.28) ** 2 + (y - 0.50) ** 2)) * 18.0
    arr = np.stack([
        np.clip(r + glow * 0.4, 0, 255),
        np.clip(g + glow * 0.8, 0, 255),
        np.clip(b + glow * 1.4, 0, 255),
    ], axis=-1).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


def draw_frame_chrome(
    canvas: Image.Image,
    fonts: Dict[str, ImageFont.ImageFont],
    title: str,
    subtitle: str,
    domain_badge: str,
    status_badge: str,
    footer_left: str,
    footer_right: str = "QEMWS // Runtime-Slayers CAD Integration Suite",
    accent_rgb: Tuple[int, int, int] = ACCENT_CYAN,
) -> None:
    """Draw aerospace header bar, divider hairline, domain pills, and footer."""
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas, "RGBA")

    # Header bar
    draw.rectangle([(0, 0), (w, 80)], fill=(5, 10, 20, 240))
    draw.line([(0, 80), (w, 80)], fill=(*accent_rgb, 185), width=2)
    # Subtle left accent tick
    draw.rectangle([(0, 0), (6, 80)], fill=(*accent_rgb, 255))

    draw.text((28, 13), title, font=fonts["title"], fill=(*TEXT_PRIMARY, 255))
    draw.text((30, 51), subtitle, font=fonts["subtitle"], fill=(*ACCENT_CYAN_SOFT, 235))

    # Right badges
    bx_right = w - 24
    st_w = int(draw.textlength(status_badge, font=fonts["badge"])) + 28
    draw.rounded_rectangle(
        [(bx_right - st_w, 22), (bx_right, 56)],
        radius=5,
        fill=(6, 48, 38, 225),
        outline=(*ACCENT_EMERALD, 210),
        width=1,
    )
    draw.ellipse([(bx_right - st_w + 10, 35), (bx_right - st_w + 18, 43)], fill=(*ACCENT_EMERALD, 255))
    draw.text((bx_right - st_w + 24, 31), status_badge, font=fonts["badge"], fill=(*ACCENT_EMERALD, 255))

    dm_x1 = bx_right - st_w - 12
    dm_w = int(draw.textlength(domain_badge, font=fonts["badge"])) + 24
    draw.rounded_rectangle(
        [(dm_x1 - dm_w, 22), (dm_x1, 56)],
        radius=5,
        fill=(12, 26, 48, 225),
        outline=(*accent_rgb, 195),
        width=1,
    )
    draw.text((dm_x1 - dm_w + 12, 31), domain_badge, font=fonts["badge"], fill=(*accent_rgb, 255))

    # Footer bar
    draw.rectangle([(0, h - 42), (w, h)], fill=(5, 10, 20, 240))
    draw.line([(0, h - 42), (w, h - 42)], fill=(42, 68, 102, 205), width=1)
    draw.text((24, h - 29), footer_left, font=fonts["footer"], fill=(*TEXT_MUTED, 245))
    fr_w = draw.textlength(footer_right, font=fonts["footer"])
    draw.text((w - fr_w - 24, h - 29), footer_right, font=fonts["footer"], fill=(*accent_rgb, 230))


def draw_panel_card(
    canvas: Image.Image,
    rect: Tuple[int, int, int, int],
    title: str,
    fonts: Dict[str, ImageFont.ImageFont],
    accent_rgb: Tuple[int, int, int] = ACCENT_CYAN,
) -> Tuple[int, int, int, int]:
    """Draw a framed glassmorphic engineering card and return its inner content box."""
    x0, y0, x1, y1 = rect
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.rounded_rectangle([(x0, y0), (x1, y1)], radius=8, fill=PANEL_BG, outline=PANEL_BORDER, width=1)
    draw.rectangle([(x0 + 1, y0 + 1), (x1 - 1, y0 + 34)], fill=(14, 24, 42, 235))
    draw.line([(x0 + 1, y0 + 34), (x1 - 1, y0 + 34)], fill=(*accent_rgb, 110), width=1)
    draw.rectangle([(x0 + 12, y0 + 11), (x0 + 17, y0 + 24)], fill=(*accent_rgb, 255))
    draw.text((x0 + 25, y0 + 8), title, font=fonts["card_title"], fill=(*TEXT_PRIMARY, 255))
    return (x0 + 16, y0 + 42, x1 - 16, y1 - 14)


def draw_callout(
    canvas: Image.Image,
    anchor: Tuple[float, float],
    label_pos: Tuple[float, float],
    title: str,
    subtitle: str,
    fonts: Dict[str, ImageFont.ImageFont],
    color: Tuple[int, int, int] = ACCENT_CYAN,
    align: str = "left",
    vp_offset: Tuple[int, int] = (0, 0),
    vp_bounds: Optional[Tuple[int, int, int, int]] = None,
) -> None:
    """Draw a sharp glowing HUD leader line from a 3D projected anchor to a framed tag."""
    ax = anchor[0] + vp_offset[0]
    ay = anchor[1] + vp_offset[1]
    lx = label_pos[0] + vp_offset[0]
    ly = label_pos[1] + vp_offset[1]

    if vp_bounds is not None:
        vx0, vy0, vx1, vy1 = vp_bounds
        if not (vx0 <= ax <= vx1 and vy0 <= ay <= vy1):
            return

    draw = ImageDraw.Draw(canvas, "RGBA")
    tw = max(draw.textlength(title, font=fonts["callout"]), draw.textlength(subtitle, font=fonts["callout_sub"]))
    pad_x = 10
    bw = int(tw + pad_x * 2)
    bh = 39 if subtitle else 24

    if align == "right":
        bx0 = int(lx - bw)
    elif align == "center":
        bx0 = int(lx - bw / 2)
    else:
        bx0 = int(lx)
    by0 = int(ly - bh / 2)

    if vp_bounds is not None:
        vx0, vy0, vx1, vy1 = vp_bounds
        bx0 = max(vx0 + 8, min(bx0, vx1 - bw - 8))
        by0 = max(vy0 + 8, min(by0, vy1 - bh - 8))

    bx1, by1 = bx0 + bw, by0 + bh
    elbow_x = bx0 if align != "right" else bx1
    elbow_y = (by0 + by1) // 2

    # Crisp dark halo behind leader line for readability over bright highlights
    draw.line([(ax, ay), (elbow_x, elbow_y)], fill=(4, 8, 16, 200), width=4)
    draw.line([(ax, ay), (elbow_x, elbow_y)], fill=(*color, 215), width=2)
    draw.ellipse([(ax - 6, ay - 6), (ax + 6, ay + 6)], fill=(4, 8, 16, 220), outline=(*color, 255), width=2)
    draw.ellipse([(ax - 2.5, ay - 2.5), (ax + 2.5, ay + 2.5)], fill=(*color, 255))

    draw.rounded_rectangle(
        [(bx0, by0), (bx1, by1)],
        radius=5,
        fill=(6, 12, 24, 232),
        outline=(*color, 195),
        width=1,
    )
    draw.text((bx0 + pad_x, by0 + 5), title, font=fonts["callout"], fill=(*color, 255))
    if subtitle:
        draw.text((bx0 + pad_x, by0 + 21), subtitle, font=fonts["callout_sub"], fill=(*TEXT_PRIMARY, 235))


def draw_dimension_arrow(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    p1: Tuple[float, float],
    label: str,
    font: ImageFont.ImageFont,
    color: Tuple[int, int, int] = ACCENT_CYAN_SOFT,
    label_offset: Tuple[float, float] = (0, -14),
    ticks: bool = True,
) -> None:
    """Draw a CAD-style double-headed dimension arrow with crisp label."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    dist = math.hypot(dx, dy)
    if dist < 1e-3:
        return
    ux, uy = dx / dist, dy / dist
    nx, ny = -uy, ux

    draw.line([(x0, y0), (x1, y1)], fill=(*color, 225), width=2)
    for px, py, sgn in ((x0, y0, 1.0), (x1, y1, -1.0)):
        ax = px + sgn * ux * 9.0
        ay = py + sgn * uy * 9.0
        draw.polygon([(px, py), (ax + nx * 4.5, ay + ny * 4.5), (ax - nx * 4.5, ay - ny * 4.5)], fill=(*color, 245))
        if ticks:
            draw.line([(px - nx * 7, py - ny * 7), (px + nx * 7, py + ny * 7)], fill=(*color, 140), width=1)

    mx = 0.5 * (x0 + x1) + label_offset[0]
    my = 0.5 * (y0 + y1) + label_offset[1]
    tw = draw.textlength(label, font=font)
    draw.rounded_rectangle([(mx - tw / 2 - 5, my - 9), (mx + tw / 2 + 5, my + 8)], radius=3, fill=(8, 14, 26, 235))
    draw.text((mx - tw / 2, my - 7), label, font=font, fill=(*color, 255))


def draw_spec_sections(
    canvas: Image.Image,
    content_box: Tuple[int, int, int, int],
    sections: Sequence[Tuple[str, Sequence[Tuple[str, str, Tuple[int, int, int]]]]],
    fonts: Dict[str, ImageFont.ImageFont],
) -> None:
    """Render clean two-column monospace engineering specification sections."""
    x0, y0, x1, y1 = content_box
    draw = ImageDraw.Draw(canvas, "RGBA")
    total_rows = sum(1 + len(rows) for _, rows in sections)
    gap_sections = max(0, len(sections) - 1) * 10
    row_h = min(23.0, max(16.0, (y1 - y0 - gap_sections) / max(1, total_rows)))
    y = float(y0)

    for s_idx, (sec_title, rows) in enumerate(sections):
        if s_idx > 0:
            y += 4.0
            draw.line([(x0, int(y)), (x1, int(y))], fill=(40, 66, 96, 175), width=1)
            y += 6.0
        draw.text((x0, int(y)), sec_title, font=fonts["sec_hdr"], fill=(*ACCENT_CYAN, 245))
        y += row_h
        for label, value, val_color in rows:
            draw.text((x0 + 8, int(y)), label, font=fonts["label"], fill=(*TEXT_MUTED, 245))
            vw = draw.textlength(value, font=fonts["label_bold"])
            draw.text((x1 - vw - 4, int(y)), value, font=fonts["label_bold"], fill=(*val_color, 255))
            y += row_h


def draw_viewport_hud(
    canvas: Image.Image,
    vp_rect: Tuple[int, int, int, int],
    fonts: Dict[str, ImageFont.ImageFont],
    scale_text: str,
    note_text: str,
    accent_rgb: Tuple[int, int, int] = ACCENT_CYAN,
) -> None:
    """Add thin tactical corner brackets and subtle scale watermark over the 3D viewport."""
    x0, y0, x1, y1 = vp_rect
    draw = ImageDraw.Draw(canvas, "RGBA")
    draw.rectangle([(x0, y0), (x1, y1)], outline=(38, 72, 110, 155), width=1)
    bl = 18
    for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        draw.line([(cx, cy), (cx + sx * bl, cy)], fill=(*accent_rgb, 230), width=2)
        draw.line([(cx, cy), (cx, cy + sy * bl)], fill=(*accent_rgb, 230), width=2)

    # Bottom-left subtle viewport telemetry chip
    draw.rounded_rectangle([(x0 + 14, y1 - 36), (x0 + 14 + int(draw.textlength(scale_text, font=fonts["small"])) + 20, y1 - 12)], radius=4, fill=(6, 12, 24, 210), outline=(46, 88, 130, 145), width=1)
    draw.text((x0 + 24, y1 - 31), scale_text, font=fonts["small"], fill=(*TEXT_MUTED, 245))

    if note_text:
        nw = int(draw.textlength(note_text, font=fonts["small_bold"])) + 20
        draw.rounded_rectangle([(x1 - nw - 14, y0 + 14), (x1 - 14, y0 + 38)], radius=4, fill=(6, 12, 24, 210), outline=(*accent_rgb, 145), width=1)
        draw.text((x1 - nw - 4, y0 + 19), note_text, font=fonts["small_bold"], fill=(*ACCENT_CYAN_SOFT, 245))


def paste_viewport_image(
    canvas: Image.Image,
    img_arr: np.ndarray,
    rect: Tuple[int, int, int, int],
    soft_border_glow: bool = False,
) -> None:
    """Paste a PyVista screenshot array cleanly into ``rect`` with Lanczos resampling."""
    x0, y0, x1, y1 = rect
    tw, th = x1 - x0, y1 - y0
    pil = Image.fromarray(img_arr).convert("RGB")
    if pil.size != (tw, th):
        pil = pil.resize((tw, th), resample=Image.Resampling.LANCZOS)
    if soft_border_glow:
        mask = Image.new("L", (tw, th), 0)
        ImageDraw.Draw(mask).rounded_rectangle([(0, 0), (tw - 1, th - 1)], radius=6, fill=255)
        canvas.paste(pil, (x0, y0), mask)
    else:
        canvas.paste(pil, (x0, y0))


def add_glow_circle(
    canvas: Image.Image,
    center: Tuple[float, float],
    radius: float,
    color: Tuple[int, int, int],
    alpha: int = 165,
) -> None:
    """Composite a subtle soft radial glow (e.g., exhaust flare, laser intercept)."""
    r_pad = int(radius * 2.5)
    size = r_pad * 2 + 1
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    d.ellipse([(r_pad - radius, r_pad - radius), (r_pad + radius, r_pad + radius)], fill=(*color, alpha))
    layer = layer.filter(ImageFilter.GaussianBlur(radius=max(1.0, radius * 0.55)))
    canvas.alpha_composite(layer, (int(center[0] - r_pad), int(center[1] - r_pad)))


def new_overlay(canvas: Image.Image) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    """Create a transparent RGBA overlay layer for true alpha-composited fills."""
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    return ov, ImageDraw.Draw(ov, "RGBA")


def finish_output(
    canvas: Image.Image,
    save_path: Optional[str],
    show: bool = True,
) -> None:
    """Save crisp PNG output (or show preview if requested interactively)."""
    if save_path:
        out = Path(save_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        canvas.convert("RGB").save(str(out), format="PNG", optimize=True)
        print(f"  [SAVED] {out} ({canvas.size[0]}x{canvas.size[1]})")
    elif show:
        canvas.show()
