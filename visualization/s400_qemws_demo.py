"""
QEMWS S-400 Class Air Defense System Visualization
===================================================
S-400 Triumf Specifications Integrated:
- 600km radar detection range
- 400km missile interception range  
- Multiple missile variants (40N6, 48N6, 9M96, 9M100)
- Multi-target engagement capability
- DefenseNet AI-driven interception algorithms

Physical Structure Layout (CAD):
- 91N6E Big Bird Surveillance Radar
- 92N6E Grave Stone Fire Control Radar
- 55K6E Command Post Vehicle
- 5P85 Transporter Erector Launchers (TELs)
- Support vehicles and power systems

Author: QEMWS Development Team
Version: 2.0 - S-400 Class Upgrade
"""

import pygame
import math
import numpy as np
from dataclasses import dataclass, field
from typing import List, Dict, Tuple, Optional
from enum import Enum
import time


# =============================================================================
# S-400 SPECIFICATIONS
# =============================================================================

class S400Specs:
    """S-400 Triumf System Specifications"""
    
    # Detection Ranges (km)
    SURVEILLANCE_RADAR_RANGE = 600      # 91N6E Big Bird
    TRACKING_RADAR_RANGE = 400          # 92N6E Grave Stone
    
    # Missile Variants
    MISSILES = {
        '40N6E': {'range': 400, 'altitude': 185, 'speed': 4800, 'color': (255, 0, 0)},
        '48N6DM': {'range': 250, 'altitude': 35, 'speed': 2100, 'color': (255, 128, 0)},
        '9M96E2': {'range': 120, 'altitude': 30, 'speed': 1000, 'color': (255, 255, 0)},
        '9M100': {'range': 40, 'altitude': 15, 'speed': 900, 'color': (0, 255, 0)}
    }
    
    # System Capabilities
    MAX_TRACKED_TARGETS = 300
    MAX_ENGAGED_TARGETS = 72
    MAX_GUIDED_MISSILES = 160
    SCAN_RATE_RPM = 3
    REACTION_TIME_SEC = 9
    
    # Physical Dimensions (meters)
    TEL_LENGTH = 14.0
    TEL_WIDTH = 3.2
    TEL_HEIGHT = 3.8
    RADAR_DISH_DIAMETER = 8.0
    COMMAND_POST_LENGTH = 12.0


# =============================================================================
# TARGET CLASSIFICATION (DefenseNet Integration)
# =============================================================================

class ThreatType(Enum):
    BALLISTIC_MISSILE = "BALLISTIC"
    CRUISE_MISSILE = "CRUISE"
    AIRCRAFT = "AIRCRAFT"
    HELICOPTER = "HELICOPTER"
    UAV_SWARM = "UAV_SWARM"
    STEALTH = "STEALTH"
    DECOY = "DECOY"
    UNKNOWN = "UNKNOWN"


class ThreatRole(Enum):
    """DefenseNet threat role classification"""
    JAMMER = "JAMMER"
    DECOY = "DECOY"
    COMMAND = "COMMAND"
    PAYLOAD = "PAYLOAD"
    UNKNOWN = "UNKNOWN"


@dataclass
class Target:
    """Enhanced target with DefenseNet classification"""
    id: str
    x: float  # km from center
    y: float  # km from center
    altitude: float  # km
    speed: float  # m/s
    heading: float  # degrees
    rcs: float  # radar cross section m²
    threat_type: ThreatType = ThreatType.UNKNOWN
    threat_role: ThreatRole = ThreatRole.UNKNOWN
    threat_score: float = 0.0
    coordination_score: float = 0.0
    is_tracked: bool = False
    is_engaged: bool = False
    missile_assigned: str = ""
    time_to_intercept: float = 0.0
    
    # Movement
    velocity_x: float = 0.0
    velocity_y: float = 0.0
    
    def update(self, dt: float):
        """Update target position"""
        self.x += self.velocity_x * dt
        self.y += self.velocity_y * dt
        
    def distance_from_center(self) -> float:
        return math.sqrt(self.x**2 + self.y**2)


@dataclass
class Interceptor:
    """S-400 Interceptor Missile"""
    id: str
    missile_type: str
    x: float = 0.0
    y: float = 0.0
    altitude: float = 0.0
    target_id: str = ""
    launched: bool = False
    launch_time: float = 0.0
    intercept_time: float = 0.0
    is_active: bool = True
    
    def update(self, dt: float, target: Optional[Target]):
        if self.launched and target and self.is_active:
            # Proportional navigation towards target
            dx = target.x - self.x
            dy = target.y - self.y
            dist = math.sqrt(dx**2 + dy**2)
            
            if dist < 1.0:  # Intercept
                self.is_active = False
                return True
            
            speed = S400Specs.MISSILES[self.missile_type]['speed'] / 3600  # km/s
            self.x += (dx/dist) * speed * dt
            self.y += (dy/dist) * speed * dt
        return False


# =============================================================================
# DEFENSENET INTERCEPTION ALGORITHM (Integrated)
# =============================================================================

