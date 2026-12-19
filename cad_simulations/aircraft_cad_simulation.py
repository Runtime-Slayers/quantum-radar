"""QEMWS Aircraft Integration Showcase — Su-30MKI + Real B-Rep Diamond-Hull Pod.

Renders an aerospace-grade 3D CAD studio integration scene mounting the actual
OpenCASCADE B-Rep ``QEMWS_Diamond_Hull_Pod.glb`` onto a sculpted parametric
Su-30MKI airframe, paired with a zoomed cutaway of ``QEMWS_Diamond_Hull_Pod_Cutaway.glb``
and verified system telemetry.
"""

from __future__ import annotations

import argparse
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


def _build_su30mki_meshes() -> dict[str, trimesh.Trimesh]:
    """Construct a detailed, proportionally accurate parametric Su-30MKI Flanker-H."""
    parts: dict[str, trimesh.Trimesh] = {}

    # Main lofted fuselage (X=0 nose -> X=21.9 tail stinger tip)
    fuselage_stations = [
        # (x, ry, rz, z_center, power, flat_bot)
        (0.00, 0.04, 0.04, -0.05, 2.0, 1.0),
        (0.90, 0.28, 0.25, -0.03, 2.0, 1.0),
        (2.10, 0.56, 0.48, 0.00, 2.1, 0.95),
        (3.50, 0.78, 0.62, 0.04, 2.2, 0.90),
        (5.20, 0.98, 0.70, 0.08, 2.3, 0.85),
        (7.20, 1.38, 0.68, 0.08, 2.5, 0.78),
        (9.50, 1.75, 0.64, 0.06, 2.8, 0.72),
        (12.20, 1.92, 0.62, 0.05, 2.8, 0.70),
        (14.80, 1.90, 0.58, 0.06, 2.8, 0.72),
        (16.60, 1.45, 0.48, 0.08, 2.4, 0.80),
        (18.20, 0.62, 0.34, 0.10, 2.0, 0.90),
        (20.20, 0.36, 0.24, 0.08, 2.0, 0.95),
        (21.90, 0.08, 0.08, 0.06, 2.0, 1.0),
    ]
    rings = [
        sr.superellipse_ring(x, ry, rz, z_center=zc, power=pw, n=52, flat_bottom=fb)
        for x, ry, rz, zc, pw, fb in fuselage_stations
    ]
    parts["fuselage"] = sr.loft_sections(rings)

    # Radome nose tip cone (slightly darker composite)
    radome_rings = [
        sr.superellipse_ring(0.00, 0.035, 0.035, z_center=-0.05, power=2.0, n=40),
        sr.superellipse_ring(0.90, 0.285, 0.255, z_center=-0.03, power=2.0, n=40),
        sr.superellipse_ring(2.10, 0.568, 0.488, z_center=0.00, power=2.1, n=40),
    ]
    parts["radome"] = sr.loft_sections(radome_rings)

    # Dorsal avionics spine behind dual-seat canopy
    spine_stations = [
        (7.10, 0.48, 0.38, 0.90),
        (8.60, 0.52, 0.42, 0.84),
        (11.40, 0.48, 0.36, 0.72),
        (14.50, 0.38, 0.26, 0.62),
        (16.60, 0.22, 0.14, 0.48),
    ]
    spine_rings = [
        sr.superellipse_ring(x, ry, rz, z_center=zc, power=2.1, n=28, flat_bottom=0.25)
        for x, ry, rz, zc in spine_stations
    ]
    parts["spine"] = sr.loft_sections(spine_rings)

    # Dual-seat bubble canopy (translucent tinted gold-cyan glass)
    canopy_stations = [
        (3.15, 0.22, 0.12, 0.62),
        (4.10, 0.46, 0.42, 0.68),
        (5.30, 0.54, 0.55, 0.74),
        (6.45, 0.50, 0.48, 0.74),
        (7.40, 0.36, 0.26, 0.76),
    ]
    canopy_rings = [
        sr.superellipse_ring(x, ry, rz, z_center=zc, power=2.0, n=36, flat_bottom=0.15)
        for x, ry, rz, zc in canopy_stations
    ]
    parts["canopy"] = sr.loft_sections(canopy_rings)

    # Main swept trapezoidal delta wings (total span 14.7 m)
    wing_l = sr.make_airfoil_wing([9.2, 1.72, 0.08], [14.7, 7.25, -0.10], 6.4, 1.55, 0.075, 0.045)
    wing_r = sr.make_airfoil_wing([9.2, -1.72, 0.08], [14.7, -7.25, -0.10], 6.4, 1.55, 0.075, 0.045)
    parts["wings"] = trimesh.util.concatenate([wing_l, wing_r])

    # Leading-edge root extensions (LERX) blending smoothly forward
    lerx_l = sr.make_airfoil_wing([4.9, 0.85, 0.22], [9.4, 1.95, 0.10], 4.8, 6.2, 0.08, 0.06)
    lerx_r = sr.make_airfoil_wing([4.9, -0.85, 0.22], [9.4, -1.95, 0.10], 4.8, 6.2, 0.08, 0.06)
    parts["lerx"] = trimesh.util.concatenate([lerx_l, lerx_r])

    # Characteristic Su-30MKI foreplane canards
    canard_l = sr.make_airfoil_wing([5.7, 1.25, 0.20], [7.2, 3.05, 0.24], 2.05, 0.58, 0.07, 0.05)
    canard_r = sr.make_airfoil_wing([5.7, -1.25, 0.20], [7.2, -3.05, 0.24], 2.05, 0.58, 0.07, 0.05)
    parts["canards"] = trimesh.util.concatenate([canard_l, canard_r])

    # All-moving horizontal stabilators
    hstab_l = sr.make_airfoil_wing([16.1, 1.65, -0.02], [18.5, 4.95, -0.14], 3.3, 1.15, 0.065, 0.045)
    hstab_r = sr.make_airfoil_wing([16.1, -1.65, -0.02], [18.5, -4.95, -0.14], 3.3, 1.15, 0.065, 0.045)
    parts["hstabs"] = trimesh.util.concatenate([hstab_l, hstab_r])

    # Twin outward-canted vertical stabilizers with dorsal fairings
    vstab_l = sr.make_airfoil_wing([14.2, 1.48, 0.52], [16.9, 1.98, 3.85], 3.85, 1.25, 0.07, 0.045, vertical=True)
    vstab_r = sr.make_airfoil_wing([14.2, -1.48, 0.52], [16.9, -1.98, 3.85], 3.85, 1.25, 0.07, 0.045, vertical=True)
    parts["vstabs"] = trimesh.util.concatenate([vstab_l, vstab_r])

    # Twin AL-31FP engine nacelles underneath main fuselage
    nacelles = []
    nozzles = []
    for side in (-1.0, 1.0):
        yc = side * 1.18
        nac_stations = [
            (7.50, 0.44, 0.38, -0.44, 3.2),
            (8.60, 0.52, 0.44, -0.46, 3.0),
            (11.80, 0.58, 0.50, -0.42, 2.3),
            (15.20, 0.60, 0.52, -0.34, 2.0),
            (17.10, 0.54, 0.50, -0.24, 2.0),
        ]
        n_rings = [
            sr.superellipse_ring(x, ry, rz, z_center=zc, y_center=yc, power=pw, n=36)
            for x, ry, rz, zc, pw in nac_stations
        ]
        nacelles.append(sr.loft_sections(n_rings))

        noz_rings = [
            sr.superellipse_ring(17.05, 0.52, 0.49, z_center=-0.24, y_center=yc, power=2.0, n=32),
            sr.superellipse_ring(17.85, 0.44, 0.42, z_center=-0.22, y_center=yc, power=2.0, n=32),
            sr.superellipse_ring(18.08, 0.39, 0.37, z_center=-0.21, y_center=yc, power=2.0, n=32),
        ]
        nozzles.append(sr.loft_sections(noz_rings))

    parts["nacelles"] = trimesh.util.concatenate(nacelles)
    parts["nozzles"] = trimesh.util.concatenate(nozzles)

    # Wingtip launch rails (Sorbitsiya ECM / R-73 missile pylons)
    rails = []
    for side in (-1.0, 1.0):
        rail = trimesh.creation.box(extents=[2.15, 0.14, 0.16])
        rail.apply_translation([15.55, side * 7.28, -0.10])
        rails.append(rail)
        # Underwing weapon pylon + slim R-77 missile silhouette for tactical context
        pyl = trimesh.creation.box(extents=[1.65, 0.10, 0.30])
        pyl.apply_translation([13.20, side * 4.55, -0.25])
        rails.append(pyl)
    parts["rails"] = trimesh.util.concatenate(rails)

    # Ventral tail fins below engine nacelles
    vf_l = sr.make_airfoil_wing([15.1, 1.25, -0.68], [16.5, 1.55, -1.28], 1.85, 0.72, 0.06, 0.04, vertical=True)
    vf_r = sr.make_airfoil_wing([15.1, -1.25, -0.68], [16.5, -1.55, -1.28], 1.85, 0.72, 0.06, 0.04, vertical=True)
    parts["ventral_fins"] = trimesh.util.concatenate([vf_l, vf_r])

    # MIL-STD-1760 centerline pylon connecting fuselage belly to QEMWS pod lugs
    pylon_pts = [
        [9.05, -0.09, -0.44],
        [10.25, -0.09, -0.44],
        [10.25, 0.09, -0.44],
        [9.05, 0.09, -0.44],
        [9.18, -0.065, -0.82],
        [10.08, -0.065, -0.82],
        [10.08, 0.065, -0.82],
        [9.18, 0.065, -0.82],
    ]
    pylon = trimesh.Trimesh(vertices=np.asarray(pylon_pts, dtype=np.float64))
    parts["pylon"] = pylon.convex_hull

    # Subtle pitot probe at radome apex
    pitot = trimesh.creation.cylinder(radius=0.018, height=0.85, sections=12)
    pitot.apply_transform(sr.make_transform(rot_y_deg=90.0, translate=(-0.42, 0.0, -0.05)))
    parts["pitot"] = pitot

    return parts


