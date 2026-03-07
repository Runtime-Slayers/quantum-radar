"""
QEMWS DOCUMENTARY - CHAPTERS 3 & 4
===================================

Chapter 3: Quantum Physics Fundamentals (3 minutes)
Chapter 4: The Detection Mechanism (3 minutes)

With synchronized audio narration.
"""

import pygame
import pygame.gfxdraw
import math
import random
import os
import sys

# Add parent for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

pygame.init()
pygame.font.init()

WIDTH, HEIGHT = 1920, 1080
FPS = 60

class Colors:
    VOID = (5, 8, 15)
    DARK_BLUE = (10, 20, 45)
    GRID = (20, 35, 60)
    
    GOLD = (255, 215, 0)
    WHITE = (255, 255, 255)
    GRAY = (150, 150, 150)
    
    PHOTON_BLUE = (80, 200, 255)
    QUANTUM_PURPLE = (180, 100, 255)
    LASER_GREEN = (50, 255, 100)
    WARNING_RED = (255, 80, 60)
    ELECTRON_ORANGE = (255, 150, 50)
    
    METAL_GRAY = (100, 110, 120)

# Import audio
try:
    from audio_engine import NarrationEngine, create_full_script
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False


class DocumentaryChapter3_4:
    """
    Chapters 3-4: Quantum Physics & Detection Mechanism
    Total: 6 minutes
    """
    
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("QEMWS Documentary - Chapters 3-4")
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.font_huge = pygame.font.Font(None, 120)
        self.font_large = pygame.font.Font(None, 80)
        self.font_title = pygame.font.Font(None, 72)
        self.font_formula = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        
        self.frame = 0
        self.particles = []
        
        # Chapter 3: 0 - 10800 (3 min)
        # Chapter 4: 10800 - 21600 (3 min)
        self.total_frames = 21600
        
        # Chapter 3 segments
        self.ch3_segments = [
            (0, 600),       # Title
            (600, 1800),    # Wave-particle duality
            (1800, 3000),   # de Broglie
            (3000, 4500),   # Photon energy
            (4500, 6300),   # Variables explained
            (6300, 7800),   # Photoelectric intro
            (7800, 9300),   # Photoelectric equation
            (9300, 10800),  # QEMWS principle
        ]
        
        # Chapter 4 segments
        self.ch4_segments = [
            (0, 600),       # Title
            (600, 1800),    # Step 1
            (1800, 3000),   # Step 2
            (3000, 4200),   # Step 3
            (4200, 5400),   # Step 4
            (5400, 7200),   # Step 5
            (7200, 8700),   # Formula explanation
            (8700, 9900),   # J-36 comparison
            (9900, 10800),  # Stealth defeated
        ]
        
        # Audio
        if AUDIO_AVAILABLE:
            self.narrator = NarrationEngine(rate=145)
            self.script = create_full_script()
            self.current_narration = ""
        else:
            self.narrator = None
            self.script = None
            self.current_narration = ""
    
    def get_chapter_segment(self):
        if self.frame < 10800:
            rel_frame = self.frame
            for i, (start, end) in enumerate(self.ch3_segments):
                if start <= rel_frame < end:
                    return 3, i, (rel_frame - start) / (end - start)
            return 3, len(self.ch3_segments) - 1, 1.0
        else:
            rel_frame = self.frame - 10800
            for i, (start, end) in enumerate(self.ch4_segments):
                if start <= rel_frame < end:
                    return 4, i, (rel_frame - start) / (end - start)
            return 4, len(self.ch4_segments) - 1, 1.0
    
    def start_narration(self, chapter, segment):
        if self.narrator and self.script:
            text, _ = self.script.get_segment(chapter, segment)
            if text and not self.narrator.is_speaking:
                self.current_narration = text
                self.narrator.speak(text)
    
    def draw_glow_text(self, text, pos, color, font, alpha=1.0):
        if alpha < 0.01:
            return
        x, y = pos
        r, g, b = color
        
        for i in range(3, 0, -1):
            glow = (int(r * alpha / (i+1)), int(g * alpha / (i+1)), int(b * alpha / (i+1)))
            surf = font.render(text, True, glow)
            rect = surf.get_rect(center=(x, y + i * 2))
            self.screen.blit(surf, rect)
        
        main = (int(r * alpha), int(g * alpha), int(b * alpha))
        surf = font.render(text, True, main)
        rect = surf.get_rect(center=pos)
        self.screen.blit(surf, rect)
    
    def draw_grid(self):
        for x in range(0, WIDTH, 60):
            pygame.draw.line(self.screen, Colors.GRID, (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, 60):
            pygame.draw.line(self.screen, Colors.GRID, (0, y), (WIDTH, y))
    
    def draw_formula_box(self, formula, pos, color=Colors.WHITE, box_color=Colors.GOLD):
        x, y = pos
        surf = self.font_formula.render(formula, True, color)
        w, h = surf.get_width() + 80, surf.get_height() + 40
        pygame.draw.rect(self.screen, box_color, (x - w//2, y - h//2, w, h), 3)
        rect = surf.get_rect(center=pos)
        self.screen.blit(surf, rect)
    
    def draw_progress_bar(self):
        progress = self.frame / self.total_frames
        bar_y = HEIGHT - 40
        pygame.draw.rect(self.screen, Colors.GRID, (100, bar_y, WIDTH - 200, 8))
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                        (100, bar_y, int((WIDTH - 200) * progress), 8))
        
        ch3_end = 10800 / self.total_frames
        pygame.draw.line(self.screen, Colors.GOLD,
                        (100 + int((WIDTH - 200) * ch3_end), bar_y - 5),
                        (100 + int((WIDTH - 200) * ch3_end), bar_y + 13), 2)
        
        seconds = self.frame // FPS
        time_text = f"{seconds // 60}:{seconds % 60:02d} / 6:00"
        time_surf = self.font_small.render(time_text, True, Colors.GRAY)
        self.screen.blit(time_surf, (WIDTH - 180, bar_y - 5))
        
        chapter = 3 if self.frame < 10800 else 4
        ch_surf = self.font_small.render(f"Chapter {chapter}", True, Colors.GOLD)
        self.screen.blit(ch_surf, (100, bar_y - 30))
    
    def draw_subtitle(self, text):
        if not text:
            return
        
        box_y = HEIGHT - 150
        s = pygame.Surface((WIDTH, 80), pygame.SRCALPHA)
        s.fill((0, 0, 0, 180))
        self.screen.blit(s, (0, box_y))
        
        words = text.split()
        lines = []
        current = []
        for word in words:
            current.append(word)
            if self.font_medium.size(' '.join(current))[0] > WIDTH - 200:
                current.pop()
                lines.append(' '.join(current))
                current = [word]
        if current:
            lines.append(' '.join(current))
        
        for i, line in enumerate(lines[:2]):
            y = box_y + 20 + i * 35
            surf = self.font_medium.render(line, True, Colors.WHITE)
            rect = surf.get_rect(center=(WIDTH // 2, y))
            self.screen.blit(surf, rect)
    
    # ============ CHAPTER 3: QUANTUM PHYSICS ============
    def draw_ch3_title(self, progress):
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("CHAPTER 3", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("QUANTUM PHYSICS FUNDAMENTALS",
                               (WIDTH // 2, HEIGHT // 2 + 20), Colors.QUANTUM_PURPLE,
                               self.font_large, alpha)
    
    def draw_ch3_wave_particle(self, progress):
        """Wave-particle duality visualization"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("WAVE-PARTICLE DUALITY", (WIDTH // 2, 80),
                           Colors.QUANTUM_PURPLE, self.font_large)
        
        # Wave representation (top)
        wave_y = HEIGHT // 2 - 120
        wave_points = []
        for x in range(100, WIDTH - 100, 5):
            t = self.frame * 0.08
            y = wave_y + 60 * math.sin(x * 0.02 - t)
            wave_points.append((x, y))
        
        if len(wave_points) > 1:
            pygame.draw.lines(self.screen, Colors.PHOTON_BLUE, False, wave_points, 4)
        
        self.draw_glow_text("Light as a WAVE", (WIDTH // 2, wave_y - 100),
                           Colors.PHOTON_BLUE, self.font_title)
        
        # Particle representation (bottom)
        particle_y = HEIGHT // 2 + 150
        num_particles = 10
        for i in range(num_particles):
            x = 150 + i * 170
            offset = 25 * math.sin(self.frame * 0.08 + i * 0.7)
            
            # Particle with glow
            pygame.draw.circle(self.screen, Colors.QUANTUM_PURPLE,
                             (x, int(particle_y + offset)), 20)
            pygame.draw.circle(self.screen, (90, 50, 130),
                             (x, int(particle_y + offset)), 30, 2)
        
        self.draw_glow_text("Light as PARTICLES (Photons)", (WIDTH // 2, particle_y + 80),
                           Colors.QUANTUM_PURPLE, self.font_title)
        
        # Key insight
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 2.5)
            self.draw_glow_text("Light is BOTH simultaneously!",
                               (WIDTH // 2, HEIGHT - 120), Colors.GOLD, self.font_title, alpha)
    
    def draw_ch3_de_broglie(self, progress):
        """de Broglie equation"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("DE BROGLIE HYPOTHESIS (1924)", (WIDTH // 2, 100),
                           Colors.GOLD, self.font_large)
        
        # Main formula
        if progress > 0.2:
            alpha = min(1.0, (progress - 0.2) * 2)
            self.draw_formula_box("λ = h / p", (WIDTH // 2, HEIGHT // 2 - 50))
        
        # Explanation
        if progress > 0.4:
            alpha = min(1.0, (progress - 0.4) * 2)
            explanations = [
                ("λ = wavelength (meters)", Colors.PHOTON_BLUE),
                ("h = Planck's constant", Colors.GOLD),
                ("p = momentum (kg·m/s)", Colors.QUANTUM_PURPLE),
            ]
            for i, (text, color) in enumerate(explanations):
                y = HEIGHT // 2 + 80 + i * 60
                self.draw_glow_text(text, (WIDTH // 2, y), color, self.font_medium, alpha)
        
        # Key insight
        if progress > 0.7:
            alpha = min(1.0, (progress - 0.7) * 3)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 400, HEIGHT - 150, 800, 80), 3)
            self.draw_glow_text("ALL matter has wave properties!",
                               (WIDTH // 2, HEIGHT - 110), Colors.GOLD, self.font_title, alpha)
    
    def draw_ch3_photon_energy(self, progress):
        """Photon energy equation"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("PHOTON ENERGY", (WIDTH // 2, 100), Colors.GOLD, self.font_large)
        
        # Main formula (Einstein-Planck)
        if progress > 0.1:
            alpha = min(1.0, (progress - 0.1) * 2)
            self.draw_formula_box("E = hf = hc/λ", (WIDTH // 2, HEIGHT // 2 - 80))
        
        # Spectrum visualization
        if progress > 0.4:
            spectrum_y = HEIGHT // 2 + 100
            spectrum_width = 600
            for i in range(spectrum_width):
                wavelength = 380 + (i / spectrum_width) * 380
                color = self.wavelength_to_rgb(wavelength)
                x = WIDTH // 2 - spectrum_width // 2 + i
                pygame.draw.line(self.screen, color, (x, spectrum_y - 25), (x, spectrum_y + 25))
            
            # Labels
            self.draw_glow_text("380nm (High E)", (WIDTH // 2 - 350, spectrum_y),
                               Colors.WHITE, self.font_small)
            self.draw_glow_text("760nm (Low E)", (WIDTH // 2 + 350, spectrum_y),
                               Colors.WHITE, self.font_small)
            
            # Arrow showing energy direction
            pygame.draw.line(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 300, spectrum_y + 60),
                           (WIDTH // 2 + 300, spectrum_y + 60), 3)
            self.draw_glow_text("← Higher Energy    Lower Energy →",
                               (WIDTH // 2, spectrum_y + 90), Colors.GOLD, self.font_small)
    
    def draw_ch3_variables(self, progress):
        """Explain all variables"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("PHYSICS CONSTANTS", (WIDTH // 2, 80), Colors.GOLD, self.font_large)
        
        variables = [
            ("E", "Energy", "Joules (J)", Colors.PHOTON_BLUE, 0.0),
            ("h", "Planck's constant", "6.626 × 10⁻³⁴ J·s", Colors.GOLD, 0.12),
            ("f", "Frequency", "Hertz (Hz)", Colors.QUANTUM_PURPLE, 0.24),
            ("c", "Speed of light", "299,792,458 m/s", Colors.LASER_GREEN, 0.36),
            ("λ", "Wavelength", "meters (m)", Colors.WARNING_RED, 0.48),
        ]
        
        y_start = 180
        for symbol, name, value, color, threshold in variables:
            if progress > threshold:
                idx = variables.index((symbol, name, value, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 120
                
                # Symbol box
                pygame.draw.rect(self.screen, color, (200, y - 30, 80, 80), 3)
                self.draw_glow_text(symbol, (240, y + 10), color, self.font_huge, alpha)
                
                # Name and value
                self.draw_glow_text(name, (500, y - 10), Colors.WHITE, self.font_title, alpha)
                self.draw_glow_text(value, (500, y + 40), color, self.font_medium, alpha)
        
        # Note
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            self.draw_glow_text("All values are EXACT (SI definitions)",
                               (WIDTH // 2, HEIGHT - 80), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch3_photoelectric_intro(self, progress):
        """Photoelectric effect introduction"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE PHOTOELECTRIC EFFECT", (WIDTH // 2, 80),
                           Colors.ELECTRON_ORANGE, self.font_large)
        
        # History
        if progress > 0.1:
            alpha = min(1.0, (progress - 0.1) * 2)
            self.draw_glow_text("Discovered: Heinrich Hertz (1887)",
                               (WIDTH // 2, 180), Colors.GRAY, self.font_medium, alpha)
            self.draw_glow_text("Explained: Albert Einstein (1905)",
                               (WIDTH // 2, 230), Colors.GOLD, self.font_medium, alpha)
        
        # Visual demonstration
        metal_y = HEIGHT // 2 + 80
        metal_rect = pygame.Rect(WIDTH // 2 - 200, metal_y, 400, 120)
        pygame.draw.rect(self.screen, Colors.METAL_GRAY, metal_rect)
        pygame.draw.rect(self.screen, Colors.WHITE, metal_rect, 3)
        self.draw_glow_text("METAL SURFACE", (WIDTH // 2, metal_y + 60),
                           Colors.WHITE, self.font_medium)
        
        # Animated photon
        photon_cycle = (self.frame % 180) / 180
        if photon_cycle < 0.7:
            photon_x = int(300 + photon_cycle * 600 / 0.7)
            photon_y = int(300 + photon_cycle * (metal_y - 320) / 0.7)
            
            # Photon with trail
            pygame.draw.circle(self.screen, Colors.PHOTON_BLUE, (photon_x, photon_y), 15)
            pygame.draw.circle(self.screen, (40, 100, 128), (photon_x, photon_y), 22, 2)
            self.draw_glow_text("PHOTON", (photon_x + 60, photon_y - 10),
                               Colors.PHOTON_BLUE, self.font_small)
        else:
            # Electron ejection
            e_progress = (photon_cycle - 0.7) / 0.3
            ex = int(WIDTH // 2 + e_progress * 200)
            ey = int(metal_y - e_progress * 180)
            
            pygame.draw.circle(self.screen, Colors.ELECTRON_ORANGE, (ex, ey), 10)
            self.draw_glow_text("e⁻", (ex + 25, ey), Colors.ELECTRON_ORANGE, self.font_medium)
            
            # Impact flash
            if e_progress < 0.3:
                flash_radius = int(30 * (1 - e_progress / 0.3))
                pygame.draw.circle(self.screen, Colors.GOLD,
                                 (WIDTH // 2, metal_y), flash_radius)
    
    def draw_ch3_photoelectric_equation(self, progress):
        """Photoelectric effect equation"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("PHOTOELECTRIC EQUATION", (WIDTH // 2, 80),
                           Colors.ELECTRON_ORANGE, self.font_large)
        
        # Main formula
        if progress > 0.1:
            self.draw_formula_box("KE = hf - φ", (WIDTH // 2, HEIGHT // 2 - 100),
                                 Colors.WHITE, Colors.ELECTRON_ORANGE)
        
        # Explanation
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            explanations = [
                ("KE = Kinetic energy of ejected electron", Colors.LASER_GREEN),
                ("hf = Energy of incoming photon", Colors.PHOTON_BLUE),
                ("φ = Work function (metal property)", Colors.GOLD),
            ]
            
            y_start = HEIGHT // 2 + 30
            for i, (text, color) in enumerate(explanations):
                self.draw_glow_text(text, (WIDTH // 2, y_start + i * 60),
                                   color, self.font_medium, alpha)
        
        # Key insight
        if progress > 0.65:
            alpha = min(1.0, (progress - 0.65) * 3)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 450, HEIGHT - 180, 900, 110), 3)
            self.draw_glow_text("If photon energy > work function:",
                               (WIDTH // 2, HEIGHT - 150), Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("ELECTRON IS EJECTED → DETECTION!",
                               (WIDTH // 2, HEIGHT - 100), Colors.LASER_GREEN, self.font_title, alpha)
    
    def draw_ch3_qemws_principle(self, progress):
        """QEMWS detection principle"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE QEMWS DETECTION PRINCIPLE", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Diagram
        cx = WIDTH // 2
        
        # Aircraft surface
        aircraft_y = HEIGHT // 2 + 50
        aircraft_rect = pygame.Rect(cx - 250, aircraft_y - 30, 500, 100)
        pygame.draw.rect(self.screen, Colors.METAL_GRAY, aircraft_rect)
        pygame.draw.rect(self.screen, Colors.WARNING_RED, aircraft_rect, 3)
        self.draw_glow_text("AIRCRAFT METAL SURFACE", (cx, aircraft_y + 20),
                           Colors.WHITE, self.font_medium)
        
        # Incoming photons
        if progress > 0.2:
            for i in range(5):
                angle = -math.pi / 4 + i * 0.1
                start_x = cx - 300 + i * 100
                start_y = 250
                
                # Photon beam
                end_x = start_x + 80
                end_y = aircraft_y - 40
                
                pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                               (start_x, start_y), (end_x, end_y), 3)
                pygame.draw.circle(self.screen, Colors.PHOTON_BLUE, (start_x, start_y), 8)
        
        # Scattered photons
        if progress > 0.4:
            for i in range(5):
                angle = math.pi / 4 + i * 0.1
                start_x = cx - 200 + i * 100
                start_y = aircraft_y - 35
                
                end_x = start_x + 100
                end_y = start_y - 150
                
                pygame.draw.line(self.screen, Colors.LASER_GREEN,
                               (start_x, start_y), (end_x, end_y), 2)
        
        # Labels
        if progress > 0.3:
            self.draw_glow_text("Incoming Photons", (cx - 250, 200),
                               Colors.PHOTON_BLUE, self.font_small)
        if progress > 0.5:
            self.draw_glow_text("Scattered Signal", (cx + 250, 200),
                               Colors.LASER_GREEN, self.font_small)
        
        # Key point
        if progress > 0.7:
            alpha = min(1.0, (progress - 0.7) * 3)
            self.draw_glow_text("Interaction is with PHYSICAL SURFACE",
                               (WIDTH // 2, HEIGHT - 150), Colors.GOLD, self.font_title, alpha)
            self.draw_glow_text("NOT with radar cross section!",
                               (WIDTH // 2, HEIGHT - 90), Colors.WARNING_RED, self.font_medium, alpha)
    
    # ============ CHAPTER 4: DETECTION MECHANISM ============
    def draw_ch4_title(self, progress):
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("CHAPTER 4", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("THE DETECTION MECHANISM",
                               (WIDTH // 2, HEIGHT // 2 + 20), Colors.PHOTON_BLUE,
                               self.font_large, alpha)
    
    def draw_ch4_step1(self, progress):
        """Step 1: Photon emission"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEP 1: PHOTON EMISSION", (WIDTH // 2, 80),
                           Colors.PHOTON_BLUE, self.font_large)
        
        # Emitter
        emitter_x = 200
        emitter_y = HEIGHT // 2
        pygame.draw.rect(self.screen, Colors.GOLD, (emitter_x - 50, emitter_y - 60, 100, 120))
        pygame.draw.rect(self.screen, Colors.WHITE, (emitter_x - 50, emitter_y - 60, 100, 120), 3)
        self.draw_glow_text("QEMWS", (emitter_x, emitter_y - 20), Colors.VOID, self.font_small)
        self.draw_glow_text("EMITTER", (emitter_x, emitter_y + 20), Colors.VOID, self.font_small)
        
        # Photon beam animation
        beam_progress = min(1.0, progress * 1.5)
        beam_end = int(emitter_x + 50 + beam_progress * (WIDTH - 400))
        
        # Main beam
        pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                        (emitter_x + 50, emitter_y), (beam_end, emitter_y), 5)
        
        # Photon particles along beam
        for i in range(10):
            particle_x = emitter_x + 60 + ((self.frame * 8 + i * 80) % (beam_end - emitter_x - 60))
            if particle_x < beam_end:
                pygame.draw.circle(self.screen, Colors.WHITE, (particle_x, emitter_y), 6)
        
        # Target area
        if progress > 0.5:
            pygame.draw.rect(self.screen, Colors.WARNING_RED,
                           (WIDTH - 200, emitter_y - 100, 150, 200), 3)
            self.draw_glow_text("TARGET", (WIDTH - 125, emitter_y - 130),
                               Colors.WARNING_RED, self.font_medium)
            self.draw_glow_text("AREA", (WIDTH - 125, emitter_y + 130),
                               Colors.WARNING_RED, self.font_medium)
        
        # Description
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("Calibrated photon beam travels at speed of light",
                               (WIDTH // 2, HEIGHT - 100), Colors.WHITE, self.font_medium, alpha)
    
    def draw_ch4_step2(self, progress):
        """Step 2: Surface interaction"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEP 2: SURFACE INTERACTION", (WIDTH // 2, 80),
                           Colors.ELECTRON_ORANGE, self.font_large)
        
        # Aircraft
        aircraft_x = WIDTH // 2
        aircraft_y = HEIGHT // 2
        
        # Aircraft shape
        points = [
            (aircraft_x + 150, aircraft_y),
            (aircraft_x - 80, aircraft_y - 80),
            (aircraft_x - 120, aircraft_y - 30),
            (aircraft_x - 100, aircraft_y),
            (aircraft_x - 120, aircraft_y + 30),
            (aircraft_x - 80, aircraft_y + 80),
        ]
        pygame.draw.polygon(self.screen, Colors.METAL_GRAY, points)
        pygame.draw.polygon(self.screen, Colors.WHITE, points, 2)
        
        # Incoming photons
        for i in range(6):
            start_x = 100 + i * 50
            start_y = 200 + i * 30
            
            # Photon traveling
            t = (self.frame * 5 + i * 30) % 300
            if t < 200:
                px = start_x + t * 2
                py = start_y + t * 1
                pygame.draw.circle(self.screen, Colors.PHOTON_BLUE, (px, py), 5)
        
        # Interaction effects
        if progress > 0.3:
            # Absorption indicator
            self.draw_glow_text("ABSORBED", (aircraft_x - 200, aircraft_y - 120),
                               Colors.WARNING_RED, self.font_small)
            pygame.draw.line(self.screen, Colors.WARNING_RED,
                           (aircraft_x - 200, aircraft_y - 100),
                           (aircraft_x - 100, aircraft_y - 50), 2)
        
        if progress > 0.5:
            # Scattered photons
            for i in range(4):
                angle = -0.5 + i * 0.3
                sx = aircraft_x + int(100 * math.cos(angle))
                sy = aircraft_y + int(100 * math.sin(angle))
                ex = sx + int(150 * math.cos(angle - 0.5))
                ey = sy + int(150 * math.sin(angle - 0.5))
                pygame.draw.line(self.screen, Colors.LASER_GREEN, (sx, sy), (ex, ey), 2)
            
            self.draw_glow_text("SCATTERED", (aircraft_x + 250, aircraft_y - 100),
                               Colors.LASER_GREEN, self.font_small)
        
        if progress > 0.7:
            # Reflected
            self.draw_glow_text("REFLECTED", (aircraft_x + 200, aircraft_y + 150),
                               Colors.PHOTON_BLUE, self.font_small)
        
        # Key point
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            self.draw_glow_text("Photoelectric effect occurs at metal surface",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch4_step3(self, progress):
        """Step 3: Information carried"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEP 3: PHOTON DATA", (WIDTH // 2, 80),
                           Colors.LASER_GREEN, self.font_large)
        
        # Central photon visualization
        cx, cy = WIDTH // 2, HEIGHT // 2 - 50
        
        # Large photon representation
        pygame.draw.circle(self.screen, Colors.LASER_GREEN, (cx, cy), 60)
        pygame.draw.circle(self.screen, Colors.WHITE, (cx, cy), 70, 3)
        self.draw_glow_text("SCATTERED", (cx, cy - 10), Colors.VOID, self.font_small)
        self.draw_glow_text("PHOTON", (cx, cy + 20), Colors.VOID, self.font_small)
        
        # Information carried
        info_items = [
            ("Material Type", 150, -100, Colors.PHOTON_BLUE, 0.2),
            ("Surface Area", 300, -50, Colors.GOLD, 0.35),
            ("Orientation", 300, 50, Colors.QUANTUM_PURPLE, 0.5),
            ("Distance", 150, 100, Colors.WARNING_RED, 0.65),
        ]
        
        for text, dx, dy, color, threshold in info_items:
            if progress > threshold:
                alpha = min(1.0, (progress - threshold) * 3)
                tx = cx + dx
                ty = cy + dy
                
                # Connection line
                pygame.draw.line(self.screen, color, (cx + 60, cy), (tx - 80, ty), 2)
                
                # Info box
                pygame.draw.rect(self.screen, color, (tx - 80, ty - 20, 160, 40), 2)
                self.draw_glow_text(text, (tx, ty), Colors.WHITE, self.font_small, alpha)
        
        # Key point
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            self.draw_glow_text("Returning photons carry complete target information",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch4_step4(self, progress):
        """Step 4: Antenna collection"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEP 4: METAMATERIAL COLLECTION", (WIDTH // 2, 80),
                           Colors.PHOTON_BLUE, self.font_large)
        
        # Antenna array
        antenna_x = WIDTH - 300
        antenna_y = HEIGHT // 2
        
        # Array visualization
        for i in range(5):
            for j in range(5):
                x = antenna_x - 60 + i * 30
                y = antenna_y - 60 + j * 30
                
                phase = math.sin(self.frame * 0.1 + i + j)
                size = int(8 + 4 * phase)
                color = (
                    int(80 + 40 * (phase + 1) / 2),
                    int(180 + 40 * (phase + 1) / 2),
                    255
                )
                pygame.draw.circle(self.screen, color, (x, y), size)
        
        pygame.draw.rect(self.screen, Colors.WHITE, (antenna_x - 80, antenna_y - 80, 160, 160), 3)
        self.draw_glow_text("ANTENNA", (antenna_x, antenna_y + 110), Colors.WHITE, self.font_medium)
        
        # Incoming photons
        for i in range(8):
            t = (self.frame * 4 + i * 40) % 300
            px = 100 + t * 3
            py = 200 + i * 80
            
            if px < antenna_x - 100:
                pygame.draw.circle(self.screen, Colors.LASER_GREEN, (px, py), 4)
                # Trail
                for trail in range(5):
                    trail_x = px - trail * 20
                    alpha = 1 - trail / 5
                    color = (int(50 * alpha), int(255 * alpha), int(100 * alpha))
                    pygame.draw.circle(self.screen, color, (trail_x, py), 2)
        
        # Description
        if progress > 0.4:
            alpha = min(1.0, (progress - 0.4) * 2)
            self.draw_glow_text("Metamaterial structure detects",
                               (WIDTH // 2, HEIGHT - 150), Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("extremely weak photon signatures",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch4_step5(self, progress):
        """Step 5: Processing formula"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEP 5: QUANTUM PROCESSING", (WIDTH // 2, 80),
                           Colors.QUANTUM_PURPLE, self.font_large)
        
        # Main formula
        if progress > 0.1:
            self.draw_formula_box("Response = ∫∫ Φ(x,y) · A_metal dA",
                                 (WIDTH // 2, HEIGHT // 2 - 100),
                                 Colors.WHITE, Colors.QUANTUM_PURPLE)
        
        # Variable explanation
        if progress > 0.35:
            alpha = min(1.0, (progress - 0.35) * 2)
            
            vars_explained = [
                ("Φ(x,y) = Photon flux at position (x,y)", Colors.PHOTON_BLUE),
                ("A_metal = Metal surface area element", Colors.GOLD),
                ("dA = Integration over entire surface", Colors.LASER_GREEN),
            ]
            
            y_start = HEIGHT // 2 + 30
            for i, (text, color) in enumerate(vars_explained):
                self.draw_glow_text(text, (WIDTH // 2, y_start + i * 60),
                                   color, self.font_medium, alpha)
        
        # Key insight
        if progress > 0.7:
            alpha = min(1.0, (progress - 0.7) * 3)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 400, HEIGHT - 150, 800, 80), 3)
            self.draw_glow_text("Response proportional to REAL SURFACE AREA",
                               (WIDTH // 2, HEIGHT - 110), Colors.GOLD, self.font_title, alpha)
    
    def draw_ch4_formula_explanation(self, progress):
        """Formula deep dive"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE CRITICAL DIFFERENCE", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Radar
        self.draw_glow_text("RADAR", (WIDTH // 4, 200), Colors.LASER_GREEN, self.font_title)
        self.draw_glow_text("Response ∝ σ (RCS)", (WIDTH // 4, 280),
                           Colors.WHITE, self.font_medium)
        self.draw_glow_text("Shape-dependent", (WIDTH // 4, 340),
                           Colors.WARNING_RED, self.font_medium)
        
        # QEMWS
        self.draw_glow_text("QEMWS", (3 * WIDTH // 4, 200), Colors.PHOTON_BLUE, self.font_title)
        self.draw_glow_text("Response ∝ A (Area)", (3 * WIDTH // 4, 280),
                           Colors.WHITE, self.font_medium)
        self.draw_glow_text("Surface-dependent", (3 * WIDTH // 4, 340),
                           Colors.LASER_GREEN, self.font_medium)
        
        # Divider
        pygame.draw.line(self.screen, Colors.GOLD, (WIDTH // 2, 180), (WIDTH // 2, 400), 3)
        
        # Visual comparison
        if progress > 0.4:
            # Radar sees small
            pygame.draw.circle(self.screen, Colors.WARNING_RED, (WIDTH // 4, 500), 20)
            self.draw_glow_text("Radar sees:", (WIDTH // 4, 450), Colors.GRAY, self.font_small)
            self.draw_glow_text("0.00005 m²", (WIDTH // 4, 560), Colors.WARNING_RED, self.font_medium)
        
        if progress > 0.6:
            # QEMWS sees large
            pygame.draw.circle(self.screen, Colors.LASER_GREEN, (3 * WIDTH // 4, 500), 80)
            self.draw_glow_text("QEMWS sees:", (3 * WIDTH // 4, 420), Colors.GRAY, self.font_small)
            self.draw_glow_text("200 m²", (3 * WIDTH // 4, 620), Colors.LASER_GREEN, self.font_medium)
        
        # Ratio
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            self.draw_glow_text("4,000,000× LARGER", (WIDTH // 2, HEIGHT - 100),
                               Colors.GOLD, self.font_huge, alpha)
    
    def draw_ch4_j36_comparison(self, progress):
        """J-36 specific comparison"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("J-36 DETECTION COMPARISON", (WIDTH // 2, 80),
                           Colors.WARNING_RED, self.font_large)
        
        # J-36 aircraft
        cx = WIDTH // 2
        cy = HEIGHT // 2 - 30
        
        points = [
            (cx + 120, cy),
            (cx - 60, cy - 90),
            (cx - 100, cy - 35),
            (cx - 80, cy),
            (cx - 100, cy + 35),
            (cx - 60, cy + 90),
        ]
        pygame.draw.polygon(self.screen, Colors.METAL_GRAY, points)
        pygame.draw.polygon(self.screen, Colors.WARNING_RED, points, 3)
        self.draw_glow_text("J-36 (6TH GEN FIGHTER)", (cx, cy + 140),
                           Colors.WARNING_RED, self.font_title)
        
        # Stats
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            
            # Left: Radar
            pygame.draw.rect(self.screen, Colors.LASER_GREEN,
                           (100, HEIGHT - 280, 350, 150), 3)
            self.draw_glow_text("RADAR VIEW", (275, HEIGHT - 250),
                               Colors.LASER_GREEN, self.font_medium, alpha)
            self.draw_glow_text("RCS = 0.00005 m²", (275, HEIGHT - 200),
                               Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("Nearly INVISIBLE", (275, HEIGHT - 150),
                               Colors.WARNING_RED, self.font_small, alpha)
        
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            
            # Right: QEMWS
            pygame.draw.rect(self.screen, Colors.PHOTON_BLUE,
                           (WIDTH - 450, HEIGHT - 280, 350, 150), 3)
            self.draw_glow_text("QEMWS VIEW", (WIDTH - 275, HEIGHT - 250),
                               Colors.PHOTON_BLUE, self.font_medium, alpha)
            self.draw_glow_text("Surface = 200 m²", (WIDTH - 275, HEIGHT - 200),
                               Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("CLEARLY VISIBLE", (WIDTH - 275, HEIGHT - 150),
                               Colors.LASER_GREEN, self.font_small, alpha)
    
    def draw_ch4_stealth_defeated(self, progress):
        """Stealth defeated conclusion"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEALTH IS DEFEATED", (WIDTH // 2, 100),
                           Colors.GOLD, self.font_huge)
        
        # Key reasons
        reasons = [
            ("1. Photons interact with physical metal", 0.15),
            ("2. Surface area cannot be reduced to zero", 0.35),
            ("3. Aircraft must exist to fly", 0.55),
            ("4. QEMWS detects existence, not shape", 0.75),
        ]
        
        y_start = 250
        for text, threshold in reasons:
            if progress > threshold:
                idx = reasons.index((text, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 100
                
                # Bullet point
                pygame.draw.circle(self.screen, Colors.LASER_GREEN,
                                 (200, y), 10)
                
                self.draw_glow_text(text, (WIDTH // 2 + 50, y),
                                   Colors.WHITE, self.font_title, alpha)
        
        # Final statement
        if progress > 0.9:
            alpha = min(1.0, (progress - 0.9) * 10)
            pygame.draw.rect(self.screen, Colors.WARNING_RED,
                           (WIDTH // 2 - 450, HEIGHT - 150, 900, 100), 4)
            self.draw_glow_text("AS LONG AS THE AIRCRAFT EXISTS,",
                               (WIDTH // 2, HEIGHT - 120), Colors.WARNING_RED, self.font_title, alpha)
            self.draw_glow_text("QEMWS CAN DETECT IT",
                               (WIDTH // 2, HEIGHT - 70), Colors.GOLD, self.font_large, alpha)
    
    def wavelength_to_rgb(self, wavelength):
        if wavelength < 380:
            return (0, 0, 0)
        elif wavelength < 440:
            r = -(wavelength - 440) / (440 - 380)
            g = 0.0
            b = 1.0
        elif wavelength < 490:
            r = 0.0
            g = (wavelength - 440) / (490 - 440)
            b = 1.0
        elif wavelength < 510:
            r = 0.0
            g = 1.0
            b = -(wavelength - 510) / (510 - 490)
        elif wavelength < 580:
            r = (wavelength - 510) / (580 - 510)
            g = 1.0
            b = 0.0
        elif wavelength < 645:
            r = 1.0
            g = -(wavelength - 645) / (645 - 580)
            b = 0.0
        elif wavelength <= 780:
            r = 1.0
            g = 0.0
            b = 0.0
        else:
            return (0, 0, 0)
        
        return (int(r * 255), int(g * 255), int(b * 255))
    
    def update(self):
        self.frame += 1
        
        # Update particles
        for p in self.particles[:]:
            p['x'] += p['vx']
            p['y'] += p['vy']
            p['life'] -= 1
            if p['life'] <= 0:
                self.particles.remove(p)
        
        # Narration
        chapter, segment, progress = self.get_chapter_segment()
        if progress < 0.05:
            self.start_narration(chapter, segment)
        
        return self.frame < self.total_frames
    
    def draw(self):
        chapter, segment, progress = self.get_chapter_segment()
        
        if chapter == 3:
            funcs = [
                self.draw_ch3_title,
                self.draw_ch3_wave_particle,
                self.draw_ch3_de_broglie,
                self.draw_ch3_photon_energy,
                self.draw_ch3_variables,
                self.draw_ch3_photoelectric_intro,
                self.draw_ch3_photoelectric_equation,
                self.draw_ch3_qemws_principle,
            ]
            if segment < len(funcs):
                funcs[segment](progress)
        else:
            funcs = [
                self.draw_ch4_title,
                self.draw_ch4_step1,
                self.draw_ch4_step2,
                self.draw_ch4_step3,
                self.draw_ch4_step4,
                self.draw_ch4_step5,
                self.draw_ch4_formula_explanation,
                self.draw_ch4_j36_comparison,
                self.draw_ch4_stealth_defeated,
            ]
            if segment < len(funcs):
                funcs[segment](progress)
        
        # Particles
        for p in self.particles:
            alpha = p['life'] / 90
            r, g, b = p['color']
            color = (int(r * alpha), int(g * alpha), int(b * alpha))
            pygame.draw.circle(self.screen, color, (int(p['x']), int(p['y'])), 3)
        
        # Subtitle
        self.draw_subtitle(self.current_narration)
        
        # Progress
        self.draw_progress_bar()
        
        pygame.display.flip()
    
    def run(self):
        running = True
        
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        self.frame = min(self.frame + 300, self.total_frames - 1)
                    elif event.key == pygame.K_RIGHT:
                        self.frame = min(self.frame + 600, self.total_frames - 1)
                    elif event.key == pygame.K_LEFT:
                        self.frame = max(0, self.frame - 600)
            
            if not self.update():
                running = False
            
            self.draw()
            self.clock.tick(FPS)
        
        if self.narrator:
            self.narrator.stop()
        pygame.quit()


def main():
    print()
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║                                                                    ║")
    print("║         QEMWS DOCUMENTARY - CHAPTERS 3 & 4 (6 minutes)            ║")
    print("║                                                                    ║")
    print("║  Chapter 3: Quantum Physics Fundamentals (3 min)                  ║")
    print("║  Chapter 4: The Detection Mechanism (3 min)                       ║")
    print("║                                                                    ║")
    print("║  Controls: ESC=Exit, SPACE/→/←=Navigate                           ║")
    print("║                                                                    ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    
    doc = DocumentaryChapter3_4()
    doc.run()


if __name__ == "__main__":
    main()
