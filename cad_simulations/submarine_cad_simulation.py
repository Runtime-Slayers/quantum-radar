"""QEMWS Submarine Integration Showcase — INS Kalvari + Real 60-Bar B-Rep Mast.

Renders a subsurface-to-surface 3D PBR CAD scene mounting the actual OpenCASCADE
B-Rep ``QEMWS_Submarine_Periscope_Mast.glb`` (25.16 mm half-wave CVD Diamond
window) atop a sculpted Scorpene-class (Kalvari) pressure hull at periscope
trim, paired with a Ti-6Al-4V cross-section blueprint and zoomed mast inset.
"""

from __future__ import annotations

import argparse
import math
import os
import sys
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import ImageDraw
import pyvista as pv
import trimesh

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import _showcase_renderer as sr


def _build_kalvari_submarine() -> dict[str, trimesh.Trimesh]:
    """Construct a detailed INS Kalvari (Scorpene-class, 67.5 m x Ø6.2 m) model."""
    parts: dict[str, trimesh.Trimesh] = {}

    length = 67.5
    max_r = 3.10  # 6.2 m beam
    z_cl = -4.20  # Hull crown at -1.10 m

    def _hull_r(x: float) -> float:
        if x < 9.5:
            return max_r * math.sqrt(max(0.0, 1.0 - ((9.5 - x) / 9.5) ** 2))
        if x > length - 16.5:
            t = (x - (length - 16.5)) / 16.5
            return max(0.32, max_r * (1.0 - t**1.75))
        return max_r

    xs = np.linspace(0.05, length, 56)
    rings = [sr.superellipse_ring(float(x), _hull_r(float(x)), _hull_r(float(x)), z_center=z_cl, power=2.0, n=52) for x in xs]
    parts["hull"] = sr.loft_sections(rings)

    # Dorsal casing spine fairing running behind sail
    casing_stations = [
        (10.0, 0.85, 0.35, z_cl + 2.72),
        (16.0, 1.48, 0.65, z_cl + 2.86),
        (29.0, 1.42, 0.72, z_cl + 2.88),
        (46.0, 1.25, 0.56, z_cl + 2.78),
        (54.5, 0.55, 0.25, z_cl + 2.15),
    ]
    c_rings = [sr.superellipse_ring(x, ry, rz, z_center=zc, power=2.8, n=32, flat_bottom=0.25) for x, ry, rz, zc in casing_stations]
    parts["casing"] = sr.loft_sections(c_rings)

    # Streamlined Scorpene NACA sail (conning tower)
    sail_prof = sr.naca_airfoil_points(11.4, 0.26, n=26)
    sail_rings = []
    for k, z in enumerate(np.linspace(z_cl + 2.5, 2.35, 10)):
        t = k / 9.0
        scale_xy = 1.0 - 0.14 * t
        pts = np.zeros((len(sail_prof), 3), dtype=np.float64)
        pts[:, 0] = 17.5 + 0.5 * t + sail_prof[:, 0] * scale_xy
        pts[:, 1] = sail_prof[:, 1] * scale_xy
        pts[:, 2] = z
        sail_rings.append(pts)
    parts["sail"] = sr.loft_sections(sail_rings)

    # Forward sail-mounted hydroplanes (dive planes)
    sp_l = sr.make_airfoil_wing([20.6, 1.25, 0.05], [21.3, 4.95, 0.05], 2.4, 1.15, 0.12, 0.09)
    sp_r = sr.make_airfoil_wing([20.6, -1.25, 0.05], [21.3, -4.95, 0.05], 2.4, 1.15, 0.12, 0.09)
    parts["sail_planes"] = trimesh.util.concatenate([sp_l, sp_r])

    # Aft cruciform stern planes & rudder
    st_l = sr.make_airfoil_wing([60.2, 0.55, z_cl], [61.6, 4.35, z_cl], 3.1, 1.5, 0.12, 0.08)
    st_r = sr.make_airfoil_wing([60.2, -0.55, z_cl], [61.6, -4.35, z_cl], 3.1, 1.5, 0.12, 0.08)
    rud_t = sr.make_airfoil_wing([60.2, 0.0, z_cl + 0.4], [61.6, 0.0, z_cl + 4.15], 3.2, 1.55, 0.12, 0.08, vertical=True)
    rud_b = sr.make_airfoil_wing([60.2, 0.0, z_cl - 0.4], [61.6, 0.0, z_cl - 3.65], 3.1, 1.45, 0.12, 0.08, vertical=True)
    parts["stern_planes"] = trimesh.util.concatenate([st_l, st_r, rud_t, rud_b])

    # 7-blade skewed hydrofoil bronze-brass propeller + sculpted hub
    hub = trimesh.creation.cylinder(radius=0.44, height=1.35, sections=24)
    hub.apply_transform(sr.make_transform(rot_y_deg=90.0, translate=(length + 0.35, 0.0, z_cl)))
    blades = []
    for i in range(7):
        ang = math.degrees((2.0 * math.pi * i) / 7.0)
        b_rings = []
        for _s_frac, chord, thick, twist_deg, skew_y, r_off in (
            (0.0, 0.36, 0.12, 22.0, 0.00, 0.38),
            (0.35, 0.68, 0.09, 30.0, 0.18, 1.05),
            (0.72, 0.78, 0.06, 38.0, 0.42, 1.72),
            (1.0, 0.30, 0.03, 44.0, 0.54, 2.18),
        ):
            prof = sr.naca_airfoil_points(chord, thick / max(chord, 1e-3), n=12)
            ca, sa = math.cos(math.radians(twist_deg)), math.sin(math.radians(twist_deg))
            cx_p = prof[:, 0] - 0.5 * chord
            cz_p = prof[:, 1]
            # Local blade frame: radial along +Z, thickness/chord in XY rotated by pitch
            rx = cx_p * sa + cz_p * ca
            ry = cx_p * ca - cz_p * sa + skew_y
            rz = np.full_like(rx, r_off)
            b_rings.append(np.column_stack([rx, ry, rz]))
        blade = sr.loft_sections(b_rings, cap_start=True, cap_end=True)
        blade.apply_transform(sr.make_transform(rot_x_deg=ang, translate=(length + 0.58, 0.0, z_cl)))
        blades.append(blade)
    parts["propeller"] = trimesh.util.concatenate([hub, *blades])

    # Secondary optronics & ESM masts protruding behind/ahead of QEMWS mast
    aux = []
    for mx, h, r in ((21.0, 2.6, 0.11), (25.0, 3.3, 0.14), (26.2, 2.1, 0.10)):
        c = trimesh.creation.cylinder(radius=r, height=h, sections=16)
        c.apply_translation([mx, 0.22 if mx > 24 else -0.22, 2.25 + h * 0.5])
        aux.append(c)
    parts["aux_masts"] = trimesh.util.concatenate(aux)

    # Telescoping steel hydraulic mast tube carrying the 1:1 B-Rep QEMWS head module
    tube = trimesh.creation.cylinder(radius=0.18, height=3.15, sections=24)
    tube.apply_translation([23.0, 0.0, 2.25 + 1.575])
    parts["qemws_tube"] = tube

    # Subtle hull flood/limber vents along upper hull flank
    vents = []
    for side in (-1.0, 1.0):
        for vx in np.linspace(14.0, 48.0, 11):
            v = trimesh.creation.box(extents=[1.25, 0.12, 0.36])
            v.apply_translation([float(vx), side * 1.44, z_cl + 2.86])
            vents.append(v)
    parts["vents"] = trimesh.util.concatenate(vents)

    return parts


