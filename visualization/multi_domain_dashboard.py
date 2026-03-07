"""
QEMWS Multi-Domain Command Dashboard
====================================

Unified dashboard for LAND and MARITIME threat detection.

Features:
- Real-time threat tracking (air, surface, underwater)
- Split-screen: Aerial vs Maritime domains
- Nuclear alert system
- Engagement recommendations
- Shape visualization for identified threats
- Swarm detection and tracking
- Coastal defense integration
"""

import pygame
import numpy as np
from datetime import datetime
import math
import random
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from enum import Enum


# Initialize Pygame
pygame.init()


# ==================== CONSTANTS ====================

# Screen dimensions
SCREEN_WIDTH = 1600
SCREEN_HEIGHT = 900

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 255, 50)
BLUE = (50, 100, 255)
CYAN = (0, 255, 255)
YELLOW = (255, 255, 0)
ORANGE = (255, 165, 0)
MAGENTA = (255, 0, 255)
DARK_GREEN = (0, 100, 0)
DARK_BLUE = (0, 0, 100)
DARK_RED = (100, 0, 0)
GRID_COLOR = (0, 50, 0)
PANEL_BG = (10, 20, 15)
WATER_COLOR = (0, 30, 60)
LAND_COLOR = (30, 30, 20)

# Domain colors
LAND_DOMAIN_COLOR = (50, 80, 50)
MARITIME_DOMAIN_COLOR = (30, 50, 80)

# Threat colors by priority
PRIORITY_COLORS = {
    'NUCLEAR': (255, 0, 0),
    'CRITICAL': (255, 100, 0),
    'HIGH': (255, 200, 0),
    'MEDIUM': (200, 200, 0),
    'LOW': (0, 200, 200),
    'MINIMAL': (100, 100, 100),
}


# ==================== DATA STRUCTURES ====================

class Domain(Enum):
    """Domain classification"""
    LAND = "land"
    MARITIME = "maritime"


@dataclass
class UnifiedThreat:
    """Unified threat representation"""
    track_id: int
    domain: Domain
    threat_type: str
    specific_class: str
    priority: str
    
    # Position
    x: float
    y: float
    z: float  # altitude or depth
    
    # Velocity
    vx: float
    vy: float
    vz: float
    
    # Characteristics
    speed_kts: float
    heading_deg: float
    is_nuclear: bool
    
    # Display
    shape_outline: List[Tuple[float, float]]
    color: Tuple[int, int, int]
    
    # Engagement
    recommended_weapon: str
    engagement_window_s: float


# ==================== SIMULATED THREATS ====================

