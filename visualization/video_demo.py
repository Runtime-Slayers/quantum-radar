"""
QEMWS Complete Video-Style Demonstration
========================================
This is the MAIN launcher that creates a video-like experience
showing all aspects of the QEMWS system in action.

Features:
- Opening title sequence
- System initialization animation
- Live radar display with target tracking
- Quantum state monitoring
- CAD/3D antenna visualization
- Performance metrics
- Mission scenario playback
"""

import pygame
import numpy as np
import math
import time
import sys
import os
from dataclasses import dataclass
from typing import List, Tuple, Optional
import random

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Initialize pygame
pygame.init()
pygame.font.init()
pygame.mixer.init()

# =============================================================================
# CONSTANTS & COLORS
# =============================================================================

# Screen setup
SCREEN_WIDTH = 1600
SCREEN_HEIGHT = 1000

# Colors
BLACK = (0, 0, 0)
DARK_GREEN = (0, 20, 0)
GREEN = (0, 255, 0)
BRIGHT_GREEN = (100, 255, 100)
DIM_GREEN = (0, 100, 0)
AMBER = (255, 191, 0)
RED = (255, 50, 50)
CYAN = (0, 255, 255)
WHITE = (255, 255, 255)
DARK_AMBER = (100, 75, 0)
QUANTUM_BLUE = (0, 150, 255)
RADAR_GREEN = (50, 255, 50)
THREAT_RED = (255, 0, 0)
NAVY_BLUE = (0, 0, 50)


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class SimTarget:
    """Simulated target for radar tracking"""
    id: int
    name: str
    type: str  # AIRCRAFT, MISSILE, DRONE, SHIP
    range_km: float
    azimuth_deg: float
    altitude_m: float
    velocity_mps: float
    heading_deg: float
    rcs_m2: float
    threat_level: str
    iff_status: str  # FRIEND, FOE, UNKNOWN
    
    def update(self, dt: float):
        """Update target position"""
        # Move based on heading
        dx = self.velocity_mps * dt * math.sin(math.radians(self.heading_deg)) / 1000
        dy = self.velocity_mps * dt * math.cos(math.radians(self.heading_deg)) / 1000
        
        x = self.range_km * math.sin(math.radians(self.azimuth_deg)) + dx
        y = self.range_km * math.cos(math.radians(self.azimuth_deg)) + dy
        
        self.range_km = math.sqrt(x*x + y*y)
        self.azimuth_deg = math.degrees(math.atan2(x, y)) % 360


# =============================================================================
# INTRO SEQUENCE
# =============================================================================

