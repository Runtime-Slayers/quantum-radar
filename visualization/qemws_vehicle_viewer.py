"""
QEMWS Vehicle 3D Viewer
=======================
Interactive 3D view of the complete QEMWS system vehicle.

Controls:
- Left/Right Arrow: Rotate view
- Up/Down Arrow: Tilt view
- +/-: Zoom in/out
- SPACE: Toggle auto-rotate
- 1-5: Different view angles
- ESC: Exit
"""

import pygame
from pygame.locals import *
import math
import sys

# Initialize
pygame.init()

# Screen setup
WIDTH, HEIGHT = 1400, 900
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("QEMWS - Quantum Electromagnetic Metamaterial Warfare System | 3D Vehicle View")

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
DARK_BLUE = (10, 20, 40)
METAL_DARK = (60, 65, 70)
METAL_LIGHT = (100, 105, 110)
ARMY_GREEN = (55, 75, 55)
ARMY_GREEN_LIGHT = (75, 95, 75)
WHEEL_BLACK = (30, 30, 35)
GLASS_BLUE = (100, 150, 180, 180)
QUANTUM_CYAN = (0, 220, 255)
QUANTUM_GLOW = (0, 255, 255)
LENS_PURPLE = (150, 50, 200)
DETECTOR_GREEN = (0, 255, 100)
SCREEN_BLUE = (0, 150, 255)
LED_GREEN = (0, 255, 0)
LED_YELLOW = (255, 200, 0)
CABLE_GRAY = (80, 80, 90)


class Camera:
    def __init__(self):
        self.distance = 25
        self.angle_h = 30  # Horizontal angle (degrees)
        self.angle_v = 25  # Vertical angle (degrees)
        self.auto_rotate = True
        self.center_x = WIDTH // 2
        self.center_y = HEIGHT // 2 + 50
        self.scale = 35
    
    def project(self, x, y, z):
        """Project 3D point to 2D screen coordinates"""
        # Apply rotation
        rad_h = math.radians(self.angle_h)
        rad_v = math.radians(self.angle_v)
        
        # Rotate around Y axis (horizontal)
        x1 = x * math.cos(rad_h) - z * math.sin(rad_h)
        z1 = x * math.sin(rad_h) + z * math.cos(rad_h)
        y1 = y
        
        # Rotate around X axis (vertical)
        y2 = y1 * math.cos(rad_v) - z1 * math.sin(rad_v)
        z2 = y1 * math.sin(rad_v) + z1 * math.cos(rad_v)
        x2 = x1
        
        # Perspective projection
        factor = self.distance / (self.distance + z2)
        screen_x = self.center_x + x2 * self.scale * factor
        screen_y = self.center_y - y2 * self.scale * factor
        
        return int(screen_x), int(screen_y), z2


