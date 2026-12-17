"""
QEMWS Premium 3D Visualization
==============================
High-quality military vehicle with realistic details and professional graphics.
"""

import pygame
from pygame.locals import *
import math
import random

# Initialize
pygame.init()

# Screen setup
info = pygame.display.Info()
WIDTH, HEIGHT = min(1920, info.current_w - 100), min(1080, info.current_h - 100)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("QEMWS - Premium Military Vehicle View")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)

# Military vehicle colors - Realistic
CAMO_DARK = (45, 52, 45)
CAMO_MID = (62, 72, 58)
CAMO_LIGHT = (78, 88, 72)
CAMO_HIGHLIGHT = (95, 105, 88)
CAMO_SHADOW = (32, 38, 32)

# Metal colors
STEEL_DARK = (55, 58, 65)
STEEL_MID = (80, 85, 95)
STEEL_LIGHT = (110, 115, 125)
STEEL_SHINE = (145, 150, 160)

# Tire/rubber
RUBBER_DARK = (22, 22, 25)
RUBBER_MID = (35, 35, 40)
RUBBER_LIGHT = (50, 50, 55)

# Glass
GLASS_DARK = (40, 60, 75)
GLASS_MID = (60, 90, 110)
GLASS_LIGHT = (90, 130, 160)
GLASS_SHINE = (150, 190, 220)

# Effects
QUANTUM_CYAN = (0, 255, 255)
QUANTUM_GLOW = (80, 220, 255)
LENS_PURPLE = (180, 100, 255)
LED_GREEN = (0, 255, 80)
LED_YELLOW = (255, 230, 0)
LED_RED = (255, 60, 60)
WARNING_ORANGE = (255, 160, 50)
TARGET_RED = (255, 100, 100)


class RealisticCamera:
    """Smooth 3D camera with realistic perspective"""
    def __init__(self):
        self.distance = 28
        self.angle_h = 30  # Horizontal rotation
        self.angle_v = 25  # Vertical tilt - higher for better view
        self.target_h = 30
        self.target_v = 25
        self.center_x = WIDTH // 2
        self.center_y = HEIGHT // 2 + 50
        self.scale = 32
        self.auto_rotate = True
        
    def project(self, x, y, z):
        """Project 3D to 2D with perspective"""
        rad_h = math.radians(self.angle_h)
        rad_v = math.radians(self.angle_v)
        
        # Rotate horizontal
        x1 = x * math.cos(rad_h) - z * math.sin(rad_h)
        z1 = x * math.sin(rad_h) + z * math.cos(rad_h)
        
        # Rotate vertical
        y2 = y * math.cos(rad_v) - z1 * math.sin(rad_v)
        z2 = y * math.sin(rad_v) + z1 * math.cos(rad_v)
        
        # Perspective division
        persp = self.distance / (self.distance + z2 * 0.4)
        
        sx = self.center_x + x1 * self.scale * persp
        sy = self.center_y - y2 * self.scale * persp
        
        return int(sx), int(sy), z2, persp
    
    def update(self, dt):
        if self.auto_rotate:
            self.target_h += dt * 15
        # Smooth interpolation
        self.angle_h += (self.target_h - self.angle_h) * 0.08
        self.angle_v += (self.target_v - self.angle_v) * 0.08


class Particle:
    def __init__(self, x, y, color, vel, life, size=3):
        self.x, self.y = x, y
        self.color = color
        self.vx, self.vy = vel
        self.life = self.max_life = life
        self.size = size
    
    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt
        return self.life > 0
    
    def draw(self, surf):
        a = self.life / self.max_life
        sz = max(1, int(self.size * a))
        c = tuple(int(v * a) for v in self.color)
        pygame.draw.circle(surf, c, (int(self.x), int(self.y)), sz)


