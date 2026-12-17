"""
QEMWS Ultimate 3D Visualization
================================
High-quality graphics with full effects, animations, and target detection demo.

Features:
- Detailed 3D vehicle with proper shading
- Animated quantum photon beams
- Target aircraft detection
- Shape reconstruction visualization
- Particle effects
- Professional HUD
"""

import pygame
from pygame.locals import *
import math
import random
import sys

# Initialize
pygame.init()

# Screen setup - Fullscreen or large window
info = pygame.display.Info()
WIDTH, HEIGHT = min(1920, info.current_w - 100), min(1080, info.current_h - 100)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("QEMWS - Quantum Electromagnetic Metamaterial Warfare System | Ultimate View")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
DARK_BG = (8, 15, 30)

# Vehicle colors
ARMY_GREEN_DARK = (45, 62, 45)
ARMY_GREEN = (55, 78, 55)
ARMY_GREEN_LIGHT = (70, 95, 70)
ARMY_GREEN_HIGHLIGHT = (85, 115, 85)

METAL_DARK = (50, 55, 65)
METAL_MID = (75, 80, 90)
METAL_LIGHT = (100, 105, 115)
METAL_HIGHLIGHT = (130, 135, 145)

WHEEL_DARK = (25, 25, 30)
WHEEL_MID = (40, 40, 45)
WHEEL_RIM = (60, 65, 75)

GLASS_BLUE = (80, 140, 180)
GLASS_REFLECT = (120, 180, 220)

# Effect colors
QUANTUM_CORE = (0, 255, 255)
QUANTUM_GLOW = (0, 200, 255)
QUANTUM_BEAM = (100, 220, 255)
LENS_PURPLE = (180, 80, 255)
LENS_GLOW = (200, 120, 255)
DETECTOR_GREEN = (0, 255, 120)
SCREEN_CYAN = (0, 200, 255)
LED_GREEN = (0, 255, 50)
LED_YELLOW = (255, 220, 0)
LED_RED = (255, 50, 50)
WARNING_ORANGE = (255, 150, 50)

# Target colors
TARGET_RED = (255, 80, 80)
TARGET_OUTLINE = (255, 150, 150)


class Particle:
    """Particle for effects"""
    def __init__(self, x, y, color, velocity, lifetime, size=2):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = size
    
    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.lifetime -= dt
        return self.lifetime > 0
    
    def draw(self, surface):
        alpha = self.lifetime / self.max_lifetime
        size = int(self.size * alpha)
        if size > 0:
            r, g, b = self.color
            color = (int(r * alpha), int(g * alpha), int(b * alpha))
            pygame.draw.circle(surface, color, (int(self.x), int(self.y)), size)


class Camera3D:
    """Enhanced 3D camera"""
    def __init__(self):
        self.distance = 22
        self.angle_h = 25
        self.angle_v = 20
        self.target_angle_h = 25
        self.auto_rotate = True
        self.center_x = WIDTH // 2
        self.center_y = HEIGHT // 2 + 80
        self.scale = 38
        self.smooth_factor = 0.1
    
    def project(self, x, y, z):
        rad_h = math.radians(self.angle_h)
        rad_v = math.radians(self.angle_v)
        
        # Rotate around Y
        x1 = x * math.cos(rad_h) - z * math.sin(rad_h)
        z1 = x * math.sin(rad_h) + z * math.cos(rad_h)
        y1 = y
        
        # Rotate around X
        y2 = y1 * math.cos(rad_v) - z1 * math.sin(rad_v)
        z2 = y1 * math.sin(rad_v) + z1 * math.cos(rad_v)
        x2 = x1
        
        # Perspective
        factor = self.distance / (self.distance + z2 * 0.5)
        screen_x = self.center_x + x2 * self.scale * factor
        screen_y = self.center_y - y2 * self.scale * factor
        
        return int(screen_x), int(screen_y), z2, factor
    
    def update(self, dt):
        if self.auto_rotate:
            self.target_angle_h += dt * 12
        self.angle_h += (self.target_angle_h - self.angle_h) * self.smooth_factor