class SubmarineCADSimulation:
    """INS Kalvari (Scorpene-class) + Real 60-Bar QEMWS Periscope Mast showcase."""

    def __init__(self) -> None:
        self.width = 1920
        self.height = 1080
        self.vp_rect = (18, 96, 1218, 1022)
        self.xsec_card = (1234, 96, 1902, 540)
        self.spec_card = (1234, 556, 1902, 1022)

    def _render_main_scene(self, off_screen: bool = True) -> Tuple[np.ndarray, dict[str, Tuple[float, float]]]:
        vp_w = self.vp_rect[2] - self.vp_rect[0]
        vp_h = self.vp_rect[3] - self.vp_rect[1]
        pl = sr.create_plotter(window_size=(vp_w, vp_h), bg_bottom="#071b2e", bg_top="#020710", off_screen=off_screen, bright_studio=True)

        meshes = _build_kalvari_submarine()
        sr.add_pbr_mesh(pl, meshes["hull"], color="#27323f", metallic=0.38, roughness=0.58, feature_angle=38.0)
        sr.add_pbr_mesh(pl, meshes["casing"], color="#1f2933", metallic=0.30, roughness=0.64, feature_angle=30.0)
        sr.add_pbr_mesh(pl, meshes["sail"], color="#2e3b4a", metallic=0.36, roughness=0.55, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["sail_planes"], color="#24303c", metallic=0.36, roughness=0.56, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["stern_planes"], color="#24303c", metallic=0.36, roughness=0.56, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["propeller"], color="#c28d38", metallic=0.92, roughness=0.26, feature_angle=38.0)
        sr.add_pbr_mesh(pl, meshes["aux_masts"], color="#475569", metallic=0.80, roughness=0.34, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["qemws_tube"], color="#64748b", metallic=0.86, roughness=0.28, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["vents"], color="#0b111a", metallic=0.20, roughness=0.78, feature_angle=35.0)

        # Mount ACTUAL OpenCASCADE B-Rep QEMWS_Submarine_Periscope_Mast.glb (1.35x slightly emphasized atop telescoping tube)
        # Rotate 135 deg about Z so the 25.16 mm Diamond window & bolted flange face forward-starboard toward camera
        mast_base_z = 5.10
        mast_tf = sr.make_transform(scale=0.0016, rot_z_deg=218.0, translate=(23.0, 0.0, mast_base_z))
        mast_bounds = sr.add_glb_assembly(pl, "QEMWS_Submarine_Periscope_Mast.glb", transform=mast_tf, glow_radome=True)
        win_z = mast_base_z + 1.57

        # Semi-transparent sea surface slicing right across sail top so submerged hull glows clearly below
        ocean = sr.make_ocean_surface((-24, 96), (-36, 36), z_level=2.15, nx=100, ny=70, wave_amp=0.18)
        pl.add_mesh(ocean, color="#0ea5e9", opacity=0.26, smooth_shading=True, specular=0.85, specular_power=52.0)

        # Wake foam ring around raised masts
        wake = pv.Disc(center=(23.0, 0.0, 2.22), inner=0.9, outer=3.6, normal=(0, 0, 1), c_res=48)
        pl.add_mesh(wake, color="#bae6fd", opacity=0.28, lighting=False)

        # Forward quantum X-band periscope horizon scan cone above the sea surface
        cone = sr.make_translucent_beam_cone((23.0, -0.30, win_z), (-0.90, -0.42, 0.04), length=15.0, half_angle_deg=11.0, resolution=48)
        pl.add_mesh(cone, color="#22d3ee", opacity=0.14, smooth_shading=True, lighting=False)

        # Subtle seabed depth contour grid for scale reference
        bed = pv.Plane(center=(34.0, 0.0, -10.8), direction=(0, 0, 1), i_size=92, j_size=44, i_resolution=18, j_resolution=9)
        pl.add_mesh(bed, style="wireframe", color="#164e63", opacity=0.25, line_width=1.0, lighting=False)

        pl.camera.position = (-25.5, -61.5, 8.2)
        pl.camera.focal_point = (33.0, 0.0, -1.4)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 37.0
        pl.renderer.ResetCameraClippingRange()

        if off_screen:
            img = pl.screenshot(return_img=True)
            anchors = {
                "mast_win": sr.project_world_to_pixel(pl, (22.75, -0.25, win_z), (vp_w, vp_h)),
                "mast_top": sr.project_world_to_pixel(pl, (23.0, 0.0, float(mast_bounds[1][2])), (vp_w, vp_h)),
                "sail": sr.project_world_to_pixel(pl, (23.0, -1.3, 0.2), (vp_w, vp_h)),
                "hull": sr.project_world_to_pixel(pl, (40.0, -2.9, -4.2), (vp_w, vp_h)),
                "prop": sr.project_world_to_pixel(pl, (68.0, 0.0, -4.2), (vp_w, vp_h)),
                "surface": sr.project_world_to_pixel(pl, (4.0, -10.0, 2.15), (vp_w, vp_h)),
            }
            pl.close()
            return img, anchors

        pl.show()
        return np.zeros((vp_h, vp_w, 3), dtype=np.uint8), {}

    def _render_mast_inset(self, size: Tuple[int, int]) -> np.ndarray:
        pl = sr.create_plotter(window_size=size, bg_bottom="#1e3a5c", bg_top="#0b1729", off_screen=True, bright_studio=True)
        # Extra crisp studio rim & front-quarter fill so machined Ti-6Al-4V bevels & bolts gleam
        rim_l = pv.Light(position=(-4.0, -6.0, 3.0), focal_point=(0.0, 0.0, 0.72), color="#e0f2fe", intensity=1.65)
        rim_l.positional = False
        pl.add_light(rim_l)
        rim_r = pv.Light(position=(6.0, 4.0, 2.5), focal_point=(0.0, 0.0, 0.72), color="#67e8f9", intensity=1.35)
        rim_r.positional = False
        pl.add_light(rim_r)
        key_f = pv.Light(position=(5.0, -5.0, 1.8), focal_point=(0.0, 0.0, 0.72), color="#fff7ed", intensity=1.35)
        key_f.positional = False
        pl.add_light(key_f)
        # Lift dark Ti-6Al-4V tube albedo slightly in the close-up studio shot for mechanical legibility
        glb_path = sr.GLB_DIR / "QEMWS_Submarine_Periscope_Mast.glb"
        scene = trimesh.load(str(glb_path))
        for part_name, geom in scene.geometry.items():
            g = geom.copy()
            g.apply_transform(sr.make_transform(scale=0.001))
            name_l = part_name.lower()
            if "diamond" in name_l:
                sr.add_pbr_mesh(pl, g, color=(0.18, 0.94, 0.90), opacity=0.74, pbr=False, specular=0.95, roughness=0.08, feature_angle=38.0)
            elif "bezel" in name_l:
                sr.add_pbr_mesh(pl, g, color="#cbd5e1", metallic=0.88, roughness=0.24, feature_angle=35.0)
            elif "fastener" in name_l:
                sr.add_pbr_mesh(pl, g, color="#f8fafc", metallic=0.94, roughness=0.18, feature_angle=35.0)
            elif "oring" in name_l:
                sr.add_pbr_mesh(pl, g, color="#f59e0b", metallic=0.15, roughness=0.42, feature_angle=35.0)
            elif "collar" in name_l:
                sr.add_pbr_mesh(pl, g, color="#94a3b8", metallic=0.84, roughness=0.28, feature_angle=35.0)
            elif "pressure_hull" in name_l:
                sr.add_pbr_mesh(pl, g, color="#64748b", metallic=0.76, roughness=0.30, feature_angle=35.0)
            elif "penetrator" in name_l:
                sr.add_pbr_mesh(pl, g, color="#38bdf8", metallic=0.65, roughness=0.32, feature_angle=35.0)
            else:
                sr.add_pbr_mesh(pl, g, color="#94a3b8", metallic=0.72, roughness=0.34, feature_angle=35.0)
        pl.camera.position = (2.15, -1.75, 1.32)
        pl.camera.focal_point = (0.04, 0.0, 0.72)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 33.5
        pl.renderer.ResetCameraClippingRange()
        img = pl.screenshot(return_img=True)
        pl.close()
        return img

    def _draw_cross_section_card(self, canvas: sr.Image.Image, box: Tuple[int, int, int, int], fonts: dict) -> None:
        x0, y0, x1, y1 = box
        draw = ImageDraw.Draw(canvas, "RGBA")

        # Left sub-area: pressure hull cross-section blueprint
        bx1 = x1 - 230
        cx = (x0 + bx1) * 0.5 - 8
        cy = y1 - 108
        r_outer = 62
        r_inner = 53
        sc = r_outer / 3.10  # px per m

        # Ocean gradient fill below surface waterline
        wl_y = cy - 48
        draw.rectangle([(x0 + 4, wl_y), (bx1, y1 - 6)], fill=(10, 42, 72, 95))
        draw.line([(x0 + 4, wl_y), (bx1, wl_y)], fill=(56, 189, 248, 210), width=2)
        draw.text((bx1 - 66, wl_y - 16), "SURFACE", font=fonts["small_bold"], fill=(*sr.ACCENT_CYAN_SOFT, 240))

        # Periscope depth dashed indicator
        pd_y = cy + r_outer + 18
        for px_i in range(x0 + 8, bx1 - 4, 12):
            draw.line([(px_i, pd_y), (min(px_i + 6, bx1 - 4), pd_y)], fill=(56, 189, 248, 125), width=1)
        draw.text((x0 + 10, pd_y + 4), "PERISCOPE DEPTH (10–15 m)", font=fonts["small"], fill=(*sr.TEXT_MUTED, 235))

        # Pressure hull rings (outer + inner Ti/HY-80)
        draw.ellipse([(cx - r_outer, cy - r_outer), (cx + r_outer, cy + r_outer)], fill=(28, 44, 64, 240), outline=(226, 232, 240, 240), width=2)
        draw.ellipse([(cx - r_inner, cy - r_inner), (cx + r_inner, cy + r_inner)], outline=(148, 163, 184, 175), width=1)
        draw.text((cx - 32, cy - 8), "PRESSURE", font=fonts["small_bold"], fill=(*sr.TEXT_MUTED, 220))
        draw.text((cx - 16, cy + 7), "HULL", font=fonts["small_bold"], fill=(*sr.TEXT_MUTED, 220))

        # Sail cross-section
        draw.polygon([
            (cx - 26, cy - r_outer + 2),
            (cx + 26, cy - r_outer + 2),
            (cx + 18, cy - r_outer - 68),
            (cx - 18, cy - r_outer - 68),
        ], fill=(42, 62, 86, 240), outline=(186, 202, 220, 235))

        # Telescoping mast + QEMWS Diamond-Window Head
        sail_top_y = cy - r_outer - 68
        head_y = sail_top_y - 68
        draw.rectangle([(cx - 4, head_y), (cx + 4, sail_top_y)], fill=(100, 116, 139, 255))
        draw.rounded_rectangle([(cx - 13, head_y - 26), (cx + 13, head_y + 6)], radius=4, fill=(250, 204, 21, 180), outline=(*sr.ACCENT_GOLD, 255), width=2)
        draw.ellipse([(cx - 6, head_y - 16), (cx + 6, head_y - 4)], fill=(34, 211, 238, 220), outline=(224, 242, 254, 255))
        draw.text((cx - 44, head_y - 45), "QEMWS MAST", font=fonts["small_bold"], fill=(*sr.ACCENT_GOLD, 255))

        # Dimension arrows
        sr.draw_dimension_arrow(draw, (cx + r_outer + 22, cy - r_outer), (cx + r_outer + 22, cy + r_outer), "Ø6.2 m", fonts["small_bold"], sr.ACCENT_CYAN_SOFT, (28, 0))
        sr.draw_dimension_arrow(draw, (cx - 46, sail_top_y), (cx - 46, head_y - 12), "+3.5m", fonts["small_bold"], sr.ACCENT_EMERALD, (-28, 0))
        _ = sc

        # Right sub-area: crisp 1:1 PBR inset of real B-Rep mast with bolted diamond window
        inset_rect = (bx1 + 12, y0 + 8, x1 - 4, y1 - 36)
        mast_img = self._render_mast_inset((inset_rect[2] - inset_rect[0], inset_rect[3] - inset_rect[1]))
        sr.paste_viewport_image(canvas, mast_img, inset_rect, soft_border_glow=True)
        draw.rounded_rectangle(inset_rect, radius=6, outline=(*sr.ACCENT_GOLD, 165), width=1)
        draw.text((inset_rect[0] + 8, y1 - 26), "25.16 mm DIAMOND WINDOW", font=fonts["small_bold"], fill=(*sr.ACCENT_CYAN_SOFT, 255))

    def run(self, save_path: str | None = None, show: bool = True) -> None:
        off_screen = bool(save_path) or not show
        if not off_screen:
            self._render_main_scene(off_screen=False)
            return

        fonts = sr.load_fonts()
        canvas = sr.make_canvas(self.width, self.height)

        main_img, anchors = self._render_main_scene(off_screen=True)
        sr.paste_viewport_image(canvas, main_img, self.vp_rect)

        vx0, vy0 = self.vp_rect[0], self.vp_rect[1]
        sr.draw_callout(canvas, anchors["mast_win"], (275, 195), "60-BAR DIAMOND WINDOW", "25.16 mm Half-Wave CVD  |  SF 8.19x", fonts, sr.ACCENT_CYAN_SOFT, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["mast_top"], (650, 130), "QEMWS PERISCOPE MAST", "+3.5 m Extension  |  Real B-Rep (.glb)", fonts, sr.ACCENT_GOLD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["surface"], (165, 360), "SEA SURFACE / PERISCOPE", "Low-RCS Stealth Mast Exposure", fonts, sr.ACCENT_CYAN, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["sail"], (545, 710), "STREAMLINED SAIL FIN", "NACA Trunk  |  Fiber Pressure Gland", fonts, sr.TEXT_PRIMARY, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["hull"], (905, 835), "SCORPENE PRESSURE HULL", "67.5 m LOA  |  Ø6.2 m Beam  |  1,775 t", fonts, sr.TEXT_PRIMARY, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["prop"], (1135, 395), "7-BLADE SKEWED PROP", "Low-Cavitation Acoustic Drive", fonts, sr.ACCENT_GOLD, "right", (vx0, vy0), self.vp_rect)

        sr.draw_viewport_hud(
            canvas,
            self.vp_rect,
            fonts,
            "HULL: 67.5 m (1:1)  |  MAST HEAD SCALED 1.6x FOR LEGIBILITY (1:1 INSET RIGHT)",
            "INS KALVARI (S21) // SCORPENE-CLASS",
            accent_rgb=sr.ACCENT_CYAN,
        )

        xsec_box = sr.draw_panel_card(canvas, self.xsec_card, "PRESSURE HULL SECTION & 60-BAR WINDOW", fonts, sr.ACCENT_GOLD)
        self._draw_cross_section_card(canvas, xsec_box, fonts)

        spec_box = sr.draw_panel_card(canvas, self.spec_card, "SUBSURFACE INTEGRATION SPECIFICATIONS", fonts, sr.ACCENT_CYAN)
        sr.draw_spec_sections(
            canvas,
            spec_box,
            [
                ("HOST SUBMARINE — KALVARI-CLASS", [
                    ("Length / Beam / Draft", "67.5 m  /  6.2 m  /  5.8 m", sr.TEXT_PRIMARY),
                    ("Submerged Displacement", "1,775 tonnes", sr.TEXT_PRIMARY),
                    ("Operating Mode", "Periscope Depth (10–15 m)", sr.ACCENT_CYAN_SOFT),
                    ("Sail Integration", "Retractable Optical Mast Trunk", sr.TEXT_PRIMARY),
                ]),
                ("QEMWS 60-BAR MAST HEAD (B-REP)", [
                    ("True 1:1 Envelope", "Ø408 x 1637 mm  (10/10 Solids)", sr.ACCENT_GOLD),
                    ("Pressure Hull Material", "Ti-6Al-4V  (28 mm Wall Thickness)", sr.ACCENT_GOLD),
                    ("RF Optical Window", "25.16 mm Half-Wave CVD Diamond", sr.ACCENT_CYAN_SOFT),
                    ("Hydrostatic Sealing", "Dual AS568 Viton + Fiber Gland", sr.TEXT_PRIMARY),
                ]),
                ("CALCULIX C3D10 60-BAR FEA AUDIT", [
                    ("Hydrostatic Rating", "60 bar  (6.0 MPa External Load)", sr.ACCENT_EMERALD),
                    ("Diamond Window sigma_1", "Safety Factor  8.19x", sr.ACCENT_EMERALD),
                    ("Ti-6Al-4V Buckling", "lambda_1  =  32.56x", sr.ACCENT_EMERALD),
                    ("Insertion Loss / Core", "0.04 dB  |  WR-90 + RFSoC 300 K", sr.TEXT_PRIMARY),
                ]),
            ],
            fonts,
        )

        sr.draw_frame_chrome(
            canvas,
            fonts,
            title="QEMWS Tactical Integration — INS Kalvari (Scorpene-Class Submarine)",
            subtitle="60-Bar Ti-6Al-4V Periscope Mast  |  25.16 mm Half-Wave CVD Diamond Window  |  0.04 dB Loss",
            domain_badge="SUBSURFACE // DOMAIN-03",
            status_badge="60-BAR FEA PASS",
            footer_left="Asset: QEMWS_Submarine_Periscope_Mast.glb (OpenCASCADE / build123d)  |  Renderer: PyVista VTK PBR",
            accent_rgb=sr.ACCENT_CYAN,
        )
        sr.finish_output(canvas, save_path, show=show)


def main() -> None:
    parser = argparse.ArgumentParser(description="QEMWS Submarine CAD Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (str(SCRIPT_DIR.parent / "cad_output" / "renders" / "sim_submarine_mast.png") if headless else None)

    print("\n" + "=" * 70)
    print("  QEMWS SUBMARINE CAD SIMULATION | INS Kalvari (Scorpene-class, PBR)")
    print("=" * 70)
    SubmarineCADSimulation().run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
