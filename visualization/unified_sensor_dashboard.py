"""
QEMWS Unified Sensor Dashboard
Interactive visualization combining all QEMWS capabilities

Features:
- Real-time shape reconstruction display
- Threat analysis panel (from Shape-Threat Pipeline)
- Multi-sensor fusion view
- Intercept command queue
- System status monitoring
"""

import pygame
import numpy as np
import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# Initialize pygame
pygame.init()

# Colors
DARK_BG = (10, 16, 32)
PANEL_BG = (15, 25, 45)
CYAN = (0, 220, 255)
CYAN_DIM = (0, 100, 140)
PURPLE = (170, 100, 255)
GREEN = (0, 255, 136)
RED = (255, 68, 102)
ORANGE = (255, 170, 0)
WHITE = (255, 255, 255)
GRAY = (100, 120, 140)
DARK_GRAY = (40, 50, 65)


class ThreatPriority(Enum):
    CRITICAL = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4


@dataclass
class SimulatedTarget:
    """Simulated target for demonstration"""
    track_id: int
    name: str
    aircraft_type: str
    role: str
    priority: ThreatPriority
    position: np.ndarray  # [x, y, z] km
    velocity: np.ndarray  # km/h
    shape_points: np.ndarray  # 3D shape point cloud
    color: Tuple[int, int, int]
    dimensions: Dict[str, float]


