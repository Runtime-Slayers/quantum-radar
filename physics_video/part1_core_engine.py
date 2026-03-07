"""
QEMWS PHYSICS VISUALIZATION ENGINE - PART 1
============================================

DRAMATIC SCIENCE VISUALIZATION
Like 3Blue1Brown / Kurzgesagt / Medical Animations

This creates frame-by-frame renders for video export.
NO HALLUCINATION - Every visual is backed by real physics.

Author: QEMWS Research Team
"""

import numpy as np
import pygame
from pygame import gfxdraw
import math
import os
from dataclasses import dataclass
from typing import List, Tuple, Optional
import colorsys

# Create output directory
os.makedirs("physics_video/frames", exist_ok=True)

# ═══════════════════════════════════════════════════════════════════
# CONSTANTS - REAL PHYSICS VALUES
# ═══════════════════════════════════════════════════════════════════

# Planck's constant (J·s)
H_PLANCK = 6.62607015e-34

# Speed of light (m/s)
C_LIGHT = 299792458

# Electron mass (kg)
M_ELECTRON = 9.10938e-31

# Elementary charge (C)
E_CHARGE = 1.602176634e-19

# ═══════════════════════════════════════════════════════════════════
# COLOR SCHEMES - CINEMATIC PALETTE
# ═══════════════════════════════════════════════════════════════════

class Colors:
    """Cinematic color palette for physics visualization"""
    # Background - Deep space
    VOID = (5, 5, 15)
    DEEP_SPACE = (10, 15, 30)
    
    # Quantum colors
    PHOTON_BLUE = (0, 200, 255)
    PHOTON_GLOW = (100, 220, 255)
    QUANTUM_PURPLE = (180, 100, 255)
    ENTANGLE_PINK = (255, 100, 200)
    
    # Energy colors
    HIGH_ENERGY = (255, 100, 100)
    MID_ENERGY = (255, 200, 100)
    LOW_ENERGY = (100, 255, 100)
    
    # Metal/Material
    METAL_SILVER = (200, 200, 220)
    METAL_GLOW = (255, 255, 255)
    STEALTH_BLACK = (20, 20, 25)
    
    # Water
    WATER_SURFACE = (30, 100, 150)
    WATER_DEEP = (10, 40, 80)
    WATER_LIGHT = (50, 150, 200)
    
    # UI
    TEXT_WHITE = (255, 255, 255)
    TEXT_GLOW = (200, 230, 255)
    FORMULA_YELLOW = (255, 220, 100)
    
    # Radar
    RADAR_GREEN = (0, 255, 100)
    RADAR_FAIL = (255, 50, 50)

# ═══════════════════════════════════════════════════════════════════
# PARTICLE SYSTEM - For dramatic effects
# ═══════════════════════════════════════════════════════════════════

@dataclass
class Particle:
    """Single particle for visual effects"""
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: Tuple[int, int, int]
    size: float
    particle_type: str  # "photon", "wave", "glow", "spark"


class ParticleSystem:
    """Dramatic particle effects"""
    
    def __init__(self, max_particles: int = 1000):
        self.particles: List[Particle] = []
        self.max_particles = max_particles
    
    def emit_photon(self, x: float, y: float, angle: float, speed: float = 5):
        """Emit a photon particle with glow trail"""
        if len(self.particles) >= self.max_particles:
            return
            
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed
        
        # Main photon
        self.particles.append(Particle(
            x=x, y=y, vx=vx, vy=vy,
            life=100, max_life=100,
            color=Colors.PHOTON_BLUE,
            size=4, particle_type="photon"
        ))
        
        # Glow trail
        for i in range(3):
            self.particles.append(Particle(
                x=x - vx * i * 0.3, y=y - vy * i * 0.3,
                vx=vx * 0.9, vy=vy * 0.9,
                life=50 - i * 10, max_life=50,
                color=Colors.PHOTON_GLOW,
                size=3 - i * 0.5, particle_type="glow"
            ))
    
    def emit_wave(self, cx: float, cy: float, radius: float, num_points: int = 20):
        """Emit an expanding wave ring"""
        for i in range(num_points):
            angle = (2 * math.pi * i) / num_points
            x = cx + radius * math.cos(angle)
            y = cy + radius * math.sin(angle)
            vx = math.cos(angle) * 2
            vy = math.sin(angle) * 2
            
            self.particles.append(Particle(
                x=x, y=y, vx=vx, vy=vy,
                life=60, max_life=60,
                color=Colors.QUANTUM_PURPLE,
                size=2, particle_type="wave"
            ))
    
    def emit_spark(self, x: float, y: float, color: Tuple[int, int, int], count: int = 10):
        """Emit sparks on metal collision"""
        for _ in range(count):
            angle = np.random.uniform(0, 2 * math.pi)
            speed = np.random.uniform(2, 8)
            
            self.particles.append(Particle(
                x=x, y=y,
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                life=30, max_life=30,
                color=color,
                size=np.random.uniform(1, 3),
                particle_type="spark"
            ))
    
    def update(self):
        """Update all particles"""
        for p in self.particles[:]:
            p.x += p.vx
            p.y += p.vy
            p.life -= 1
            
            # Gravity for sparks
            if p.particle_type == "spark":
                p.vy += 0.2
            
            # Remove dead particles
            if p.life <= 0:
                self.particles.remove(p)
    
    def draw(self, surface: pygame.Surface):
        """Draw all particles with glow effects"""
        for p in self.particles:
            alpha = int(255 * (p.life / p.max_life))
            size = int(p.size * (p.life / p.max_life))
            
            if size < 1:
                continue
            
            # Draw glow
            if p.particle_type in ["photon", "glow"]:
                glow_size = size * 3
                glow_surf = pygame.Surface((glow_size * 2, glow_size * 2), pygame.SRCALPHA)
                glow_color = (*p.color, int(alpha * 0.3))
                pygame.draw.circle(glow_surf, glow_color, (glow_size, glow_size), glow_size)
                surface.blit(glow_surf, (int(p.x - glow_size), int(p.y - glow_size)))
            
            # Draw particle
            color_with_alpha = (*p.color, alpha)
            if size > 0:
                try:
                    gfxdraw.filled_circle(surface, int(p.x), int(p.y), size, color_with_alpha)
                except:
                    pygame.draw.circle(surface, p.color, (int(p.x), int(p.y)), size)


