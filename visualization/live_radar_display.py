"""
QEMWS Live Radar Display - Real-Time Animated Visualization
============================================================
Video-like animated display showing:
- PPI (Plan Position Indicator) radar sweep
- Real-time target tracking
- Quantum state indicators
- Beam steering visualization
- System status panels

This is a live simulation like watching a video of the radar operating.
"""

import pygame
import numpy as np
import math
import time
from dataclasses import dataclass
from typing import List, Tuple, Optional
import random

# Initialize pygame
pygame.init()
pygame.font.init()

# Colors - Military green phosphor style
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

@dataclass
class Target:
    """Simulated radar target"""
    id: int
    range_km: float
    azimuth_deg: float
    altitude_m: float
    velocity_mps: float
    heading_deg: float
    rcs_m2: float
    threat_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    track_quality: float
    
    def update(self, dt: float):
        """Update target position"""
        # Move target based on heading and velocity
        dx = self.velocity_mps * dt * math.sin(math.radians(self.heading_deg)) / 1000
        dy = self.velocity_mps * dt * math.cos(math.radians(self.heading_deg)) / 1000
        
        # Convert to polar and update
        x = self.range_km * math.sin(math.radians(self.azimuth_deg)) + dx
        y = self.range_km * math.cos(math.radians(self.azimuth_deg)) + dy
        
        self.range_km = math.sqrt(x*x + y*y)
        self.azimuth_deg = math.degrees(math.atan2(x, y)) % 360
        
        # Add some noise to track quality
        self.track_quality = min(1.0, max(0.5, self.track_quality + random.uniform(-0.02, 0.02)))