class AircraftCADSimulation:
    """High-detail Su-30MKI + real OpenCASCADE B-Rep Diamond-Hull Pod showcase."""

    def __init__(self) -> None:
        self.width = 1920
        self.height = 1080
        self.vp_rect = (18, 96, 1218, 1022)
        self.cutaway_card = (1234, 96, 1902, 540)
        self.spec_card = (1234, 556, 1902, 1022)

    def _render_main_scene(self, off_screen: bool = True) -> Tuple[np.ndarray, dict[str, Tuple[float, float]]]:
        vp_w = self.vp_rect[2] - self.vp_rect[0]
        vp_h = self.vp_rect[3] - self.vp_rect[1]
        pl = sr.create_plotter(window_size=(vp_w, vp_h), bg_bottom="#0d1c30", bg_top="#040914", off_screen=off_screen, bright_studio=True)

        meshes = _build_su30mki_meshes()
        # Authentic IAF blue-gray satin air superiority Flanker finish
        sr.add_pbr_mesh(pl, meshes["fuselage"], color="#8fa3b8", metallic=0.36, roughness=0.44, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["radome"], color="#475569", metallic=0.18, roughness=0.52, feature_angle=38.0)
        sr.add_pbr_mesh(pl, meshes["spine"], color="#7d91a6", metallic=0.34, roughness=0.45, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["wings"], color="#96a9bd", metallic=0.34, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["lerx"], color="#889cb0", metallic=0.35, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["canards"], color="#889cb0", metallic=0.35, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["hstabs"], color="#8296aa", metallic=0.35, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["vstabs"], color="#7b8fa3", metallic=0.35, roughness=0.45, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["nacelles"], color="#64748b", metallic=0.48, roughness=0.40, feature_angle=32.0)
        sr.add_pbr_mesh(pl, meshes["nozzles"], color="#334155", metallic=0.78, roughness=0.32, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["rails"], color="#64748b", metallic=0.52, roughness=0.40, feature_angle=38.0)
        sr.add_pbr_mesh(pl, meshes["ventral_fins"], color="#6f8296", metallic=0.38, roughness=0.44, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["pylon"], color="#475569", metallic=0.58, roughness=0.36, feature_angle=45.0)
        sr.add_pbr_mesh(pl, meshes["pitot"], color="#e2e8f0", metallic=0.88, roughness=0.22, feature_angle=35.0)
        sr.add_pbr_mesh(pl, meshes["canopy"], color="#38bdf8", metallic=0.25, roughness=0.08, opacity=0.46, pbr=False, specular=0.95)

        # Mount ACTUAL OpenCASCADE B-Rep QEMWS_Diamond_Hull_Pod.glb (1:1 scale, mm -> m)
        # Rotate 180 deg about Z so radome tip (+X=1806 mm) faces forward (-X), lugs (+Z) up into pylon
        pod_tf = sr.make_transform(scale=0.001, rot_z_deg=180.0, translate=(10.45, 0.0, -1.04))
        pod_bounds = sr.add_glb_assembly(pl, "QEMWS_Diamond_Hull_Pod.glb", transform=pod_tf, glow_radome=True)

        # Subtle afterburner core glow rings inside twin exhaust nozzles
        for side in (-1.0, 1.0):
            disc = pv.Disc(center=(18.10, side * 1.18, -0.21), inner=0.0, outer=0.34, normal=(1, 0, 0), c_res=32)
            pl.add_mesh(disc, color="#fb923c", opacity=0.62, lighting=False)

        # Subtle forward X-band quantum illumination beam fan radiating from pod radome
        pod_nose = (float(pod_bounds[0][0]), 0.0, -1.04)
        beam_outer = sr.make_translucent_beam_cone(pod_nose, (-0.985, 0.0, -0.17), length=10.5, half_angle_deg=14.0, resolution=56)
        beam_inner = sr.make_translucent_beam_cone(pod_nose, (-0.985, 0.0, -0.17), length=8.5, half_angle_deg=6.0, resolution=48)
        pl.add_mesh(beam_outer, color="#22d3ee", opacity=0.11, smooth_shading=True, lighting=False)
        pl.add_mesh(beam_inner, color="#34d399", opacity=0.15, smooth_shading=True, lighting=False)

        # Subtle tactical reference altitude plane below aircraft
        ref_grid = pv.Plane(center=(9.5, 0.0, -3.2), direction=(0, 0, 1), i_size=34, j_size=26, i_resolution=17, j_resolution=13)
        pl.add_mesh(ref_grid, style="wireframe", color="#1e3a5f", opacity=0.22, line_width=1.0, lighting=False)

        # Low-quarter heroic underside/front-3/4 view fitting ENTIRE airframe + centerline pod
        pl.camera.position = (-3.8, -23.5, -5.2)
        pl.camera.focal_point = (9.8, 0.0, 0.05)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 37.0
        pl.renderer.ResetCameraClippingRange()

        if off_screen:
            img = pl.screenshot(return_img=True)
            anchors = {
                "pod_nose": sr.project_world_to_pixel(pl, pod_nose, (vp_w, vp_h)),
                "pod_body": sr.project_world_to_pixel(pl, (9.65, -0.12, -1.16), (vp_w, vp_h)),
                "canopy": sr.project_world_to_pixel(pl, (5.2, -0.2, 1.24), (vp_w, vp_h)),
                "canard": sr.project_world_to_pixel(pl, (6.5, -2.6, 0.24), (vp_w, vp_h)),
                "nozzle": sr.project_world_to_pixel(pl, (17.95, -1.18, -0.22), (vp_w, vp_h)),
                "tail": sr.project_world_to_pixel(pl, (16.4, -1.85, 3.35), (vp_w, vp_h)),
                "beam": sr.project_world_to_pixel(pl, (2.4, -0.6, -2.2), (vp_w, vp_h)),
            }
            pl.close()
            return img, anchors

        pl.show()
        return np.zeros((vp_h, vp_w, 3), dtype=np.uint8), {}

    def _render_cutaway_inset(self, inner_box: Tuple[int, int, int, int]) -> Tuple[np.ndarray, dict[str, Tuple[float, float]]]:
        iw = inner_box[2] - inner_box[0]
        ih = inner_box[3] - inner_box[1]
        pl = sr.create_plotter(window_size=(iw, ih), bg_bottom="#102036", bg_top="#060c18", off_screen=True, bright_studio=True)

        tf = sr.make_transform(scale=0.001, rot_z_deg=0.0, translate=(0.0, 0.0, 0.0))
        sr.add_glb_assembly(pl, "QEMWS_Diamond_Hull_Pod_Cutaway.glb", transform=tf, glow_radome=True)

        pl.camera.position = (1.02, -2.55, 1.08)
        pl.camera.focal_point = (0.90, 0.0, 0.0)
        pl.camera.up = (0.0, 0.0, 1.0)
        pl.camera.view_angle = 27.5
        pl.renderer.ResetCameraClippingRange()
        img = pl.screenshot(return_img=True)
        anchors = {
            "aft": sr.project_world_to_pixel(pl, (-0.02, 0.0, 0.0), (iw, ih)),
            "tip": sr.project_world_to_pixel(pl, (1.806, 0.0, 0.0), (iw, ih)),
            "radome_top": sr.project_world_to_pixel(pl, (1.45, 0.0, 0.14), (iw, ih)),
            "array": sr.project_world_to_pixel(pl, (1.070, -0.02, 0.05), (iw, ih)),
            "cavity": sr.project_world_to_pixel(pl, (0.810, -0.04, 0.02), (iw, ih)),
            "spool": sr.project_world_to_pixel(pl, (0.480, -0.04, 0.05), (iw, ih)),
            "rfsoc": sr.project_world_to_pixel(pl, (0.205, -0.04, 0.03), (iw, ih)),
        }
        pl.close()
        return img, anchors

    def run(self, save_path: str | None = None, show: bool = True) -> None:
        off_screen = bool(save_path) or not show
        if not off_screen:
            self._render_main_scene(off_screen=False)
            return

        fonts = sr.load_fonts()
        canvas = sr.make_canvas(self.width, self.height)

        main_img, anchors = self._render_main_scene(off_screen=True)
        sr.paste_viewport_image(canvas, main_img, self.vp_rect)

        # Subtle afterburner glow on exhaust projection
        vx0, vy0 = self.vp_rect[0], self.vp_rect[1]
        sr.add_glow_circle(canvas, (anchors["nozzle"][0] + vx0, anchors["nozzle"][1] + vy0), 18, sr.ACCENT_AMBER, alpha=110)

        # Clean leader callouts in main 3D viewport
        sr.draw_callout(canvas, anchors["pod_body"], (520, 775), "QEMWS DIAMOND-HULL POD", "1800 x Ø360 mm  |  Real B-Rep (.glb)", fonts, sr.ACCENT_GOLD, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["pod_nose"], (315, 695), "CVD DIAMOND-NV RADOME", "Tangent-Ogive  |  300 K Non-Cryo", fonts, sr.ACCENT_CYAN_SOFT, "left", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["canopy"], (345, 225), "DUAL-SEAT COCKPIT", "Photonic Bus Fire-Control HUD", fonts, sr.ACCENT_CYAN, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["tail"], (1090, 165), "SU-30MKI AIRFRAME", "21.9 m  |  14.7 m Span  |  Mach 1.8", fonts, sr.TEXT_PRIMARY, "right", (vx0, vy0), self.vp_rect)
        sr.draw_callout(canvas, anchors["beam"], (120, 825), "X-BAND QUANTUM BEAM", "10.0 GHz TMSV  |  ±15° Scan", fonts, sr.ACCENT_EMERALD, "left", (vx0, vy0), self.vp_rect)

        sr.draw_viewport_hud(
            canvas,
            self.vp_rect,
            fonts,
            "SCALE: 1:1 TRUE GEOMETRY (m)  |  STATION: CENTERLINE MIL-STD-1760",
            "LIVE B-REP MOUNT: QEMWS_Diamond_Hull_Pod.glb",
            accent_rgb=sr.ACCENT_CYAN,
        )

        # Right Top Card: Real 225-deg Cutaway B-Rep Close-Up
        cut_box = sr.draw_panel_card(canvas, self.cutaway_card, "INTERNAL B-REP CUTAWAY — 225° SECTION", fonts, sr.ACCENT_GOLD)
        cut_img, ca = self._render_cutaway_inset(cut_box)
        sr.paste_viewport_image(canvas, cut_img, cut_box, soft_border_glow=True)

        draw_c = ImageDraw.Draw(canvas, "RGBA")
        ox, oy = cut_box[0], cut_box[1]
        # Dimension line under pod
        sr.draw_dimension_arrow(
            draw_c,
            (ca["aft"][0] + ox, cut_box[3] - 32),
            (ca["tip"][0] + ox, cut_box[3] - 32),
            "1800 mm  (Ø360 mm)",
            fonts["dim"],
            sr.ACCENT_CYAN_SOFT,
            label_offset=(0, 14),
        )
        # Concise non-overlapping top callout pills inside cutaway
        for key, label, lx, ly, col in [
            ("rfsoc", "RFSoC QTNSD", ox + 75, oy + 42, sr.ACCENT_CYAN),
            ("spool", "Mu-Metal Spool", ox + 205, oy + 20, sr.ACCENT_GOLD),
            ("cavity", "WR-90 + 532nm", ox + 345, oy + 46, sr.ACCENT_EMERALD),
            ("array", "16x16 Array", ox + 478, oy + 22, sr.ACCENT_CYAN_SOFT),
            ("radome_top", "Diamond Ogive", ox + 568, oy + 62, sr.ACCENT_CYAN_SOFT),
        ]:
            ax, ay = ca[key][0] + ox, ca[key][1] + oy
            draw_c.line([(ax, ay), (lx, ly + 8)], fill=(*col, 190), width=1)
            draw_c.ellipse([(ax - 3, ay - 3), (ax + 3, ay + 3)], fill=(*col, 255))
            tw = draw_c.textlength(label, font=fonts["small_bold"])
            bx0 = max(cut_box[0] + 2, min(int(lx - tw / 2 - 5), cut_box[2] - int(tw) - 12))
            draw_c.rounded_rectangle([(bx0, ly - 8), (bx0 + int(tw) + 10, ly + 11)], radius=3, fill=(6, 12, 24, 228), outline=(*col, 175), width=1)
            draw_c.text((bx0 + 5, ly - 5), label, font=fonts["small_bold"], fill=(*col, 255))

        # Right Bottom Card: Engineering Spec Sheet
        spec_box = sr.draw_panel_card(canvas, self.spec_card, "PLATFORM & PAYLOAD SPECIFICATIONS", fonts, sr.ACCENT_CYAN)
        sr.draw_spec_sections(
            canvas,
            spec_box,
            [
                ("HOST AIRFRAME — SU-30MKI (IAF)", [
                    ("Length / Wingspan", "21.9 m  /  14.7 m", sr.TEXT_PRIMARY),
                    ("Hardpoint Interface", "Centerline MIL-STD-1760", sr.TEXT_PRIMARY),
                    ("Flight Envelope", "0 – 60,000 ft  |  Mach 1.8", sr.TEXT_PRIMARY),
                    ("Fire-Control Link", "Photonic Bus (4.50 ms)", sr.ACCENT_CYAN_SOFT),
                ]),
                ("QEMWS-POD-1800 (REAL B-REP)", [
                    ("Envelope (79/79 Solids)", "1830 x 375 x 418 mm", sr.ACCENT_GOLD),
                    ("Total Mass / Power", "72.00 kg  /  700.0 W nom.", sr.ACCENT_GOLD),
                    ("Operating Temperature", "300 K (Zero Cryogenics)", sr.ACCENT_EMERALD),
                    ("Radome / Aperture", "CVD Diamond-NV Tangent Ogive", sr.ACCENT_CYAN_SOFT),
                ]),
                ("QUANTUM & RF PERFORMANCE", [
                    ("Carrier / Array", "10.0 GHz  |  256-Cell (16x16)", sr.TEXT_PRIMARY),
                    ("Optical Pump & Cavity", "532 nm Diode -> WR-90 NV", sr.ACCENT_EMERALD),
                    ("End-to-End Lock Budget", "6.54 ± 0.4 ms  (QTNSD)", sr.ACCENT_EMERALD),
                    ("Rev-B LNA / FDTD X-Pol", "NF 1.14 dB  |  19.18 dB", sr.TEXT_PRIMARY),
                ]),
                ("STRUCTURAL & QUALIFICATION", [
                    ("CalculiX Modal f1 / Lug", "457.94 Hz  |  40g SF 7.51x", sr.ACCENT_EMERALD),
                    ("Collision Audit", "0 Open Shells / 0 Collisions", sr.ACCENT_EMERALD),
                ]),
            ],
            fonts,
        )

        sr.draw_frame_chrome(
            canvas,
            fonts,
            title="QEMWS Tactical Integration — Su-30MKI Airborne Fighter",
            subtitle="Centerline MIL-STD-1760 Diamond-Hull Pod  |  1800 x Ø360 mm  |  300 K Non-Cryogenic X-Band",
            domain_badge="AIRBORNE // DOMAIN-01",
            status_badge="B-REP INTEGRATED",
            footer_left="Assets: QEMWS_Diamond_Hull_Pod.glb & Cutaway.glb (OpenCASCADE / build123d)  |  Renderer: PyVista VTK PBR",
            accent_rgb=sr.ACCENT_CYAN,
        )
        sr.finish_output(canvas, save_path, show=show)


def main() -> None:
    parser = argparse.ArgumentParser(description="QEMWS Aircraft CAD Simulation")
    parser.add_argument("--save", default=None, help="Save render PNG and exit headless")
    args, _ = parser.parse_known_args()
    headless = bool(args.save or os.environ.get("QEMWS_HEADLESS"))
    save_path = args.save or (str(SCRIPT_DIR.parent / "cad_output" / "renders" / "sim_aircraft_pod.png") if headless else None)

    print("\n" + "=" * 70)
    print("  QEMWS AIRCRAFT CAD SIMULATION | Platform: Su-30MKI (B-Rep PBR)")
    print("=" * 70)
    AircraftCADSimulation().run(save_path=save_path, show=not headless)


if __name__ == "__main__":
    main()