class DefenseNetInterceptor:
    """
    DefenseNet AI-driven interception algorithm
    Integrates GNN-based threat classification with S-400 engagement
    """
    
    def __init__(self):
        self.role_names = ['JAMMER', 'DECOY', 'COMMAND', 'PAYLOAD']
        
    def classify_threat(self, target: Target) -> Tuple[ThreatRole, float]:
        """Classify target threat role using DefenseNet logic"""
        # Simplified DefenseNet classification
        # In production: would use MultiDomainThreatGNN model
        
        # High RCS + High altitude = likely command
        if target.rcs > 5.0 and target.altitude > 15:
            return ThreatRole.COMMAND, 0.85
        
        # Very low RCS + jamming signature = jammer
        if target.rcs < 0.1:
            return ThreatRole.JAMMER, 0.9
        
        # Medium RCS + erratic = decoy
        if 0.1 < target.rcs < 1.0 and target.speed > 500:
            return ThreatRole.DECOY, 0.75
        
        # Standard profile = payload
        return ThreatRole.PAYLOAD, 0.8
    
    def compute_threat_score(self, target: Target, other_targets: List[Target]) -> float:
        """Compute DefenseNet threat score"""
        base_score = 0.5
        
        # Distance factor (closer = higher threat)
        dist = target.distance_from_center()
        if dist < 100:
            base_score += 0.3
        elif dist < 200:
            base_score += 0.2
        elif dist < 400:
            base_score += 0.1
        
        # Speed factor
        if target.speed > 2000:  # High speed
            base_score += 0.15
        elif target.speed > 1000:
            base_score += 0.1
        
        # Coordination factor (swarm detection)
        nearby = sum(1 for t in other_targets 
                    if math.sqrt((t.x-target.x)**2 + (t.y-target.y)**2) < 50)
        if nearby > 3:
            base_score += 0.2  # Coordinated attack
        
        return min(base_score, 1.0)
    
    def plan_intercept_sequence(self, targets: List[Target]) -> List[Dict]:
        """Generate DefenseNet intercept sequence"""
        sequence = []
        
        # Sort by threat score descending
        sorted_targets = sorted(targets, key=lambda t: t.threat_score, reverse=True)
        
        # Phase 1: EW against jammers
        jammers = [t for t in sorted_targets if t.threat_role == ThreatRole.JAMMER]
        for j in jammers:
            sequence.append({
                'target': j.id,
                'action': 'ELECTRONIC_WARFARE',
                'timing': 'T+0s',
                'priority': 1
            })
        
        # Phase 2: Command nodes
        commands = [t for t in sorted_targets if t.threat_role == ThreatRole.COMMAND]
        for i, c in enumerate(commands):
            sequence.append({
                'target': c.id,
                'action': 'KINETIC_INTERCEPT',
                'timing': f'T+{5+i*3}s',
                'priority': 2,
                'missile': '40N6E' if c.distance_from_center() > 250 else '48N6DM'
            })
        
        # Phase 3: Payloads
        payloads = [t for t in sorted_targets if t.threat_role == ThreatRole.PAYLOAD]
        for i, p in enumerate(payloads):
            dist = p.distance_from_center()
            missile = self._select_missile(dist)
            sequence.append({
                'target': p.id,
                'action': 'KINETIC_INTERCEPT',
                'timing': f'T+{15+i*2}s',
                'priority': 3,
                'missile': missile
            })
        
        return sequence
    
    def _select_missile(self, distance: float) -> str:
        """Select optimal missile for engagement range"""
        if distance > 250:
            return '40N6E'
        elif distance > 120:
            return '48N6DM'
        elif distance > 40:
            return '9M96E2'
        else:
            return '9M100'


# =============================================================================
# COLORS
# =============================================================================

class Colors:
    BLACK = (0, 0, 0)
    WHITE = (255, 255, 255)
    DARK_GREEN = (0, 40, 0)
    GREEN = (0, 255, 0)
    BRIGHT_GREEN = (0, 200, 0)
    DIM_GREEN = (0, 100, 0)
    RED = (255, 0, 0)
    YELLOW = (255, 255, 0)
    ORANGE = (255, 165, 0)
    CYAN = (0, 255, 255)
    BLUE = (0, 100, 255)
    MAGENTA = (255, 0, 255)
    GRAY = (100, 100, 100)
    DARK_GRAY = (40, 40, 40)
    THREAT_RED = (255, 50, 50)
    ENGAGED_ORANGE = (255, 165, 0)
    MISSILE_TRAIL = (255, 200, 100)


# =============================================================================
# S-400 SOLID STRUCTURE CAD VIEW
# =============================================================================

