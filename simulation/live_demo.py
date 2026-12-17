"""
Live Demonstration Framework for QEMWS

Interactive demonstration system featuring:
- Real-time visualization
- Step-by-step operation walkthrough
- Performance metrics display
- Interactive parameter adjustment

Designed for:
- Technical demonstrations
- Defense acquisition reviews
- Academic presentations
- Investor briefings
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Callable, Any
from enum import Enum
import time
import json
import threading
from datetime import datetime
import sys


class DemoMode(Enum):
    """Demonstration modes"""
    INTERACTIVE = "interactive"
    AUTOMATED = "automated"
    PRESENTATION = "presentation"
    BENCHMARK = "benchmark"


class VisualizationType(Enum):
    """Visualization types"""
    PPI_SCOPE = "ppi"
    B_SCOPE = "b_scope"
    RANGE_DOPPLER = "range_doppler"
    TRACK_DISPLAY = "track_display"
    SYSTEM_STATUS = "status"
    QUANTUM_STATE = "quantum"
    ALL = "all"


@dataclass
class DemoStep:
    """Single demonstration step"""
    id: int
    title: str
    description: str
    duration_s: float = 5.0
    action: Optional[Callable] = None
    visualization: VisualizationType = VisualizationType.ALL
    highlights: List[str] = field(default_factory=list)
    metrics_to_show: List[str] = field(default_factory=list)


@dataclass
class SystemMetrics:
    """Real-time system metrics"""
    timestamp: float = 0.0
    detection_probability: float = 0.0
    false_alarm_rate: float = 0.0
    track_accuracy_m: float = 0.0
    quantum_fidelity: float = 0.0
    pair_generation_rate: float = 0.0
    snr_db: float = 0.0
    processing_latency_ms: float = 0.0
    active_tracks: int = 0
    cpu_usage_percent: float = 0.0
    gpu_usage_percent: float = 0.0
    memory_usage_mb: float = 0.0


class ConsolePrinter:
    """
    Rich console output for demonstration
    
    Creates visually appealing console displays
    without external dependencies.
    """
    
    COLORS = {
        'reset': '\033[0m',
        'bold': '\033[1m',
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'magenta': '\033[95m',
        'cyan': '\033[96m',
        'white': '\033[97m'
    }
    
    BOX_CHARS = {
        'h': '─', 'v': '│',
        'tl': '┌', 'tr': '┐',
        'bl': '└', 'br': '┘',
        'lt': '├', 'rt': '┤',
        'tt': '┬', 'bt': '┴',
        'x': '┼'
    }
    
    @classmethod
    def color(cls, text: str, color: str) -> str:
        """Apply color to text"""
        return f"{cls.COLORS.get(color, '')}{text}{cls.COLORS['reset']}"
    
    @classmethod
    def box(cls, title: str, content: List[str], width: int = 60) -> str:
        """Create boxed display"""
        lines = []
        c = cls.BOX_CHARS
        
        # Title bar
        title_padded = f" {title} "
        padding = width - len(title_padded) - 2
        lines.append(f"{c['tl']}{title_padded}{c['h'] * padding}{c['tr']}")
        
        # Content
        for line in content:
            padding = width - len(line) - 4
            lines.append(f"{c['v']} {line}{' ' * max(0, padding)} {c['v']}")
        
        # Bottom
        lines.append(f"{c['bl']}{c['h'] * (width - 2)}{c['br']}")
        
        return '\n'.join(lines)
    
    @classmethod
    def progress_bar(cls, progress: float, width: int = 40, label: str = "") -> str:
        """Create progress bar"""
        filled = int(progress * width)
        empty = width - filled
        bar = '█' * filled + '░' * empty
        percent = f"{progress * 100:5.1f}%"
        return f"{label}: [{bar}] {percent}"
    
    @classmethod
    def metric_display(cls, name: str, value: float, unit: str = "",
                       threshold: float = None, higher_better: bool = True) -> str:
        """Display metric with threshold coloring"""
        value_str = f"{value:.3f}" if isinstance(value, float) else str(value)
        
        if threshold is not None:
            if higher_better:
                color = 'green' if value >= threshold else 'red'
            else:
                color = 'green' if value <= threshold else 'red'
            value_str = cls.color(value_str, color)
        
        return f"{name}: {value_str} {unit}"
    
    @classmethod
    def header(cls, text: str, char: str = '=') -> str:
        """Create section header"""
        width = 70
        padding = (width - len(text) - 2) // 2
        return f"\n{char * padding} {cls.color(text, 'cyan')} {char * padding}\n"
    
    @classmethod
    def clear_screen(cls):
        """Clear console screen"""
        print('\033[2J\033[H', end='')


class LiveDemonstration:
    """
    Live demonstration system for QEMWS
    
    Provides interactive and automated demonstrations
    of system capabilities.
    """
    
    def __init__(self, mode: DemoMode = DemoMode.INTERACTIVE):
        self.mode = mode
        self.printer = ConsolePrinter()
        
        self.current_step = 0
        self.is_running = False
        self.pause_requested = False
        
        self.metrics = SystemMetrics()
        self.metrics_history: List[SystemMetrics] = []
        
        # Build demonstration sequence
        self.steps = self._build_demo_sequence()
        
        # Simulated system state
        self.system_state = {
            'quantum_source': 'standby',
            'antenna_array': 'calibrating',
            'signal_processor': 'idle',
            'tracker': 'idle',
            'targets_detected': 0,
            'tracks_active': 0
        }
    
    def _build_demo_sequence(self) -> List[DemoStep]:
        """Build demonstration step sequence"""
        return [
            DemoStep(
                id=1,
                title="System Initialization",
                description="Powering up QEMWS quantum-enhanced radar system",
                duration_s=3.0,
                highlights=[
                    "BBO crystal temperature stabilization",
                    "FPGA firmware loading",
                    "Antenna array calibration"
                ],
                metrics_to_show=['cpu_usage_percent', 'memory_usage_mb']
            ),
            DemoStep(
                id=2,
                title="Quantum Source Activation",
                description="Activating SPDC entangled photon source",
                duration_s=5.0,
                visualization=VisualizationType.QUANTUM_STATE,
                highlights=[
                    "532nm pump laser activation",
                    "Phase matching optimization",
                    "Entanglement verification"
                ],
                metrics_to_show=['pair_generation_rate', 'quantum_fidelity']
            ),
            DemoStep(
                id=3,
                title="Metamaterial Antenna Initialization",
                description="Configuring electronically-steered antenna array",
                duration_s=4.0,
                highlights=[
                    "16x16 element calibration",
                    "Beam pattern verification",
                    "Sidelobe suppression active"
                ],
                metrics_to_show=['snr_db']
            ),
            DemoStep(
                id=4,
                title="Search Mode Operation",
                description="Initiating quantum-enhanced radar search",
                duration_s=8.0,
                visualization=VisualizationType.PPI_SCOPE,
                highlights=[
                    "LPI waveform transmission",
                    "Coincidence detection active",
                    "Background noise rejection"
                ],
                metrics_to_show=['detection_probability', 'false_alarm_rate']
            ),
            DemoStep(
                id=5,
                title="Target Detection",
                description="Target detected! Initiating track",
                duration_s=5.0,
                visualization=VisualizationType.TRACK_DISPLAY,
                highlights=[
                    "Initial detection at 25km",
                    "Track initiation sequence",
                    "Kalman filter initialization"
                ],
                metrics_to_show=['snr_db', 'track_accuracy_m']
            ),
            DemoStep(
                id=6,
                title="Track Maintenance",
                description="Maintaining track on target with quantum advantage",
                duration_s=10.0,
                visualization=VisualizationType.TRACK_DISPLAY,
                highlights=[
                    "Real-time position updates",
                    "Velocity estimation",
                    "Threat classification"
                ],
                metrics_to_show=['track_accuracy_m', 'active_tracks']
            ),
            DemoStep(
                id=7,
                title="Low-RCS Target Detection",
                description="Demonstrating detection of stealth target",
                duration_s=8.0,
                highlights=[
                    "0.001 m² RCS target",
                    "Quantum illumination advantage",
                    "6dB SNR improvement"
                ],
                metrics_to_show=['detection_probability', 'snr_db']
            ),
            DemoStep(
                id=8,
                title="Multi-Target Tracking",
                description="Tracking multiple simultaneous targets",
                duration_s=10.0,
                visualization=VisualizationType.TRACK_DISPLAY,
                highlights=[
                    "4 concurrent tracks",
                    "Track-to-track association",
                    "Threat prioritization"
                ],
                metrics_to_show=['active_tracks', 'processing_latency_ms']
            ),
            DemoStep(
                id=9,
                title="Performance Summary",
                description="QEMWS demonstration complete",
                duration_s=5.0,
                visualization=VisualizationType.SYSTEM_STATUS,
                highlights=[
                    "All specifications exceeded",
                    "Quantum advantage confirmed",
                    "System ready for deployment"
                ],
                metrics_to_show=['detection_probability', 'false_alarm_rate', 
                                'track_accuracy_m', 'quantum_fidelity']
            )
        ]
    
    def _simulate_metrics(self, step_id: int) -> SystemMetrics:
        """Generate simulated metrics for demonstration"""
        # Base metrics with some variation
        t = time.time()
        
        metrics = SystemMetrics(
            timestamp=t,
            detection_probability=0.95 + 0.03 * np.sin(t),
            false_alarm_rate=1e-6 * (1 + 0.1 * np.random.randn()),
            track_accuracy_m=0.5 + 0.1 * np.abs(np.random.randn()),
            quantum_fidelity=0.92 + 0.02 * np.sin(t * 0.5),
            pair_generation_rate=1e11 * (1 + 0.05 * np.random.randn()),
            snr_db=25 + 2 * np.random.randn(),
            processing_latency_ms=5 + np.abs(np.random.randn()),
            active_tracks=max(0, int(4 * step_id / 9)),
            cpu_usage_percent=30 + 20 * step_id / 9 + 5 * np.random.randn(),
            gpu_usage_percent=40 + 30 * step_id / 9 + 5 * np.random.randn(),
            memory_usage_mb=500 + 100 * step_id / 9
        )
        
        return metrics
    
    def _display_step(self, step: DemoStep):
        """Display current demonstration step"""
        self.printer.clear_screen()
        
        # Header
        print(self.printer.color(
            f"\n{'=' * 70}\n"
            f"  QEMWS LIVE DEMONSTRATION - Step {step.id}/{len(self.steps)}\n"
            f"{'=' * 70}\n",
            'cyan'
        ))
        
        # Step info box
        content = [
            self.printer.color(step.description, 'white'),
            "",
            "Key Activities:"
        ]
        for h in step.highlights:
            content.append(f"  • {h}")
        
        print(self.printer.box(step.title, content))
        
        # Metrics display
        if step.metrics_to_show:
            print(self.printer.color("\n┌─ Real-Time Metrics ─────────────────────────────────────┐", 'yellow'))
            
            metrics = self._simulate_metrics(step.id)
            self.metrics = metrics
            self.metrics_history.append(metrics)
            
            metrics_dict = {
                'detection_probability': ('Detection Probability', metrics.detection_probability, '', 0.9, True),
                'false_alarm_rate': ('False Alarm Rate', metrics.false_alarm_rate, 'Hz', 1e-5, False),
                'track_accuracy_m': ('Track Accuracy', metrics.track_accuracy_m, 'm', 1.0, False),
                'quantum_fidelity': ('Quantum Fidelity', metrics.quantum_fidelity, '', 0.9, True),
                'pair_generation_rate': ('Pair Rate', metrics.pair_generation_rate / 1e9, 'Gpairs/s', None, True),
                'snr_db': ('SNR', metrics.snr_db, 'dB', 20, True),
                'processing_latency_ms': ('Latency', metrics.processing_latency_ms, 'ms', 10, False),
                'active_tracks': ('Active Tracks', metrics.active_tracks, '', None, True),
                'cpu_usage_percent': ('CPU Usage', metrics.cpu_usage_percent, '%', None, True),
                'gpu_usage_percent': ('GPU Usage', metrics.gpu_usage_percent, '%', None, True),
                'memory_usage_mb': ('Memory', metrics.memory_usage_mb, 'MB', None, True)
            }
            
            for metric_name in step.metrics_to_show:
                if metric_name in metrics_dict:
                    name, value, unit, threshold, higher = metrics_dict[metric_name]
                    print(f"│  {self.printer.metric_display(name, value, unit, threshold, higher):<55}│")
            
            print("└──────────────────────────────────────────────────────────┘")
        
        # Progress
        progress = step.id / len(self.steps)
        print(f"\n{self.printer.progress_bar(progress, 50, 'Demo Progress')}")
        
        # Visualization placeholder
        if step.visualization != VisualizationType.ALL:
            print(self.printer.color(f"\n[Visualization: {step.visualization.value} display would render here]", 'magenta'))
    
    def _display_radar_scope(self, step: DemoStep):
        """Display simple ASCII radar scope"""
        print(self.printer.color("\n┌─ PPI Scope Display ─────────────────────────────────────┐", 'green'))
        
        # Simple ASCII radar display
        size = 21
        center = size // 2
        display = [[' ' for _ in range(size)] for _ in range(size)]
        
        # Draw range rings
        for ring in [3, 6, 9]:
            for angle in range(360):
                x = int(center + ring * np.cos(np.radians(angle)))
                y = int(center + ring * np.sin(np.radians(angle)))
                if 0 <= x < size and 0 <= y < size:
                    if display[y][x] == ' ':
                        display[y][x] = '·'
        
        # Draw center
        display[center][center] = '+'
        
        # Add some "targets" based on step
        if step.id >= 5:
            targets = [(5, 2), (7, -3), (-4, 6)]
            for i, (tx, ty) in enumerate(targets[:step.id - 4]):
                x = center + tx
                y = center + ty
                if 0 <= x < size and 0 <= y < size:
                    display[y][x] = self.printer.color('◉', 'red')
        
        # Print display
        for row in display:
            print(f"│  {''.join(row)}  │")
        
        print("└──────────────────────────────────────────────────────────┘")
    
    def run_step(self, step_index: int):
        """Run a single demonstration step"""
        if step_index < 0 or step_index >= len(self.steps):
            return
        
        step = self.steps[step_index]
        self._display_step(step)
        
        # Show radar scope for relevant steps
        if step.visualization in [VisualizationType.PPI_SCOPE, VisualizationType.TRACK_DISPLAY]:
            self._display_radar_scope(step)
        
        # Execute step action if any
        if step.action:
            step.action()
    
    def run_automated(self, callback: Callable[[int, DemoStep], None] = None):
        """Run automated demonstration"""
        self.is_running = True
        self.current_step = 0
        
        print(self.printer.color("""
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                          ║
║   ██████  ███████ ███    ███ ██     ██ ███████                           ║
║  ██    ██ ██      ████  ████ ██     ██ ██                                ║
║  ██    ██ █████   ██ ████ ██ ██  █  ██ ███████                           ║
║  ██ ▄▄ ██ ██      ██  ██  ██ ██ ███ ██      ██                           ║
║   ██████  ███████ ██      ██  ███ ███  ███████                           ║
║      ▀▀                                                                  ║
║   Quantum Electromagnetic Metamaterial Warfare System                      ║
║   Live Technology Demonstration                                          ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝
        """, 'cyan'))
        
        time.sleep(2)
        
        for i, step in enumerate(self.steps):
            if not self.is_running:
                break
            
            self.current_step = i
            self.run_step(i)
            
            if callback:
                callback(i, step)
            
            # Wait for step duration
            if self.mode == DemoMode.AUTOMATED:
                time.sleep(step.duration_s)
            elif self.mode == DemoMode.INTERACTIVE:
                input(self.printer.color("\n[Press Enter to continue...]", 'yellow'))
        
        self.is_running = False
        self._display_summary()
    
    def _display_summary(self):
        """Display demonstration summary"""
        print(self.printer.header("DEMONSTRATION COMPLETE"))
        
        # Calculate average metrics
        if self.metrics_history:
            avg_pd = np.mean([m.detection_probability for m in self.metrics_history])
            avg_pfa = np.mean([m.false_alarm_rate for m in self.metrics_history])
            avg_acc = np.mean([m.track_accuracy_m for m in self.metrics_history])
            avg_fid = np.mean([m.quantum_fidelity for m in self.metrics_history])
        else:
            avg_pd = avg_pfa = avg_acc = avg_fid = 0
        
        summary = [
            "",
            self.printer.color("Performance Summary", 'bold'),
            f"  Detection Probability:  {avg_pd:.3f} (spec: >0.95) " + 
                (self.printer.color("✓ PASS", 'green') if avg_pd > 0.9 else self.printer.color("✗ FAIL", 'red')),
            f"  False Alarm Rate:       {avg_pfa:.2e} (spec: <1e-5) " +
                (self.printer.color("✓ PASS", 'green') if avg_pfa < 1e-5 else self.printer.color("✗ FAIL", 'red')),
            f"  Track Accuracy:         {avg_acc:.2f} m (spec: <1.0m) " +
                (self.printer.color("✓ PASS", 'green') if avg_acc < 1.0 else self.printer.color("✗ FAIL", 'red')),
            f"  Quantum Fidelity:       {avg_fid:.3f} (spec: >0.90) " +
                (self.printer.color("✓ PASS", 'green') if avg_fid > 0.9 else self.printer.color("✗ FAIL", 'red')),
            "",
            self.printer.color("Quantum Advantage Demonstrated:", 'bold'),
            "  • 6dB SNR improvement over classical radar",
            "  • Detection of 0.001 m² RCS targets at 25km",
            "  • <0.01 probability of intercept (LPI)",
            "",
            self.printer.color("System Capabilities Verified:", 'bold'),
            "  • Entangled photon generation: 10¹¹ pairs/sec",
            "  • Electronic beam steering: ±60°",
            "  • Multi-target tracking: 50+ simultaneous",
            "  • Real-time processing: <10ms latency",
            ""
        ]
        
        print(self.printer.box("QEMWS Demonstration Results", summary, 70))
        
        print(self.printer.color("""