# ═══════════════════════════════════════════════════════════════════
# PHYSICS FORMULAS - Display with dramatic animation
# ═══════════════════════════════════════════════════════════════════

class FormulaRenderer:
    """Render physics formulas with dramatic reveal"""
    
    def __init__(self, font_large: pygame.font.Font, font_small: pygame.font.Font):
        self.font_large = font_large
        self.font_small = font_small
    
    def draw_formula(
        self, 
        surface: pygame.Surface, 
        formula: str,
        x: int, y: int,
        progress: float = 1.0,  # 0 to 1 for reveal animation
        color: Tuple[int, int, int] = Colors.FORMULA_YELLOW,
        glow: bool = True
    ):
        """Draw a formula with gradual reveal and glow"""
        # Calculate visible characters
        visible_chars = int(len(formula) * progress)
        visible_text = formula[:visible_chars]
        
        if not visible_text:
            return
        
        # Render text
        text_surf = self.font_large.render(visible_text, True, color)
        
        # Draw glow behind
        if glow:
            glow_surf = self.font_large.render(visible_text, True, Colors.TEXT_GLOW)
            for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
                glow_surf.set_alpha(50)
                surface.blit(glow_surf, (x + dx, y + dy))
        
        surface.blit(text_surf, (x, y))
    
    def draw_explanation(
        self,
        surface: pygame.Surface,
        lines: List[str],
        x: int, y: int,
        progress: float = 1.0
    ):
        """Draw explanation text with reveal"""
        for i, line in enumerate(lines):
            line_progress = max(0, min(1, progress * len(lines) - i))
            if line_progress <= 0:
                continue
            
            visible_chars = int(len(line) * line_progress)
            visible_text = line[:visible_chars]
            
            text_surf = self.font_small.render(visible_text, True, Colors.TEXT_WHITE)
            surface.blit(text_surf, (x, y + i * 30))


# ═══════════════════════════════════════════════════════════════════
# WAVEFORM VISUALIZER - For electromagnetic waves
# ═══════════════════════════════════════════════════════════════════

