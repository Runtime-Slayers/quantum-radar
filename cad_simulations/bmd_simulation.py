"""QEMWS Layered Ballistic Missile Defense (BMD) Integration Showcase.

Renders a defense-command 3D PBR orbital-limb visualization featuring curved
Earth surface, atmospheric shells (12 / 50 / 100 km), real OpenCASCADE B-Rep
``QEMWS_Mobile_8x8_TEL.glb`` ground station, boost-phase AEW&C QEMWS cueing,
midcourse THAAD interception with decoy cloud discrimination, and terminal
6.54 ms HEL engagement — paired with a crisp non-overlapping kill-chain timeline.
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


def _build_missile_mesh(length: float = 5.5, radius: float = 0.42) -> trimesh.Trimesh:
    """Create a sleek ballistic missile / interceptor rocket silhouette along +Z."""
    body = trimesh.creation.cylinder(radius=radius, height=length * 0.72, sections=20)
    body.apply_translation([0.0, 0.0, length * 0.36])
    nose = trimesh.creation.cone(radius=radius, height=length * 0.28, sections=20)
    nose.apply_translation([0.0, 0.0, length * 0.72])
    fins = []
    for k in range(4):
        f = trimesh.creation.box(extents=[radius * 2.8, 0.08, length * 0.16])
        f.apply_transform(sr.make_transform(rot_z_deg=k * 45.0, translate=(0.0, 0.0, length * 0.08)))
        fins.append(f)
    return trimesh.util.concatenate([body, nose, *fins])


def _orient_along(mesh: trimesh.Trimesh, origin: np.ndarray, target_dir: np.ndarray) -> trimesh.Trimesh:
    """Rotate a +Z-oriented mesh to point along ``target_dir`` at ``origin``."""
    d = target_dir / max(1e-9, np.linalg.norm(target_dir))
    z_axis = np.array([0.0, 0.0, 1.0])
    m = mesh.copy()
    rot = trimesh.geometry.align_vectors(z_axis, d)
    m.apply_transform(rot)
    m.apply_translation(origin)
    return m


class BMDSimulation:
    """Strategic Layered BMD + HEL + THAAD + Real 8x8 TEL B-Rep showcase."""

    def __init__(self) -> None:
        self.width = 1920
        self.height = 1080
        self.vp_rect = (18, 96, 1218, 1022)
        self.timeline_card = (1234, 96, 1902, 540)
        self.spec_card = (1234, 556, 1902, 1022)

    def _render_main_scene(self, off_screen: bool = True) -> Tuple[np.ndarray, dict[str, Tuple[float, float]]]:
        vp_w = self.vp_rect[2] - self.vp_rect[0]
        vp_h = self.vp_rect[3] - self.vp_rect[1]
        pl = sr.create_plotter(window_size=(vp_w, vp_h), bg_bottom="#091326", bg_top="#02050c", off_screen=off_screen, bright_studio=True)

        # Curved Earth tactical theater patch
        u = np.linspace(-38.0, 38.0, 56)
        v = np.linspace(-26.0, 26.0, 40)
        X, Y = np.meshgrid(u, v)
        R_earth = 160.0
        Z = np.sqrt(np.maximum(1.0, R_earth**2 - X**2 - Y**2)) - R_earth
        earth = pv.StructuredGrid(X, Y, Z)
        earth["elev"] = np.clip(0.5 + 0.35 * np.sin(X * 0.09) * np.cos(Y * 0.11) + 0.15 * np.sin(X * 0.22 - Y * 0.17), 0.0, 1.0).ravel(order="F")
        pl.add_mesh(earth, scalars="elev", cmap=["#07172b", "#0b243d", "#143547", "#1d4644"], show_scalar_bar=False, smooth_shading=True, specular=0.25)

        # Subtle tactical theater grid projected on curved Earth
        for gx in range(-32, 34, 8):
            gy = np.linspace(-24, 24, 30)
            gz = np.sqrt(np.maximum(1.0, R_earth**2 - gx**2 - gy**2)) - R_earth + 0.06
            pl.add_mesh(pv.Spline(np.column_stack([np.full_like(gy, gx), gy, gz]), 30), color="#1e3a5f", opacity=0.35, line_width=1.0, lighting=False)
        for gy_v in range(-20, 22, 8):
            gx_l = np.linspace(-36, 36, 36)
            gz = np.sqrt(np.maximum(1.0, R_earth**2 - gx_l**2 - gy_v**2)) - R_earth + 0.06
            pl.add_mesh(pv.Spline(np.column_stack([gx_l, np.full_like(gx_l, gy_v), gz]), 36), color="#1e3a5f", opacity=0.35, line_width=1.0, lighting=False)

        def _ez(x: float, y: float) -> float:
            return math.sqrt(max(1.0, R_earth**2 - x**2 - y**2)) - R_earth

        def _enorm(x: float, y: float) -> np.ndarray:
            n = np.array([x, y, math.sqrt(max(1.0, R_earth**2 - x**2 - y**2))], dtype=np.float64)
            return n / np.linalg.norm(n)

        # Atmospheric altitude boundary rings (12 km / 50 km / 100 km Karman Line stylized)
        for alt, col, op in ((3.2, "#38bdf8", 0.30), (11.5, "#60a5fa", 0.28), (22.5, "#818cf8", 0.38)):
            th = np.linspace(0.0, 2.0 * math.pi, 72)
            pts = np.column_stack([26.0 * np.cos(th), 18.0 * np.sin(th), np.full_like(th, alt)])
            pl.add_mesh(pv.lines_from_points(pts, close=True), color=col, opacity=op, line_width=1.4, lighting=False)

        # Ballistic missile trajectory (boost -> space midcourse -> reentry terminal)
        launch_xy = (-26.5, 4.5)
        target_xy = (19.5, -3.5)
        t = np.linspace(0.0, 1.0, 120)
        tx = launch_xy[0] + (target_xy[0] - launch_xy[0]) * t
        ty = launch_xy[1] + (target_xy[1] - launch_xy[1]) * t
        tz = 39.0 * 4.0 * t * (1.0 - t) + np.array([_ez(a, b) for a, b in zip(tx, ty, strict=True)])
        traj = np.column_stack([tx, ty, tz])

        # Tube trajectory segments for crisp depth & specular glow
        for mask, col, rad in (
            (t <= 0.17, "#f97316", 0.28),
            ((t >= 0.16) & (t <= 0.76), "#94a3b8", 0.18),
            (t >= 0.75, "#fb923c", 0.24),
        ):
            spl = pv.Spline(traj[mask], 80).tube(radius=rad, n_sides=16)
            pl.add_mesh(spl, color=col, smooth_shading=True, lighting=False)

        # Ascending boost missile + glowing exhaust plume
        boost_idx = 12
        b_dir = traj[boost_idx + 2] - traj[boost_idx - 2]
        m_boost = _orient_along(_build_missile_mesh(length=3.6, radius=0.34), traj[boost_idx], b_dir)
        sr.add_pbr_mesh(pl, m_boost, color="#e2e8f0", metallic=0.72, roughness=0.30, feature_angle=35.0)
        plume = sr.make_translucent_beam_cone(traj[boost_idx], -b_dir, length=4.8, half_angle_deg=11.0, resolution=24)
        pl.add_mesh(plume, color="#f97316", opacity=0.65, lighting=False)

        # Midcourse decoy cloud deployed near apogee
        rng = np.random.default_rng(42)
        for d in range(3):
            sl = slice(42, 84)
            d_pts = traj[sl].copy()
            d_pts[:, 0] += (d - 1) * 1.4 + rng.normal(0.0, 0.25, len(d_pts))
            d_pts[:, 1] += (d - 1) * 0.9 + rng.normal(0.0, 0.25, len(d_pts))
            d_pts[:, 2] *= 0.94 - 0.04 * d
            pl.add_mesh(pv.Spline(d_pts, 28), color="#64748b", opacity=0.55, line_width=1.4, lighting=False)
            pl.add_mesh(pv.Sphere(radius=0.38, center=d_pts[len(d_pts) // 2]), color="#94a3b8", opacity=0.75)

        # Reentry warhead RV marker
        wh_idx = 89
        wh_dir = traj[wh_idx + 2] - traj[wh_idx - 2]
        rv = _orient_along(_build_missile_mesh(length=2.4, radius=0.36), traj[wh_idx], wh_dir)
        sr.add_pbr_mesh(pl, rv, color="#ef4444", metallic=0.65, roughness=0.35, feature_angle=35.0)

        # Real OpenCASCADE B-Rep QEMWS_Mobile_8x8_TEL.glb ground radar station
        # Grounded flush to the curved Earth surface normal so all 8 tires sit cleanly on terrain
        tel_x, tel_y = 7.0, -10.5
        tel_z = _ez(tel_x, tel_y)
        tel_normal = _enorm(tel_x, tel_y)
        tel_align = trimesh.geometry.align_vectors(np.array([0.0, 0.0, 1.0]), tel_normal)
        tel_local = sr.make_transform(scale=0.00055, rot_z_deg=145.0, translate=(0.0, 0.0, 0.0))
        tel_center_shift = sr.make_transform(translate=(-6800.0, 0.0, 0.0))
        tel_world_t = sr.make_transform(translate=(tel_x, tel_y, tel_z))
        tel_tf = tel_world_t @ tel_align @ tel_local @ tel_center_shift
        sr.add_glb_assembly(pl, "QEMWS_Mobile_8x8_TEL.glb", transform=tel_tf, glow_radome=True)

        # Compute actual transformed parabolic dish center so detection dome emanates from real dish
        tel_scene = trimesh.load(str(sr.GLB_DIR / "QEMWS_Mobile_8x8_TEL.glb"))
        dish_local = tel_scene.geometry["Metamaterial_Parabolic_Dish"].centroid
        dish_world = trimesh.transform_points([dish_local], tel_tf)[0]

        # QEMWS ground upward detection dome cone originating from real parabolic dish face
        q_cone = sr.make_translucent_beam_cone(dish_world, tel_normal, length=26.0, half_angle_deg=34.0, resolution=56)
        pl.add_mesh(q_cone, color="#34d399", opacity=0.09, smooth_shading=True, lighting=False)

        # High-altitude AEW&C QEMWS cueing asset (swept wings + tail + rotodome) + emerald boost-cue beam
        aw_pos = np.array([-13.5, 11.5, 11.0])
        aw_fwd = np.array([1.0, -0.35, 0.0])
        aw_fuse = trimesh.creation.cylinder(radius=0.36, height=3.2, sections=16)
        aw_fuse.apply_transform(sr.make_transform(rot_y_deg=90.0))
        aw_nose = trimesh.creation.cone(radius=0.36, height=0.85, sections=16)
        aw_nose.apply_transform(sr.make_transform(rot_y_deg=90.0, translate=(1.6, 0.0, 0.0)))
        aw_wing_l = sr.make_airfoil_wing([-0.3, 0.2, 0.12], [-1.0, 2.3, -0.05], 0.95, 0.34, 0.12, 0.08)
        aw_wing_r = sr.make_airfoil_wing([-0.3, -0.2, 0.12], [-1.0, -2.3, -0.05], 0.95, 0.34, 0.12, 0.08)
        aw_vtail = sr.make_airfoil_wing([-1.5, 0.0, 0.18], [-2.0, 0.0, 1.05], 0.85, 0.45, 0.10, 0.08, vertical=True)
        aw_dome = trimesh.creation.cylinder(radius=0.72, height=0.22, sections=24)
        aw_dome.apply_translation([0.05, 0.0, 0.72])
        aw_full = trimesh.util.concatenate([aw_fuse, aw_nose, aw_wing_l, aw_wing_r, aw_vtail, aw_dome])
        aw_rot = trimesh.geometry.align_vectors(np.array([1.0, 0.0, 0.0]), aw_fwd / np.linalg.norm(aw_fwd))
        aw_full.apply_transform(aw_rot)
        aw_full.apply_translation(aw_pos)
        sr.add_pbr_mesh(pl, aw_full, color="#38bdf8", metallic=0.72, roughness=0.28, feature_angle=35.0)
        cue_line = pv.Line(aw_pos, traj[boost_idx]).tube(radius=0.14, n_sides=12)
        pl.add_mesh(cue_line, color="#34d399", lighting=False, opacity=0.88)

        # THAAD Midcourse launcher & climbing interceptor trajectory
        th_pos = np.array([-1.0, -9.0, _ez(-1.0, -9.0)])
        pl.add_mesh(pv.Cylinder(center=th_pos + np.array([0, 0, 0.7]), direction=(0, 0, 1), radius=0.95, height=1.4), color="#22d3ee", pbr=True, metallic=0.6, roughness=0.35)
        mid_idx = 52
        int_pts = np.column_stack([
            np.linspace(th_pos[0], traj[mid_idx, 0], 40),
            np.linspace(th_pos[1], traj[mid_idx, 1], 40),
            np.linspace(th_pos[2] + 0.8, traj[mid_idx, 2], 40),
        ])
        pl.add_mesh(pv.Spline(int_pts, 40).tube(radius=0.16, n_sides=12), color="#22d3ee", lighting=False, opacity=0.92)
        int_m = _orient_along(_build_missile_mesh(length=2.8, radius=0.26), int_pts[28], int_pts[30] - int_pts[26])
        sr.add_pbr_mesh(pl, int_m, color="#67e8f9", metallic=0.78, roughness=0.26, feature_angle=35.0)

        # HEL terminal beam director + coherent magenta-white laser beam hitting warhead
        hel_pos = np.array([15.5, -9.2, _ez(15.5, -9.2)])
        pl.add_mesh(pv.Sphere(center=hel_pos + np.array([0, 0, 1.0]), radius=1.05), color="#e879f9", pbr=True, metallic=0.65, roughness=0.25)
        term_idx = 104
        laser = pv.Line(hel_pos + np.array([0, 0, 1.4]), traj[term_idx]).tube(radius=0.18, n_sides=14)
        pl.add_mesh(laser, color="#e879f9", lighting=False, opacity=0.95)
        pl.add_mesh(pv.Sphere(center=traj[term_idx], radius=1.05), color="#fde047", lighting=False, opacity=0.96)

        # Launch site & Defended City beacon rings aligned to curved Earth surface normal
        ln = _enorm(*launch_xy)
        lp = np.array([launch_xy[0], launch_xy[1], _ez(*launch_xy)]) + ln * 0.10
        pl.add_mesh(pv.Disc(center=lp, inner=1.0, outer=1.8, normal=ln), color="#ef4444", lighting=False)
        cn = _enorm(*target_xy)
        city_pos = np.array([target_xy[0], target_xy[1], _ez(*target_xy)]) + cn * 0.10
        pl.add_mesh(pv.Disc(center=city_pos, inner=1.2, outer=2.2, normal=cn), color="#38bdf8", lighting=False)
        # Subtle city block cluster for grounded scale
        for dx, dy, h in ((0.0, 0.0, 1.8), (1.1, 0.5, 1.1), (-0.9, 0.7, 1.4), (0.5, -0.9, 0.9)):
            bx, by = target_xy[0] + dx, target_xy[1] + dy
            bz = _ez(bx, by)
            b = pv.Box(bounds=(bx - 0.32, bx + 0.32, by - 0.32, by + 0.32, bz, bz + h))
            pl.add_mesh(b, color="#7dd3fc", pbr=True, metallic=0.4, roughness=0.45)

        pl.camera.position = (-7.0, -88.0, 34.0)
        pl.camera.focal_point = (-2.0, -2.0, 18.5)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 36.0
        pl.renderer.ResetCameraClippingRange()

        if off_screen:
            img = pl.screenshot(return_img=True)
            anchors = {
                "launch": sr.project_world_to_pixel(pl, (launch_xy[0], launch_xy[1], _ez(*launch_xy) + 0.5), (vp_w, vp_h)),
                "boost": sr.project_world_to_pixel(pl, traj[boost_idx], (vp_w, vp_h)),
                "awacs": sr.project_world_to_pixel(pl, aw_pos, (vp_w, vp_h)),
                "decoys": sr.project_world_to_pixel(pl, traj[56] + np.array([0, 0, 1.5]), (vp_w, vp_h)),
                "warhead": sr.project_world_to_pixel(pl, traj[wh_idx], (vp_w, vp_h)),
                "thaad": sr.project_world_to_pixel(pl, th_pos + np.array([0, 0, 1.2]), (vp_w, vp_h)),
                "tel": sr.project_world_to_pixel(pl, dish_world, (vp_w, vp_h)),
                "hel": sr.project_world_to_pixel(pl, hel_pos + np.array([0, 0, 1.2]), (vp_w, vp_h)),
                "intercept": sr.project_world_to_pixel(pl, traj[term_idx], (vp_w, vp_h)),
                "city": sr.project_world_to_pixel(pl, city_pos + np.array([0, 0, 1.2]), (vp_w, vp_h)),
                "karman": sr.project_world_to_pixel(pl, (24.0, 8.0, 22.5), (vp_w, vp_h)),
            }
            pl.close()
            return img, anchors

        pl.show()
        return np.zeros((vp_h, vp_w, 3), dtype=np.uint8), {}

    def _draw_timeline_card(self, canvas: sr.Image.Image, box: Tuple[int, int, int, int], fonts: dict) -> None:
        """Draw crisp non-overlapping BMD engagement timeline & apogee curve."""
        x0, y0, x1, y1 = box
        draw = ImageDraw.Draw(canvas, "RGBA")
        px0, px1 = x0 + 26, x1 - 24
        t_max = 920.0

        def tx(sec: float) -> float:
            return px0 + (sec / t_max) * (px1 - px0)

        # True RGBA overlay layer so translucent ribbons & apogee fill blend smoothly!
        ov, odraw = sr.new_overlay(canvas)

        # Top phase ribbon
        bar_y0, bar_y1 = y0 + 16, y0 + 42
        for t0, t1, lbl, col in (
            (0, 90, "BOOST", sr.ACCENT_RED),
            (90, 720, "MIDCOURSE (SPACE)", sr.TEXT_MUTED),
            (720, 870, "TERMINAL", sr.ACCENT_AMBER),
        ):
            odraw.rounded_rectangle([(tx(t0), bar_y0), (tx(t1), bar_y1)], radius=3, fill=(*col, 58), outline=(*col, 210), width=1)
            lw = odraw.textlength(lbl, font=fonts["small_bold"])
            if tx(t1) - tx(t0) > lw + 6:
                odraw.text(((tx(t0) + tx(t1) - lw) / 2, bar_y0 + 7), lbl, font=fonts["small_bold"], fill=(*col, 255))

        # Altitude parabolic curve (500 km apogee)
        base_y = y0 + 206
        peak_h = 128.0
        ts = np.linspace(0, 870, 90)
        alt_pts = [(tx(float(s)), base_y - peak_h * 4.0 * (s / 870.0) * (1.0 - s / 870.0)) for s in ts]
        odraw.polygon(alt_pts + [(tx(870), base_y), (tx(0), base_y)], fill=(30, 58, 95, 88))
        canvas.alpha_composite(ov)
        draw = ImageDraw.Draw(canvas, "RGBA")
        draw.line(alt_pts, fill=(*sr.TEXT_PRIMARY, 240), width=2)
        draw.line([(px0, base_y), (px1, base_y)], fill=(51, 65, 85, 220), width=1)

        ap_lbl = "APOGEE  500 km (EXOSPHERIC)"
        aw = draw.textlength(ap_lbl, font=fonts["small_bold"])
        draw.text((tx(435) - aw / 2, base_y - peak_h - 19), ap_lbl, font=fonts["small_bold"], fill=(*sr.ACCENT_CYAN_SOFT, 255))

        # Status badge inside curve arch
        badge = "THREAT NEUTRALIZED"
        bw = int(draw.textlength(badge, font=fonts["badge"])) + 26
        bx0 = int(tx(435) - bw / 2)
        by0 = int(base_y - 68)
        draw.rounded_rectangle([(bx0, by0), (bx0 + bw, by0 + 30)], radius=5, fill=(6, 48, 38, 235), outline=(*sr.ACCENT_EMERALD, 235), width=2)
        draw.text((bx0 + 13, by0 + 8), badge, font=fonts["badge"], fill=(*sr.ACCENT_EMERALD, 255))

        # Bottom timeline bar + spaced event markers (staggered 2 rows, zero overlap!)
        tl_y = y1 - 82
        events = [
            (0, "T+0s", "Launch", sr.ACCENT_RED, -1, 0),
            (30, "T+30s", "QEMWS Cue", sr.ACCENT_EMERALD, 1, 0),
            (90, "T+90s", "Alert Bus", sr.ACCENT_GOLD, -1, 24),
            (300, "T+300s", "THAAD Launch", sr.ACCENT_CYAN_SOFT, -1, 0),
            (720, "T+720s", "Terminal", sr.ACCENT_AMBER, -1, 0),
            (840, "T+840s", "HEL Fire", sr.ACCENT_MAGENTA, 1, 0),
            (870, "T+870s", "Intercept", sr.ACCENT_GOLD, -1, 0),
        ]
        draw.rectangle([(tx(0), tl_y - 6), (tx(870), tl_y + 6)], fill=(30, 52, 78, 220))
        for i in range(len(events) - 1):
            draw.rectangle([(tx(events[i][0]), tl_y - 5), (tx(events[i + 1][0]), tl_y + 5)], fill=(*events[i][3], 130))

        for t_s, t_lbl, desc, col, row_dir, x_nudge in events:
            ex = tx(t_s)
            draw.ellipse([(ex - 6, tl_y - 6), (ex + 6, tl_y + 6)], fill=(*col, 255), outline=(255, 255, 255, 220), width=1)
            tw = max(draw.textlength(t_lbl, font=fonts["small_bold"]), draw.textlength(desc, font=fonts["small"]))
            tx_c = max(x0 + 6, min(ex + x_nudge - tw / 2, x1 - tw - 6))
            anchor_x = tx_c + tw / 2 if x_nudge else ex
            if row_dir < 0:
                ly = tl_y - 38 if x_nudge else tl_y - 34
                draw.line([(ex, tl_y - 6), (anchor_x, ly + 22)], fill=(*col, 175), width=1)
            else:
                ly = tl_y + 18
                draw.line([(ex, tl_y + 6), (anchor_x, ly - 2)], fill=(*col, 175), width=1)
            draw.text((tx_c, ly), t_lbl, font=fonts["small_bold"], fill=(*col, 255))
            draw.text((tx_c, ly + 13), desc, font=fonts["small"], fill=(*sr.TEXT_PRIMARY, 230))

        # Axis ticks
        for sec in (0, 200, 400, 600, 800):
            draw.line([(tx(sec), y1 - 14), (tx(sec), y1 - 8)], fill=(*sr.TEXT_DIM, 220), width=1)
            lbl = f"{sec}s"
            draw.text((tx(sec) - draw.textlength(lbl, font=fonts["small"]) / 2, y1 - 28), lbl, font=fonts["small"], fill=(*sr.TEXT_MUTED, 220))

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
        # Glowing laser intercept flare + boost plume flare
        sr.add_glow_circle(canvas, (anchors["intercept"][0] + vx0, anchors["intercept"][1] + vy0), 26, sr.ACCENT_GOLD, alpha=165)
        sr.add_glow_circle(canvas, (anchors["boost"][0] + vx0, anchors["boost"][1] + vy0), 16, sr.ACCENT_AMBER, alpha=130)

        sr.draw_callout(canvas, anchors["launch"], (130, 565), "LAUNCH SITE", "T+0 s  |  Boost Ignition", fonts, sr.ACCENT_RED, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["boost"], (110, 265), "BOOST DETECTED", "T+30 s  |  AEW&C QEMWS Cue", fonts, sr.ACCENT_EMERALD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["awacs"], (345, 425), "A-50EI QEMWS", "High-Alt IR + Quantum Cue", fonts, sr.ACCENT_CYAN, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["decoys"], (855, 110), "DECOY CLUSTER", "QTNSD Wavefunction Discrimination", fonts, sr.TEXT_MUTED, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["warhead"], (955, 225), "REENTRY WARHEAD", "Terminal Plasma Phase", fonts, sr.ACCENT_RED, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["intercept"], (1095, 365), "INTERCEPT!", "T+870 s  |  HEL 6.54 ms Lock", fonts, sr.ACCENT_GOLD, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["thaad"], (385, 815), "THAAD BATTERY", "Midcourse Kinetic Intercept", fonts, sr.ACCENT_CYAN_SOFT, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["tel"], (650, 865), "QEMWS 8x8 TEL", "Real B-Rep Ground Station (.glb)", fonts, sr.ACCENT_GOLD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["hel"], (985, 815), "HEL DIRECTOR", "High-Energy Laser Terminal", fonts, sr.ACCENT_MAGENTA, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["city"], (1120, 620), "DEFENDED CITY", "Zero-Leakage Protection", fonts, sr.ACCENT_CYAN, "right", (vx0, vy0), self.vp_rect)

        sr.draw_viewport_hud(
            canvas,
            self.vp_rect,
            fonts,
            "STYLIZED THEATER SCALE  |  SHELLS: 12 km / 50 km / 100 km KARMAN LINE",
            "LAYERED BMD // QEMWS KILL-CHAIN",
            accent_rgb=sr.ACCENT_GOLD,
        )

        tl_box = sr.draw_panel_card(canvas, self.timeline_card, "ENGAGEMENT TIMELINE & APOGEE PROFILE", fonts, sr.ACCENT_GOLD)
        self._draw_timeline_card(canvas, tl_box, fonts)

        spec_box = sr.draw_panel_card(canvas, self.spec_card, "MULTI-LAYER BMD ARCHITECTURE", fonts, sr.ACCENT_CYAN)
        sr.draw_spec_sections(
            canvas,
            spec_box,
            [
                ("LAYER 1 — BOOST DETECTION (T+30 s)", [
                    ("Sensor Node", "A-50EI AEW&C IR + QEMWS Cue", sr.ACCENT_EMERALD),
                    ("Reference Scale", "50 km X-Band  |  P^(1/4) Power-Law", sr.ACCENT_CYAN_SOFT),
                    ("Alert Transport", "Photonic Bus  (4.50 ms Handoff)", sr.ACCENT_GOLD),
                ]),
                ("LAYER 2 — MIDCOURSE INTERCEPT (T+300 s)", [
                    ("Weapon System", "THAAD Guided by QEMWS Track", sr.ACCENT_CYAN_SOFT),
                    ("Countermeasure Defeat", "True RV vs Decoy Discrimination", sr.ACCENT_EMERALD),
                    ("Discrimination Core", "Lindblad Collapse + QTNSD (0.85 ms)", sr.TEXT_PRIMARY),
                ]),
                ("LAYER 3 — TERMINAL DEFENSE (T+840 s)", [
                    ("Ground Radar (B-Rep)", "QEMWS_Mobile_8x8_TEL.glb (Ø2.8 m)", sr.ACCENT_GOLD),
                    ("Endgame Effector", "High-Energy Laser (HEL)", sr.ACCENT_MAGENTA),
                    ("Fire-Control Lock", "6.54 ± 0.4 ms  (464x vs AESA)", sr.ACCENT_EMERALD),
                    ("Total Engagement Time", "14.5 min  (870 s Launch->Kill)", sr.TEXT_PRIMARY),
                ]),
            ],
            fonts,
        )

        sr.draw_frame_chrome(
            canvas,
            fonts,
            title="QEMWS Tactical Integration — Layered Ballistic Missile Defense",
            subtitle="AEW&C Boost Cue  |  THAAD Midcourse Discrimination  |  6.54 ms Terminal HEL Handoff",
            domain_badge="STRATEGIC BMD // DOMAIN-05",
            status_badge="KILL-CHAIN VERIFIED",
            footer_left="Ground Asset: QEMWS_Mobile_8x8_TEL.glb (OpenCASCADE / build123d)  |  Renderer: PyVista VTK PBR",
            accent_rgb=sr.ACCENT_GOLD,
        )
        sr.finish_output(canvas, save_path, show=show)


def main() -> None:
    parser = argparse.ArgumentParser(description="QEMWS Ballistic Missile Defense Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (str(SCRIPT_DIR.parent / "cad_output" / "renders" / "sim_bmd.png") if headless else None)

    print("\n" + "=" * 70)
    print("  QEMWS BALLISTIC MISSILE DEFENSE SIMULATION (PyVista VTK PBR)")
    print("=" * 70)
    BMDSimulation().run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