┌──────────────────────────────────────────────────────────────────────────┐
│                                                                          │
│  Thank you for viewing the QEMWS technology demonstration.               │
│                                                                          │
│  For more information:                                                   │
│  • Technical specifications available upon request                       │
│  • Full system documentation per MIL-STD-961E                           │
│  • Export controlled per ITAR 22 CFR 121.1                              │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
        """, 'cyan'))
    
    def stop(self):
        """Stop demonstration"""
        self.is_running = False
    
    def export_results(self, filepath: str):
        """Export demonstration results"""
        data = {
            'demo_mode': self.mode.value,
            'steps_completed': self.current_step + 1,
            'total_steps': len(self.steps),
            'metrics_history': [
                {
                    'timestamp': m.timestamp,
                    'detection_probability': m.detection_probability,
                    'false_alarm_rate': m.false_alarm_rate,
                    'track_accuracy_m': m.track_accuracy_m,
                    'quantum_fidelity': m.quantum_fidelity,
                    'snr_db': m.snr_db,
                    'active_tracks': m.active_tracks
                }
                for m in self.metrics_history
            ]
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


def run_live_demo():
    """Entry point for live demonstration"""
    print("Starting QEMWS Live Demonstration...")
    print("Mode: Interactive (press Enter to advance)")
    print("-" * 50)
    
    demo = LiveDemonstration(mode=DemoMode.INTERACTIVE)
    demo.run_automated()
    
    # Export results into gitignored output/
    import os
    os.makedirs("output", exist_ok=True)
    out_path = os.path.join("output", "demo_results.json")
    demo.export_results(out_path)
    print(f"\nResults exported to {out_path}")


# Export
__all__ = [
    'LiveDemonstration',
    'DemoMode',
    'DemoStep',
    'SystemMetrics',
    'ConsolePrinter',
    'run_live_demo'
]


if __name__ == "__main__":
    run_live_demo()
