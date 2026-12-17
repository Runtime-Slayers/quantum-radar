"""
3D Display Renderer
Holographic-style 3D visualization for QEMWS

Provides immersive 3D display of tracking data
using multiple rendering backends.

Reference:
QEMWS Document: Digital holographic reconstruction
for enhanced target visualization.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum, auto
import logging

logger = logging.getLogger("QEMWS.Visualization.Display3D")

# Try to import visualization libraries
try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    logger.warning("Plotly not available")

try:
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    logger.warning("Matplotlib not available")


class RenderBackend(Enum):
    """Rendering backend"""
    PLOTLY = auto()
    MATPLOTLIB = auto()
    VTK = auto()
    CONSOLE = auto()


class ColorScheme(Enum):
    """Display color schemes"""
    TACTICAL = auto()      # Military green/amber
    DARK = auto()          # Dark mode
    LIGHT = auto()         # Light mode
    THREAT_FOCUS = auto()  # Threat highlighting


@dataclass
class DisplayConfig:
    """3D display configuration"""
    # Display settings
    width: int = 1200
    height: int = 800
    backend: RenderBackend = RenderBackend.PLOTLY
    color_scheme: ColorScheme = ColorScheme.TACTICAL
    
    # View settings
    range_km: float = 50.0
    center: np.ndarray = field(default_factory=lambda: np.zeros(3))
    elevation_deg: float = 30.0
    azimuth_deg: float = 45.0
    
    # Features
    show_grid: bool = True
    show_range_rings: bool = True
    show_labels: bool = True
    show_trails: bool = True
    trail_length: int = 50
    
    # Performance
    max_tracks: int = 200
    update_rate_hz: float = 10.0


@dataclass
class TrackData:
    """Track data for display"""
    id: int
    position: np.ndarray
    velocity: np.ndarray
    classification: str
    threat_level: str
    label: str
    trail: List[np.ndarray] = field(default_factory=list)


class Display3D:
    """
    3D Display Renderer
    
    Provides holographic-style 3D visualization of
    QEMWS tracking data and system status.
    
    Features:
    - Real-time track display
    - Track trails/history
    - Threat highlighting
    - Coverage visualization
    - Interactive view control
    """
    
    def __init__(self, config: Optional[DisplayConfig] = None):
        self.config = config or DisplayConfig()
        
        # Track database
        self._tracks: Dict[int, TrackData] = {}
        
        # Coverage volumes
        self._coverage_volumes: List[Dict[str, Any]] = []
        
        # Reference points
        self._reference_points: List[Dict[str, Any]] = []
        
        # Color mapping
        self._setup_colors()
        
        # Figure reference
        self._figure = None
        
        self._initialized = True
        logger.info(f"3D display initialized: {self.config.backend.name}")
    
    @property
    def tracks(self) -> Dict[int, TrackData]:
        return self._tracks
    
    def _setup_colors(self):
        """Setup color scheme"""
        if self.config.color_scheme == ColorScheme.TACTICAL:
            self._colors = {
                'background': '#1a1a2e',
                'grid': '#3d3d5c',
                'friendly': '#00ff00',
                'neutral': '#ffff00',
                'suspect': '#ffa500',
                'hostile': '#ff0000',
                'critical': '#ff00ff',
                'unknown': '#808080',
                'trail': '#404040',
                'range_ring': '#2a2a4a',
                'label': '#cccccc'
            }
        elif self.config.color_scheme == ColorScheme.DARK:
            self._colors = {
                'background': '#000000',
                'grid': '#333333',
                'friendly': '#00ff00',
                'neutral': '#ffff00',
                'suspect': '#ffa500',
                'hostile': '#ff0000',
                'critical': '#ff00ff',
                'unknown': '#808080',
                'trail': '#333333',
                'range_ring': '#222222',
                'label': '#ffffff'
            }
        else:
            self._colors = {
                'background': '#ffffff',
                'grid': '#cccccc',
                'friendly': '#00aa00',
                'neutral': '#dddd00',
                'suspect': '#dd8800',
                'hostile': '#dd0000',
                'critical': '#aa00aa',
                'unknown': '#666666',
                'trail': '#dddddd',
                'range_ring': '#eeeeee',
                'label': '#000000'
            }
    
    def update_tracks(self, tracks: List[Dict[str, Any]]):
        """
        Update track display data
        
        Args:
            tracks: List of track dicts with:
                - id: Track ID
                - position: [x, y, z] in meters
                - velocity: [vx, vy, vz] in m/s
                - classification: String
                - threat_level: FRIENDLY/HOSTILE/etc
        """
        for track_data in tracks:
            track_id = track_data.get('id')
            if track_id is None:
                continue
            
            pos = np.array(track_data.get('position', [0, 0, 0]))
            vel = np.array(track_data.get('velocity', [0, 0, 0]))
            
            if track_id in self._tracks:
                # Update existing track
                existing = self._tracks[track_id]
                existing.position = pos
                existing.velocity = vel
                existing.classification = track_data.get('classification', 'UNKNOWN')
                existing.threat_level = track_data.get('threat_level', 'UNKNOWN')
                
                # Update trail
                existing.trail.append(pos.copy())
                if len(existing.trail) > self.config.trail_length:
                    existing.trail.pop(0)
            else:
                # Create new track
                self._tracks[track_id] = TrackData(
                    id=track_id,
                    position=pos,
                    velocity=vel,
                    classification=track_data.get('classification', 'UNKNOWN'),
                    threat_level=track_data.get('threat_level', 'UNKNOWN'),
                    label=f"T{track_id}",
                    trail=[pos.copy()]
                )
    
    def remove_track(self, track_id: int):
        """Remove track from display"""
        if track_id in self._tracks:
            del self._tracks[track_id]
    
    def add_coverage_volume(
        self,
        center: np.ndarray,
        range_m: float,
        azimuth_range: Tuple[float, float] = (0, 360),
        elevation_range: Tuple[float, float] = (-10, 90),
        label: str = "Coverage"
    ):
        """Add coverage volume visualization"""
        self._coverage_volumes.append({
            'center': center,
            'range': range_m,
            'azimuth': azimuth_range,
            'elevation': elevation_range,
            'label': label
        })
    
    def add_reference_point(
        self,
        position: np.ndarray,
        label: str,
        symbol: str = "diamond"
    ):
        """Add reference point marker"""
        self._reference_points.append({
            'position': position,
            'label': label,
            'symbol': symbol
        })
    
    def _get_track_color(self, threat_level: str) -> str:
        """Get color for threat level"""
        threat_colors = {
            'FRIENDLY': self._colors['friendly'],
            'NEUTRAL': self._colors['neutral'],
            'SUSPECT': self._colors['suspect'],
            'HOSTILE': self._colors['hostile'],
            'CRITICAL': self._colors['critical'],
            'UNKNOWN': self._colors['unknown']
        }
        return threat_colors.get(threat_level.upper(), self._colors['unknown'])
    
    def render_plotly(self) -> 'go.Figure':
        """Render using Plotly"""
        if not PLOTLY_AVAILABLE:
            raise RuntimeError("Plotly not available")
        
        fig = go.Figure()
        
        range_m = self.config.range_km * 1000
        
        # Add range rings
        if self.config.show_range_rings:
            for r in [10000, 20000, 30000, 40000, 50000]:
                if r <= range_m:
                    theta = np.linspace(0, 2*np.pi, 100)
                    x = r * np.cos(theta) / 1000
                    y = r * np.sin(theta) / 1000
                    z = np.zeros_like(theta)
                    fig.add_trace(go.Scatter3d(
                        x=x, y=y, z=z,
                        mode='lines',
                        line=dict(color=self._colors['range_ring'], width=1),
                        name=f'{r//1000}km',
                        showlegend=False
                    ))
        
        # Add tracks
        for track_id, track in self._tracks.items():
            pos_km = track.position / 1000
            color = self._get_track_color(track.threat_level)
            
            # Track marker
            fig.add_trace(go.Scatter3d(
                x=[pos_km[0]],
                y=[pos_km[1]],
                z=[pos_km[2]],
                mode='markers+text' if self.config.show_labels else 'markers',
                marker=dict(
                    size=8,
                    color=color,
                    symbol='diamond'
                ),
                text=[track.label] if self.config.show_labels else None,
                textposition='top center',
                textfont=dict(color=self._colors['label']),
                name=f"T{track_id}",
                showlegend=False,
                hovertext=f"ID: {track_id}<br>"
                         f"Class: {track.classification}<br>"
                         f"Threat: {track.threat_level}<br>"
                         f"Alt: {pos_km[2]:.1f}km"
            ))
            
            # Velocity vector
            vel_scale = 10  # seconds
            end_km = pos_km + track.velocity * vel_scale / 1000
            fig.add_trace(go.Scatter3d(
                x=[pos_km[0], end_km[0]],
                y=[pos_km[1], end_km[1]],
                z=[pos_km[2], end_km[2]],
                mode='lines',
                line=dict(color=color, width=2),
                showlegend=False
            ))
            
            # Trail
            if self.config.show_trails and len(track.trail) > 1:
                trail_km = np.array(track.trail) / 1000
                fig.add_trace(go.Scatter3d(
                    x=trail_km[:, 0],
                    y=trail_km[:, 1],
                    z=trail_km[:, 2],
                    mode='lines',
                    line=dict(color=self._colors['trail'], width=1),
                    showlegend=False
                ))
        
        # Add reference points
        for ref in self._reference_points:
            pos_km = ref['position'] / 1000
            fig.add_trace(go.Scatter3d(
                x=[pos_km[0]],
                y=[pos_km[1]],
                z=[pos_km[2]],
                mode='markers+text',
                marker=dict(size=10, color='white', symbol='diamond'),
                text=[ref['label']],
                textposition='bottom center',
                showlegend=False
            ))
        
        # Layout
        fig.update_layout(
            title="QEMWS 3D Track Display",
            scene=dict(
                xaxis=dict(
                    title='East (km)',
                    range=[-self.config.range_km, self.config.range_km],
                    backgroundcolor=self._colors['background'],
                    gridcolor=self._colors['grid']
                ),
                yaxis=dict(
                    title='North (km)',
                    range=[-self.config.range_km, self.config.range_km],
                    backgroundcolor=self._colors['background'],
                    gridcolor=self._colors['grid']
                ),
                zaxis=dict(
                    title='Altitude (km)',
                    range=[0, self.config.range_km],
                    backgroundcolor=self._colors['background'],
                    gridcolor=self._colors['grid']
                ),
                bgcolor=self._colors['background'],
                camera=dict(
                    eye=dict(x=1.5, y=1.5, z=1.0)
                )
            ),
            paper_bgcolor=self._colors['background'],
            plot_bgcolor=self._colors['background'],
            font=dict(color=self._colors['label']),
            width=self.config.width,
            height=self.config.height
        )
        
        self._figure = fig
        return fig
    
    def render_matplotlib(self) -> plt.Figure:
        """Render using Matplotlib"""
        if not MATPLOTLIB_AVAILABLE:
            raise RuntimeError("Matplotlib not available")
        
        fig = plt.figure(figsize=(12, 8))
        ax = fig.add_subplot(111, projection='3d')
        
        range_km = self.config.range_km
        
        # Add tracks
        for track_id, track in self._tracks.items():
            pos_km = track.position / 1000
            color = self._get_track_color(track.threat_level)
            
            ax.scatter(
                pos_km[0], pos_km[1], pos_km[2],
                c=color, marker='D', s=50
            )
            
            if self.config.show_labels:
                ax.text(
                    pos_km[0], pos_km[1], pos_km[2],
                    f" T{track_id}",
                    color=self._colors['label']
                )
        
        ax.set_xlim(-range_km, range_km)
        ax.set_ylim(-range_km, range_km)
        ax.set_zlim(0, range_km)
        
        ax.set_xlabel('East (km)')
        ax.set_ylabel('North (km)')
        ax.set_zlabel('Altitude (km)')
        ax.set_title('QEMWS 3D Track Display')
        
        self._figure = fig
        return fig
    
    def render(self):
        """Render display with configured backend"""
        if self.config.backend == RenderBackend.PLOTLY:
            return self.render_plotly()
        elif self.config.backend == RenderBackend.MATPLOTLIB:
            return self.render_matplotlib()
        else:
            return self._render_console()
    
    def _render_console(self) -> str:
        """Console-based rendering"""
        lines = ["=" * 60]
        lines.append("QEMWS TRACK DISPLAY")
        lines.append("=" * 60)
        
        for track_id, track in self._tracks.items():
            pos = track.position / 1000
            lines.append(
                f"T{track_id:04d} | "
                f"Pos: ({pos[0]:7.1f}, {pos[1]:7.1f}, {pos[2]:6.1f}) km | "
                f"{track.threat_level:8s} | {track.classification}"
            )
        
        lines.append("=" * 60)
        lines.append(f"Total tracks: {len(self._tracks)}")
        
        output = "\n".join(lines)
        print(output)
        return output
    
    def show(self):
        """Show the rendered display"""
        if self._figure is None:
            self.render()
        
        if self.config.backend == RenderBackend.PLOTLY and PLOTLY_AVAILABLE:
            self._figure.show()
        elif self.config.backend == RenderBackend.MATPLOTLIB and MATPLOTLIB_AVAILABLE:
            plt.show()
    
    def save(self, filename: str):
        """Save display to file"""
        if self._figure is None:
            self.render()
        
        if self.config.backend == RenderBackend.PLOTLY and PLOTLY_AVAILABLE:
            self._figure.write_html(filename)
        elif self.config.backend == RenderBackend.MATPLOTLIB and MATPLOTLIB_AVAILABLE:
            self._figure.savefig(filename)
        
        logger.info(f"Display saved to {filename}")
    
    def get_track_count(self) -> int:
        """Get number of displayed tracks"""
        return len(self._tracks)
    
    def clear(self):
        """Clear all tracks"""
        self._tracks.clear()
        self._figure = None