class IntroSequence:
    """Cinematic intro sequence like a video"""
    
    def __init__(self, screen):
        self.screen = screen
        self.phase = 0
        self.start_time = time.time()
        
        # Fonts
        self.title_font = pygame.font.SysFont('arial', 72, bold=True)
        self.subtitle_font = pygame.font.SysFont('arial', 36)
        self.body_font = pygame.font.SysFont('consolas', 24)
        self.small_font = pygame.font.SysFont('consolas', 18)
        
        # Text content
        self.title = "QEMWS"
        self.full_title = "Quantum Electromagnetic Metamaterial Warfare System"
        self.classification = "UNCLASSIFIED // FOR DEMONSTRATION ONLY"
        
        self.features = [
            "► Quantum Illumination Radar",
            "► Metamaterial Phased Array Antenna",
            "► LPI/LPD Waveform Generation",
            "► Photoacoustic Imaging Integration",
            "► MIL-STD Compliant Architecture"
        ]
        
        self.specs = [
            "Detection Range: 50+ km",
            "Angular Resolution: 0.5°",
            "Quantum Advantage: +6dB SNR",
            "LPI Factor: <0.01 Pd",
            "Array: 64×64 Elements"
        ]
        
    def update(self, dt: float):
        elapsed = time.time() - self.start_time
        
        if elapsed < 2:
            self.phase = 0  # Black screen with classification
        elif elapsed < 5:
            self.phase = 1  # Title fade in
        elif elapsed < 9:
            self.phase = 2  # Features appear
        elif elapsed < 12:
            self.phase = 3  # Specs appear
        elif elapsed < 14:
            self.phase = 4  # "Initializing..."
        else:
            return False  # Intro complete
            
        return True
        
    def draw(self):
        elapsed = time.time() - self.start_time
        self.screen.fill(BLACK)
        
        # Classification banner (always visible)
        class_surface = self.small_font.render(self.classification, True, AMBER)
        self.screen.blit(class_surface, 
                        (SCREEN_WIDTH // 2 - class_surface.get_width() // 2, 10))
        
        if self.phase >= 1:
            # Title with fade-in effect
            alpha = min(255, int((elapsed - 2) * 100))
            
            # Main title
            title_surface = self.title_font.render(self.title, True, RADAR_GREEN)
            title_rect = title_surface.get_rect(center=(SCREEN_WIDTH // 2, 200))
            self.screen.blit(title_surface, title_rect)
            
            # Subtitle
            sub_surface = self.subtitle_font.render(self.full_title, True, GREEN)
            sub_rect = sub_surface.get_rect(center=(SCREEN_WIDTH // 2, 280))
            self.screen.blit(sub_surface, sub_rect)
            
            # Decorative lines
            line_y = 320
            pygame.draw.line(self.screen, DIM_GREEN, 
                           (SCREEN_WIDTH // 2 - 400, line_y),
                           (SCREEN_WIDTH // 2 + 400, line_y), 2)
            
        if self.phase >= 2:
            # Features list
            y_start = 380
            for i, feature in enumerate(self.features):
                delay = 5 + i * 0.3
                if elapsed > delay:
                    alpha = min(255, int((elapsed - delay) * 200))
                    color = (0, alpha, 0)
                    feat_surface = self.body_font.render(feature, True, color)
                    self.screen.blit(feat_surface, (200, y_start + i * 40))
                    
        if self.phase >= 3:
            # Specs
            y_start = 380
            for i, spec in enumerate(self.specs):
                delay = 9 + i * 0.2
                if elapsed > delay:
                    alpha = min(255, int((elapsed - delay) * 200))
                    color = (0, int(alpha * 0.8), alpha)
                    spec_surface = self.body_font.render(spec, True, color)
                    self.screen.blit(spec_surface, (900, y_start + i * 40))
                    
        if self.phase >= 4:
            # Initializing animation
            dots = "." * (int((elapsed - 12) * 3) % 4)
            init_text = f"INITIALIZING QUANTUM SUBSYSTEMS{dots}"
            init_surface = self.body_font.render(init_text, True, QUANTUM_BLUE)
            init_rect = init_surface.get_rect(center=(SCREEN_WIDTH // 2, 700))
            self.screen.blit(init_surface, init_rect)
            
            # Progress bar
            bar_width = 600
            bar_height = 20
            bar_x = SCREEN_WIDTH // 2 - bar_width // 2
            bar_y = 750
            progress = min(1.0, (elapsed - 12) / 2)
            
            pygame.draw.rect(self.screen, DIM_GREEN, 
                           (bar_x, bar_y, bar_width, bar_height), 2)
            pygame.draw.rect(self.screen, QUANTUM_BLUE,
                           (bar_x + 2, bar_y + 2, 
                            int((bar_width - 4) * progress), bar_height - 4))
            
            # Subsystem status
            subsystems = ["SPDC Source", "Metamaterial Array", "Signal Processor", 
                         "Tracking System", "Network Link"]
            for i, sub in enumerate(subsystems):
                if progress > (i + 1) / len(subsystems):
                    status = "ONLINE"
                    color = BRIGHT_GREEN
                else:
                    status = "STANDBY"
                    color = DIM_GREEN
                    
                text = f"{sub}: {status}"
                text_surface = self.small_font.render(text, True, color)
                self.screen.blit(text_surface, (bar_x, bar_y + 30 + i * 20))


# =============================================================================
# MAIN RADAR DISPLAY
# =============================================================================

class MainRadarDisplay:
    """Full operational radar display"""
    
    def __init__(self, screen):
        self.screen = screen
        self.ppi_center = (350, 500)
        self.ppi_radius = 280
        self.max_range = 50  # km
        
        self.sweep_angle = 0
        self.sweep_speed = 36  # degrees/second
        
        self.detections = []
        self.tracks = []
        
        # Fonts
        self.font = pygame.font.SysFont('consolas', 14)
        self.small_font = pygame.font.SysFont('consolas', 12)
        self.label_font = pygame.font.SysFont('consolas', 10)
        
        # Targets
        self.targets = self._create_scenario()
        
        # Quantum state
        self.quantum_fidelity = 0.95
        self.pair_rate = 5e10
        self.chsh_value = 2.83
        
        # Beam steering
        self.beam_az = 0
        self.beam_el = 0
        
        # Time
        self.sim_time = 0
        
    def _create_scenario(self) -> List[SimTarget]:
        """Create realistic combat scenario"""
        targets = [
            SimTarget(1, "BANDIT-1", "AIRCRAFT", 42, 35, 9000, 320, 210, 5.0, "HIGH", "FOE"),
            SimTarget(2, "BANDIT-2", "AIRCRAFT", 38, 85, 8500, 280, 250, 4.5, "HIGH", "FOE"),
            SimTarget(3, "VAMPIRE-1", "MISSILE", 28, 60, 100, 290, 180, 0.5, "CRITICAL", "FOE"),
            SimTarget(4, "VAMPIRE-2", "MISSILE", 22, 120, 50, 310, 200, 0.3, "CRITICAL", "FOE"),
            SimTarget(5, "DRONE-1", "DRONE", 18, 270, 3000, 60, 90, 0.1, "MEDIUM", "UNKNOWN"),
            SimTarget(6, "HELO-1", "AIRCRAFT", 15, 320, 500, 45, 45, 8.0, "LOW", "FRIEND"),
            SimTarget(7, "CARGO-1", "AIRCRAFT", 48, 180, 11000, 240, 90, 50.0, "LOW", "FRIEND"),
            SimTarget(8, "VAMPIRE-3", "MISSILE", 35, 150, 80, 280, 220, 0.4, "CRITICAL", "FOE"),
        ]
        return targets
        
    def update(self, dt: float):
        self.sim_time += dt
        self.sweep_angle = (self.sweep_angle + self.sweep_speed * dt) % 360
        
        # Update quantum state (simulate fluctuations)
        self.quantum_fidelity = 0.95 + 0.02 * math.sin(self.sim_time * 0.7)
        self.pair_rate = 5e10 * (1 + 0.1 * math.sin(self.sim_time * 0.3))
        self.chsh_value = 2.83 + 0.05 * math.sin(self.sim_time * 0.5)
        
        # Update targets
        for target in self.targets:
            target.update(dt)
            
            # Respawn if out of range
            if target.range_km > 55:
                target.range_km = random.uniform(40, 50)
                target.azimuth_deg = random.uniform(0, 360)
                
            # Check if sweep is passing target
            angle_diff = abs((self.sweep_angle - target.azimuth_deg + 180) % 360 - 180)
            if angle_diff < 3 and target.range_km <= self.max_range:
                self._add_detection(target)
                
        # Point beam at highest threat
        critical = [t for t in self.targets if t.threat_level == "CRITICAL"]
        if critical:
            closest = min(critical, key=lambda t: t.range_km)
            self.beam_az = closest.azimuth_deg
            
        # Fade old detections
        current_time = time.time()
        self.detections = [d for d in self.detections if current_time - d['time'] < 4.0]
        
    def _add_detection(self, target: SimTarget):
        """Add a radar detection"""
        # Convert to screen coordinates
        r = (target.range_km / self.max_range) * self.ppi_radius
        x = self.ppi_center[0] + int(r * math.sin(math.radians(target.azimuth_deg)))
        y = self.ppi_center[1] - int(r * math.cos(math.radians(target.azimuth_deg)))
        
        self.detections.append({
            'pos': (x, y),
            'time': time.time(),
            'target': target,
            'intensity': min(1.0, target.rcs_m2 / 10)
        })
        
    def draw(self):
        self.screen.fill(BLACK)
        
        # Draw main components
        self._draw_header()
        self._draw_ppi()
        self._draw_track_table()
        self._draw_quantum_panel()
        self._draw_beam_panel()
        self._draw_status_panel()
        self._draw_range_doppler()
        self._draw_waveform_panel()
        self._draw_footer()
        
    def _draw_header(self):
        """Draw header bar"""
        header_font = pygame.font.SysFont('consolas', 24, bold=True)
        
        # Title
        title = header_font.render("QEMWS TACTICAL DISPLAY", True, RADAR_GREEN)
        self.screen.blit(title, (20, 10))
        
        # Time
        time_str = f"T+{self.sim_time:.1f}s"
        time_surface = self.font.render(time_str, True, GREEN)
        self.screen.blit(time_surface, (SCREEN_WIDTH - 100, 15))
        
        # Mode
        mode = self.font.render("MODE: SEARCH/TRACK | LPI: ACTIVE", True, AMBER)
        self.screen.blit(mode, (400, 15))
        
        # Separator line
        pygame.draw.line(self.screen, DIM_GREEN, (0, 45), (SCREEN_WIDTH, 45), 2)
        
    def _draw_ppi(self):
        """Draw Plan Position Indicator"""
        cx, cy = self.ppi_center
        r = self.ppi_radius
        
        # Background
        pygame.draw.circle(self.screen, DARK_GREEN, (cx, cy), r)
        
        # Range rings
        for i in range(1, 5):
            ring_r = int(r * i / 4)
            pygame.draw.circle(self.screen, DIM_GREEN, (cx, cy), ring_r, 1)
            # Labels
            range_km = self.max_range * i / 4
            label = self.label_font.render(f"{range_km:.0f}km", True, DIM_GREEN)
            self.screen.blit(label, (cx + ring_r - 15, cy - 12))
            
        # Azimuth lines
        for angle in range(0, 360, 30):
            end_x = cx + int(r * math.sin(math.radians(angle)))
            end_y = cy - int(r * math.cos(math.radians(angle)))
            pygame.draw.line(self.screen, DIM_GREEN, (cx, cy), (end_x, end_y), 1)
            
            # Bearing labels
            lx = cx + int((r + 15) * math.sin(math.radians(angle))) - 12
            ly = cy - int((r + 15) * math.cos(math.radians(angle))) - 8
            label = self.label_font.render(f"{angle:03d}", True, DIM_GREEN)
            self.screen.blit(label, (lx, ly))
            
        # Draw detections (radar blips)
        for det in self.detections:
            age = time.time() - det['time']
            fade = 1.0 - (age / 4.0)
            intensity = det['intensity'] * fade
            
            if intensity > 0:
                target = det['target']
                
                # Color based on IFF
                if target.iff_status == "FRIEND":
                    base_color = (0, 0, 255)  # Blue
                elif target.iff_status == "FOE":
                    base_color = (255, 0, 0)  # Red
                else:
                    base_color = (255, 255, 0)  # Yellow
                    
                color = tuple(int(c * intensity) for c in base_color)
                size = max(3, int(8 * intensity))
                
                pygame.draw.circle(self.screen, color, det['pos'], size)
                
                # Track ID if recent
                if age < 2:
                    id_label = self.label_font.render(f"{target.id}", True, color)
                    self.screen.blit(id_label, (det['pos'][0] + 8, det['pos'][1] - 8))
                    
                    # Velocity vector
                    vx = int(20 * math.sin(math.radians(target.heading_deg)) * intensity)
                    vy = int(-20 * math.cos(math.radians(target.heading_deg)) * intensity)
                    pygame.draw.line(self.screen, color, det['pos'],
                                   (det['pos'][0] + vx, det['pos'][1] + vy), 1)
                    
        # Sweep line with afterglow
        for i in range(20):
            angle = self.sweep_angle - i * 0.5
            alpha = 255 - i * 12
            if alpha > 0:
                end_x = cx + int(r * math.sin(math.radians(angle)))
                end_y = cy - int(r * math.cos(math.radians(angle)))
                color = (0, alpha, 0)
                pygame.draw.line(self.screen, color, (cx, cy), (end_x, end_y), 1)
                
        # Main sweep line
        end_x = cx + int(r * math.sin(math.radians(self.sweep_angle)))
        end_y = cy - int(r * math.cos(math.radians(self.sweep_angle)))
        pygame.draw.line(self.screen, BRIGHT_GREEN, (cx, cy), (end_x, end_y), 2)
        
        # Border
        pygame.draw.circle(self.screen, GREEN, (cx, cy), r, 2)
        
        # Title
        title = self.font.render("PPI DISPLAY", True, GREEN)
        self.screen.blit(title, (cx - 45, 60))
        
    def _draw_track_table(self):
        """Draw target track table"""
        table_x = 700
        table_y = 60
        table_w = 420
        table_h = 300
        
        pygame.draw.rect(self.screen, DARK_GREEN, (table_x, table_y, table_w, table_h))
        pygame.draw.rect(self.screen, GREEN, (table_x, table_y, table_w, table_h), 2)
        
        # Title
        title = self.font.render("TRACK TABLE", True, GREEN)
        self.screen.blit(title, (table_x + 10, table_y + 5))
        
        # Headers
        headers = ["ID", "NAME", "TYPE", "RNG", "BRG", "ALT", "SPD", "THR", "IFF"]
        col_widths = [25, 70, 50, 40, 35, 50, 35, 40, 50]
        
        header_y = table_y + 30
        x_pos = table_x + 10
        for i, header in enumerate(headers):
            label = self.small_font.render(header, True, AMBER)
            self.screen.blit(label, (x_pos, header_y))
            x_pos += col_widths[i]
            
        pygame.draw.line(self.screen, DIM_GREEN,
                        (table_x + 5, header_y + 15),
                        (table_x + table_w - 5, header_y + 15), 1)
                        
        # Data rows
        row_y = header_y + 22
        sorted_targets = sorted(self.targets, key=lambda t: 
                               (0 if t.threat_level == "CRITICAL" else 
                                1 if t.threat_level == "HIGH" else
                                2 if t.threat_level == "MEDIUM" else 3,
                                t.range_km))
                                
        for target in sorted_targets[:10]:
            x_pos = table_x + 10
            
            # Row color based on threat
            if target.threat_level == "CRITICAL":
                row_color = RED
            elif target.threat_level == "HIGH":
                row_color = AMBER
            elif target.iff_status == "FRIEND":
                row_color = CYAN
            else:
                row_color = GREEN
                
            row_data = [
                f"{target.id:02d}",
                target.name[:8],
                target.type[:4],
                f"{target.range_km:.0f}",
                f"{target.azimuth_deg:.0f}°",
                f"{target.altitude_m:.0f}",
                f"{target.velocity_mps:.0f}",
                target.threat_level[:4],
                target.iff_status[:4]
            ]
            
            for i, data in enumerate(row_data):
                # Special colors
                if i == 7:  # Threat
                    color = RED if target.threat_level == "CRITICAL" else row_color
                elif i == 8:  # IFF
                    color = CYAN if target.iff_status == "FRIEND" else \
                           RED if target.iff_status == "FOE" else AMBER
                else:
                    color = row_color
                    
                label = self.small_font.render(data, True, color)
                self.screen.blit(label, (x_pos, row_y))
                x_pos += col_widths[i]
                
            row_y += 20
            
    def _draw_quantum_panel(self):
        """Draw quantum state panel"""
        panel_x = 700
        panel_y = 380
        panel_w = 200
        panel_h = 200
        
        pygame.draw.rect(self.screen, DARK_GREEN, (panel_x, panel_y, panel_w, panel_h))
        pygame.draw.rect(self.screen, QUANTUM_BLUE, (panel_x, panel_y, panel_w, panel_h), 2)
        
        title = self.font.render("QUANTUM STATE", True, QUANTUM_BLUE)
        self.screen.blit(title, (panel_x + 10, panel_y + 5))
        
        y_offset = 30
        
        # Status items
        items = [
            ("SPDC:", "ACTIVE", BRIGHT_GREEN),
            ("Pair Rate:", f"{self.pair_rate:.1e}/s", CYAN),
            ("Fidelity:", f"{self.quantum_fidelity:.3f}", CYAN),
            ("CHSH S:", f"{self.chsh_value:.2f}", BRIGHT_GREEN if self.chsh_value > 2 else RED),
            ("", "", BLACK),
            ("Bell Test:", "VIOLATED" if self.chsh_value > 2 else "CLASSICAL", 
             BRIGHT_GREEN if self.chsh_value > 2 else RED),
        ]
        
        for label, value, color in items:
            if label:
                label_surface = self.small_font.render(label, True, DIM_GREEN)
                self.screen.blit(label_surface, (panel_x + 10, panel_y + y_offset))
                
                value_surface = self.small_font.render(value, True, color)
                self.screen.blit(value_surface, (panel_x + 90, panel_y + y_offset))
                
            y_offset += 18
            
        # Entanglement animation
        anim_x = panel_x + panel_w // 2
        anim_y = panel_y + panel_h - 30
        phase = self.sim_time * 3
        
        # Two entangled particles
        p1_x = anim_x + int(25 * math.cos(phase))
        p1_y = anim_y + int(15 * math.sin(phase))
        p2_x = anim_x + int(25 * math.cos(phase + math.pi))
        p2_y = anim_y + int(15 * math.sin(phase + math.pi))
        
        pygame.draw.circle(self.screen, CYAN, (p1_x, p1_y), 5)
        pygame.draw.circle(self.screen, AMBER, (p2_x, p2_y), 5)
        pygame.draw.line(self.screen, (0, 100, 100), (p1_x, p1_y), (p2_x, p2_y), 1)
        
    def _draw_beam_panel(self):
        """Draw beam steering panel"""
        panel_x = 920
        panel_y = 380
        panel_w = 200
        panel_h = 200
        
        pygame.draw.rect(self.screen, DARK_GREEN, (panel_x, panel_y, panel_w, panel_h))
        pygame.draw.rect(self.screen, AMBER, (panel_x, panel_y, panel_w, panel_h), 2)
        
        title = self.font.render("BEAM CONTROL", True, AMBER)
        self.screen.blit(title, (panel_x + 10, panel_y + 5))
        
        # Beam direction
        y_offset = 30
        items = [
            f"Azimuth:   {self.beam_az:+6.1f}°",
            f"Elevation: {self.beam_el:+6.1f}°",
            f"Beam Width: 3.0°",
            f"Elements: 4096",
        ]
        
        for item in items:
            label = self.small_font.render(item, True, GREEN)
            self.screen.blit(label, (panel_x + 10, panel_y + y_offset))
            y_offset += 18
            
        # Phase array visualization
        array_x = panel_x + 50
        array_y = panel_y + 110
        cell_size = 10
        
        for i in range(10):
            for j in range(10):
                phase = (i * math.sin(math.radians(self.beam_az)) + 
                        j * math.sin(math.radians(self.beam_el))) * 0.5 + self.sim_time * 3
                intensity = int(100 + 100 * math.sin(phase))
                color = (0, intensity, intensity // 2)
                pygame.draw.rect(self.screen, color,
                               (array_x + j * cell_size, array_y + i * cell_size,
                                cell_size - 1, cell_size - 1))
                                
        pygame.draw.rect(self.screen, AMBER, 
                        (array_x - 1, array_y - 1, 10 * cell_size + 1, 10 * cell_size + 1), 1)
                        
    def _draw_status_panel(self):
        """Draw system status panel"""
        panel_x = 1140
        panel_y = 60
        panel_w = 200
        panel_h = 300
        
        pygame.draw.rect(self.screen, DARK_GREEN, (panel_x, panel_y, panel_w, panel_h))
        pygame.draw.rect(self.screen, BRIGHT_GREEN, (panel_x, panel_y, panel_w, panel_h), 2)
        
        title = self.font.render("SYSTEM STATUS", True, BRIGHT_GREEN)
        self.screen.blit(title, (panel_x + 10, panel_y + 5))
        
        y_offset = 30
        
        statuses = [
            ("RADAR:", "ACTIVE", BRIGHT_GREEN),
            ("LPI MODE:", "FHSS", CYAN),
            ("QUANTUM:", "ENTANGLED", QUANTUM_BLUE),
            ("ARRAY:", "STEERING", AMBER),
            ("COOLING:", "77K", GREEN),
            ("LINK-16:", "CONNECTED", GREEN),
            ("C4ISR:", "ONLINE", GREEN),
            ("", "", BLACK),
            ("MIL-STD:", "", AMBER),
            ("  461G:", "COMPLIANT", GREEN),
            ("  464C:", "COMPLIANT", GREEN),
            ("  810H:", "COMPLIANT", GREEN),
        ]
        
        for label, value, color in statuses:
            if label:
                label_surface = self.small_font.render(label, True, DIM_GREEN)
                self.screen.blit(label_surface, (panel_x + 10, panel_y + y_offset))
                
                if value:
                    value_surface = self.small_font.render(value, True, color)
                    self.screen.blit(value_surface, (panel_x + 90, panel_y + y_offset))
                    
            y_offset += 18
            
    def _draw_range_doppler(self):
        """Draw range-Doppler display"""
        panel_x = 1140
        panel_y = 380
        panel_w = 200
        panel_h = 200
        
        pygame.draw.rect(self.screen, DARK_GREEN, (panel_x, panel_y, panel_w, panel_h))
        pygame.draw.rect(self.screen, GREEN, (panel_x, panel_y, panel_w, panel_h), 2)
        
        title = self.font.render("RANGE-DOPPLER", True, GREEN)
        self.screen.blit(title, (panel_x + 10, panel_y + 5))
        
        # Simple range-doppler map
        map_x = panel_x + 10
        map_y = panel_y + 30
        map_w = panel_w - 20
        map_h = panel_h - 60
        
        # Draw target responses
        for target in self.targets:
            if target.range_km <= self.max_range:
                # Map to display coordinates
                r = int((target.range_km / self.max_range) * map_h)
                v = int(((target.velocity_mps + 400) / 800) * map_w)
                
                if 0 <= r < map_h and 0 <= v < map_w:
                    # Draw gaussian blob
                    intensity = min(255, int(target.rcs_m2 * 30))
                    for dr in range(-4, 5):
                        for dv in range(-4, 5):
                            px = map_x + v + dv
                            py = map_y + r + dr
                            if map_x <= px < map_x + map_w and map_y <= py < map_y + map_h:
                                dist = math.sqrt(dr*dr + dv*dv)
                                alpha = int(intensity * math.exp(-dist*dist / 8))
                                if alpha > 10:
                                    self.screen.set_at((px, py), (0, alpha, alpha // 2))
                                    
        pygame.draw.rect(self.screen, DIM_GREEN, (map_x, map_y, map_w, map_h), 1)
        
        # Labels
        self.screen.blit(self.label_font.render("0", True, DIM_GREEN), (map_x, map_y + map_h + 2))
        self.screen.blit(self.label_font.render("50km", True, DIM_GREEN), 
                        (map_x + map_w - 25, map_y + map_h + 2))
                        
    def _draw_waveform_panel(self):
        """Draw LPI waveform panel"""
        panel_x = 700
        panel_y = 600
        panel_w = 640
        panel_h = 180
        
        pygame.draw.rect(self.screen, DARK_GREEN, (panel_x, panel_y, panel_w, panel_h))
        pygame.draw.rect(self.screen, CYAN, (panel_x, panel_y, panel_w, panel_h), 2)
        
        title = self.font.render("LPI WAVEFORM MONITOR", True, CYAN)
        self.screen.blit(title, (panel_x + 10, panel_y + 5))
        
        # Waveform display
        wave_x = panel_x + 20
        wave_y = panel_y + 100
        wave_w = 200
        wave_h = 60
        
        # Draw FHSS waveform
        pygame.draw.rect(self.screen, BLACK, (wave_x, wave_y - wave_h // 2, wave_w, wave_h))
        
        points = []
        for i in range(wave_w):
            t = i / wave_w * 10 + self.sim_time * 5
            # Frequency hopping signal
            freq = 50 + 30 * math.sin(t * 2.3) + 20 * math.sin(t * 7.1)
            y = wave_y + int(freq * wave_h / 200) - wave_h // 2
            points.append((wave_x + i, y))
            
        if len(points) > 1:
            pygame.draw.lines(self.screen, CYAN, False, points, 1)
            
        pygame.draw.rect(self.screen, DIM_GREEN, (wave_x, wave_y - wave_h // 2, wave_w, wave_h), 1)
        
        # Labels
        self.screen.blit(self.small_font.render("FHSS Pattern", True, DIM_GREEN),
                        (wave_x, wave_y + wave_h // 2 + 5))
                        
        # Spectrum display
        spec_x = panel_x + 250
        spec_y = panel_y + 100
        spec_w = 180
        spec_h = 60
        
        pygame.draw.rect(self.screen, BLACK, (spec_x, spec_y - spec_h // 2, spec_w, spec_h))
        
        # Draw spectrum
        for i in range(spec_w):
            # Random-looking but deterministic spectrum
            h = int(spec_h * 0.3 * (1 + math.sin(i * 0.3 + self.sim_time * 10) * 
                                   math.sin(i * 0.17 + self.sim_time * 7)))
            h = max(1, min(spec_h - 1, h))
            color_intensity = int(150 + 100 * (h / spec_h))
            pygame.draw.line(self.screen, (0, color_intensity, color_intensity // 2),
                           (spec_x + i, spec_y + spec_h // 2),
                           (spec_x + i, spec_y + spec_h // 2 - h), 1)
                           
        pygame.draw.rect(self.screen, DIM_GREEN, (spec_x, spec_y - spec_h // 2, spec_w, spec_h), 1)
        self.screen.blit(self.small_font.render("Spectrum", True, DIM_GREEN),
                        (spec_x, spec_y + spec_h // 2 + 5))
                        
        # Stats
        stats_x = panel_x + 460
        stats_y = panel_y + 30
        
        stats = [
            f"Bandwidth: 500 MHz",
            f"Hop Rate: 1000 hops/s",
            f"Pd Factor: <0.01",
            f"PRF: 5000 Hz",
            f"Duty Cycle: 10%",
            f"Peak Power: 1 kW",
        ]
        
        for i, stat in enumerate(stats):
            self.screen.blit(self.small_font.render(stat, True, GREEN),
                           (stats_x, stats_y + i * 20))
                           
    def _draw_footer(self):
        """Draw footer bar"""
        pygame.draw.line(self.screen, DIM_GREEN, (0, SCREEN_HEIGHT - 30), 
                        (SCREEN_WIDTH, SCREEN_HEIGHT - 30), 1)
                        
        # Controls hint
        hint = self.small_font.render(
            "ESC: Exit | SPACE: Pause | R: Reset | Mouse: Interact", True, DIM_GREEN)
        self.screen.blit(hint, (20, SCREEN_HEIGHT - 22))
        
        # Classification
        classification = self.small_font.render(
            "UNCLASSIFIED // DEMONSTRATION", True, AMBER)
        self.screen.blit(classification, (SCREEN_WIDTH - 250, SCREEN_HEIGHT - 22))


# =============================================================================
# MAIN APPLICATION
# =============================================================================

class QEMWSVideoDemo:
    """Main application class"""
    
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("QEMWS - Quantum Electromagnetic Metamaterial Warfare System")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.paused = False
        
        # State machine
        self.state = "INTRO"  # INTRO, MAIN
        
        # Components
        self.intro = IntroSequence(self.screen)
        self.radar_display = MainRadarDisplay(self.screen)
        
    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_SPACE:
                    if self.state == "INTRO":
                        self.state = "MAIN"  # Skip intro
                    else:
                        self.paused = not self.paused
                elif event.key == pygame.K_r:
                    self.radar_display = MainRadarDisplay(self.screen)
                    
    def update(self, dt: float):
        if self.state == "INTRO":
            if not self.intro.update(dt):
                self.state = "MAIN"
        elif self.state == "MAIN" and not self.paused:
            self.radar_display.update(dt)
            
    def draw(self):
        if self.state == "INTRO":
            self.intro.draw()
        elif self.state == "MAIN":
            self.radar_display.draw()
            
            if self.paused:
                # Draw pause overlay
                font = pygame.font.SysFont('consolas', 48, bold=True)
                pause_text = font.render("PAUSED", True, AMBER)
                rect = pause_text.get_rect(center=(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2))
                
                # Semi-transparent background
                s = pygame.Surface((200, 60))
                s.set_alpha(180)
                s.fill(BLACK)
                self.screen.blit(s, (rect.x - 20, rect.y - 10))
                
                self.screen.blit(pause_text, rect)
                
        pygame.display.flip()
        
    def run(self):
        print("\n" + "="*70)
        print("  QEMWS VIDEO DEMONSTRATION")
        print("  Quantum Electromagnetic Metamaterial Warfare System")
        print("="*70)
        print("\nStarting cinematic demonstration...")
        print("\nControls:")
        print("  SPACE - Skip intro / Pause")
        print("  R     - Reset scenario")
        print("  ESC   - Exit")
        print("="*70 + "\n")
        
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            
            self.handle_events()
            self.update(dt)
            self.draw()
            
        pygame.quit()


def main():
    """Entry point"""
    demo = QEMWSVideoDemo()
    demo.run()


if __name__ == "__main__":
    main()