class QEMWSUltimate:
    """Ultimate QEMWS visualization"""
    
    def __init__(self):
        self.camera = Camera3D()
        self.time = 0
        self.particles = []
        self.photon_beams = []
        self.target_aircraft = None
        self.detection_active = False
        self.detection_progress = 0
        self.shape_data = []
        self.alert_flash = 0
        
        # Fonts
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 32)
        self.font_small = pygame.font.Font(None, 24)
        self.font_tiny = pygame.font.Font(None, 18)
        
        # Target spawn timer
        self.target_timer = 3.0
        
    def spawn_target(self):
        """Spawn a target aircraft"""
        angle = random.uniform(0, 2 * math.pi)
        distance = random.uniform(12, 18)
        self.target_aircraft = {
            'x': distance * math.cos(angle),
            'y': random.uniform(8, 12),
            'z': distance * math.sin(angle),
            'type': random.choice(['Fighter', 'Bomber', 'UAV', 'Stealth']),
            'speed': random.uniform(0.5, 1.5),
            'angle': angle + math.pi,  # Flying toward center
            'detected': False,
            'shape_points': [],
        }
        self.detection_active = False
        self.detection_progress = 0
        self.shape_data = []
    
    def draw_gradient_background(self, surface):
        """Draw atmospheric gradient background"""
        for y in range(HEIGHT):
            ratio = y / HEIGHT
            # Dark blue to darker blue gradient
            r = int(8 + 12 * ratio)
            g = int(15 + 20 * ratio)
            b = int(35 + 25 * ratio)
            pygame.draw.line(surface, (r, g, b), (0, y), (WIDTH, y))
        
        # Stars
        random.seed(42)
        for _ in range(100):
            sx = random.randint(0, WIDTH)
            sy = random.randint(0, HEIGHT // 2)
            brightness = random.randint(100, 255)
            size = random.choice([1, 1, 1, 2])
            pygame.draw.circle(surface, (brightness, brightness, brightness), (sx, sy), size)
    
    def draw_ground_grid(self, surface):
        """Draw perspective ground grid"""
        grid_color = (30, 45, 60)
        grid_highlight = (40, 60, 80)
        
        # Radial grid
        for r in range(3, 25, 3):
            points = []
            for angle in range(0, 361, 10):
                rad = math.radians(angle)
                x = r * math.cos(rad)
                z = r * math.sin(rad)
                px, py, _, _ = self.camera.project(x, 0, z)
                points.append((px, py))
            if len(points) > 2:
                pygame.draw.lines(surface, grid_color, True, points, 1)
        
        # Radial lines
        for angle in range(0, 360, 30):
            rad = math.radians(angle)
            x1, y1, _, _ = self.camera.project(0, 0, 0)
            x2, y2, _, _ = self.camera.project(25 * math.cos(rad), 0, 25 * math.sin(rad))
            pygame.draw.line(surface, grid_color, (x1, y1), (x2, y2), 1)
    
    def draw_3d_box(self, surface, x, y, z, w, h, d, colors, outline=True):
        """Draw shaded 3D box"""
        top_color, front_color, side_color = colors
        
        vertices = [
            (x - w/2, y, z - d/2),
            (x + w/2, y, z - d/2),
            (x + w/2, y + h, z - d/2),
            (x - w/2, y + h, z - d/2),
            (x - w/2, y, z + d/2),
            (x + w/2, y, z + d/2),
            (x + w/2, y + h, z + d/2),
            (x - w/2, y + h, z + d/2),
        ]
        
        projected = [self.camera.project(*v) for v in vertices]
        
        faces = [
            ([4, 5, 6, 7], side_color, 'back'),
            ([0, 4, 7, 3], side_color, 'left'),
            ([1, 5, 6, 2], side_color, 'right'),
            ([0, 1, 2, 3], front_color, 'front'),
            ([3, 2, 6, 7], top_color, 'top'),
            ([0, 1, 5, 4], side_color, 'bottom'),
        ]
        
        # Sort by depth
        face_data = []
        for indices, color, name in faces:
            avg_z = sum(projected[i][2] for i in indices) / 4
            points = [(projected[i][0], projected[i][1]) for i in indices]
            face_data.append((avg_z, points, color))
        
        face_data.sort(key=lambda x: x[0], reverse=True)
        
        for _, points, color in face_data:
            pygame.draw.polygon(surface, color, points)
            if outline:
                pygame.draw.polygon(surface, (30, 35, 40), points, 1)
    
    def draw_cylinder_3d(self, surface, x, y, z, radius, height, color, segments=20):
        """Draw 3D cylinder with shading"""
        r, g, b = color
        
        # Generate rings
        bottom_ring = []
        top_ring = []
        
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            dx = radius * math.cos(angle)
            dz = radius * math.sin(angle)
            bottom_ring.append(self.camera.project(x + dx, y, z + dz))
            top_ring.append(self.camera.project(x + dx, y + height, z + dz))
        
        # Draw side faces with shading
        for i in range(segments):
            ni = (i + 1) % segments
            
            # Calculate shade based on angle
            angle = 2 * math.pi * i / segments
            shade = 0.6 + 0.4 * math.cos(angle - math.radians(self.camera.angle_h))
            
            face_color = (int(r * shade), int(g * shade), int(b * shade))
            
            quad = [
                (bottom_ring[i][0], bottom_ring[i][1]),
                (bottom_ring[ni][0], bottom_ring[ni][1]),
                (top_ring[ni][0], top_ring[ni][1]),
                (top_ring[i][0], top_ring[i][1]),
            ]
            pygame.draw.polygon(surface, face_color, quad)
        
        # Top cap
        top_points = [(p[0], p[1]) for p in top_ring]
        top_color = (min(255, int(r * 1.1)), min(255, int(g * 1.1)), min(255, int(b * 1.1)))
        pygame.draw.polygon(surface, top_color, top_points)
    
    def draw_dish_3d(self, surface, x, y, z, radius, depth, color):
        """Draw parabolic dish"""
        rings = 10
        segments = 28
        r, g, b = color
        
        all_points = []
        for ring in range(rings + 1):
            ring_r = radius * ring / rings
            ring_y = y + depth * (1 - (ring / rings) ** 2)
            ring_points = []
            for seg in range(segments):
                angle = 2 * math.pi * seg / segments
                px = x + ring_r * math.cos(angle)
                pz = z + ring_r * math.sin(angle)
                ring_points.append(self.camera.project(px, ring_y, pz))
            all_points.append(ring_points)
        
        # Draw dish surface
        for ring in range(rings):
            for seg in range(segments):
                next_seg = (seg + 1) % segments
                
                # Shading
                shade = 0.7 + 0.3 * (1 - ring / rings)
                face_color = (int(r * shade), int(g * shade), int(b * shade))
                
                quad = [
                    (all_points[ring][seg][0], all_points[ring][seg][1]),
                    (all_points[ring][next_seg][0], all_points[ring][next_seg][1]),
                    (all_points[ring + 1][next_seg][0], all_points[ring + 1][next_seg][1]),
                    (all_points[ring + 1][seg][0], all_points[ring + 1][seg][1]),
                ]
                pygame.draw.polygon(surface, face_color, quad)
    
    def draw_wheel(self, surface, x, y, z):
        """Draw detailed wheel"""
        # Tire
        self.draw_cylinder_3d(surface, x, y - 0.3, z, 0.65, 0.6, WHEEL_DARK, segments=24)
        
        # Rim
        rim_x, rim_y, _, _ = self.camera.project(x, y, z)
        pygame.draw.circle(surface, WHEEL_RIM, (rim_x, rim_y), 18)
        pygame.draw.circle(surface, METAL_DARK, (rim_x, rim_y), 12)
        pygame.draw.circle(surface, METAL_LIGHT, (rim_x, rim_y), 6)
        
        # Rim details
        for i in range(5):
            angle = 2 * math.pi * i / 5 + self.time
            dx = 10 * math.cos(angle)
            dy = 10 * math.sin(angle)
            pygame.draw.circle(surface, WHEEL_MID, (rim_x + int(dx), rim_y + int(dy)), 3)
    
    def draw_vehicle_body(self, surface):
        """Draw the main vehicle body"""
        # Main chassis
        self.draw_3d_box(surface, 0, 0.3, 0, 13.5, 1.8, 3.0,
                        (ARMY_GREEN_LIGHT, ARMY_GREEN, ARMY_GREEN_DARK))
        
        # Lower chassis
        self.draw_3d_box(surface, 0, 0, 0, 14.0, 0.5, 3.2,
                        (ARMY_GREEN, ARMY_GREEN_DARK, ARMY_GREEN_DARK))
        
        # Side armor panels
        self.draw_3d_box(surface, 0, 2.0, 1.7, 12.0, 0.4, 0.3,
                        (ARMY_GREEN_HIGHLIGHT, ARMY_GREEN_LIGHT, ARMY_GREEN))
        self.draw_3d_box(surface, 0, 2.0, -1.7, 12.0, 0.4, 0.3,
                        (ARMY_GREEN_HIGHLIGHT, ARMY_GREEN_LIGHT, ARMY_GREEN))
        
        # Cab
        self.draw_3d_box(surface, -5.2, 2.0, 0, 2.8, 1.6, 2.8,
                        (ARMY_GREEN_LIGHT, ARMY_GREEN, ARMY_GREEN_DARK))
        
        # Cab roof
        self.draw_3d_box(surface, -5.2, 3.5, 0, 2.6, 0.2, 2.6,
                        (ARMY_GREEN_HIGHLIGHT, ARMY_GREEN_LIGHT, ARMY_GREEN))
        
        # Windshield
        self.draw_3d_box(surface, -6.5, 2.5, 0, 0.1, 1.0, 2.0,
                        (GLASS_REFLECT, GLASS_BLUE, GLASS_BLUE))
        
        # Side windows
        self.draw_3d_box(surface, -5.2, 2.8, 1.45, 1.5, 0.6, 0.1,
                        (GLASS_REFLECT, GLASS_BLUE, GLASS_BLUE))
        self.draw_3d_box(surface, -5.2, 2.8, -1.45, 1.5, 0.6, 0.1,
                        (GLASS_REFLECT, GLASS_BLUE, GLASS_BLUE))
        
        # Wheels
        wheel_positions = [
            (-5.2, 0.65, 1.85), (-5.2, 0.65, -1.85),
            (-2.2, 0.65, 1.85), (-2.2, 0.65, -1.85),
            (1.8, 0.65, 1.85), (1.8, 0.65, -1.85),
            (4.8, 0.65, 1.85), (4.8, 0.65, -1.85),
        ]
        for wx, wy, wz in wheel_positions:
            self.draw_wheel(surface, wx, wy, wz)
        
        # Fenders
        for wz in [1.9, -1.9]:
            for wx in [-5.2, -2.2, 1.8, 4.8]:
                self.draw_3d_box(surface, wx, 1.3, wz, 1.5, 0.15, 0.5,
                                (ARMY_GREEN, ARMY_GREEN_DARK, ARMY_GREEN_DARK))
    
    def draw_quantum_array(self, surface):
        """Draw the Quantum Photon Emitter Array with effects"""
        ax = 2.5
        
        # Base platform
        self.draw_3d_box(surface, ax, 2.0, 0, 2.0, 0.4, 2.0,
                        (METAL_LIGHT, METAL_MID, METAL_DARK))
        
        # Main tower
        self.draw_cylinder_3d(surface, ax, 2.3, 0, 0.7, 3.5, METAL_MID, segments=24)
        
        # Tower rings
        for h in [3.0, 4.0, 5.0]:
            self.draw_cylinder_3d(surface, ax, h, 0, 0.85, 0.15, METAL_LIGHT, segments=20)
        
        # Crystal housing
        self.draw_cylinder_3d(surface, ax, 5.6, 0, 1.0, 0.8, METAL_DARK, segments=24)
        
        # Quantum emission effect
        pulse = math.sin(self.time * 4) * 0.5 + 0.5
        core_x, core_y, _, _ = self.camera.project(ax, 7.5, 0)
        
        # Outer glow rings
        for i in range(6, 0, -1):
            glow_r = 30 + i * 20 + int(pulse * 15)
            alpha = int(100 * (1 - i / 6) * pulse)
            glow_color = (0, int(150 + 100 * pulse), 255)
            pygame.draw.circle(surface, glow_color, (core_x, core_y), glow_r, 3)
        
        # Energy rings
        ring_heights = [6.5, 6.9, 7.3]
        ring_radii = [1.3, 1.0, 0.7]
        for h, r in zip(ring_heights, ring_radii):
            rx, ry, _, factor = self.camera.project(ax, h, 0)
            ring_r = int(r * self.camera.scale * factor)
            ring_h = int(ring_r * 0.25)
            
            glow_val = int(180 + 75 * pulse)
            pygame.draw.ellipse(surface, (0, glow_val, 255),
                              (rx - ring_r, ry - ring_h, ring_r * 2, ring_h * 2), 4)
        
        # Central core
        pygame.draw.circle(surface, QUANTUM_CORE, (core_x, core_y), 25)
        pygame.draw.circle(surface, WHITE, (core_x, core_y), 15)
        pygame.draw.circle(surface, (200, 255, 255), (core_x, core_y), 8)
        
        # Photon beams
        if pulse > 0.5:
            for angle in range(0, 360, 20):
                rad = math.radians(angle + self.time * 50)
                length = 3 + pulse * 2
                end_x = ax + length * math.cos(rad)
                end_y = 7.5 + length * 0.3 * math.sin(rad * 0.5)
                end_z = length * math.sin(rad)
                
                ex, ey, _, _ = self.camera.project(end_x, end_y, end_z)
                
                # Beam with gradient
                beam_color = (int(100 + 155 * pulse), int(220 + 35 * pulse), 255)
                pygame.draw.line(surface, beam_color, (core_x, core_y), (ex, ey), 2)
                
                # Beam tip glow
                pygame.draw.circle(surface, QUANTUM_CORE, (ex, ey), 3)
        
        # Spawn particles
        if random.random() < 0.3:
            px, py = core_x + random.randint(-20, 20), core_y + random.randint(-20, 20)
            vel = (random.uniform(-30, 30), random.uniform(-50, -10))
            self.particles.append(Particle(px, py, QUANTUM_BEAM, vel, random.uniform(0.5, 1.5), 3))
    
    def draw_lens_system(self, surface):
        """Draw Metamaterial Lens Capture System"""
        lx = -2.8
        ly = 5.0
        
        # Mount
        self.draw_cylinder_3d(surface, lx, 2.0, 0, 0.6, 3.0, METAL_MID, segments=16)
        
        # Rotation base
        self.draw_cylinder_3d(surface, lx, 4.8, 0, 1.0, 0.3, METAL_DARK, segments=20)
        
        # Main dish
        self.draw_dish_3d(surface, lx, ly, 0, 2.8, 1.0, METAL_LIGHT)
        
        # Secondary dish
        self.draw_dish_3d(surface, lx, ly + 1.2, 0, 1.0, 0.35, METAL_MID)
        
        # Lens center
        cx, cy, _, _ = self.camera.project(lx, ly + 0.6, 0)
        
        # Metamaterial rings (purple glow)
        pulse = math.sin(self.time * 3 + 1) * 0.5 + 0.5
        for i in range(6):
            r = 12 + i * 14
            glow = int(150 + 100 * pulse)
            pygame.draw.circle(surface, (glow, 50, 255), (cx, cy), r, 2)
        
        # Central detector
        pygame.draw.circle(surface, DETECTOR_GREEN, (cx, cy), 12)
        pygame.draw.circle(surface, (150, 255, 200), (cx, cy), 6)
        
        # Detection rays (when active)
        if self.detection_active and self.target_aircraft:
            target = self.target_aircraft
            tx, ty, _, _ = self.camera.project(target['x'], target['y'], target['z'])
            
            # Multiple detection rays
            for offset in range(-15, 16, 10):
                ray_color = (100 + int(100 * pulse), 200, 255)
                pygame.draw.line(surface, ray_color, (cx, cy), (tx + offset, ty), 1)
    
    def draw_processor_unit(self, surface):
        """Draw Shape Processor with display"""
        px = 5.8
        
        # Main unit
        self.draw_3d_box(surface, px, 2.2, 0, 2.0, 1.4, 1.6,
                        (METAL_LIGHT, METAL_MID, METAL_DARK))
        
        # Cooling unit
        self.draw_3d_box(surface, px, 3.5, 0, 1.8, 0.25, 1.4,
                        (METAL_MID, METAL_DARK, METAL_DARK))
        
        # Cooling fans
        for i in range(3):
            fan_x, fan_y, _, _ = self.camera.project(px - 0.5 + i * 0.5, 3.7, 0)
            pygame.draw.circle(surface, METAL_DARK, (fan_x, fan_y), 8)
            # Spinning blades
            for b in range(3):
                angle = self.time * 10 + b * 2.094
                bx = fan_x + 5 * math.cos(angle)
                by = fan_y + 5 * math.sin(angle)
                pygame.draw.line(surface, METAL_LIGHT, (fan_x, fan_y), (int(bx), int(by)), 2)
        
        # Display screen
        screen_x, screen_y, _, _ = self.camera.project(px, 2.9, 0.85)
        
        # Screen frame
        pygame.draw.rect(surface, METAL_DARK, (screen_x - 40, screen_y - 35, 80, 60))
        pygame.draw.rect(surface, (0, 40, 60), (screen_x - 35, screen_y - 30, 70, 50))
        pygame.draw.rect(surface, SCREEN_CYAN, (screen_x - 35, screen_y - 30, 70, 50), 2)
        
        # Shape display
        if self.target_aircraft and self.detection_progress > 0.3:
            progress = min(1.0, (self.detection_progress - 0.3) / 0.7)
            
            # Draw detected shape
            if self.target_aircraft['type'] == 'Fighter':
                points = [
                    (screen_x - 15, screen_y + 8),
                    (screen_x, screen_y - 18),
                    (screen_x + 15, screen_y + 8),
                    (screen_x + 5, screen_y + 8),
                    (screen_x, screen_y + 15),
                    (screen_x - 5, screen_y + 8),
                ]
            elif self.target_aircraft['type'] == 'Bomber':
                points = [
                    (screen_x - 25, screen_y + 5),
                    (screen_x - 10, screen_y - 10),
                    (screen_x + 10, screen_y - 10),
                    (screen_x + 25, screen_y + 5),
                    (screen_x + 10, screen_y + 10),
                    (screen_x - 10, screen_y + 10),
                ]
            elif self.target_aircraft['type'] == 'UAV':
                points = [
                    (screen_x - 20, screen_y),
                    (screen_x, screen_y - 12),
                    (screen_x + 20, screen_y),
                    (screen_x, screen_y + 8),
                ]
            else:  # Stealth
                points = [
                    (screen_x - 18, screen_y + 5),
                    (screen_x - 8, screen_y - 8),
                    (screen_x + 8, screen_y - 8),
                    (screen_x + 18, screen_y + 5),
                    (screen_x, screen_y + 10),
                ]
            
            # Animate shape appearing
            visible_points = points[:max(3, int(len(points) * progress))]
            if len(visible_points) >= 3:
                shape_color = (0, int(255 * progress), int(255 * progress))
                pygame.draw.polygon(surface, shape_color, visible_points)
                pygame.draw.polygon(surface, QUANTUM_CORE, visible_points, 2)
        else:
            # Scanning animation
            scan_y = screen_y - 25 + int((self.time * 30) % 45)
            pygame.draw.line(surface, SCREEN_CYAN, 
                           (screen_x - 30, scan_y), (screen_x + 30, scan_y), 1)
        
        # Screen text
        if self.target_aircraft and self.detection_progress > 0.5:
            type_text = self.font_tiny.render(self.target_aircraft['type'].upper(), True, QUANTUM_CORE)
            surface.blit(type_text, (screen_x - type_text.get_width()//2, screen_y - 28))
    
    def draw_command_center(self, surface):
        """Draw DefenseNet AI Command Center"""
        cx = -5.5
        
        # Main housing
        self.draw_3d_box(surface, cx, 2.0, 0, 3.2, 1.6, 2.4,
                        (ARMY_GREEN_LIGHT, ARMY_GREEN, ARMY_GREEN_DARK))
        
        # Equipment box on top
        self.draw_3d_box(surface, cx, 3.5, 0, 2.0, 0.6, 1.5,
                        (ARMY_GREEN, ARMY_GREEN_DARK, ARMY_GREEN_DARK))
        
        # Main antenna mast
        self.draw_cylinder_3d(surface, cx + 1.0, 3.6, 0.8, 0.08, 2.2, METAL_MID, segments=8)
        
        # Antenna dish
        self.draw_dish_3d(surface, cx + 1.0, 5.9, 0.8, 0.45, 0.15, METAL_LIGHT)
        
        # Whip antenna
        self.draw_cylinder_3d(surface, cx + 0.3, 3.6, 0.8, 0.04, 1.8, METAL_DARK, segments=6)
        
        # Status lights panel
        panel_x, panel_y, _, _ = self.camera.project(cx - 1.3, 3.2, 1.25)
        
        pygame.draw.rect(surface, METAL_DARK, (panel_x - 50, panel_y - 10, 100, 25))
        
        # Animated status lights
        status_colors = [LED_GREEN, LED_GREEN, LED_GREEN, LED_YELLOW, WARNING_ORANGE, LED_RED]
        for i, color in enumerate(status_colors):
            lx = panel_x - 40 + i * 15
            
            # Blink effect for warning lights
            if color in [LED_YELLOW, WARNING_ORANGE, LED_RED]:
                if int(self.time * 3) % 2 == 0:
                    color = tuple(c // 2 for c in color)
            
            pygame.draw.circle(surface, color, (lx, panel_y), 5)
            # Glow
            glow_surf = pygame.Surface((20, 20), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (*color, 100), (10, 10), 8)
            surface.blit(glow_surf, (lx - 10, panel_y - 10))
        
        # DefenseNet label
        label_x, label_y, _, _ = self.camera.project(cx, 4.2, 1.3)
        text = self.font_tiny.render("DEFENSENET AI", True, LED_GREEN)
        surface.blit(text, (label_x - text.get_width()//2, label_y))
        
        status = "ACTIVE" if self.detection_active else "SCANNING"
        status_text = self.font_tiny.render(status, True, LED_GREEN if self.detection_active else LED_YELLOW)
        surface.blit(status_text, (label_x - status_text.get_width()//2, label_y + 15))
    
    def draw_target_aircraft(self, surface):
        """Draw target aircraft in the sky"""
        if not self.target_aircraft:
            return
        
        target = self.target_aircraft
        tx, ty, tz, factor = self.camera.project(target['x'], target['y'], target['z'])
        
        # Size based on distance
        size = max(8, int(25 * factor))
        
        # Aircraft shape
        if target['type'] == 'Fighter':
            points = [
                (tx - size, ty + size//2),
                (tx, ty - size),
                (tx + size, ty + size//2),
                (tx, ty + size//3),
            ]
        elif target['type'] == 'Bomber':
            points = [
                (tx - size*1.5, ty),
                (tx - size//2, ty - size//2),
                (tx + size//2, ty - size//2),
                (tx + size*1.5, ty),
                (tx, ty + size//2),
            ]
        elif target['type'] == 'UAV':
            points = [
                (tx - size, ty),
                (tx, ty - size//2),
                (tx + size, ty),
                (tx, ty + size//3),
            ]
        else:  # Stealth
            points = [
                (tx - size, ty + size//3),
                (tx - size//2, ty - size//2),
                (tx + size//2, ty - size//2),
                (tx + size, ty + size//3),
                (tx, ty + size//2),
            ]
        
        # Draw aircraft
        color = TARGET_RED if target['detected'] else (150, 150, 160)
        pygame.draw.polygon(surface, color, points)
        pygame.draw.polygon(surface, TARGET_OUTLINE if target['detected'] else (200, 200, 210), points, 2)
        
        # Detection indicator
        if target['detected']:
            # Targeting box
            pygame.draw.rect(surface, TARGET_RED, (tx - size - 10, ty - size - 10, 
                                                    size * 2 + 20, size * 2 + 20), 2)
            # Corners
            corner_len = 8
            corners = [
                ((tx - size - 10, ty - size - 10), (tx - size - 10 + corner_len, ty - size - 10)),
                ((tx - size - 10, ty - size - 10), (tx - size - 10, ty - size - 10 + corner_len)),
                ((tx + size + 10, ty - size - 10), (tx + size + 10 - corner_len, ty - size - 10)),
                ((tx + size + 10, ty - size - 10), (tx + size + 10, ty - size - 10 + corner_len)),
                ((tx - size - 10, ty + size + 10), (tx - size - 10 + corner_len, ty + size + 10)),
                ((tx - size - 10, ty + size + 10), (tx - size - 10, ty + size + 10 - corner_len)),
                ((tx + size + 10, ty + size + 10), (tx + size + 10 - corner_len, ty + size + 10)),
                ((tx + size + 10, ty + size + 10), (tx + size + 10, ty + size + 10 - corner_len)),
            ]
            for start, end in corners:
                pygame.draw.line(surface, QUANTUM_CORE, start, end, 3)
            
            # Label
            label = self.font_tiny.render(f"TARGET: {target['type'].upper()}", True, TARGET_RED)
            surface.blit(label, (tx - label.get_width()//2, ty - size - 25))
    
    def draw_detection_beam(self, surface):
        """Draw beam from array to target"""
        if not self.target_aircraft or not self.detection_active:
            return
        
        target = self.target_aircraft
        
        # Source (quantum array)
        sx, sy, _, _ = self.camera.project(2.5, 7.5, 0)
        
        # Target
        tx, ty, _, _ = self.camera.project(target['x'], target['y'], target['z'])
        
        # Animated beam
        pulse = math.sin(self.time * 8) * 0.5 + 0.5
        
        # Main beam
        beam_color = (int(100 + 155 * pulse), int(200 + 55 * pulse), 255)
        pygame.draw.line(surface, beam_color, (sx, sy), (tx, ty), 2)
        
        # Beam particles
        for i in range(5):
            t = (self.time * 2 + i * 0.2) % 1
            bx = sx + (tx - sx) * t
            by = sy + (ty - sy) * t
            pygame.draw.circle(surface, QUANTUM_CORE, (int(bx), int(by)), 4)
    
    def draw_hud(self, surface):
        """Draw heads-up display"""
        # Title
        title = self.font_large.render("QEMWS", True, QUANTUM_CORE)
        surface.blit(title, (30, 20))
        
        subtitle = self.font_small.render("QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM", True, (100, 150, 200))
        surface.blit(subtitle, (30, 65))
        
        tagline = self.font_tiny.render("Revolutionary Shape-Detection Defense Technology", True, (80, 120, 160))
        surface.blit(tagline, (30, 90))
        
        # Key Innovation panel
        panel_rect = pygame.Rect(20, 130, 340, 140)
        pygame.draw.rect(surface, (15, 25, 45), panel_rect, border_radius=10)
        pygame.draw.rect(surface, QUANTUM_CORE, panel_rect, 2, border_radius=10)
        
        inno_title = self.font_small.render("KEY INNOVATION", True, QUANTUM_CORE)
        surface.blit(inno_title, (35, 140))
        
        innovations = [
            "• Photons interact with METAL bodies",
            "• Captures ACTUAL SHAPE (not blip)",
            "• DefenseNet AI predicts strategy", 
            "• Detects even STEALTH aircraft",
        ]
        for i, text in enumerate(innovations):
            line = self.font_tiny.render(text, True, (180, 200, 220))
            surface.blit(line, (35, 170 + i * 22))
        
        # Specs panel
        spec_rect = pygame.Rect(WIDTH - 360, 130, 340, 140)
        pygame.draw.rect(surface, (15, 25, 45), spec_rect, border_radius=10)
        pygame.draw.rect(surface, LED_GREEN, spec_rect, 2, border_radius=10)
        
        spec_title = self.font_small.render("SPECIFICATIONS", True, LED_GREEN)
        surface.blit(spec_title, (WIDTH - 345, 140))
        
        specs = [
            "• Ref: 50 km X-band (P^1/4 scaling)",
            "• Shape Resolution: Sub-meter",
            "• DefenseNet Accuracy: 91-95%",
            "• Platform: 8x8 Mobile TEL",
        ]
        for i, text in enumerate(specs):
            line = self.font_tiny.render(text, True, (180, 200, 220))
            surface.blit(line, (WIDTH - 345, 170 + i * 22))
        
        # Detection status panel
        if self.target_aircraft:
            status_rect = pygame.Rect(WIDTH // 2 - 150, 20, 300, 80)
            pygame.draw.rect(surface, (20, 10, 10), status_rect, border_radius=8)
            
            if self.detection_active:
                pygame.draw.rect(surface, TARGET_RED, status_rect, 2, border_radius=8)
                alert = self.font_medium.render("⚠ TARGET DETECTED", True, TARGET_RED)
            else:
                pygame.draw.rect(surface, LED_YELLOW, status_rect, 2, border_radius=8)
                alert = self.font_medium.render("SCANNING...", True, LED_YELLOW)
            
            surface.blit(alert, (WIDTH // 2 - alert.get_width() // 2, 30))
            
            if self.detection_active:
                type_text = self.font_small.render(f"Type: {self.target_aircraft['type']}", True, (200, 200, 200))
                surface.blit(type_text, (WIDTH // 2 - type_text.get_width() // 2, 60))
                
                # Progress bar
                bar_width = 200
                bar_x = WIDTH // 2 - bar_width // 2
                pygame.draw.rect(surface, (50, 50, 60), (bar_x, 82, bar_width, 10))
                pygame.draw.rect(surface, QUANTUM_CORE, (bar_x, 82, int(bar_width * self.detection_progress), 10))
        
        # Controls hint
        controls = self.font_tiny.render("← → Rotate | ↑ ↓ Tilt | SPACE Auto | T Spawn Target | ESC Exit", True, (80, 100, 120))
        surface.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT - 25))
        
        # FPS and camera info
        info = self.font_tiny.render(f"View: H={self.camera.angle_h:.0f}° V={self.camera.angle_v:.0f}°", True, (60, 80, 100))
        surface.blit(info, (WIDTH - 150, HEIGHT - 25))
    
    def update(self, dt):
        """Update all systems"""
        self.time += dt
        self.camera.update(dt)
        
        # Update particles
        self.particles = [p for p in self.particles if p.update(dt)]
        
        # Target spawning
        self.target_timer -= dt
        if self.target_timer <= 0 and not self.target_aircraft:
            self.spawn_target()
            self.target_timer = 8.0
        
        # Update target
        if self.target_aircraft:
            target = self.target_aircraft
            
            # Move target
            target['x'] += math.cos(target['angle']) * target['speed'] * dt
            target['z'] += math.sin(target['angle']) * target['speed'] * dt
            
            # Check if in range
            dist = math.sqrt(target['x']**2 + target['z']**2)
            if dist < 10 and not target['detected']:
                target['detected'] = True
                self.detection_active = True
            
            # Update detection progress
            if self.detection_active:
                self.detection_progress = min(1.0, self.detection_progress + dt * 0.5)
            
            # Remove if too close or detection complete
            if dist < 2 or (self.detection_progress >= 1.0 and self.time % 5 < dt):
                self.target_aircraft = None
                self.detection_active = False
                self.detection_progress = 0
                self.target_timer = 3.0
    
    def draw(self, surface):
        """Draw everything"""
        # Background
        self.draw_gradient_background(surface)
        
        # Ground grid
        self.draw_ground_grid(surface)
        
        # Target (if behind vehicle)
        if self.target_aircraft and self.target_aircraft['z'] < 0:
            self.draw_target_aircraft(surface)
        
        # Vehicle components
        self.draw_vehicle_body(surface)
        self.draw_command_center(surface)
        self.draw_lens_system(surface)
        self.draw_processor_unit(surface)
        self.draw_quantum_array(surface)
        
        # Target (if in front)
        if self.target_aircraft and self.target_aircraft['z'] >= 0:
            self.draw_target_aircraft(surface)
        
        # Detection beam
        self.draw_detection_beam(surface)
        
        # Particles
        for p in self.particles:
            p.draw(surface)
        
        # HUD
        self.draw_hud(surface)


def main():
    clock = pygame.time.Clock()
    qemws = QEMWSUltimate()
    running = True
    
    print("\n" + "="*70)
    print("   QEMWS ULTIMATE 3D VISUALIZATION")
    print("   Quantum Electromagnetic Metamaterial Warfare System")
    print("="*70)
    print("\n   Controls:")
    print("   ← →     : Rotate view")
    print("   ↑ ↓     : Tilt view")
    print("   SPACE   : Toggle auto-rotate")
    print("   T       : Spawn new target aircraft")
    print("   1-4     : Preset views")
    print("   ESC     : Exit")
    print("="*70 + "\n")
    
    while running:
        dt = clock.tick(60) / 1000.0
        
        for event in pygame.event.get():
            if event.type == QUIT:
                running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    running = False
                elif event.key == K_SPACE:
                    qemws.camera.auto_rotate = not qemws.camera.auto_rotate
                elif event.key == K_t:
                    qemws.spawn_target()
                elif event.key == K_1:
                    qemws.camera.target_angle_h = 0
                    qemws.camera.angle_v = 20
                    qemws.camera.auto_rotate = False
                elif event.key == K_2:
                    qemws.camera.target_angle_h = 90
                    qemws.camera.angle_v = 20
                    qemws.camera.auto_rotate = False
                elif event.key == K_3:
                    qemws.camera.target_angle_h = 45
                    qemws.camera.angle_v = 60
                    qemws.camera.auto_rotate = False
                elif event.key == K_4:
                    qemws.camera.target_angle_h = 25
                    qemws.camera.angle_v = 20
                    qemws.camera.auto_rotate = True
        
        # Continuous input
        keys = pygame.key.get_pressed()
        if keys[K_LEFT]:
            qemws.camera.target_angle_h -= 80 * dt
            qemws.camera.auto_rotate = False
        if keys[K_RIGHT]:
            qemws.camera.target_angle_h += 80 * dt
            qemws.camera.auto_rotate = False
        if keys[K_UP]:
            qemws.camera.angle_v = min(75, qemws.camera.angle_v + 50 * dt)
        if keys[K_DOWN]:
            qemws.camera.angle_v = max(5, qemws.camera.angle_v - 50 * dt)
        
        # Update
        qemws.update(dt)
        
        # Draw
        qemws.draw(screen)
        
        pygame.display.flip()
    
    pygame.quit()


if __name__ == "__main__":
    main()
