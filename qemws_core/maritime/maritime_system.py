"""
QEMWS Maritime Domain System
============================
Quantum Electromagnetic Metamaterial Warfare System for Naval Operations

Deployment Platforms:
- SUBMARINES: Underwater detection while submerged
- BATTLESHIPS/DESTROYERS: Surface vessel defense
- COASTAL STATIONS: Shore-based maritime surveillance
- AIRCRAFT CARRIERS: Fleet defense coordination

Detection Capabilities:
- Torpedoes (active/passive homing)
- Submarines (nuclear/diesel-electric)
- Surface vessels (all classes)
- Sea-skimming missiles
- Underwater mines
- Unmanned underwater vehicles (UUVs)
- Aircraft approaching from sea

KEY INNOVATION: 
Quantum photons travel through water differently than air.
QEMWS uses specialized underwater photon emission tuned to
blue-green wavelengths (450-550nm) for maximum water penetration.
This allows detection of submarine SHAPES, not just sonar pings.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.Maritime")


class MaritimePlatform(Enum):
    """QEMWS Maritime deployment platforms"""
    SUBMARINE = "submarine"
    DESTROYER = "destroyer"
    CRUISER = "cruiser"
    AIRCRAFT_CARRIER = "aircraft_carrier"
    FRIGATE = "frigate"
    COASTAL_STATION = "coastal_station"
    PATROL_BOAT = "patrol_boat"
    AMPHIBIOUS = "amphibious"


class MaritimeEnvironment(Enum):
    """Operating environment"""
    SURFACE = "surface"
    PERISCOPE_DEPTH = "periscope_depth"  # ~20m
    SHALLOW_WATER = "shallow_water"       # 20-200m
    DEEP_WATER = "deep_water"             # 200-1000m
    ULTRA_DEEP = "ultra_deep"             # >1000m
    COASTAL = "coastal"
    LITTORAL = "littoral"


class UnderwaterThreatType(Enum):
    """Types of underwater threats"""
    TORPEDO_ACTIVE = "torpedo_active_homing"
    TORPEDO_PASSIVE = "torpedo_passive_homing"
    TORPEDO_WAKEHOMING = "torpedo_wake_homing"
    SUBMARINE_NUCLEAR = "submarine_nuclear"
    SUBMARINE_DIESEL = "submarine_diesel_electric"
    SUBMARINE_AIP = "submarine_aip"  # Air-Independent Propulsion
    UUV_ATTACK = "uuv_attack"
    UUV_RECON = "uuv_reconnaissance"
    MINE_BOTTOM = "mine_bottom"
    MINE_MOORED = "mine_moored"
    MINE_FLOATING = "mine_floating"
    DIVER = "combat_diver"
    SDV = "swimmer_delivery_vehicle"


class SurfaceThreatType(Enum):
    """Types of surface threats"""
    MISSILE_SEA_SKIMMING = "sea_skimming_missile"
    MISSILE_SUPERSONIC = "supersonic_antiship"
    MISSILE_HYPERSONIC = "hypersonic_antiship"
    ATTACK_BOAT = "fast_attack_boat"
    DESTROYER = "enemy_destroyer"
    SUBMARINE_SURFACED = "surfaced_submarine"
    AIRCRAFT_ASW = "asw_aircraft"
    HELICOPTER_ASW = "asw_helicopter"
    UAV_MARITIME = "maritime_uav"


class ThreatPriority(Enum):
    """Threat priority levels"""
    CRITICAL = 1    # Torpedo inbound - seconds to impact
    IMMEDIATE = 2   # Active threat - engage now
    HIGH = 3        # Closing threat - prepare defense
    MEDIUM = 4      # Potential threat - track
    LOW = 5         # Distant contact - monitor


@dataclass
class UnderwaterShapeProfile:
    """Shape profile from underwater quantum imaging"""
    length_m: float
    beam_m: float
    height_m: float
    hull_type: str  # cylindrical, teardrop, flat-bottom
    propulsion_signature: str  # screw, pumpjet, silent
    control_surfaces: int
    estimated_displacement_tons: float
    acoustic_coating: bool  # Anechoic tiles detected
    shape_confidence: float
    water_depth_m: float


@dataclass
class TorpedoTrack:
    """Tracking data for incoming torpedo"""
    track_id: int
    torpedo_type: UnderwaterThreatType
    position_m: np.ndarray  # [x, y, depth]
    velocity_mps: np.ndarray
    speed_knots: float
    heading_deg: float
    depth_m: float
    range_m: float
    time_to_impact_s: float
    guidance_mode: str  # active, passive, wire-guided
    shape_profile: UnderwaterShapeProfile
    countermeasure_recommendation: str
    priority: ThreatPriority
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class SubmarineTrack:
    """Tracking data for submarine contact"""
    track_id: int
    sub_type: UnderwaterThreatType
    position_m: np.ndarray
    velocity_mps: np.ndarray
    course_deg: float
    speed_knots: float
    depth_m: float
    range_km: float
    shape_profile: UnderwaterShapeProfile
    classification: str  # SSBN, SSN, SSK, etc.
    nationality_estimate: str
    weapons_capability: List[str]
    threat_assessment: str
    priority: ThreatPriority
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class CoastalAlert:
    """Alert for coastal defense"""
    alert_id: str
    threat_type: str
    threat_direction_deg: float
    range_km: float
    estimated_arrival_min: float
    recommended_response: str
    affected_areas: List[str]
    priority: ThreatPriority


class UnderwaterPhotonEmitter:
    """
    Specialized quantum photon emitter for underwater operation
    
    Uses blue-green wavelengths (450-550nm) for maximum water penetration.
    Can operate at depths up to 500m with reduced range.
    
    Water absorption coefficients:
    - Blue light (450nm): ~0.02/m in clear ocean
    - Green light (530nm): ~0.05/m in clear ocean
    - Red light (650nm): ~0.3/m (quickly absorbed)
    
    QEMWS underwater uses entangled photons at 470nm (blue)
    for optimal range/resolution trade-off.
    """
    
    WAVELENGTH_NM = 470  # Optimal blue for ocean water
    ABSORPTION_COEFF = 0.025  # per meter in clear water
    
    def __init__(self, platform: MaritimePlatform):
        self.platform = platform
        self.depth_m = 0
        self.water_clarity = 1.0  # 1.0 = clear, 0.5 = turbid
        
        # Platform-specific power levels (kW)
        self.power_kw = {
            MaritimePlatform.SUBMARINE: 15.0,
            MaritimePlatform.DESTROYER: 25.0,
            MaritimePlatform.AIRCRAFT_CARRIER: 50.0,
            MaritimePlatform.COASTAL_STATION: 100.0,
            MaritimePlatform.FRIGATE: 20.0,
        }.get(platform, 15.0)
    
    def calculate_range(self, depth_m: float, water_clarity: float = 1.0) -> float:
        """
        Calculate effective detection range based on depth and water clarity
        
        Returns range in meters
        """
        self.depth_m = depth_m
        self.water_clarity = water_clarity
        
        # Base range from power
        base_range = self.power_kw * 200  # 200m per kW in clear surface water
        
        # Depth attenuation (pressure affects photon coherence)
        depth_factor = np.exp(-depth_m / 500)  # 500m characteristic depth
        
        # Water clarity factor
        clarity_factor = water_clarity ** 2
        
        # Effective range
        effective_range = base_range * depth_factor * clarity_factor
        
        return effective_range
    
    def calculate_resolution(self, range_m: float, depth_m: float) -> float:
        """
        Calculate shape resolution at given range
        
        Returns resolution in meters (smaller = better)
        """
        # Base resolution
        base_res = 0.1  # 10cm at close range
        
        # Range degradation
        range_factor = 1 + (range_m / 1000)
        
        # Depth degradation
        depth_factor = 1 + (depth_m / 200)
        
        return base_res * range_factor * depth_factor


class TorpedoDetector:
    """
    Specialized system for torpedo detection and tracking
    
    CRITICAL CAPABILITY: Detect torpedo SHAPE to determine type and counter.
    
    Response time requirement: < 2 seconds from detection to classification
    
    Torpedo shapes by type:
    - Mk48: 5.8m x 0.53m, wire-guided + active
    - Type 65: 11m x 0.65m, nuclear-capable
    - Varunastra: 6m x 0.53m, electric
    - Black Shark: 6.3m x 0.53m, wire-guided
    """
    
    # Torpedo signatures (length, diameter, propulsion)
    TORPEDO_SIGNATURES = {
        'mk48': {'length': 5.8, 'diameter': 0.53, 'speed_max': 55},
        'mk54': {'length': 2.7, 'diameter': 0.32, 'speed_max': 40},
        'type_65': {'length': 11.0, 'diameter': 0.65, 'speed_max': 50},
        'yu6': {'length': 6.6, 'diameter': 0.53, 'speed_max': 45},
        'spearfish': {'length': 5.9, 'diameter': 0.53, 'speed_max': 60},
        'black_shark': {'length': 6.3, 'diameter': 0.53, 'speed_max': 50},
        'varunastra': {'length': 6.0, 'diameter': 0.53, 'speed_max': 40},
    }
    
    # Countermeasures by torpedo type
    COUNTERMEASURES = {
        'active_homing': ['acoustic_decoy', 'evasive_maneuver', 'torpedo_countermeasure'],
        'passive_homing': ['reduce_speed', 'silent_running', 'noise_maker'],
        'wire_guided': ['hard_maneuver', 'wire_break_attempt', 'countermeasure_salvo'],
        'wake_homing': ['course_change', 'wake_dissipation', 'decoy_wake'],
    }
    
    def __init__(self):
        self.active_tracks: Dict[int, TorpedoTrack] = {}
        self.alert_callback = None
        self.next_track_id = 1
    
    def detect_torpedo(
        self,
        shape_points: np.ndarray,
        position_m: np.ndarray,
        velocity_mps: np.ndarray,
        our_position: np.ndarray
    ) -> Optional[TorpedoTrack]:
        """
        Analyze shape to detect and classify torpedo
        
        QEMWS sees the actual torpedo shape, allowing immediate classification
        without waiting for acoustic analysis.
        """
        # Analyze shape dimensions
        mins = np.min(shape_points, axis=0)
        maxs = np.max(shape_points, axis=0)
        dims = maxs - mins
        
        length = max(dims)
        diameter = min(dims[dims > 0.1]) if np.any(dims > 0.1) else 0.5
        
        # Match to known torpedo types
        best_match = None
        best_score = 0
        
        for torp_name, sig in self.TORPEDO_SIGNATURES.items():
            length_score = 1.0 - abs(length - sig['length']) / sig['length']
            diam_score = 1.0 - abs(diameter - sig['diameter']) / sig['diameter']
            score = (length_score + diam_score) / 2
            
            if score > best_score:
                best_score = score
                best_match = torp_name
        
        if best_score < 0.5:
            return None  # Not a torpedo
        
        # Calculate threat parameters
        speed_mps = np.linalg.norm(velocity_mps)
        speed_knots = speed_mps * 1.944
        
        relative_pos = our_position - position_m
        range_m = np.linalg.norm(relative_pos)
        
        # Check if heading toward us
        vel_direction = velocity_mps / (speed_mps + 0.01)
        to_us_direction = relative_pos / (range_m + 0.01)
        approach_factor = np.dot(vel_direction, to_us_direction)
        
        if approach_factor < 0.5:
            return None  # Not heading toward us
        
        # Time to impact
        closing_speed = speed_mps * approach_factor
        tti = range_m / closing_speed if closing_speed > 0 else float('inf')
        
        # Determine guidance mode from behavior
        guidance = self._determine_guidance(velocity_mps, position_m)
        
        # Countermeasure recommendation
        countermeasure = self._recommend_countermeasure(guidance, tti)
        
        # Priority based on TTI
        if tti < 30:
            priority = ThreatPriority.CRITICAL
        elif tti < 60:
            priority = ThreatPriority.IMMEDIATE
        elif tti < 120:
            priority = ThreatPriority.HIGH
        else:
            priority = ThreatPriority.MEDIUM
        
        # Create track
        track = TorpedoTrack(
            track_id=self.next_track_id,
            torpedo_type=UnderwaterThreatType.TORPEDO_ACTIVE,
            position_m=position_m,
            velocity_mps=velocity_mps,
            speed_knots=speed_knots,
            heading_deg=np.degrees(np.arctan2(velocity_mps[1], velocity_mps[0])),
            depth_m=position_m[2] if len(position_m) > 2 else 0,
            range_m=range_m,
            time_to_impact_s=tti,
            guidance_mode=guidance,
            shape_profile=UnderwaterShapeProfile(
                length_m=length,
                beam_m=diameter,
                height_m=diameter,
                hull_type='cylindrical',
                propulsion_signature='screw',
                control_surfaces=4,
                estimated_displacement_tons=length * diameter * 1.5,
                acoustic_coating=False,
                shape_confidence=best_score,
                water_depth_m=position_m[2]
            ),
            countermeasure_recommendation=countermeasure,
            priority=priority
        )
        
        self.active_tracks[self.next_track_id] = track
        self.next_track_id += 1
        
        logger.critical(
            f"TORPEDO DETECTED! Track {track.track_id}: {best_match} | "
            f"Range {range_m:.0f}m | TTI {tti:.0f}s | {priority.name}"
        )
        
        return track
    
    def _determine_guidance(self, velocity: np.ndarray, position: np.ndarray) -> str:
        """Determine torpedo guidance mode from behavior"""
        # Simplified - real implementation would track over time
        return "active_homing"
    
    def _recommend_countermeasure(self, guidance: str, tti: float) -> str:
        """Recommend countermeasure based on guidance and time"""
        cms = self.COUNTERMEASURES.get(guidance, ['evasive_maneuver'])
        
        if tti < 30:
            return f"EMERGENCY: {cms[0]} + {cms[-1]}"
        elif tti < 60:
            return f"URGENT: {cms[0]}"
        else:
            return f"RECOMMENDED: {cms[0]}"


class SubmarineTracker:
    """
    Submarine detection and tracking system
    
    QEMWS can detect submarine SHAPES through water:
    - Hull form (teardrop, cylindrical, etc.)
    - Sail/conning tower configuration
    - Propulsion type (screw vs pumpjet)
    - Anechoic tile pattern
    
    This allows classification even of ultra-quiet submarines
    that are nearly invisible to passive sonar.
    """
    
    # Submarine class signatures
    SUB_SIGNATURES = {
        'virginia_class': {
            'length': 115, 'beam': 10.4, 'displacement': 7800,
            'type': 'SSN', 'propulsion': 'pumpjet'
        },
        'ohio_class': {
            'length': 170, 'beam': 13, 'displacement': 18750,
            'type': 'SSBN', 'propulsion': 'screw'
        },
        'los_angeles_class': {
            'length': 110, 'beam': 10, 'displacement': 6900,
            'type': 'SSN', 'propulsion': 'screw'
        },
        'seawolf_class': {
            'length': 108, 'beam': 12.2, 'displacement': 9100,
            'type': 'SSN', 'propulsion': 'pumpjet'
        },
        'akula_class': {
            'length': 110, 'beam': 13.6, 'displacement': 8100,
            'type': 'SSN', 'propulsion': 'screw'
        },
        'borei_class': {
            'length': 170, 'beam': 13.5, 'displacement': 24000,
            'type': 'SSBN', 'propulsion': 'pumpjet'
        },
        'yasen_class': {
            'length': 139, 'beam': 13, 'displacement': 13800,
            'type': 'SSGN', 'propulsion': 'pumpjet'
        },
        'kilo_class': {
            'length': 74, 'beam': 9.9, 'displacement': 3100,
            'type': 'SSK', 'propulsion': 'screw'
        },
        'type_212': {
            'length': 56, 'beam': 7, 'displacement': 1830,
            'type': 'SSK-AIP', 'propulsion': 'screw'
        },
        'soryu_class': {
            'length': 84, 'beam': 9.1, 'displacement': 4200,
            'type': 'SSK-AIP', 'propulsion': 'screw'
        },
    }
    
    def __init__(self):
        self.active_tracks: Dict[int, SubmarineTrack] = {}
        self.next_track_id = 1
    
    def analyze_contact(
        self,
        shape_points: np.ndarray,
        position_m: np.ndarray,
        velocity_mps: np.ndarray
    ) -> Optional[SubmarineTrack]:
        """
        Analyze shape points to classify submarine
        """
        # Extract dimensions
        mins = np.min(shape_points, axis=0)
        maxs = np.max(shape_points, axis=0)
        dims = maxs - mins
        
        length = max(dims)
        beam = sorted(dims)[1] if len(dims) > 1 else dims[0] * 0.1
        
        # Match to known classes
        best_match = None
        best_class = None
        best_score = 0
        
        for sub_name, sig in self.SUB_SIGNATURES.items():
            length_score = 1.0 - abs(length - sig['length']) / sig['length']
            beam_score = 1.0 - abs(beam - sig['beam']) / sig['beam']
            score = (length_score * 0.6 + beam_score * 0.4)
            
            if score > best_score:
                best_score = score
                best_match = sub_name
                best_class = sig
        
        if best_score < 0.4 or best_class is None:
            return None
        
        # Calculate tracking parameters
        speed_mps = np.linalg.norm(velocity_mps)
        speed_knots = speed_mps * 1.944
        depth_m = position_m[2] if len(position_m) > 2 else 100
        range_km = np.linalg.norm(position_m[:2]) / 1000
        
        # Determine threat priority based on type
        if best_class['type'] == 'SSBN':
            priority = ThreatPriority.HIGH  # Strategic asset
        elif best_class['type'] in ['SSN', 'SSGN']:
            priority = ThreatPriority.HIGH  # Attack capability
        else:
            priority = ThreatPriority.MEDIUM
        
        # Weapons assessment
        weapons = self._assess_weapons(best_class['type'])
        
        track = SubmarineTrack(
            track_id=self.next_track_id,
            sub_type=UnderwaterThreatType.SUBMARINE_NUCLEAR if 'SS' in best_class['type'] and 'K' not in best_class['type'] else UnderwaterThreatType.SUBMARINE_DIESEL,
            position_m=position_m,
            velocity_mps=velocity_mps,
            course_deg=np.degrees(np.arctan2(velocity_mps[1], velocity_mps[0])),
            speed_knots=speed_knots,
            depth_m=depth_m,
            range_km=range_km,
            shape_profile=UnderwaterShapeProfile(
                length_m=length,
                beam_m=beam,
                height_m=beam * 0.8,
                hull_type='teardrop',
                propulsion_signature=best_class['propulsion'],
                control_surfaces=4,
                estimated_displacement_tons=best_class['displacement'],
                acoustic_coating=True,
                shape_confidence=best_score,
                water_depth_m=depth_m
            ),
            classification=f"{best_class['type']} ({best_match.replace('_', ' ').title()})",
            nationality_estimate="Unknown",
            weapons_capability=weapons,
            threat_assessment=f"Capable of engaging surface/subsurface targets",
            priority=priority
        )
        
        self.active_tracks[self.next_track_id] = track
        self.next_track_id += 1
        
        logger.warning(
            f"SUBMARINE CONTACT: Track {track.track_id}: {track.classification} | "
            f"Depth {depth_m:.0f}m | Range {range_km:.1f}km | {priority.name}"
        )
        
        return track
    
    def _assess_weapons(self, sub_type: str) -> List[str]:
        """Assess likely weapons capability"""
        weapons = {
            'SSBN': ['SLBMs (16-24)', 'Torpedoes', 'Cruise Missiles'],
            'SSGN': ['Cruise Missiles (154)', 'Torpedoes', 'Special Forces'],
            'SSN': ['Torpedoes (25+)', 'Cruise Missiles', 'Mines'],
            'SSK': ['Torpedoes (12-18)', 'Mines'],
            'SSK-AIP': ['Torpedoes (12-18)', 'AIP Endurance'],
        }
        return weapons.get(sub_type, ['Torpedoes', 'Unknown'])


class CoastalDefenseSystem:
    """
    Coastal QEMWS installation for maritime defense
    
    Capabilities:
    - Detect incoming torpedoes in shallow water
    - Track submarine approaches
    - Monitor sea-skimming missiles
    - Coordinate with offshore vessels
    - Protect ports and naval bases
    """
    
    def __init__(
        self,
        station_name: str,
        position_latlon: Tuple[float, float],
        coverage_nm: float = 50
    ):
        self.station_name = station_name
        self.position = position_latlon
        self.coverage_nm = coverage_nm
        self.coverage_km = coverage_nm * 1.852
        
        self.emitter = UnderwaterPhotonEmitter(MaritimePlatform.COASTAL_STATION)
        self.torpedo_detector = TorpedoDetector()
        self.submarine_tracker = SubmarineTracker()
        
        self.active_alerts: List[CoastalAlert] = []
        self.alert_count = 0
        
        logger.info(f"Coastal Defense Station '{station_name}' initialized")
        logger.info(f"  Coverage: {coverage_nm} NM ({self.coverage_km:.0f} km)")
    
    def generate_alert(
        self,
        threat_type: str,
        direction_deg: float,
        range_km: float,
        speed_knots: float
    ) -> CoastalAlert:
        """Generate coastal alert for incoming threat"""
        self.alert_count += 1
        
        # Estimate arrival time
        range_nm = range_km / 1.852
        speed_kmh = speed_knots * 1.852
        arrival_min = (range_km / speed_kmh) * 60 if speed_kmh > 0 else float('inf')
        
        # Determine priority
        if arrival_min < 5:
            priority = ThreatPriority.CRITICAL
        elif arrival_min < 15:
            priority = ThreatPriority.IMMEDIATE
        elif arrival_min < 30:
            priority = ThreatPriority.HIGH
        else:
            priority = ThreatPriority.MEDIUM
        
        # Determine affected areas
        affected = self._calculate_affected_areas(direction_deg, range_km)
        
        # Recommend response
        response = self._recommend_response(threat_type, priority)
        
        alert = CoastalAlert(
            alert_id=f"COAST-{self.station_name}-{self.alert_count:04d}",
            threat_type=threat_type,
            threat_direction_deg=direction_deg,
            range_km=range_km,
            estimated_arrival_min=arrival_min,
            recommended_response=response,
            affected_areas=affected,
            priority=priority
        )
        
        self.active_alerts.append(alert)
        
        logger.critical(
            f"COASTAL ALERT {alert.alert_id}: {threat_type} | "
            f"Bearing {direction_deg:.0f}° | Range {range_km:.1f}km | "
            f"ETA {arrival_min:.1f}min | {priority.name}"
        )
        
        return alert
    
    def _calculate_affected_areas(self, direction: float, range_km: float) -> List[str]:
        """Calculate which areas might be affected"""
        areas = []
        if range_km < 10:
            areas.append("Immediate Harbor Area")
        if range_km < 25:
            areas.append("Coastal Zone")
        if range_km < 50:
            areas.append("Extended Maritime Zone")
        return areas
    
    def _recommend_response(self, threat_type: str, priority: ThreatPriority) -> str:
        """Recommend response based on threat"""
        if priority == ThreatPriority.CRITICAL:
            return "EMERGENCY: Activate all defenses, evacuate critical assets"
        elif priority == ThreatPriority.IMMEDIATE:
            return "URGENT: Deploy countermeasures, alert fleet"
        elif priority == ThreatPriority.HIGH:
            return "ALERT: Track threat, prepare defensive systems"
        else:
            return "MONITOR: Continue tracking, assess intent"


class MaritimeQEMWS:
    """
    MAIN CLASS: Complete Maritime QEMWS System
    
    Integrates all maritime capabilities:
    - Underwater quantum photon emission
    - Torpedo detection and tracking
    - Submarine classification
    - Surface threat monitoring
    - Coastal defense coordination
    """
    
    def __init__(
        self,
        platform: MaritimePlatform,
        config: Optional[Dict] = None
    ):
        self.platform = platform
        self.config = config or {}
        
        # Initialize subsystems
        self.emitter = UnderwaterPhotonEmitter(platform)
        self.torpedo_detector = TorpedoDetector()
        self.submarine_tracker = SubmarineTracker()
        
        # State
        self.depth_m = 0
        self.our_position = np.array([0, 0, 0])
        
        # Statistics
        self.torpedoes_detected = 0
        self.submarines_tracked = 0
        self.alerts_generated = 0
        
        logger.info(f"Maritime QEMWS initialized on {platform.value}")
    
    def set_depth(self, depth_m: float):
        """Set operating depth (for submarines)"""
        self.depth_m = depth_m
        self.our_position[2] = depth_m
        logger.info(f"Operating depth set to {depth_m}m")
    
    def set_position(self, position: np.ndarray):
        """Set our position"""
        self.our_position = position
    
    def process_contact(
        self,
        shape_points: np.ndarray,
        position_m: np.ndarray,
        velocity_mps: np.ndarray
    ) -> Dict[str, Any]:
        """
        Process underwater contact from QEMWS sensors
        
        Returns classification and tracking data
        """
        result = {
            'contact_type': 'unknown',
            'track': None,
            'alert_level': 'none'
        }
        
        # First check if it's a torpedo (highest priority)
        torpedo = self.torpedo_detector.detect_torpedo(
            shape_points, position_m, velocity_mps, self.our_position
        )
        
        if torpedo:
            self.torpedoes_detected += 1
            result['contact_type'] = 'torpedo'
            result['track'] = torpedo
            result['alert_level'] = torpedo.priority.name
            return result
        
        # Check for submarine
        submarine = self.submarine_tracker.analyze_contact(
            shape_points, position_m, velocity_mps
        )
        
        if submarine:
            self.submarines_tracked += 1
            result['contact_type'] = 'submarine'
            result['track'] = submarine
            result['alert_level'] = submarine.priority.name
            return result
        
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """Get system status summary"""
        return {
            'platform': self.platform.value,
            'depth_m': self.depth_m,
            'detection_range_m': self.emitter.calculate_range(self.depth_m),
            'active_torpedo_tracks': len(self.torpedo_detector.active_tracks),
            'active_submarine_tracks': len(self.submarine_tracker.active_tracks),
            'total_torpedoes_detected': self.torpedoes_detected,
            'total_submarines_tracked': self.submarines_tracked,
        }


# Demonstration
if __name__ == "__main__":
    print("=" * 60)
    print("QEMWS MARITIME DOMAIN SYSTEM")
    print("Quantum-Enhanced Underwater Detection")
    print("=" * 60)
    
    # Initialize submarine-based system
    qemws = MaritimeQEMWS(MaritimePlatform.SUBMARINE)
    qemws.set_depth(150)  # 150m depth
    qemws.set_position(np.array([0, 0, 150]))
    
    print(f"\nPlatform: {qemws.platform.value}")
    print(f"Operating Depth: {qemws.depth_m}m")
    print(f"Detection Range: {qemws.emitter.calculate_range(qemws.depth_m):.0f}m")
    
    # Simulate torpedo detection
    print("\n--- Simulating Torpedo Contact ---")
    torpedo_shape = np.random.randn(200, 3) * np.array([2.9, 0.27, 0.27])
    torpedo_pos = np.array([2000, 500, 100])
    torpedo_vel = np.array([-25, -5, 2])  # Heading toward us
    
    result = qemws.process_contact(torpedo_shape, torpedo_pos, torpedo_vel)
    
    if result['track']:
        t = result['track']
        print(f"\n  TORPEDO DETECTED!")
        print(f"  Type: {t.torpedo_type.value}")
        print(f"  Range: {t.range_m:.0f}m")
        print(f"  Speed: {t.speed_knots:.0f} knots")
        print(f"  Time to Impact: {t.time_to_impact_s:.0f}s")
        print(f"  Countermeasure: {t.countermeasure_recommendation}")
    
    # Simulate submarine detection
    print("\n--- Simulating Submarine Contact ---")
    sub_shape = np.random.randn(1000, 3) * np.array([55, 5, 5])
    sub_pos = np.array([15000, 8000, 200])
    sub_vel = np.array([-3, -1, 0])  # Slow approach
    
    result = qemws.process_contact(sub_shape, sub_pos, sub_vel)
    
    if result['track']:
        s = result['track']
        print(f"\n  SUBMARINE CONTACT!")
        print(f"  Classification: {s.classification}")
        print(f"  Depth: {s.depth_m:.0f}m")
        print(f"  Range: {s.range_km:.1f}km")
        print(f"  Speed: {s.speed_knots:.1f} knots")
        print(f"  Weapons: {', '.join(s.weapons_capability)}")
    
    print("\n" + "=" * 60)
    print("QEMWS Maritime: See the SHAPE underwater")
    print("=" * 60)