class RadarSweep:
    """Animated radar sweep line"""
    def __init__(self, center: Tuple[int, int], radius: int):
        self.center = center
        self.radius = radius
        self.angle = 0
        self.sweep_speed = 30  # degrees per second (typical for surveillance radar)
        self.afterglow = []  # Store previous positions for afterglow effect
        
    def update(self, dt: float):
        self.angle = (self.angle + self.sweep_speed * dt) % 360
        # Store position for afterglow (phosphor persistence)
        self.afterglow.append((self.angle, time.time()))
        # Remove old afterglow (fade after 2 seconds)
        self.afterglow = [(a, t) for a, t in self.afterglow if time.time() - t < 2.0]
        
    def draw(self, surface):
        # Draw afterglow (fading trail)
        for angle, timestamp in self.afterglow:
            age = time.time() - timestamp
            alpha = int(255 * (1 - age / 2.0))
            if alpha > 0:
                end_x = self.center[0] + int(self.radius * math.sin(math.radians(angle)))
                end_y = self.center[1] - int(self.radius * math.cos(math.radians(angle)))
                color = (0, alpha // 3, 0)
                pygame.draw.line(surface, color, self.center, (end_x, end_y), 1)
        
        # Draw main sweep line
        end_x = self.center[0] + int(self.radius * math.sin(math.radians(self.angle)))
        end_y = self.center[1] - int(self.radius * math.cos(math.radians(self.angle)))
        pygame.draw.line(surface, GREEN, self.center, (end_x, end_y), 2)


class PPIDisplay:
    """Plan Position Indicator - Classic circular radar display"""
    def __init__(self, x: int, y: int, radius: int, max_range_km: float):
        self.x = x
        self.y = y
        self.radius = radius
        self.max_range_km = max_range_km
        self.center = (x + radius, y + radius)
        self.sweep = RadarSweep(self.center, radius)
        self.detections = []  # Detected targets with fade
        
    def update(self, dt: float, targets: List[Target]):
        self.sweep.update(dt)
        
        # Check if sweep passes over any targets
        for target in targets:
            angle_diff = abs(self.sweep.angle - target.azimuth_deg)
            if angle_diff < 3 or angle_diff > 357:  # Sweep beam width ~3 degrees
                if target.range_km <= self.max_range_km:
                    # Detection! Add to display with timestamp
                    screen_r = int((target.range_km / self.max_range_km) * self.radius)
                    screen_x = self.center[0] + int(screen_r * math.sin(math.radians(target.azimuth_deg)))
                    screen_y = self.center[1] - int(screen_r * math.cos(math.radians(target.azimuth_deg)))
                    self.detections.append({
                        'pos': (screen_x, screen_y),
                        'time': time.time(),
                        'target': target,
                        'intensity': min(1.0, target.rcs_m2 / 10)  # Brighter for larger RCS
                    })
        
        # Fade old detections (phosphor decay)
        self.detections = [d for d in self.detections if time.time() - d['time'] < 5.0]
        
    def draw(self, surface, font):
        # Draw background circle
        pygame.draw.circle(surface, DARK_GREEN, self.center, self.radius, 0)
        
        # Draw range rings
        for i in range(1, 5):
            r = int(self.radius * i / 4)
            pygame.draw.circle(surface, DIM_GREEN, self.center, r, 1)
            # Range labels
            range_km = self.max_range_km * i / 4
            label = font.render(f"{range_km:.0f}km", True, DIM_GREEN)
            surface.blit(label, (self.center[0] + r - 20, self.center[1] - 15))
        
        # Draw azimuth lines (every 30 degrees)
        for angle in range(0, 360, 30):
            end_x = self.center[0] + int(self.radius * math.sin(math.radians(angle)))
            end_y = self.center[1] - int(self.radius * math.cos(math.radians(angle)))
            pygame.draw.line(surface, DIM_GREEN, self.center, (end_x, end_y), 1)
            
            # Bearing labels
            label_x = self.center[0] + int((self.radius + 15) * math.sin(math.radians(angle))) - 10
            label_y = self.center[1] - int((self.radius + 15) * math.cos(math.radians(angle))) - 8
            label = font.render(f"{angle:03d}", True, DIM_GREEN)
            surface.blit(label, (label_x, label_y))
        
        # Draw detections (blips) with phosphor fade
        for det in self.detections:
            age = time.time() - det['time']
            fade = 1.0 - (age / 5.0)
            intensity = det['intensity'] * fade
            
            if intensity > 0:
                color = (0, int(255 * intensity), 0)
                size = max(2, int(6 * intensity))
                pygame.draw.circle(surface, color, det['pos'], size)
                
                # Draw track symbol for high-quality tracks
                if det['target'].track_quality > 0.8:
                    # Draw velocity vector
                    vx = int(20 * math.sin(math.radians(det['target'].heading_deg)))
                    vy = int(-20 * math.cos(math.radians(det['target'].heading_deg)))
                    pygame.draw.line(surface, BRIGHT_GREEN, det['pos'], 
                                   (det['pos'][0] + vx, det['pos'][1] + vy), 1)
        
        # Draw sweep
        self.sweep.draw(surface)
        
        # Draw border
        pygame.draw.circle(surface, GREEN, self.center, self.radius, 2)
        
        # Title
        title = font.render("PPI DISPLAY", True, GREEN)
        surface.blit(title, (self.center[0] - 40, self.y - 25))


class RangeDopplerDisplay:
    """Range-Doppler map showing target range vs velocity"""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        self.max_range = 50  # km
        self.max_doppler = 500  # m/s
        self.data = np.zeros((height, width))
        self.decay_rate = 0.95
        
    def update(self, targets: List[Target]):
        # Decay existing data
        self.data *= self.decay_rate
        
        # Add target responses
        for target in targets:
            if target.range_km <= self.max_range:
                # Convert to pixel coordinates
                range_px = int((target.range_km / self.max_range) * self.rect.height)
                doppler_px = int(((target.velocity_mps + self.max_doppler) / (2 * self.max_doppler)) * self.rect.width)
                
                if 0 <= range_px < self.rect.height and 0 <= doppler_px < self.rect.width:
                    # Add gaussian blob for target
                    for dr in range(-5, 6):
                        for dd in range(-5, 6):
                            r = range_px + dr
                            d = doppler_px + dd
                            if 0 <= r < self.rect.height and 0 <= d < self.rect.width:
                                dist = math.sqrt(dr*dr + dd*dd)
                                intensity = math.exp(-dist*dist / 8) * target.rcs_m2 / 5
                                self.data[r, d] = min(1.0, self.data[r, d] + intensity)
    
    def draw(self, surface, font):
        # Create surface from data
        for y in range(self.rect.height):
            for x in range(self.rect.width):
                intensity = self.data[y, x]
                if intensity > 0.01:
                    color = (0, int(255 * min(1, intensity)), int(100 * min(1, intensity)))
                    surface.set_at((self.rect.x + x, self.rect.y + y), color)
        
        # Draw border and axes
        pygame.draw.rect(surface, GREEN, self.rect, 2)
        
        # Labels
        title = font.render("RANGE-DOPPLER MAP", True, GREEN)
        surface.blit(title, (self.rect.x + 10, self.rect.y - 25))
        
        # Axis labels
        y_label = font.render(f"Range: 0-{self.max_range}km", True, DIM_GREEN)
        surface.blit(y_label, (self.rect.x + 5, self.rect.y + self.rect.height + 5))
        
        x_label = font.render(f"Doppler: ±{self.max_doppler}m/s", True, DIM_GREEN)
        surface.blit(x_label, (self.rect.x + self.rect.width - 120, self.rect.y + self.rect.height + 5))


class QuantumStateDisplay:
    """Display quantum entanglement and SPDC status"""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        self.entanglement_fidelity = 0.95
        self.pair_rate = 5e10
        self.chsh_value = 2.83
        self.pump_power = 50  # mW
        self.signal_wavelength = 910  # nm
        self.idler_wavelength = 1550  # nm
        self.animation_phase = 0
        
    def update(self, dt: float):
        self.animation_phase += dt * 2
        # Simulate fluctuations
        self.entanglement_fidelity = 0.95 + 0.02 * math.sin(self.animation_phase)
        self.chsh_value = 2.83 + 0.05 * math.sin(self.animation_phase * 0.7)
        self.pair_rate = 5e10 * (1 + 0.1 * math.sin(self.animation_phase * 0.3))
        
    def draw(self, surface, font, small_font):
        pygame.draw.rect(surface, DARK_GREEN, self.rect)
        pygame.draw.rect(surface, QUANTUM_BLUE, self.rect, 2)
        
        # Title
        title = font.render("QUANTUM STATE MONITOR", True, QUANTUM_BLUE)
        surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        y_offset = 35
        line_height = 22
        
        # SPDC Source status
        status_text = [
            f"SPDC SOURCE: ACTIVE",
            f"Pump: 532nm @ {self.pump_power:.0f}mW",
            f"Signal: {self.signal_wavelength}nm",
            f"Idler: {self.idler_wavelength}nm",
            f"",
            f"ENTANGLEMENT STATUS:",
            f"Pair Rate: {self.pair_rate:.2e}/s",
            f"Fidelity: {self.entanglement_fidelity:.3f}",
            f"CHSH S: {self.chsh_value:.2f}",
        ]
        
        for i, text in enumerate(status_text):
            color = QUANTUM_BLUE if "ACTIVE" in text or "STATUS" in text else CYAN
            if "CHSH" in text:
                # Highlight Bell violation
                color = BRIGHT_GREEN if self.chsh_value > 2 else RED
            label = small_font.render(text, True, color)
            surface.blit(label, (self.rect.x + 15, self.rect.y + y_offset + i * line_height))
        
        # Bell inequality indicator
        bell_y = self.rect.y + y_offset + 9 * line_height + 10
        pygame.draw.rect(surface, DARK_GREEN, (self.rect.x + 15, bell_y, 150, 20))
        bell_width = int(150 * min(1, (self.chsh_value - 2) / 0.83))  # 2.83 is max
        color = BRIGHT_GREEN if self.chsh_value > 2 else RED
        pygame.draw.rect(surface, color, (self.rect.x + 15, bell_y, max(1, bell_width), 20))
        pygame.draw.rect(surface, GREEN, (self.rect.x + 15, bell_y, 150, 20), 1)
        
        # Classical limit marker
        classical_x = self.rect.x + 15
        pygame.draw.line(surface, RED, (classical_x, bell_y), (classical_x, bell_y + 20), 2)
        label = small_font.render("Classical|Quantum", True, DIM_GREEN)
        surface.blit(label, (self.rect.x + 15, bell_y + 22))
        
        # Animated entanglement visualization
        self._draw_entanglement_animation(surface, self.rect.x + self.rect.width - 80, 
                                         self.rect.y + self.rect.height - 80)
    
    def _draw_entanglement_animation(self, surface, x, y):
        """Draw animated entangled photon pairs"""
        # Two entangled particles
        r = 25
        phase = self.animation_phase
        
        # Particle 1 (Signal)
        p1_x = x + int(r * math.cos(phase))
        p1_y = y + int(r * math.sin(phase))
        pygame.draw.circle(surface, CYAN, (p1_x, p1_y), 5)
        
        # Particle 2 (Idler) - anti-correlated
        p2_x = x + int(r * math.cos(phase + math.pi))
        p2_y = y + int(r * math.sin(phase + math.pi))
        pygame.draw.circle(surface, AMBER, (p2_x, p2_y), 5)
        
        # Connection line (entanglement)
        alpha = int(128 + 127 * math.sin(phase * 3))
        pygame.draw.line(surface, (0, alpha, alpha), (p1_x, p1_y), (p2_x, p2_y), 1)
        
        # Labels
        font = pygame.font.SysFont('consolas', 10)
        surface.blit(font.render("Signal", True, CYAN), (x - 40, y + 30))
        surface.blit(font.render("Idler", True, AMBER), (x + 15, y + 30))


class BeamSteeringDisplay:
    """Visualize metamaterial beam steering"""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        self.current_azimuth = 0
        self.current_elevation = 0
        self.target_azimuth = 0
        self.target_elevation = 0
        self.beam_width = 3  # degrees
        self.elements = 64 * 64  # Array elements
        self.phase_data = np.zeros((8, 8))  # Simplified phase display
        
    def set_target(self, azimuth: float, elevation: float):
        self.target_azimuth = azimuth
        self.target_elevation = elevation
        
    def update(self, dt: float):
        # Smooth steering
        self.current_azimuth += (self.target_azimuth - self.current_azimuth) * dt * 5
        self.current_elevation += (self.target_elevation - self.current_elevation) * dt * 5
        
        # Update phase shifter display (simulated)
        for i in range(8):
            for j in range(8):
                # Phase gradient based on steering angle
                phase = (i * math.sin(math.radians(self.current_azimuth)) + 
                        j * math.sin(math.radians(self.current_elevation))) * 0.5
                self.phase_data[i, j] = (phase + time.time() * 2) % (2 * math.pi)
    
    def draw(self, surface, font, small_font):
        pygame.draw.rect(surface, DARK_GREEN, self.rect)
        pygame.draw.rect(surface, AMBER, self.rect, 2)
        
        # Title
        title = font.render("BEAM STEERING CONTROL", True, AMBER)
        surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        y_offset = 30
        
        # Current angles
        az_text = small_font.render(f"Azimuth:   {self.current_azimuth:+6.1f}°", True, GREEN)
        el_text = small_font.render(f"Elevation: {self.current_elevation:+6.1f}°", True, GREEN)
        surface.blit(az_text, (self.rect.x + 15, self.rect.y + y_offset))
        surface.blit(el_text, (self.rect.x + 15, self.rect.y + y_offset + 20))
        
        # Beam width
        bw_text = small_font.render(f"Beam Width: {self.beam_width:.1f}°", True, DIM_GREEN)
        surface.blit(bw_text, (self.rect.x + 15, self.rect.y + y_offset + 40))
        
        # Array status
        arr_text = small_font.render(f"Elements: {self.elements} active", True, DIM_GREEN)
        surface.blit(arr_text, (self.rect.x + 15, self.rect.y + y_offset + 60))
        
        # Draw phase array visualization
        array_x = self.rect.x + 15
        array_y = self.rect.y + y_offset + 90
        cell_size = 12
        
        for i in range(8):
            for j in range(8):
                phase = self.phase_data[i, j]
                # Color based on phase (0 to 2pi -> hue)
                intensity = int(127 + 127 * math.sin(phase))
                color = (0, intensity, intensity // 2)
                pygame.draw.rect(surface, color, 
                               (array_x + j * cell_size, array_y + i * cell_size, 
                                cell_size - 1, cell_size - 1))
        
        # Array border
        pygame.draw.rect(surface, AMBER, (array_x - 1, array_y - 1, 
                                          8 * cell_size + 1, 8 * cell_size + 1), 1)
        
        label = small_font.render("Phase Array (8x8 view)", True, DIM_GREEN)
        surface.blit(label, (array_x, array_y + 8 * cell_size + 5))
        
        # Beam pattern indicator (polar plot)
        self._draw_beam_pattern(surface, self.rect.x + self.rect.width - 70,
                               self.rect.y + self.rect.height - 70, 50)
    
    def _draw_beam_pattern(self, surface, cx, cy, radius):
        """Draw simplified beam pattern"""
        # Background
        pygame.draw.circle(surface, DARK_GREEN, (cx, cy), radius)
        pygame.draw.circle(surface, DIM_GREEN, (cx, cy), radius, 1)
        
        # Beam direction
        beam_x = cx + int(radius * 0.8 * math.sin(math.radians(self.current_azimuth)))
        beam_y = cy - int(radius * 0.8 * math.cos(math.radians(self.current_azimuth)))
        
        # Draw beam cone
        points = [(cx, cy)]
        for angle in range(-15, 16, 5):
            a = self.current_azimuth + angle
            px = cx + int(radius * math.sin(math.radians(a)))
            py = cy - int(radius * math.cos(math.radians(a)))
            points.append((px, py))
        
        if len(points) > 2:
            # Beam fill
            intensity = int(100 + 50 * math.sin(time.time() * 5))
            pygame.draw.polygon(surface, (0, intensity, 0), points)
        
        # Main beam line
        pygame.draw.line(surface, BRIGHT_GREEN, (cx, cy), (beam_x, beam_y), 2)


class TrackTableDisplay:
    """Display tracked targets in a table format"""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        
    def draw(self, surface, font, small_font, targets: List[Target]):
        pygame.draw.rect(surface, DARK_GREEN, self.rect)
        pygame.draw.rect(surface, GREEN, self.rect, 2)
        
        # Title
        title = font.render("TRACK TABLE", True, GREEN)
        surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        # Headers
        headers = ["ID", "RNG", "AZ", "ALT", "SPD", "HDG", "THR"]
        header_y = self.rect.y + 30
        col_widths = [30, 50, 45, 55, 45, 45, 50]
        x_pos = self.rect.x + 10
        
        for i, header in enumerate(headers):
            label = small_font.render(header, True, AMBER)
            surface.blit(label, (x_pos, header_y))
            x_pos += col_widths[i]
        
        # Separator line
        pygame.draw.line(surface, DIM_GREEN, 
                        (self.rect.x + 5, header_y + 18),
                        (self.rect.x + self.rect.width - 5, header_y + 18), 1)
        
        # Target rows
        row_y = header_y + 25
        for target in sorted(targets, key=lambda t: t.range_km)[:8]:  # Show top 8 by range
            x_pos = self.rect.x + 10
            
            # Threat color
            threat_colors = {
                'LOW': DIM_GREEN,
                'MEDIUM': GREEN,
                'HIGH': AMBER,
                'CRITICAL': RED
            }
            color = threat_colors.get(target.threat_level, GREEN)
            
            # Row data
            row_data = [
                f"{target.id:02d}",
                f"{target.range_km:.1f}",
                f"{target.azimuth_deg:.0f}°",
                f"{target.altitude_m:.0f}m",
                f"{target.velocity_mps:.0f}",
                f"{target.heading_deg:.0f}°",
                target.threat_level[:3]
            ]
            
            for i, data in enumerate(row_data):
                text_color = RED if i == 6 and target.threat_level == 'CRITICAL' else color
                label = small_font.render(data, True, text_color)
                surface.blit(label, (x_pos, row_y))
                x_pos += col_widths[i]
            
            row_y += 20
            if row_y > self.rect.y + self.rect.height - 20:
                break


class SystemStatusDisplay:
    """Overall system status panel"""
    def __init__(self, x: int, y: int, width: int, height: int):
        self.rect = pygame.Rect(x, y, width, height)
        self.frame_count = 0
        self.start_time = time.time()
        
    def draw(self, surface, font, small_font):
        pygame.draw.rect(surface, DARK_GREEN, self.rect)
        pygame.draw.rect(surface, BRIGHT_GREEN, self.rect, 2)
        
        # Title
        title = font.render("QEMWS SYSTEM STATUS", True, BRIGHT_GREEN)
        surface.blit(title, (self.rect.x + 10, self.rect.y + 5))
        
        self.frame_count += 1
        elapsed = time.time() - self.start_time
        fps = self.frame_count / max(0.001, elapsed)
        
        # Status items
        y_offset = 35
        statuses = [
            ("RADAR MODE:", "SEARCH/TRACK", BRIGHT_GREEN),
            ("LPI STATUS:", "ACTIVE - FHSS", CYAN),
            ("QUANTUM:", "ENTANGLED", QUANTUM_BLUE),
            ("METAMATERIAL:", "STEERING", AMBER),
            ("NETWORK:", "LINK-16 OK", GREEN),
            ("MIL-STD:", "COMPLIANT", GREEN),
            ("", "", BLACK),
            (f"FPS: {fps:.1f}", f"T+{elapsed:.1f}s", DIM_GREEN),
        ]
        
        for label_text, value_text, color in statuses:
            if label_text:
                label = small_font.render(label_text, True, DIM_GREEN)
                surface.blit(label, (self.rect.x + 10, self.rect.y + y_offset))
                
                value = small_font.render(value_text, True, color)
                surface.blit(value, (self.rect.x + 110, self.rect.y + y_offset))
            y_offset += 20


class QEMWSLiveDisplay:
    """Main display class combining all visualization components"""
    def __init__(self, width: int = 1400, height: int = 900):
        self.width = width
        self.height = height
        self.screen = pygame.display.set_mode((width, height))
        pygame.display.set_caption("QEMWS - Quantum Electromagnetic Metamaterial Warfare System - LIVE DISPLAY")
        
        # Fonts
        self.font = pygame.font.SysFont('consolas', 16, bold=True)
        self.small_font = pygame.font.SysFont('consolas', 12)
        self.title_font = pygame.font.SysFont('consolas', 24, bold=True)
        
        # Create display components
        self.ppi = PPIDisplay(20, 80, 300, 50)  # 50km range
        self.range_doppler = RangeDopplerDisplay(660, 80, 250, 200)
        self.quantum_display = QuantumStateDisplay(660, 320, 250, 280)
        self.beam_steering = BeamSteeringDisplay(940, 80, 200, 280)
        self.track_table = TrackTableDisplay(940, 380, 220, 220)
        self.system_status = SystemStatusDisplay(1170, 80, 200, 220)
        
        # Generate initial targets
        self.targets = self._generate_scenario_targets()
        
        # Clock for timing
        self.clock = pygame.time.Clock()
        
        # Simulation time
        self.sim_time = 0
        
    def _generate_scenario_targets(self) -> List[Target]:
        """Generate realistic combat scenario targets"""
        targets = []
        
        # Fighter jets
        targets.append(Target(1, 35, 45, 8000, 280, 225, 5.0, 'HIGH', 0.95))
        targets.append(Target(2, 28, 120, 9000, 320, 180, 4.5, 'HIGH', 0.92))
        
        # Cruise missiles
        targets.append(Target(3, 22, 80, 100, 250, 270, 0.5, 'CRITICAL', 0.88))
        targets.append(Target(4, 18, 200, 50, 280, 90, 0.3, 'CRITICAL', 0.90))
        
        # Drones
        targets.append(Target(5, 15, 300, 3000, 80, 150, 0.1, 'MEDIUM', 0.85))
        targets.append(Target(6, 42, 170, 4000, 60, 340, 0.2, 'LOW', 0.78))
        
        # Helicopters
        targets.append(Target(7, 12, 250, 500, 50, 45, 8.0, 'MEDIUM', 0.93))
        
        # Commercial aircraft (non-threat for realism)
        targets.append(Target(8, 48, 330, 11000, 240, 120, 50.0, 'LOW', 0.99))
        
        return targets
        
    def update(self, dt: float):
        """Update all components"""
        self.sim_time += dt
        
        # Update targets
        for target in self.targets:
            target.update(dt)
            
            # Wrap azimuth
            target.azimuth_deg %= 360
            
            # Remove targets that leave area
            if target.range_km > 60:
                target.range_km = random.uniform(45, 55)
                target.azimuth_deg = random.uniform(0, 360)
        
        # Update displays
        self.ppi.update(dt, self.targets)
        self.range_doppler.update(self.targets)
        self.quantum_display.update(dt)
        
        # Point beam at highest threat
        critical_targets = [t for t in self.targets if t.threat_level == 'CRITICAL']
        if critical_targets:
            closest = min(critical_targets, key=lambda t: t.range_km)
            self.beam_steering.set_target(closest.azimuth_deg - 180, 0)
        else:
            high_threats = [t for t in self.targets if t.threat_level == 'HIGH']
            if high_threats:
                closest = min(high_threats, key=lambda t: t.range_km)
                self.beam_steering.set_target(closest.azimuth_deg - 180, 0)
        
        self.beam_steering.update(dt)
        
    def draw(self):
        """Draw all components"""
        self.screen.fill(BLACK)
        
        # Main title
        title = self.title_font.render("QEMWS - QUANTUM ELECTROMAGNETIC METAMATERIAL WARFARE SYSTEM", True, BRIGHT_GREEN)
        self.screen.blit(title, (self.width // 2 - title.get_width() // 2, 20))
        
        subtitle = self.font.render("MIL-STD COMPLIANT • LPI/LPD ACTIVE • QUANTUM ADVANTAGE ENABLED", True, DIM_GREEN)
        self.screen.blit(subtitle, (self.width // 2 - subtitle.get_width() // 2, 50))
        
        # Draw all display components
        self.ppi.draw(self.screen, self.small_font)
        self.range_doppler.draw(self.screen, self.small_font)
        self.quantum_display.draw(self.screen, self.font, self.small_font)
        self.beam_steering.draw(self.screen, self.font, self.small_font)
        self.track_table.draw(self.screen, self.font, self.small_font, self.targets)
        self.system_status.draw(self.screen, self.font, self.small_font)
        
        # Draw 3D antenna preview area
        self._draw_antenna_preview()
        
        # Info text
        info = self.small_font.render("Press ESC to exit | SPACE to pause | R to reset scenario", True, DIM_GREEN)
        self.screen.blit(info, (20, self.height - 25))
        
        sim_time_text = self.small_font.render(f"Simulation Time: {self.sim_time:.1f}s", True, GREEN)
        self.screen.blit(sim_time_text, (self.width - 180, self.height - 25))
        
        pygame.display.flip()
        
    def _draw_antenna_preview(self):
        """Draw a simplified 3D antenna array preview"""
        preview_rect = pygame.Rect(20, 420, 300, 280)
        pygame.draw.rect(self.screen, DARK_GREEN, preview_rect)
        pygame.draw.rect(self.screen, AMBER, preview_rect, 2)
        
        title = self.font.render("3D ANTENNA ARRAY", True, AMBER)
        self.screen.blit(title, (preview_rect.x + 10, preview_rect.y + 5))
        
        # Simple isometric view of antenna elements
        center_x = preview_rect.x + preview_rect.width // 2
        center_y = preview_rect.y + preview_rect.height // 2 + 30
        
        # Draw array elements (8x8 grid, isometric projection)
        element_spacing = 15
        phase = time.time() * 2
        
        for i in range(-4, 4):
            for j in range(-4, 4):
                # Isometric projection
                iso_x = center_x + (i - j) * element_spacing
                iso_y = center_y + (i + j) * element_spacing // 2
                
                # Element height based on phase (simulating beam steering)
                height = int(5 * math.sin(phase + i * 0.5 + j * 0.3))
                
                # Draw element as small rectangle
                element_color = (0, 150 + height * 10, 100 + height * 5)
                pygame.draw.rect(self.screen, element_color, 
                               (iso_x - 4, iso_y - 8 - height, 8, 8))
                
                # Element shadow
                pygame.draw.rect(self.screen, DARK_GREEN,
                               (iso_x - 3, iso_y - 2, 6, 4))
        
        # Draw base plate
        base_points = [
            (center_x - 80, center_y + 40),
            (center_x + 80, center_y + 40),
            (center_x + 60, center_y + 70),
            (center_x - 60, center_y + 70)
        ]
        pygame.draw.polygon(self.screen, DIM_GREEN, base_points, 2)
        
        # Labels
        label = self.small_font.render("64x64 Metamaterial Array", True, DIM_GREEN)
        self.screen.blit(label, (preview_rect.x + 60, preview_rect.y + preview_rect.height - 50))
        
        beam_label = self.small_font.render(f"Active Elements: {64*64}", True, DIM_GREEN)
        self.screen.blit(beam_label, (preview_rect.x + 60, preview_rect.y + preview_rect.height - 30))
        
    def run(self):
        """Main display loop"""
        running = True
        paused = False
        
        print("\n" + "="*60)
        print("  QEMWS LIVE DISPLAY STARTING")
        print("="*60)
        print("\nControls:")
        print("  ESC   - Exit")
        print("  SPACE - Pause/Resume")
        print("  R     - Reset scenario")
        print("\nStarting real-time visualization...")
        print("="*60 + "\n")
        
        while running:
            dt = self.clock.tick(60) / 1000.0  # 60 FPS target
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key == pygame.K_SPACE:
                        paused = not paused
                    elif event.key == pygame.K_r:
                        self.targets = self._generate_scenario_targets()
                        self.sim_time = 0
            
            if not paused:
                self.update(dt)
            
            self.draw()
            
            if paused:
                # Draw pause indicator
                pause_text = self.title_font.render("PAUSED", True, AMBER)
                self.screen.blit(pause_text, (self.width // 2 - 50, self.height // 2))
                pygame.display.flip()
        
        pygame.quit()


def main():
    """Run the live radar display"""
    display = QEMWSLiveDisplay()
    display.run()


if __name__ == "__main__":
    main()