class UnifiedSensorDashboard:
    """
    Main dashboard combining all QEMWS sensor displays
    """
    
    def __init__(self, width: int = 1600, height: int = 900):
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("QEMWS Unified Sensor Dashboard - Shape Detection System")
        
        self.clock = pygame.time.Clock()
        self.running = True
        self.time = 0
        
        # Font setup
        self.font_title = pygame.font.SysFont('Arial', 24, bold=True)
        self.font_header = pygame.font.SysFont('Arial', 16, bold=True)
        self.font_normal = pygame.font.SysFont('Arial', 12)
        self.font_small = pygame.font.SysFont('Arial', 10)
        
        # Simulated targets
        self.targets = self._create_demo_targets()
        self.selected_target = 0
        
        # Intercept queue
        self.intercept_queue = []
        
        # System status
        self.system_status = {
            'quantum_core': 'ACTIVE',
            'metamaterial_lens': 'ACTIVE',
            'shape_processor': 'PROCESSING',
            'defensenet_ai': 'ANALYZING',
            'power_kw': 45.2,
            'temp_c': 32.5
        }
        
        # View rotation for 3D shape
        self.rotation_angle = 0
    
    def _create_demo_targets(self) -> List[SimulatedTarget]:
        """Create demonstration targets"""
        targets = []
        
        # F-22 Stealth Fighter
        f22_shape = self._generate_fighter_shape()
        targets.append(SimulatedTarget(
            track_id=1,
            name="Track 001 - HOSTILE",
            aircraft_type="5th Gen Fighter (F-22 class)",
            role="PAYLOAD",
            priority=ThreatPriority.HIGH,
            position=np.array([180.0, 45.0, 12.5]),
            velocity=np.array([-850, -120, 0]),
            shape_points=f22_shape,
            color=RED,
            dimensions={'length': 19.0, 'wingspan': 13.6, 'height': 5.1}
        ))
        
        # Bomber
        bomber_shape = self._generate_bomber_shape()
        targets.append(SimulatedTarget(
            track_id=2,
            name="Track 002 - HOSTILE",
            aircraft_type="Strategic Bomber (B-2 class)",
            role="COMMAND",
            priority=ThreatPriority.CRITICAL,
            position=np.array([320.0, -80.0, 15.0]),
            velocity=np.array([-620, 50, 0]),
            shape_points=bomber_shape,
            color=ORANGE,
            dimensions={'length': 21.0, 'wingspan': 52.4, 'height': 5.2}
        ))
        
        # Cruise Missile
        missile_shape = self._generate_missile_shape()
        targets.append(SimulatedTarget(
            track_id=3,
            name="Track 003 - HOSTILE",
            aircraft_type="Cruise Missile",
            role="PAYLOAD",
            priority=ThreatPriority.HIGH,
            position=np.array([95.0, 20.0, 0.5]),
            velocity=np.array([-890, -30, -0.1]),
            shape_points=missile_shape,
            color=RED,
            dimensions={'length': 6.3, 'wingspan': 2.7, 'height': 0.8}
        ))
        
        # UAV
        uav_shape = self._generate_uav_shape()
        targets.append(SimulatedTarget(
            track_id=4,
            name="Track 004 - UNKNOWN",
            aircraft_type="Combat UAV (MQ-9 class)",
            role="SCOUT",
            priority=ThreatPriority.MEDIUM,
            position=np.array([140.0, 100.0, 8.0]),
            velocity=np.array([-320, -80, 0]),
            shape_points=uav_shape,
            color=PURPLE,
            dimensions={'length': 11.0, 'wingspan': 20.1, 'height': 3.8}
        ))
        
        return targets
    
    def _generate_fighter_shape(self) -> np.ndarray:
        """Generate F-22-like point cloud"""
        points = []
        # Fuselage
        for i in range(200):
            x = np.random.uniform(-9.5, 9.5)
            z = np.random.uniform(-1.5, 1.5)
            # Taper toward nose and tail
            width = 1.5 * (1 - abs(x) / 12)
            y = np.random.uniform(-width, width)
            points.append([x, y, z])
        
        # Wings (swept)
        for i in range(300):
            y = np.random.uniform(-6.8, 6.8)
            x = -abs(y) * 0.6 + np.random.uniform(-2, 2)
            z = np.random.uniform(-0.3, 0.3)
            points.append([x, y, z])
        
        # Vertical stabilizers (angled)
        for i in range(100):
            x = np.random.uniform(-7, -5)
            z = np.random.uniform(0, 2.5)
            y = np.random.uniform(-2, 2) * (1 - z / 3)
            points.append([x, y, z])
        
        return np.array(points)
    
    def _generate_bomber_shape(self) -> np.ndarray:
        """Generate B-2-like flying wing point cloud"""
        points = []
        # Flying wing shape
        for i in range(500):
            y = np.random.uniform(-26, 26)
            # Swept wing edge
            max_x = 10.5 - abs(y) * 0.3
            x = np.random.uniform(-max_x, max_x * 0.5)
            z = np.random.uniform(-0.8, 0.8)
            points.append([x, y, z])
        
        return np.array(points)
    
    def _generate_missile_shape(self) -> np.ndarray:
        """Generate cruise missile point cloud"""
        points = []
        # Cylindrical body
        for i in range(150):
            x = np.random.uniform(-3.15, 3.15)
            r = 0.4 * (1 - (x / 4) ** 2) ** 0.5 if abs(x) < 3 else 0.1
            theta = np.random.uniform(0, 2 * np.pi)
            y = r * np.cos(theta)
            z = r * np.sin(theta)
            points.append([x, y, z])
        
        # Small wings
        for i in range(50):
            y = np.random.uniform(-1.35, 1.35)
            x = np.random.uniform(-1, 1)
            z = np.random.uniform(-0.05, 0.05)
            points.append([x, y, z])
        
        return np.array(points)
    
    def _generate_uav_shape(self) -> np.ndarray:
        """Generate MQ-9-like point cloud"""
        points = []
        # Fuselage
        for i in range(100):
            x = np.random.uniform(-5.5, 5.5)
            r = 0.5 * (1 - (x / 7) ** 2) ** 0.5 if abs(x) < 5 else 0.2
            y = np.random.uniform(-r, r)
            z = np.random.uniform(-r * 0.8, r * 0.8)
            points.append([x, y, z])
        
        # Long wings
        for i in range(200):
            y = np.random.uniform(-10, 10)
            x = np.random.uniform(-2, 2)
            z = np.random.uniform(-0.1, 0.1)
            points.append([x, y, z])
        
        # V-tail
        for i in range(50):
            x = np.random.uniform(-5, -4)
            z = np.random.uniform(0, 1.5)
            y = z * np.random.uniform(-1, 1) * 0.8
            points.append([x, y, z])
        
        return np.array(points)
    
    def draw_panel(self, x: int, y: int, w: int, h: int, title: str):
        """Draw a panel with border and title"""
        # Background
        pygame.draw.rect(self.screen, PANEL_BG, (x, y, w, h))
        # Border
        pygame.draw.rect(self.screen, CYAN_DIM, (x, y, w, h), 2)
        # Title bar
        pygame.draw.rect(self.screen, CYAN_DIM, (x, y, w, 25))
        title_text = self.font_header.render(title, True, WHITE)
        self.screen.blit(title_text, (x + 10, y + 4))
    
    def draw_radar_display(self):
        """Draw PPI radar display with all targets"""
        panel_x, panel_y = 20, 60
        panel_w, panel_h = 500, 480
        self.draw_panel(panel_x, panel_y, panel_w, panel_h, "QEMWS RADAR DISPLAY - 400km Range")
        
        # Radar center
        cx = panel_x + panel_w // 2
        cy = panel_y + 25 + (panel_h - 25) // 2
        radius = min(panel_w, panel_h - 25) // 2 - 30
        
        # Range rings
        for r in [0.25, 0.5, 0.75, 1.0]:
            pygame.draw.circle(self.screen, DARK_GRAY, (cx, cy), int(radius * r), 1)
            range_km = int(400 * r)
            label = self.font_small.render(f"{range_km}km", True, GRAY)
            self.screen.blit(label, (cx + int(radius * r) + 5, cy - 5))
        
        # Cross hairs
        pygame.draw.line(self.screen, DARK_GRAY, (cx - radius, cy), (cx + radius, cy), 1)
        pygame.draw.line(self.screen, DARK_GRAY, (cx, cy - radius), (cx, cy + radius), 1)
        
        # Sweep line
        sweep_angle = self.time * 0.5
        sweep_x = cx + int(radius * math.cos(sweep_angle))
        sweep_y = cy + int(radius * math.sin(sweep_angle))
        pygame.draw.line(self.screen, (0, 100, 0), (cx, cy), (sweep_x, sweep_y), 2)
        
        # Draw targets
        for i, target in enumerate(self.targets):
            # Convert position to radar coordinates
            range_km = np.linalg.norm(target.position[:2])
            angle = math.atan2(target.position[1], target.position[0])
            
            # Scale to radar
            r_scaled = (range_km / 400) * radius
            tx = cx + int(r_scaled * math.cos(angle))
            ty = cy + int(r_scaled * math.sin(angle))
            
            # Draw target
            color = target.color
            if i == self.selected_target:
                # Selected target highlight
                pygame.draw.circle(self.screen, color, (tx, ty), 12, 2)
            pygame.draw.circle(self.screen, color, (tx, ty), 6)
            
            # Velocity vector
            vel_scale = 0.05
            vx = int(target.velocity[0] * vel_scale)
            vy = int(target.velocity[1] * vel_scale)
            pygame.draw.line(self.screen, color, (tx, ty), (tx + vx, ty + vy), 2)
            
            # Track ID
            id_text = self.font_small.render(f"T{target.track_id}", True, color)
            self.screen.blit(id_text, (tx + 10, ty - 5))
        
        # Our position marker
        pygame.draw.circle(self.screen, GREEN, (cx, cy), 8)
        pygame.draw.circle(self.screen, GREEN, (cx, cy), 12, 2)
        home_text = self.font_small.render("QEMWS", True, GREEN)
        self.screen.blit(home_text, (cx - 20, cy + 15))
    
    def draw_shape_display(self):
        """Draw 3D shape reconstruction of selected target"""
        panel_x, panel_y = 540, 60
        panel_w, panel_h = 450, 480
        target = self.targets[self.selected_target]
        self.draw_panel(panel_x, panel_y, panel_w, panel_h, 
                       f"SHAPE RECONSTRUCTION - {target.aircraft_type}")
        
        # 3D rotation
        self.rotation_angle += 0.02
        cos_a = math.cos(self.rotation_angle)
        sin_a = math.sin(self.rotation_angle)
        
        # Center for shape display
        cx = panel_x + panel_w // 2
        cy = panel_y + 25 + (panel_h - 25) // 2
        
        # Scale factor for display
        scale = 12
        
        # Transform and draw points
        transformed_points = []
        for point in target.shape_points:
            # Rotate around Y axis
            x = point[0] * cos_a - point[1] * sin_a
            y = point[0] * sin_a + point[1] * cos_a
            z = point[2]
            
            # Simple perspective
            perspective = 1 + z * 0.05
            screen_x = int(cx + x * scale * perspective)
            screen_y = int(cy - z * scale * perspective - y * scale * 0.3)
            
            # Depth-based alpha
            depth = (z + 3) / 6  # Normalize to 0-1
            color_intensity = int(100 + 155 * max(0, min(1, depth)))
            point_color = (
                min(255, target.color[0] * color_intensity // 255),
                min(255, target.color[1] * color_intensity // 255),
                min(255, target.color[2] * color_intensity // 255)
            )
            
            transformed_points.append((screen_x, screen_y, point_color))
        
        # Draw points (sorted by depth for proper rendering)
        for sx, sy, color in transformed_points:
            if panel_x + 10 < sx < panel_x + panel_w - 10:
                if panel_y + 35 < sy < panel_y + panel_h - 10:
                    pygame.draw.circle(self.screen, color, (sx, sy), 2)
        
        # Dimensions overlay
        dims = target.dimensions
        dim_y = panel_y + panel_h - 60
        self.screen.blit(self.font_normal.render(
            f"Length: {dims['length']:.1f}m | Wingspan: {dims['wingspan']:.1f}m | Height: {dims['height']:.1f}m",
            True, CYAN
        ), (panel_x + 20, dim_y))
        
        # Shape confidence
        conf_text = self.font_normal.render("Shape Confidence: 94.2%", True, GREEN)
        self.screen.blit(conf_text, (panel_x + 20, dim_y + 20))
        
        # QEMWS label
        qemws_text = self.font_small.render("QEMWS: Actual Shape from Photon Interaction", True, CYAN_DIM)
        self.screen.blit(qemws_text, (panel_x + 20, dim_y + 38))
    
    def draw_threat_analysis(self):
        """Draw threat analysis panel"""
        panel_x, panel_y = 1010, 60
        panel_w, panel_h = 280, 250
        target = self.targets[self.selected_target]
        self.draw_panel(panel_x, panel_y, panel_w, panel_h, "DEFENSENET ANALYSIS")
        
        y = panel_y + 35
        line_height = 22
        
        # Track info
        self.screen.blit(self.font_normal.render(target.name, True, target.color), (panel_x + 15, y))
        y += line_height
        
        # Type
        self.screen.blit(self.font_normal.render(f"Type: {target.aircraft_type}", True, WHITE), (panel_x + 15, y))
        y += line_height
        
        # Role
        role_color = RED if target.role in ['PAYLOAD', 'COMMAND'] else ORANGE if target.role == 'JAMMER' else GRAY
        self.screen.blit(self.font_normal.render(f"Role: {target.role}", True, role_color), (panel_x + 15, y))
        y += line_height
        
        # Priority
        prio_color = RED if target.priority == ThreatPriority.CRITICAL else ORANGE if target.priority == ThreatPriority.HIGH else GRAY
        self.screen.blit(self.font_normal.render(f"Priority: {target.priority.name}", True, prio_color), (panel_x + 15, y))
        y += line_height
        
        # Range
        range_km = np.linalg.norm(target.position)
        self.screen.blit(self.font_normal.render(f"Range: {range_km:.1f} km", True, WHITE), (panel_x + 15, y))
        y += line_height
        
        # Altitude
        self.screen.blit(self.font_normal.render(f"Altitude: {target.position[2]:.1f} km", True, WHITE), (panel_x + 15, y))
        y += line_height
        
        # Speed
        speed = np.linalg.norm(target.velocity)
        self.screen.blit(self.font_normal.render(f"Speed: {speed:.0f} km/h", True, WHITE), (panel_x + 15, y))
        y += line_height
        
        # Recommendation
        y += 10
        pygame.draw.line(self.screen, CYAN_DIM, (panel_x + 15, y), (panel_x + panel_w - 15, y), 1)
        y += 10
        
        if target.priority == ThreatPriority.CRITICAL:
            rec = "ENGAGE IMMEDIATELY"
            rec_color = RED
        elif target.priority == ThreatPriority.HIGH:
            rec = "PREPARE INTERCEPT"
            rec_color = ORANGE
        else:
            rec = "MONITOR"
            rec_color = CYAN
        
        self.screen.blit(self.font_header.render(f"ACTION: {rec}", True, rec_color), (panel_x + 15, y))
    
    def draw_intercept_queue(self):
        """Draw intercept command queue"""
        panel_x, panel_y = 1010, 330
        panel_w, panel_h = 280, 210
        self.draw_panel(panel_x, panel_y, panel_w, panel_h, "INTERCEPT QUEUE")
        
        y = panel_y + 35
        
        # Generate intercept queue from targets by priority
        sorted_targets = sorted(self.targets, key=lambda t: t.priority.value)
        
        for i, target in enumerate(sorted_targets[:4]):
            range_km = np.linalg.norm(target.position)
            time_to_intercept = range_km / (np.linalg.norm(target.velocity) / 3600)  # hours to intercept
            
            # Priority color
            if target.priority == ThreatPriority.CRITICAL:
                color = RED
            elif target.priority == ThreatPriority.HIGH:
                color = ORANGE
            else:
                color = GRAY
            
            # Draw entry
            pygame.draw.rect(self.screen, DARK_GRAY, (panel_x + 10, y - 2, panel_w - 20, 38), border_radius=3)
            
            text = f"T{target.track_id} - {target.priority.name}"
            self.screen.blit(self.font_normal.render(text, True, color), (panel_x + 15, y))
            
            time_text = f"ETA: {time_to_intercept * 60:.1f} min | {target.role}"
            self.screen.blit(self.font_small.render(time_text, True, GRAY), (panel_x + 15, y + 18))
            
            y += 45
    
    def draw_system_status(self):
        """Draw system status panel"""
        panel_x, panel_y = 20, 560
        panel_w, panel_h = 500, 160
        self.draw_panel(panel_x, panel_y, panel_w, panel_h, "QEMWS SYSTEM STATUS")
        
        y = panel_y + 35
        col1_x = panel_x + 20
        col2_x = panel_x + 260
        
        # Status indicators
        statuses = [
            ("Quantum Core", self.system_status['quantum_core'], GREEN),
            ("Metamaterial Lens", self.system_status['metamaterial_lens'], GREEN),
            ("Shape Processor", self.system_status['shape_processor'], CYAN),
            ("DefenseNet AI", self.system_status['defensenet_ai'], PURPLE),
        ]
        
        for i, (name, status, color) in enumerate(statuses):
            x = col1_x if i < 2 else col2_x
            row_y = y + (i % 2) * 28
            
            # Status dot
            pygame.draw.circle(self.screen, color, (x + 5, row_y + 6), 5)
            # Text
            text = f"{name}: {status}"
            self.screen.blit(self.font_normal.render(text, True, WHITE), (x + 18, row_y))
        
        y += 70
        # Power and temp
        power_text = f"Power: {self.system_status['power_kw']:.1f} kW"
        temp_text = f"Temp: {self.system_status['temp_c']:.1f}°C"
        self.screen.blit(self.font_normal.render(power_text, True, CYAN), (col1_x, y))
        self.screen.blit(self.font_normal.render(temp_text, True, CYAN), (col2_x, y))
        
        y += 25
        # Mode
        mode_text = "Mode: MOBILE | Stealth: ACTIVE | Range: 400km"
        self.screen.blit(self.font_normal.render(mode_text, True, GREEN), (col1_x, y))
    
    def draw_target_list(self):
        """Draw selectable target list"""
        panel_x, panel_y = 540, 560
        panel_w, panel_h = 450, 160
        self.draw_panel(panel_x, panel_y, panel_w, panel_h, "TRACKED TARGETS (Click to Select)")
        
        y = panel_y + 35
        for i, target in enumerate(self.targets):
            # Highlight selected
            if i == self.selected_target:
                pygame.draw.rect(self.screen, DARK_GRAY, (panel_x + 10, y - 2, panel_w - 20, 28), border_radius=3)
            
            # Priority indicator
            prio_color = RED if target.priority == ThreatPriority.CRITICAL else ORANGE if target.priority == ThreatPriority.HIGH else GRAY
            pygame.draw.circle(self.screen, prio_color, (panel_x + 25, y + 10), 6)
            
            # Target info
            range_km = np.linalg.norm(target.position)
            text = f"T{target.track_id}: {target.aircraft_type[:25]} | {range_km:.0f}km | {target.role}"
            self.screen.blit(self.font_normal.render(text, True, target.color), (panel_x + 40, y))
            
            y += 30
    
    def draw_header(self):
        """Draw header bar"""
        pygame.draw.rect(self.screen, PANEL_BG, (0, 0, self.width, 50))
        pygame.draw.line(self.screen, CYAN, (0, 50), (self.width, 50), 2)
        
        # Title
        title = self.font_title.render("QEMWS UNIFIED SENSOR DASHBOARD", True, CYAN)
        self.screen.blit(title, (20, 12))
        
        # Time
        time_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        time_text = self.font_normal.render(time_str, True, GRAY)
        self.screen.blit(time_text, (self.width - 180, 18))
        
        # Mode indicator
        mode_text = self.font_header.render("OPERATIONAL", True, GREEN)
        self.screen.blit(mode_text, (self.width - 350, 16))
        pygame.draw.circle(self.screen, GREEN, (self.width - 370, 24), 5)
    
    def draw_footer(self):
        """Draw footer with instructions"""
        y = self.height - 35
        pygame.draw.rect(self.screen, PANEL_BG, (0, y, self.width, 35))
        pygame.draw.line(self.screen, CYAN_DIM, (0, y), (self.width, y), 1)
        
        instructions = "LEFT/RIGHT: Select Target | SPACE: Generate Intercept | Q: Quit | QEMWS: See the SHAPE, Not the Blip"
        inst_text = self.font_small.render(instructions, True, GRAY)
        self.screen.blit(inst_text, (20, y + 10))
    
    def handle_click(self, pos: Tuple[int, int]):
        """Handle mouse clicks for target selection"""
        # Check if click is in target list area
        panel_x, panel_y = 540, 560
        panel_w, panel_h = 450, 160
        
        if panel_x <= pos[0] <= panel_x + panel_w:
            if panel_y + 35 <= pos[1] <= panel_y + panel_h:
                # Calculate which target was clicked
                relative_y = pos[1] - (panel_y + 35)
                target_index = int(relative_y // 30)
                if 0 <= target_index < len(self.targets):
                    self.selected_target = target_index
    
    def update_targets(self):
        """Update target positions"""
        dt = 0.016  # 60 FPS time step
        for target in self.targets:
            # Move targets toward QEMWS
            target.position += target.velocity * dt / 3600  # Convert km/h to km/s
    
    def run(self):
        """Main loop"""
        while self.running:
            self.time += 0.016
            
            # Event handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_q or event.key == pygame.K_ESCAPE:
                        self.running = False
                    elif event.key == pygame.K_LEFT:
                        self.selected_target = (self.selected_target - 1) % len(self.targets)
                    elif event.key == pygame.K_RIGHT:
                        self.selected_target = (self.selected_target + 1) % len(self.targets)
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:  # Left click
                        self.handle_click(event.pos)
            
            # Update simulation
            self.update_targets()
            
            # Draw everything
            self.screen.fill(DARK_BG)
            
            self.draw_header()
            self.draw_radar_display()
            self.draw_shape_display()
            self.draw_threat_analysis()
            self.draw_intercept_queue()
            self.draw_system_status()
            self.draw_target_list()
            self.draw_footer()
            
            pygame.display.flip()
            self.clock.tick(60)
        
        pygame.quit()


def main():
    """Entry point"""
    print("QEMWS Unified Sensor Dashboard")
    print("=" * 40)
    print("Launching interactive dashboard...")
    print("\nControls:")
    print("  LEFT/RIGHT - Select target")
    print("  Q/ESC - Quit")
    print("\nFeatures:")
    print("  - Real-time radar display (PPI)")
    print("  - 3D shape reconstruction from photon data")
    print("  - DefenseNet AI threat analysis")
    print("  - Intercept queue management")
    print()
    
    dashboard = UnifiedSensorDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