class MilitaryVehicle:
    """Realistic 8x8 military TEL vehicle"""
    
    def __init__(self):
        self.camera = RealisticCamera()
        self.time = 0
        self.particles = []
        self.target = None
        self.detecting = False
        self.detect_progress = 0
        self.target_timer = 2.0
        
        # Fonts
        self.font_big = pygame.font.Font(None, 52)
        self.font_med = pygame.font.Font(None, 36)
        self.font_sm = pygame.font.Font(None, 26)
        self.font_xs = pygame.font.Font(None, 20)
    
    def draw_background(self, surf):
        """Gradient sky with atmosphere"""
        for y in range(HEIGHT):
            r = y / HEIGHT
            # Dark blue gradient
            c = (int(12 + 18 * r), int(22 + 28 * r), int(45 + 35 * r))
            pygame.draw.line(surf, c, (0, y), (WIDTH, y))
        
        # Stars
        random.seed(123)
        for _ in range(80):
            sx, sy = random.randint(0, WIDTH), random.randint(0, HEIGHT // 2)
            br = random.randint(120, 255)
            pygame.draw.circle(surf, (br, br, br), (sx, sy), random.choice([1, 1, 2]))
        
        # Horizon glow
        for i in range(40):
            alpha = int(30 * (1 - i / 40))
            y = HEIGHT // 2 + 200 + i * 3
            pygame.draw.line(surf, (20 + alpha, 30 + alpha, 50 + alpha), (0, y), (WIDTH, y))
    
    def draw_ground(self, surf):
        """Tactical ground grid"""
        grid_c = (25, 35, 50)
        
        # Concentric rings
        for r in range(4, 30, 4):
            pts = []
            for a in range(0, 361, 8):
                rad = math.radians(a)
                px, py, _, _ = self.camera.project(r * math.cos(rad), 0, r * math.sin(rad))
                pts.append((px, py))
            if len(pts) > 2:
                pygame.draw.lines(surf, grid_c, True, pts, 1)
        
        # Radial lines
        for a in range(0, 360, 30):
            rad = math.radians(a)
            x1, y1, _, _ = self.camera.project(0, 0, 0)
            x2, y2, _, _ = self.camera.project(30 * math.cos(rad), 0, 30 * math.sin(rad))
            pygame.draw.line(surf, grid_c, (x1, y1), (x2, y2), 1)
    
    def draw_shaded_box(self, surf, cx, cy, cz, w, h, d, base_color, dark_factor=0.6):
        """Draw 3D box with proper shading"""
        r, g, b = base_color
        
        # Calculate colors
        top_c = (min(255, int(r * 1.15)), min(255, int(g * 1.15)), min(255, int(b * 1.15)))
        front_c = base_color
        side_c = (int(r * dark_factor), int(g * dark_factor), int(b * dark_factor))
        bottom_c = (int(r * 0.5), int(g * 0.5), int(b * 0.5))
        
        # 8 vertices
        verts = [
            self.camera.project(cx - w/2, cy, cz - d/2),        # 0: front-left-bottom
            self.camera.project(cx + w/2, cy, cz - d/2),        # 1: front-right-bottom
            self.camera.project(cx + w/2, cy + h, cz - d/2),    # 2: front-right-top
            self.camera.project(cx - w/2, cy + h, cz - d/2),    # 3: front-left-top
            self.camera.project(cx - w/2, cy, cz + d/2),        # 4: back-left-bottom
            self.camera.project(cx + w/2, cy, cz + d/2),        # 5: back-right-bottom
            self.camera.project(cx + w/2, cy + h, cz + d/2),    # 6: back-right-top
            self.camera.project(cx - w/2, cy + h, cz + d/2),    # 7: back-left-top
        ]
        
        # Define faces with their colors and sort by depth
        faces = [
            ([4, 5, 6, 7], side_c),   # back
            ([0, 4, 7, 3], side_c),   # left
            ([1, 5, 6, 2], side_c),   # right
            ([0, 1, 5, 4], bottom_c), # bottom
            ([3, 2, 6, 7], top_c),    # top
            ([0, 1, 2, 3], front_c),  # front
        ]
        
        # Sort by average z
        sorted_faces = sorted(faces, key=lambda f: sum(verts[i][2] for i in f[0]) / 4, reverse=True)
        
        for indices, color in sorted_faces:
            pts = [(verts[i][0], verts[i][1]) for i in indices]
            pygame.draw.polygon(surf, color, pts)
            pygame.draw.polygon(surf, (int(color[0] * 0.6), int(color[1] * 0.6), int(color[2] * 0.6)), pts, 1)
    
    def draw_cylinder(self, surf, cx, cy, cz, radius, height, color, segs=20):
        """Draw shaded cylinder"""
        r, g, b = color
        
        # Generate rings
        bottom, top = [], []
        for i in range(segs):
            a = 2 * math.pi * i / segs
            dx, dz = radius * math.cos(a), radius * math.sin(a)
            bottom.append(self.camera.project(cx + dx, cy, cz + dz))
            top.append(self.camera.project(cx + dx, cy + height, cz + dz))
        
        # Draw side faces
        for i in range(segs):
            ni = (i + 1) % segs
            a = 2 * math.pi * i / segs
            shade = 0.55 + 0.45 * math.cos(a - math.radians(self.camera.angle_h))
            fc = (int(r * shade), int(g * shade), int(b * shade))
            
            quad = [
                (bottom[i][0], bottom[i][1]),
                (bottom[ni][0], bottom[ni][1]),
                (top[ni][0], top[ni][1]),
                (top[i][0], top[i][1]),
            ]
            pygame.draw.polygon(surf, fc, quad)
        
        # Top cap
        top_pts = [(p[0], p[1]) for p in top]
        top_c = (min(255, int(r * 1.2)), min(255, int(g * 1.2)), min(255, int(b * 1.2)))
        pygame.draw.polygon(surf, top_c, top_pts)
    
    def draw_wheel_detailed(self, surf, wx, wy, wz):
        """Draw realistic military wheel with tire treads"""
        # Outer tire
        tire_r = 0.75
        tire_w = 0.55
        
        # Draw tire as cylinder
        self.draw_cylinder(surf, wx, wy - tire_w/2, wz, tire_r, tire_w, RUBBER_DARK, segs=24)
        
        # Get screen position for details
        screen_x, screen_y, _, factor = self.camera.project(wx, wy, wz)
        
        # Wheel hub (multiple layers for depth)
        hub_r = int(22 * factor)
        pygame.draw.circle(surf, STEEL_DARK, (screen_x, screen_y), hub_r + 4)
        pygame.draw.circle(surf, STEEL_MID, (screen_x, screen_y), hub_r)
        pygame.draw.circle(surf, STEEL_LIGHT, (screen_x, screen_y), int(hub_r * 0.7))
        pygame.draw.circle(surf, STEEL_DARK, (screen_x, screen_y), int(hub_r * 0.4))
        pygame.draw.circle(surf, STEEL_SHINE, (screen_x, screen_y), int(hub_r * 0.2))
        
        # Lug nuts
        for i in range(6):
            angle = math.pi * 2 * i / 6 + self.time * 0.5
            lx = screen_x + int(hub_r * 0.55 * math.cos(angle))
            ly = screen_y + int(hub_r * 0.55 * math.sin(angle))
            pygame.draw.circle(surf, STEEL_DARK, (lx, ly), 3)
        
        # Tire treads (radial lines on the tire)
        for i in range(16):
            angle = math.pi * 2 * i / 16
            inner_r = int(tire_r * self.camera.scale * factor * 0.7)
            outer_r = int(tire_r * self.camera.scale * factor * 0.95)
            ix = screen_x + int(inner_r * math.cos(angle))
            iy = screen_y + int(inner_r * math.sin(angle))
            ox = screen_x + int(outer_r * math.cos(angle))
            oy = screen_y + int(outer_r * math.sin(angle))
            pygame.draw.line(surf, RUBBER_LIGHT, (ix, iy), (ox, oy), 2)
    
    def draw_chassis(self, surf):
        """Draw the main vehicle chassis - detailed military truck"""
        
        # === LOWER FRAME ===
        # Main frame rails
        self.draw_shaded_box(surf, 0, 0.2, 0, 15.0, 0.4, 3.4, CAMO_SHADOW)
        
        # Cross members
        for x in [-6, -3, 0, 3, 5.5]:
            self.draw_shaded_box(surf, x, 0.3, 0, 0.3, 0.2, 3.2, STEEL_DARK)
        
        # === MAIN HULL ===
        # Lower hull - armored
        self.draw_shaded_box(surf, 0, 0.5, 0, 14.5, 1.5, 3.2, CAMO_MID)
        
        # Upper hull
        self.draw_shaded_box(surf, 0, 1.9, 0, 14.0, 0.8, 3.0, CAMO_LIGHT)
        
        # Side armor plates (angled)
        self.draw_shaded_box(surf, 0, 1.4, 1.7, 13.0, 0.6, 0.25, CAMO_HIGHLIGHT)
        self.draw_shaded_box(surf, 0, 1.4, -1.7, 13.0, 0.6, 0.25, CAMO_HIGHLIGHT)
        
        # Lower side skirts
        self.draw_shaded_box(surf, 0, 0.6, 1.8, 12.0, 0.5, 0.15, CAMO_DARK)
        self.draw_shaded_box(surf, 0, 0.6, -1.8, 12.0, 0.5, 0.15, CAMO_DARK)
        
        # === WHEEL WELLS & FENDERS ===
        wheel_x_positions = [-5.5, -2.5, 1.5, 4.5]
        
        for wx in wheel_x_positions:
            # Fender tops
            self.draw_shaded_box(surf, wx, 1.5, 1.85, 1.8, 0.15, 0.6, CAMO_MID)
            self.draw_shaded_box(surf, wx, 1.5, -1.85, 1.8, 0.15, 0.6, CAMO_MID)
            
            # Fender sides
            self.draw_shaded_box(surf, wx, 1.1, 2.0, 1.7, 0.55, 0.12, CAMO_DARK)
            self.draw_shaded_box(surf, wx, 1.1, -2.0, 1.7, 0.55, 0.12, CAMO_DARK)
        
        # === WHEELS (8 wheels - 4 per side) ===
        wheel_positions = [
            (-5.5, 0.75, 2.0), (-5.5, 0.75, -2.0),
            (-2.5, 0.75, 2.0), (-2.5, 0.75, -2.0),
            (1.5, 0.75, 2.0),  (1.5, 0.75, -2.0),
            (4.5, 0.75, 2.0),  (4.5, 0.75, -2.0),
        ]
        
        for wx, wy, wz in wheel_positions:
            self.draw_wheel_detailed(surf, wx, wy, wz)
        
        # === CAB ===
        # Main cab body
        self.draw_shaded_box(surf, -5.5, 2.5, 0, 3.2, 1.8, 2.8, CAMO_MID)
        
        # Cab roof
        self.draw_shaded_box(surf, -5.5, 4.2, 0, 3.0, 0.15, 2.6, CAMO_LIGHT)
        
        # Windshield frame
        self.draw_shaded_box(surf, -6.95, 2.8, 0, 0.15, 1.2, 2.4, STEEL_DARK)
        
        # Windshield glass (angled appearance)
        self.draw_shaded_box(surf, -6.9, 2.9, 0, 0.08, 1.0, 2.2, GLASS_MID)
        # Windshield reflection
        ws_x, ws_y, _, _ = self.camera.project(-6.9, 3.4, 0)
        pygame.draw.line(surf, GLASS_SHINE, (ws_x - 25, ws_y - 15), (ws_x + 15, ws_y + 20), 2)
        
        # Side windows
        self.draw_shaded_box(surf, -5.5, 3.2, 1.45, 1.8, 0.7, 0.08, GLASS_MID)
        self.draw_shaded_box(surf, -5.5, 3.2, -1.45, 1.8, 0.7, 0.08, GLASS_MID)
        
        # Door lines
        door_x, door_y, _, _ = self.camera.project(-5.5, 2.8, 1.42)
        pygame.draw.line(surf, CAMO_SHADOW, (door_x - 20, door_y - 25), (door_x - 20, door_y + 30), 2)
        pygame.draw.line(surf, CAMO_SHADOW, (door_x + 15, door_y - 25), (door_x + 15, door_y + 30), 2)
        
        # Door handles
        pygame.draw.rect(surf, STEEL_MID, (door_x - 5, door_y + 5, 18, 5))
        
        # Side mirrors
        self.draw_shaded_box(surf, -6.0, 3.5, 1.7, 0.25, 0.25, 0.4, STEEL_DARK)
        self.draw_shaded_box(surf, -6.0, 3.5, -1.7, 0.25, 0.25, 0.4, STEEL_DARK)
        
        # Headlights
        for z_pos in [0.9, -0.9]:
            hl_x, hl_y, _, _ = self.camera.project(-7.0, 2.2, z_pos)
            pygame.draw.circle(surf, STEEL_DARK, (hl_x, hl_y), 12)
            pygame.draw.circle(surf, (255, 255, 200), (hl_x, hl_y), 8)
            pygame.draw.circle(surf, (255, 255, 240), (hl_x, hl_y), 4)
        
        # Front bumper
        self.draw_shaded_box(surf, -7.2, 1.0, 0, 0.3, 0.6, 2.8, STEEL_DARK)
        
        # Grille
        self.draw_shaded_box(surf, -7.1, 1.6, 0, 0.15, 0.8, 2.0, STEEL_MID)
        # Grille slats
        for i in range(5):
            grille_x, grille_y, _, _ = self.camera.project(-7.1, 1.3 + i * 0.2, 0)
            pygame.draw.line(surf, STEEL_DARK, (grille_x - 25, grille_y), (grille_x + 25, grille_y), 2)
        
        # === REAR EQUIPMENT BAY ===
        self.draw_shaded_box(surf, 4.5, 2.5, 0, 4.0, 1.2, 2.6, CAMO_MID)
        
        # Rear access panels
        self.draw_shaded_box(surf, 6.3, 2.6, 0, 0.1, 0.8, 2.0, STEEL_DARK)
        
        # Tool boxes on sides
        self.draw_shaded_box(surf, 3.0, 2.6, 1.6, 1.2, 0.5, 0.4, STEEL_MID)
        self.draw_shaded_box(surf, 3.0, 2.6, -1.6, 1.2, 0.5, 0.4, STEEL_MID)
        
        # Fuel tanks
        self.draw_cylinder(surf, 0.5, 1.3, 1.7, 0.35, 2.0, STEEL_DARK, segs=12)
        self.draw_cylinder(surf, 0.5, 1.3, -1.7, 0.35, 2.0, STEEL_DARK, segs=12)
        
        # Exhaust stacks
        self.draw_cylinder(surf, -4.0, 2.5, 1.6, 0.12, 2.5, STEEL_MID, segs=10)
        
        # Rear lights
        for z_pos in [1.1, -1.1]:
            rl_x, rl_y, _, _ = self.camera.project(6.5, 1.8, z_pos)
            pygame.draw.rect(surf, LED_RED, (rl_x - 8, rl_y - 12, 16, 24))
    
    def draw_quantum_emitter(self, surf):
        """Draw the Quantum Photon Emitter Array"""
        ex = 1.5
        
        # Base platform
        self.draw_shaded_box(surf, ex, 2.6, 0, 2.2, 0.4, 2.2, STEEL_MID)
        
        # Rotation mechanism
        self.draw_cylinder(surf, ex, 2.9, 0, 0.5, 0.3, STEEL_DARK, segs=16)
        
        # Main tower
        self.draw_cylinder(surf, ex, 3.1, 0, 0.55, 3.8, STEEL_MID, segs=20)
        
        # Tower bands
        for h in [4.0, 5.0, 6.0]:
            self.draw_cylinder(surf, ex, h, 0, 0.65, 0.15, STEEL_LIGHT, segs=16)
        
        # Emitter housing
        self.draw_cylinder(surf, ex, 6.7, 0, 0.9, 0.6, STEEL_DARK, segs=20)
        
        # Quantum core position
        core_x, core_y, _, _ = self.camera.project(ex, 8.2, 0)
        
        # Energy pulse effect
        pulse = math.sin(self.time * 5) * 0.5 + 0.5
        
        # Glow rings
        for i in range(5):
            r = 35 + i * 18 + int(pulse * 12)
            alpha = int(180 * (1 - i / 5) * pulse)
            glow_c = (0, min(255, 180 + int(75 * pulse)), 255)
            pygame.draw.circle(surf, glow_c, (core_x, core_y), r, 3)
        
        # Energy discs
        for h, rad in [(7.0, 1.2), (7.5, 0.9), (7.9, 0.6)]:
            rx, ry, _, f = self.camera.project(ex, h, 0)
            rr = int(rad * self.camera.scale * f)
            rh = int(rr * 0.28)
            glow_v = int(160 + 95 * pulse)
            pygame.draw.ellipse(surf, (0, glow_v, 255), (rx - rr, ry - rh, rr * 2, rh * 2), 4)
        
        # Central quantum core
        pygame.draw.circle(surf, QUANTUM_CYAN, (core_x, core_y), 28)
        pygame.draw.circle(surf, WHITE, (core_x, core_y), 18)
        pygame.draw.circle(surf, (200, 255, 255), (core_x, core_y), 10)
        
        # Photon beams
        if pulse > 0.4:
            for a in range(0, 360, 18):
                rad = math.radians(a + self.time * 60)
                length = 2.5 + pulse * 1.8
                end_x = ex + length * math.cos(rad)
                end_y = 8.2 + length * 0.25 * math.sin(rad * 0.7)
                end_z = length * math.sin(rad)
                
                bx, by, _, _ = self.camera.project(end_x, end_y, end_z)
                beam_c = (int(80 + 175 * pulse), int(210 + 45 * pulse), 255)
                pygame.draw.line(surf, beam_c, (core_x, core_y), (bx, by), 2)
                pygame.draw.circle(surf, QUANTUM_CYAN, (bx, by), 3)
        
        # Particle spawn
        if random.random() < 0.35:
            px = core_x + random.randint(-25, 25)
            py = core_y + random.randint(-25, 25)
            self.particles.append(Particle(px, py, QUANTUM_GLOW, 
                                          (random.uniform(-40, 40), random.uniform(-60, -15)),
                                          random.uniform(0.6, 1.4), 4))
    
    def draw_lens_array(self, surf):
        """Draw Metamaterial Lens System"""
        lx = -3.0
        
        # Support mast
        self.draw_cylinder(surf, lx, 2.6, 0, 0.45, 2.8, STEEL_MID, segs=14)
        
        # Rotation base
        self.draw_cylinder(surf, lx, 5.2, 0, 0.8, 0.25, STEEL_DARK, segs=16)
        
        # Main dish frame
        self.draw_cylinder(surf, lx, 5.4, 0, 2.4, 0.2, STEEL_MID, segs=24)
        
        # Dish mesh (concentric rings)
        lens_cx, lens_cy, _, _ = self.camera.project(lx, 6.0, 0)
        
        for i in range(1, 7):
            r = 12 + i * 12
            pygame.draw.circle(surf, STEEL_LIGHT, (lens_cx, lens_cy), r, 1)
        
        # Radial struts
        for a in range(0, 360, 45):
            rad = math.radians(a)
            ex = lens_cx + int(70 * math.cos(rad))
            ey = lens_cy + int(35 * math.sin(rad))  # Elliptical
            pygame.draw.line(surf, STEEL_MID, (lens_cx, lens_cy), (ex, ey), 2)
        
        # Sub-reflector
        pygame.draw.circle(surf, STEEL_LIGHT, (lens_cx, lens_cy - 20), 18, 2)
        
        # Central detector - purple glow
        pulse = math.sin(self.time * 4 + 1) * 0.5 + 0.5
        
        for i in range(4):
            r = 8 + i * 10
            glow = int(140 + 115 * pulse)
            pygame.draw.circle(surf, (glow, 60, 255), (lens_cx, lens_cy), r, 2)
        
        # Detector core
        pygame.draw.circle(surf, LED_GREEN, (lens_cx, lens_cy), 10)
        pygame.draw.circle(surf, (150, 255, 180), (lens_cx, lens_cy), 5)
        
        # Detection beam to target
        if self.detecting and self.target:
            tx, ty, _, _ = self.camera.project(self.target['x'], self.target['y'], self.target['z'])
            for off in range(-10, 11, 10):
                pygame.draw.line(surf, (int(80 + 100 * pulse), 180, 255), 
                               (lens_cx, lens_cy), (tx + off, ty), 1)
    
    def draw_processor_unit(self, surf):
        """Draw Shape Processor with screen"""
        px = 5.2
        
        # Main enclosure
        self.draw_shaded_box(surf, px, 2.6, 0, 2.2, 1.4, 1.8, STEEL_MID)
        
        # Top vent
        self.draw_shaded_box(surf, px, 3.9, 0, 2.0, 0.2, 1.6, STEEL_DARK)
        
        # Cooling fans
        for i in range(3):
            fx, fy, _, _ = self.camera.project(px - 0.6 + i * 0.6, 4.15, 0)
            pygame.draw.circle(surf, STEEL_DARK, (fx, fy), 9)
            for b in range(3):
                ba = self.time * 12 + b * 2.094
                bx = fx + int(6 * math.cos(ba))
                by = fy + int(6 * math.sin(ba))
                pygame.draw.line(surf, STEEL_LIGHT, (fx, fy), (bx, by), 2)
        
        # Display screen
        scr_x, scr_y, _, _ = self.camera.project(px, 3.3, 0.95)
        
        # Screen housing
        pygame.draw.rect(surf, STEEL_DARK, (scr_x - 42, scr_y - 38, 84, 66), border_radius=4)
        pygame.draw.rect(surf, (0, 35, 55), (scr_x - 37, scr_y - 33, 74, 56), border_radius=2)
        pygame.draw.rect(surf, QUANTUM_CYAN, (scr_x - 37, scr_y - 33, 74, 56), 2, border_radius=2)
        
        # Screen content
        if self.target and self.detect_progress > 0.25:
            prog = min(1.0, (self.detect_progress - 0.25) / 0.75)
            
            # Draw shape based on target type
            if self.target['type'] == 'Fighter':
                pts = [(scr_x - 18, scr_y + 10), (scr_x, scr_y - 22),
                       (scr_x + 18, scr_y + 10), (scr_x, scr_y + 18)]
            elif self.target['type'] == 'Bomber':
                pts = [(scr_x - 28, scr_y), (scr_x - 10, scr_y - 12),
                       (scr_x + 10, scr_y - 12), (scr_x + 28, scr_y),
                       (scr_x, scr_y + 12)]
            elif self.target['type'] == 'UAV':
                pts = [(scr_x - 22, scr_y), (scr_x, scr_y - 15),
                       (scr_x + 22, scr_y), (scr_x, scr_y + 10)]
            else:  # Stealth
                pts = [(scr_x - 20, scr_y + 6), (scr_x - 10, scr_y - 10),
                       (scr_x + 10, scr_y - 10), (scr_x + 20, scr_y + 6),
                       (scr_x, scr_y + 12)]
            
            visible = pts[:max(3, int(len(pts) * prog))]
            if len(visible) >= 3:
                sc = (0, int(255 * prog), int(255 * prog))
                pygame.draw.polygon(surf, sc, visible)
                pygame.draw.polygon(surf, QUANTUM_CYAN, visible, 2)
            
            # Type label
            lbl = self.font_xs.render(self.target['type'].upper(), True, QUANTUM_CYAN)
            surf.blit(lbl, (scr_x - lbl.get_width()//2, scr_y - 30))
        else:
            # Scanning line
            scan_y = scr_y - 28 + int((self.time * 35) % 50)
            pygame.draw.line(surf, QUANTUM_CYAN, (scr_x - 32, scan_y), (scr_x + 32, scan_y), 1)
    
    def draw_command_center(self, surf):
        """Draw DefenseNet AI Command Center"""
        cx = -5.5
        
        # Main equipment box (on cab roof)
        self.draw_shaded_box(surf, cx, 4.3, 0, 2.4, 0.8, 1.8, CAMO_DARK)
        
        # Antenna mast
        self.draw_cylinder(surf, cx + 0.8, 4.4, 0.7, 0.06, 2.0, STEEL_MID, segs=8)
        
        # Antenna dish
        dish_x, dish_y, _, _ = self.camera.project(cx + 0.8, 6.5, 0.7)
        pygame.draw.ellipse(surf, STEEL_LIGHT, (dish_x - 15, dish_y - 8, 30, 16), 2)
        pygame.draw.circle(surf, LED_GREEN, (dish_x, dish_y), 4)
        
        # Whip antenna
        self.draw_cylinder(surf, cx + 0.2, 4.4, 0.7, 0.03, 1.6, STEEL_DARK, segs=6)
        
        # Status light panel
        panel_x, panel_y, _, _ = self.camera.project(cx - 1.0, 3.8, 1.45)
        pygame.draw.rect(surf, STEEL_DARK, (panel_x - 55, panel_y - 12, 110, 28), border_radius=3)
        
        # Status LEDs
        colors = [LED_GREEN, LED_GREEN, LED_GREEN, LED_YELLOW, WARNING_ORANGE, LED_RED]
        for i, c in enumerate(colors):
            lx = panel_x - 45 + i * 17
            
            # Blink warning lights
            if c in [WARNING_ORANGE, LED_RED]:
                if int(self.time * 4) % 2 == 0:
                    c = tuple(v // 3 for v in c)
            
            pygame.draw.circle(surf, c, (lx, panel_y), 6)
            # Glow effect
            gsurf = pygame.Surface((20, 20), pygame.SRCALPHA)
            pygame.draw.circle(gsurf, (*c, 80), (10, 10), 9)
            surf.blit(gsurf, (lx - 10, panel_y - 10))
        
        # Labels
        lbl_x, lbl_y, _, _ = self.camera.project(cx, 4.8, 1.4)
        txt = self.font_xs.render("DEFENSENET AI", True, LED_GREEN)
        surf.blit(txt, (lbl_x - txt.get_width()//2, lbl_y))
        
        status = "TRACKING" if self.detecting else "SCANNING"
        stxt = self.font_xs.render(status, True, LED_GREEN if self.detecting else LED_YELLOW)
        surf.blit(stxt, (lbl_x - stxt.get_width()//2, lbl_y + 16))
    
    def draw_target_aircraft(self, surf):
        """Draw target in sky"""
        if not self.target:
            return
        
        t = self.target
        tx, ty, _, f = self.camera.project(t['x'], t['y'], t['z'])
        sz = max(10, int(30 * f))
        
        # Aircraft shape
        if t['type'] == 'Fighter':
            pts = [(tx - sz, ty + sz//2), (tx, ty - sz), (tx + sz, ty + sz//2), (tx, ty + sz//4)]
        elif t['type'] == 'Bomber':
            pts = [(tx - int(sz*1.5), ty), (tx - sz//2, ty - sz//2),
                   (tx + sz//2, ty - sz//2), (tx + int(sz*1.5), ty), (tx, ty + sz//2)]
        elif t['type'] == 'UAV':
            pts = [(tx - sz, ty), (tx, ty - sz//2), (tx + sz, ty), (tx, ty + sz//3)]
        else:
            pts = [(tx - sz, ty + sz//3), (tx - sz//2, ty - sz//2),
                   (tx + sz//2, ty - sz//2), (tx + sz, ty + sz//3), (tx, ty + sz//2)]
        
        # Draw
        color = TARGET_RED if t['detected'] else (140, 140, 150)
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, (255, 200, 200) if t['detected'] else (180, 180, 190), pts, 2)
        
        # Targeting box when detected
        if t['detected']:
            box_sz = sz + 15
            pygame.draw.rect(surf, TARGET_RED, (tx - box_sz, ty - box_sz, box_sz * 2, box_sz * 2), 2)
            
            # Corner markers
            cl = 10
            corners = [
                (tx - box_sz, ty - box_sz), (tx + box_sz, ty - box_sz),
                (tx - box_sz, ty + box_sz), (tx + box_sz, ty + box_sz)
            ]
            for cx, cy in corners:
                dx = 1 if cx > tx else -1
                dy = 1 if cy > ty else -1
                pygame.draw.line(surf, QUANTUM_CYAN, (cx, cy), (cx - dx * cl, cy), 3)
                pygame.draw.line(surf, QUANTUM_CYAN, (cx, cy), (cx, cy - dy * cl), 3)
            
            # Label
            lbl = self.font_xs.render(f"TARGET: {t['type'].upper()}", True, TARGET_RED)
            surf.blit(lbl, (tx - lbl.get_width()//2, ty - box_sz - 20))
    
    def draw_detection_beam(self, surf):
        """Detection beam from emitter to target"""
        if not self.target or not self.detecting:
            return
        
        # Source
        sx, sy, _, _ = self.camera.project(1.5, 8.2, 0)
        # Target
        tx, ty, _, _ = self.camera.project(self.target['x'], self.target['y'], self.target['z'])
        
        pulse = math.sin(self.time * 10) * 0.5 + 0.5
        bc = (int(80 + 175 * pulse), int(200 + 55 * pulse), 255)
        pygame.draw.line(surf, bc, (sx, sy), (tx, ty), 2)
        
        # Moving particles along beam
        for i in range(6):
            t = (self.time * 2.5 + i * 0.15) % 1
            bx = sx + (tx - sx) * t
            by = sy + (ty - sy) * t
            pygame.draw.circle(surf, QUANTUM_CYAN, (int(bx), int(by)), 4)
    
    def draw_hud(self, surf):
        """Draw HUD overlay"""
        # Title
        title = self.font_big.render("QEMWS", True, QUANTUM_CYAN)
        surf.blit(title, (30, 20))
        
        sub = self.font_sm.render("QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM", True, (100, 150, 200))
        surf.blit(sub, (30, 68))
        
        tag = self.font_xs.render("Revolutionary Shape-Detection Defense Technology", True, (80, 120, 160))
        surf.blit(tag, (30, 95))
        
        # Innovation panel
        panel = pygame.Rect(20, 130, 350, 150)
        pygame.draw.rect(surf, (15, 25, 45, 200), panel, border_radius=10)
        pygame.draw.rect(surf, QUANTUM_CYAN, panel, 2, border_radius=10)
        
        inno = self.font_sm.render("KEY INNOVATION", True, QUANTUM_CYAN)
        surf.blit(inno, (35, 142))
        
        lines = [
            "• Photons interact with METAL bodies",
            "• Captures ACTUAL SHAPE (not blip)",
            "• DefenseNet AI predicts strategy",
            "• Detects even STEALTH aircraft",
        ]
        for i, line in enumerate(lines):
            txt = self.font_xs.render(line, True, (180, 200, 220))
            surf.blit(txt, (35, 175 + i * 24))
        
        # Specs panel
        spec_panel = pygame.Rect(WIDTH - 370, 130, 350, 150)
        pygame.draw.rect(surf, (15, 25, 45, 200), spec_panel, border_radius=10)
        pygame.draw.rect(surf, LED_GREEN, spec_panel, 2, border_radius=10)
        
        spec_t = self.font_sm.render("SPECIFICATIONS", True, LED_GREEN)
        surf.blit(spec_t, (WIDTH - 355, 142))
        
        specs = [
            "• Ref: 50 km X-band (P^1/4 scaling)",
            "• Shape Resolution: Sub-meter",
            "• DefenseNet Accuracy: 91-95%",
            "• Platform: 8x8 Mobile TEL",
        ]
        for i, s in enumerate(specs):
            txt = self.font_xs.render(s, True, (180, 200, 220))
            surf.blit(txt, (WIDTH - 355, 175 + i * 24))
        
        # Detection status
        if self.target:
            status_rect = pygame.Rect(WIDTH // 2 - 160, 20, 320, 85)
            pygame.draw.rect(surf, (20, 12, 12), status_rect, border_radius=8)
            
            if self.detecting:
                pygame.draw.rect(surf, TARGET_RED, status_rect, 2, border_radius=8)
                alert = self.font_med.render("⚠ TARGET DETECTED", True, TARGET_RED)
            else:
                pygame.draw.rect(surf, LED_YELLOW, status_rect, 2, border_radius=8)
                alert = self.font_med.render("SCANNING...", True, LED_YELLOW)
            
            surf.blit(alert, (WIDTH // 2 - alert.get_width() // 2, 28))
            
            if self.detecting:
                tt = self.font_sm.render(f"Type: {self.target['type']}", True, (200, 200, 200))
                surf.blit(tt, (WIDTH // 2 - tt.get_width() // 2, 58))
                
                # Progress bar
                bw = 220
                bx = WIDTH // 2 - bw // 2
                pygame.draw.rect(surf, (50, 50, 60), (bx, 88, bw, 12), border_radius=3)
                pygame.draw.rect(surf, QUANTUM_CYAN, (bx, 88, int(bw * self.detect_progress), 12), border_radius=3)
        
        # Controls
        ctrl = self.font_xs.render("← → Rotate | ↑ ↓ Tilt | SPACE Auto | T Target | ESC Exit", True, (70, 90, 110))
        surf.blit(ctrl, (WIDTH // 2 - ctrl.get_width() // 2, HEIGHT - 28))
        
        # Camera info
        cam_info = self.font_xs.render(f"View: H={self.camera.angle_h:.0f}° V={self.camera.angle_v:.0f}°", True, (60, 75, 95))
        surf.blit(cam_info, (WIDTH - 160, HEIGHT - 28))
    
    def spawn_target(self):
        """Spawn new target aircraft"""
        a = random.uniform(0, 2 * math.pi)
        d = random.uniform(14, 20)
        self.target = {
            'x': d * math.cos(a),
            'y': random.uniform(9, 13),
            'z': d * math.sin(a),
            'type': random.choice(['Fighter', 'Bomber', 'UAV', 'Stealth']),
            'speed': random.uniform(0.6, 1.8),
            'angle': a + math.pi,
            'detected': False,
        }
        self.detecting = False
        self.detect_progress = 0
    
    def update(self, dt):
        """Update simulation"""
        self.time += dt
        self.camera.update(dt)
        
        # Particles
        self.particles = [p for p in self.particles if p.update(dt)]
        
        # Target spawning
        self.target_timer -= dt
        if self.target_timer <= 0 and not self.target:
            self.spawn_target()
            self.target_timer = 7.0
        
        # Update target
        if self.target:
            t = self.target
            t['x'] += math.cos(t['angle']) * t['speed'] * dt
            t['z'] += math.sin(t['angle']) * t['speed'] * dt
            
            dist = math.sqrt(t['x']**2 + t['z']**2)
            if dist < 11 and not t['detected']:
                t['detected'] = True
                self.detecting = True
            
            if self.detecting:
                self.detect_progress = min(1.0, self.detect_progress + dt * 0.55)
            
            if dist < 2.5 or (self.detect_progress >= 1.0 and self.time % 5 < dt):
                self.target = None
                self.detecting = False
                self.detect_progress = 0
                self.target_timer = 2.5
    
    def draw(self, surf):
        """Render everything"""
        self.draw_background(surf)
        self.draw_ground(surf)
        
        # Target behind vehicle
        if self.target and self.target['z'] < 0:
            self.draw_target_aircraft(surf)
        
        # Vehicle
        self.draw_chassis(surf)
        self.draw_command_center(surf)
        self.draw_lens_array(surf)
        self.draw_processor_unit(surf)
        self.draw_quantum_emitter(surf)
        
        # Target in front
        if self.target and self.target['z'] >= 0:
            self.draw_target_aircraft(surf)
        
        self.draw_detection_beam(surf)
        
        # Particles
        for p in self.particles:
            p.draw(surf)
        
        self.draw_hud(surf)


def main():
    clock = pygame.time.Clock()
    vehicle = MilitaryVehicle()
    running = True
    
    print("\n" + "=" * 70)
    print("   QEMWS PREMIUM 3D VIEW")
    print("   Realistic Military Vehicle Visualization")
    print("=" * 70)
    print("\n   Controls:")
    print("   ← →     : Rotate view")
    print("   ↑ ↓     : Tilt camera")
    print("   SPACE   : Toggle auto-rotate")
    print("   T       : Spawn target")
    print("   ESC     : Exit")
    print("=" * 70 + "\n")
    
    while running:
        dt = clock.tick(60) / 1000.0
        
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_SPACE:
                    vehicle.camera.auto_rotate = not vehicle.camera.auto_rotate
                elif event.key == K_t:
                    vehicle.spawn_target()
        
        keys = pygame.key.get_pressed()
        if keys[K_LEFT]:
            vehicle.camera.target_h -= 90 * dt
            vehicle.camera.auto_rotate = False
        if keys[K_RIGHT]:
            vehicle.camera.target_h += 90 * dt
            vehicle.camera.auto_rotate = False
        if keys[K_UP]:
            vehicle.camera.target_v = min(70, vehicle.camera.target_v + 60 * dt)
        if keys[K_DOWN]:
            vehicle.camera.target_v = max(8, vehicle.camera.target_v - 60 * dt)
        
        vehicle.update(dt)
        vehicle.draw(screen)
        pygame.display.flip()
    
    pygame.quit()


if __name__ == "__main__":
    main()
