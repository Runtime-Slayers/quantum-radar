"""
Threat Assessment
Threat classification and prioritization for QEMWS

Implements threat identification, classification, and
priority ranking based on kinematic and signature data.

Reference:
QEMWS Document: Threats include S-500, S-400, HQ-9,
and Patriot class systems requiring rapid identification.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
from enum import Enum, auto
import logging

logger = logging.getLogger("QEMWS.Tracking.Threat")


class ThreatLevel(Enum):
    """Threat level classification"""
    UNKNOWN = auto()
    FRIENDLY = auto()
    NEUTRAL = auto()
    SUSPECT = auto()
    HOSTILE = auto()
    HIGH = HOSTILE
    CRITICAL = auto()


class ThreatCategory(Enum):
    """Threat category"""
    UNKNOWN = auto()
    AIRCRAFT = auto()
    MISSILE = auto()
    UAV = auto()
    CRUISE_MISSILE = auto()
    BALLISTIC_MISSILE = auto()
    SURFACE_VESSEL = auto()
    SUBMARINE = auto()


@dataclass
class ThreatSignature:
    """Threat platform signature"""
    name: str
    category: ThreatCategory
    rcs_m2: float  # Radar cross section
    max_speed_m_s: float
    min_speed_m_s: float
    max_altitude_m: float
    min_altitude_m: float
    typical_maneuver_g: float


@dataclass
class ThreatInfo:
    """Threat assessment information"""
    track_id: int
    threat_level: ThreatLevel
    category: ThreatCategory
    classification: str
    confidence: float
    priority: int
    time_to_impact_s: Optional[float]
    closest_approach_m: Optional[float]
    engagement_recommendation: str


class ThreatDatabase:
    """
    Threat Signature Database
    
    Contains signatures for threat identification.
    """
    
    def __init__(self):
        self._signatures: Dict[str, ThreatSignature] = {}
        self._load_default_signatures()
    
    def _load_default_signatures(self):
        """Load default threat signatures"""
        # Aircraft
        self._signatures['FIGHTER'] = ThreatSignature(
            name='Fighter Aircraft',
            category=ThreatCategory.AIRCRAFT,
            rcs_m2=3.0,
            max_speed_m_s=800.0,
            min_speed_m_s=100.0,
            max_altitude_m=20000.0,
            min_altitude_m=50.0,
            typical_maneuver_g=9.0
        )
        
        self._signatures['BOMBER'] = ThreatSignature(
            name='Bomber Aircraft',
            category=ThreatCategory.AIRCRAFT,
            rcs_m2=25.0,
            max_speed_m_s=350.0,
            min_speed_m_s=80.0,
            max_altitude_m=15000.0,
            min_altitude_m=100.0,
            typical_maneuver_g=3.0
        )
        
        self._signatures['STEALTH_FIGHTER'] = ThreatSignature(
            name='Stealth Fighter',
            category=ThreatCategory.AIRCRAFT,
            rcs_m2=0.01,
            max_speed_m_s=700.0,
            min_speed_m_s=100.0,
            max_altitude_m=18000.0,
            min_altitude_m=50.0,
            typical_maneuver_g=9.0
        )
        
        # UAVs
        self._signatures['SMALL_UAV'] = ThreatSignature(
            name='Small UAV',
            category=ThreatCategory.UAV,
            rcs_m2=0.01,
            max_speed_m_s=50.0,
            min_speed_m_s=5.0,
            max_altitude_m=3000.0,
            min_altitude_m=10.0,
            typical_maneuver_g=2.0
        )
        
        self._signatures['MALE_UAV'] = ThreatSignature(
            name='Medium-Altitude UAV',
            category=ThreatCategory.UAV,
            rcs_m2=0.5,
            max_speed_m_s=150.0,
            min_speed_m_s=30.0,
            max_altitude_m=9000.0,
            min_altitude_m=500.0,
            typical_maneuver_g=3.0
        )
        
        self._signatures['HALE_UAV'] = ThreatSignature(
            name='High-Altitude UAV',
            category=ThreatCategory.UAV,
            rcs_m2=1.0,
            max_speed_m_s=200.0,
            min_speed_m_s=50.0,
            max_altitude_m=20000.0,
            min_altitude_m=10000.0,
            typical_maneuver_g=2.0
        )
        
        # Missiles
        self._signatures['CRUISE_MISSILE'] = ThreatSignature(
            name='Cruise Missile',
            category=ThreatCategory.CRUISE_MISSILE,
            rcs_m2=0.1,
            max_speed_m_s=300.0,
            min_speed_m_s=200.0,
            max_altitude_m=100.0,
            min_altitude_m=10.0,
            typical_maneuver_g=5.0
        )
        
        self._signatures['ANTI_SHIP_MISSILE'] = ThreatSignature(
            name='Anti-Ship Missile',
            category=ThreatCategory.CRUISE_MISSILE,
            rcs_m2=0.2,
            max_speed_m_s=900.0,
            min_speed_m_s=200.0,
            max_altitude_m=50.0,
            min_altitude_m=5.0,
            typical_maneuver_g=10.0
        )
        
        self._signatures['SRBM'] = ThreatSignature(
            name='Short-Range Ballistic Missile',
            category=ThreatCategory.BALLISTIC_MISSILE,
            rcs_m2=0.5,
            max_speed_m_s=3000.0,
            min_speed_m_s=500.0,
            max_altitude_m=150000.0,
            min_altitude_m=0.0,
            typical_maneuver_g=15.0
        )
        
        self._signatures['MRBM'] = ThreatSignature(
            name='Medium-Range Ballistic Missile',
            category=ThreatCategory.BALLISTIC_MISSILE,
            rcs_m2=1.0,
            max_speed_m_s=5000.0,
            min_speed_m_s=1000.0,
            max_altitude_m=500000.0,
            min_altitude_m=0.0,
            typical_maneuver_g=20.0
        )
        
        self._signatures['HGV'] = ThreatSignature(
            name='Hypersonic Glide Vehicle',
            category=ThreatCategory.MISSILE,
            rcs_m2=0.1,
            max_speed_m_s=7000.0,
            min_speed_m_s=1500.0,
            max_altitude_m=100000.0,
            min_altitude_m=30000.0,
            typical_maneuver_g=30.0
        )
    
    def get_signature(self, name: str) -> Optional[ThreatSignature]:
        """Get threat signature by name"""
        return self._signatures.get(name)
    
    def get_all_signatures(self) -> List[ThreatSignature]:
        """Get all signatures"""
        return list(self._signatures.values())
    
    def match_signature(
        self,
        speed: float,
        altitude: float,
        rcs: Optional[float] = None
    ) -> List[Tuple[str, float]]:
        """
        Match kinematics to signatures
        
        Returns list of (signature_name, match_score) tuples
        """
        matches = []
        
        for name, sig in self._signatures.items():
            score = 1.0
            
            # Speed match
            if sig.min_speed_m_s <= speed <= sig.max_speed_m_s:
                speed_center = (sig.min_speed_m_s + sig.max_speed_m_s) / 2
                speed_range = sig.max_speed_m_s - sig.min_speed_m_s
                speed_score = 1.0 - abs(speed - speed_center) / speed_range
                score *= speed_score
            else:
                score *= 0.1
            
            # Altitude match
            if sig.min_altitude_m <= altitude <= sig.max_altitude_m:
                alt_center = (sig.min_altitude_m + sig.max_altitude_m) / 2
                alt_range = max(sig.max_altitude_m - sig.min_altitude_m, 1)
                alt_score = 1.0 - abs(altitude - alt_center) / alt_range
                score *= alt_score
            else:
                score *= 0.1
            
            # RCS match if available
            if rcs is not None:
                rcs_ratio = rcs / sig.rcs_m2 if sig.rcs_m2 > 0 else 1e6
                rcs_score = np.exp(-abs(np.log10(rcs_ratio)))
                score *= rcs_score
            
            if score > 0.01:
                matches.append((name, score))
        
        # Sort by score
        matches.sort(key=lambda x: x[1], reverse=True)
        return matches


class ThreatAssessment:
    """
    Threat Assessment Engine
    
    Classifies and prioritizes tracked targets based on
    kinematic data, signatures, and engagement geometry.
    
    Per QEMWS document requirements:
    - Identify threats vs S-500, S-400, HQ-9, Patriot class
    - Support <0.01 detection probability operations
    - Integrate with stealth characteristics
    """
    
    def __init__(
        self,
        protected_point: Optional[np.ndarray] = None,
        engagement_range_m: float = 50000.0
    ):
        """
        Initialize threat assessment
        
        Args:
            protected_point: Location being defended
            engagement_range_m: Maximum engagement range
        """
        self.protected_point = protected_point if protected_point is not None else np.zeros(3)
        self.engagement_range_m = engagement_range_m
        
        self._database = ThreatDatabase()
        self._threat_info: Dict[int, ThreatInfo] = {}
        
        logger.info("Threat assessment initialized")
    
    def assess_threat(self, track_info: Dict[str, object]) -> ThreatLevel:
        """Convenience threat assessment from a track dictionary."""
        rng = float(track_info.get('range', 25000.0))
        pos = np.asarray(track_info.get('position', [rng, 0.0, 5000.0]), dtype=float)
        vel = np.asarray(track_info.get('velocity', [-300.0, 0.0, 0.0]), dtype=float)
        rcs = track_info.get('rcs')
        iff = track_info.get('iff_response')
        tid = int(track_info.get('id', 0))
        info = self.assess_track(
            track_id=tid,
            position=pos,
            velocity=vel,
            rcs=float(rcs) if rcs is not None else None,
            iff_response=str(iff) if iff is not None else None,
        )
        # Upgrade approaching high-speed targets inside engagement range to HIGH/CRITICAL
        speed = float(np.linalg.norm(vel))
        if info.threat_level == ThreatLevel.HOSTILE and (speed >= 400.0 or rng <= self.engagement_range_m):
            return ThreatLevel.CRITICAL
        return info.threat_level
    
    def calculate_engagement_zone(self, target: Dict[str, object]) -> Dict[str, object]:
        """Calculate engagement zone metrics (TTI, CPA, range)."""
        pos = np.asarray(target.get('position', [0.0, 0.0, 0.0]), dtype=float)
        vel = np.asarray(target.get('velocity', [0.0, 0.0, 0.0]), dtype=float)
        tti = self._calculate_time_to_impact(pos, vel)
        cpa_dist, time_to_cpa = self._calculate_cpa(pos, vel)
        dist = float(np.linalg.norm(pos - self.protected_point))
        return {
            'time_to_impact': tti,
            'time_to_cpa': float(time_to_cpa),
            'closest_approach_m': float(cpa_dist),
            'engagement_range': float(self.engagement_range_m),
            'target_range_m': dist,
            'in_engagement_zone': dist <= self.engagement_range_m,
        }
    
    def assess_track(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        rcs: Optional[float] = None,
        iff_response: Optional[str] = None
    ) -> ThreatInfo:
        """
        Assess threat level of a track
        
        Args:
            track_id: Track identifier
            position: Track position [x, y, z]
            velocity: Track velocity [vx, vy, vz]
            rcs: Measured radar cross section
            iff_response: IFF response if available
            
        Returns:
            ThreatInfo assessment
        """
        # Kinematic analysis
        speed = np.linalg.norm(velocity)
        altitude = position[2]
        
        # Distance and geometry
        rel_pos = self.protected_point - position
        distance = np.linalg.norm(rel_pos)
        
        # Closest point of approach
        cpa_distance, time_to_cpa = self._calculate_cpa(position, velocity)
        
        # Time to impact (if heading toward protected point)
        tti = self._calculate_time_to_impact(position, velocity)
        
        # Classify target
        matches = self._database.match_signature(speed, altitude, rcs)
        
        if matches:
            best_match, confidence = matches[0]
            sig = self._database.get_signature(best_match)
            category = sig.category if sig else ThreatCategory.UNKNOWN
            classification = sig.name if sig else "Unknown"
        else:
            confidence = 0.0
            category = ThreatCategory.UNKNOWN
            classification = "Unknown"
        
        # Determine threat level
        threat_level = self._determine_threat_level(
            category, distance, cpa_distance, tti, iff_response
        )
        
        # Calculate priority
        priority = self._calculate_priority(
            threat_level, category, distance, tti
        )
        
        # Engagement recommendation
        recommendation = self._get_recommendation(
            threat_level, distance, tti
        )
        
        info = ThreatInfo(
            track_id=track_id,
            threat_level=threat_level,
            category=category,
            classification=classification,
            confidence=confidence,
            priority=priority,
            time_to_impact_s=tti,
            closest_approach_m=cpa_distance,
            engagement_recommendation=recommendation
        )
        
        self._threat_info[track_id] = info
        return info
    
    def _calculate_cpa(
        self,
        position: np.ndarray,
        velocity: np.ndarray
    ) -> Tuple[float, float]:
        """Calculate closest point of approach"""
        rel_pos = position - self.protected_point
        speed_sq = np.dot(velocity, velocity)
        
        if speed_sq < 1e-6:
            return np.linalg.norm(rel_pos), float('inf')
        
        time_to_cpa = -np.dot(rel_pos, velocity) / speed_sq
        
        if time_to_cpa < 0:
            time_to_cpa = 0
        
        cpa_pos = position + velocity * time_to_cpa
        cpa_distance = np.linalg.norm(cpa_pos - self.protected_point)
        
        return cpa_distance, time_to_cpa
    
    def _calculate_time_to_impact(
        self,
        position: np.ndarray,
        velocity: np.ndarray
    ) -> Optional[float]:
        """Calculate time to impact if heading toward protected point"""
        rel_pos = position - self.protected_point
        distance = np.linalg.norm(rel_pos)
        
        # Unit vector from target to protected point
        if distance > 0:
            unit_to_protected = -rel_pos / distance
        else:
            return 0.0
        
        # Component of velocity toward protected point
        closing_speed = np.dot(velocity, unit_to_protected)
        
        if closing_speed > 0:
            return distance / closing_speed
        else:
            return None  # Not approaching
    
    def _determine_threat_level(
        self,
        category: ThreatCategory,
        distance: float,
        cpa_distance: float,
        tti: Optional[float],
        iff_response: Optional[str]
    ) -> ThreatLevel:
        """Determine threat level"""
        # Check IFF
        if iff_response == "FRIENDLY":
            return ThreatLevel.FRIENDLY
        elif iff_response == "NEUTRAL":
            return ThreatLevel.NEUTRAL
        
        # High-threat categories
        high_threat_cats = {
            ThreatCategory.MISSILE,
            ThreatCategory.CRUISE_MISSILE,
            ThreatCategory.BALLISTIC_MISSILE
        }
        
        # Critical threat
        if category in high_threat_cats:
            if tti is not None and tti < 60:
                return ThreatLevel.CRITICAL
            elif cpa_distance < 5000:
                return ThreatLevel.CRITICAL
            else:
                return ThreatLevel.HOSTILE
        
        # Aircraft/UAV
        if category in {ThreatCategory.AIRCRAFT, ThreatCategory.UAV}:
            if distance < self.engagement_range_m:
                if cpa_distance < 10000:
                    return ThreatLevel.HOSTILE
                else:
                    return ThreatLevel.SUSPECT
            else:
                return ThreatLevel.SUSPECT
        
        # Unknown
        if distance < self.engagement_range_m / 2:
            return ThreatLevel.SUSPECT
        
        return ThreatLevel.UNKNOWN
    
    def _calculate_priority(
        self,
        threat_level: ThreatLevel,
        category: ThreatCategory,
        distance: float,
        tti: Optional[float]
    ) -> int:
        """
        Calculate engagement priority (lower = higher priority)
        
        Priority factors:
        1. Threat level
        2. Category (missiles > aircraft > UAVs)
        3. Time to impact
        4. Distance
        """
        priority = 100
        
        # Threat level factor
        level_priority = {
            ThreatLevel.CRITICAL: -50,
            ThreatLevel.HOSTILE: -30,
            ThreatLevel.SUSPECT: 0,
            ThreatLevel.UNKNOWN: 20,
            ThreatLevel.NEUTRAL: 50,
            ThreatLevel.FRIENDLY: 100
        }
        priority += level_priority.get(threat_level, 0)
        
        # Category factor
        cat_priority = {
            ThreatCategory.BALLISTIC_MISSILE: -20,
            ThreatCategory.CRUISE_MISSILE: -15,
            ThreatCategory.MISSILE: -10,
            ThreatCategory.AIRCRAFT: 0,
            ThreatCategory.UAV: 5,
            ThreatCategory.SURFACE_VESSEL: 10,
            ThreatCategory.SUBMARINE: 10,
            ThreatCategory.UNKNOWN: 20
        }
        priority += cat_priority.get(category, 0)
        
        # TTI factor (lower TTI = higher priority)
        if tti is not None:
            if tti < 30:
                priority -= 30
            elif tti < 60:
                priority -= 20
            elif tti < 120:
                priority -= 10
        
        # Distance factor
        if distance < 10000:
            priority -= 10
        elif distance < 25000:
            priority -= 5
        
        return max(1, priority)
    
    def _get_recommendation(
        self,
        threat_level: ThreatLevel,
        distance: float,
        tti: Optional[float]
    ) -> str:
        """Get engagement recommendation"""
        if threat_level == ThreatLevel.CRITICAL:
            if tti is not None and tti < 30:
                return "ENGAGE_IMMEDIATE"
            else:
                return "ENGAGE_PRIORITY"
        
        if threat_level == ThreatLevel.HOSTILE:
            if distance < self.engagement_range_m:
                return "ENGAGE_AUTHORIZED"
            else:
                return "TRACK_PREPARE"
        
        if threat_level == ThreatLevel.SUSPECT:
            return "TRACK_MONITOR"
        
        if threat_level == ThreatLevel.FRIENDLY:
            return "NO_ENGAGE_FRIENDLY"
        
        if threat_level == ThreatLevel.NEUTRAL:
            return "TRACK_OBSERVE"
        
        return "MONITOR"
    
    def get_prioritized_threats(self) -> List[ThreatInfo]:
        """Get all threats sorted by priority"""
        threats = list(self._threat_info.values())
        threats.sort(key=lambda t: t.priority)
        return threats
    
    def get_critical_threats(self) -> List[ThreatInfo]:
        """Get critical threats only"""
        return [
            t for t in self._threat_info.values()
            if t.threat_level in {ThreatLevel.CRITICAL, ThreatLevel.HOSTILE}
        ]
    
    def get_threat_summary(self) -> dict:
        """Get threat summary statistics"""
        threats = list(self._threat_info.values())
        
        level_counts = {}
        for level in ThreatLevel:
            level_counts[level.name] = sum(
                1 for t in threats if t.threat_level == level
            )
        
        cat_counts = {}
        for cat in ThreatCategory:
            cat_counts[cat.name] = sum(
                1 for t in threats if t.category == cat
            )
        
        return {
            'total_tracks': len(threats),
            'by_level': level_counts,
            'by_category': cat_counts,
            'critical_count': level_counts.get('CRITICAL', 0),
            'hostile_count': level_counts.get('HOSTILE', 0)
        }
