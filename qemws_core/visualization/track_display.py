"""
Track Display Components
2D and symbol-based track display elements

Provides tactical display symbology and
track labeling for QEMWS visualization.

Reference:
MIL-STD-2525D Common Warfighting Symbology
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum, auto
import logging

logger = logging.getLogger("QEMWS.Visualization.TrackDisplay")


class SymbolSet(Enum):
    """Symbol set standards"""
    MIL_STD_2525 = auto()   # Military standard
    NATO_APP6 = auto()       # NATO symbology
    CUSTOM = auto()          # Custom symbols


class Affiliation(Enum):
    """Track affiliation"""
    UNKNOWN = 'U'
    FRIEND = 'F'
    NEUTRAL = 'N'
    HOSTILE = 'H'
    SUSPECT = 'S'
    ASSUMED_FRIEND = 'A'
    JOKER = 'J'       # Friendly acting hostile (training)
    FAKER = 'K'       # Hostile acting friendly (training)


class Dimension(Enum):
    """Operational dimension"""
    AIR = 'A'
    SURFACE = 'G'     # Ground
    SEA_SURFACE = 'S'
    SUBSURFACE = 'U'
    SPACE = 'P'


@dataclass
class TrackSymbol:
    """
    Tactical track symbol
    
    Based on MIL-STD-2525 symbology.
    """
    affiliation: Affiliation
    dimension: Dimension
    
    # Symbol modifiers
    echelon: Optional[str] = None
    mobility: Optional[str] = None
    
    # Display properties
    fill_color: str = "#808080"
    frame_color: str = "#000000"
    size: int = 24
    rotation: float = 0.0
    
    def get_shape(self) -> str:
        """Get basic shape based on affiliation"""
        shapes = {
            Affiliation.UNKNOWN: "quatrefoil",
            Affiliation.FRIEND: "rectangle",
            Affiliation.NEUTRAL: "square",
            Affiliation.HOSTILE: "diamond",
            Affiliation.SUSPECT: "diamond",
            Affiliation.ASSUMED_FRIEND: "rectangle"
        }
        return shapes.get(self.affiliation, "circle")
    
    def get_colors(self) -> Tuple[str, str]:
        """Get fill and frame colors"""
        affiliation_colors = {
            Affiliation.UNKNOWN: ("#ffff00", "#000000"),   # Yellow
            Affiliation.FRIEND: ("#00ff00", "#000000"),    # Blue (using green)
            Affiliation.NEUTRAL: ("#00ff00", "#000000"),   # Green
            Affiliation.HOSTILE: ("#ff0000", "#000000"),   # Red
            Affiliation.SUSPECT: ("#ff0000", "#ffff00"),   # Red/Yellow
            Affiliation.ASSUMED_FRIEND: ("#00ffff", "#000000")
        }
        return affiliation_colors.get(self.affiliation, ("#808080", "#000000"))
    
    def to_svg(self) -> str:
        """Generate SVG representation"""
        shape = self.get_shape()
        fill, stroke = self.get_colors()
        
        if shape == "rectangle":
            svg = f'''<svg width="{self.size}" height="{self.size}">
                <rect x="2" y="6" width="{self.size-4}" height="{self.size-12}" 
                      fill="{fill}" stroke="{stroke}" stroke-width="2"/>
            </svg>'''
        elif shape == "diamond":
            mid = self.size // 2
            svg = f'''<svg width="{self.size}" height="{self.size}">
                <polygon points="{mid},2 {self.size-2},{mid} {mid},{self.size-2} 2,{mid}"
                         fill="{fill}" stroke="{stroke}" stroke-width="2"/>
            </svg>'''
        elif shape == "square":
            svg = f'''<svg width="{self.size}" height="{self.size}">
                <rect x="2" y="2" width="{self.size-4}" height="{self.size-4}"
                      fill="{fill}" stroke="{stroke}" stroke-width="2"/>
            </svg>'''
        else:  # quatrefoil/circle
            mid = self.size // 2
            r = mid - 2
            svg = f'''<svg width="{self.size}" height="{self.size}">
                <circle cx="{mid}" cy="{mid}" r="{r}"
                        fill="{fill}" stroke="{stroke}" stroke-width="2"/>
            </svg>'''
        
        return svg


@dataclass
class TrackLabel:
    """
    Track label configuration
    
    Defines what information appears in track labels.
    """
    # Label content
    show_id: bool = True
    show_callsign: bool = True
    show_altitude: bool = True
    show_speed: bool = True
    show_heading: bool = True
    show_classification: bool = True
    
    # Label format
    id_format: str = "T{id:04d}"
    altitude_units: str = "FL"  # FL, ft, m
    speed_units: str = "kts"    # kts, mph, m/s
    
    # Display settings
    font_size: int = 10
    font_color: str = "#ffffff"
    background_color: str = "#000000"
    background_opacity: float = 0.7
    position: str = "right"  # right, left, top, bottom
    
    def format_label(
        self,
        track_id: int,
        callsign: Optional[str] = None,
        altitude_m: Optional[float] = None,
        speed_m_s: Optional[float] = None,
        heading_deg: Optional[float] = None,
        classification: Optional[str] = None
    ) -> List[str]:
        """Format track label lines"""
        lines = []
        
        if self.show_id:
            lines.append(self.id_format.format(id=track_id))
        
        if self.show_callsign and callsign:
            lines.append(callsign)
        
        if self.show_altitude and altitude_m is not None:
            if self.altitude_units == "FL":
                alt_val = altitude_m / 30.48  # Convert to flight level
                lines.append(f"FL{int(alt_val):03d}")
            elif self.altitude_units == "ft":
                alt_val = altitude_m * 3.281
                lines.append(f"{int(alt_val):,}ft")
            else:
                lines.append(f"{int(altitude_m)}m")
        
        if self.show_speed and speed_m_s is not None:
            if self.speed_units == "kts":
                speed_val = speed_m_s * 1.944
                lines.append(f"{int(speed_val)}kts")
            elif self.speed_units == "mph":
                speed_val = speed_m_s * 2.237
                lines.append(f"{int(speed_val)}mph")
            else:
                lines.append(f"{int(speed_m_s)}m/s")
        
        if self.show_heading and heading_deg is not None:
            lines.append(f"{int(heading_deg):03d}°")
        
        if self.show_classification and classification:
            lines.append(classification)
        
        return lines


class TrackDisplay:
    """
    2D Track Display Manager
    
    Manages display of multiple tracks with
    tactical symbology and labeling.
    """
    
    def __init__(
        self,
        symbol_set: SymbolSet = SymbolSet.MIL_STD_2525,
        label_config: Optional[TrackLabel] = None
    ):
        self.symbol_set = symbol_set
        self.label_config = label_config or TrackLabel()
        
        # Track display data
        self._tracks: Dict[int, Dict[str, Any]] = {}
        
        # Display settings
        self._center = np.zeros(2)
        self._scale = 1.0  # km per pixel
        self._rotation = 0.0  # Display rotation
        
        logger.info("Track display initialized")
    
    def update_track(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        affiliation: Affiliation,
        dimension: Dimension = Dimension.AIR,
        callsign: Optional[str] = None,
        classification: Optional[str] = None
    ):
        """Update or add track to display"""
        # Calculate derived values
        speed = np.linalg.norm(velocity)
        heading = np.degrees(np.arctan2(velocity[1], velocity[0])) % 360
        altitude = position[2] if len(position) > 2 else 0
        
        # Create symbol
        symbol = TrackSymbol(
            affiliation=affiliation,
            dimension=dimension,
            rotation=heading
        )
        
        # Format label
        label_lines = self.label_config.format_label(
            track_id=track_id,
            callsign=callsign,
            altitude_m=altitude,
            speed_m_s=speed,
            heading_deg=heading,
            classification=classification
        )
        
        self._tracks[track_id] = {
            'position': position,
            'velocity': velocity,
            'speed': speed,
            'heading': heading,
            'altitude': altitude,
            'affiliation': affiliation,
            'dimension': dimension,
            'symbol': symbol,
            'label': label_lines,
            'callsign': callsign,
            'classification': classification
        }
    
    def remove_track(self, track_id: int):
        """Remove track from display"""
        if track_id in self._tracks:
            del self._tracks[track_id]
    
    def get_track_data(self, track_id: int) -> Optional[Dict[str, Any]]:
        """Get track display data"""
        return self._tracks.get(track_id)
    
    def get_all_tracks(self) -> Dict[int, Dict[str, Any]]:
        """Get all track display data"""
        return self._tracks.copy()
    
    def set_view(
        self,
        center: np.ndarray,
        scale: float,
        rotation: float = 0.0
    ):
        """Set display view parameters"""
        self._center = center[:2]
        self._scale = scale
        self._rotation = rotation
    
    def world_to_screen(self, world_pos: np.ndarray) -> np.ndarray:
        """Convert world coordinates to screen coordinates"""
        # Translate
        pos = world_pos[:2] - self._center
        
        # Rotate
        if self._rotation != 0:
            c, s = np.cos(np.radians(self._rotation)), np.sin(np.radians(self._rotation))
            pos = np.array([
                c * pos[0] - s * pos[1],
                s * pos[0] + c * pos[1]
            ])
        
        # Scale
        screen_pos = pos / (self._scale * 1000)  # Convert km to pixels
        
        return screen_pos
    
    def get_tracks_by_affiliation(
        self,
        affiliation: Affiliation
    ) -> List[Dict[str, Any]]:
        """Get tracks filtered by affiliation"""
        return [
            t for t in self._tracks.values()
            if t['affiliation'] == affiliation
        ]
    
    def get_hostile_tracks(self) -> List[Dict[str, Any]]:
        """Get hostile and suspect tracks"""
        return [
            t for t in self._tracks.values()
            if t['affiliation'] in {Affiliation.HOSTILE, Affiliation.SUSPECT}
        ]
    
    def get_friendly_tracks(self) -> List[Dict[str, Any]]:
        """Get friendly tracks"""
        return [
            t for t in self._tracks.values()
            if t['affiliation'] in {Affiliation.FRIEND, Affiliation.ASSUMED_FRIEND}
        ]
    
    def export_track_table(self) -> str:
        """Export track data as formatted table"""
        lines = [
            "=" * 80,
            f"{'ID':>6} {'CALLSIGN':<10} {'AFF':>4} {'POS (km)':>24} "
            f"{'ALT':>8} {'SPD':>6} {'HDG':>4}",
            "=" * 80
        ]
        
        for track_id, track in sorted(self._tracks.items()):
            pos = track['position'] / 1000
            pos_str = f"({pos[0]:7.1f}, {pos[1]:7.1f})"
            alt = track['altitude'] / 1000
            spd = track['speed'] * 1.944  # Convert to knots
            hdg = track['heading']
            aff = track['affiliation'].value
            call = track.get('callsign', '')[:10] if track.get('callsign') else ''
            
            lines.append(
                f"T{track_id:04d} {call:<10} {aff:>4} {pos_str:>24} "
                f"{alt:7.1f}k {spd:5.0f}kt {hdg:3.0f}°"
            )
        
        lines.append("=" * 80)
        lines.append(f"Total: {len(self._tracks)} tracks")
        
        return "\n".join(lines)
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get display statistics"""
        aff_counts = {}
        for aff in Affiliation:
            aff_counts[aff.name] = sum(
                1 for t in self._tracks.values()
                if t['affiliation'] == aff
            )
        
        dim_counts = {}
        for dim in Dimension:
            dim_counts[dim.name] = sum(
                1 for t in self._tracks.values()
                if t['dimension'] == dim
            )
        
        return {
            'total_tracks': len(self._tracks),
            'by_affiliation': aff_counts,
            'by_dimension': dim_counts
        }
