"""
QEMWS DOCUMENTARY - CHAPTER 1 & 2
=================================

Chapter 1: Introduction to QEMWS (2 minutes)
Chapter 2: System Architecture (3 minutes)

With synchronized audio narration.
"""

import pygame
import pygame.gfxdraw
import math
import random
import threading
import time
import os
import sys

# Add parent directory for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize
pygame.init()
pygame.font.init()

# ============ DISPLAY ============
WIDTH, HEIGHT = 1920, 1080
FPS = 60

# ============ COLORS ============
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
    RADAR_GREEN = (50, 255, 100)
    WARNING_RED = (255, 80, 60)
    
    # Component colors
    EMITTER = (255, 200, 50)
    ANTENNA = (100, 200, 255)
    PROCESSOR = (180, 100, 255)
    
    # Aircraft
    STEALTH_GRAY = (60, 70, 80)

# Try to import narration engine
try:
    from audio_engine import NarrationEngine, create_full_script
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False
    print("Warning: Audio engine not available. Running without narration.")


class DocumentaryChapter1_2:
    """
    Chapters 1-2 of the QEMWS Documentary
    Total duration: ~5 minutes
    """
    
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("QEMWS Documentary - Chapters 1-2")
        self.clock = pygame.time.Clock()
        
        # Fonts
        self.font_huge = pygame.font.Font(None, 120)
        self.font_large = pygame.font.Font(None, 80)
        self.font_title = pygame.font.Font(None, 72)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        self.font_tiny = pygame.font.Font(None, 28)
        
        # Timing
        self.frame = 0
        self.chapter = 1
        self.segment = 0
        
        # Particles
        self.particles = []
        
        # Animation states
        self.radar_angle = 0
        self.photon_positions = []
        
        # Chapter timing (frames) - 60 fps
        # Chapter 1: 0 - 7200 (2 minutes)
        # Chapter 2: 7200 - 18000 (3 minutes)
        self.chapter_frames = {
            1: (0, 7200),      # 2 minutes
            2: (7200, 18000),  # 3 minutes
        }
        
        # Segment timings within chapters (relative frames)
        self.ch1_segments = [
            (0, 600),      # Welcome
            (600, 1500),   # QEMWS breakthrough
            (1500, 2400),  # Radar history
            (2400, 3600),  # Stealth aircraft
            (3600, 5100),  # QEMWS approach
            (5100, 7200),  # Physics preview
        ]
        
        self.ch2_segments = [
            (0, 600),      # Chapter title
            (600, 1500),   # Three components
            (1500, 2700),  # Photon emitter
            (2700, 3600),  # Wavelength selection
            (3600, 5100),  # Metamaterial
            (5100, 6300),  # Metamaterial closeup
            (6300, 7800),  # Processor
            (7800, 10800), # Platforms
        ]
        
        # Audio setup
        if AUDIO_AVAILABLE:
            self.narrator = NarrationEngine(rate=145)
            self.script = create_full_script()
            self.narration_started = False
            self.current_narration = ""
        else:
            self.narrator = None
            self.script = None
        
        self.total_frames = 18000  # 5 minutes
    
    def get_chapter_segment(self):
        """Get current chapter and segment"""
        if self.frame < self.chapter_frames[1][1]:
            self.chapter = 1
            rel_frame = self.frame
            for i, (start, end) in enumerate(self.ch1_segments):
                if start <= rel_frame < end:
                    return 1, i, (rel_frame - start) / (end - start)
            return 1, len(self.ch1_segments) - 1, 1.0
        else:
            self.chapter = 2
            rel_frame = self.frame - self.chapter_frames[2][0]
            for i, (start, end) in enumerate(self.ch2_segments):
                if start <= rel_frame < end:
                    return 2, i, (rel_frame - start) / (end - start)
            return 2, len(self.ch2_segments) - 1, 1.0
    
    def start_narration(self, chapter: int, segment: int):
        """Start narration for a segment"""
        if self.narrator and self.script:
            text, cue = self.script.get_segment(chapter, segment)
            if text and not self.narrator.is_speaking:
                self.current_narration = text
                self.narrator.speak(text)
    
    # ============ DRAWING UTILITIES ============
    def draw_glow_text(self, text, pos, color, font, alpha=1.0):
        if alpha < 0.01:
            return
        x, y = pos
        r, g, b = color
        
        for i in range(3, 0, -1):
            glow_color = (int(r * alpha / (i + 1)), int(g * alpha / (i + 1)), int(b * alpha / (i + 1)))
            surf = font.render(text, True, glow_color)
            rect = surf.get_rect(center=(x, y + i * 2))
            self.screen.blit(surf, rect)
        
        main_color = (int(r * alpha), int(g * alpha), int(b * alpha))
        surf = font.render(text, True, main_color)
        rect = surf.get_rect(center=pos)
        self.screen.blit(surf, rect)
    
    def draw_text_left(self, text, pos, color, font, alpha=1.0):
        """Draw left-aligned text"""
        if alpha < 0.01:
            return
        r, g, b = color
        main_color = (int(r * alpha), int(g * alpha), int(b * alpha))
        surf = font.render(text, True, main_color)
        self.screen.blit(surf, pos)
    
    def draw_grid(self):
        for x in range(0, WIDTH, 60):
            alpha = 25 + 10 * math.sin(x * 0.01 + self.frame * 0.01)
            pygame.draw.line(self.screen, (*Colors.GRID[:3],), (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, 60):
            alpha = 25 + 10 * math.sin(y * 0.01 + self.frame * 0.01)
            pygame.draw.line(self.screen, (*Colors.GRID[:3],), (0, y), (WIDTH, y))
    
    def draw_progress_bar(self):
        progress = self.frame / self.total_frames
        bar_y = HEIGHT - 40
        
        # Background
        pygame.draw.rect(self.screen, Colors.GRID, (100, bar_y, WIDTH - 200, 8))
        # Progress
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                        (100, bar_y, int((WIDTH - 200) * progress), 8))
        
        # Chapter markers
        ch1_end = self.chapter_frames[1][1] / self.total_frames
        pygame.draw.line(self.screen, Colors.GOLD, 
                        (100 + int((WIDTH - 200) * ch1_end), bar_y - 5),
                        (100 + int((WIDTH - 200) * ch1_end), bar_y + 13), 2)
        
        # Time
        seconds = self.frame // FPS
        minutes = seconds // 60
        secs = seconds % 60
        time_text = f"{minutes}:{secs:02d} / 5:00"
        time_surf = self.font_small.render(time_text, True, Colors.GRAY)
        self.screen.blit(time_surf, (WIDTH - 180, bar_y - 5))
        
        # Chapter indicator
        ch_text = f"Chapter {self.chapter}"
        ch_surf = self.font_small.render(ch_text, True, Colors.GOLD)
        self.screen.blit(ch_surf, (100, bar_y - 30))
    
    def draw_subtitle(self, text: str):
        """Draw subtitle at bottom of screen"""
        if not text:
            return
        
        # Background box
        box_height = 80
        box_y = HEIGHT - 150
        
        # Semi-transparent background
        s = pygame.Surface((WIDTH, box_height), pygame.SRCALPHA)
        s.fill((0, 0, 0, 180))
        self.screen.blit(s, (0, box_y))
        
        # Text (word wrap if needed)
        words = text.split()
        lines = []
        current_line = []
        
        for word in words:
            current_line.append(word)
            test_text = ' '.join(current_line)
            if self.font_medium.size(test_text)[0] > WIDTH - 200:
                current_line.pop()
                lines.append(' '.join(current_line))
                current_line = [word]
        if current_line:
            lines.append(' '.join(current_line))
        
        # Draw lines
        for i, line in enumerate(lines[:2]):  # Max 2 lines
            y = box_y + 20 + i * 35
            surf = self.font_medium.render(line, True, Colors.WHITE)
            rect = surf.get_rect(center=(WIDTH // 2, y))
            self.screen.blit(surf, rect)
    
    # ============ CHAPTER 1 SCENES ============
    def draw_ch1_intro(self, progress: float):
        """Chapter 1, Segment 0: Welcome"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        # Particle burst from center
        if self.frame % 3 == 0:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2, 5)
            self.particles.append({
                'x': WIDTH // 2, 'y': HEIGHT // 2,
                'vx': math.cos(angle) * speed,
                'vy': math.sin(angle) * speed,
                'life': 90, 'color': Colors.PHOTON_BLUE
            })
        
        # Title animation
        if progress < 0.5:
            scale = progress / 0.5
            self.draw_glow_text("QEMWS", (WIDTH // 2, HEIGHT // 2 - 50),
                               Colors.GOLD, self.font_huge, scale)
        else:
            self.draw_glow_text("QEMWS", (WIDTH // 2, HEIGHT // 2 - 100),
                               Colors.GOLD, self.font_huge)
            sub_alpha = min(1.0, (progress - 0.5) * 2)
            self.draw_glow_text("QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM",
                               (WIDTH // 2, HEIGHT // 2), Colors.PHOTON_BLUE, 
                               self.font_medium, sub_alpha)
            self.draw_glow_text("A COMPREHENSIVE PHYSICS DOCUMENTARY",
                               (WIDTH // 2, HEIGHT // 2 + 60), Colors.WHITE,
                               self.font_small, sub_alpha)
    
    def draw_ch1_breakthrough(self, progress: float):
        """Chapter 1, Segment 1: QEMWS breakthrough"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        # QEMWS logo with glow
        self.draw_glow_text("QEMWS", (WIDTH // 2, 150), Colors.GOLD, self.font_large)
        
        # Animated beam effect
        beam_length = int(400 * progress)
        cx = WIDTH // 2
        cy = HEIGHT // 2
        
        for angle in [0, math.pi/4, -math.pi/4]:
            end_x = cx + int(math.cos(angle) * beam_length)
            end_y = cy + int(math.sin(angle) * beam_length)
            pygame.draw.line(self.screen, Colors.PHOTON_BLUE, (cx, cy), (end_x, end_y), 3)
        
        # Central emitter
        pygame.draw.circle(self.screen, Colors.GOLD, (cx, cy), 40)
        pygame.draw.circle(self.screen, Colors.WHITE, (cx, cy), 45, 3)
        
        # Text boxes
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 3)
            self.draw_glow_text("REVOLUTIONARY DETECTION TECHNOLOGY",
                               (WIDTH // 2, HEIGHT - 250), Colors.WHITE, self.font_title, alpha)
        
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 3)
            self.draw_glow_text("Detects Aircraft • Submarines • Vehicles",
                               (WIDTH // 2, HEIGHT - 180), Colors.PHOTON_BLUE, 
                               self.font_medium, alpha)
    
    def draw_ch1_radar_history(self, progress: float):
        """Chapter 1, Segment 2: Radar history"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("TRADITIONAL RADAR", (WIDTH // 2, 100), 
                           Colors.RADAR_GREEN, self.font_large)
        self.draw_glow_text("Dominant since World War II", (WIDTH // 2, 160),
                           Colors.GRAY, self.font_medium)
        
        # Radar sweep animation
        self.radar_angle += 0.03
        cx, cy = WIDTH // 2, HEIGHT // 2 + 50
        radius = 250
        
        # Radar circles
        for r in range(50, 300, 50):
            pygame.draw.circle(self.screen, Colors.GRID, (cx, cy), r, 1)
        
        # Sweep line
        end_x = cx + int(math.cos(self.radar_angle) * radius)
        end_y = cy + int(math.sin(self.radar_angle) * radius)
        pygame.draw.line(self.screen, Colors.RADAR_GREEN, (cx, cy), (end_x, end_y), 3)
        
        # Sweep trail
        for i in range(20):
            trail_angle = self.radar_angle - i * 0.02
            trail_alpha = 1 - i / 20
            trail_x = cx + int(math.cos(trail_angle) * radius * trail_alpha)
            trail_y = cy + int(math.sin(trail_angle) * radius * trail_alpha)
            color = (int(50 * trail_alpha), int(255 * trail_alpha), int(100 * trail_alpha))
            pygame.draw.line(self.screen, color, (cx, cy), (trail_x, trail_y), 1)
        
        # Weakness callout
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            pygame.draw.rect(self.screen, Colors.WARNING_RED,
                           (WIDTH // 2 - 300, HEIGHT - 180, 600, 80), 3)
            self.draw_glow_text("CRITICAL WEAKNESS: STEALTH TECHNOLOGY",
                               (WIDTH // 2, HEIGHT - 140), Colors.WARNING_RED,
                               self.font_medium, alpha)
    
    def draw_ch1_stealth(self, progress: float):
        """Chapter 1, Segment 3: Stealth aircraft"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEALTH AIRCRAFT", (WIDTH // 2, 80),
                           Colors.STEALTH_GRAY, self.font_large)
        
        # F-22 silhouette (simple)
        cx, cy = WIDTH // 3, HEIGHT // 2
        aircraft_points = [
            (cx + 100, cy),  # Nose
            (cx - 50, cy - 80),  # Left wing
            (cx - 80, cy - 30),
            (cx - 60, cy),
            (cx - 80, cy + 30),
            (cx - 50, cy + 80),  # Right wing
        ]
        pygame.draw.polygon(self.screen, Colors.STEALTH_GRAY, aircraft_points)
        pygame.draw.polygon(self.screen, Colors.WHITE, aircraft_points, 2)
        self.draw_glow_text("F-22 RAPTOR", (cx, cy + 150), Colors.WHITE, self.font_medium)
        
        # J-36 silhouette
        cx2 = 2 * WIDTH // 3
        aircraft_points2 = [
            (cx2 + 100, cy),
            (cx2 - 50, cy - 90),
            (cx2 - 90, cy - 40),
            (cx2 - 70, cy),
            (cx2 - 90, cy + 40),
            (cx2 - 50, cy + 90),
        ]
        pygame.draw.polygon(self.screen, Colors.STEALTH_GRAY, aircraft_points2)
        pygame.draw.polygon(self.screen, Colors.WARNING_RED, aircraft_points2, 2)
        self.draw_glow_text("J-36 (6TH GEN)", (cx2, cy + 150), Colors.WARNING_RED, self.font_medium)
        
        # RCS values
        if progress > 0.4:
            alpha = min(1.0, (progress - 0.4) * 2)
            self.draw_glow_text("RCS: 0.0001 m²", (cx, cy + 200), 
                               Colors.RADAR_GREEN, self.font_small, alpha)
            self.draw_glow_text("RCS: 0.00005 m²", (cx2, cy + 200),
                               Colors.RADAR_GREEN, self.font_small, alpha)
        
        # Explanation
        if progress > 0.7:
            alpha = min(1.0, (progress - 0.7) * 3)
            self.draw_glow_text("Nearly INVISIBLE to conventional radar",
                               (WIDTH // 2, HEIGHT - 100), Colors.WARNING_RED,
                               self.font_title, alpha)
    
    def draw_ch1_qemws_approach(self, progress: float):
        """Chapter 1, Segment 4: QEMWS approach"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE QEMWS SOLUTION", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Comparison diagram
        # Left side: Radar
        left_x = WIDTH // 4
        self.draw_glow_text("RADAR", (left_x, 180), Colors.RADAR_GREEN, self.font_title)
        self.draw_glow_text("Detects: RCS (shape)", (left_x, 240), Colors.GRAY, self.font_medium)
        self.draw_glow_text("J-36: 0.00005 m²", (left_x, 300), Colors.WARNING_RED, self.font_medium)
        
        # Cross mark
        pygame.draw.line(self.screen, Colors.WARNING_RED, (left_x - 50, 350), (left_x + 50, 450), 5)
        pygame.draw.line(self.screen, Colors.WARNING_RED, (left_x + 50, 350), (left_x - 50, 450), 5)
        self.draw_glow_text("FAILS", (left_x, 500), Colors.WARNING_RED, self.font_title)
        
        # Right side: QEMWS
        right_x = 3 * WIDTH // 4
        self.draw_glow_text("QEMWS", (right_x, 180), Colors.PHOTON_BLUE, self.font_title)
        self.draw_glow_text("Detects: Physical Surface", (right_x, 240), Colors.GRAY, self.font_medium)
        self.draw_glow_text("J-36: 200 m²", (right_x, 300), Colors.LASER_GREEN, self.font_medium)
        
        # Check mark
        pygame.draw.line(self.screen, Colors.LASER_GREEN, (right_x - 40, 400), (right_x - 10, 450), 5)
        pygame.draw.line(self.screen, Colors.LASER_GREEN, (right_x - 10, 450), (right_x + 50, 350), 5)
        self.draw_glow_text("DETECTS", (right_x, 500), Colors.LASER_GREEN, self.font_title)
        
        # VS divider
        pygame.draw.line(self.screen, Colors.GOLD, (WIDTH // 2, 150), (WIDTH // 2, 550), 3)
        self.draw_glow_text("VS", (WIDTH // 2, 350), Colors.GOLD, self.font_huge)
        
        # Bottom comparison
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            self.draw_glow_text("4,000,000× DIFFERENCE", (WIDTH // 2, HEIGHT - 150),
                               Colors.GOLD, self.font_huge, alpha)
    
    def draw_ch1_physics_preview(self, progress: float):
        """Chapter 1, Segment 5: Physics preview"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("PHYSICS-BASED DETECTION", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Formula previews
        formulas = [
            ("E = hf = hc/λ", "Photon Energy", 0.1),
            ("KE = hf - φ", "Photoelectric Effect", 0.25),
            ("I(z) = I₀·e^(-αz)", "Beer-Lambert Law", 0.4),
            ("σ = 4πR²|Es|²/|Ei|²", "Radar Cross Section", 0.55),
        ]
        
        y_start = 200
        for formula, name, threshold in formulas:
            if progress > threshold:
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + formulas.index((formula, name, threshold)) * 120
                
                # Formula box
                pygame.draw.rect(self.screen, Colors.PHOTON_BLUE,
                               (WIDTH // 2 - 350, y - 10, 400, 70), 2)
                self.draw_glow_text(formula, (WIDTH // 2 - 150, y + 25),
                                   Colors.WHITE, self.font_formula if hasattr(self, 'font_formula') else self.font_title, alpha)
                self.draw_glow_text(name, (WIDTH // 2 + 250, y + 25),
                                   Colors.GOLD, self.font_medium, alpha)
        
        # Promise
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 400, HEIGHT - 180, 800, 100), 3)
            self.draw_glow_text("EVERY FORMULA IS REAL", (WIDTH // 2, HEIGHT - 150),
                               Colors.GOLD, self.font_large, alpha)
            self.draw_glow_text("No speculation. Only proven science.",
                               (WIDTH // 2, HEIGHT - 100), Colors.WHITE, self.font_medium, alpha)
    
    # ============ CHAPTER 2 SCENES ============
    def draw_ch2_title(self, progress: float):
        """Chapter 2, Segment 0: Chapter title"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        # Chapter number
        self.draw_glow_text("CHAPTER 2", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("SYSTEM ARCHITECTURE", (WIDTH // 2, HEIGHT // 2 + 20),
                               Colors.PHOTON_BLUE, self.font_large, alpha)
        
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 2)
            self.draw_glow_text("The physical design of QEMWS",
                               (WIDTH // 2, HEIGHT // 2 + 100), Colors.WHITE,
                               self.font_medium, alpha)
    
    def draw_ch2_components(self, progress: float):
        """Chapter 2, Segment 1: Three components"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THREE PRIMARY COMPONENTS", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        components = [
            ("1. QUANTUM PHOTON EMITTER", Colors.EMITTER, 0.1),
            ("2. METAMATERIAL ANTENNA ARRAY", Colors.ANTENNA, 0.35),
            ("3. QUANTUM SIGNAL PROCESSOR", Colors.PROCESSOR, 0.6),
        ]
        
        y_start = 250
        for text, color, threshold in components:
            if progress > threshold:
                idx = components.index((text, color, threshold))
                alpha = min(1.0, (progress - threshold) * 2)
                y = y_start + idx * 180
                
                # Component box
                box_width = 800
                pygame.draw.rect(self.screen, color,
                               (WIDTH // 2 - box_width // 2, y - 30, box_width, 100), 3)
                
                self.draw_glow_text(text, (WIDTH // 2, y + 20), color, self.font_title, alpha)
        
        # Connection arrows
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            # Draw arrows between components
            pygame.draw.line(self.screen, Colors.WHITE,
                           (WIDTH // 2, y_start + 70), (WIDTH // 2, y_start + 150), 3)
            pygame.draw.line(self.screen, Colors.WHITE,
                           (WIDTH // 2, y_start + 250), (WIDTH // 2, y_start + 330), 3)
    
    def draw_ch2_emitter(self, progress: float):
        """Chapter 2, Segment 2: Photon emitter"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("QUANTUM PHOTON EMITTER", (WIDTH // 2, 80),
                           Colors.EMITTER, self.font_large)
        
        # Emitter visualization
        cx, cy = WIDTH // 2, HEIGHT // 2
        
        # Emitter body
        pygame.draw.rect(self.screen, Colors.EMITTER,
                        (cx - 100, cy - 50, 200, 100))
        pygame.draw.rect(self.screen, Colors.WHITE,
                        (cx - 100, cy - 50, 200, 100), 3)
        self.draw_glow_text("EMITTER", (cx, cy), Colors.VOID, self.font_medium)
        
        # Photon beams
        if progress > 0.2:
            beam_length = int(300 * min(1.0, (progress - 0.2) * 2))
            
            # Multiple beams
            for angle in [-0.3, 0, 0.3]:
                end_x = cx + 100 + int(math.cos(angle) * beam_length)
                end_y = cy + int(math.sin(angle) * beam_length)
                
                # Beam line
                pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                               (cx + 100, cy), (end_x, end_y), 4)
                
                # Photon particles
                if self.frame % 10 == 0:
                    self.particles.append({
                        'x': cx + 100, 'y': cy,
                        'vx': math.cos(angle) * 8,
                        'vy': math.sin(angle) * 8,
                        'life': 60, 'color': Colors.PHOTON_BLUE
                    })
        
        # Specifications
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            specs = [
                "• Coherent photon beam generation",
                "• Wavelength: 400-700nm (aerial)",
                "• Wavelength: 470nm (underwater)",
                "• High photon flux density",
            ]
            for i, spec in enumerate(specs):
                self.draw_text_left(spec, (100, HEIGHT - 250 + i * 40),
                                   Colors.WHITE, self.font_small, alpha)
    
    def draw_ch2_wavelength(self, progress: float):
        """Chapter 2, Segment 3: Wavelength selection"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("WAVELENGTH SELECTION", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Spectrum bar
        spectrum_y = 250
        spectrum_width = 800
        for i in range(spectrum_width):
            wavelength = 380 + (i / spectrum_width) * 380
            color = self.wavelength_to_rgb(wavelength)
            x = WIDTH // 2 - spectrum_width // 2 + i
            pygame.draw.line(self.screen, color, (x, spectrum_y - 30), (x, spectrum_y + 30))
        
        # Labels
        self.draw_glow_text("380nm", (WIDTH // 2 - 450, spectrum_y), Colors.WHITE, self.font_small)
        self.draw_glow_text("760nm", (WIDTH // 2 + 450, spectrum_y), Colors.WHITE, self.font_small)
        self.draw_glow_text("VISIBLE SPECTRUM", (WIDTH // 2, spectrum_y - 70),
                           Colors.WHITE, self.font_medium)
        
        # Application boxes
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            
            # Aerial
            pygame.draw.rect(self.screen, Colors.PHOTON_BLUE,
                           (WIDTH // 4 - 200, 400, 400, 150), 3)
            self.draw_glow_text("AERIAL DETECTION", (WIDTH // 4, 430),
                               Colors.PHOTON_BLUE, self.font_title, alpha)
            self.draw_glow_text("400-700 nm", (WIDTH // 4, 480),
                               Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("Full visible spectrum", (WIDTH // 4, 520),
                               Colors.GRAY, self.font_small, alpha)
        
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            
            # Underwater
            pygame.draw.rect(self.screen, Colors.ANTENNA,
                           (3 * WIDTH // 4 - 200, 400, 400, 150), 3)
            self.draw_glow_text("UNDERWATER DETECTION", (3 * WIDTH // 4, 430),
                               Colors.ANTENNA, self.font_title, alpha)
            self.draw_glow_text("470 nm (Blue-Green)", (3 * WIDTH // 4, 480),
                               Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("Optimal water penetration", (3 * WIDTH // 4, 520),
                               Colors.GRAY, self.font_small, alpha)
        
        # Why explanation
        if progress > 0.75:
            alpha = min(1.0, (progress - 0.75) * 4)
            self.draw_glow_text("Physics determines optimal wavelength - not arbitrary!",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch2_metamaterial(self, progress: float):
        """Chapter 2, Segment 4: Metamaterial intro"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("METAMATERIAL ANTENNA ARRAY", (WIDTH // 2, 80),
                           Colors.ANTENNA, self.font_large)
        
        # Metamaterial structure visualization
        cx, cy = WIDTH // 2, HEIGHT // 2
        cell_size = 40
        grid_size = 8
        
        for i in range(grid_size):
            for j in range(grid_size):
                x = cx - (grid_size * cell_size) // 2 + i * cell_size + cell_size // 2
                y = cy - (grid_size * cell_size) // 2 + j * cell_size + cell_size // 2
                
                # Animated phase
                phase = math.sin(self.frame * 0.05 + i * 0.3 + j * 0.3)
                size = int(15 + 5 * phase)
                
                # Cell structure
                pygame.draw.rect(self.screen, Colors.GRID,
                               (x - cell_size//2, y - cell_size//2, cell_size, cell_size), 1)
                
                # Inner element
                color = (
                    int(100 + 100 * (phase + 1) / 2),
                    int(200 + 55 * (phase + 1) / 2),
                    255
                )
                pygame.draw.circle(self.screen, color, (x, y), size)
        
        # Definition
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("Artificially engineered electromagnetic structures",
                               (WIDTH // 2, HEIGHT - 200), Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("Properties NOT found in nature",
                               (WIDTH // 2, HEIGHT - 150), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch2_metamaterial_detail(self, progress: float):
        """Chapter 2, Segment 5: Metamaterial closeup"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("SUB-WAVELENGTH MANIPULATION", (WIDTH // 2, 80),
                           Colors.ANTENNA, self.font_large)
        
        # Wave interaction visualization
        cy = HEIGHT // 2
        
        # Incoming wave
        wave_points = []
        for x in range(100, WIDTH // 2 - 100, 5):
            y = cy + 50 * math.sin((x - self.frame * 3) * 0.03)
            wave_points.append((x, y))
        
        if len(wave_points) > 1:
            pygame.draw.lines(self.screen, Colors.PHOTON_BLUE, False, wave_points, 3)
        
        # Metamaterial barrier
        pygame.draw.rect(self.screen, Colors.ANTENNA,
                        (WIDTH // 2 - 50, cy - 150, 100, 300), 0)
        pygame.draw.rect(self.screen, Colors.WHITE,
                        (WIDTH // 2 - 50, cy - 150, 100, 300), 3)
        self.draw_glow_text("META", (WIDTH // 2, cy - 50), Colors.VOID, self.font_small)
        self.draw_glow_text("MATERIAL", (WIDTH // 2, cy + 50), Colors.VOID, self.font_small)
        
        # Output wave (modified)
        wave_points2 = []
        for x in range(WIDTH // 2 + 100, WIDTH - 100, 5):
            # Modified wave - enhanced detection
            y = cy + 30 * math.sin((x - self.frame * 3) * 0.05) * math.sin((x - WIDTH//2) * 0.01)
            wave_points2.append((x, y))
        
        if len(wave_points2) > 1:
            pygame.draw.lines(self.screen, Colors.LASER_GREEN, False, wave_points2, 3)
        
        # Labels
        self.draw_glow_text("INCOMING PHOTONS", (250, cy - 200), Colors.PHOTON_BLUE, self.font_medium)
        self.draw_glow_text("ENHANCED SIGNAL", (WIDTH - 250, cy - 200), Colors.LASER_GREEN, self.font_medium)
        
        # Capability
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            self.draw_glow_text("Detects extremely small photon variations",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_medium, alpha)
    
    def draw_ch2_processor(self, progress: float):
        """Chapter 2, Segment 6: Signal processor"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("QUANTUM SIGNAL PROCESSOR", (WIDTH // 2, 80),
                           Colors.PROCESSOR, self.font_large)
        
        # Processor visualization
        cx, cy = WIDTH // 2, HEIGHT // 2 - 50
        
        # Input signals (left)
        for i in range(4):
            y = cy - 100 + i * 70
            # Signal line
            pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                           (200, y), (cx - 150, y), 2)
            # Arrow
            pygame.draw.polygon(self.screen, Colors.PHOTON_BLUE,
                              [(cx - 150, y - 10), (cx - 150, y + 10), (cx - 130, y)])
        
        # Processor box
        pygame.draw.rect(self.screen, Colors.PROCESSOR,
                        (cx - 120, cy - 120, 240, 240))
        pygame.draw.rect(self.screen, Colors.WHITE,
                        (cx - 120, cy - 120, 240, 240), 3)
        
        # Processing animation
        if progress > 0.2:
            for i in range(5):
                angle = self.frame * 0.1 + i * math.pi * 2 / 5
                px = cx + int(60 * math.cos(angle))
                py = cy + int(60 * math.sin(angle))
                pygame.draw.circle(self.screen, Colors.WHITE, (px, py), 8)
        
        self.draw_glow_text("QUANTUM", (cx, cy - 30), Colors.WHITE, self.font_medium)
        self.draw_glow_text("PROCESSOR", (cx, cy + 30), Colors.WHITE, self.font_medium)
        
        # Output (right)
        pygame.draw.line(self.screen, Colors.LASER_GREEN,
                        (cx + 120, cy), (WIDTH - 200, cy), 3)
        pygame.draw.polygon(self.screen, Colors.LASER_GREEN,
                          [(WIDTH - 200, cy - 15), (WIDTH - 200, cy + 15), (WIDTH - 170, cy)])
        
        # Output data
        if progress > 0.4:
            alpha = min(1.0, (progress - 0.4) * 2)
            outputs = [
                "• Target Material Identified",
                "• Distance Calculated",
                "• Velocity Determined",
                "• Aircraft Type Classified",
            ]
            for i, output in enumerate(outputs):
                self.draw_text_left(output, (WIDTH - 400, cy - 80 + i * 45),
                                   Colors.LASER_GREEN, self.font_small, alpha)
    
    def draw_ch2_platforms(self, progress: float):
        """Chapter 2, Segment 7: Platform variants"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("DEPLOYMENT PLATFORMS", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        platforms = [
            ("GROUND", "Mobile radar vehicle", Colors.LASER_GREEN, WIDTH // 5),
            ("NAVAL", "Ship-mounted array", Colors.ANTENNA, 2 * WIDTH // 5),
            ("AIRBORNE", "Aircraft platform", Colors.PHOTON_BLUE, 3 * WIDTH // 5),
            ("SATELLITE", "Space-based system", Colors.PROCESSOR, 4 * WIDTH // 5),
        ]
        
        for name, desc, color, x in platforms:
            idx = platforms.index((name, desc, color, x))
            if progress > idx * 0.15:
                alpha = min(1.0, (progress - idx * 0.15) * 3)
                
                # Platform icon (simple shapes)
                y = HEIGHT // 2
                
                if name == "GROUND":
                    # Vehicle shape
                    pygame.draw.rect(self.screen, color, (x - 50, y - 20, 100, 40))
                    pygame.draw.circle(self.screen, color, (x - 30, y + 30), 15)
                    pygame.draw.circle(self.screen, color, (x + 30, y + 30), 15)
                elif name == "NAVAL":
                    # Ship shape
                    points = [(x - 60, y), (x + 60, y), (x + 40, y + 30), (x - 40, y + 30)]
                    pygame.draw.polygon(self.screen, color, points)
                    pygame.draw.rect(self.screen, color, (x - 20, y - 40, 40, 40))
                elif name == "AIRBORNE":
                    # Aircraft shape
                    points = [(x + 50, y), (x - 30, y - 30), (x - 50, y), (x - 30, y + 30)]
                    pygame.draw.polygon(self.screen, color, points)
                elif name == "SATELLITE":
                    # Satellite shape
                    pygame.draw.rect(self.screen, color, (x - 15, y - 30, 30, 60))
                    pygame.draw.rect(self.screen, color, (x - 60, y - 10, 120, 20))
                
                self.draw_glow_text(name, (x, y + 100), color, self.font_title, alpha)
                self.draw_glow_text(desc, (x, y + 140), Colors.GRAY, self.font_small, alpha)
        
        # Footer
        if progress > 0.8:
            alpha = min(1.0, (progress - 0.8) * 5)
            self.draw_glow_text("Each variant optimized for its domain",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_medium, alpha)
    
    def wavelength_to_rgb(self, wavelength):
        """Convert wavelength to RGB"""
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
        
        # Check for narration triggers
        chapter, segment, progress = self.get_chapter_segment()
        
        # Start narration at beginning of each segment
        if progress < 0.05:  # First 5% of segment
            self.start_narration(chapter, segment)
        
        return self.frame < self.total_frames
    
    def draw(self):
        chapter, segment, progress = self.get_chapter_segment()
        
        # Route to appropriate drawing function
        if chapter == 1:
            draw_funcs = [
                self.draw_ch1_intro,
                self.draw_ch1_breakthrough,
                self.draw_ch1_radar_history,
                self.draw_ch1_stealth,
                self.draw_ch1_qemws_approach,
                self.draw_ch1_physics_preview,
            ]
            if segment < len(draw_funcs):
                draw_funcs[segment](progress)
        else:  # Chapter 2
            draw_funcs = [
                self.draw_ch2_title,
                self.draw_ch2_components,
                self.draw_ch2_emitter,
                self.draw_ch2_wavelength,
                self.draw_ch2_metamaterial,
                self.draw_ch2_metamaterial_detail,
                self.draw_ch2_processor,
                self.draw_ch2_platforms,
            ]
            if segment < len(draw_funcs):
                draw_funcs[segment](progress)
        
        # Draw particles
        for p in self.particles:
            alpha = p['life'] / 90
            r, g, b = p['color']
            color = (int(r * alpha), int(g * alpha), int(b * alpha))
            pygame.draw.circle(self.screen, color, (int(p['x']), int(p['y'])), 3)
        
        # Draw subtitle
        if hasattr(self, 'current_narration') and self.current_narration:
            self.draw_subtitle(self.current_narration)
        
        # Draw progress bar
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
        
        # Cleanup
        if self.narrator:
            self.narrator.stop()
        pygame.quit()


def main():
    print()
    print("╔════════════════════════════════════════════════════════════════════╗")
    print("║                                                                    ║")
    print("║         QEMWS DOCUMENTARY - CHAPTERS 1 & 2 (5 minutes)            ║")
    print("║                                                                    ║")
    print("║  Chapter 1: Introduction to QEMWS (2 min)                         ║")
    print("║  Chapter 2: System Architecture (3 min)                           ║")
    print("║                                                                    ║")
    print("║  Controls:                                                         ║")
    print("║    ESC        = Exit                                               ║")
    print("║    SPACE      = Skip forward 5 seconds                             ║")
    print("║    LEFT/RIGHT = Navigate (10 seconds)                              ║")
    print("║                                                                    ║")
    print("║  With synchronized audio narration                                 ║")
    print("║                                                                    ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    
    doc = DocumentaryChapter1_2()
    doc.run()


if __name__ == "__main__":
    main()
