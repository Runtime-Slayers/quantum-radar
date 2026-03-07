"""
Real-Time Visualization Engine for QEMWS

Creates real-time displays for:
- PPI radar scope
- Range-Doppler maps
- Track displays
- Quantum state visualization
- System status dashboard

Uses matplotlib for rendering with
animation support.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Callable
from enum import Enum
import json
import time


class DisplayMode(Enum):
    """Display mode options"""
    PPI = "ppi"
    B_SCOPE = "b_scope"
    RANGE_DOPPLER = "range_doppler"
    TRACK = "track"
    QUANTUM = "quantum"
    STATUS = "status"


@dataclass
class DisplayConfig:
    """Display configuration"""
    width: int = 800
    height: int = 600
    update_rate_hz: float = 10.0
    color_scheme: str = "military"  # military, scientific, dark
    range_rings_km: List[float] = field(default_factory=lambda: [10, 20, 30, 40, 50])
    azimuth_lines_deg: List[float] = field(default_factory=lambda: [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330])


@dataclass  
class Target:
    """Target for display"""
    id: str
    range_km: float
    azimuth_deg: float
    altitude_m: float
    velocity_mps: float
    heading_deg: float
    rcs_m2: float
    threat_level: str = "unknown"
    track_quality: float = 0.0


@dataclass
class DetectionPlot:
    """Detection plot data"""
    range_km: float
    azimuth_deg: float
    snr_db: float
    is_confirmed: bool = False


class ASCIIDisplay:
    """
    ASCII-based radar display for terminal output
    
    Provides real-time visualization without
    requiring GUI libraries.
    """
    
    def __init__(self, width: int = 61, height: int = 31):
        self.width = width
        self.height = height
        self.center_x = width // 2
        self.center_y = height // 2
        
        self.targets: List[Target] = []
        self.detections: List[DetectionPlot] = []
        
        # Display buffer
        self.buffer = [[' ' for _ in range(width)] for _ in range(height)]
        
        # Symbols
        self.symbols = {
            'center': '+',
            'ring': '·',
            'target_unknown': '?',
            'target_friendly': 'F',
            'target_hostile': 'H',
            'target_neutral': 'N',
            'detection': '*',
            'track': '◉'
        }
    
    def clear(self):
        """Clear display buffer"""
        self.buffer = [[' ' for _ in range(self.width)] for _ in range(self.height)]
    
    def draw_range_rings(self, max_range_km: float = 50):
        """Draw range rings"""
        rings = [10, 20, 30, 40, 50]
        
        for ring_km in rings:
            if ring_km > max_range_km:
                continue
            
            radius = int(ring_km / max_range_km * min(self.center_x, self.center_y) * 0.9)
            
            for angle in range(0, 360, 5):
                rad = np.radians(angle)
                x = int(self.center_x + radius * np.sin(rad))
                y = int(self.center_y - radius * np.cos(rad))
                
                if 0 <= x < self.width and 0 <= y < self.height:
                    if self.buffer[y][x] == ' ':
                        self.buffer[y][x] = self.symbols['ring']
    
    def draw_crosshairs(self):
        """Draw center crosshairs"""
        # Horizontal line
        for x in range(self.width):
            if self.buffer[self.center_y][x] == ' ':
                self.buffer[self.center_y][x] = '─'
        
        # Vertical line
        for y in range(self.height):
            if self.buffer[y][self.center_x] == ' ':
                self.buffer[y][self.center_x] = '│'
        
        # Center
        self.buffer[self.center_y][self.center_x] = self.symbols['center']
    
    def draw_target(self, target: Target, max_range_km: float = 50):
        """Draw target on display"""
        if target.range_km > max_range_km:
            return
        
        # Convert to screen coordinates
        radius = target.range_km / max_range_km * min(self.center_x, self.center_y) * 0.9
        rad = np.radians(target.azimuth_deg)
        
        x = int(self.center_x + radius * np.sin(rad))
        y = int(self.center_y - radius * np.cos(rad))
        
        if 0 <= x < self.width and 0 <= y < self.height:
            if target.threat_level == 'hostile':
                symbol = self.symbols['target_hostile']
            elif target.threat_level == 'friendly':
                symbol = self.symbols['target_friendly']
            elif target.threat_level == 'neutral':
                symbol = self.symbols['target_neutral']
            else:
                symbol = self.symbols['target_unknown']
            
            self.buffer[y][x] = symbol
    
    def draw_detection(self, detection: DetectionPlot, max_range_km: float = 50):
        """Draw raw detection"""
        if detection.range_km > max_range_km:
            return
        
        radius = detection.range_km / max_range_km * min(self.center_x, self.center_y) * 0.9
        rad = np.radians(detection.azimuth_deg)
        
        x = int(self.center_x + radius * np.sin(rad))
        y = int(self.center_y - radius * np.cos(rad))
        
        if 0 <= x < self.width and 0 <= y < self.height:
            symbol = self.symbols['track'] if detection.is_confirmed else self.symbols['detection']
            self.buffer[y][x] = symbol
    
    def render(self, max_range_km: float = 50) -> str:
        """Render display to string"""
        self.clear()
        self.draw_range_rings(max_range_km)
        self.draw_crosshairs()
        
        for target in self.targets:
            self.draw_target(target, max_range_km)
        
        for detection in self.detections:
            self.draw_detection(detection, max_range_km)
        
        # Build output string
        output = []
        output.append("┌" + "─" * (self.width + 2) + "┐")
        output.append("│ " + "QEMWS PPI DISPLAY".center(self.width) + " │")
        output.append("├" + "─" * (self.width + 2) + "┤")
        
        for row in self.buffer:
            output.append("│ " + ''.join(row) + " │")
        
        output.append("├" + "─" * (self.width + 2) + "┤")
        
        # Status line
        n_targets = len(self.targets)
        n_detections = len(self.detections)
        status = f"Targets: {n_targets}  Detections: {n_detections}  Range: {max_range_km}km"
        output.append("│ " + status.center(self.width) + " │")
        output.append("└" + "─" * (self.width + 2) + "┘")
        
        return '\n'.join(output)


class RangeDopplerDisplay:
    """
    Range-Doppler map display
    """
    
    def __init__(
        self,
        n_range_bins: int = 64,
        n_doppler_bins: int = 64,
        max_range_km: float = 50,
        max_velocity_mps: float = 1000
    ):
        self.n_range = n_range_bins
        self.n_doppler = n_doppler_bins
        self.max_range = max_range_km
        self.max_velocity = max_velocity_mps
        
        self.data = np.zeros((n_range_bins, n_doppler_bins))
    
    def update(self, detections: List[Dict]):
        """Update with new detections"""
        self.data *= 0.9  # Decay
        
        for det in detections:
            range_km = det.get('range_km', 0)
            velocity_mps = det.get('velocity_mps', 0)
            snr_db = det.get('snr_db', 0)
            
            # Map to bins
            r_bin = int(range_km / self.max_range * self.n_range)
            v_bin = int((velocity_mps + self.max_velocity) / (2 * self.max_velocity) * self.n_doppler)
            
            if 0 <= r_bin < self.n_range and 0 <= v_bin < self.n_doppler:
                self.data[r_bin, v_bin] = max(self.data[r_bin, v_bin], snr_db)
    
    def render_ascii(self, width: int = 60, height: int = 20) -> str:
        """Render as ASCII art"""
        output = []
        
        # Downsample data
        scale_r = self.n_range / height
        scale_d = self.n_doppler / width
        
        # Header
        output.append("┌" + "─" * (width + 2) + "┐")
        output.append("│ " + "RANGE-DOPPLER MAP".center(width) + " │")
        output.append("├" + "─" * (width + 2) + "┤")
        
        # Intensity characters
        chars = ' .:-=+*#%@'
        
        for r in range(height):
            row = "│ "
            for d in range(width):
                # Sample data
                r1 = int(r * scale_r)
                r2 = int((r + 1) * scale_r)
                d1 = int(d * scale_d)
                d2 = int((d + 1) * scale_d)
                
                val = np.max(self.data[r1:r2, d1:d2]) if r2 <= self.n_range and d2 <= self.n_doppler else 0
                
                # Map to character
                idx = min(len(chars) - 1, int(val / 5))  # Assuming max ~40dB
                row += chars[idx]
            
            row += " │"
            output.append(row)
        
        # Axes
        output.append("├" + "─" * (width + 2) + "┤")
        velocity_label = f"-{self.max_velocity} m/s" + " " * (width - 20) + f"+{self.max_velocity} m/s"
        output.append("│ " + velocity_label.center(width) + " │")
        output.append("└" + "─" * (width + 2) + "┘")
        
        return '\n'.join(output)


class QuantumStateDisplay:
    """
    Quantum state visualization
    """
    
    def __init__(self):
        self.fidelity_history: List[float] = []
        self.pair_rate_history: List[float] = []
        self.chsh_history: List[float] = []
    
    def update(
        self,
        fidelity: float,
        pair_rate: float,
        chsh_value: float
    ):
        """Update quantum state metrics"""
        self.fidelity_history.append(fidelity)
        self.pair_rate_history.append(pair_rate)
        self.chsh_history.append(chsh_value)
        
        # Keep last 100 values
        max_history = 100
        if len(self.fidelity_history) > max_history:
            self.fidelity_history = self.fidelity_history[-max_history:]
            self.pair_rate_history = self.pair_rate_history[-max_history:]
            self.chsh_history = self.chsh_history[-max_history:]
    
    def render_bloch_sphere_ascii(self, theta: float = 0, phi: float = 0) -> str:
        """Render simplified Bloch sphere in ASCII"""
        output = []
        
        output.append("┌────────────────────────────────────┐")
        output.append("│      QUANTUM STATE (BLOCH)         │")
        output.append("├────────────────────────────────────┤")
        
        # Simple circle representation
        radius = 8
        for y in range(-radius, radius + 1):
            row = "│"
            for x in range(-radius * 2, radius * 2 + 1):
                # Normalize x for circle
                nx = x / 2
                
                # Check if on circle boundary
                dist = np.sqrt(nx**2 + y**2)
                
                if abs(dist - radius) < 0.5:
                    row += '○'
                elif nx == 0 and y == 0:
                    row += '●'  # Center
                elif x == 0:
                    row += '│'  # Z axis
                elif y == 0:
                    row += '─'  # X axis
                else:
                    row += ' '
            
            row += "│"
            output.append(row)
        
        output.append("├────────────────────────────────────┤")
        
        # State info
        if self.fidelity_history:
            fid = self.fidelity_history[-1]
            output.append(f"│  Fidelity: {fid:.4f}                  │")
        if self.chsh_history:
            chsh = self.chsh_history[-1]
            violation = "YES" if chsh > 2.0 else "NO"
            output.append(f"│  CHSH S: {chsh:.4f} (Violation: {violation})  │")
        
        output.append("└────────────────────────────────────┘")
        
        return '\n'.join(output)
    
    def render_metrics(self) -> str:
        """Render quantum metrics dashboard"""
        output = []
        
        output.append("┌──────────────────────────────────────────────────────────────────┐")
        output.append("│                    QUANTUM SUBSYSTEM STATUS                       │")
        output.append("├──────────────────────────────────────────────────────────────────┤")
        
        if self.fidelity_history:
            fid = self.fidelity_history[-1]
            bar_len = int(fid * 30)
            bar = '█' * bar_len + '░' * (30 - bar_len)
            status = "✓ GOOD" if fid > 0.9 else "⚠ LOW"
            output.append(f"│  Entanglement Fidelity: [{bar}] {fid:.4f} {status}     │")
        
        if self.pair_rate_history:
            rate = self.pair_rate_history[-1]
            rate_normalized = min(1.0, rate / 1e11)
            bar_len = int(rate_normalized * 30)
            bar = '█' * bar_len + '░' * (30 - bar_len)
            output.append(f"│  Pair Generation Rate:  [{bar}] {rate:.2e}/s       │")
        
        if self.chsh_history:
            chsh = self.chsh_history[-1]
            # CHSH ranges from 0 to 2√2 ≈ 2.83
            chsh_normalized = min(1.0, chsh / 2.83)
            bar_len = int(chsh_normalized * 30)
            bar = '█' * bar_len + '░' * (30 - bar_len)
            violation = "QUANTUM" if chsh > 2.0 else "CLASSICAL"
            output.append(f"│  CHSH Value:           [{bar}] {chsh:.4f} {violation}  │")
        
        output.append("├──────────────────────────────────────────────────────────────────┤")
        output.append("│  Bell Inequality: |S| ≤ 2 (classical), |S| ≤ 2√2 (quantum)       │")
        output.append("└──────────────────────────────────────────────────────────────────┘")
        
        return '\n'.join(output)


class SystemStatusDisplay:
    """
    System status dashboard
    """
    
    def __init__(self):
        self.subsystems = {
            'quantum_source': {'status': 'offline', 'health': 0.0},
            'antenna_array': {'status': 'offline', 'health': 0.0},
            'signal_processor': {'status': 'offline', 'health': 0.0},
            'tracker': {'status': 'offline', 'health': 0.0},
            'network': {'status': 'offline', 'health': 0.0}
        }
        
        self.metrics = {
            'cpu_percent': 0.0,
            'gpu_percent': 0.0,
            'memory_mb': 0.0,
            'temperature_c': 0.0,
            'uptime_s': 0.0
        }
    
    def update_subsystem(self, name: str, status: str, health: float):
        """Update subsystem status"""
        if name in self.subsystems:
            self.subsystems[name]['status'] = status
            self.subsystems[name]['health'] = health
    
    def update_metrics(self, **kwargs):
        """Update system metrics"""
        for key, value in kwargs.items():
            if key in self.metrics:
                self.metrics[key] = value
    
    def render(self) -> str:
        """Render status dashboard"""
        output = []
        
        output.append("╔══════════════════════════════════════════════════════════════════════════════╗")
        output.append("║                         QEMWS SYSTEM STATUS DASHBOARD                        ║")
        output.append("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        # Subsystems
        output.append("║  SUBSYSTEMS                                                                  ║")
        output.append("║  ─────────────────────────────────────────────────────────────────────────── ║")
        
        for name, data in self.subsystems.items():
            status = data['status']
            health = data['health']
            
            # Status indicator
            if status == 'online':
                indicator = '●'
                status_str = '\033[92mONLINE \033[0m'
            elif status == 'standby':
                indicator = '◐'
                status_str = '\033[93mSTANDBY\033[0m'
            else:
                indicator = '○'
                status_str = '\033[91mOFFLINE\033[0m'
            
            # Health bar
            bar_len = int(health * 20)
            health_bar = '█' * bar_len + '░' * (20 - bar_len)
            
            line = f"║  {indicator} {name.replace('_', ' ').title():20s} [{status_str}] Health: [{health_bar}] {health*100:5.1f}%  ║"
            output.append(line)
        
        output.append("╠══════════════════════════════════════════════════════════════════════════════╣")
        
        # System Metrics
        output.append("║  SYSTEM METRICS                                                              ║")
        output.append("║  ─────────────────────────────────────────────────────────────────────────── ║")
        
        cpu = self.metrics['cpu_percent']
        gpu = self.metrics['gpu_percent']
        mem = self.metrics['memory_mb']
        temp = self.metrics['temperature_c']
        uptime = self.metrics['uptime_s']
        
        cpu_bar = '█' * int(cpu / 5) + '░' * (20 - int(cpu / 5))
        gpu_bar = '█' * int(gpu / 5) + '░' * (20 - int(gpu / 5))
        
        output.append(f"║  CPU Usage:    [{cpu_bar}] {cpu:5.1f}%                                       ║")
        output.append(f"║  GPU Usage:    [{gpu_bar}] {gpu:5.1f}%                                       ║")
        output.append(f"║  Memory:       {mem:8.1f} MB                                                   ║")
        output.append(f"║  Temperature:  {temp:8.1f} °C                                                  ║")
        
        # Format uptime
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)
        output.append(f"║  Uptime:       {hours:02d}:{minutes:02d}:{seconds:02d}                                                       ║")
        
        output.append("╚══════════════════════════════════════════════════════════════════════════════╝")
        
        return '\n'.join(output)


class IntegratedDisplay:
    """
    Integrated display combining all views
    """
    
    def __init__(self):
        self.ppi = ASCIIDisplay()
        self.range_doppler = RangeDopplerDisplay()
        self.quantum = QuantumStateDisplay()
        self.status = SystemStatusDisplay()
        
        self.current_mode = DisplayMode.PPI
    
    def set_mode(self, mode: DisplayMode):
        """Set display mode"""
        self.current_mode = mode
    
    def update(
        self,
        targets: List[Target] = None,
        detections: List[DetectionPlot] = None,
        quantum_metrics: Dict = None,
        system_metrics: Dict = None
    ):
        """Update all displays"""
        if targets:
            self.ppi.targets = targets
        
        if detections:
            self.ppi.detections = detections
            self.range_doppler.update([
                {'range_km': d.range_km, 'velocity_mps': 0, 'snr_db': d.snr_db}
                for d in detections
            ])
        
        if quantum_metrics:
            self.quantum.update(
                fidelity=quantum_metrics.get('fidelity', 0.9),
                pair_rate=quantum_metrics.get('pair_rate', 1e11),
                chsh_value=quantum_metrics.get('chsh', 2.5)
            )
        
        if system_metrics:
            self.status.update_metrics(**system_metrics)
    
    def render(self) -> str:
        """Render current display mode"""
        if self.current_mode == DisplayMode.PPI:
            return self.ppi.render()
        elif self.current_mode == DisplayMode.RANGE_DOPPLER:
            return self.range_doppler.render_ascii()
        elif self.current_mode == DisplayMode.QUANTUM:
            return self.quantum.render_metrics()
        elif self.current_mode == DisplayMode.STATUS:
            return self.status.render()
        else:
            return self.ppi.render()
    
    def render_all(self) -> str:
        """Render all displays"""
        output = []
        output.append(self.ppi.render())
        output.append("")
        output.append(self.quantum.render_metrics())
        output.append("")
        output.append(self.status.render())
        return '\n'.join(output)


# Export
__all__ = [
    'ASCIIDisplay',
    'RangeDopplerDisplay',
    'QuantumStateDisplay',
    'SystemStatusDisplay',
    'IntegratedDisplay',
    'DisplayMode',
    'DisplayConfig',
    'Target',
    'DetectionPlot'
]
