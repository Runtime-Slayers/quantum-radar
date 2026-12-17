"""
System Dashboard
Status display and monitoring dashboard

Provides real-time system status visualization
for QEMWS operator interface.

Reference:
QEMWS Document: Comprehensive system monitoring
for operational awareness.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum, auto
import logging
import time

logger = logging.getLogger("QEMWS.Visualization.Dashboard")

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False


class HealthStatus(Enum):
    """Component health status"""
    NOMINAL = auto()
    DEGRADED = auto()
    WARNING = auto()
    CRITICAL = auto()
    OFFLINE = auto()


@dataclass
class StatusPanel:
    """
    Status panel for dashboard
    
    Displays status of a system component.
    """
    name: str
    status: HealthStatus
    value: Optional[float] = None
    unit: str = ""
    min_value: float = 0.0
    max_value: float = 100.0
    warning_threshold: float = 70.0
    critical_threshold: float = 90.0
    
    # History
    history: List[float] = field(default_factory=list)
    history_times: List[float] = field(default_factory=list)
    max_history: int = 100
    
    def update(self, value: float, timestamp: Optional[float] = None):
        """Update panel value"""
        self.value = value
        
        # Update history
        if timestamp is None:
            timestamp = time.time()
        
        self.history.append(value)
        self.history_times.append(timestamp)
        
        if len(self.history) > self.max_history:
            self.history.pop(0)
            self.history_times.pop(0)
        
        # Update status
        self._update_status()
    
    def _update_status(self):
        """Update status based on value"""
        if self.value is None:
            self.status = HealthStatus.OFFLINE
        elif self.value >= self.critical_threshold:
            self.status = HealthStatus.CRITICAL
        elif self.value >= self.warning_threshold:
            self.status = HealthStatus.WARNING
        else:
            self.status = HealthStatus.NOMINAL
    
    def get_color(self) -> str:
        """Get status color"""
        colors = {
            HealthStatus.NOMINAL: "#00ff00",
            HealthStatus.DEGRADED: "#ffff00",
            HealthStatus.WARNING: "#ffa500",
            HealthStatus.CRITICAL: "#ff0000",
            HealthStatus.OFFLINE: "#808080"
        }
        return colors.get(self.status, "#ffffff")


class SystemDashboard:
    """
    QEMWS System Dashboard
    
    Provides comprehensive system monitoring
    visualization for operators.
    
    Panels:
    - Quantum subsystem status
    - Metamaterial antenna status
    - Tracking performance
    - Network connectivity
    - Environmental conditions
    """
    
    def __init__(self):
        # Status panels
        self._panels: Dict[str, StatusPanel] = {}
        
        # Initialize default panels
        self._init_default_panels()
        
        # Alert messages
        self._alerts: List[Dict[str, Any]] = []
        self._max_alerts = 50
        
        # System mode
        self._mode = "STANDBY"
        self._uptime_start = time.time()
        
        logger.info("System dashboard initialized")
    
    def _init_default_panels(self):
        """Initialize default status panels"""
        # Quantum subsystem
        self._panels['quantum_fidelity'] = StatusPanel(
            name="Quantum Fidelity",
            status=HealthStatus.NOMINAL,
            unit="%",
            max_value=100,
            warning_threshold=85,
            critical_threshold=70
        )
        
        self._panels['photon_rate'] = StatusPanel(
            name="Photon Pair Rate",
            status=HealthStatus.NOMINAL,
            unit="Mpairs/s",
            max_value=1000,
            warning_threshold=600,
            critical_threshold=300
        )
        
        self._panels['entanglement'] = StatusPanel(
            name="Entanglement Quality",
            status=HealthStatus.NOMINAL,
            unit="%",
            max_value=100,
            warning_threshold=80,
            critical_threshold=60
        )
        
        # Metamaterial antenna
        self._panels['beam_steering'] = StatusPanel(
            name="Beam Steering",
            status=HealthStatus.NOMINAL,
            unit="°",
            max_value=60,
            warning_threshold=50,
            critical_threshold=58
        )
        
        self._panels['sidelobe_level'] = StatusPanel(
            name="Sidelobe Level",
            status=HealthStatus.NOMINAL,
            unit="dB",
            min_value=-50,
            max_value=0,
            warning_threshold=-35,
            critical_threshold=-30
        )
        
        # Tracking
        self._panels['track_count'] = StatusPanel(
            name="Active Tracks",
            status=HealthStatus.NOMINAL,
            unit="",
            max_value=200,
            warning_threshold=150,
            critical_threshold=180
        )
        
        self._panels['processing_latency'] = StatusPanel(
            name="Processing Latency",
            status=HealthStatus.NOMINAL,
            unit="ms",
            max_value=100,
            warning_threshold=50,
            critical_threshold=80
        )
        
        # Network
        self._panels['network_nodes'] = StatusPanel(
            name="Network Nodes",
            status=HealthStatus.NOMINAL,
            unit="",
            max_value=20,
            warning_threshold=2,
            critical_threshold=1
        )
        
        self._panels['link16_health'] = StatusPanel(
            name="LINK-16 Health",
            status=HealthStatus.NOMINAL,
            unit="%",
            max_value=100,
            warning_threshold=80,
            critical_threshold=50
        )
        
        # System resources
        self._panels['cpu_usage'] = StatusPanel(
            name="CPU Usage",
            status=HealthStatus.NOMINAL,
            unit="%",
            max_value=100,
            warning_threshold=80,
            critical_threshold=95
        )
        
        self._panels['memory_usage'] = StatusPanel(
            name="Memory Usage",
            status=HealthStatus.NOMINAL,
            unit="%",
            max_value=100,
            warning_threshold=80,
            critical_threshold=95
        )
        
        self._panels['gpu_usage'] = StatusPanel(
            name="GPU Usage",
            status=HealthStatus.NOMINAL,
            unit="%",
            max_value=100,
            warning_threshold=85,
            critical_threshold=95
        )
    
    def update_panel(self, panel_name: str, value: float):
        """Update a status panel"""
        if panel_name in self._panels:
            self._panels[panel_name].update(value)
    
    def add_panel(self, panel: StatusPanel):
        """Add custom panel"""
        self._panels[panel.name.lower().replace(" ", "_")] = panel
    
    def add_alert(
        self,
        message: str,
        severity: str = "INFO",
        source: str = "SYSTEM"
    ):
        """Add alert message"""
        alert = {
            'timestamp': time.time(),
            'message': message,
            'severity': severity,
            'source': source
        }
        
        self._alerts.append(alert)
        if len(self._alerts) > self._max_alerts:
            self._alerts.pop(0)
        
        logger.info(f"ALERT [{severity}] {source}: {message}")
    
    def set_mode(self, mode: str):
        """Set system operating mode"""
        if mode != self._mode:
            self.add_alert(f"Mode change: {self._mode} -> {mode}", "INFO", "MODE")
            self._mode = mode
    
    def get_overall_health(self) -> HealthStatus:
        """Get overall system health"""
        statuses = [p.status for p in self._panels.values()]
        
        if any(s == HealthStatus.CRITICAL for s in statuses):
            return HealthStatus.CRITICAL
        if any(s == HealthStatus.WARNING for s in statuses):
            return HealthStatus.WARNING
        if any(s == HealthStatus.DEGRADED for s in statuses):
            return HealthStatus.DEGRADED
        if all(s == HealthStatus.NOMINAL for s in statuses):
            return HealthStatus.NOMINAL
        
        return HealthStatus.DEGRADED
    
    def get_uptime(self) -> float:
        """Get system uptime in seconds"""
        return time.time() - self._uptime_start
    
    def get_uptime_str(self) -> str:
        """Get formatted uptime string"""
        uptime = self.get_uptime()
        days = int(uptime // 86400)
        hours = int((uptime % 86400) // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)
        
        if days > 0:
            return f"{days}d {hours:02d}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    def render_text(self) -> str:
        """Render dashboard as text"""
        lines = []
        
        # Header
        health = self.get_overall_health()
        lines.append("=" * 70)
        lines.append(f"QEMWS SYSTEM DASHBOARD - {self._mode}")
        lines.append(f"Overall Status: {health.name} | Uptime: {self.get_uptime_str()}")
        lines.append("=" * 70)
        
        # Panels by category
        categories = {
            'Quantum': ['quantum_fidelity', 'photon_rate', 'entanglement'],
            'Antenna': ['beam_steering', 'sidelobe_level'],
            'Tracking': ['track_count', 'processing_latency'],
            'Network': ['network_nodes', 'link16_health'],
            'Resources': ['cpu_usage', 'memory_usage', 'gpu_usage']
        }
        
        for category, panel_names in categories.items():
            lines.append(f"\n{category}:")
            for name in panel_names:
                if name in self._panels:
                    panel = self._panels[name]
                    value_str = f"{panel.value:.1f}{panel.unit}" if panel.value is not None else "N/A"
                    status_indicator = {
                        HealthStatus.NOMINAL: "[OK]",
                        HealthStatus.DEGRADED: "[!]",
                        HealthStatus.WARNING: "[!!]",
                        HealthStatus.CRITICAL: "[!!!]",
                        HealthStatus.OFFLINE: "[OFF]"
                    }.get(panel.status, "[?]")
                    
                    lines.append(f"  {panel.name:<25} {value_str:>10} {status_indicator}")
        
        # Recent alerts
        lines.append("\n" + "-" * 70)
        lines.append("RECENT ALERTS:")
        for alert in self._alerts[-5:]:
            ts = time.strftime("%H:%M:%S", time.localtime(alert['timestamp']))
            lines.append(f"  [{ts}] [{alert['severity']}] {alert['message']}")
        
        lines.append("=" * 70)
        
        return "\n".join(lines)
    
    def render_plotly(self) -> 'go.Figure':
        """Render dashboard using Plotly"""
        if not PLOTLY_AVAILABLE:
            raise RuntimeError("Plotly not available")
        
        # Create figure with subplots
        fig = make_subplots(
            rows=3, cols=4,
            subplot_titles=[p.name for p in list(self._panels.values())[:12]],
            specs=[[{"type": "indicator"}] * 4] * 3
        )
        
        row, col = 1, 1
        for name, panel in list(self._panels.items())[:12]:
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=panel.value if panel.value is not None else 0,
                    title={'text': panel.name},
                    gauge={
                        'axis': {'range': [panel.min_value, panel.max_value]},
                        'bar': {'color': panel.get_color()},
                        'steps': [
                            {'range': [panel.min_value, panel.warning_threshold], 'color': "#004400"},
                            {'range': [panel.warning_threshold, panel.critical_threshold], 'color': "#444400"},
                            {'range': [panel.critical_threshold, panel.max_value], 'color': "#440000"}
                        ]
                    }
                ),
                row=row, col=col
            )
            
            col += 1
            if col > 4:
                col = 1
                row += 1
        
        fig.update_layout(
            title=f"QEMWS System Dashboard - {self._mode}",
            height=800,
            paper_bgcolor='#1a1a2e',
            font=dict(color='white')
        )
        
        return fig
    
    def get_status_dict(self) -> Dict[str, Any]:
        """Get status as dictionary"""
        panels_dict = {}
        for name, panel in self._panels.items():
            panels_dict[name] = {
                'name': panel.name,
                'value': panel.value,
                'unit': panel.unit,
                'status': panel.status.name,
                'color': panel.get_color()
            }
        
        return {
            'mode': self._mode,
            'overall_health': self.get_overall_health().name,
            'uptime': self.get_uptime_str(),
            'track_count': self._panels['track_count'].value if 'track_count' in self._panels else 0,
            'processing_latency': self._panels['processing_latency'].value if 'processing_latency' in self._panels else 0.0,
            'panels': panels_dict,
            'alerts': self._alerts[-10:]
        }
    
    def update_from_system(self, system_stats: Dict[str, Any]):
        """Update dashboard from system statistics"""
        # Map common statistics to panels
        mappings = {
            'track_count': 'track_count',
            'processing_time_ms': 'processing_latency',
            'quantum_fidelity': 'quantum_fidelity',
            'entanglement_quality': 'entanglement'
        }
        
        for stat_key, panel_key in mappings.items():
            if stat_key in system_stats and panel_key in self._panels:
                self.update_panel(panel_key, system_stats[stat_key])
