"""
QEMWS Coastal Defense System
============================

Shore-based QEMWS installation for protecting coastal regions.

Capabilities:
- Submarine detection approaching coast
- Torpedo early warning
- Surface vessel tracking
- Anti-ship missile defense
- Amphibious assault detection
- Small boat/fast attack craft tracking
- Sea mine detection
- Integration with land-based air defense
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.CoastalDefense")


# ==================== ENUMERATIONS ====================

class CoastalZone(Enum):
    """Coastal defense zones"""
    DEEP_WATER = "deep_water"      # >200m depth, beyond 50nm
    CONTINENTAL_SHELF = "shelf"    # 50-200m depth, 12-50nm
    TERRITORIAL = "territorial"   # <50m depth, <12nm
    COASTAL = "coastal"           # <20m depth, <3nm
    HARBOR = "harbor"            # Port areas


class MaritimeThreatClass(Enum):
    """Coastal threat classifications"""
    # Underwater
    SSN = "attack_submarine"
    SSBN = "ballistic_submarine"
    SSGN = "cruise_submarine"
    SSK = "diesel_submarine"
    UUV = "unmanned_underwater"
    TORPEDO = "torpedo"
    MINE = "sea_mine"
    
    # Surface
    CARRIER = "aircraft_carrier"
    CRUISER = "cruiser"
    DESTROYER = "destroyer"
    FRIGATE = "frigate"
    CORVETTE = "corvette"
    PATROL = "patrol_boat"
    FAC = "fast_attack_craft"
    LANDING = "amphibious"
    
    # Air (over water)
    ANTISHIP_MISSILE = "antiship_missile"
    MARITIME_PATROL = "maritime_patrol"
    HELICOPTER = "asw_helicopter"


class AlertLevel(Enum):
    """Alert levels"""
    DEFCON_1 = 1  # Maximum force readiness
    DEFCON_2 = 2  # Next step to nuclear war
    DEFCON_3 = 3  # Armed forces readiness above normal
    DEFCON_4 = 4  # Normal increased intelligence watch
    DEFCON_5 = 5  # Normal peacetime readiness


# ==================== DATA STRUCTURES ====================

@dataclass
class CoastalTarget:
    """Detected coastal/maritime target"""
    track_id: int
    classification: MaritimeThreatClass
    zone: CoastalZone
    
    # Position
    latitude: float
    longitude: float
    depth_m: float  # Negative for underwater
    bearing_deg: float
    range_nm: float
    
    # Kinematics
    course_deg: float
    speed_kts: float
    
    # Shape from QEMWS
    length_m: float
    beam_m: float
    draft_m: float
    shape_confidence: float
    
    # Threat assessment
    threat_level: int  # 1-10
    nuclear_capable: bool
    weapons_detected: List[str]
    
    # Time
    first_detection: datetime = field(default_factory=datetime.now)
    last_update: datetime = field(default_factory=datetime.now)


@dataclass
class TorpedoAlert:
    """Torpedo detection alert"""
    track_id: int
    torpedo_type: str
    bearing_deg: float
    range_m: float
    speed_kts: float
    depth_m: float
    time_to_impact_s: float
    recommended_countermeasure: str
    confidence: float


# ==================== COASTAL DEFENSE SYSTEM ====================

class CoastalDefenseQEMWS:
    """
    Shore-Based QEMWS for Coastal Defense
    
    Protects:
    - Naval bases
    - Commercial ports
    - Coastal cities
    - Strategic waterways
    - Offshore installations
    
    Detection capabilities:
    - Submarines at periscope/snorkel depth
    - Torpedoes in shallow water
    - Surface vessels of all types
    - Low-flying anti-ship missiles
    - Small boats and swimmers
    """
    
    # Blue-green laser penetration depth (meters)
    MAX_UNDERWATER_DEPTH = 150
    
    # Detection ranges by zone (nm)
    DETECTION_RANGES = {
        CoastalZone.DEEP_WATER: 100,
        CoastalZone.CONTINENTAL_SHELF: 75,
        CoastalZone.TERRITORIAL: 50,
        CoastalZone.COASTAL: 30,
        CoastalZone.HARBOR: 10,
    }
    
    def __init__(
        self,
        station_lat: float,
        station_lon: float,
        station_name: str = "COASTAL_STATION_01"
    ):
        self.station_lat = station_lat
        self.station_lon = station_lon
        self.station_name = station_name
        
        # Active tracks
        self.active_tracks: Dict[int, CoastalTarget] = {}
        self.torpedo_alerts: List[TorpedoAlert] = []
        self.next_track_id = 1
        
        # Alert status
        self.alert_level = AlertLevel.DEFCON_5
        
        # Statistics
        self.submarines_detected = 0
        self.torpedoes_detected = 0
        self.surface_contacts = 0
        self.missiles_detected = 0
        
        # Known threat signatures
        self.submarine_signatures = self._load_submarine_signatures()
        self.torpedo_signatures = self._load_torpedo_signatures()
        
        logger.info(f"Coastal Defense QEMWS initialized: {station_name}")
        logger.info(f"  Position: {station_lat:.4f}N, {station_lon:.4f}E")
    
    def _load_submarine_signatures(self) -> Dict[str, Dict]:
        """Load submarine shape signatures"""
        return {
            # US Navy
            'virginia': {'length': 115.0, 'beam': 10.4, 'draft': 9.3, 'class': MaritimeThreatClass.SSN},
            'seawolf': {'length': 107.6, 'beam': 12.2, 'draft': 11.0, 'class': MaritimeThreatClass.SSN},
            'ohio': {'length': 170.7, 'beam': 12.8, 'draft': 11.1, 'class': MaritimeThreatClass.SSBN},
            'columbia': {'length': 171.0, 'beam': 13.1, 'draft': 10.7, 'class': MaritimeThreatClass.SSBN},
            
            # Russian Navy
            'akula': {'length': 113.0, 'beam': 13.6, 'draft': 10.4, 'class': MaritimeThreatClass.SSN},
            'yasen': {'length': 139.0, 'beam': 13.0, 'draft': 9.4, 'class': MaritimeThreatClass.SSGN},
            'borei': {'length': 170.0, 'beam': 13.5, 'draft': 10.0, 'class': MaritimeThreatClass.SSBN},
            'kilo': {'length': 73.8, 'beam': 9.9, 'draft': 6.2, 'class': MaritimeThreatClass.SSK},
            'lada': {'length': 66.8, 'beam': 7.1, 'draft': 6.0, 'class': MaritimeThreatClass.SSK},
            
            # Chinese Navy
            'type094': {'length': 140.0, 'beam': 12.5, 'draft': 10.0, 'class': MaritimeThreatClass.SSBN},
            'type095': {'length': 110.0, 'beam': 11.0, 'draft': 8.0, 'class': MaritimeThreatClass.SSN},
            'type039': {'length': 75.0, 'beam': 8.4, 'draft': 5.3, 'class': MaritimeThreatClass.SSK},
        }
    
    def _load_torpedo_signatures(self) -> Dict[str, Dict]:
        """Load torpedo shape signatures"""
        return {
            'mk48': {'length': 5.8, 'diameter': 0.53, 'speed': 55, 'range': 38000},
            'mk54': {'length': 2.7, 'diameter': 0.32, 'speed': 40, 'range': 9000},
            'type65': {'length': 11.0, 'diameter': 0.65, 'speed': 50, 'range': 50000},
            'shkval': {'length': 8.2, 'diameter': 0.53, 'speed': 200, 'range': 7000},
            'yu6': {'length': 7.8, 'diameter': 0.53, 'speed': 65, 'range': 45000},
            'spearfish': {'length': 5.9, 'diameter': 0.53, 'speed': 80, 'range': 54000},
            'black_shark': {'length': 6.0, 'diameter': 0.53, 'speed': 50, 'range': 50000},
        }
    
    def process_detection(
        self,
        shape_data: np.ndarray,
        bearing_deg: float,
        range_m: float,
        depth_m: float = 0
    ) -> Optional[CoastalTarget]:
        """
        Process QEMWS detection and classify target
        
        Args:
            shape_data: 3D point cloud from QEMWS
            bearing_deg: Bearing from station
            range_m: Range in meters
            depth_m: Depth (negative = underwater)
            
        Returns:
            CoastalTarget if classified, None otherwise
        """
        # Analyze shape
        dims = self._extract_dimensions(shape_data)
        
        # Determine zone
        zone = self._determine_zone(range_m, depth_m)
        
        # Classify target
        classification, confidence = self._classify_target(dims, depth_m)
        
        if classification is None:
            return None
        
        # Convert to lat/lon
        lat, lon = self._bearing_range_to_latlon(bearing_deg, range_m)
        
        # Check nuclear capability
        nuclear = self._check_nuclear_capability(classification)
        
        # Create track
        track = CoastalTarget(
            track_id=self.next_track_id,
            classification=classification,
            zone=zone,
            latitude=lat,
            longitude=lon,
            depth_m=depth_m,
            bearing_deg=bearing_deg,
            range_nm=range_m / 1852,
            course_deg=0,  # Would need multiple detections
            speed_kts=0,
            length_m=dims['length'],
            beam_m=dims['beam'],
            draft_m=dims['draft'],
            shape_confidence=confidence,
            threat_level=self._assess_threat_level(classification, range_m, nuclear),
            nuclear_capable=nuclear,
            weapons_detected=self._estimate_weapons(classification)
        )
        
        self.active_tracks[self.next_track_id] = track
        self.next_track_id += 1
        
        # Update stats
        self._update_stats(classification)
        
        # Check for alert level change
        self._update_alert_level()
        
        # Log detection
        self._log_detection(track)
        
        return track
    
    def detect_torpedo(
        self,
        shape_data: np.ndarray,
        bearing_deg: float,
        range_m: float,
        velocity_mps: float,
        depth_m: float
    ) -> TorpedoAlert:
        """
        Process torpedo detection
        
        CRITICAL: Torpedoes require immediate response
        """
        self.torpedoes_detected += 1
        
        # Extract torpedo dimensions
        dims = self._extract_dimensions(shape_data)
        
        # Match to known torpedo
        torpedo_type, confidence = self._match_torpedo(dims)
        
        # Calculate time to impact
        speed_kts = velocity_mps * 1.944
        tti = range_m / velocity_mps if velocity_mps > 0 else float('inf')
        
        # Recommend countermeasure
        countermeasure = self._recommend_countermeasure(torpedo_type, tti)
        
        alert = TorpedoAlert(
            track_id=self.next_track_id,
            torpedo_type=torpedo_type,
            bearing_deg=bearing_deg,
            range_m=range_m,
            speed_kts=speed_kts,
            depth_m=depth_m,
            time_to_impact_s=tti,
            recommended_countermeasure=countermeasure,
            confidence=confidence
        )
        
        self.torpedo_alerts.append(alert)
        self.next_track_id += 1
        
        # Immediate alert
        logger.critical(
            f"🔴 TORPEDO ALERT | {torpedo_type} | "
            f"Bearing {bearing_deg:.0f}° | Range {range_m:.0f}m | "
            f"TTI {tti:.0f}s | RECOMMEND: {countermeasure}"
        )
        
        # Raise alert level
        if self.alert_level.value > AlertLevel.DEFCON_2.value:
            self.alert_level = AlertLevel.DEFCON_2
        
        return alert
    
    def _extract_dimensions(self, shape_data: np.ndarray) -> Dict[str, float]:
        """Extract dimensions from shape data"""
        if len(shape_data) == 0:
            return {'length': 0, 'beam': 0, 'draft': 0}
        
        mins = np.min(shape_data, axis=0)
        maxs = np.max(shape_data, axis=0)
        dims = maxs - mins
        
        # Sort to get length > beam > draft
        sorted_dims = sorted(dims, reverse=True)
        
        return {
            'length': sorted_dims[0],
            'beam': sorted_dims[1] if len(sorted_dims) > 1 else sorted_dims[0] * 0.15,
            'draft': sorted_dims[2] if len(sorted_dims) > 2 else sorted_dims[0] * 0.1
        }
    
    def _determine_zone(self, range_m: float, depth_m: float) -> CoastalZone:
        """Determine coastal zone"""
        range_nm = range_m / 1852
        
        if range_nm > 50:
            return CoastalZone.DEEP_WATER
        elif range_nm > 12:
            return CoastalZone.CONTINENTAL_SHELF
        elif range_nm > 3:
            return CoastalZone.TERRITORIAL
        elif range_nm > 0.5:
            return CoastalZone.COASTAL
        else:
            return CoastalZone.HARBOR
    
    def _classify_target(
        self,
        dims: Dict[str, float],
        depth_m: float
    ) -> Tuple[Optional[MaritimeThreatClass], float]:
        """Classify target from dimensions"""
        length = dims['length']
        beam = dims['beam']
        
        # Underwater target
        if depth_m < -5:
            # Match submarines
            best_match = None
            best_confidence = 0
            
            for name, sig in self.submarine_signatures.items():
                len_diff = abs(length - sig['length']) / sig['length']
                beam_diff = abs(beam - sig['beam']) / sig['beam']
                
                confidence = 1 - (len_diff + beam_diff) / 2
                if confidence > best_confidence and confidence > 0.6:
                    best_match = sig['class']
                    best_confidence = confidence
            
            if best_match:
                return best_match, best_confidence
            
            # Unknown submarine
            if length > 100:
                return MaritimeThreatClass.SSN, 0.5
            elif length > 60:
                return MaritimeThreatClass.SSK, 0.5
            elif length < 15:
                return MaritimeThreatClass.UUV, 0.6
        
        # Surface target
        else:
            if length > 300:
                return MaritimeThreatClass.CARRIER, 0.8
            elif length > 150:
                return MaritimeThreatClass.CRUISER, 0.7
            elif length > 100:
                return MaritimeThreatClass.DESTROYER, 0.7
            elif length > 70:
                return MaritimeThreatClass.FRIGATE, 0.6
            elif length > 40:
                return MaritimeThreatClass.CORVETTE, 0.6
            elif length > 20:
                return MaritimeThreatClass.PATROL, 0.5
            else:
                return MaritimeThreatClass.FAC, 0.5
        
        return None, 0
    
    def _match_torpedo(self, dims: Dict[str, float]) -> Tuple[str, float]:
        """Match torpedo to known types"""
        length = dims['length']
        diameter = dims['beam']
        
        best_match = "UNKNOWN"
        best_confidence = 0
        
        for name, sig in self.torpedo_signatures.items():
            len_diff = abs(length - sig['length']) / sig['length']
            dia_diff = abs(diameter - sig['diameter']) / sig['diameter']
            
            confidence = 1 - (len_diff + dia_diff) / 2
            if confidence > best_confidence:
                best_match = name.upper()
                best_confidence = confidence
        
        return best_match, best_confidence
    
    def _recommend_countermeasure(self, torpedo_type: str, tti: float) -> str:
        """Recommend torpedo countermeasure"""
        if tti < 30:
            return "EMERGENCY EVASION + NIXIE + CAT"
        elif tti < 60:
            return "HARD TURN + NIXIE DEPLOY"
        elif tti < 120:
            return "NOISEMAKER + COURSE CHANGE"
        else:
            return "TRACKING + PREPARE COUNTERMEASURES"
    
    def _check_nuclear_capability(self, classification: MaritimeThreatClass) -> bool:
        """Check if target is potentially nuclear-capable"""
        nuclear_classes = [
            MaritimeThreatClass.SSBN,
            MaritimeThreatClass.SSGN,
            MaritimeThreatClass.CARRIER,
            MaritimeThreatClass.CRUISER,
        ]
        return classification in nuclear_classes
    
    def _assess_threat_level(
        self,
        classification: MaritimeThreatClass,
        range_m: float,
        nuclear: bool
    ) -> int:
        """Assess threat level 1-10"""
        base_threat = {
            MaritimeThreatClass.SSBN: 10,
            MaritimeThreatClass.SSGN: 9,
            MaritimeThreatClass.SSN: 8,
            MaritimeThreatClass.SSK: 7,
            MaritimeThreatClass.CARRIER: 8,
            MaritimeThreatClass.CRUISER: 7,
            MaritimeThreatClass.DESTROYER: 6,
            MaritimeThreatClass.FRIGATE: 5,
            MaritimeThreatClass.CORVETTE: 4,
            MaritimeThreatClass.PATROL: 3,
            MaritimeThreatClass.FAC: 5,
            MaritimeThreatClass.UUV: 4,
            MaritimeThreatClass.TORPEDO: 10,
            MaritimeThreatClass.MINE: 8,
        }.get(classification, 5)
        
        # Adjust for range (closer = more threat)
        range_factor = max(0, (50000 - range_m) / 50000)
        
        return min(10, int(base_threat * (0.7 + 0.3 * range_factor)))
    
    def _estimate_weapons(self, classification: MaritimeThreatClass) -> List[str]:
        """Estimate weapons carried"""
        weapons = {
            MaritimeThreatClass.SSBN: ['SLBM (Nuclear)', 'Torpedoes'],
            MaritimeThreatClass.SSGN: ['Cruise Missiles', 'Torpedoes'],
            MaritimeThreatClass.SSN: ['Torpedoes', 'Cruise Missiles'],
            MaritimeThreatClass.SSK: ['Torpedoes', 'Mines'],
            MaritimeThreatClass.CARRIER: ['Aircraft', 'SAMs', 'CIWS'],
            MaritimeThreatClass.CRUISER: ['Cruise Missiles', 'SAMs', 'ASW'],
            MaritimeThreatClass.DESTROYER: ['SAMs', 'ASW', 'SSMs'],
            MaritimeThreatClass.FRIGATE: ['ASW', 'SSMs', 'CIWS'],
            MaritimeThreatClass.FAC: ['SSMs', 'Guns'],
        }
        return weapons.get(classification, ['Unknown'])
    
    def _bearing_range_to_latlon(
        self,
        bearing_deg: float,
        range_m: float
    ) -> Tuple[float, float]:
        """Convert bearing/range to lat/lon"""
        # Simple conversion (ignoring Earth curvature for short ranges)
        R = 6371000  # Earth radius in meters
        
        lat1 = np.radians(self.station_lat)
        lon1 = np.radians(self.station_lon)
        
        d = range_m / R
        bearing = np.radians(bearing_deg)
        
        lat2 = np.arcsin(
            np.sin(lat1) * np.cos(d) +
            np.cos(lat1) * np.sin(d) * np.cos(bearing)
        )
        
        lon2 = lon1 + np.arctan2(
            np.sin(bearing) * np.sin(d) * np.cos(lat1),
            np.cos(d) - np.sin(lat1) * np.sin(lat2)
        )
        
        return np.degrees(lat2), np.degrees(lon2)
    
    def _update_stats(self, classification: MaritimeThreatClass):
        """Update detection statistics"""
        if classification in [MaritimeThreatClass.SSN, MaritimeThreatClass.SSBN, 
                             MaritimeThreatClass.SSGN, MaritimeThreatClass.SSK]:
            self.submarines_detected += 1
        elif classification == MaritimeThreatClass.ANTISHIP_MISSILE:
            self.missiles_detected += 1
        else:
            self.surface_contacts += 1
    
    def _update_alert_level(self):
        """Update alert level based on threats"""
        # Check for high-threat submarines
        high_threats = [t for t in self.active_tracks.values() 
                       if t.threat_level >= 8]
        nuclear_threats = [t for t in self.active_tracks.values() 
                         if t.nuclear_capable]
        
        if len(nuclear_threats) > 0 and any(t.range_nm < 20 for t in nuclear_threats):
            self.alert_level = AlertLevel.DEFCON_1
        elif len(high_threats) > 2 or len(nuclear_threats) > 0:
            self.alert_level = AlertLevel.DEFCON_2
        elif len(high_threats) > 0:
            self.alert_level = AlertLevel.DEFCON_3
        elif len(self.active_tracks) > 5:
            self.alert_level = AlertLevel.DEFCON_4
    
    def _log_detection(self, track: CoastalTarget):
        """Log detection"""
        if track.nuclear_capable:
            logger.warning(
                f"☢️ NUCLEAR-CAPABLE: {track.classification.value} | "
                f"Bearing {track.bearing_deg:.0f}° | Range {track.range_nm:.1f}nm"
            )
        elif track.threat_level >= 7:
            logger.warning(
                f"⚠️ HIGH THREAT: {track.classification.value} | "
                f"Threat Level {track.threat_level}/10"
            )
        else:
            logger.info(
                f"Contact: {track.classification.value} | "
                f"Zone: {track.zone.value}"
            )
    
    def get_situation_report(self) -> Dict[str, Any]:
        """Get current situation report"""
        return {
            'station': self.station_name,
            'alert_level': self.alert_level.name,
            'total_tracks': len(self.active_tracks),
            'submarines': self.submarines_detected,
            'torpedoes': len(self.torpedo_alerts),
            'surface_contacts': self.surface_contacts,
            'nuclear_threats': sum(1 for t in self.active_tracks.values() if t.nuclear_capable),
            'active_torpedo_alerts': len([a for a in self.torpedo_alerts if a.time_to_impact_s < 300]),
            'highest_threat': max((t.threat_level for t in self.active_tracks.values()), default=0),
        }


# ==================== DEMONSTRATION ====================

if __name__ == "__main__":
    print("=" * 70)
    print("QEMWS COASTAL DEFENSE SYSTEM")
    print("Shore-based maritime threat detection and tracking")
    print("=" * 70)
    
    # Create coastal station
    station = CoastalDefenseQEMWS(
        station_lat=36.9,
        station_lon=-122.0,
        station_name="MONTEREY_BAY_DEFENSE"
    )
    
    # Test 1: Submarine detection
    print("\n--- Test 1: Submarine Detection ---")
    sub_shape = np.random.randn(500, 3) * np.array([57.0, 5.0, 4.5])
    
    track = station.process_detection(
        shape_data=sub_shape,
        bearing_deg=270,
        range_m=30000,
        depth_m=-80
    )
    
    if track:
        print(f"  Class: {track.classification.value}")
        print(f"  Zone: {track.zone.value}")
        print(f"  Range: {track.range_nm:.1f} nm")
        print(f"  Nuclear Capable: {track.nuclear_capable}")
        print(f"  Threat Level: {track.threat_level}/10")
    
    # Test 2: Surface contact
    print("\n--- Test 2: Surface Contact ---")
    ship_shape = np.random.randn(500, 3) * np.array([80.0, 10.0, 5.0])
    
    track = station.process_detection(
        shape_data=ship_shape,
        bearing_deg=180,
        range_m=45000,
        depth_m=0
    )
    
    if track:
        print(f"  Class: {track.classification.value}")
        print(f"  Threat Level: {track.threat_level}/10")
        print(f"  Weapons: {track.weapons_detected}")
    
    # Test 3: Torpedo alert
    print("\n--- Test 3: TORPEDO ALERT ---")
    torp_shape = np.random.randn(100, 3) * np.array([2.9, 0.26, 0.26])
    
    alert = station.detect_torpedo(
        shape_data=torp_shape,
        bearing_deg=315,
        range_m=5000,
        velocity_mps=25,
        depth_m=-15
    )
    
    print(f"  Type: {alert.torpedo_type}")
    print(f"  Time to Impact: {alert.time_to_impact_s:.0f} seconds")
    print(f"  Countermeasure: {alert.recommended_countermeasure}")
    
    # Situation report
    print("\n" + "=" * 70)
    print("SITUATION REPORT")
    print("=" * 70)
    report = station.get_situation_report()
    for key, value in report.items():
        print(f"  {key}: {value}")
    print("=" * 70)
