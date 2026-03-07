"""
QEMWS DOCUMENTARY - CHAPTERS 5 & 6
===================================

Chapter 5: Underwater Detection Physics (2 minutes)
Chapter 6: Defeating Stealth Technology (2 minutes)

With synchronized audio narration.
"""

import pygame
import pygame.gfxdraw
import math
import random
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

pygame.init()
pygame.font.init()

WIDTH, HEIGHT = 1920, 1080
FPS = 60

class Colors:
    VOID = (5, 8, 15)
    DARK_BLUE = (10, 20, 45)
    OCEAN_DARK = (5, 25, 50)
    OCEAN_MID = (15, 60, 100)
    GRID = (20, 35, 60)
    
    GOLD = (255, 215, 0)
    WHITE = (255, 255, 255)
    GRAY = (150, 150, 150)
    
    PHOTON_BLUE = (80, 200, 255)
    QUANTUM_PURPLE = (180, 100, 255)
    LASER_GREEN = (50, 255, 100)
    WARNING_RED = (255, 80, 60)
    
    WATER_LIGHT = (100, 180, 220)
    SUBMARINE_GRAY = (60, 70, 80)

try:
    from audio_engine import NarrationEngine, create_full_script
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False


class DocumentaryChapter5_6:
    """
    Chapters 5-6: Underwater & Stealth Defeat
    Total: 4 minutes
    """
    
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("QEMWS Documentary - Chapters 5-6")
        self.clock = pygame.time.Clock()
        
        self.font_huge = pygame.font.Font(None, 120)
        self.font_large = pygame.font.Font(None, 80)
        self.font_title = pygame.font.Font(None, 72)
        self.font_formula = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        
        self.frame = 0
        self.particles = []
        self.bubbles = []
        
        # Chapter 5: 0 - 7200 (2 min)
        # Chapter 6: 7200 - 14400 (2 min)
        self.total_frames = 14400
        
        # Chapter 5 segments
        self.ch5_segments = [
            (0, 500),       # Title
            (500, 1400),    # Challenge intro
            (1400, 2400),   # Beer-Lambert
            (2400, 3500),   # Formula explanation
            (3500, 4600),   # Blue-green window
            (4600, 5700),   # Absorption bars
            (5700, 6500),   # Kelvin wake
            (6500, 7200),   # Detection capability
        ]
        
        # Chapter 6 segments
        self.ch6_segments = [
            (0, 500),       # Title
            (500, 1400),    # Stealth explained
            (1400, 2400),   # Shape stealth
            (2400, 3500),   # Material stealth
            (3500, 4500),   # QEMWS counter 1
            (4500, 5500),   # QEMWS counter 2
            (5500, 6400),   # Math proof
            (6400, 7200),   # Conclusion
        ]
        
        if AUDIO_AVAILABLE:
            self.narrator = NarrationEngine(rate=145)
            self.script = create_full_script()
            self.current_narration = ""
        else:
            self.narrator = None
            self.script = None
            self.current_narration = ""
    
    def get_chapter_segment(self):
        if self.frame < 7200:
            rel_frame = self.frame
            for i, (start, end) in enumerate(self.ch5_segments):
                if start <= rel_frame < end:
                    return 5, i, (rel_frame - start) / (end - start)
            return 5, len(self.ch5_segments) - 1, 1.0
        else:
            rel_frame = self.frame - 7200
            for i, (start, end) in enumerate(self.ch6_segments):
                if start <= rel_frame < end:
                    return 6, i, (rel_frame - start) / (end - start)
            return 6, len(self.ch6_segments) - 1, 1.0
    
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
    
    def draw_ocean_gradient(self, surface_y=200):
        for y in range(surface_y, HEIGHT):
            depth = (y - surface_y) / (HEIGHT - surface_y)
            r = int(10 + 5 * (1 - depth))
            g = int(60 - 35 * depth)
            b = int(100 - 50 * depth)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WIDTH, y))
        
        # Surface line
        pygame.draw.line(self.screen, Colors.WATER_LIGHT, (0, surface_y), (WIDTH, surface_y), 2)
    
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
        
        ch5_end = 7200 / self.total_frames
        pygame.draw.line(self.screen, Colors.GOLD,
                        (100 + int((WIDTH - 200) * ch5_end), bar_y - 5),
                        (100 + int((WIDTH - 200) * ch5_end), bar_y + 13), 2)
        
        seconds = self.frame // FPS
        time_text = f"{seconds // 60}:{seconds % 60:02d} / 4:00"
        time_surf = self.font_small.render(time_text, True, Colors.GRAY)
        self.screen.blit(time_surf, (WIDTH - 180, bar_y - 5))
        
        chapter = 5 if self.frame < 7200 else 6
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
    
    def draw_submarine(self, x, y, scale=1.0):
        """Draw submarine silhouette"""
        w = int(180 * scale)
        h = int(50 * scale)
        
        # Hull
        hull = pygame.Rect(x - w // 2, y - h // 2, w, h)
        pygame.draw.ellipse(self.screen, Colors.SUBMARINE_GRAY, hull)
        
        # Conning tower
        tower_w = int(30 * scale)
        tower_h = int(35 * scale)
        pygame.draw.rect(self.screen, Colors.SUBMARINE_GRAY,
                        (x - tower_w // 2, y - h // 2 - tower_h + 10, tower_w, tower_h))
        
        # Propeller
        pygame.draw.ellipse(self.screen, Colors.SUBMARINE_GRAY,
                          (x + w // 2 - 10, y - 15, int(25 * scale), int(30 * scale)))
    
    def draw_bubbles(self):
        # Add new bubbles
        if random.random() < 0.1:
            self.bubbles.append({
                'x': random.randint(100, WIDTH - 100),
                'y': HEIGHT - 50,
                'size': random.randint(3, 8),
                'speed': random.uniform(1, 3),
            })
        
        # Update and draw
        for b in self.bubbles[:]:
            b['y'] -= b['speed']
            b['x'] += random.uniform(-0.5, 0.5)
            
            if b['y'] < 200:
                self.bubbles.remove(b)
            else:
                alpha = min(1.0, (HEIGHT - b['y']) / 400)
                color = (int(100 * alpha), int(180 * alpha), int(220 * alpha))
                pygame.draw.circle(self.screen, color, (int(b['x']), int(b['y'])), b['size'])
    
    # ============ CHAPTER 5: UNDERWATER PHYSICS ============
    def draw_ch5_title(self, progress):
        self.screen.fill(Colors.VOID)
        self.draw_ocean_gradient(100)
        
        self.draw_glow_text("CHAPTER 5", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("UNDERWATER DETECTION PHYSICS",
                               (WIDTH // 2, HEIGHT // 2 + 20), Colors.WATER_LIGHT,
                               self.font_large, alpha)
    
    def draw_ch5_challenge(self, progress):
        """Underwater challenge intro"""
        self.screen.fill(Colors.VOID)
        self.draw_ocean_gradient(200)
        
        self.draw_glow_text("THE UNDERWATER CHALLENGE", (WIDTH // 2, 100),
                           Colors.WATER_LIGHT, self.font_large)
        
        # Show submarine
        sub_y = 400 + 30 * math.sin(self.frame * 0.02)
        self.draw_submarine(WIDTH // 2, sub_y)
        
        # Challenge points
        if progress > 0.3:
            points = [
                ("Water absorbs electromagnetic waves", Colors.WARNING_RED),
                ("Traditional radar doesn't work underwater", Colors.WARNING_RED),
                ("Submarines can hide for months", Colors.WARNING_RED),
            ]
            
            y_start = HEIGHT // 2 + 120
            for i, (text, color) in enumerate(points):
                alpha = min(1.0, (progress - 0.3 - i * 0.15) * 3)
                if alpha > 0:
                    self.draw_glow_text(text, (WIDTH // 2, y_start + i * 60),
                                       color, self.font_medium, alpha)
        
        self.draw_bubbles()
    
    def draw_ch5_beer_lambert(self, progress):
        """Beer-Lambert Law"""
        self.screen.fill(Colors.VOID)
        self.draw_ocean_gradient(150)
        
        self.draw_glow_text("BEER-LAMBERT LAW", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Formula
        if progress > 0.15:
            self.draw_formula_box("I(z) = I₀ × e^(-αz)", (WIDTH // 2, HEIGHT // 2 - 100),
                                 Colors.WHITE, Colors.WATER_LIGHT)
        
        # Visual: Light penetration
        if progress > 0.35:
            light_x = WIDTH // 2
            
            # Light beam getting weaker
            for y in range(200, 700, 5):
                depth = (y - 200) / 500
                intensity = math.exp(-2 * depth)
                color = (int(80 * intensity), int(200 * intensity), int(255 * intensity))
                width = int(100 * intensity) + 5
                
                pygame.draw.line(self.screen, color,
                               (light_x - width // 2, y), (light_x + width // 2, y))
            
            # Intensity labels
            self.draw_glow_text("100%", (light_x + 100, 220), Colors.WHITE, self.font_small)
            self.draw_glow_text("37%", (light_x + 80, 400), Colors.GRAY, self.font_small)
            self.draw_glow_text("14%", (light_x + 60, 550), Colors.GRAY, self.font_small)
        
        self.draw_bubbles()
    
    def draw_ch5_formula_explanation(self, progress):
        """Formula variables"""
        self.screen.fill(Colors.VOID)
        self.draw_ocean_gradient(150)
        
        self.draw_glow_text("LIGHT ABSORPTION FORMULA", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        variables = [
            ("I(z)", "Intensity at depth z", Colors.PHOTON_BLUE, 0.1),
            ("I₀", "Initial intensity", Colors.GOLD, 0.25),
            ("α", "Absorption coefficient", Colors.WARNING_RED, 0.4),
            ("z", "Depth in water", Colors.WATER_LIGHT, 0.55),
        ]
        
        y_start = 200
        for symbol, desc, color, threshold in variables:
            if progress > threshold:
                idx = variables.index((symbol, desc, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 90
                
                # Symbol box
                pygame.draw.rect(self.screen, color, (200, y - 25, 100, 60), 3)
                self.draw_glow_text(symbol, (250, y + 5), color, self.font_title, alpha)
                
                # Description
                self.draw_glow_text(f"= {desc}", (550, y + 5), Colors.WHITE, self.font_medium, alpha)
        
        # Key insight
        if progress > 0.75:
            alpha = min(1.0, (progress - 0.75) * 4)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 400, HEIGHT - 200, 800, 80), 3)
            self.draw_glow_text("Absorption depends on WAVELENGTH",
                               (WIDTH // 2, HEIGHT - 160), Colors.GOLD, self.font_title, alpha)
        
        self.draw_bubbles()
    
    def draw_ch5_blue_green_window(self, progress):
        """Blue-green optical window"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE BLUE-GREEN OPTICAL WINDOW", (WIDTH // 2, 80),
                           Colors.LASER_GREEN, self.font_large)
        
        # Spectrum
        spectrum_y = HEIGHT // 2 - 50
        spectrum_width = 800
        
        for i in range(spectrum_width):
            wavelength = 380 + (i / spectrum_width) * 400
            color = self.wavelength_to_rgb(wavelength)
            x = WIDTH // 2 - spectrum_width // 2 + i
            pygame.draw.line(self.screen, color, (x, spectrum_y - 30), (x, spectrum_y + 30))
        
        # Window highlight (450-550nm)
        if progress > 0.3:
            window_start = int((450 - 380) / 400 * spectrum_width)
            window_end = int((550 - 380) / 400 * spectrum_width)
            
            x_start = WIDTH // 2 - spectrum_width // 2 + window_start
            x_end = WIDTH // 2 - spectrum_width // 2 + window_end
            
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (x_start, spectrum_y - 40, x_end - x_start, 80), 3)
            
            self.draw_glow_text("OPTIMAL RANGE", (x_start + (x_end - x_start) // 2, spectrum_y + 70),
                               Colors.GOLD, self.font_medium)
            self.draw_glow_text("450-550 nm", (x_start + (x_end - x_start) // 2, spectrum_y + 110),
                               Colors.LASER_GREEN, self.font_medium)
        
        # Labels
        self.draw_glow_text("380nm", (WIDTH // 2 - spectrum_width // 2 - 50, spectrum_y),
                           Colors.WHITE, self.font_small)
        self.draw_glow_text("780nm", (WIDTH // 2 + spectrum_width // 2 + 50, spectrum_y),
                           Colors.WHITE, self.font_small)
        
        # Key point
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 2.5)
            self.draw_glow_text("Blue-green light penetrates deepest in seawater",
                               (WIDTH // 2, HEIGHT - 100), Colors.WATER_LIGHT, self.font_title, alpha)
    
    def draw_ch5_absorption_bars(self, progress):
        """Wavelength absorption visualization"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("LIGHT PENETRATION BY WAVELENGTH", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        wavelengths = [
            ("UV (300nm)", 5, Colors.QUANTUM_PURPLE),
            ("Blue (450nm)", 95, Colors.PHOTON_BLUE),
            ("Green (550nm)", 80, Colors.LASER_GREEN),
            ("Yellow (580nm)", 40, (255, 230, 50)),
            ("Red (650nm)", 10, Colors.WARNING_RED),
            ("IR (850nm)", 2, (100, 50, 50)),
        ]
        
        bar_width = 120
        bar_max_height = 400
        start_x = 150
        
        for i, (label, penetration, color) in enumerate(wavelengths):
            x = start_x + i * (bar_width + 50)
            
            if progress > i * 0.1:
                alpha = min(1.0, (progress - i * 0.1) * 3)
                
                # Bar
                bar_height = int(bar_max_height * penetration / 100 * alpha)
                bar_y = HEIGHT // 2 + 100 - bar_height
                
                pygame.draw.rect(self.screen, color, (x, bar_y, bar_width, bar_height))
                pygame.draw.rect(self.screen, Colors.WHITE, (x, bar_y, bar_width, bar_height), 2)
                
                # Label
                self.draw_glow_text(label, (x + bar_width // 2, HEIGHT // 2 + 150),
                                   Colors.WHITE, self.font_small, alpha)
                
                # Percentage
                self.draw_glow_text(f"{penetration}m", (x + bar_width // 2, bar_y - 30),
                                   color, self.font_medium, alpha)
        
        # Legend
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 2.5)
            self.draw_glow_text("Depth (meters) light reaches before 90% absorption",
                               (WIDTH // 2, HEIGHT - 80), Colors.GRAY, self.font_small, alpha)
    
    def draw_ch5_kelvin_wake(self, progress):
        """Kelvin wake detection"""
        self.screen.fill(Colors.VOID)
        self.draw_ocean_gradient(100)
        
        self.draw_glow_text("KELVIN WAKE DETECTION", (WIDTH // 2, 60),
                           Colors.GOLD, self.font_large)
        
        # Submarine moving underwater
        sub_x = int(400 + progress * 600)
        sub_y = 350
        self.draw_submarine(sub_x, sub_y, 0.8)
        
        # Kelvin wake pattern on surface
        if progress > 0.2:
            wake_start = max(200, sub_x - 500)
            
            # V-shaped wake
            for x in range(wake_start, sub_x, 5):
                dist = sub_x - x
                wave_height = 4 * math.sin(dist * 0.03) * (1 - dist / 600)
                
                angle = 19.47 * math.pi / 180
                y_upper = 100 - int(dist * math.tan(angle)) - wave_height
                y_lower = 100 + int(dist * math.tan(angle)) + wave_height
                
                alpha = 1 - dist / 600
                color = (int(100 * alpha), int(180 * alpha), int(220 * alpha))
                
                pygame.draw.circle(self.screen, color, (x, int(y_upper)), 2)
                pygame.draw.circle(self.screen, color, (x, int(y_lower)), 2)
        
        # Labels
        if progress > 0.4:
            self.draw_glow_text("Surface wake reveals submarine position",
                               (WIDTH // 2, 180), Colors.WARNING_RED, self.font_medium)
        
        if progress > 0.6:
            self.draw_glow_text("19.47° Kelvin angle - universal constant",
                               (WIDTH // 2, HEIGHT - 150), Colors.GOLD, self.font_medium)
        
        self.draw_bubbles()
    
    def draw_ch5_detection_capability(self, progress):
        """Detection capability summary"""
        self.screen.fill(Colors.VOID)
        self.draw_ocean_gradient(150)
        
        self.draw_glow_text("QEMWS UNDERWATER CAPABILITIES", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        capabilities = [
            ("Satellite-based blue-green laser", Colors.PHOTON_BLUE, 0.1),
            ("Penetrates up to 200m depth", Colors.LASER_GREEN, 0.25),
            ("Detects submarine hull and wake", Colors.GOLD, 0.4),
            ("Works through cloud cover", Colors.WATER_LIGHT, 0.55),
            ("24/7 ocean surveillance", Colors.WARNING_RED, 0.7),
        ]
        
        y_start = 200
        for text, color, threshold in capabilities:
            if progress > threshold:
                idx = capabilities.index((text, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 80
                
                pygame.draw.circle(self.screen, color, (250, y), 12)
                self.draw_glow_text(text, (WIDTH // 2 + 50, y),
                                   Colors.WHITE, self.font_title, alpha)
        
        # Submarine visual
        self.draw_submarine(WIDTH // 2, HEIGHT - 250, 0.6)
        
        self.draw_bubbles()
    
    # ============ CHAPTER 6: DEFEATING STEALTH ============
    def draw_ch6_title(self, progress):
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("CHAPTER 6", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("DEFEATING STEALTH TECHNOLOGY",
                               (WIDTH // 2, HEIGHT // 2 + 20), Colors.WARNING_RED,
                               self.font_large, alpha)
    
    def draw_ch6_stealth_explained(self, progress):
        """How stealth works"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("HOW STEALTH WORKS", (WIDTH // 2, 80),
                           Colors.WARNING_RED, self.font_large)
        
        # Stealth aircraft
        cx, cy = WIDTH // 2, HEIGHT // 2 - 50
        
        # Angular stealth shape
        points = [
            (cx + 150, cy),
            (cx - 50, cy - 100),
            (cx - 130, cy - 30),
            (cx - 100, cy),
            (cx - 130, cy + 30),
            (cx - 50, cy + 100),
        ]
        pygame.draw.polygon(self.screen, (50, 55, 60), points)
        pygame.draw.polygon(self.screen, Colors.WARNING_RED, points, 2)
        
        # Incoming radar waves
        for i in range(5):
            t = (self.frame * 3 + i * 50) % 300
            start_x = 100 + i * 40
            start_y = 180 + i * 40
            
            end_x = start_x + t
            end_y = start_y + t * 0.5
            
            if end_x < cx - 100:
                pygame.draw.circle(self.screen, Colors.LASER_GREEN, (end_x, int(end_y)), 4)
        
        # Deflected waves (not back to source)
        if progress > 0.4:
            for i in range(5):
                angle = 0.5 + i * 0.3
                sx = cx + int(80 * math.cos(angle))
                sy = cy + int(80 * math.sin(angle))
                ex = sx + int(200 * math.cos(angle + 0.8))
                ey = sy + int(200 * math.sin(angle + 0.8))
                pygame.draw.line(self.screen, Colors.LASER_GREEN, (sx, sy), (ex, ey), 2)
        
        # Explanation
        if progress > 0.5:
            alpha = min(1.0, (progress - 0.5) * 2)
            self.draw_glow_text("Stealth deflects radar AWAY from receiver",
                               (WIDTH // 2, HEIGHT - 150), Colors.WHITE, self.font_medium, alpha)
            self.draw_glow_text("Very little signal returns to radar",
                               (WIDTH // 2, HEIGHT - 100), Colors.WARNING_RED, self.font_medium, alpha)
    
    def draw_ch6_shape_stealth(self, progress):
        """Shape-based stealth"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("TECHNIQUE 1: SHAPING", (WIDTH // 2, 80),
                           Colors.QUANTUM_PURPLE, self.font_large)
        
        # Normal aircraft (left)
        pygame.draw.rect(self.screen, Colors.GRAY, (200, HEIGHT // 2 - 30, 200, 60))
        pygame.draw.polygon(self.screen, Colors.GRAY, 
                          [(400, HEIGHT // 2 - 30), (500, HEIGHT // 2), (400, HEIGHT // 2 + 30)])
        self.draw_glow_text("CONVENTIONAL", (300, HEIGHT // 2 + 80),
                           Colors.GRAY, self.font_medium)
        
        if progress > 0.2:
            self.draw_glow_text("RCS = 10 m²", (300, HEIGHT // 2 + 130),
                               Colors.WARNING_RED, self.font_title)
        
        # Stealth aircraft (right)
        stealth_points = [
            (1200, HEIGHT // 2 - 60),
            (1450, HEIGHT // 2),
            (1200, HEIGHT // 2 + 60),
            (1100, HEIGHT // 2 + 20),
            (1100, HEIGHT // 2 - 20),
        ]
        pygame.draw.polygon(self.screen, Colors.GRAY, stealth_points)
        self.draw_glow_text("STEALTH", (1250, HEIGHT // 2 + 100),
                           Colors.WARNING_RED, self.font_medium)
        
        if progress > 0.4:
            self.draw_glow_text("RCS = 0.0001 m²", (1250, HEIGHT // 2 + 150),
                               Colors.LASER_GREEN, self.font_title)
        
        # Comparison
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 2.5)
            self.draw_glow_text("100,000× SMALLER to radar!",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_large, alpha)
    
    def draw_ch6_material_stealth(self, progress):
        """Material-based stealth (RAM)"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("TECHNIQUE 2: MATERIALS (RAM)", (WIDTH // 2, 80),
                           Colors.QUANTUM_PURPLE, self.font_large)
        
        # RAM structure visualization
        cx, cy = WIDTH // 2, HEIGHT // 2
        
        # Layer diagram
        layer_width = 500
        layer_height = 40
        start_y = cy - 100
        
        layers = [
            ("Outer Layer", Colors.GRAY, "Absorbs incoming waves"),
            ("Ferrite Material", Colors.QUANTUM_PURPLE, "Converts EM to heat"),
            ("Carbon Fiber", (60, 60, 60), "Structural support"),
            ("Inner Surface", Colors.WHITE, "Metal structure"),
        ]
        
        for i, (name, color, desc) in enumerate(layers):
            if progress > i * 0.15:
                alpha = min(1.0, (progress - i * 0.15) * 3)
                y = start_y + i * (layer_height + 20)
                
                pygame.draw.rect(self.screen, color,
                               (cx - layer_width // 2, y, layer_width, layer_height))
                pygame.draw.rect(self.screen, Colors.WHITE,
                               (cx - layer_width // 2, y, layer_width, layer_height), 2)
                
                self.draw_glow_text(name, (cx - 350, y + 20), Colors.WHITE, self.font_small, alpha)
                self.draw_glow_text(desc, (cx + 350, y + 20), Colors.GRAY, self.font_small, alpha)
        
        # Key point
        if progress > 0.7:
            alpha = min(1.0, (progress - 0.7) * 3)
            self.draw_glow_text("RAM absorbs radar - but NOT photons!",
                               (WIDTH // 2, HEIGHT - 100), Colors.GOLD, self.font_title, alpha)
    
    def draw_ch6_qemws_counter1(self, progress):
        """QEMWS counter to stealth - part 1"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("WHY QEMWS DEFEATS STEALTH", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Side by side comparison
        # Radar (left)
        pygame.draw.rect(self.screen, Colors.LASER_GREEN,
                        (100, 200, 400, 400), 3)
        self.draw_glow_text("RADAR", (300, 250), Colors.LASER_GREEN, self.font_title)
        
        points1 = [
            ("Detects: SHAPE", 350),
            ("Target: RCS", 410),
            ("Stealth reduces RCS", 470),
            ("Result: INVISIBLE", 530),
        ]
        for text, y in points1:
            if progress > (y - 350) / 400:
                self.draw_glow_text(text, (300, y), Colors.WHITE, self.font_medium)
        
        # QEMWS (right)
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE,
                        (WIDTH - 500, 200, 400, 400), 3)
        self.draw_glow_text("QEMWS", (WIDTH - 300, 250), Colors.PHOTON_BLUE, self.font_title)
        
        points2 = [
            ("Detects: SURFACE", 350),
            ("Target: Metal area", 410),
            ("Stealth can't change", 470),
            ("Result: VISIBLE", 530),
        ]
        for text, y in points2:
            if progress > (y - 350) / 400:
                self.draw_glow_text(text, (WIDTH - 300, y), Colors.WHITE, self.font_medium)
    
    def draw_ch6_qemws_counter2(self, progress):
        """QEMWS counter to stealth - part 2"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE FUNDAMENTAL TRUTH", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        truths = [
            ("Aircraft must have metal to conduct electricity", Colors.PHOTON_BLUE, 0.1),
            ("Metal must exist to create lift", Colors.LASER_GREEN, 0.25),
            ("Surface area is fixed by physics", Colors.GOLD, 0.4),
            ("Photons interact with physical surface", Colors.QUANTUM_PURPLE, 0.55),
            ("Shape manipulation doesn't affect detection", Colors.WARNING_RED, 0.7),
        ]
        
        y_start = 200
        for text, color, threshold in truths:
            if progress > threshold:
                idx = truths.index((text, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 80
                
                pygame.draw.line(self.screen, color,
                               (200, y), (220, y), 3)
                self.draw_glow_text(text, (WIDTH // 2 + 50, y),
                                   Colors.WHITE, self.font_medium, alpha)
        
        # Bottom emphasis
        if progress > 0.85:
            alpha = min(1.0, (progress - 0.85) * 6)
            pygame.draw.rect(self.screen, Colors.WARNING_RED,
                           (WIDTH // 2 - 400, HEIGHT - 150, 800, 80), 3)
            self.draw_glow_text("STEALTH CANNOT HIDE FROM PHYSICS!",
                               (WIDTH // 2, HEIGHT - 110), Colors.WARNING_RED, self.font_large, alpha)
    
    def draw_ch6_math_proof(self, progress):
        """Mathematical proof"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE MATHEMATICAL PROOF", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # RCS formula
        if progress > 0.1:
            self.draw_formula_box("J-36 RCS (σ) = 0.00005 m²",
                                 (WIDTH // 2, 200), Colors.WHITE, Colors.WARNING_RED)
        
        # Surface area
        if progress > 0.25:
            self.draw_formula_box("J-36 Surface (A) = 200 m²",
                                 (WIDTH // 2, 320), Colors.WHITE, Colors.LASER_GREEN)
        
        # Ratio calculation
        if progress > 0.45:
            self.draw_glow_text("Detection Ratio = A / σ", (WIDTH // 2, 450),
                               Colors.QUANTUM_PURPLE, self.font_title)
        
        if progress > 0.6:
            self.draw_glow_text("= 200 / 0.00005", (WIDTH // 2, 520),
                               Colors.WHITE, self.font_title)
        
        if progress > 0.75:
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 300, 570, 600, 100), 4)
            self.draw_glow_text("= 4,000,000", (WIDTH // 2, 620),
                               Colors.GOLD, self.font_huge)
        
        # Conclusion
        if progress > 0.9:
            alpha = min(1.0, (progress - 0.9) * 10)
            self.draw_glow_text("QEMWS sees 4 MILLION times better!",
                               (WIDTH // 2, HEIGHT - 80), Colors.WARNING_RED, self.font_title, alpha)
    
    def draw_ch6_conclusion(self, progress):
        """Chapter 6 conclusion"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STEALTH IS OBSOLETE", (WIDTH // 2, 100),
                           Colors.WARNING_RED, self.font_huge)
        
        # Key points
        conclusions = [
            ("Billions spent on stealth technology", Colors.WARNING_RED, 0.2),
            ("Made irrelevant by quantum physics", Colors.QUANTUM_PURPLE, 0.35),
            ("Detection is now about existence", Colors.PHOTON_BLUE, 0.5),
            ("Not about radar cross section", Colors.GOLD, 0.65),
        ]
        
        y_start = 280
        for text, color, threshold in conclusions:
            if progress > threshold:
                idx = conclusions.index((text, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 90
                
                pygame.draw.circle(self.screen, color, (300, y), 15)
                self.draw_glow_text(text, (WIDTH // 2 + 80, y),
                                   Colors.WHITE, self.font_title, alpha)
        
        # Final statement
        if progress > 0.85:
            alpha = min(1.0, (progress - 0.85) * 6)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 500, HEIGHT - 180, 1000, 120), 4)
            self.draw_glow_text("IF IT EXISTS, QEMWS CAN DETECT IT",
                               (WIDTH // 2, HEIGHT - 120), Colors.GOLD, self.font_huge, alpha)
    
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
        
        # Narration
        chapter, segment, progress = self.get_chapter_segment()
        if progress < 0.05:
            self.start_narration(chapter, segment)
        
        return self.frame < self.total_frames
    
    def draw(self):
        chapter, segment, progress = self.get_chapter_segment()
        
        if chapter == 5:
            funcs = [
                self.draw_ch5_title,
                self.draw_ch5_challenge,
                self.draw_ch5_beer_lambert,
                self.draw_ch5_formula_explanation,
                self.draw_ch5_blue_green_window,
                self.draw_ch5_absorption_bars,
                self.draw_ch5_kelvin_wake,
                self.draw_ch5_detection_capability,
            ]
            if segment < len(funcs):
                funcs[segment](progress)
        else:
            funcs = [
                self.draw_ch6_title,
                self.draw_ch6_stealth_explained,
                self.draw_ch6_shape_stealth,
                self.draw_ch6_material_stealth,
                self.draw_ch6_qemws_counter1,
                self.draw_ch6_qemws_counter2,
                self.draw_ch6_math_proof,
                self.draw_ch6_conclusion,
            ]
            if segment < len(funcs):
                funcs[segment](progress)
        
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
    print("║         QEMWS DOCUMENTARY - CHAPTERS 5 & 6 (4 minutes)            ║")
    print("║                                                                    ║")
    print("║  Chapter 5: Underwater Detection Physics (2 min)                  ║")
    print("║  Chapter 6: Defeating Stealth Technology (2 min)                  ║")
    print("║                                                                    ║")
    print("║  Controls: ESC=Exit, SPACE/→/←=Navigate                           ║")
    print("║                                                                    ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    
    doc = DocumentaryChapter5_6()
    doc.run()


if __name__ == "__main__":
    main()