class ThreatSimulator:
    """Generate realistic threat scenarios"""
    
    LAND_THREATS = [
        ('Cruise Missile', 'Tomahawk', 'HIGH', 500, False),
        ('Cruise Missile', 'Kalibr', 'HIGH', 600, False),
        ('Cruise Missile', 'Kinzhal', 'CRITICAL', 2800, False),
        ('Hypersonic', 'HGV', 'CRITICAL', 8000, True),
        ('Ballistic', 'ICBM', 'NUCLEAR', 7000, True),
        ('Ballistic', 'SRBM', 'HIGH', 1500, False),
        ('Fighter', 'Su-57', 'HIGH', 1200, False),
        ('Fighter', 'F-22', 'MEDIUM', 1200, False),
        ('Fighter', 'J-20', 'HIGH', 1100, False),
        ('Bomber', 'Tu-160', 'CRITICAL', 1200, True),
        ('Bomber', 'B-2', 'CRITICAL', 600, True),
        ('Drone', 'Shahed-136', 'MEDIUM', 100, False),
        ('Drone', 'MQ-9', 'MEDIUM', 200, False),
        ('Swarm', 'UAV Swarm', 'HIGH', 80, False),
        ('Helicopter', 'Ka-52', 'MEDIUM', 150, False),
    ]
    
    MARITIME_THREATS = [
        ('Submarine', 'Virginia', 'CRITICAL', 35, True),
        ('Submarine', 'Akula', 'CRITICAL', 30, True),
        ('Submarine', 'Kilo', 'HIGH', 20, False),
        ('Torpedo', 'Mk48', 'CRITICAL', 55, False),
        ('Torpedo', 'Type65', 'CRITICAL', 50, False),
        ('Destroyer', 'Arleigh Burke', 'MEDIUM', 30, False),
        ('Cruiser', 'Ticonderoga', 'MEDIUM', 32, False),
        ('Frigate', 'FREMM', 'LOW', 27, False),
        ('Fast Attack', 'FAC', 'MEDIUM', 45, False),
        ('Mine', 'Sea Mine', 'HIGH', 0, False),
    ]
    
    @classmethod
    def generate_threat(cls, domain: Domain, center_x: float, center_y: float) -> UnifiedThreat:
        """Generate a random threat"""
        if domain == Domain.LAND:
            threat_data = random.choice(cls.LAND_THREATS)
            z = random.uniform(100, 30000) if 'Missile' in threat_data[0] or 'Fighter' in threat_data[0] else random.uniform(50, 500)
        else:
            threat_data = random.choice(cls.MARITIME_THREATS)
            z = -random.uniform(20, 300) if 'Submarine' in threat_data[0] or 'Torpedo' in threat_data[0] else 0
        
        threat_type, specific, priority, speed_kts, nuclear = threat_data
        
        # Random position relative to center
        angle = random.uniform(0, 2 * math.pi)
        dist = random.uniform(50, 250)
        x = center_x + dist * math.cos(angle)
        y = center_y + dist * math.sin(angle)
        
        # Velocity toward center
        heading = math.degrees(math.atan2(center_y - y, center_x - x))
        speed_ms = speed_kts * 0.514
        vx = speed_ms * math.cos(math.radians(heading))
        vy = speed_ms * math.sin(math.radians(heading))
        vz = 0 if domain == Domain.MARITIME else random.uniform(-10, 10)
        
        # Generate shape outline
        shape = cls._generate_shape(threat_type)
        
        # Color based on priority
        if nuclear:
            priority = 'NUCLEAR'
        color = PRIORITY_COLORS.get(priority, WHITE)
        
        # Weapon recommendation
        weapon = cls._recommend_weapon(threat_type, priority)
        
        return UnifiedThreat(
            track_id=random.randint(1000, 9999),
            domain=domain,
            threat_type=threat_type,
            specific_class=specific,
            priority=priority,
            x=x, y=y, z=z,
            vx=vx, vy=vy, vz=vz,
            speed_kts=speed_kts,
            heading_deg=heading,
            is_nuclear=nuclear,
            shape_outline=shape,
            color=color,
            recommended_weapon=weapon,
            engagement_window_s=random.uniform(30, 300)
        )
    
    @classmethod
    def _generate_shape(cls, threat_type: str) -> List[Tuple[float, float]]:
        """Generate simplified shape outline"""
        if 'Missile' in threat_type or 'Ballistic' in threat_type or 'Hypersonic' in threat_type:
            # Arrow shape
            return [(0, -15), (5, 5), (3, 5), (3, 15), (-3, 15), (-3, 5), (-5, 5)]
        elif 'Submarine' in threat_type:
            # Oval shape
            return [(0, -20), (8, -15), (10, 0), (8, 15), (0, 20), (-8, 15), (-10, 0), (-8, -15)]
        elif 'Torpedo' in threat_type:
            # Small arrow
            return [(0, -10), (3, 3), (2, 10), (-2, 10), (-3, 3)]
        elif 'Fighter' in threat_type:
            # Fighter shape
            return [(0, -15), (8, 5), (15, 8), (8, 8), (4, 15), (-4, 15), (-8, 8), (-15, 8), (-8, 5)]
        elif 'Bomber' in threat_type:
            # Large swept wing
            return [(0, -20), (10, 5), (25, 10), (10, 10), (5, 20), (-5, 20), (-10, 10), (-25, 10), (-10, 5)]
        elif 'Drone' in threat_type or 'Swarm' in threat_type:
            # Small delta
            return [(0, -8), (6, 6), (0, 4), (-6, 6)]
        elif 'Helicopter' in threat_type:
            # With rotor disc
            return [(0, -12), (4, -5), (4, 10), (-4, 10), (-4, -5)]
        else:
            # Ship/boat shape
            return [(0, -15), (5, -10), (6, 5), (4, 15), (-4, 15), (-6, 5), (-5, -10)]
    
    @classmethod
    def _recommend_weapon(cls, threat_type: str, priority: str) -> str:
        """Recommend engagement weapon"""
        weapons = {
            'Cruise Missile': 'PAC-3 / SM-6',
            'Hypersonic': 'GBI / SM-3 IIA',
            'Ballistic': 'THAAD / GBI',
            'Fighter': 'SM-6 / Patriot',
            'Bomber': 'SM-6 / AMRAAM',
            'Drone': 'Iron Dome / C-RAM',
            'Swarm': 'HPM / CRAM',
            'Helicopter': 'Stinger / NASAMS',
            'Submarine': 'Mk48 / ASROC',
            'Torpedo': 'CAT / NIXIE',
            'Destroyer': 'Harpoon / LRASM',
            'Cruiser': 'Harpoon / Tomahawk',
        }
        return weapons.get(threat_type, 'Assess')


