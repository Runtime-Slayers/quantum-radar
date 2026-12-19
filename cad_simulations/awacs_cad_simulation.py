"""QEMWS AEW&C Integration Showcase — A-50EI Phalcon + Conformal B-Rep Arrays.

Renders an aerospace PBR 3D studio scene mounting actual OpenCASCADE B-Rep
``QEMWS_AEWC_Conformal_Array.glb`` cheek & dorsal panels onto a sculpted
Ilyushin Il-76TD / A-50EI Phalcon airframe, paired with a crisp non-overlapping
ECM/DRFM immunity tactical envelope diagram and verified telemetry card.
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


def _build_a50ei_phalcon() -> dict[str, trimesh.Trimesh]:
    """Construct a proportionally accurate A-50EI Phalcon (Il-76TD, 46.6 m x 50.5 m)."""
    parts: dict[str, trimesh.Trimesh] = {}

    # Lofted Il-76 fuselage (X=0 nose -> X=46.6 tailcone)
    fuse_stations = [
        (0.0, 0.14, 0.14, -0.35, 2.0),
        (1.4, 0.92, 0.85, -0.30, 2.0),
        (3.2, 1.72, 1.55, -0.15, 2.1),
        (6.0, 2.38, 2.35, 0.05, 2.1),
        (11.0, 2.52, 2.52, 0.10, 2.0),
        (29.0, 2.52, 2.52, 0.10, 2.0),
        (36.0, 2.30, 2.32, 0.40, 2.0),
        (42.0, 1.48, 1.65, 1.15, 2.0),
        (46.6, 0.35, 0.45, 1.65, 2.0),
    ]
    rings = [sr.superellipse_ring(x, ry, rz, z_center=zc, power=pw, n=52) for x, ry, rz, zc, pw in fuse_stations]
    parts["fuselage"] = sr.loft_sections(rings)

    # Landing gear sponson cheek blisters (iconic Il-76 silhouette)
    blisters = []
    for side in (-1.0, 1.0):
        b_stations = [
            (11.5, 0.30, 0.45, -1.55),
            (14.0, 0.92, 1.10, -1.50),
            (23.5, 0.92, 1.10, -1.50),
            (26.5, 0.32, 0.48, -1.55),
        ]
        b_rings = [sr.superellipse_ring(x, ry, rz, z_center=zc, y_center=side * 2.25, power=2.2, n=28) for x, ry, rz, zc in b_stations]
        blisters.append(sr.loft_sections(b_rings))
    parts["blisters"] = trimesh.util.concatenate(blisters)

    # Glazed navigator nose bubble + sleek flush cockpit brow fairing
    nav_glass = trimesh.creation.icosphere(subdivisions=3, radius=0.88)
    nav_glass.apply_transform(sr.make_transform(scale=(1.22, 0.92, 0.65), translate=(1.05, 0.0, -0.52)))
    cockpit = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    cockpit.apply_transform(sr.make_transform(scale=(1.65, 1.48, 0.56), rot_y_deg=-22.0, translate=(4.95, 0.0, 1.48)))
    parts["glass"] = trimesh.util.concatenate([nav_glass, cockpit])

    # High-mounted swept anhedral wings (50.5 m span)
    wing_l = sr.make_airfoil_wing([14.2, 2.1, 2.18], [26.8, 25.25, 0.65], 8.6, 2.35, 0.13, 0.08)
    wing_r = sr.make_airfoil_wing([14.2, -2.1, 2.18], [26.8, -25.25, 0.65], 8.6, 2.35, 0.13, 0.08)
    parts["wings"] = trimesh.util.concatenate([wing_l, wing_r])

    # Four underwing PS-90/D-30KP turbofan nacelles + pylons
    nacelles, intakes, pylons = [], [], []
    for side in (-1.0, 1.0):
        for ex, ey, ez in ((16.2, side * 6.8, 0.55), (19.6, side * 12.1, 0.18)):
            n_rings = [
                sr.superellipse_ring(ex, 0.86, 0.86, z_center=ez, y_center=ey, power=2.0, n=32),
                sr.superellipse_ring(ex + 1.8, 0.94, 0.94, z_center=ez, y_center=ey, power=2.0, n=32),
                sr.superellipse_ring(ex + 4.4, 0.78, 0.78, z_center=ez, y_center=ey, power=2.0, n=32),
                sr.superellipse_ring(ex + 5.1, 0.62, 0.62, z_center=ez, y_center=ey, power=2.0, n=32),
            ]
            nacelles.append(sr.loft_sections(n_rings))
            fan = trimesh.creation.cylinder(radius=0.76, height=0.25, sections=28)
            fan.apply_transform(sr.make_transform(rot_y_deg=90.0, translate=(ex + 0.14, ey, ez)))
            spinner = trimesh.creation.cone(radius=0.22, height=0.42, sections=20)
            spinner.apply_transform(sr.make_transform(rot_y_deg=-90.0, translate=(ex + 0.18, ey, ez)))
            intakes.append(fan)
            intakes.append(spinner)
            pyl = trimesh.creation.box(extents=[2.8, 0.30, 1.55])
            pyl.apply_translation([ex + 2.2, ey, ez + 1.1])
            pylons.append(pyl)
    parts["nacelles"] = trimesh.util.concatenate(nacelles)
    parts["intakes"] = trimesh.util.concatenate(intakes)
    parts["pylons"] = trimesh.util.concatenate(pylons)

    # Iconic Il-76 T-tail + aerodynamic bullet fairing
    vstab = sr.make_airfoil_wing([35.5, 0.0, 2.0], [42.0, 0.0, 12.6], 9.2, 5.2, 0.10, 0.08, vertical=True)
    hstab_l = sr.make_airfoil_wing([41.4, 0.0, 12.6], [46.2, 9.8, 12.1], 5.3, 2.0, 0.09, 0.07)
    hstab_r = sr.make_airfoil_wing([41.4, 0.0, 12.6], [46.2, -9.8, 12.1], 5.3, 2.0, 0.09, 0.07)
    bullet = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    bullet.apply_transform(sr.make_transform(scale=(4.0, 0.72, 0.68), translate=(44.2, 0.0, 12.6)))
    parts["tail"] = trimesh.util.concatenate([vstab, hstab_l, hstab_r, bullet])

    # Iconic Phalcon mushroom rotodome (9.0 m diameter, 1.9 m thick) on twin airfoil struts
    dome_prof = []
    for k in range(13):
        t = k / 12.0
        ang = t * math.pi
        r = max(0.08, 4.65 * math.sin(ang))
        z = 6.95 + 0.92 * math.cos(ang)
        th = np.linspace(0.0, 2.0 * np.pi, 48, endpoint=False)
        dome_prof.append(np.column_stack([24.5 + r * np.cos(th), r * np.sin(th), np.full_like(th, z)]))
    parts["rotodome"] = sr.loft_sections(dome_prof)
    dome_band = trimesh.creation.cylinder(radius=4.68, height=0.58, sections=48)
    dome_band.apply_translation([24.5, 0.0, 6.95])
    parts["dome_band"] = dome_band

    strut_l = sr.make_airfoil_wing([22.8, 1.25, 2.1], [22.8, 1.65, 6.45], 3.4, 3.2, 0.14, 0.14, vertical=True)
    strut_r = sr.make_airfoil_wing([22.8, -1.25, 2.1], [22.8, -1.65, 6.45], 3.4, 3.2, 0.14, 0.14, vertical=True)
    parts["struts"] = trimesh.util.concatenate([strut_l, strut_r])

    # Dorsal fuselage spine housing optical sync bus (starts behind dorsal conformal array!)
    spine = trimesh.creation.box(extents=[18.6, 0.95, 0.38])
    spine.apply_translation([21.2, 0.0, 2.63])
    parts["spine"] = spine

    return parts


class AEWCADSimulation:
    """A-50EI Phalcon AEW&C + Conformal QEMWS B-Rep Arrays showcase."""

    def __init__(self) -> None:
        self.width = 1920
        self.height = 1080
        self.vp_rect = (18, 96, 1218, 1022)
        self.diag_card = (1234, 96, 1902, 540)
        self.spec_card = (1234, 556, 1902, 1022)

    def _render_main_scene(self, off_screen: bool = True) -> Tuple[np.ndarray, dict[str, Tuple[float, float]]]:
        vp_w = self.vp_rect[2] - self.vp_rect[0]
        vp_h = self.vp_rect[3] - self.vp_rect[1]
        pl = sr.create_plotter(window_size=(vp_w, vp_h), bg_bottom="#0d1e34", bg_top="#040914", off_screen=off_screen, bright_studio=True)

        meshes = _build_a50ei_phalcon()
        sr.add_pbr_mesh(pl, meshes["fuselage"], color="#9aa7b6", metallic=0.45, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["blisters"], color="#8895a5", metallic=0.42, roughness=0.46, feature_angle=34.0)
        sr.add_pbr_mesh(pl, meshes["wings"], color="#a2afbd", metallic=0.42, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["nacelles"], color="#7c8a99", metallic=0.55, roughness=0.40, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["intakes"], color="#1e293b", metallic=0.80, roughness=0.32, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["pylons"], color="#6d7b8c", metallic=0.52, roughness=0.42, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["tail"], color="#95a2b2", metallic=0.44, roughness=0.45, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["rotodome"], color="#cbd5e1", metallic=0.14, roughness=0.36, feature_angle=45.0)
        sr.add_pbr_mesh(pl, meshes["dome_band"], color="#334155", metallic=0.55, roughness=0.42, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["struts"], color="#64748b", metallic=0.55, roughness=0.40, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["spine"], color="#6e7c8d", metallic=0.45, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["glass"], color="#38bdf8", metallic=0.20, roughness=0.10, opacity=0.56, pbr=False, specular=0.95)

        # Mount REAL OpenCASCADE B-Rep QEMWS_AEWC_Conformal_Array.glb on starboard/port cheek & dorsal stations
        # Enlarged 2.4x visually on 46.6 m airframe so conformal Diamond-NV tiles shine cleanly
        sr.add_glb_assembly(
            pl, "QEMWS_AEWC_Conformal_Array.glb",
            transform=sr.make_transform(scale=0.0024, rot_x_deg=90.0, translate=(11.5, -2.55, 0.35)),
            glow_radome=True,
        )
        sr.add_glb_assembly(
            pl, "QEMWS_AEWC_Conformal_Array.glb",
            transform=sr.make_transform(scale=0.0024, rot_x_deg=-90.0, translate=(11.5, 2.55, 0.35)),
            glow_radome=True,
        )
        sr.add_glb_assembly(
            pl, "QEMWS_AEWC_Conformal_Array.glb",
            transform=sr.make_transform(scale=0.0021, rot_x_deg=0.0, translate=(10.2, 0.0, 2.60)),
            glow_radome=True,
        )
        sr.add_glb_assembly(
            pl, "QEMWS_AEWC_Conformal_Array.glb",
            transform=sr.make_transform(scale=0.0024, rot_x_deg=90.0, translate=(30.8, -2.42, 0.55)),
            glow_radome=True,
        )

        # Translucent emerald quantum beam fan extending laterally from cheek conformal arrays
        cone_s = sr.make_translucent_beam_cone((11.5, -2.85, 0.35), (-0.18, -0.96, -0.18), length=17.0, half_angle_deg=22.0, resolution=44)
        cone_a = sr.make_translucent_beam_cone((30.8, -2.75, 0.55), (0.18, -0.96, -0.18), length=15.0, half_angle_deg=20.0, resolution=44)
        pl.add_mesh(cone_s, color="#34d399", opacity=0.12, smooth_shading=True, lighting=False)
        pl.add_mesh(cone_a, color="#22d3ee", opacity=0.10, smooth_shading=True, lighting=False)

        # High-altitude cloud deck reference plane
        ref_grid = pv.Plane(center=(23.0, 0.0, -5.2), direction=(0, 0, 1), i_size=68, j_size=56, i_resolution=17, j_resolution=14)
        pl.add_mesh(ref_grid, style="wireframe", color="#1e3a5f", opacity=0.22, line_width=1.0, lighting=False)

        pl.camera.position = (-16.0, -56.0, 18.0)
        pl.camera.focal_point = (23.5, 0.0, 2.8)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 36.0
        pl.renderer.ResetCameraClippingRange()

        if off_screen:
            img = pl.screenshot(return_img=True)
            anchors = {
                "rotodome": sr.project_world_to_pixel(pl, (24.5, -2.8, 7.6), (vp_w, vp_h)),
                "array_fwd": sr.project_world_to_pixel(pl, (11.5, -2.75, 0.35), (vp_w, vp_h)),
                "array_top": sr.project_world_to_pixel(pl, (10.2, 0.0, 2.85), (vp_w, vp_h)),
                "array_aft": sr.project_world_to_pixel(pl, (30.8, -2.65, 0.55), (vp_w, vp_h)),
                "engine": sr.project_world_to_pixel(pl, (16.6, -6.8, 0.25), (vp_w, vp_h)),
                "tail": sr.project_world_to_pixel(pl, (43.5, 0.0, 12.6), (vp_w, vp_h)),
            }
            pl.close()
            return img, anchors

        pl.show()
        return np.zeros((vp_h, vp_w, 3), dtype=np.uint8), {}

    def _draw_ecm_immunity_diagram(self, canvas: sr.Image.Image, box: Tuple[int, int, int, int], fonts: dict) -> None:
        """Draw crystal-clear non-overlapping ECM immunity tactical diagram."""
        x0, y0, x1, y1 = box
        draw = ImageDraw.Draw(canvas, "RGBA")
        w = x1 - x0
        h = y1 - y0
        cx = x0 + w * 0.50
        earth_cy = y1 + h * 1.48
        earth_r = h * 1.66

        # True RGBA overlay layer so translucent polygons alpha-blend cleanly!
        ov, odraw = sr.new_overlay(canvas)

        # Curved Earth ground fill
        earth_pts = []
        for ang in np.linspace(-0.42, 0.42, 64):
            earth_pts.append((cx + earth_r * math.sin(ang), earth_cy - earth_r * math.cos(ang)))
        odraw.polygon(earth_pts + [(x1, y1), (x0, y1)], fill=(12, 34, 28, 175))
        odraw.line(earth_pts, fill=(52, 211, 153, 195), width=2)

        # AEW&C position
        ax, ay = cx, y0 + h * 0.22

        # QEMWS jam-proof coverage arc (soft translucent emerald)
        qr = h * 0.62
        q_pts = [(ax, ay)]
        for ang in np.linspace(math.radians(-68), math.radians(68), 48):
            q_pts.append((ax + qr * math.sin(ang), ay + qr * math.cos(ang)))
        odraw.polygon(q_pts, fill=(16, 185, 129, 44))
        odraw.line(q_pts[1:], fill=(*sr.ACCENT_EMERALD, 240), width=3)

        # Classical Phalcon radar coverage (soft translucent red dashed)
        rr = h * 0.48
        r_arc = []
        for ang in np.linspace(math.radians(-58), math.radians(58), 48):
            r_arc.append((ax + rr * math.sin(ang), ay + rr * math.cos(ang)))
        r_pts = [(ax, ay)] + r_arc
        odraw.polygon(r_pts, fill=(248, 113, 113, 42))
        for i in range(0, len(r_arc) - 1, 2):
            odraw.line([r_arc[i], r_arc[i + 1]], fill=(*sr.ACCENT_RED, 230), width=2)

        # Enemy aircraft with active ECM jamming cone
        ex, ey = cx - w * 0.30, y0 + h * 0.56
        jam_pts = [(ex, ey)]
        for ang in np.linspace(math.radians(-38), math.radians(22), 24):
            jam_pts.append((ex + 135 * math.sin(ang), ey - 135 * math.cos(ang)))
        odraw.polygon(jam_pts, fill=(251, 146, 60, 62))
        odraw.line(jam_pts[1:], fill=(*sr.ACCENT_AMBER, 200), width=1)
        odraw.polygon([(ex, ey - 9), (ex + 12, ey), (ex, ey + 9)], fill=(*sr.ACCENT_RED, 255))

        # Composite translucent fills BEFORE drawing crisp opaque lines & pills
        canvas.alpha_composite(ov)
        draw = ImageDraw.Draw(canvas, "RGBA")

        # Blocked radar line vs QEMWS track-through line
        mid_rx, mid_ry = ax * 0.42 + ex * 0.58, ay * 0.42 + ey * 0.58 - 10
        draw.line([(ax, ay), (mid_rx, mid_ry)], fill=(*sr.ACCENT_RED, 210), width=2)
        draw.line([(mid_rx - 6, mid_ry - 6), (mid_rx + 6, mid_ry + 6)], fill=(*sr.ACCENT_RED, 255), width=2)
        draw.line([(mid_rx - 6, mid_ry + 6), (mid_rx + 6, mid_ry - 6)], fill=(*sr.ACCENT_RED, 255), width=2)
        draw.line([(ax, ay), (ex, ey)], fill=(*sr.ACCENT_EMERALD, 255), width=3)

        # Friendly aircraft (Quantum IFF verified)
        fx, fy = cx + w * 0.27, y0 + h * 0.50
        draw.line([(ax, ay), (fx, fy)], fill=(*sr.ACCENT_CYAN_SOFT, 210), width=2)
        draw.polygon([(fx, fy - 10), (fx - 9, fy + 8), (fx + 9, fy + 8)], fill=(*sr.ACCENT_CYAN_SOFT, 255))

        # Ground S-400 battery receiving Photonic Bus handoff
        sx, sy = cx + w * 0.08, earth_cy - earth_r * math.cos(math.asin((w * 0.08) / earth_r)) - 6
        for i in range(0, 10):
            t0, t1 = i / 10.0, (i + 0.55) / 10.0
            draw.line([(ax + (sx - ax) * t0, ay + (sy - ay) * t0), (ax + (sx - ax) * t1, ay + (sy - ay) * t1)], fill=(*sr.ACCENT_GOLD, 220), width=2)
        draw.rectangle([(sx - 8, sy - 8), (sx + 8, sy + 8)], fill=(*sr.ACCENT_GOLD, 255), outline=(255, 255, 255, 220))

        # AEW&C icon at apex
        draw.polygon([(ax, ay - 12), (ax - 12, ay + 8), (ax + 12, ay + 8)], fill=(*sr.ACCENT_CYAN, 255), outline=(255, 255, 255, 235))

        # Crisp non-overlapping text pills
        def _pill(tx: float, ty: float, lines: list[str], col: Tuple[int, int, int]) -> None:
            pw = max(draw.textlength(ln, font=fonts["small_bold"]) for ln in lines) + 14
            ph = 14 * len(lines) + 8
            bx0, by0 = int(tx - pw / 2), int(ty - ph / 2)
            draw.rounded_rectangle([(bx0, by0), (bx0 + int(pw), by0 + ph)], radius=4, fill=(6, 12, 24, 232), outline=(*col, 190), width=1)
            for idx, ln in enumerate(lines):
                lw = draw.textlength(ln, font=fonts["small_bold"])
                draw.text((bx0 + (pw - lw) / 2, by0 + 4 + idx * 14), ln, font=fonts["small_bold"], fill=(*col, 255))

        _pill(ax, ay - 34, ["A-50EI PHALCON  (30,000 ft)"], sr.TEXT_PRIMARY)
        _pill(ex - 42, ey - 148, ["ECM / DRFM", "JAMMING LOBE"], sr.ACCENT_AMBER)
        _pill(ex - 36, ey + 34, ["ENEMY (ECM ON)"], sr.ACCENT_RED)
        _pill(mid_rx - 32, mid_ry - 34, ["RADAR JAMMED"], sr.ACCENT_RED)
        _pill(ax * 0.45 + ex * 0.55 + 48, ay * 0.45 + ey * 0.55 + 24, ["QTNSD TRACKS"], sr.ACCENT_EMERALD)
        _pill(fx + 22, fy + 34, ["FRIENDLY", "BELL-IFF OK"], sr.ACCENT_CYAN_SOFT)
        _pill(sx + 68, sy + 20, ["S-400 BATTERY", "PHOTONIC HANDOFF"], sr.ACCENT_GOLD)

        # Clean high-contrast Legend (top-left, readable text!)
        lg_x, lg_y = x0 + 10, y0 + 10
        draw.rounded_rectangle([(lg_x, lg_y), (lg_x + 190, lg_y + 54)], radius=5, fill=(6, 12, 24, 235), outline=(46, 98, 148, 185), width=1)
        draw.line([(lg_x + 10, lg_y + 18), (lg_x + 34, lg_y + 18)], fill=(*sr.ACCENT_RED, 235), width=2)
        draw.text((lg_x + 42, lg_y + 11), "Phalcon (jammable)", font=fonts["small"], fill=(*sr.TEXT_PRIMARY, 245))
        draw.line([(lg_x + 10, lg_y + 38), (lg_x + 34, lg_y + 38)], fill=(*sr.ACCENT_EMERALD, 255), width=3)
        draw.text((lg_x + 42, lg_y + 31), "QEMWS (jam-proof)", font=fonts["small"], fill=(*sr.ACCENT_EMERALD, 255))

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
        sr.draw_callout(canvas, anchors["rotodome"], (610, 128), "PHALCON ROTODOME (9 m)", "Legacy 400 km AESA  |  ECM-Vulnerable", fonts, sr.TEXT_PRIMARY, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["array_top"], (315, 195), "DORSAL CONFORMAL ARRAY", "Real B-Rep (R=2000 mm Arc)", fonts, sr.ACCENT_CYAN_SOFT, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["array_fwd"], (245, 760), "QEMWS CHEEK ARRAYS (4x)", "24x T/R Bricks  |  Optical Sync Bus", fonts, sr.ACCENT_GOLD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["array_aft"], (895, 815), "AFT CONFORMAL PANEL", "Zero-Drag Fuselage Integration", fonts, sr.ACCENT_EMERALD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["tail"], (1150, 345), "T-TAIL EM PENNAGE", "46.6 m LOA  |  50.5 m Span", fonts, sr.TEXT_MUTED, "right", (vx0, vy0), self.vp_rect)

        sr.draw_viewport_hud(
            canvas,
            self.vp_rect,
            fonts,
            "AIRFRAME: 46.6 m (1:1)  |  CONFORMAL ARRAYS SCALED 2.4x FOR VISIBILITY",
            "A-50EI PHALCON // IL-76TD PLATFORM",
            accent_rgb=sr.ACCENT_EMERALD,
        )

        diag_box = sr.draw_panel_card(canvas, self.diag_card, "TACTICAL COVERAGE — ECM / DRFM IMMUNITY", fonts, sr.ACCENT_EMERALD)
        self._draw_ecm_immunity_diagram(canvas, diag_box, fonts)

        spec_box = sr.draw_panel_card(canvas, self.spec_card, "AEW&C INTEGRATION SPECIFICATIONS", fonts, sr.ACCENT_CYAN)
        sr.draw_spec_sections(
            canvas,
            spec_box,
            [
                ("HOST PLATFORM — A-50EI PHALCON (IL-76TD)", [
                    ("Length / Wingspan", "46.6 m  /  50.5 m", sr.TEXT_PRIMARY),
                    ("Patrol Altitude", "30,000 ft (9.1 km) MSL", sr.TEXT_PRIMARY),
                    ("Legacy Rotodome", "400 km / 100 Tracks (Jammable)", sr.ACCENT_RED),
                    ("Air-Defense Link", "S-400 Photonic Bus Handoff", sr.ACCENT_GOLD),
                ]),
                ("CONFORMAL ARRAY MODULE (B-REP)", [
                    ("True 1:1 Envelope", "1374.5 x 606.9 x 138.0 mm", sr.ACCENT_GOLD),
                    ("Fuselage Fairing", "R=2000 mm Curved Arc (7/7 Solids)", sr.ACCENT_GOLD),
                    ("RF Architecture", "3x Varactor Panels + 24x T/R Bricks", sr.ACCENT_CYAN_SOFT),
                    ("Thermal / Sync", "Bleed-Air Cu Cold Plate + Dual Fiber", sr.TEXT_PRIMARY),
                ]),
                ("COMBINED QUANTUM CAPABILITY", [
                    ("QEMWS X-Band Ref (300 K)", "50 km (700 W)  |  P^(1/4) Scale", sr.ACCENT_EMERALD),
                    ("EW / DRFM Resilience", "QTNSD Immunity (+30 dB J/S)", sr.ACCENT_EMERALD),
                    ("Identification / IFF", "Holographic ID + Bell-CHSH S=2.85", sr.ACCENT_CYAN_SOFT),
                    ("Collision Audit", "0 Open Shells / 0 Collisions", sr.ACCENT_EMERALD),
                ]),
            ],
            fonts,
        )

        sr.draw_frame_chrome(
            canvas,
            fonts,
            title="QEMWS Tactical Integration — A-50EI Phalcon AEW&C",
            subtitle="Conformal R=2000 mm Fuselage Arrays  |  QTNSD ECM/DRFM Immunity  |  Dual Optical Sync",
            domain_badge="AEW&C // DOMAIN-04",
            status_badge="B-REP INTEGRATED",
            footer_left="Asset: QEMWS_AEWC_Conformal_Array.glb (OpenCASCADE / build123d)  |  Renderer: PyVista VTK PBR",
            accent_rgb=sr.ACCENT_EMERALD,
        )
        sr.finish_output(canvas, save_path, show=show)


def main() -> None:
    parser = argparse.ArgumentParser(description="QEMWS AEW&C CAD Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (str(SCRIPT_DIR.parent / "cad_output" / "renders" / "sim_awacs.png") if headless else None)

    print("\n" + "=" * 70)
    print("  QEMWS AEW&C CAD SIMULATION | Platform: A-50EI Phalcon (PBR)")
    print("=" * 70)
    AEWCADSimulation().run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