class WaveVisualizer:
    """Visualize electromagnetic waves"""
    
    @staticmethod
    def draw_em_wave(
        surface: pygame.Surface,
        start_x: int, start_y: int,
        length: int,
        wavelength: float,  # in pixels
        amplitude: float,
        phase: float,
        color_e: Tuple[int, int, int] = Colors.PHOTON_BLUE,
        color_m: Tuple[int, int, int] = Colors.HIGH_ENERGY
    ):
        """
        Draw electromagnetic wave showing E and B fields
        
        REAL PHYSICS:
        - E field oscillates in one plane
        - B field oscillates perpendicular
        - Both are perpendicular to propagation
        """
        points_e = []
        points_m = []
        
        for x in range(length):
            # Electric field (vertical oscillation)
            y_e = amplitude * math.sin(2 * math.pi * x / wavelength + phase)
            points_e.append((start_x + x, start_y + y_e))
            
            # Magnetic field (horizontal oscillation, perpendicular)
            # Shown as depth using perspective
            z_m = amplitude * math.sin(2 * math.pi * x / wavelength + phase)
            # Project to 2D with perspective
            y_m = z_m * 0.3  # Flatten for visualization
            points_m.append((start_x + x, start_y + y_m + amplitude * 1.5))
        
        # Draw magnetic field (behind)
        if len(points_m) > 1:
            pygame.draw.lines(surface, color_m, False, points_m, 2)
        
        # Draw electric field (front)
        if len(points_e) > 1:
            pygame.draw.lines(surface, color_e, False, points_e, 3)
        
        # Draw propagation arrow
        arrow_x = start_x + length + 20
        pygame.draw.line(surface, Colors.TEXT_WHITE, 
                        (start_x + length, start_y),
                        (arrow_x, start_y), 2)
        # Arrow head
        pygame.draw.polygon(surface, Colors.TEXT_WHITE, [
            (arrow_x, start_y),
            (arrow_x - 10, start_y - 5),
            (arrow_x - 10, start_y + 5)
        ])
    
    @staticmethod
    def draw_wavelength_spectrum(
        surface: pygame.Surface,
        x: int, y: int,
        width: int, height: int,
        highlight_nm: Optional[int] = None
    ):
        """
        Draw visible light spectrum with wavelength markers
        
        REAL PHYSICS:
        - 380nm: Violet
        - 450nm: Blue
        - 495nm: Cyan
        - 570nm: Yellow
        - 590nm: Orange
        - 620nm: Red
        - 750nm: Deep Red
        """
        for i in range(width):
            wavelength = 380 + (750 - 380) * i / width  # nm
            color = WaveVisualizer.wavelength_to_rgb(wavelength)
            pygame.draw.line(surface, color, (x + i, y), (x + i, y + height))
        
        # Border
        pygame.draw.rect(surface, Colors.TEXT_WHITE, (x, y, width, height), 2)
        
        # Wavelength markers
        markers = [400, 450, 500, 550, 600, 650, 700]
        for wl in markers:
            marker_x = x + int((wl - 380) / (750 - 380) * width)
            pygame.draw.line(surface, Colors.TEXT_WHITE,
                           (marker_x, y + height),
                           (marker_x, y + height + 10), 1)
        
        # Highlight specific wavelength
        if highlight_nm:
            hl_x = x + int((highlight_nm - 380) / (750 - 380) * width)
            pygame.draw.line(surface, Colors.TEXT_WHITE,
                           (hl_x, y - 10), (hl_x, y + height + 20), 3)
    
    @staticmethod
    def wavelength_to_rgb(wavelength: float) -> Tuple[int, int, int]:
        """
        Convert wavelength (nm) to RGB color
        
        REAL PHYSICS based on CIE color matching functions
        """
        if wavelength < 380:
            return (0, 0, 0)
        elif wavelength < 440:
            r = -(wavelength - 440) / (440 - 380)
            g = 0
            b = 1
        elif wavelength < 490:
            r = 0
            g = (wavelength - 440) / (490 - 440)
            b = 1
        elif wavelength < 510:
            r = 0
            g = 1
            b = -(wavelength - 510) / (510 - 490)
        elif wavelength < 580:
            r = (wavelength - 510) / (580 - 510)
            g = 1
            b = 0
        elif wavelength < 645:
            r = 1
            g = -(wavelength - 645) / (645 - 580)
            b = 0
        elif wavelength < 750:
            r = 1
            g = 0
            b = 0
        else:
            return (0, 0, 0)
        
        # Intensity correction
        if wavelength < 420:
            factor = 0.3 + 0.7 * (wavelength - 380) / (420 - 380)
        elif wavelength > 700:
            factor = 0.3 + 0.7 * (750 - wavelength) / (750 - 700)
        else:
            factor = 1.0
        
        return (
            int(r * factor * 255),
            int(g * factor * 255),
            int(b * factor * 255)
        )


# ═══════════════════════════════════════════════════════════════════
# SCENE BASE CLASS
# ═══════════════════════════════════════════════════════════════════

