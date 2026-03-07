"""
QEMWS DOCUMENTARY - CHAPTERS 7 & 8
===================================

Chapter 7: Real-World Applications (2 minutes)
Chapter 8: Conclusion & Future (1 minute)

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
    GRID = (20, 35, 60)
    
    GOLD = (255, 215, 0)
    WHITE = (255, 255, 255)
    GRAY = (150, 150, 150)
    
    PHOTON_BLUE = (80, 200, 255)
    QUANTUM_PURPLE = (180, 100, 255)
    LASER_GREEN = (50, 255, 100)
    WARNING_RED = (255, 80, 60)
    
    LAND_GREEN = (80, 150, 80)
    OCEAN_BLUE = (30, 80, 140)
    SKY_BLUE = (100, 150, 200)
    SPACE_PURPLE = (40, 20, 80)

try:
    from audio_engine import NarrationEngine, create_full_script
    AUDIO_AVAILABLE = True
except ImportError:
    AUDIO_AVAILABLE = False


class DocumentaryChapter7_8:
    """
    Chapters 7-8: Applications & Conclusion
    Total: 3 minutes
    """
    
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("QEMWS Documentary - Chapters 7-8")
        self.clock = pygame.time.Clock()
        
        self.font_huge = pygame.font.Font(None, 120)
        self.font_large = pygame.font.Font(None, 80)
        self.font_title = pygame.font.Font(None, 72)
        self.font_formula = pygame.font.Font(None, 64)
        self.font_medium = pygame.font.Font(None, 48)
        self.font_small = pygame.font.Font(None, 36)
        
        self.frame = 0
        self.particles = []
        self.stars = [(random.randint(0, WIDTH), random.randint(0, HEIGHT // 3), 
                      random.random()) for _ in range(200)]
        
        # Chapter 7: 0 - 7200 (2 min)
        # Chapter 8: 7200 - 10800 (1 min)
        self.total_frames = 10800
        
        # Chapter 7 segments
        self.ch7_segments = [
            (0, 500),       # Title
            (500, 1500),    # Land domain
            (1500, 2500),   # Maritime domain
            (2500, 3700),   # Air domain
            (3700, 4700),   # Space domain
            (4700, 5800),   # INDRANET concept
            (5800, 7200),   # Strategic advantage
        ]
        
        # Chapter 8 segments
        self.ch8_segments = [
            (0, 400),       # Title
            (400, 1200),    # Summary 1
            (1200, 2000),   # Summary 2
            (2000, 2700),   # Future
            (2700, 3200),   # Final statement
            (3200, 3600),   # Credits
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
            for i, (start, end) in enumerate(self.ch7_segments):
                if start <= rel_frame < end:
                    return 7, i, (rel_frame - start) / (end - start)
            return 7, len(self.ch7_segments) - 1, 1.0
        else:
            rel_frame = self.frame - 7200
            for i, (start, end) in enumerate(self.ch8_segments):
                if start <= rel_frame < end:
                    return 8, i, (rel_frame - start) / (end - start)
            return 8, len(self.ch8_segments) - 1, 1.0
    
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
    
    def draw_stars(self):
        for x, y, brightness in self.stars:
            twinkle = brightness * (0.7 + 0.3 * math.sin(self.frame * 0.1 + x + y))
            color = (int(255 * twinkle), int(255 * twinkle), int(255 * twinkle))
            pygame.draw.circle(self.screen, color, (x, y), int(1 + brightness * 2))
    
    def draw_progress_bar(self):
        progress = self.frame / self.total_frames
        bar_y = HEIGHT - 40
        pygame.draw.rect(self.screen, Colors.GRID, (100, bar_y, WIDTH - 200, 8))
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                        (100, bar_y, int((WIDTH - 200) * progress), 8))
        
        ch7_end = 7200 / self.total_frames
        pygame.draw.line(self.screen, Colors.GOLD,
                        (100 + int((WIDTH - 200) * ch7_end), bar_y - 5),
                        (100 + int((WIDTH - 200) * ch7_end), bar_y + 13), 2)
        
        seconds = self.frame // FPS
        time_text = f"{seconds // 60}:{seconds % 60:02d} / 3:00"
        time_surf = self.font_small.render(time_text, True, Colors.GRAY)
        self.screen.blit(time_surf, (WIDTH - 180, bar_y - 5))
        
        chapter = 7 if self.frame < 7200 else 8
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
    
    def draw_radar_icon(self, x, y, size, color):
        """Draw animated radar icon"""
        pygame.draw.circle(self.screen, color, (x, y), size, 2)
        
        sweep_angle = (self.frame * 0.05) % (2 * math.pi)
        sweep_x = x + int(size * math.cos(sweep_angle))
        sweep_y = y + int(size * math.sin(sweep_angle))
        pygame.draw.line(self.screen, color, (x, y), (sweep_x, sweep_y), 2)
        
        # Blip
        blip_angle = sweep_angle + math.pi / 4
        blip_x = x + int(size * 0.7 * math.cos(blip_angle))
        blip_y = y + int(size * 0.7 * math.sin(blip_angle))
        pygame.draw.circle(self.screen, Colors.LASER_GREEN, (blip_x, blip_y), 4)
    
    def draw_satellite(self, x, y, scale=1.0):
        """Draw satellite icon"""
        # Body
        w, h = int(40 * scale), int(20 * scale)
        pygame.draw.rect(self.screen, Colors.GRAY, (x - w//2, y - h//2, w, h))
        
        # Solar panels
        panel_w = int(60 * scale)
        panel_h = int(15 * scale)
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                        (x - w//2 - panel_w, y - panel_h//2, panel_w, panel_h))
        pygame.draw.rect(self.screen, Colors.PHOTON_BLUE, 
                        (x + w//2, y - panel_h//2, panel_w, panel_h))
        
        # Antenna
        pygame.draw.line(self.screen, Colors.WHITE, (x, y - h//2), (x, y - h//2 - int(20*scale)), 2)
    
    # ============ CHAPTER 7: APPLICATIONS ============
    def draw_ch7_title(self, progress):
        self.screen.fill(Colors.VOID)
        self.draw_stars()
        self.draw_grid()
        
        self.draw_glow_text("CHAPTER 7", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("REAL-WORLD APPLICATIONS",
                               (WIDTH // 2, HEIGHT // 2 + 20), Colors.LASER_GREEN,
                               self.font_large, alpha)
    
    def draw_ch7_land_domain(self, progress):
        """Land-based applications"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("DOMAIN 1: LAND-BASED", (WIDTH // 2, 80),
                           Colors.LAND_GREEN, self.font_large)
        
        # Ground illustration
        ground_y = HEIGHT - 200
        pygame.draw.rect(self.screen, Colors.LAND_GREEN, (0, ground_y, WIDTH, 200))
        
        # Ground station
        station_x = WIDTH // 4
        pygame.draw.rect(self.screen, Colors.GRAY,
                        (station_x - 60, ground_y - 80, 120, 80))
        pygame.draw.polygon(self.screen, Colors.WHITE,
                          [(station_x - 70, ground_y - 80),
                           (station_x, ground_y - 140),
                           (station_x + 70, ground_y - 80)])
        
        # Radar dish
        self.draw_radar_icon(station_x, ground_y - 180, 40, Colors.PHOTON_BLUE)
        
        # Detection beam
        if progress > 0.3:
            beam_end_x = int(station_x + 800 * progress)
            beam_end_y = int(ground_y - 180 - 300 * progress)
            pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                           (station_x, ground_y - 180),
                           (beam_end_x, beam_end_y), 3)
        
        # Target aircraft
        if progress > 0.5:
            target_x = WIDTH - 300
            target_y = HEIGHT // 3
            
            # Simple aircraft shape
            points = [
                (target_x + 80, target_y),
                (target_x - 40, target_y - 50),
                (target_x - 60, target_y - 20),
                (target_x - 50, target_y),
                (target_x - 60, target_y + 20),
                (target_x - 40, target_y + 50),
            ]
            pygame.draw.polygon(self.screen, Colors.WARNING_RED, points)
            
            # Detection indicator
            pygame.draw.circle(self.screen, Colors.LASER_GREEN, (target_x, target_y), 60, 3)
            self.draw_glow_text("DETECTED", (target_x, target_y + 90),
                               Colors.LASER_GREEN, self.font_medium)
        
        # Features
        if progress > 0.4:
            features = [
                "Border surveillance",
                "Airport security",
                "Critical infrastructure protection",
            ]
            for i, feat in enumerate(features):
                alpha = min(1.0, (progress - 0.4 - i * 0.1) * 3)
                self.draw_glow_text(feat, (WIDTH - 250, 200 + i * 60),
                                   Colors.WHITE, self.font_medium, alpha)
    
    def draw_ch7_maritime_domain(self, progress):
        """Maritime applications"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("DOMAIN 2: MARITIME", (WIDTH // 2, 80),
                           Colors.OCEAN_BLUE, self.font_large)
        
        # Ocean
        ocean_y = HEIGHT // 2
        for y in range(ocean_y, HEIGHT):
            depth = (y - ocean_y) / (HEIGHT - ocean_y)
            r = int(30 - 20 * depth)
            g = int(80 - 40 * depth)
            b = int(140 - 60 * depth)
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WIDTH, y))
        
        # Ship
        ship_x = WIDTH // 3
        ship_y = ocean_y
        pygame.draw.rect(self.screen, Colors.GRAY, (ship_x - 80, ship_y - 30, 160, 40))
        pygame.draw.polygon(self.screen, Colors.GRAY,
                          [(ship_x + 80, ship_y - 30),
                           (ship_x + 120, ship_y),
                           (ship_x + 80, ship_y + 10)])
        
        # Bridge
        pygame.draw.rect(self.screen, Colors.WHITE, (ship_x - 30, ship_y - 60, 50, 30))
        
        # Radar
        self.draw_radar_icon(ship_x, ship_y - 80, 25, Colors.PHOTON_BLUE)
        
        # Submarine underwater
        if progress > 0.3:
            sub_x = int(WIDTH * 0.65 + 100 * math.sin(self.frame * 0.02))
            sub_y = ocean_y + 150
            
            # Hull
            pygame.draw.ellipse(self.screen, Colors.GRAY, (sub_x - 90, sub_y - 25, 180, 50))
            pygame.draw.rect(self.screen, Colors.GRAY, (sub_x - 15, sub_y - 45, 30, 35))
            
            # Detection
            pygame.draw.circle(self.screen, Colors.WARNING_RED, (sub_x, sub_y), 50, 3)
            self.draw_glow_text("SUBMARINE", (sub_x, sub_y + 80),
                               Colors.WARNING_RED, self.font_small)
        
        # Features
        if progress > 0.5:
            features = [
                "Anti-submarine warfare",
                "Carrier group protection",
                "Coastal defense",
            ]
            for i, feat in enumerate(features):
                alpha = min(1.0, (progress - 0.5 - i * 0.1) * 3)
                self.draw_glow_text(feat, (200, 200 + i * 60),
                                   Colors.WHITE, self.font_medium, alpha)
    
    def draw_ch7_air_domain(self, progress):
        """Airborne applications"""
        self.screen.fill(Colors.VOID)
        
        # Sky gradient
        for y in range(HEIGHT):
            ratio = y / HEIGHT
            r = int(20 + 80 * (1 - ratio))
            g = int(40 + 110 * (1 - ratio))
            b = int(80 + 120 * (1 - ratio))
            pygame.draw.line(self.screen, (r, g, b), (0, y), (WIDTH, y))
        
        self.draw_glow_text("DOMAIN 3: AIRBORNE (AWACS)", (WIDTH // 2, 80),
                           Colors.SKY_BLUE, self.font_large)
        
        # AWACS aircraft
        awacs_x = WIDTH // 3
        awacs_y = HEIGHT // 2 - 50
        
        # Body
        pygame.draw.ellipse(self.screen, Colors.GRAY, (awacs_x - 100, awacs_y - 25, 200, 50))
        # Wings
        pygame.draw.polygon(self.screen, Colors.GRAY,
                          [(awacs_x - 30, awacs_y),
                           (awacs_x - 120, awacs_y + 80),
                           (awacs_x - 120, awacs_y + 60),
                           (awacs_x - 30, awacs_y + 5)])
        pygame.draw.polygon(self.screen, Colors.GRAY,
                          [(awacs_x - 30, awacs_y),
                           (awacs_x - 120, awacs_y - 80),
                           (awacs_x - 120, awacs_y - 60),
                           (awacs_x - 30, awacs_y - 5)])
        
        # Radome
        pygame.draw.ellipse(self.screen, Colors.PHOTON_BLUE, (awacs_x - 40, awacs_y - 70, 80, 30))
        
        # Detection field
        if progress > 0.3:
            for angle in range(-60, 61, 15):
                rad = math.radians(angle)
                end_x = awacs_x + int(500 * math.cos(rad))
                end_y = awacs_y + int(500 * math.sin(rad))
                pygame.draw.line(self.screen, (50, 100, 150), (awacs_x, awacs_y), (end_x, end_y), 1)
        
        # Enemy aircraft detected
        if progress > 0.5:
            targets = [
                (WIDTH - 300, HEIGHT // 3),
                (WIDTH - 200, HEIGHT // 2 + 100),
            ]
            
            for i, (tx, ty) in enumerate(targets):
                # Target
                points = [(tx + 40, ty), (tx - 20, ty - 25), (tx - 30, ty), (tx - 20, ty + 25)]
                pygame.draw.polygon(self.screen, Colors.WARNING_RED, points)
                
                # Detection
                pygame.draw.circle(self.screen, Colors.LASER_GREEN, (tx, ty), 40, 2)
        
        # Features
        if progress > 0.6:
            self.draw_glow_text("360° surveillance coverage",
                               (WIDTH // 2, HEIGHT - 120), Colors.WHITE, self.font_medium)
    
    def draw_ch7_space_domain(self, progress):
        """Space-based applications"""
        self.screen.fill(Colors.VOID)
        self.draw_stars()
        
        self.draw_glow_text("DOMAIN 4: SPACE-BASED", (WIDTH // 2, 80),
                           Colors.QUANTUM_PURPLE, self.font_large)
        
        # Earth curve at bottom
        earth_radius = 2000
        earth_center_y = HEIGHT + earth_radius - 300
        pygame.draw.circle(self.screen, (30, 60, 100), (WIDTH // 2, earth_center_y), earth_radius)
        pygame.draw.circle(self.screen, (50, 100, 150), (WIDTH // 2, earth_center_y), earth_radius, 3)
        
        # Satellite constellation
        for i in range(5):
            angle = math.pi + i * math.pi / 6 - self.frame * 0.002
            sat_x = WIDTH // 2 + int(400 * math.cos(angle))
            sat_y = earth_center_y - earth_radius - 150 + int(50 * math.sin(angle * 2))
            
            if sat_y < HEIGHT - 100:
                self.draw_satellite(sat_x, sat_y, 0.8)
                
                # Detection beams to Earth
                if progress > 0.3:
                    beam_end_y = min(HEIGHT - 300, sat_y + 250)
                    pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                                   (sat_x, sat_y + 10), (sat_x - 50, beam_end_y), 2)
                    pygame.draw.line(self.screen, Colors.PHOTON_BLUE,
                                   (sat_x, sat_y + 10), (sat_x + 50, beam_end_y), 2)
        
        # Features
        if progress > 0.5:
            features = [
                "Global coverage 24/7",
                "No ground infrastructure needed",
                "Real-time threat monitoring",
            ]
            for i, feat in enumerate(features):
                alpha = min(1.0, (progress - 0.5 - i * 0.1) * 3)
                self.draw_glow_text(feat, (WIDTH - 300, 200 + i * 60),
                                   Colors.WHITE, self.font_medium, alpha)
    
    def draw_ch7_indranet(self, progress):
        """INDRANET concept"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("INDRANET: INTEGRATED NETWORK", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        # Network visualization
        cx, cy = WIDTH // 2, HEIGHT // 2
        
        # Central hub
        pygame.draw.circle(self.screen, Colors.GOLD, (cx, cy), 60)
        pygame.draw.circle(self.screen, Colors.WHITE, (cx, cy), 70, 3)
        self.draw_glow_text("CENTRAL", (cx, cy - 15), Colors.VOID, self.font_small)
        self.draw_glow_text("COMMAND", (cx, cy + 15), Colors.VOID, self.font_small)
        
        # Connected nodes
        nodes = [
            ("GROUND", -300, -150, Colors.LAND_GREEN),
            ("NAVAL", -300, 150, Colors.OCEAN_BLUE),
            ("AIRBORNE", 0, -250, Colors.SKY_BLUE),
            ("SATELLITE", 300, -150, Colors.QUANTUM_PURPLE),
            ("SUBMARINE", 300, 150, Colors.WARNING_RED),
        ]
        
        for name, dx, dy, color in nodes:
            idx = nodes.index((name, dx, dy, color))
            if progress > idx * 0.12:
                alpha = min(1.0, (progress - idx * 0.12) * 3)
                
                nx, ny = cx + dx, cy + dy
                
                # Connection line
                pygame.draw.line(self.screen, color, (cx, cy), (nx, ny), 2)
                
                # Node
                pygame.draw.circle(self.screen, color, (nx, ny), 40)
                self.draw_glow_text(name, (nx, ny), Colors.WHITE, self.font_small, alpha)
        
        # Data flow animation
        if progress > 0.6:
            for name, dx, dy, color in nodes:
                nx, ny = cx + dx, cy + dy
                
                # Pulsing data
                pulse = (self.frame % 60) / 60
                px = int(nx + (cx - nx) * pulse)
                py = int(ny + (cy - ny) * pulse)
                pygame.draw.circle(self.screen, Colors.WHITE, (px, py), 5)
    
    def draw_ch7_strategic_advantage(self, progress):
        """Strategic advantage summary"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("STRATEGIC ADVANTAGES", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        advantages = [
            ("DETECTION RANGE", "500+ km effective coverage", Colors.PHOTON_BLUE, 0.1),
            ("STEALTH IMMUNITY", "100% detection of stealth aircraft", Colors.LASER_GREEN, 0.25),
            ("MULTI-DOMAIN", "Land, Sea, Air, Space integration", Colors.QUANTUM_PURPLE, 0.4),
            ("REAL-TIME", "Instant threat identification", Colors.WARNING_RED, 0.55),
            ("COST-EFFECTIVE", "Lower maintenance than radar", Colors.GOLD, 0.7),
        ]
        
        y_start = 180
        for title, desc, color, threshold in advantages:
            if progress > threshold:
                idx = advantages.index((title, desc, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 100
                
                # Icon
                pygame.draw.rect(self.screen, color, (150, y - 25, 200, 50), 3)
                self.draw_glow_text(title, (250, y), color, self.font_medium, alpha)
                
                # Description
                self.draw_glow_text(desc, (700, y), Colors.WHITE, self.font_medium, alpha)
    
    # ============ CHAPTER 8: CONCLUSION ============
    def draw_ch8_title(self, progress):
        self.screen.fill(Colors.VOID)
        self.draw_stars()
        self.draw_grid()
        
        self.draw_glow_text("CHAPTER 8", (WIDTH // 2, HEIGHT // 2 - 100),
                           Colors.GOLD, self.font_huge)
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("CONCLUSION",
                               (WIDTH // 2, HEIGHT // 2 + 20), Colors.WHITE,
                               self.font_large, alpha)
    
    def draw_ch8_summary1(self, progress):
        """Summary part 1"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("WHAT WE LEARNED", (WIDTH // 2, 80),
                           Colors.GOLD, self.font_large)
        
        learnings = [
            ("Light is both wave and particle", Colors.QUANTUM_PURPLE, 0.1),
            ("E = hf defines photon energy", Colors.PHOTON_BLUE, 0.25),
            ("Photoelectric effect enables detection", Colors.LASER_GREEN, 0.4),
            ("Response ∝ Surface Area, not RCS", Colors.GOLD, 0.55),
        ]
        
        y_start = 200
        for text, color, threshold in learnings:
            if progress > threshold:
                idx = learnings.index((text, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 100
                
                # Number
                pygame.draw.circle(self.screen, color, (180, y), 25)
                self.draw_glow_text(str(idx + 1), (180, y), Colors.VOID, self.font_medium, alpha)
                
                # Text
                self.draw_glow_text(text, (WIDTH // 2 + 80, y),
                                   Colors.WHITE, self.font_title, alpha)
    
    def draw_ch8_summary2(self, progress):
        """Summary part 2"""
        self.screen.fill(Colors.VOID)
        self.draw_grid()
        
        self.draw_glow_text("THE PARADIGM SHIFT", (WIDTH // 2, 80),
                           Colors.WARNING_RED, self.font_large)
        
        # Old vs New
        old_box = pygame.Rect(150, 200, 350, 300)
        new_box = pygame.Rect(WIDTH - 500, 200, 350, 300)
        
        # Old paradigm
        pygame.draw.rect(self.screen, Colors.WARNING_RED, old_box, 3)
        self.draw_glow_text("OLD", (old_box.centerx, old_box.top + 40),
                           Colors.WARNING_RED, self.font_title)
        
        if progress > 0.2:
            old_points = ["RADAR", "Shape-dependent", "Stealth works", "Billions wasted"]
            for i, point in enumerate(old_points):
                alpha = min(1.0, (progress - 0.2 - i * 0.1) * 3)
                self.draw_glow_text(point, (old_box.centerx, old_box.top + 100 + i * 50),
                                   Colors.GRAY, self.font_medium, alpha)
        
        # New paradigm
        pygame.draw.rect(self.screen, Colors.LASER_GREEN, new_box, 3)
        self.draw_glow_text("NEW", (new_box.centerx, new_box.top + 40),
                           Colors.LASER_GREEN, self.font_title)
        
        if progress > 0.4:
            new_points = ["QEMWS", "Physics-based", "Stealth fails", "Game changer"]
            for i, point in enumerate(new_points):
                alpha = min(1.0, (progress - 0.4 - i * 0.1) * 3)
                self.draw_glow_text(point, (new_box.centerx, new_box.top + 100 + i * 50),
                                   Colors.WHITE, self.font_medium, alpha)
        
        # Arrow
        if progress > 0.7:
            pygame.draw.line(self.screen, Colors.GOLD,
                           (old_box.right + 30, HEIGHT // 2),
                           (new_box.left - 30, HEIGHT // 2), 4)
            pygame.draw.polygon(self.screen, Colors.GOLD,
                              [(new_box.left - 30, HEIGHT // 2),
                               (new_box.left - 50, HEIGHT // 2 - 15),
                               (new_box.left - 50, HEIGHT // 2 + 15)])
    
    def draw_ch8_future(self, progress):
        """Future outlook"""
        self.screen.fill(Colors.VOID)
        self.draw_stars()
        self.draw_grid()
        
        self.draw_glow_text("THE FUTURE OF DEFENSE", (WIDTH // 2, 80),
                           Colors.QUANTUM_PURPLE, self.font_large)
        
        future_points = [
            ("QEMWS marks a new era in detection", Colors.PHOTON_BLUE, 0.1),
            ("Stealth technology becomes obsolete", Colors.WARNING_RED, 0.3),
            ("Quantum physics defines the battlefield", Colors.QUANTUM_PURPLE, 0.5),
            ("India leads in next-gen defense", Colors.GOLD, 0.7),
        ]
        
        y_start = 220
        for text, color, threshold in future_points:
            if progress > threshold:
                idx = future_points.index((text, color, threshold))
                alpha = min(1.0, (progress - threshold) * 3)
                y = y_start + idx * 100
                
                # Animated indicator
                pulse = 0.5 + 0.5 * math.sin(self.frame * 0.1 + idx)
                pygame.draw.circle(self.screen, color, (200, y), int(15 + 5 * pulse))
                
                self.draw_glow_text(text, (WIDTH // 2 + 60, y),
                                   Colors.WHITE, self.font_title, alpha)
    
    def draw_ch8_final_statement(self, progress):
        """Final powerful statement"""
        self.screen.fill(Colors.VOID)
        self.draw_stars()
        
        # Dramatic reveal
        if progress > 0.1:
            alpha = min(1.0, (progress - 0.1) * 2)
            self.draw_glow_text("THE PHYSICS IS UNDENIABLE",
                               (WIDTH // 2, HEIGHT // 3), Colors.QUANTUM_PURPLE, self.font_huge, alpha)
        
        if progress > 0.4:
            alpha = min(1.0, (progress - 0.4) * 2)
            self.draw_glow_text("THE MATH IS ABSOLUTE",
                               (WIDTH // 2, HEIGHT // 2), Colors.PHOTON_BLUE, self.font_huge, alpha)
        
        if progress > 0.7:
            alpha = min(1.0, (progress - 0.7) * 3)
            pygame.draw.rect(self.screen, Colors.GOLD,
                           (WIDTH // 2 - 500, HEIGHT * 2 // 3 - 50, 1000, 100), 4)
            self.draw_glow_text("STEALTH IS DEFEATED",
                               (WIDTH // 2, HEIGHT * 2 // 3), Colors.GOLD, self.font_huge, alpha)
    
    def draw_ch8_credits(self, progress):
        """Credits and end"""
        self.screen.fill(Colors.VOID)
        self.draw_stars()
        
        # Thank you
        self.draw_glow_text("Thank You for Watching",
                           (WIDTH // 2, HEIGHT // 3), Colors.WHITE, self.font_huge)
        
        # QEMWS
        if progress > 0.3:
            alpha = min(1.0, (progress - 0.3) * 2)
            self.draw_glow_text("QUANTUM ELECTROMAGNETIC",
                               (WIDTH // 2, HEIGHT // 2 - 30), Colors.PHOTON_BLUE, self.font_large, alpha)
            self.draw_glow_text("WARFARE SYSTEM",
                               (WIDTH // 2, HEIGHT // 2 + 40), Colors.PHOTON_BLUE, self.font_large, alpha)
        
        # Physics-based defense
        if progress > 0.6:
            alpha = min(1.0, (progress - 0.6) * 2.5)
            self.draw_glow_text("Physics-Based Detection Technology",
                               (WIDTH // 2, HEIGHT * 2 // 3), Colors.GOLD, self.font_title, alpha)
        
        # End
        if progress > 0.85:
            alpha = min(1.0, (progress - 0.85) * 6)
            self.draw_glow_text("[ END OF DOCUMENTARY ]",
                               (WIDTH // 2, HEIGHT - 100), Colors.GRAY, self.font_medium, alpha)
    
    def update(self):
        self.frame += 1
        
        # Narration
        chapter, segment, progress = self.get_chapter_segment()
        if progress < 0.05:
            self.start_narration(chapter, segment)
        
        return self.frame < self.total_frames
    
    def draw(self):
        chapter, segment, progress = self.get_chapter_segment()
        
        if chapter == 7:
            funcs = [
                self.draw_ch7_title,
                self.draw_ch7_land_domain,
                self.draw_ch7_maritime_domain,
                self.draw_ch7_air_domain,
                self.draw_ch7_space_domain,
                self.draw_ch7_indranet,
                self.draw_ch7_strategic_advantage,
            ]
            if segment < len(funcs):
                funcs[segment](progress)
        else:
            funcs = [
                self.draw_ch8_title,
                self.draw_ch8_summary1,
                self.draw_ch8_summary2,
                self.draw_ch8_future,
                self.draw_ch8_final_statement,
                self.draw_ch8_credits,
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
    print("║         QEMWS DOCUMENTARY - CHAPTERS 7 & 8 (3 minutes)            ║")
    print("║                                                                    ║")
    print("║  Chapter 7: Real-World Applications (2 min)                       ║")
    print("║  Chapter 8: Conclusion & Future (1 min)                           ║")
    print("║                                                                    ║")
    print("║  Controls: ESC=Exit, SPACE/→/←=Navigate                           ║")
    print("║                                                                    ║")
    print("╚════════════════════════════════════════════════════════════════════╝")
    print()
    
    doc = DocumentaryChapter7_8()
    doc.run()


if __name__ == "__main__":
    main()
