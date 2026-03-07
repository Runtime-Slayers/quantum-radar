"""
Threat Visualization
Visual threat indicators and overlays

Provides enhanced visualization for threat
highlighting and engagement zones.

Reference:
QEMWS Document: Threat assessment integration
with display systems.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum, auto
import logging

logger = logging.getLogger("QEMWS.Visualization.ThreatVisual")


class ThreatSeverity(Enum):
    """Threat severity levels for visualization"""
    LOW = auto()
    MODERATE = auto()
    HIGH = auto()
    CRITICAL = auto()
    IMMINENT = auto()


class AlertState(Enum):
    """Alert state indicators"""
    NORMAL = auto()
    ELEVATED = auto()
    HIGH = auto()
    SEVERE = auto()
    CRITICAL = auto()


@dataclass
class ThreatMarker:
    """
    Threat marker for display
    
    Enhanced symbology for threat tracks.
    """
    track_id: int
    position: np.ndarray
    velocity: np.ndarray
    threat_level: str
    severity: ThreatSeverity
    classification: str
    
    # Engagement data
    time_to_impact: Optional[float] = None
    closest_approach: Optional[float] = None
    engagement_zone: Optional[str] = None  # WEZ, MEZ, etc
    
    # Visual properties
    flash_rate: float = 0.0  # Hz, 0 = no flash
    icon_size: float = 1.0   # Relative size multiplier
    alert_ring: bool = False
    vector_length_s: float = 30.0  # Prediction vector length
    
    def get_color(self) -> str:
        """Get marker color based on severity"""
        colors = {
            ThreatSeverity.LOW: "#ffff00",      # Yellow
            ThreatSeverity.MODERATE: "#ffa500", # Orange
            ThreatSeverity.HIGH: "#ff6600",     # Dark orange
            ThreatSeverity.CRITICAL: "#ff0000", # Red
            ThreatSeverity.IMMINENT: "#ff00ff"  # Magenta (flashing)
        }
        return colors.get(self.severity, "#ff0000")
    
    def get_prediction_vector(self) -> np.ndarray:
        """Get predicted position"""
        return self.position + self.velocity * self.vector_length_s


@dataclass
class EngagementZone:
    """
    Weapon engagement zone visualization
    
    Shows effective engagement areas.
    """
    name: str
    center: np.ndarray
    min_range_m: float
    max_range_m: float
    min_altitude_m: float
    max_altitude_m: float
    azimuth_min: float = 0.0
    azimuth_max: float = 360.0
    
    # Display
    color: str = "#00ff00"
    opacity: float = 0.3
    border_color: str = "#ffffff"
    
    def contains(self, position: np.ndarray) -> bool:
        """Check if position is in engagement zone"""
        rel_pos = position - self.center
        range_m = np.linalg.norm(rel_pos[:2])
        altitude = position[2] if len(position) > 2 else 0
        azimuth = np.degrees(np.arctan2(rel_pos[1], rel_pos[0])) % 360
        
        return (
            self.min_range_m <= range_m <= self.max_range_m and
            self.min_altitude_m <= altitude <= self.max_altitude_m and
            self.azimuth_min <= azimuth <= self.azimuth_max
        )


class ThreatVisualization:
    """
    Threat Visualization Manager
    
    Manages enhanced display of threat information
    including engagement zones, prediction vectors,
    and alert indicators.
    
    Features:
    - Threat highlighting
    - Time-to-impact display
    - Engagement zone overlay
    - Alert state indication
    """
    
    def __init__(self):
        # Threat markers
        self._markers: Dict[int, ThreatMarker] = {}
        
        # Engagement zones
        self._zones: List[EngagementZone] = []
        
        # Alert state
        self._alert_state = AlertState.NORMAL
        
        # Protected assets
        self._protected_points: List[Dict[str, Any]] = []
        
        logger.info("Threat visualization initialized")
    
    def update_threat(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        threat_level: str,
        classification: str,
        time_to_impact: Optional[float] = None,
        closest_approach: Optional[float] = None
    ):
        """Update threat marker"""
        # Determine severity
        severity = self._calculate_severity(
            threat_level, time_to_impact, closest_approach
        )
        
        # Determine visual properties
        flash_rate = 0.0
        icon_size = 1.0
        alert_ring = False
        
        if severity == ThreatSeverity.IMMINENT:
            flash_rate = 2.0
            icon_size = 1.5
            alert_ring = True
        elif severity == ThreatSeverity.CRITICAL:
            flash_rate = 1.0
            icon_size = 1.3
            alert_ring = True
        elif severity == ThreatSeverity.HIGH:
            icon_size = 1.2
        
        # Check engagement zones
        engagement_zone = None
        for zone in self._zones:
            if zone.contains(position):
                engagement_zone = zone.name
                break
        
        marker = ThreatMarker(
            track_id=track_id,
            position=position,
            velocity=velocity,
            threat_level=threat_level,
            severity=severity,
            classification=classification,
            time_to_impact=time_to_impact,
            closest_approach=closest_approach,
            engagement_zone=engagement_zone,
            flash_rate=flash_rate,
            icon_size=icon_size,
            alert_ring=alert_ring
        )
        
        self._markers[track_id] = marker
        
        # Update alert state
        self._update_alert_state()
    
    def _calculate_severity(
        self,
        threat_level: str,
        tti: Optional[float],
        cpa: Optional[float]
    ) -> ThreatSeverity:
        """Calculate threat severity for visualization"""
        if threat_level == "CRITICAL":
            if tti is not None and tti < 30:
                return ThreatSeverity.IMMINENT
            return ThreatSeverity.CRITICAL
        
        if threat_level == "HOSTILE":
            if tti is not None and tti < 60:
                return ThreatSeverity.CRITICAL
            elif cpa is not None and cpa < 5000:
                return ThreatSeverity.HIGH
            return ThreatSeverity.MODERATE
        
        if threat_level == "SUSPECT":
            return ThreatSeverity.MODERATE
        
        return ThreatSeverity.LOW
    
    def _update_alert_state(self):
        """Update overall alert state"""
        severities = [m.severity for m in self._markers.values()]
        
        if not severities:
            self._alert_state = AlertState.NORMAL
            return
        
        max_severity = max(severities, key=lambda s: s.value)
        
        state_map = {
            ThreatSeverity.LOW: AlertState.NORMAL,
            ThreatSeverity.MODERATE: AlertState.ELEVATED,
            ThreatSeverity.HIGH: AlertState.HIGH,
            ThreatSeverity.CRITICAL: AlertState.SEVERE,
            ThreatSeverity.IMMINENT: AlertState.CRITICAL
        }
        
        self._alert_state = state_map.get(max_severity, AlertState.NORMAL)
    
    def remove_threat(self, track_id: int):
        """Remove threat marker"""
        if track_id in self._markers:
            del self._markers[track_id]
            self._update_alert_state()
    
    def add_engagement_zone(
        self,
        name: str,
        center: np.ndarray,
        min_range_m: float,
        max_range_m: float,
        min_altitude_m: float,
        max_altitude_m: float,
        color: str = "#00ff00"
    ):
        """Add engagement zone overlay"""
        zone = EngagementZone(
            name=name,
            center=center,
            min_range_m=min_range_m,
            max_range_m=max_range_m,
            min_altitude_m=min_altitude_m,
            max_altitude_m=max_altitude_m,
            color=color
        )
        self._zones.append(zone)
    
    def add_protected_point(
        self,
        position: np.ndarray,
        name: str,
        priority: int = 1
    ):
        """Add protected asset"""
        self._protected_points.append({
            'position': position,
            'name': name,
            'priority': priority
        })
    
    def get_threat_markers(self) -> List[ThreatMarker]:
        """Get all threat markers"""
        return list(self._markers.values())
    
    def get_critical_threats(self) -> List[ThreatMarker]:
        """Get critical and imminent threats"""
        return [
            m for m in self._markers.values()
            if m.severity in {ThreatSeverity.CRITICAL, ThreatSeverity.IMMINENT}
        ]
    
    def get_alert_state(self) -> AlertState:
        """Get current alert state"""
        return self._alert_state
    
    def get_alert_color(self) -> str:
        """Get color for current alert state"""
        colors = {
            AlertState.NORMAL: "#00ff00",
            AlertState.ELEVATED: "#ffff00",
            AlertState.HIGH: "#ffa500",
            AlertState.SEVERE: "#ff0000",
            AlertState.CRITICAL: "#ff00ff"
        }
        return colors.get(self._alert_state, "#ffffff")
    
    def get_threat_summary(self) -> Dict[str, Any]:
        """Get threat summary for display"""
        severity_counts = {}
        for sev in ThreatSeverity:
            severity_counts[sev.name] = sum(
                1 for m in self._markers.values()
                if m.severity == sev
            )
        
        # Find most urgent threat
        most_urgent = None
        min_tti = float('inf')
        for marker in self._markers.values():
            if marker.time_to_impact is not None and marker.time_to_impact < min_tti:
                min_tti = marker.time_to_impact
                most_urgent = marker
        
        return {
            'total_threats': len(self._markers),
            'by_severity': severity_counts,
            'alert_state': self._alert_state.name,
            'alert_color': self.get_alert_color(),
            'most_urgent_id': most_urgent.track_id if most_urgent else None,
            'min_tti': min_tti if min_tti < float('inf') else None,
            'engagement_zones': len(self._zones),
            'protected_points': len(self._protected_points)
        }
    
    def generate_alert_text(self) -> str:
        """Generate alert text for display"""
        lines = []
        
        lines.append(f"ALERT STATE: {self._alert_state.name}")
        lines.append(f"TOTAL THREATS: {len(self._markers)}")
        
        critical = self.get_critical_threats()
        if critical:
            lines.append("")
            lines.append("CRITICAL THREATS:")
            for marker in critical:
                tti_str = f"TTI: {marker.time_to_impact:.0f}s" if marker.time_to_impact else ""
                lines.append(f"  T{marker.track_id:04d} - {marker.classification} {tti_str}")
        
        return "\n".join(lines)
    
    def clear(self):
        """Clear all threat data"""
        self._markers.clear()
        self._alert_state = AlertState.NORMAL