class S400SolidStructure:
    """
    S-400 Physical Structure CAD Visualization
    Shows detailed solid model of the air defense battery
    """
    
    def __init__(self, surface: pygame.Surface, rect: pygame.Rect):
        self.surface = surface
        self.rect = rect
        self.rotation = 0
        self.elevation = 25
        self.zoom = 1.0
        
        # Battery components positions (relative to center)
        self.components = self._init_battery_layout()
    
    def _init_battery_layout(self) -> List[Dict]:
        """Initialize S-400 battery layout"""
        return [
            # 91N6E Big Bird Surveillance Radar
            {
                'name': '91N6E\nBIG BIRD',
                'type': 'radar',
                'x': 0, 'y': -80,
                'width': 50, 'height': 30,
                'color': (60, 100, 60),
                'detail_color': (80, 140, 80),
                'antenna_type': 'phased_array'
            },
            # 92N6E Grave Stone Fire Control
            {
                'name': '92N6E\nGRAVE STONE',
                'type': 'radar',
                'x': 60, 'y': -40,
                'width': 40, 'height': 25,
                'color': (50, 90, 50),
                'detail_color': (70, 120, 70),
                'antenna_type': 'fire_control'
            },
            # 55K6E Command Post
            {
                'name': '55K6E\nCOMMAND',
                'type': 'command',
                'x': -80, 'y': 0,
                'width': 60, 'height': 25,
                'color': (70, 70, 90),
                'detail_color': (90, 90, 120),
                'antenna_type': 'comm'
            },
            # TEL 1 - 40N6E Long Range
            {
                'name': 'TEL-1\n40N6E',
                'type': 'tel',
                'x': -40, 'y': 60,
                'width': 45, 'height': 18,
                'color': (80, 80, 60),
                'detail_color': (100, 100, 80),
                'missiles': 4,
                'missile_type': '40N6E'
            },
            # TEL 2 - 48N6DM Medium Range
            {
                'name': 'TEL-2\n48N6DM',
                'type': 'tel',
                'x': 20, 'y': 60,
                'width': 45, 'height': 18,
                'color': (80, 80, 60),
                'detail_color': (100, 100, 80),
                'missiles': 4,
                'missile_type': '48N6DM'
            },
            # TEL 3 - 9M96E2 Short Range
            {
                'name': 'TEL-3\n9M96E2',
                'type': 'tel',
                'x': 80, 'y': 60,
                'width': 35, 'height': 15,
                'color': (80, 80, 60),
                'detail_color': (100, 100, 80),
                'missiles': 8,
                'missile_type': '9M96E2'
            },
            # TEL 4 - 9M100 Point Defense
            {
                'name': 'TEL-4\n9M100',
                'type': 'tel',
                'x': -100, 'y': 60,
                'width': 30, 'height': 12,
                'color': (80, 80, 60),
                'detail_color': (100, 100, 80),
                'missiles': 16,
                'missile_type': '9M100'
            },
            # Power Supply Unit
            {
                'name': 'PSU\n63T6E',
                'type': 'support',
                'x': 100, 'y': -60,
                'width': 35, 'height': 20,
                'color': (70, 70, 70),
                'detail_color': (90, 90, 90),
                'antenna_type': None
            },
            # Maintenance Vehicle
            {
                'name': 'MAINT\nVEHICLE',
                'type': 'support',
                'x': -120, 'y': -60,
                'width': 30, 'height': 15,
                'color': (60, 60, 60),
                'detail_color': (80, 80, 80),
                'antenna_type': None
            }
        ]
    
    def draw(self, active_missiles: List[str] = None):
        """Draw the S-400 solid structure"""
        cx, cy = self.rect.centerx, self.rect.centery
        
        # Background
        pygame.draw.rect(self.surface, Colors.DARK_GRAY, self.rect)
        pygame.draw.rect(self.surface, Colors.GREEN, self.rect, 2)
        
        # Title
        font = pygame.font.SysFont('consolas', 14, bold=True)
        title = font.render("S-400 TRIUMF BATTERY LAYOUT - 3D CAD VIEW", True, Colors.GREEN)
        self.surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        # Grid on ground
        self._draw_ground_grid(cx, cy)
        
        # Draw components with 3D effect
        for comp in sorted(self.components, key=lambda c: c['y']):
            self._draw_component_3d(cx, cy, comp, active_missiles)
        
        # Connection lines between units
        self._draw_data_links(cx, cy)
        
        # Scale indicator
        scale_font = pygame.font.SysFont('consolas', 10)
        scale_text = scale_font.render("Scale: 1 pixel = 1 meter", True, Colors.DIM_GREEN)
        self.surface.blit(scale_text, (self.rect.x + 10, self.rect.bottom - 20))
        
        # Rotation indicator
        rot_text = scale_font.render(f"View Rotation: {self.rotation:.1f}°  Elevation: {self.elevation}°", True, Colors.DIM_GREEN)
        self.surface.blit(rot_text, (self.rect.x + 10, self.rect.bottom - 35))
    
    def _draw_ground_grid(self, cx: int, cy: int):
        """Draw ground reference grid"""
        grid_color = (30, 50, 30)
        for i in range(-150, 151, 30):
            # Horizontal lines
            start_x = cx + i - 50
            end_x = cx + i + 50
            y = cy + 100
            pygame.draw.line(self.surface, grid_color, (start_x, y), (end_x, y - 10), 1)
            
            # Vertical lines  
            x = cx + i
            start_y = cy - 100
            end_y = cy + 100
            pygame.draw.line(self.surface, grid_color, (x, start_y), (x + 20, end_y), 1)
    
    def _draw_component_3d(self, cx: int, cy: int, comp: Dict, active_missiles: List[str] = None):
        """Draw component with 3D solid effect"""
        # Apply rotation transformation
        angle = math.radians(self.rotation)
        rx = comp['x'] * math.cos(angle) - comp['y'] * math.sin(angle)
        ry = comp['x'] * math.sin(angle) + comp['y'] * math.cos(angle)
        
        # Apply isometric projection
        screen_x = cx + rx * self.zoom
        screen_y = cy + ry * 0.5 * self.zoom  # Compress Y for iso view
        
        w = comp['width'] * self.zoom
        h = comp['height'] * self.zoom
        
        # 3D box effect
        depth = 15 * self.zoom
        
        # Top face (lighter)
        top_points = [
            (screen_x - w/2, screen_y - h/2 - depth),
            (screen_x + w/2, screen_y - h/2 - depth),
            (screen_x + w/2 + depth/2, screen_y - h/2 - depth/2),
            (screen_x - w/2 + depth/2, screen_y - h/2 - depth/2)
        ]
        pygame.draw.polygon(self.surface, comp['detail_color'], top_points)
        pygame.draw.polygon(self.surface, Colors.GREEN, top_points, 1)
        
        # Front face
        front_rect = pygame.Rect(screen_x - w/2, screen_y - h/2, w, h)
        pygame.draw.rect(self.surface, comp['color'], front_rect)
        pygame.draw.rect(self.surface, Colors.GREEN, front_rect, 1)
        
        # Right side (darker)
        right_points = [
            (screen_x + w/2, screen_y - h/2),
            (screen_x + w/2 + depth/2, screen_y - h/2 - depth/2),
            (screen_x + w/2 + depth/2, screen_y + h/2 - depth/2),
            (screen_x + w/2, screen_y + h/2)
        ]
        darker = tuple(max(0, c - 30) for c in comp['color'])
        pygame.draw.polygon(self.surface, darker, right_points)
        pygame.draw.polygon(self.surface, Colors.DIM_GREEN, right_points, 1)
        
        # Component-specific details
        if comp['type'] == 'radar':
            self._draw_radar_antenna(screen_x, screen_y - h - depth, comp)
        elif comp['type'] == 'tel':
            self._draw_missile_tubes(screen_x, screen_y - h - depth, comp, active_missiles)
        elif comp['type'] == 'command':
            self._draw_command_antennas(screen_x, screen_y - h - depth)
        
        # Label
        font = pygame.font.SysFont('consolas', 8)
        lines = comp['name'].split('\n')
        for i, line in enumerate(lines):
            text = font.render(line, True, Colors.GREEN)
            self.surface.blit(text, (screen_x - text.get_width()//2, screen_y + h/2 + 5 + i*10))
    
    def _draw_radar_antenna(self, x: float, y: float, comp: Dict):
        """Draw radar antenna structure"""
        if comp.get('antenna_type') == 'phased_array':
            # Large phased array panel
            panel_w = 35
            panel_h = 25
            pygame.draw.rect(self.surface, (40, 60, 40), 
                           (x - panel_w/2, y - panel_h - 10, panel_w, panel_h))
            pygame.draw.rect(self.surface, Colors.GREEN,
                           (x - panel_w/2, y - panel_h - 10, panel_w, panel_h), 1)
            
            # Array elements
            for i in range(5):
                for j in range(4):
                    ex = x - panel_w/2 + 5 + i*7
                    ey = y - panel_h - 5 + j*6
                    pygame.draw.rect(self.surface, Colors.BRIGHT_GREEN, (ex, ey, 4, 3))
        else:
            # Dish antenna
            pygame.draw.ellipse(self.surface, (50, 80, 50),
                              (x - 15, y - 25, 30, 20))
            pygame.draw.ellipse(self.surface, Colors.GREEN,
                              (x - 15, y - 25, 30, 20), 1)
    
    def _draw_missile_tubes(self, x: float, y: float, comp: Dict, active_missiles: List[str] = None):
        """Draw TEL missile tubes"""
        num_missiles = comp.get('missiles', 4)
        missile_type = comp.get('missile_type', '40N6E')
        is_active = active_missiles and missile_type in active_missiles
        
        if num_missiles <= 4:
            # Large missiles - 2x2 configuration
            for i in range(2):
                for j in range(2):
                    tx = x - 10 + i*20
                    ty = y - 30 + j*12
                    color = Colors.THREAT_RED if is_active else (60, 80, 60)
                    pygame.draw.rect(self.surface, color, (tx, ty, 8, 10))
                    pygame.draw.rect(self.surface, Colors.DIM_GREEN, (tx, ty, 8, 10), 1)
        else:
            # Smaller missiles - packed configuration
            cols = 4
            rows = num_missiles // cols
            for i in range(cols):
                for j in range(rows):
                    tx = x - 12 + i*8
                    ty = y - 25 + j*8
                    color = Colors.THREAT_RED if is_active else (60, 80, 60)
                    pygame.draw.rect(self.surface, color, (tx, ty, 5, 6))
                    pygame.draw.rect(self.surface, Colors.DIM_GREEN, (tx, ty, 5, 6), 1)
    
    def _draw_command_antennas(self, x: float, y: float):
        """Draw command post communication antennas"""
        # Satellite dish
        pygame.draw.ellipse(self.surface, (60, 60, 80), (x - 10, y - 20, 20, 12))
        pygame.draw.ellipse(self.surface, Colors.CYAN, (x - 10, y - 20, 20, 12), 1)
        
        # Whip antennas
        pygame.draw.line(self.surface, Colors.GREEN, (x - 20, y - 5), (x - 20, y - 30), 1)
        pygame.draw.line(self.surface, Colors.GREEN, (x + 20, y - 5), (x + 20, y - 25), 1)
    
    def _draw_data_links(self, cx: int, cy: int):
        """Draw data link connections between units"""
        link_color = (0, 100, 100)
        
        # Command to radars
        pygame.draw.line(self.surface, link_color, 
                        (cx - 80, cy), (cx, cy - 80), 1)
        pygame.draw.line(self.surface, link_color,
                        (cx - 80, cy), (cx + 60, cy - 40), 1)
        
        # Command to TELs
        pygame.draw.line(self.surface, link_color,
                        (cx - 80, cy), (cx - 40, cy + 60), 1)
        pygame.draw.line(self.surface, link_color,
                        (cx - 80, cy), (cx + 20, cy + 60), 1)
    
    def rotate(self, delta: float):
        """Rotate the view"""
        self.rotation = (self.rotation + delta) % 360


# =============================================================================
# S-400 PPI DISPLAY (600km Range)
# =============================================================================

class S400PPIDisplay:
    """
    S-400 Class PPI Display with 600km range
    """
    
    def __init__(self, surface: pygame.Surface, rect: pygame.Rect):
        self.surface = surface
        self.rect = rect
        self.center = (rect.centerx, rect.centery)
        self.radius = min(rect.width, rect.height) // 2 - 30
        
        # S-400 specs
        self.max_range_km = S400Specs.SURVEILLANCE_RADAR_RANGE  # 600km
        self.interception_range_km = S400Specs.TRACKING_RADAR_RANGE  # 400km
        
        self.sweep_angle = 0
        self.sweep_speed = 360 / 20  # 3 RPM = 20 seconds per rotation
        
        # Range rings at key distances
        self.range_rings = [50, 100, 200, 300, 400, 500, 600]
        
    def update(self, dt: float):
        self.sweep_angle = (self.sweep_angle + self.sweep_speed * dt) % 360
    
    def draw(self, targets: List[Target], interceptors: List[Interceptor]):
        cx, cy = self.center
        
        # Background
        pygame.draw.circle(self.surface, (0, 20, 0), self.center, self.radius)
        
        # Range rings
        for ring_km in self.range_rings:
            ring_radius = int(self.radius * ring_km / self.max_range_km)
            if ring_radius > 0:
                # Different colors for different engagement zones
                if ring_km <= 40:
                    color = Colors.RED  # 9M100 range
                elif ring_km <= 120:
                    color = Colors.YELLOW  # 9M96E2 range
                elif ring_km <= 250:
                    color = Colors.ORANGE  # 48N6DM range
                elif ring_km <= 400:
                    color = Colors.CYAN  # 40N6E range
                else:
                    color = Colors.DIM_GREEN  # Detection only
                
                pygame.draw.circle(self.surface, color, self.center, ring_radius, 1)
                
                # Label
                font = pygame.font.SysFont('consolas', 10)
                text = font.render(f"{ring_km}km", True, color)
                self.surface.blit(text, (cx + 5, cy - ring_radius - 12))
        
        # Interception zone highlight
        intercept_radius = int(self.radius * self.interception_range_km / self.max_range_km)
        pygame.draw.circle(self.surface, Colors.CYAN, self.center, intercept_radius, 2)
        
        # Sweep line
        sweep_rad = math.radians(self.sweep_angle)
        sweep_end_x = cx + self.radius * math.sin(sweep_rad)
        sweep_end_y = cy - self.radius * math.cos(sweep_rad)
        pygame.draw.line(self.surface, Colors.BRIGHT_GREEN, self.center, (sweep_end_x, sweep_end_y), 2)
        
        # Sweep glow
        for i in range(10):
            glow_angle = sweep_rad - math.radians(i * 2)
            alpha = 255 - i * 25
            glow_x = cx + self.radius * math.sin(glow_angle)
            glow_y = cy - self.radius * math.cos(glow_angle)
            glow_color = (0, max(0, 150 - i*15), 0)
            pygame.draw.line(self.surface, glow_color, self.center, (glow_x, glow_y), 1)
        
        # Draw targets
        for target in targets:
            self._draw_target(target)
        
        # Draw interceptors
        for interceptor in interceptors:
            if interceptor.launched and interceptor.is_active:
                self._draw_interceptor(interceptor)
        
        # Center marker (battery position)
        pygame.draw.circle(self.surface, Colors.WHITE, self.center, 5)
        pygame.draw.circle(self.surface, Colors.GREEN, self.center, 3)
        
        # Border
        pygame.draw.circle(self.surface, Colors.GREEN, self.center, self.radius, 2)
        
        # Title
        font = pygame.font.SysFont('consolas', 12, bold=True)
        title = font.render("S-400 SURVEILLANCE RADAR - 600km RANGE", True, Colors.GREEN)
        self.surface.blit(title, (cx - title.get_width()//2, self.rect.y + 5))
    
    def _draw_target(self, target: Target):
        cx, cy = self.center
        
        # Convert km to screen coordinates
        scale = self.radius / self.max_range_km
        tx = cx + target.x * scale
        ty = cy - target.y * scale
        
        # Check if in range
        dist = target.distance_from_center()
        if dist > self.max_range_km:
            return
        
        # Target symbol based on type and role
        if target.threat_role == ThreatRole.COMMAND:
            color = Colors.MAGENTA
            size = 8
        elif target.threat_role == ThreatRole.JAMMER:
            color = Colors.YELLOW
            size = 6
        elif target.threat_role == ThreatRole.DECOY:
            color = Colors.CYAN
            size = 5
        else:
            color = Colors.RED if target.threat_score > 0.7 else Colors.ORANGE
            size = 6
        
        if target.is_engaged:
            # Engaged target - special marker
            pygame.draw.circle(self.surface, Colors.WHITE, (int(tx), int(ty)), size + 4, 2)
            pygame.draw.circle(self.surface, color, (int(tx), int(ty)), size)
        else:
            # Regular target blip
            pygame.draw.circle(self.surface, color, (int(tx), int(ty)), size)
            
            # History trail
            for i in range(3):
                trail_x = tx - target.velocity_x * scale * 0.1 * (i+1)
                trail_y = ty + target.velocity_y * scale * 0.1 * (i+1)
                trail_alpha = 150 - i*50
                trail_color = tuple(int(c * trail_alpha/255) for c in color)
                pygame.draw.circle(self.surface, trail_color, (int(trail_x), int(trail_y)), size - i - 1)
        
        # Target label
        font = pygame.font.SysFont('consolas', 8)
        label = font.render(f"{target.id} {dist:.0f}km", True, Colors.WHITE)
        self.surface.blit(label, (int(tx) + 8, int(ty) - 5))
    
    def _draw_interceptor(self, interceptor: Interceptor):
        cx, cy = self.center
        scale = self.radius / self.max_range_km
        
        ix = cx + interceptor.x * scale
        iy = cy - interceptor.y * scale
        
        # Missile marker
        missile_color = S400Specs.MISSILES[interceptor.missile_type]['color']
        pygame.draw.polygon(self.surface, missile_color, [
            (int(ix), int(iy) - 5),
            (int(ix) - 3, int(iy) + 3),
            (int(ix) + 3, int(iy) + 3)
        ])
        
        # Trail
        pygame.draw.line(self.surface, Colors.MISSILE_TRAIL, 
                        (cx, cy), (int(ix), int(iy)), 1)


# =============================================================================
# DEFENSENET STATUS PANEL
# =============================================================================

class DefenseNetPanel:
    """DefenseNet AI Status Display"""
    
    def __init__(self, surface: pygame.Surface, rect: pygame.Rect):
        self.surface = surface
        self.rect = rect
        self.defensenet = DefenseNetInterceptor()
        
    def draw(self, targets: List[Target], intercept_sequence: List[Dict]):
        # Background
        pygame.draw.rect(self.surface, Colors.BLACK, self.rect)
        pygame.draw.rect(self.surface, Colors.CYAN, self.rect, 2)
        
        # Title
        font = pygame.font.SysFont('consolas', 12, bold=True)
        title = font.render("DEFENSENET AI STATUS", True, Colors.CYAN)
        self.surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        # Separator
        pygame.draw.line(self.surface, Colors.CYAN,
                        (self.rect.x, self.rect.y + 25),
                        (self.rect.right, self.rect.y + 25), 1)
        
        y_offset = 30
        small_font = pygame.font.SysFont('consolas', 10)
        
        # Network status
        status_text = small_font.render("GNN Model: ACTIVE", True, Colors.GREEN)
        self.surface.blit(status_text, (self.rect.x + 10, self.rect.y + y_offset))
        y_offset += 15
        
        # Threat classifications
        role_counts = {role: 0 for role in ThreatRole}
        for t in targets:
            role_counts[t.threat_role] += 1
        
        classif_text = small_font.render("THREAT CLASSIFICATION:", True, Colors.CYAN)
        self.surface.blit(classif_text, (self.rect.x + 10, self.rect.y + y_offset))
        y_offset += 12
        
        role_colors = {
            ThreatRole.COMMAND: Colors.MAGENTA,
            ThreatRole.JAMMER: Colors.YELLOW,
            ThreatRole.DECOY: Colors.CYAN,
            ThreatRole.PAYLOAD: Colors.RED,
            ThreatRole.UNKNOWN: Colors.GRAY
        }
        
        for role, count in role_counts.items():
            if count > 0:
                role_text = small_font.render(f"  {role.value}: {count}", True, role_colors[role])
                self.surface.blit(role_text, (self.rect.x + 10, self.rect.y + y_offset))
                y_offset += 12
        
        y_offset += 5
        
        # Intercept sequence
        seq_title = small_font.render("INTERCEPT SEQUENCE:", True, Colors.CYAN)
        self.surface.blit(seq_title, (self.rect.x + 10, self.rect.y + y_offset))
        y_offset += 12
        
        for i, seq in enumerate(intercept_sequence[:5]):  # Show first 5
            action_color = Colors.YELLOW if 'EW' in seq.get('action', '') else Colors.RED
            seq_text = small_font.render(
                f"  {seq.get('timing', 'T+0s')}: {seq.get('action', '')[:15]}", 
                True, action_color
            )
            self.surface.blit(seq_text, (self.rect.x + 10, self.rect.y + y_offset))
            y_offset += 11


# =============================================================================
# TRACK TABLE
# =============================================================================

class S400TrackTable:
    """S-400 Track Table Display"""
    
    def __init__(self, surface: pygame.Surface, rect: pygame.Rect):
        self.surface = surface
        self.rect = rect
        self.scroll_offset = 0
        
    def draw(self, targets: List[Target], interceptors: List[Interceptor]):
        # Background
        pygame.draw.rect(self.surface, Colors.BLACK, self.rect)
        pygame.draw.rect(self.surface, Colors.GREEN, self.rect, 2)
        
        # Title
        font = pygame.font.SysFont('consolas', 11, bold=True)
        title = font.render("TRACK TABLE - S-400 FIRE CONTROL", True, Colors.GREEN)
        self.surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        # Header
        header_font = pygame.font.SysFont('consolas', 9)
        headers = ["ID", "RANGE", "ALT", "SPD", "ROLE", "THREAT", "WEAPON", "STATUS"]
        x_positions = [10, 50, 100, 145, 190, 250, 310, 380]
        
        pygame.draw.line(self.surface, Colors.DIM_GREEN,
                        (self.rect.x, self.rect.y + 25),
                        (self.rect.right, self.rect.y + 25), 1)
        
        for i, header in enumerate(headers):
            text = header_font.render(header, True, Colors.CYAN)
            self.surface.blit(text, (self.rect.x + x_positions[i], self.rect.y + 28))
        
        pygame.draw.line(self.surface, Colors.DIM_GREEN,
                        (self.rect.x, self.rect.y + 42),
                        (self.rect.right, self.rect.y + 42), 1)
        
        # Tracks
        y = 45
        small_font = pygame.font.SysFont('consolas', 9)
        
        # Sort by threat score
        sorted_targets = sorted(targets, key=lambda t: t.threat_score, reverse=True)
        
        for target in sorted_targets[:10]:  # Show top 10
            dist = target.distance_from_center()
            
            # Row color based on status
            if target.is_engaged:
                row_color = Colors.ENGAGED_ORANGE
            elif target.threat_score > 0.8:
                row_color = Colors.THREAT_RED
            else:
                row_color = Colors.GREEN
            
            # Weapon assigned
            weapon = target.missile_assigned if target.missile_assigned else "-"
            
            # Status
            if target.is_engaged:
                status = "ENGAGED"
            elif target.is_tracked:
                status = "TRACKED"
            else:
                status = "DETECT"
            
            row_data = [
                target.id,
                f"{dist:.0f}km",
                f"{target.altitude:.1f}km",
                f"{target.speed:.0f}m/s",
                target.threat_role.value[:6],
                f"{target.threat_score:.2f}",
                weapon[:6],
                status
            ]
            
            for i, data in enumerate(row_data):
                text = small_font.render(data, True, row_color)
                self.surface.blit(text, (self.rect.x + x_positions[i], self.rect.y + y))
            
            y += 15
            
            if y > self.rect.height - 20:
                break


# =============================================================================
# SYSTEM STATUS PANEL
# =============================================================================

class SystemStatusPanel:
    """S-400 System Status Display"""
    
    def __init__(self, surface: pygame.Surface, rect: pygame.Rect):
        self.surface = surface
        self.rect = rect
        
    def draw(self, targets: List[Target], interceptors: List[Interceptor], elapsed: float):
        # Background
        pygame.draw.rect(self.surface, Colors.BLACK, self.rect)
        pygame.draw.rect(self.surface, Colors.GREEN, self.rect, 2)
        
        font = pygame.font.SysFont('consolas', 10, bold=True)
        small_font = pygame.font.SysFont('consolas', 9)
        
        # Title
        title = font.render("SYSTEM STATUS", True, Colors.GREEN)
        self.surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        y = 25
        
        # Detection stats
        tracked = sum(1 for t in targets if t.is_tracked)
        engaged = sum(1 for t in targets if t.is_engaged)
        
        stats = [
            (f"TARGETS DETECTED: {len(targets)}/{S400Specs.MAX_TRACKED_TARGETS}", Colors.GREEN),
            (f"TARGETS TRACKED: {tracked}", Colors.CYAN),
            (f"TARGETS ENGAGED: {engaged}/{S400Specs.MAX_ENGAGED_TARGETS}", Colors.ORANGE if engaged > 0 else Colors.GREEN),
            ("", None),
            (f"91N6E RADAR: ACTIVE", Colors.GREEN),
            (f"92N6E RADAR: ACTIVE", Colors.GREEN),
            (f"55K6E COMMAND: ONLINE", Colors.GREEN),
            ("", None),
            (f"MISSILES LAUNCHED: {sum(1 for i in interceptors if i.launched)}", Colors.RED),
            (f"TIME ELAPSED: {elapsed:.1f}s", Colors.WHITE),
        ]
        
        for text, color in stats:
            if color:
                rendered = small_font.render(text, True, color)
                self.surface.blit(rendered, (self.rect.x + 10, self.rect.y + y))
            y += 14


# =============================================================================
# MAIN S-400 QEMWS DEMO
# =============================================================================

class S400QEMWSDemo:
    """
    Main S-400 Class QEMWS Demonstration
    Integrated with DefenseNet AI Interception
    """
    
    def __init__(self, width: int = 1600, height: int = 900):
        pygame.init()
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("QEMWS S-400 TRIUMF CLASS - DefenseNet AI Integration")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.elapsed_time = 0
        
        # DefenseNet AI - initialize first (needed by _init_targets)
        self.defensenet = DefenseNetInterceptor()
        self.intercept_sequence = []
        
        # Initialize components
        self._init_displays()
        self._init_targets()
        self._init_interceptors()
        
    def _init_displays(self):
        """Initialize display panels"""
        # Main PPI (left side)
        ppi_rect = pygame.Rect(20, 60, 600, 600)
        self.ppi_display = S400PPIDisplay(self.screen, ppi_rect)
        
        # CAD View (center-right)
        cad_rect = pygame.Rect(640, 60, 450, 350)
        self.cad_view = S400SolidStructure(self.screen, cad_rect)
        
        # DefenseNet Panel (right top)
        defensenet_rect = pygame.Rect(1100, 60, 180, 200)
        self.defensenet_panel = DefenseNetPanel(self.screen, defensenet_rect)
        
        # Track Table (bottom right)
        track_rect = pygame.Rect(640, 420, 640, 240)
        self.track_table = S400TrackTable(self.screen, track_rect)
        
        # System Status (far right)
        status_rect = pygame.Rect(1100, 270, 180, 140)
        self.status_panel = SystemStatusPanel(self.screen, status_rect)
        
    def _init_targets(self):
        """Initialize simulated targets"""
        self.targets = []
        
        # Threat scenario: Coordinated attack
        target_configs = [
            # Command aircraft - high value
            ('CMD-01', 350, 250, 12, 400, ThreatType.AIRCRAFT, 8.0),
            
            # Jammer UAVs
            ('JAM-01', 280, 180, 8, 150, ThreatType.UAV_SWARM, 0.05),
            ('JAM-02', 260, 220, 8, 140, ThreatType.UAV_SWARM, 0.05),
            
            # Cruise missiles - main payload
            ('CRS-01', 400, 100, 0.1, 800, ThreatType.CRUISE_MISSILE, 0.5),
            ('CRS-02', 380, -50, 0.1, 820, ThreatType.CRUISE_MISSILE, 0.5),
            ('CRS-03', 420, 50, 0.1, 780, ThreatType.CRUISE_MISSILE, 0.5),
            
            # Decoys
            ('DCY-01', 320, 150, 5, 300, ThreatType.UAV_SWARM, 0.3),
            ('DCY-02', 340, 180, 5, 310, ThreatType.UAV_SWARM, 0.3),
            
            # Ballistic threat
            ('BM-01', 500, 0, 80, 3000, ThreatType.BALLISTIC_MISSILE, 1.0),
            
            # Additional aircraft
            ('AC-01', 450, -150, 10, 250, ThreatType.AIRCRAFT, 5.0),
            ('AC-02', 470, 200, 9, 280, ThreatType.AIRCRAFT, 4.5),
        ]
        
        for config in target_configs:
            tid, x, y, alt, speed, ttype, rcs = config
            
            # Calculate inbound heading
            heading = math.degrees(math.atan2(-x, -y))
            vx = -speed/3600 * math.sin(math.radians(heading)) * 10  # Scale for visibility
            vy = -speed/3600 * math.cos(math.radians(heading)) * 10
            
            target = Target(
                id=tid, x=x, y=y, altitude=alt, speed=speed,
                heading=heading, rcs=rcs, threat_type=ttype,
                velocity_x=vx, velocity_y=vy
            )
            
            # DefenseNet classification
            target.threat_role, _ = self.defensenet.classify_threat(target)
            target.is_tracked = True
            
            self.targets.append(target)
        
        # Compute threat scores
        for target in self.targets:
            target.threat_score = self.defensenet.compute_threat_score(target, self.targets)
    
    def _init_interceptors(self):
        """Initialize missile inventory"""
        self.interceptors = []
        missile_inventory = {
            '40N6E': 8,
            '48N6DM': 8,
            '9M96E2': 16,
            '9M100': 32
        }
        
        for mtype, count in missile_inventory.items():
            for i in range(count):
                self.interceptors.append(Interceptor(
                    id=f"{mtype}-{i+1:02d}",
                    missile_type=mtype
                ))
    
    def run(self):
        """Main demo loop"""
        print("\n" + "="*60)
        print("  QEMWS S-400 TRIUMF CLASS DEMONSTRATION")
        print("  DefenseNet AI Interception System")
        print("="*60)
        print("\n  System Specifications:")
        print(f"    - Surveillance Range: {S400Specs.SURVEILLANCE_RADAR_RANGE} km")
        print(f"    - Interception Range: {S400Specs.TRACKING_RADAR_RANGE} km")
        print(f"    - Max Tracked Targets: {S400Specs.MAX_TRACKED_TARGETS}")
        print(f"    - Max Engaged Targets: {S400Specs.MAX_ENGAGED_TARGETS}")
        print("\n  Controls:")
        print("    - SPACE: Launch intercepts")
        print("    - R: Rotate CAD view")
        print("    - ESC: Exit")
        print("="*60 + "\n")
        
        engagement_started = False
        
        while self.running:
            dt = self.clock.tick(60) / 1000.0
            self.elapsed_time += dt
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_SPACE:
                        if not engagement_started:
                            self._start_engagement()
                            engagement_started = True
                    elif event.key == pygame.K_r:
                        self.cad_view.rotate(45)
            
            # Update
            self._update(dt)
            
            # Render
            self._render()
            
            pygame.display.flip()
        
        pygame.quit()
    
    def _start_engagement(self):
        """Start DefenseNet-guided engagement sequence"""
        # Generate intercept sequence
        self.intercept_sequence = self.defensenet.plan_intercept_sequence(self.targets)
        
        # Assign missiles to targets
        available_missiles = {mtype: [] for mtype in S400Specs.MISSILES}
        for m in self.interceptors:
            if not m.launched:
                available_missiles[m.missile_type].append(m)
        
        for seq in self.intercept_sequence:
            if seq.get('action') == 'KINETIC_INTERCEPT' and 'missile' in seq:
                target_id = seq['target']
                missile_type = seq['missile']
                
                # Find target and available missile
                target = next((t for t in self.targets if t.id == target_id), None)
                if target and available_missiles[missile_type]:
                    missile = available_missiles[missile_type].pop(0)
                    missile.target_id = target_id
                    missile.launched = True
                    missile.launch_time = self.elapsed_time
                    target.is_engaged = True
                    target.missile_assigned = missile_type
    
    def _update(self, dt: float):
        """Update simulation state"""
        # Update PPI sweep
        self.ppi_display.update(dt)
        
        # Update CAD rotation (slow auto-rotate)
        self.cad_view.rotate(dt * 5)
        
        # Update targets
        for target in self.targets:
            target.update(dt)
        
        # Update interceptors
        for interceptor in self.interceptors:
            if interceptor.launched and interceptor.is_active:
                target = next((t for t in self.targets if t.id == interceptor.target_id), None)
                if interceptor.update(dt, target):
                    # Intercept successful
                    if target:
                        self.targets.remove(target)
                        print(f"  [INTERCEPT] {target.id} neutralized by {interceptor.id}")
    
    def _render(self):
        """Render all displays"""
        # Background
        self.screen.fill(Colors.BLACK)
        
        # Title bar
        self._draw_title_bar()
        
        # Active missiles for CAD highlight
        active_missiles = list(set(i.missile_type for i in self.interceptors if i.launched and i.is_active))
        
        # Draw all panels
        self.ppi_display.draw(self.targets, self.interceptors)
        self.cad_view.draw(active_missiles)
        self.defensenet_panel.draw(self.targets, self.intercept_sequence)
        self.track_table.draw(self.targets, self.interceptors)
        self.status_panel.draw(self.targets, self.interceptors, self.elapsed_time)
        
        # Footer
        self._draw_footer()
    
    def _draw_title_bar(self):
        """Draw main title bar"""
        # Background
        pygame.draw.rect(self.screen, (20, 30, 20), (0, 0, self.width, 50))
        pygame.draw.line(self.screen, Colors.GREEN, (0, 50), (self.width, 50), 2)
        
        # Title
        title_font = pygame.font.SysFont('consolas', 24, bold=True)
        title = title_font.render("QEMWS S-400 TRIUMF CLASS AIR DEFENSE SYSTEM", True, Colors.GREEN)
        self.screen.blit(title, (20, 10))
        
        # Subtitle
        sub_font = pygame.font.SysFont('consolas', 14)
        sub = sub_font.render("Quantum Electromagnetic Metamaterial Warfare System + DefenseNet AI Integration", True, Colors.CYAN)
        self.screen.blit(sub, (20, 35))
        
        # Time
        time_text = sub_font.render(f"T+{self.elapsed_time:.1f}s", True, Colors.WHITE)
        self.screen.blit(time_text, (self.width - 100, 15))
    
    def _draw_footer(self):
        """Draw footer with controls"""
        y = self.height - 30
        pygame.draw.line(self.screen, Colors.DIM_GREEN, (0, y), (self.width, y), 1)
        
        footer_font = pygame.font.SysFont('consolas', 10)
        
        # Missile legend
        x = 20
        for mtype, specs in S400Specs.MISSILES.items():
            legend_text = footer_font.render(f"■ {mtype}: {specs['range']}km", True, specs['color'])
            self.screen.blit(legend_text, (x, y + 8))
            x += 130
        
        # Controls
        controls = footer_font.render("SPACE: Engage | R: Rotate CAD | ESC: Exit", True, Colors.GRAY)
        self.screen.blit(controls, (self.width - 300, y + 8))


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    demo = S400QEMWSDemo()
    demo.run()