class QEMWSVehicle:
    """Complete QEMWS vehicle model"""
    
    def __init__(self):
        self.camera = Camera()
        self.time = 0
        self.quantum_pulse = 0
    
    def draw_box(self, surface, x, y, z, w, h, d, color, darker_color=None):
        """Draw a 3D box"""
        if darker_color is None:
            r, g, b = color
            darker_color = (max(0, r-30), max(0, g-30), max(0, b-30))
        
        # 8 vertices
        vertices = [
            (x - w/2, y - h/2, z - d/2),
            (x + w/2, y - h/2, z - d/2),
            (x + w/2, y + h/2, z - d/2),
            (x - w/2, y + h/2, z - d/2),
            (x - w/2, y - h/2, z + d/2),
            (x + w/2, y - h/2, z + d/2),
            (x + w/2, y + h/2, z + d/2),
            (x - w/2, y + h/2, z + d/2),
        ]
        
        # Project all vertices
        projected = [self.camera.project(*v) for v in vertices]
        
        # Define faces (indices)
        faces = [
            ([0, 1, 2, 3], color),      # front
            ([5, 4, 7, 6], darker_color),  # back
            ([4, 0, 3, 7], darker_color),  # left
            ([1, 5, 6, 2], color),      # right
            ([3, 2, 6, 7], color),      # top
            ([4, 5, 1, 0], darker_color),  # bottom
        ]
        
        # Sort faces by average Z
        face_data = []
        for indices, face_color in faces:
            avg_z = sum(projected[i][2] for i in indices) / 4
            points = [(projected[i][0], projected[i][1]) for i in indices]
            face_data.append((avg_z, points, face_color))
        
        face_data.sort(key=lambda x: x[0], reverse=True)
        
        for _, points, face_color in face_data:
            pygame.draw.polygon(surface, face_color, points)
            pygame.draw.polygon(surface, (40, 40, 45), points, 1)
    
    def draw_cylinder(self, surface, x, y, z, radius, height, color, segments=16, horizontal=False):
        """Draw a cylinder"""
        points_bottom = []
        points_top = []
        
        for i in range(segments):
            angle = 2 * math.pi * i / segments
            if horizontal:
                # Cylinder along Z axis
                dx = radius * math.cos(angle)
                dy = radius * math.sin(angle)
                bx, by, bz = x + dx, y + dy, z - height/2
                tx, ty, tz = x + dx, y + dy, z + height/2
            else:
                # Cylinder along Y axis
                dx = radius * math.cos(angle)
                dz = radius * math.sin(angle)
                bx, by, bz = x + dx, y - height/2, z + dz
                tx, ty, tz = x + dx, y + height/2, z + dz
            
            points_bottom.append(self.camera.project(bx, by, bz))
            points_top.append(self.camera.project(tx, ty, tz))
        
        # Draw side faces
        r, g, b = color
        dark_color = (max(0, r-30), max(0, g-30), max(0, b-30))
        
        for i in range(segments):
            ni = (i + 1) % segments
            quad = [
                (points_bottom[i][0], points_bottom[i][1]),
                (points_bottom[ni][0], points_bottom[ni][1]),
                (points_top[ni][0], points_top[ni][1]),
                (points_top[i][0], points_top[i][1]),
            ]
            # Shade based on angle
            shade = int(20 * math.cos(2 * math.pi * i / segments))
            face_color = (min(255, max(0, r + shade)), 
                         min(255, max(0, g + shade)), 
                         min(255, max(0, b + shade)))
            pygame.draw.polygon(surface, face_color, quad)
        
        # Draw top cap
        top_2d = [(p[0], p[1]) for p in points_top]
        avg_z = sum(p[2] for p in points_top) / segments
        if avg_z < 0:  # Only draw if facing camera
            pygame.draw.polygon(surface, color, top_2d)
    
    def draw_wheel(self, surface, x, y, z):
        """Draw a wheel"""
        # Outer tire
        self.draw_cylinder(surface, x, y, z, 0.65, 0.5, WHEEL_BLACK, segments=24, horizontal=True)
        # Hub
        self.draw_cylinder(surface, x, y, z, 0.3, 0.55, METAL_LIGHT, segments=16, horizontal=True)
        # Center cap
        cx, cy, _ = self.camera.project(x, y, z)
        pygame.draw.circle(surface, METAL_DARK, (cx, cy), 8)
    
    def draw_dish(self, surface, x, y, z, radius, depth, color):
        """Draw a parabolic dish"""
        rings = 8
        segments = 24
        
        for r in range(rings, 0, -1):
            ring_radius = radius * r / rings
            ring_y = y + depth * (1 - (r/rings)**2)
            
            points = []
            for s in range(segments):
                angle = 2 * math.pi * s / segments
                px = x + ring_radius * math.cos(angle)
                pz = z + ring_radius * math.sin(angle)
                points.append(self.camera.project(px, ring_y, pz))
            
            # Draw ring
            points_2d = [(p[0], p[1]) for p in points]
            shade = int(40 * r / rings)
            r_c, g_c, b_c = color
            ring_color = (min(255, r_c + shade), min(255, g_c + shade), min(255, b_c + shade))
            pygame.draw.polygon(surface, ring_color, points_2d)
    
    def draw_mobile_platform(self, surface):
        """Draw the 8x8 vehicle platform"""
        # Main chassis
        self.draw_box(surface, 0, 1.2, 0, 14.0, 2.0, 3.2, ARMY_GREEN, ARMY_GREEN_LIGHT)
        
        # Side armor panels
        self.draw_box(surface, 0, 2.2, 1.9, 12.6, 0.3, 0.5, ARMY_GREEN_LIGHT)
        self.draw_box(surface, 0, 2.2, -1.9, 12.6, 0.3, 0.5, ARMY_GREEN_LIGHT)
        
        # Cab section
        self.draw_box(surface, -5.5, 2.5, 0, 3.0, 1.8, 3.0, ARMY_GREEN)
        
        # Windshield
        self.draw_box(surface, -6.7, 2.7, 0, 0.15, 1.0, 2.2, GLASS_BLUE[:3])
        
        # 8 Wheels
        wheel_positions = [
            (-5.0, 0.65, 1.9), (-5.0, 0.65, -1.9),
            (-2.0, 0.65, 1.9), (-2.0, 0.65, -1.9),
            (2.0, 0.65, 1.9), (2.0, 0.65, -1.9),
            (5.0, 0.65, 1.9), (5.0, 0.65, -1.9),
        ]
        for wx, wy, wz in wheel_positions:
            self.draw_wheel(surface, wx, wy, wz)
    
    def draw_quantum_array(self, surface):
        """Draw the Quantum Photon Emitter Array"""
        array_x = 2.5
        
        # Tower base
        self.draw_box(surface, array_x, 2.8, 0, 1.0, 1.2, 1.0, METAL_DARK)
        
        # Main tower
        self.draw_cylinder(surface, array_x, 4.5, 0, 0.6, 3.0, METAL_LIGHT, segments=20)
        
        # Crystal housing
        self.draw_cylinder(surface, array_x, 6.2, 0, 0.8, 0.6, METAL_DARK, segments=20)
        
        # Quantum emission rings (GLOWING!)
        pulse = math.sin(self.quantum_pulse) * 0.5 + 0.5
        glow_intensity = int(155 + 100 * pulse)
        
        ring_heights = [6.8, 7.1, 7.4]
        ring_radii = [1.0, 0.75, 0.5]
        
        for h, r in zip(ring_heights, ring_radii):
            cx, cy, _ = self.camera.project(array_x, h, 0)
            glow_color = (0, glow_intensity, 255)
            
            # Ellipse for ring (perspective)
            factor = self.camera.distance / (self.camera.distance + 0)
            rx = int(r * self.camera.scale * factor)
            ry = int(rx * 0.3)  # Flatten for perspective
            
            # Glow effect
            for i in range(3):
                pygame.draw.ellipse(surface, (0, glow_intensity//2, 200, 100), 
                                   (cx - rx - i*2, cy - ry - i, rx*2 + i*4, ry*2 + i*2), 2)
            pygame.draw.ellipse(surface, glow_color, (cx - rx, cy - ry, rx*2, ry*2), 3)
        
        # Quantum core (bright glow!)
        core_x, core_y, _ = self.camera.project(array_x, 7.8, 0)
        
        # Outer glow
        for i in range(5, 0, -1):
            alpha = 50 + i * 20
            glow_r = 15 + i * 8
            pygame.draw.circle(surface, (0, glow_intensity, 255), (core_x, core_y), glow_r)
        
        # Core
        pygame.draw.circle(surface, QUANTUM_GLOW, (core_x, core_y), 12)
        pygame.draw.circle(surface, WHITE, (core_x, core_y), 6)
        
        # Photon beams (animated)
        if pulse > 0.7:
            for angle in range(0, 360, 45):
                rad = math.radians(angle)
                length = 2.0 + pulse * 1.5
                end_x = array_x + length * math.cos(rad)
                end_y = 7.8 + length * 0.5 * math.sin(rad) * 0.3
                end_z = length * math.sin(rad)
                
                ex, ey, _ = self.camera.project(end_x, end_y, end_z)
                pygame.draw.line(surface, (0, 200, 255, 150), (core_x, core_y), (ex, ey), 1)
    
    def draw_metamaterial_lens(self, surface):
        """Draw the Metamaterial Lens Capture System"""
        lens_x = -2.5
        lens_y = 5.5
        
        # Mount base
        self.draw_cylinder(surface, lens_x, 3.5, 0, 0.5, 2.5, METAL_LIGHT, segments=16)
        
        # Main dish
        self.draw_dish(surface, lens_x, lens_y, 0, 2.5, 0.8, METAL_LIGHT)
        
        # Secondary dish
        self.draw_dish(surface, lens_x, lens_y + 0.8, 0, 0.8, 0.3, METAL_DARK)
        
        # Metamaterial lens rings (purple glow)
        cx, cy, _ = self.camera.project(lens_x, lens_y + 0.4, 0)
        
        for i in range(5):
            r = 8 + i * 12
            pygame.draw.circle(surface, LENS_PURPLE, (cx, cy), r, 2)
        
        # Detector array (green glow)
        pygame.draw.circle(surface, DETECTOR_GREEN, (cx, cy), 10)
        pygame.draw.circle(surface, (150, 255, 200), (cx, cy), 5)
    
    def draw_shape_processor(self, surface):
        """Draw the Shape Processor unit"""
        proc_x = 5.5
        
        # Cabinet
        self.draw_box(surface, proc_x, 3.5, 0, 1.8, 1.2, 1.5, METAL_DARK)
        
        # Cooling unit
        self.draw_box(surface, proc_x, 4.3, 0, 1.6, 0.25, 1.3, METAL_LIGHT)
        
        # Display screen (showing aircraft shape!)
        screen_x, screen_y, _ = self.camera.project(proc_x, 3.8, 0.8)
        
        # Screen background
        pygame.draw.rect(surface, (0, 30, 60), (screen_x - 25, screen_y - 20, 50, 35))
        pygame.draw.rect(surface, SCREEN_BLUE, (screen_x - 25, screen_y - 20, 50, 35), 2)
        
        # Aircraft shape on screen (the KEY innovation!)
        aircraft_points = [
            (screen_x - 10, screen_y + 5),
            (screen_x, screen_y - 12),
            (screen_x + 10, screen_y + 5),
            (screen_x + 3, screen_y + 5),
            (screen_x, screen_y + 10),
            (screen_x - 3, screen_y + 5),
        ]
        pygame.draw.polygon(surface, QUANTUM_CYAN, aircraft_points)
        pygame.draw.polygon(surface, WHITE, aircraft_points, 1)
    
    def draw_defensenet_command(self, surface):
        """Draw the DefenseNet AI Command Center"""
        cmd_x = -5.5
        
        # Main housing
        self.draw_box(surface, cmd_x, 3.5, 0, 3.5, 1.8, 2.5, ARMY_GREEN)
        
        # Antenna mast
        self.draw_cylinder(surface, cmd_x + 1.2, 5.5, 0.8, 0.1, 2.0, METAL_LIGHT, segments=8)
        
        # Antenna dish
        self.draw_dish(surface, cmd_x + 1.2, 6.6, 0.8, 0.35, 0.12, METAL_LIGHT)
        
        # Whip antenna
        self.draw_cylinder(surface, cmd_x + 0.5, 5.2, 0.8, 0.05, 1.5, METAL_DARK, segments=6)
        
        # Status lights (DefenseNet AI status)
        light_x, light_y, _ = self.camera.project(cmd_x - 1.5, 4.0, 1.3)
        
        colors = [LED_GREEN, LED_GREEN, LED_GREEN, LED_YELLOW, (255, 150, 0), (255, 50, 50)]
        for i, color in enumerate(colors):
            lx = light_x + i * 12
            pygame.draw.circle(surface, color, (lx, light_y), 4)
            # Glow
            pygame.draw.circle(surface, color, (lx, light_y), 7, 1)
    
    def draw_auxiliary(self, surface):
        """Draw auxiliary systems"""
        # Stabilizer legs
        stab_positions = [(-6, 0.3, 1.9), (-6, 0.3, -1.9), (6, 0.3, 1.9), (6, 0.3, -1.9)]
        for sx, sy, sz in stab_positions:
            self.draw_box(surface, sx, sy, sz, 0.3, 0.5, 0.3, METAL_DARK)
            # Foot pad
            self.draw_cylinder(surface, sx, 0.05, sz, 0.35, 0.08, METAL_LIGHT, segments=12)
        
        # Generator
        self.draw_box(surface, 0, 2.8, 1.3, 1.2, 0.6, 1.0, ARMY_GREEN_LIGHT)
        
        # Cables
        cable_points = [
            ((2.5, 3.0, 0.3), (5.5, 3.0, 0.3)),  # Array to processor
            ((-2.5, 4.0, 0.3), (5.5, 3.5, 0.3)),  # Lens to processor
        ]
        for start, end in cable_points:
            sx, sy, _ = self.camera.project(*start)
            ex, ey, _ = self.camera.project(*end)
            pygame.draw.line(surface, CABLE_GRAY, (sx, sy), (ex, ey), 2)
    
    def draw_labels(self, surface):
        """Draw component labels"""
        font = pygame.font.Font(None, 24)
        small_font = pygame.font.Font(None, 18)
        
        labels = [
            ((2.5, 9.0, 0), "QUANTUM PHOTON", QUANTUM_CYAN),
            ((2.5, 8.5, 0), "EMITTER ARRAY", QUANTUM_CYAN),
            ((-2.5, 7.5, 0), "DIAMOND-NV WR-90", LENS_PURPLE),
            ((-2.5, 7.0, 0), "QTNSD CAVITY", LENS_PURPLE),
            ((5.5, 5.5, 0), "SHAPE PROCESSOR", SCREEN_BLUE),
            ((-5.5, 5.5, 0), "DEFENSENET AI", LED_GREEN),
            ((-5.5, 5.0, 0), "COMMAND CENTER", LED_GREEN),
        ]
        
        for pos, text, color in labels:
            x, y, _ = self.camera.project(*pos)
            text_surf = small_font.render(text, True, color)
            rect = text_surf.get_rect(center=(x, y))
            surface.blit(text_surf, rect)
    
    def draw_ground(self, surface):
        """Draw ground plane"""
        ground_points = []
        for gx in range(-15, 16, 3):
            for gz in range(-8, 9, 3):
                px, py, pz = self.camera.project(gx, 0, gz)
                ground_points.append((px, py))
        
        # Grid lines
        for gx in range(-15, 16, 3):
            start = self.camera.project(gx, 0, -8)
            end = self.camera.project(gx, 0, 8)
            pygame.draw.line(surface, (30, 40, 50), (start[0], start[1]), (end[0], end[1]), 1)
        
        for gz in range(-8, 9, 3):
            start = self.camera.project(-15, 0, gz)
            end = self.camera.project(15, 0, gz)
            pygame.draw.line(surface, (30, 40, 50), (start[0], start[1]), (end[0], end[1]), 1)
    
    def draw(self, surface):
        """Draw complete vehicle"""
        # Clear with gradient background
        for y in range(HEIGHT):
            ratio = y / HEIGHT
            r = int(10 + 20 * ratio)
            g = int(20 + 30 * ratio)
            b = int(40 + 40 * ratio)
            pygame.draw.line(surface, (r, g, b), (0, y), (WIDTH, y))
        
        # Ground
        self.draw_ground(surface)
        
        # Draw components (back to front based on camera angle)
        self.draw_mobile_platform(surface)
        self.draw_auxiliary(surface)
        self.draw_defensenet_command(surface)
        self.draw_metamaterial_lens(surface)
        self.draw_shape_processor(surface)
        self.draw_quantum_array(surface)
        self.draw_labels(surface)
    
    def draw_ui(self, surface):
        """Draw UI elements"""
        font = pygame.font.Font(None, 36)
        small_font = pygame.font.Font(None, 24)
        tiny_font = pygame.font.Font(None, 20)
        
        # Title
        title = font.render("QEMWS - QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM", True, QUANTUM_CYAN)
        surface.blit(title, (WIDTH//2 - title.get_width()//2, 20))
        
        subtitle = small_font.render("Revolutionary Shape-Detection Defense Technology", True, (150, 180, 200))
        surface.blit(subtitle, (WIDTH//2 - subtitle.get_width()//2, 55))
        
        # Key innovation box
        pygame.draw.rect(surface, (20, 30, 50), (20, 100, 320, 120), border_radius=10)
        pygame.draw.rect(surface, QUANTUM_CYAN, (20, 100, 320, 120), 2, border_radius=10)
        
        inno_title = small_font.render("KEY INNOVATION", True, QUANTUM_CYAN)
        surface.blit(inno_title, (30, 110))
        
        innovations = [
            "• Zero return -> observer-effect collapse",
            "• Captures ACTUAL SHAPE (not blip)",
            "• DefenseNet AI predicts strategy",
            "• Works on stealth aircraft",
        ]
        for i, text in enumerate(innovations):
            line = tiny_font.render(text, True, (200, 220, 240))
            surface.blit(line, (30, 135 + i * 20))
        
        # Specs box
        pygame.draw.rect(surface, (20, 30, 50), (WIDTH - 340, 100, 320, 120), border_radius=10)
        pygame.draw.rect(surface, LED_GREEN, (WIDTH - 340, 100, 320, 120), 2, border_radius=10)
        
        spec_title = small_font.render("SPECIFICATIONS", True, LED_GREEN)
        surface.blit(spec_title, (WIDTH - 330, 110))
        
        specs = [
            "• Ref: 50 km X-band (P^1/4 scaling)",
            "• Shape Resolution: Sub-meter",
            "• DefenseNet Accuracy: 91-95%",
            "• Platform: 8x8 Mobile TEL",
        ]
        for i, text in enumerate(specs):
            line = tiny_font.render(text, True, (200, 220, 240))
            surface.blit(line, (WIDTH - 330, 135 + i * 20))
        
        # Controls
        controls = [
            "Controls:",
            "← → Rotate | ↑ ↓ Tilt | +/- Zoom",
            "SPACE: Auto-rotate | 1-5: Preset views",
            "ESC: Exit",
        ]
        y = HEIGHT - 80
        for text in controls:
            line = tiny_font.render(text, True, (120, 140, 160))
            surface.blit(line, (20, y))
            y += 18
        
        # Status
        status = f"View: H={self.camera.angle_h:.0f}° V={self.camera.angle_v:.0f}° | Auto: {'ON' if self.camera.auto_rotate else 'OFF'}"
        status_text = tiny_font.render(status, True, (100, 120, 140))
        surface.blit(status_text, (WIDTH - 300, HEIGHT - 30))
    
    def update(self, dt):
        """Update animation"""
        self.time += dt
        self.quantum_pulse += dt * 3
        
        if self.camera.auto_rotate:
            self.camera.angle_h += dt * 15


def main():
    clock = pygame.time.Clock()
    vehicle = QEMWSVehicle()
    running = True
    
    print("\n" + "="*60)
    print("  QEMWS 3D VEHICLE VIEWER")
    print("="*60)
    print("\n  Controls:")
    print("  ← → : Rotate view")
    print("  ↑ ↓ : Tilt view")
    print("  +/- : Zoom")
    print("  SPACE : Toggle auto-rotate")
    print("  1-5 : Preset views")
    print("  ESC : Exit")
    print("="*60 + "\n")
    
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
                elif event.key == K_1:  # Front view
                    vehicle.camera.angle_h = 0
                    vehicle.camera.angle_v = 20
                    vehicle.camera.auto_rotate = False
                elif event.key == K_2:  # Side view
                    vehicle.camera.angle_h = 90
                    vehicle.camera.angle_v = 20
                    vehicle.camera.auto_rotate = False
                elif event.key == K_3:  # Rear view
                    vehicle.camera.angle_h = 180
                    vehicle.camera.angle_v = 20
                    vehicle.camera.auto_rotate = False
                elif event.key == K_4:  # Top-down view
                    vehicle.camera.angle_h = 45
                    vehicle.camera.angle_v = 70
                    vehicle.camera.auto_rotate = False
                elif event.key == K_5:  # Isometric view
                    vehicle.camera.angle_h = 30
                    vehicle.camera.angle_v = 25
                    vehicle.camera.auto_rotate = True
                elif event.key in (K_PLUS, K_EQUALS):
                    vehicle.camera.scale = min(60, vehicle.camera.scale + 2)
                elif event.key == K_MINUS:
                    vehicle.camera.scale = max(15, vehicle.camera.scale - 2)
        
        # Continuous key handling
        keys = pygame.key.get_pressed()
        if keys[K_LEFT]:
            vehicle.camera.angle_h -= 60 * dt
            vehicle.camera.auto_rotate = False
        if keys[K_RIGHT]:
            vehicle.camera.angle_h += 60 * dt
            vehicle.camera.auto_rotate = False
        if keys[K_UP]:
            vehicle.camera.angle_v = min(80, vehicle.camera.angle_v + 40 * dt)
        if keys[K_DOWN]:
            vehicle.camera.angle_v = max(-10, vehicle.camera.angle_v - 40 * dt)
        
        # Update
        vehicle.update(dt)
        
        # Draw
        vehicle.draw(screen)
        vehicle.draw_ui(screen)
        
        pygame.display.flip()
    
    pygame.quit()


if __name__ == "__main__":
    main()