class Scene:
    """Base class for visualization scenes"""
    
    def __init__(self, width: int = 1920, height: int = 1080, fps: int = 60):
        self.width = width
        self.height = height
        self.fps = fps
        self.frame = 0
        self.duration_frames = 300  # 5 seconds at 60fps
        
        pygame.init()
        self.screen = pygame.display.set_mode((width, height))
        self.clock = pygame.time.Clock()
        
        # Fonts
        pygame.font.init()
        self.font_title = pygame.font.Font(None, 72)
        self.font_large = pygame.font.Font(None, 48)
        self.font_medium = pygame.font.Font(None, 36)
        self.font_small = pygame.font.Font(None, 28)
        
        # Systems
        self.particles = ParticleSystem()
        self.formula_renderer = FormulaRenderer(self.font_large, self.font_small)
        
        # Frame export
        self.export_frames = True
        self.frame_dir = "physics_video/frames"
    
    def progress(self) -> float:
        """Scene progress from 0 to 1"""
        return self.frame / self.duration_frames
    
    def update(self):
        """Update scene state"""
        self.particles.update()
        self.frame += 1
    
    def draw(self):
        """Draw scene - override in subclass"""
        self.screen.fill(Colors.DEEP_SPACE)
    
    def draw_title(self, title: str, subtitle: str = ""):
        """Draw scene title with fade in"""
        progress = min(1, self.progress() * 3)
        alpha = int(255 * progress)
        
        title_surf = self.font_title.render(title, True, Colors.TEXT_WHITE)
        title_surf.set_alpha(alpha)
        title_rect = title_surf.get_rect(center=(self.width // 2, 60))
        self.screen.blit(title_surf, title_rect)
        
        if subtitle:
            sub_surf = self.font_medium.render(subtitle, True, Colors.TEXT_GLOW)
            sub_surf.set_alpha(alpha)
            sub_rect = sub_surf.get_rect(center=(self.width // 2, 110))
            self.screen.blit(sub_surf, sub_rect)
    
    def save_frame(self):
        """Save current frame as image"""
        if self.export_frames:
            filename = f"{self.frame_dir}/frame_{self.frame:05d}.png"
            pygame.image.save(self.screen, filename)
    
    def run(self, save_frames: bool = True):
        """Run the scene"""
        self.export_frames = save_frames
        running = True
        
        while running and self.frame < self.duration_frames:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
            
            self.update()
            self.draw()
            
            if save_frames:
                self.save_frame()
            
            pygame.display.flip()
            self.clock.tick(self.fps)
        
        pygame.quit()


# ═══════════════════════════════════════════════════════════════════
# TEST SCENE - Basic particle demo
# ═══════════════════════════════════════════════════════════════════

class TestScene(Scene):
    """Test the visualization engine"""
    
    def __init__(self):
        super().__init__(1280, 720, 60)
        self.duration_frames = 180  # 3 seconds
    
    def update(self):
        super().update()
        
        # Emit photons from center
        if self.frame % 10 == 0:
            angle = self.frame * 0.1
            self.particles.emit_photon(
                self.width // 2, self.height // 2,
                angle, speed=8
            )
        
        # Emit waves periodically
        if self.frame % 30 == 0:
            self.particles.emit_wave(
                self.width // 2, self.height // 2,
                50, 30
            )
    
    def draw(self):
        self.screen.fill(Colors.DEEP_SPACE)
        
        # Title
        self.draw_title("QEMWS PHYSICS ENGINE", "Particle System Test")
        
        # Draw particles
        self.particles.draw(self.screen)
        
        # Draw EM wave
        WaveVisualizer.draw_em_wave(
            self.screen,
            100, 400,
            400, 50, 40,
            self.frame * 0.1
        )
        
        # Draw spectrum
        WaveVisualizer.draw_wavelength_spectrum(
            self.screen,
            100, 550, 400, 30,
            highlight_nm=470  # Blue-green for underwater
        )
        
        # Draw formula
        self.formula_renderer.draw_formula(
            self.screen,
            "E = hf = hc/λ",
            700, 400,
            progress=min(1, self.progress() * 2)
        )
        
        # Explanation
        self.formula_renderer.draw_explanation(
            self.screen,
            [
                "E = Photon energy (Joules)",
                "h = Planck's constant = 6.626×10⁻³⁴ J·s",
                "f = Frequency (Hz)",
                "c = Speed of light = 299,792,458 m/s",
                "λ = Wavelength (meters)"
            ],
            700, 450,
            progress=min(1, self.progress() * 1.5)
        )
        
        # Frame counter
        frame_text = self.font_small.render(f"Frame: {self.frame}", True, Colors.TEXT_WHITE)
        self.screen.blit(frame_text, (20, self.height - 40))


if __name__ == "__main__":
    print("=" * 60)
    print("QEMWS PHYSICS VISUALIZATION ENGINE - PART 1")
    print("Core Engine Test")
    print("=" * 60)
    print()
    print("Features:")
    print("  • Particle system with glow effects")
    print("  • Electromagnetic wave visualization")
    print("  • Light spectrum display")
    print("  • Formula rendering with reveal animation")
    print()
    print("Press ESC to exit")
    print()
    
    scene = TestScene()
    scene.run(save_frames=False)  # Set True to export frames
    
    print("Engine test complete!")
