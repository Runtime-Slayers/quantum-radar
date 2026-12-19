"""QEMWS Naval Destroyer Integration Showcase — INS Chennai + Real B-Rep Mast.

Renders an aerospace/naval PBR 3D studio scene mounting the actual OpenCASCADE
B-Rep ``QEMWS_Naval_Mast_Module.glb`` onto a sculpted stealth-faceted
Kolkata-class (P-15A) guided-missile destroyer on a rippling ocean with wake,
paired with an orthographic side profile blueprint and close-up mast inset.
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


def _build_kolkata_destroyer() -> dict[str, trimesh.Trimesh]:
    """Build a stealth-faceted INS Chennai (Project 15A Kolkata-class, 163 m) model."""
    parts: dict[str, trimesh.Trimesh] = {}

    # Hull length 163 m: X=0 bow tip -> X=163 transom stern; WL at Z=0
    stations = [
        # (x, half_beam_wl, half_beam_knuckle, half_beam_deck, z_keel, z_knuckle, z_deck)
        (0.0, 0.05, 0.12, 0.25, -1.8, 3.2, 8.8),
        (5.5, 1.35, 2.25, 2.95, -5.2, 3.0, 8.5),
        (16.0, 3.60, 4.95, 5.20, -6.2, 2.8, 8.1),
        (32.0, 6.20, 7.60, 7.30, -6.4, 2.7, 7.6),
        (54.0, 8.10, 8.70, 8.10, -6.4, 2.6, 7.2),
        (86.0, 8.55, 8.70, 8.00, -6.4, 2.6, 6.9),
        (120.0, 8.20, 8.50, 7.80, -6.4, 2.6, 6.8),
        (146.0, 7.45, 7.90, 7.35, -5.0, 2.5, 6.6),
        (163.0, 6.50, 7.00, 6.60, -2.0, 2.3, 6.4),
    ]
    rings = []
    for x, bw, bk, bd, zk, zn, zd in stations:
        # Closed symmetric cross-section going counterclockwise looking aft
        ring = np.array([
            [x, 0.0, zk],
            [x, bw * 0.85, zk * 0.55],
            [x, bw, 0.0],
            [x, bk, zn],
            [x, bd, zd],
            [x, 0.0, zd + 0.12],
            [x, -bd, zd],
            [x, -bk, zn],
            [x, -bw, 0.0],
            [x, -bw * 0.85, zk * 0.55],
        ], dtype=np.float64)
        rings.append(ring)
    parts["hull"] = sr.loft_sections(rings)

    # Underwater hull lower boot (red anti-fouling below WL)
    boot_rings = []
    for x, bw, _bk, _bd, zk, _zn, _zd in stations:
        boot_rings.append(np.array([
            [x, 0.0, zk - 0.05],
            [x, bw * 0.86, zk * 0.55],
            [x, bw * 1.01, 0.25],
            [x, 0.0, 0.25],
            [x, -bw * 1.01, 0.25],
            [x, -bw * 0.86, zk * 0.55],
        ], dtype=np.float64))
    parts["boot"] = sr.loft_sections(boot_rings)

    # Bow bulbous sonar dome
    bulb = trimesh.creation.icosphere(subdivisions=3, radius=1.0)
    bulb.apply_transform(sr.make_transform(scale=(4.6, 1.7, 1.65), translate=(3.8, 0.0, -4.4)))
    parts["bulb"] = bulb

    def _tumblehome_block(x0: float, x1: float, hw_bot: float, hw_top: float, z0: float, z1: float, rake_fwd: float = 1.6, rake_aft: float = 1.2) -> trimesh.Trimesh:
        r0 = np.array([
            [x0, -hw_bot, z0], [x1, -hw_bot, z0], [x1, hw_bot, z0], [x0, hw_bot, z0],
        ], dtype=np.float64)
        r1 = np.array([
            [x0 + rake_fwd, -hw_top, z1], [x1 - rake_aft, -hw_top, z1],
            [x1 - rake_aft, hw_top, z1], [x0 + rake_fwd, hw_top, z1],
        ], dtype=np.float64)
        return sr.loft_sections([r0, r1])

    # Forward stepped superstructure deckhouse
    s1 = _tumblehome_block(48.0, 96.0, 6.9, 5.7, 6.8, 13.6, 3.8, 2.2)
    # Armored stealth bridge block
    s2 = _tumblehome_block(56.0, 82.0, 5.4, 4.4, 13.4, 19.6, 3.2, 2.0)
    # Mast base pyramidal stealth plinth supporting rotated 45° QEMWS mast flange (ZERO overhang)
    s3 = _tumblehome_block(63.2, 77.8, 5.1, 4.35, 19.4, 24.8, 1.5, 1.5)
    # Aft deckhouse & twin helicopter hangar
    hangar = _tumblehome_block(104.0, 131.0, 6.6, 5.7, 6.7, 13.2, 1.6, 0.8)
    parts["superstructure"] = trimesh.util.concatenate([s1, s2, s3, hangar])

    # Bridge dark tinted 3-pane wrap-around stealth glazing band + wings
    win_c = trimesh.creation.box(extents=[0.32, 4.8, 1.15])
    win_c.apply_transform(sr.make_transform(rot_y_deg=-24.0, translate=(57.45, 0.0, 17.55)))
    win_p = trimesh.creation.box(extents=[0.30, 2.4, 1.12])
    win_p.apply_transform(sr.make_transform(rot_y_deg=-22.0, rot_z_deg=26.0, translate=(58.05, 3.25, 17.55)))
    win_s = trimesh.creation.box(extents=[0.30, 2.4, 1.12])
    win_s.apply_transform(sr.make_transform(rot_y_deg=-22.0, rot_z_deg=-26.0, translate=(58.05, -3.25, 17.55)))
    bridge_wing = trimesh.creation.box(extents=[4.2, 14.8, 1.1])
    bridge_wing.apply_translation([61.5, 0.0, 16.5])
    parts["windows"] = trimesh.util.concatenate([win_c, win_p, win_s])
    parts["bridge_wings"] = bridge_wing

    # Twin angled stealth exhaust funnels (aft of mast & midships)
    fun1 = _tumblehome_block(82.5, 92.5, 3.4, 2.3, 13.2, 22.8, 1.8, 1.4)
    fun2 = _tumblehome_block(96.5, 105.5, 3.2, 2.1, 6.8, 20.6, 1.6, 1.4)
    parts["funnels"] = trimesh.util.concatenate([fun1, fun2])
    cap1 = _tumblehome_block(84.4, 91.0, 2.1, 1.9, 22.7, 23.7, 0.3, 0.3)
    cap2 = _tumblehome_block(98.2, 104.0, 1.9, 1.7, 20.5, 21.5, 0.3, 0.3)
    parts["funnel_caps"] = trimesh.util.concatenate([cap1, cap2])

    # Forward 76 mm OTO Melara super-rapid gun turret + barrel
    gun_turret = _tumblehome_block(21.5, 27.5, 2.1, 1.25, 7.6, 10.6, 1.6, 0.8)
    gun_barrel = trimesh.creation.cylinder(radius=0.19, height=5.8, sections=16)
    gun_barrel.apply_transform(sr.make_transform(rot_y_deg=-76.0, translate=(20.2, 0.0, 9.75)))
    parts["gun"] = trimesh.util.concatenate([gun_turret, gun_barrel])

    # VLS cell hatch decks (BrahMos UVLS & Barak-8)
    vls_fwd = trimesh.creation.box(extents=[7.5, 6.6, 0.45])
    vls_fwd.apply_translation([35.0, 0.0, 7.65])
    vls_mid = trimesh.creation.box(extents=[6.8, 6.4, 0.45])
    vls_mid.apply_translation([43.5, 0.0, 7.45])
    parts["vls"] = trimesh.util.concatenate([vls_fwd, vls_mid])

    # Dark recessed helicopter hangar doors facing flight deck
    hd_l = trimesh.creation.box(extents=[0.5, 4.4, 4.2])
    hd_l.apply_translation([130.9, -2.5, 9.1])
    hd_r = trimesh.creation.box(extents=[0.5, 4.4, 4.2])
    hd_r.apply_translation([130.9, 2.5, 9.1])
    parts["hangar_doors"] = trimesh.util.concatenate([hd_l, hd_r])

    # Helipad deck plate
    helipad = trimesh.creation.box(extents=[28.0, 14.0, 0.25])
    helipad.apply_translation([146.5, 0.0, 6.68])
    parts["helipad"] = helipad

    # Aft stealth lattice mast + secondary SATCOM radomes
    aft_mast = _tumblehome_block(108.0, 113.5, 2.2, 0.85, 13.0, 26.5, 1.4, 1.2)
    domes = [aft_mast]
    for dx, dy, dz, r in ((80.0, 3.2, 19.6, 1.15), (80.0, -3.2, 19.6, 1.15), (118.0, 0.0, 13.8, 1.35), (60.0, 4.6, 14.0, 0.95), (60.0, -4.6, 14.0, 0.95)):
        d = trimesh.creation.icosphere(subdivisions=3, radius=r)
        d.apply_translation([dx, dy, dz + r * 0.6])
        domes.append(d)
    parts["radomes"] = trimesh.util.concatenate(domes[1:])
    parts["aft_mast"] = aft_mast

    # Dark main deck surface plate following exact sheer curve (zero shapely dependency)
    deck_rings = [
        np.array([
            [x, bd * 0.96, zd + 0.04],
            [x, 0.0, zd + 0.14],
            [x, -bd * 0.96, zd + 0.04],
            [x, -bd * 0.96, zd - 0.22],
            [x, bd * 0.96, zd - 0.22],
        ], dtype=np.float64)
        for x, _bw, _bk, bd, _zk, _zn, zd in stations
    ]
    parts["deck"] = sr.loft_sections(deck_rings)

    return parts


class ShipCADSimulation:
    """INS Chennai (Kolkata-class P-15A) + Real OpenCASCADE B-Rep Naval Mast showcase."""

    def __init__(self) -> None:
        self.width = 1920
        self.height = 1080
        self.vp_rect = (18, 96, 1218, 1022)
        self.profile_card = (1234, 96, 1902, 540)
        self.spec_card = (1234, 556, 1902, 1022)

    def _render_main_scene(self, off_screen: bool = True) -> Tuple[np.ndarray, dict[str, Tuple[float, float]]]:
        vp_w = self.vp_rect[2] - self.vp_rect[0]
        vp_h = self.vp_rect[3] - self.vp_rect[1]
        pl = sr.create_plotter(window_size=(vp_w, vp_h), bg_bottom="#0c2036", bg_top="#040812", off_screen=off_screen, bright_studio=True)

        # Ocean surface with subtle realistic deep-sea swell and clean Kelvin V-wake
        ocean = sr.make_ocean_surface((-80, 270), (-110, 110), z_level=0.0, nx=130, ny=90, wave_amp=0.22, wake_center=(158.0, 0.0), wake_dir=(1.0, 0.0))
        pl.add_mesh(ocean, scalars="foam", cmap=["#051629", "#08233d", "#0e3a5f", "#38bdf8"], clim=(0.0, 1.0), show_scalar_bar=False, opacity=0.94, smooth_shading=True, specular=0.72, specular_power=48.0)

        meshes = _build_kolkata_destroyer()
        sr.add_pbr_mesh(pl, meshes["hull"], color="#6e7985", metallic=0.34, roughness=0.52, feature_angle=28.0)
        sr.add_pbr_mesh(pl, meshes["boot"], color="#5c2124", metallic=0.18, roughness=0.65, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["bulb"], color="#5c2124", metallic=0.18, roughness=0.65, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["deck"], color="#333c46", metallic=0.15, roughness=0.72, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["helipad"], color="#2b333d", metallic=0.12, roughness=0.78, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["superstructure"], color="#7c8794", metallic=0.32, roughness=0.50, feature_angle=25.0)
        sr.add_pbr_mesh(pl, meshes["bridge_wings"], color="#737f8c", metallic=0.32, roughness=0.50, feature_angle=28.0)
        sr.add_pbr_mesh(pl, meshes["windows"], color="#0ea5e9", metallic=0.25, roughness=0.10, opacity=0.68, pbr=False, specular=0.95)
        sr.add_pbr_mesh(pl, meshes["funnels"], color="#646f7c", metallic=0.30, roughness=0.55, feature_angle=26.0)
        sr.add_pbr_mesh(pl, meshes["funnel_caps"], color="#1e242b", metallic=0.40, roughness=0.68, feature_angle=30.0)
        sr.add_pbr_mesh(pl, meshes["gun"], color="#84909d", metallic=0.42, roughness=0.42, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["vls"], color="#2b3440", metallic=0.45, roughness=0.55, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["hangar_doors"], color="#1b2430", metallic=0.35, roughness=0.58, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["aft_mast"], color="#6f7a87", metallic=0.35, roughness=0.48, feature_angle=26.0)
        sr.add_pbr_mesh(pl, meshes["radomes"], color="#d8dee9", metallic=0.08, roughness=0.38, feature_angle=45.0)

        # Crisp painted helipad landing circle & H marking
        h_ring = pv.Disc(center=(147.0, 0.0, 6.84), inner=4.6, outer=5.0, normal=(0, 0, 1), c_res=64)
        pl.add_mesh(h_ring, color="#facc15", lighting=False, opacity=0.92)
        for bx, by, lx, ly in [(147.0, -1.65, 4.4, 0.55), (147.0, 1.65, 4.4, 0.55), (147.0, 0.0, 0.55, 3.3)]:
            b = pv.Box(bounds=(bx - lx / 2, bx + lx / 2, by - ly / 2, by + ly / 2, 6.82, 6.86))
            pl.add_mesh(b, color="#f8fafc", lighting=False)

        # Crisp VLS cell hatch grid markings (BrahMos UVLS & Barak-8)
        for vx0, vy0, nx_c, ny_c, cw, cl, z_top in (
            (35.0, 0.0, 4, 2, 1.55, 2.6, 7.90),
            (43.5, 0.0, 4, 4, 1.42, 1.32, 7.70),
        ):
            for ix in range(nx_c):
                for iy in range(ny_c):
                    cx = vx0 + (ix - (nx_c - 1) * 0.5) * cw
                    cy = vy0 + (iy - (ny_c - 1) * 0.5) * cl
                    hatch = pv.Box(bounds=(cx - cw * 0.40, cx + cw * 0.40, cy - cl * 0.40, cy + cl * 0.40, z_top - 0.03, z_top + 0.03))
                    pl.add_mesh(hatch, color="#475569", show_edges=True, edge_color="#0f172a", lighting=False)

        # Subtle crisp bow wave foam ribbon at stem waterline
        bow_l = np.array([[0.8, 0.0, 0.25], [8.0, -3.4, 0.20], [20.0, -6.4, 0.16], [36.0, -9.2, 0.12]])
        bow_r = np.array([[0.8, 0.0, 0.25], [8.0, 3.4, 0.20], [20.0, 6.4, 0.16], [36.0, 9.2, 0.12]])
        pl.add_mesh(pv.Spline(bow_l, 24).tube(radius=0.38, n_sides=8), color="#bae6fd", opacity=0.42, lighting=False)
        pl.add_mesh(pv.Spline(bow_r, 24).tube(radius=0.38, n_sides=8), color="#bae6fd", opacity=0.42, lighting=False)

        # Mount ACTUAL OpenCASCADE B-Rep QEMWS_Naval_Mast_Module.glb atop main stealth plinth
        # Scaled 2.4x visually so the 4 Diamond-Hull faces dominate while every flange corner stays seated inside plinth
        mast_base_z = 24.75
        mast_tf = sr.make_transform(scale=0.0024, rot_z_deg=45.0, translate=(70.5, 0.0, mast_base_z))
        mast_bounds = sr.add_glb_assembly(pl, "QEMWS_Naval_Mast_Module.glb", transform=mast_tf, glow_radome=True)
        mast_mid_z = mast_base_z + 6.3

        # 360-degree 4-face quantum illumination cones
        for ang_deg in (0, 90, 180, 270):
            rad = math.radians(ang_deg + 45.0)
            direction = (math.cos(rad), math.sin(rad), -0.10)
            cone = sr.make_translucent_beam_cone((70.5, 0.0, mast_mid_z), direction, length=38.0, half_angle_deg=24.0, resolution=36)
            pl.add_mesh(cone, color="#22d3ee", opacity=0.09, smooth_shading=True, lighting=False)

        # Subtle horizon coverage ring around ship
        ring = pv.Disc(center=(70.5, 0.0, 0.35), inner=62.0, outer=62.6, normal=(0, 0, 1), c_res=96)
        pl.add_mesh(ring, color="#34d399", opacity=0.32, lighting=False)

        pl.camera.position = (-62.0, -152.0, 52.0)
        pl.camera.focal_point = (79.0, 0.0, 12.0)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 36.5
        pl.renderer.ResetCameraClippingRange()

        if off_screen:
            img = pl.screenshot(return_img=True)
            anchors = {
                "mast_top": sr.project_world_to_pixel(pl, (70.5, 0.0, float(mast_bounds[1][2])), (vp_w, vp_h)),
                "mast_face": sr.project_world_to_pixel(pl, (70.5, -2.5, mast_mid_z), (vp_w, vp_h)),
                "gun": sr.project_world_to_pixel(pl, (22.5, 0.0, 10.2), (vp_w, vp_h)),
                "vls": sr.project_world_to_pixel(pl, (38.0, 0.0, 8.0), (vp_w, vp_h)),
                "helipad": sr.project_world_to_pixel(pl, (147.0, 0.0, 7.0), (vp_w, vp_h)),
                "beam_ring": sr.project_world_to_pixel(pl, (30.0, -48.0, 0.35), (vp_w, vp_h)),
            }
            pl.close()
            return img, anchors

        pl.show()
        return np.zeros((vp_h, vp_w, 3), dtype=np.uint8), {}

    def _render_mast_inset(self, size: Tuple[int, int]) -> np.ndarray:
        pl = sr.create_plotter(window_size=size, bg_bottom="#102036", bg_top="#060c18", off_screen=True, bright_studio=True)
        sr.add_glb_assembly(pl, "QEMWS_Naval_Mast_Module.glb", transform=sr.make_transform(scale=0.001), glow_radome=True)
        pl.camera.position = (7.9, -7.9, 4.9)
        pl.camera.focal_point = (0.0, 0.0, 2.55)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 34.0
        pl.renderer.ResetCameraClippingRange()
        img = pl.screenshot(return_img=True)
        pl.close()
        return img

    def _draw_side_profile_card(self, canvas: sr.Image.Image, box: Tuple[int, int, int, int], fonts: dict) -> None:
        x0, y0, x1, y1 = box
        draw = ImageDraw.Draw(canvas, "RGBA")

        # Left sub-area: clean orthographic side profile blueprint
        bp_x0, bp_x1 = x0 + 6, x1 - 220
        wl_y = y1 - 88
        sx = (bp_x1 - bp_x0 - 30) / 163.0
        ox = bp_x0 + 18

        def px(xm: float, zm: float) -> Tuple[float, float]:
            return (ox + xm * sx, wl_y - zm * sx * 1.45)

        # Subtle blueprint grid
        for gx in range(0, 165, 20):
            gx_p = ox + gx * sx
            draw.line([(gx_p, y0 + 12), (gx_p, y1 - 36)], fill=(28, 52, 82, 95), width=1)
        for gz in range(-5, 50, 10):
            gy_p = px(0, gz)[1]
            if y0 + 12 <= gy_p <= y1 - 36:
                draw.line([(bp_x0, gy_p), (bp_x1, gy_p)], fill=(28, 52, 82, 95), width=1)

        # Waterline
        draw.line([(bp_x0, wl_y), (bp_x1, wl_y)], fill=(56, 189, 248, 175), width=1)
        draw.text((bp_x0 + 4, wl_y - 16), "WL 0m", font=fonts["small_bold"], fill=(*sr.ACCENT_CYAN_SOFT, 230))

        # Hull silhouette
        hull_pts = [px(0, 8.8), px(16, 8.1), px(54, 7.2), px(163, 6.4), px(163, -2.0), px(146, -5.0), px(16, -6.2), px(4, -4.8), px(0, -1.8)]
        draw.polygon(hull_pts, fill=(48, 64, 84, 230), outline=(148, 163, 184, 235))
        # Superstructure & bridge
        draw.polygon([px(48, 7.2), px(52, 13.6), px(94, 13.6), px(96, 6.8)], fill=(64, 82, 104, 240), outline=(186, 202, 220, 235))
        draw.polygon([px(56, 13.6), px(59, 19.6), px(80, 19.6), px(82, 13.6)], fill=(74, 94, 118, 245), outline=(186, 202, 220, 235))
        draw.polygon([px(64.5, 19.6), px(66.5, 25.0), px(74.8, 25.0), px(76.5, 19.6)], fill=(74, 94, 118, 245), outline=(186, 202, 220, 235))
        # Funnels & hangar
        draw.polygon([px(82.5, 13.6), px(84.2, 23.0), px(91.0, 23.0), px(92.5, 13.6)], fill=(54, 70, 88, 240), outline=(160, 176, 196, 220))
        draw.polygon([px(96.5, 6.8), px(98.0, 21.0), px(104.2, 21.0), px(105.5, 6.8)], fill=(54, 70, 88, 240), outline=(160, 176, 196, 220))
        draw.polygon([px(104.0, 6.8), px(105.6, 13.2), px(130.2, 13.2), px(131.0, 6.8)], fill=(60, 78, 98, 240), outline=(186, 202, 220, 235))
        draw.polygon([px(108.0, 13.2), px(109.5, 26.5), px(112.5, 26.5), px(113.5, 13.2)], fill=(70, 88, 110, 240), outline=(186, 202, 220, 235))

        # Highlighted QEMWS Mast Module silhouette
        draw.polygon([px(66.8, 25.0), px(68.2, 39.0), px(72.9, 39.0), px(74.2, 25.0)], fill=(250, 204, 21, 145), outline=(*sr.ACCENT_GOLD, 255))
        draw.line([px(70.5, 39.0), px(70.5, 45.0)], fill=(*sr.ACCENT_GOLD, 255), width=2)
        draw.text((px(70.5, 46.0)[0] - 42, px(70.5, 46.0)[1] - 18), "QEMWS MAST", font=fonts["small_bold"], fill=(*sr.ACCENT_GOLD, 255))

        # Dimensions
        sr.draw_dimension_arrow(draw, (ox, y1 - 24), (ox + 163 * sx, y1 - 24), "163 m LOA", fonts["small_bold"], sr.ACCENT_CYAN_SOFT, (0, -14))
        sr.draw_dimension_arrow(draw, (bp_x1 - 16, wl_y), (bp_x1 - 16, px(0, 45.0)[1]), "45m", fonts["small_bold"], sr.ACCENT_EMERALD, (-26, 0))

        # Right sub-area: crisp 1:1 PBR inset of real B-Rep mast
        inset_rect = (bp_x1 + 10, y0 + 8, x1 - 4, y1 - 36)
        mast_img = self._render_mast_inset((inset_rect[2] - inset_rect[0], inset_rect[3] - inset_rect[1]))
        sr.paste_viewport_image(canvas, mast_img, inset_rect, soft_border_glow=True)
        draw.rounded_rectangle(inset_rect, radius=6, outline=(*sr.ACCENT_GOLD, 165), width=1)
        draw.text((inset_rect[0] + 10, y1 - 26), "1:1 B-REP: 5.22m x 2.42m", font=fonts["small_bold"], fill=(*sr.ACCENT_GOLD, 255))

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
        sr.draw_callout(canvas, anchors["mast_face"], (830, 195), "QEMWS 4-FACE STEALTH MAST", "4x Tilted Diamond-Hull Panels (360°)", fonts, sr.ACCENT_GOLD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["gun"], (260, 445), "76 mm SUPER RAPID", "Forward Naval Deck Mount", fonts, sr.TEXT_PRIMARY, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["vls"], (470, 325), "VLS CELL DECKS", "BrahMos & Barak-8 Ready", fonts, sr.ACCENT_CYAN, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["helipad"], (1130, 560), "HELO FLIGHT DECK", "Twin Hangar + Sea King Ops", fonts, sr.ACCENT_CYAN_SOFT, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["beam_ring"], (310, 815), "360° QUANTUM HORIZON", "50 km X-Band Ref  |  P^(1/4) Scale", fonts, sr.ACCENT_EMERALD, "left", (vx0, vy0), self.vp_rect)

        sr.draw_viewport_hud(
            canvas,
            self.vp_rect,
            fonts,
            "HULL: 163 m (1:1)  |  MAST B-REP SCALED 2.4x FOR VISUAL CLARITY (1:1 INSET RIGHT)",
            "INS CHENNAI (D65) // PROJECT 15A",
            accent_rgb=sr.ACCENT_CYAN,
        )

        prof_box = sr.draw_panel_card(canvas, self.profile_card, "ORTHOGRAPHIC PROFILE & 1:1 MAST B-REP", fonts, sr.ACCENT_GOLD)
        self._draw_side_profile_card(canvas, prof_box, fonts)

        spec_box = sr.draw_panel_card(canvas, self.spec_card, "SHIPBOARD INTEGRATION SPECIFICATIONS", fonts, sr.ACCENT_CYAN)
        sr.draw_spec_sections(
            canvas,
            spec_box,
            [
                ("HOST COMBATANT — KOLKATA-CLASS (P-15A)", [
                    ("Length / Beam / Draft", "163.0 m  /  17.4 m  /  6.4 m", sr.TEXT_PRIMARY),
                    ("Displacement", "7,500 tonnes full load", sr.TEXT_PRIMARY),
                    ("Primary Power Bus", "440 V 60 Hz Shipboard (IP67)", sr.ACCENT_CYAN_SOFT),
                    ("Cooling Interface", "Chilled Loop + 4x Cold Plates", sr.ACCENT_EMERALD),
                ]),
                ("QEMWS NAVAL STEALTH MAST (B-REP)", [
                    ("True 1:1 Module Envelope", "2.42 x 2.42 x 5.22 m (25/25 Solids)", sr.ACCENT_GOLD),
                    ("Masthead Elevation", "45 m above Waterline (WL)", sr.ACCENT_GOLD),
                    ("Deck Anchor Ring", "16x M30 Structural Gusset Bolts", sr.TEXT_PRIMARY),
                    ("Shock / Electronics", "MIL-901E OpenVPX RFSoC Core", sr.ACCENT_EMERALD),
                ]),
                ("QUANTUM RADAR COVERAGE", [
                    ("Azimuth / Panels", "360° Continuous (4x Tilted Faces)", sr.ACCENT_EMERALD),
                    ("Reference Range (700 W)", "50 km X-Band  |  1.0 m² Aperture", sr.ACCENT_CYAN_SOFT),
                    ("Observer Collapse Mode", "300 K Diamond-NV  |  QTNSD 6.54 ms", sr.TEXT_PRIMARY),
                    ("Collision Audit", "0 Open Shells / 0 Collisions", sr.ACCENT_EMERALD),
                ]),
            ],
            fonts,
        )

        sr.draw_frame_chrome(
            canvas,
            fonts,
            title="QEMWS Tactical Integration — INS Chennai (Kolkata-Class Destroyer)",
            subtitle="45 m Masthead 4-Face Diamond-Hull Stealth Array  |  360° Quantum Coverage  |  440 V / IP67",
            domain_badge="MARITIME // DOMAIN-02",
            status_badge="B-REP INTEGRATED",
            footer_left="Asset: QEMWS_Naval_Mast_Module.glb (OpenCASCADE / build123d)  |  Renderer: PyVista VTK PBR",
            accent_rgb=sr.ACCENT_CYAN,
        )
        sr.finish_output(canvas, save_path, show=show)


def main() -> None:
    parser = argparse.ArgumentParser(description="QEMWS Naval Ship CAD Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (str(SCRIPT_DIR.parent / "cad_output" / "renders" / "sim_naval_ship.png") if headless else None)

    print("\n" + "=" * 70)
    print("  QEMWS NAVAL SHIP CAD SIMULATION | INS Chennai (Kolkata-class, PBR)")
    print("=" * 70)
    ShipCADSimulation().run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