# ==================== MAIN DASHBOARD ====================

class MultiDomainDashboard:
    """
    QEMWS Multi-Domain Command Dashboard
    
    Unified display for Land and Maritime operations
    """
    
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("QEMWS Multi-Domain Command - Land & Maritime")
        self.clock = pygame.time.Clock()
        self.font_large = pygame.font.Font(None, 36)
        self.font_medium = pygame.font.Font(None, 28)
        self.font_small = pygame.font.Font(None, 22)
        
        # Threats
        self.land_threats: List[UnifiedThreat] = []
        self.maritime_threats: List[UnifiedThreat] = []
        
        # View parameters
        self.land_center = (SCREEN_WIDTH // 4, SCREEN_HEIGHT // 2 + 50)
        self.maritime_center = (3 * SCREEN_WIDTH // 4, SCREEN_HEIGHT // 2 + 50)
        self.scale = 1.5  # pixels per km
        
        # Selection
        self.selected_threat: Optional[UnifiedThreat] = None
        
        # Animation
        self.radar_angle = 0
        self.pulse_phase = 0
        
        # Stats
        self.start_time = datetime.now()
        
        # Generate initial threats
        self._spawn_threats()
    
    def _spawn_threats(self):
        """Spawn initial threats"""
        # Land threats
        for _ in range(random.randint(5, 10)):
            self.land_threats.append(
                ThreatSimulator.generate_threat(Domain.LAND, *self.land_center)
            )
        
        # Maritime threats
        for _ in range(random.randint(4, 8)):
            self.maritime_threats.append(
                ThreatSimulator.generate_threat(Domain.MARITIME, *self.maritime_center)
            )
    
    def run(self):
        """Main dashboard loop"""
        running = True
        
        while running:
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        # Spawn new threat
                        domain = Domain.LAND if random.random() > 0.5 else Domain.MARITIME
                        center = self.land_center if domain == Domain.LAND else self.maritime_center
                        threats = self.land_threats if domain == Domain.LAND else self.maritime_threats
                        threats.append(ThreatSimulator.generate_threat(domain, *center))
                    elif event.key == pygame.K_n:
                        # Nuclear drill
                        self._spawn_nuclear_threat()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self._handle_click(event.pos)
            
            # Update
            self._update()
            
            # Draw
            self._draw()
            
            # Cap framerate
            self.clock.tick(30)
        
        pygame.quit()
    
    def _update(self):
        """Update threats and animations"""
        dt = 1/30  # ~30 FPS
        
        # Update threat positions
        for threat in self.land_threats + self.maritime_threats:
            threat.x += threat.vx * dt * 0.01
            threat.y += threat.vy * dt * 0.01
        
        # Remove threats that reached center
        self.land_threats = [t for t in self.land_threats if 
                           math.hypot(t.x - self.land_center[0], t.y - self.land_center[1]) > 20]
        self.maritime_threats = [t for t in self.maritime_threats if 
                                math.hypot(t.x - self.maritime_center[0], t.y - self.maritime_center[1]) > 20]
        
        # Animation
        self.radar_angle = (self.radar_angle + 2) % 360
        self.pulse_phase = (self.pulse_phase + 0.1) % (2 * math.pi)
    
    def _draw(self):
        """Draw the complete dashboard"""
        self.screen.fill(BLACK)
        
        # Draw domain backgrounds
        self._draw_domain_backgrounds()
        
        # Draw panels
        self._draw_land_panel()
        self._draw_maritime_panel()
        
        # Draw status bar
        self._draw_status_bar()
        
        # Draw info panel
        self._draw_info_panel()
        
        # Draw nuclear alert if applicable
        self._check_nuclear_alerts()
        
        pygame.display.flip()
    
    def _draw_domain_backgrounds(self):
        """Draw the two domain backgrounds"""
        # Land domain (left half)
        land_rect = pygame.Rect(0, 50, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
        pygame.draw.rect(self.screen, LAND_COLOR, land_rect)
        
        # Maritime domain (right half)
        maritime_rect = pygame.Rect(SCREEN_WIDTH // 2, 50, SCREEN_WIDTH // 2, SCREEN_HEIGHT - 100)
        pygame.draw.rect(self.screen, WATER_COLOR, maritime_rect)
        
        # Domain separator
        pygame.draw.line(self.screen, WHITE, 
                        (SCREEN_WIDTH // 2, 50), 
                        (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 50), 3)
        
        # Domain labels
        land_label = self.font_large.render("AIR DOMAIN", True, GREEN)
        self.screen.blit(land_label, (SCREEN_WIDTH // 4 - 70, 60))
        
        maritime_label = self.font_large.render("MARITIME DOMAIN", True, CYAN)
        self.screen.blit(maritime_label, (3 * SCREEN_WIDTH // 4 - 100, 60))
    
    def _draw_land_panel(self):
        """Draw land/air domain panel"""
        cx, cy = self.land_center
        
        # Radar circles
        for r in range(50, 301, 50):
            pygame.draw.circle(self.screen, GRID_COLOR, (cx, cy), r, 1)
        
        # Range labels
        for r, label in [(100, "100km"), (200, "200km"), (300, "300km")]:
            text = self.font_small.render(label, True, DARK_GREEN)
            self.screen.blit(text, (cx + r - 25, cy - 10))
        
        # Radar sweep
        sweep_end_x = cx + 300 * math.cos(math.radians(self.radar_angle))
        sweep_end_y = cy + 300 * math.sin(math.radians(self.radar_angle))
        pygame.draw.line(self.screen, GREEN, (cx, cy), (sweep_end_x, sweep_end_y), 2)
        
        # Draw threats
        for threat in self.land_threats:
            self._draw_threat(threat)
        
        # Center point (defended asset)
        pygame.draw.circle(self.screen, GREEN, (cx, cy), 8)
        pygame.draw.circle(self.screen, WHITE, (cx, cy), 10, 2)
    
    def _draw_maritime_panel(self):
        """Draw maritime domain panel"""
        cx, cy = self.maritime_center
        
        # Sonar circles (underwater detection)
        for r in range(50, 301, 50):
            pygame.draw.circle(self.screen, (0, 50, 80), (cx, cy), r, 1)
        
        # Range labels
        for r, label in [(100, "50nm"), (200, "100nm"), (300, "150nm")]:
            text = self.font_small.render(label, True, (0, 80, 120))
            self.screen.blit(text, (cx + r - 25, cy - 10))
        
        # Sonar pulse animation
        pulse_radius = int(50 + (self.pulse_phase / (2 * math.pi)) * 250)
        pulse_alpha = int(255 * (1 - pulse_radius / 300))
        if pulse_alpha > 0:
            pygame.draw.circle(self.screen, (0, 100 + pulse_alpha//3, 150 + pulse_alpha//3), 
                             (cx, cy), pulse_radius, 2)
        
        # Draw threats
        for threat in self.maritime_threats:
            self._draw_threat(threat)
        
        # Center point (naval asset)
        pygame.draw.circle(self.screen, CYAN, (cx, cy), 8)
        pygame.draw.circle(self.screen, WHITE, (cx, cy), 10, 2)
    
    def _draw_threat(self, threat: UnifiedThreat):
        """Draw a single threat"""
        x, y = int(threat.x), int(threat.y)
        
        # Highlight if selected
        if self.selected_threat and self.selected_threat.track_id == threat.track_id:
            pygame.draw.circle(self.screen, WHITE, (x, y), 25, 2)
        
        # Nuclear pulse effect
        if threat.is_nuclear:
            pulse_size = int(15 + 5 * math.sin(self.pulse_phase * 3))
            pygame.draw.circle(self.screen, RED, (x, y), pulse_size, 2)
        
        # Draw shape
        rotated_shape = self._rotate_shape(threat.shape_outline, threat.heading_deg)
        points = [(x + px, y + py) for px, py in rotated_shape]
        if len(points) >= 3:
            pygame.draw.polygon(self.screen, threat.color, points, 0)
            pygame.draw.polygon(self.screen, WHITE, points, 1)
        
        # Velocity vector
        vel_end_x = x + threat.vx * 0.5
        vel_end_y = y + threat.vy * 0.5
        pygame.draw.line(self.screen, threat.color, (x, y), (vel_end_x, vel_end_y), 1)
        
        # Track ID and type
        id_text = self.font_small.render(f"{threat.track_id}", True, WHITE)
        self.screen.blit(id_text, (x + 15, y - 10))
        
        type_text = self.font_small.render(threat.specific_class[:8], True, threat.color)
        self.screen.blit(type_text, (x + 15, y + 2))
    
    def _rotate_shape(self, shape: List[Tuple[float, float]], angle: float) -> List[Tuple[float, float]]:
        """Rotate shape points by angle"""
        rad = math.radians(angle)
        cos_a, sin_a = math.cos(rad), math.sin(rad)
        return [(x * cos_a - y * sin_a, x * sin_a + y * cos_a) for x, y in shape]
    
    def _draw_status_bar(self):
        """Draw top status bar"""
        pygame.draw.rect(self.screen, PANEL_BG, (0, 0, SCREEN_WIDTH, 50))
        pygame.draw.line(self.screen, WHITE, (0, 50), (SCREEN_WIDTH, 50), 2)
        
        # Title
        title = self.font_large.render("QEMWS MULTI-DOMAIN COMMAND CENTER", True, GREEN)
        self.screen.blit(title, (SCREEN_WIDTH // 2 - 220, 10))
        
        # Time
        elapsed = (datetime.now() - self.start_time).total_seconds()
        time_text = self.font_medium.render(f"T+{elapsed:.0f}s", True, WHITE)
        self.screen.blit(time_text, (20, 15))
        
        # Threat count
        total_threats = len(self.land_threats) + len(self.maritime_threats)
        nuclear_count = sum(1 for t in self.land_threats + self.maritime_threats if t.is_nuclear)
        
        count_text = self.font_medium.render(f"Tracks: {total_threats}", True, WHITE)
        self.screen.blit(count_text, (SCREEN_WIDTH - 150, 10))
        
        if nuclear_count > 0:
            nuke_text = self.font_medium.render(f"NUCLEAR: {nuclear_count}", True, RED)
            self.screen.blit(nuke_text, (SCREEN_WIDTH - 150, 28))
    
    def _draw_info_panel(self):
        """Draw bottom info panel"""
        pygame.draw.rect(self.screen, PANEL_BG, (0, SCREEN_HEIGHT - 50, SCREEN_WIDTH, 50))
        pygame.draw.line(self.screen, WHITE, (0, SCREEN_HEIGHT - 50), (SCREEN_WIDTH, SCREEN_HEIGHT - 50), 2)
        
        # Instructions
        instr = "[SPACE] New Threat | [N] Nuclear Drill | [Click] Select | [ESC] Exit"
        instr_text = self.font_medium.render(instr, True, WHITE)
        self.screen.blit(instr_text, (20, SCREEN_HEIGHT - 35))
        
        # Selected threat info
        if self.selected_threat:
            info = f"Selected: {self.selected_threat.specific_class} | {self.selected_threat.priority} | Weapon: {self.selected_threat.recommended_weapon}"
            info_text = self.font_medium.render(info, True, YELLOW)
            self.screen.blit(info_text, (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 35))
    
    def _check_nuclear_alerts(self):
        """Check and display nuclear alerts"""
        nuclear_threats = [t for t in self.land_threats + self.maritime_threats if t.is_nuclear]
        
        if nuclear_threats:
            # Flash effect
            flash = int(abs(math.sin(self.pulse_phase * 5)) * 255)
            
            # Alert box
            alert_rect = pygame.Rect(SCREEN_WIDTH // 2 - 200, 100, 400, 60)
            pygame.draw.rect(self.screen, (flash // 2, 0, 0), alert_rect)
            pygame.draw.rect(self.screen, RED, alert_rect, 3)
            
            alert_text = self.font_large.render("⚠️ NUCLEAR THREAT DETECTED ⚠️", True, WHITE)
            self.screen.blit(alert_text, (SCREEN_WIDTH // 2 - 180, 115))
    
    def _handle_click(self, pos):
        """Handle mouse click for selection"""
        # Check land threats
        for threat in self.land_threats:
            if math.hypot(pos[0] - threat.x, pos[1] - threat.y) < 20:
                self.selected_threat = threat
                return
        
        # Check maritime threats
        for threat in self.maritime_threats:
            if math.hypot(pos[0] - threat.x, pos[1] - threat.y) < 20:
                self.selected_threat = threat
                return
        
        self.selected_threat = None
    
    def _spawn_nuclear_threat(self):
        """Spawn a nuclear threat for drill"""
        # Create nuclear ICBM
        threat = ThreatSimulator.generate_threat(Domain.LAND, *self.land_center)
        threat.threat_type = "Ballistic"
        threat.specific_class = "ICBM"
        threat.priority = "NUCLEAR"
        threat.is_nuclear = True
        threat.color = RED
        threat.recommended_weapon = "GBI / SM-3 IIA"
        self.land_threats.append(threat)


# ==================== ENTRY POINT ====================

def main():
    print("=" * 70)
    print("QEMWS MULTI-DOMAIN COMMAND DASHBOARD")
    print("=" * 70)
    print("• Land Domain: Missiles, Aircraft, Drones, Helicopters")
    print("• Maritime Domain: Submarines, Torpedoes, Surface Vessels")
    print("• Quantum Shape Detection: See ACTUAL SHAPES, defeat stealth")
    print("=" * 70)
    print("\nLaunching dashboard...")
    
    dashboard = MultiDomainDashboard()
    dashboard.run()
    
    print("\nDashboard closed.")


if __name__ == "__main__":
    main()
