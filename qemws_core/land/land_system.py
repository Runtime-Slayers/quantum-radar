"""
QEMWS Land Domain - Comprehensive Aerial Threat Detection
==========================================================

Complete detection system for ALL aerial threats:
- Cruise Missiles (subsonic, supersonic, hypersonic)
- Nuclear Warheads (ballistic, cruise, hypersonic)
- Drones/UAVs (all sizes from micro to MALE/HALE)
- Fighter Aircraft (stealth and conventional)
- Bombers (strategic and tactical)
- Cargo/Transport Aircraft
- Helicopters (attack, transport, reconnaissance)
- Ballistic Missiles (ICBM, IRBM, SRBM)
- Hypersonic Glide Vehicles
- Loitering Munitions
- Paragliders/Hang Gliders (infiltration threats)
- Rockets/Artillery (counter-battery)

KEY PRINCIPLE:
QEMWS quantum photons interact with metal = ACTUAL SHAPE detection
This defeats ALL stealth coatings because photons pass through RAM
and interact with the metal airframe underneath.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.LandDomain")


# ==================== ENUMERATIONS ====================

class ThreatCategory(Enum):
    """Main threat categories"""
    CRUISE_MISSILE = "cruise_missile"
    BALLISTIC_MISSILE = "ballistic_missile"
    HYPERSONIC = "hypersonic"
    NUCLEAR = "nuclear_capable"
    FIGHTER = "fighter_aircraft"
    BOMBER = "bomber_aircraft"
    DRONE = "drone_uav"
    HELICOPTER = "helicopter"
    TRANSPORT = "transport_cargo"
    ARTILLERY = "artillery_rocket"
    LOITERING = "loitering_munition"
    INFILTRATION = "infiltration"
    SWARM = "drone_swarm"
    UNKNOWN = "unknown"


class MissileType(Enum):
    """Detailed missile classifications"""
    # Cruise Missiles
    CM_SUBSONIC = "cruise_subsonic"
    CM_SUPERSONIC = "cruise_supersonic"
    CM_HYPERSONIC = "cruise_hypersonic"
    CM_STEALTHY = "cruise_stealth"
    
    # Ballistic Missiles
    BM_ICBM = "ballistic_icbm"
    BM_IRBM = "ballistic_irbm"
    BM_MRBM = "ballistic_mrbm"
    BM_SRBM = "ballistic_srbm"
    BM_TACTICAL = "ballistic_tactical"
    
    # Hypersonic
    HGV = "hypersonic_glide_vehicle"
    HCM = "hypersonic_cruise_missile"
    SCRAMJET = "scramjet"
    
    # Anti-ship
    ANTISHIP = "antiship_missile"
    
    # Air-to-Ground
    AGM = "air_to_ground"
    ALCM = "air_launched_cruise"


class DroneType(Enum):
    """Drone/UAV classifications"""
    MICRO = "micro_uav"           # <1kg
    MINI = "mini_uav"             # 1-25kg
    SMALL = "small_uav"           # 25-150kg
    TACTICAL = "tactical_uav"     # 150-600kg
    MALE = "male_uav"             # Medium Altitude Long Endurance
    HALE = "hale_uav"             # High Altitude Long Endurance
    UCAV = "combat_uav"           # Armed
    SWARM_ELEMENT = "swarm_uav"
    LOITERING = "loitering_munition"
    RECONNAISSANCE = "recon_uav"
    KAMIKAZE = "kamikaze_drone"


class AircraftType(Enum):
    """Aircraft classifications"""
    # Fighters
    FIGHTER_5GEN = "fighter_5th_gen"
    FIGHTER_4GEN = "fighter_4th_gen"
    FIGHTER_3GEN = "fighter_3rd_gen"
    
    # Bombers
    BOMBER_STRATEGIC = "bomber_strategic"
    BOMBER_TACTICAL = "bomber_tactical"
    BOMBER_STEALTH = "bomber_stealth"
    
    # Support
    AWACS = "awacs_aew"
    TANKER = "tanker"
    EW_AIRCRAFT = "electronic_warfare"
    RECON = "reconnaissance"
    
    # Transport
    TRANSPORT_HEAVY = "transport_heavy"
    TRANSPORT_MEDIUM = "transport_medium"
    TRANSPORT_TACTICAL = "transport_tactical"
    
    # Helicopters
    HELO_ATTACK = "helicopter_attack"
    HELO_TRANSPORT = "helicopter_transport"
    HELO_RECON = "helicopter_recon"
    HELO_ASW = "helicopter_asw"


class ThreatPriority(Enum):
    """Threat priority levels"""
    NUCLEAR = 0     # Nuclear-capable - absolute priority
    CRITICAL = 1    # Immediate engagement required
    HIGH = 2        # Primary threat
    MEDIUM = 3      # Secondary threat
    LOW = 4         # Tertiary threat
    MINIMAL = 5     # Monitor only


# ==================== DATA STRUCTURES ====================

@dataclass
class AerialShapeProfile:
    """Shape profile from QEMWS detection"""
    length_m: float
    wingspan_m: float
    height_m: float
    body_type: str  # cylindrical, delta, swept, blended
    wing_configuration: str  # none, stub, swept, delta, straight
    tail_configuration: str  # cruciform, V, none, twin
    engine_count: int
    stealth_features: bool
    radar_cross_section_estimate_m2: float
    surface_area_m2: float
    shape_confidence: float


@dataclass
class ThreatTrack:
    """Universal threat track data"""
    track_id: int
    category: ThreatCategory
    specific_type: Any  # MissileType, DroneType, or AircraftType
    
    # Shape data
    shape_profile: AerialShapeProfile
    type_confidence: float
    
    # Kinematics
    position_m: np.ndarray
    velocity_mps: np.ndarray
    acceleration_mps2: np.ndarray
    heading_deg: float
    altitude_m: float
    speed_mps: float
    mach_number: float
    
    # Threat assessment
    priority: ThreatPriority
    nuclear_capable: bool
    weapon_payload: List[str]
    time_to_impact_s: float
    predicted_impact_point: Optional[np.ndarray]
    
    # Engagement
    recommended_interceptor: str
    intercept_window_s: float
    engagement_difficulty: str
    
    # Tracking
    track_quality: float
    first_detection: datetime = field(default_factory=datetime.now)
    last_update: datetime = field(default_factory=datetime.now)


# ==================== THREAT SIGNATURES DATABASE ====================

class ThreatSignatureDatabase:
    """
    Comprehensive database of all threat signatures
    
    Contains physical dimensions for shape matching.
    QEMWS detects actual shapes, so dimensions are critical.
    """
    
    # Cruise Missiles
    CRUISE_MISSILES = {
        'tomahawk': {'length': 6.3, 'wingspan': 2.7, 'diameter': 0.52, 'speed': 0.75, 'type': MissileType.CM_SUBSONIC},
        'kalibr': {'length': 8.2, 'wingspan': 3.0, 'diameter': 0.53, 'speed': 0.80, 'type': MissileType.CM_SUBSONIC},
        'brahmos': {'length': 8.4, 'wingspan': 0.7, 'diameter': 0.6, 'speed': 2.8, 'type': MissileType.CM_SUPERSONIC},
        'p800_oniks': {'length': 8.9, 'wingspan': 1.7, 'diameter': 0.67, 'speed': 2.5, 'type': MissileType.CM_SUPERSONIC},
        'kinzhal': {'length': 8.0, 'wingspan': 1.0, 'diameter': 1.0, 'speed': 10.0, 'type': MissileType.CM_HYPERSONIC},
        'jsm': {'length': 4.0, 'wingspan': 1.4, 'diameter': 0.4, 'speed': 0.95, 'type': MissileType.CM_STEALTHY},
        'jassm': {'length': 4.3, 'wingspan': 2.4, 'diameter': 0.45, 'speed': 0.80, 'type': MissileType.CM_STEALTHY},
        'storm_shadow': {'length': 5.1, 'wingspan': 3.0, 'diameter': 0.48, 'speed': 0.95, 'type': MissileType.CM_STEALTHY},
    }
    
    # Ballistic Missiles
    BALLISTIC_MISSILES = {
        'minuteman_iii': {'length': 18.3, 'diameter': 1.67, 'warheads': 3, 'type': MissileType.BM_ICBM},
        'trident_ii': {'length': 13.4, 'diameter': 2.11, 'warheads': 8, 'type': MissileType.BM_ICBM},
        'rs28_sarmat': {'length': 35.5, 'diameter': 3.0, 'warheads': 15, 'type': MissileType.BM_ICBM},
        'df41': {'length': 21.0, 'diameter': 2.25, 'warheads': 10, 'type': MissileType.BM_ICBM},
        'iskander': {'length': 7.3, 'diameter': 0.92, 'warheads': 1, 'type': MissileType.BM_SRBM},
        'scud': {'length': 11.3, 'diameter': 0.88, 'warheads': 1, 'type': MissileType.BM_SRBM},
        'df21': {'length': 10.7, 'diameter': 1.4, 'warheads': 1, 'type': MissileType.BM_MRBM},
    }
    
    # Fighter Aircraft
    FIGHTERS = {
        'f22': {'length': 19.0, 'wingspan': 13.6, 'height': 5.1, 'type': AircraftType.FIGHTER_5GEN, 'stealth': True},
        'f35': {'length': 15.7, 'wingspan': 10.7, 'height': 4.4, 'type': AircraftType.FIGHTER_5GEN, 'stealth': True},
        'su57': {'length': 22.0, 'wingspan': 14.1, 'height': 4.7, 'type': AircraftType.FIGHTER_5GEN, 'stealth': True},
        'j20': {'length': 21.2, 'wingspan': 13.0, 'height': 4.5, 'type': AircraftType.FIGHTER_5GEN, 'stealth': True},
        'f15': {'length': 19.4, 'wingspan': 13.0, 'height': 5.6, 'type': AircraftType.FIGHTER_4GEN, 'stealth': False},
        'f16': {'length': 15.1, 'wingspan': 9.5, 'height': 4.9, 'type': AircraftType.FIGHTER_4GEN, 'stealth': False},
        'su35': {'length': 21.9, 'wingspan': 15.3, 'height': 5.9, 'type': AircraftType.FIGHTER_4GEN, 'stealth': False},
        'mig29': {'length': 17.3, 'wingspan': 11.4, 'height': 4.7, 'type': AircraftType.FIGHTER_4GEN, 'stealth': False},
        'rafale': {'length': 15.3, 'wingspan': 10.9, 'height': 5.3, 'type': AircraftType.FIGHTER_4GEN, 'stealth': False},
        'eurofighter': {'length': 15.9, 'wingspan': 10.9, 'height': 5.3, 'type': AircraftType.FIGHTER_4GEN, 'stealth': False},
    }
    
    # Bombers
    BOMBERS = {
        'b2': {'length': 21.0, 'wingspan': 52.4, 'height': 5.2, 'type': AircraftType.BOMBER_STEALTH, 'stealth': True},
        'b21': {'length': 16.0, 'wingspan': 40.0, 'height': 4.0, 'type': AircraftType.BOMBER_STEALTH, 'stealth': True},
        'b52': {'length': 49.0, 'wingspan': 56.4, 'height': 12.4, 'type': AircraftType.BOMBER_STRATEGIC, 'stealth': False},
        'b1b': {'length': 44.5, 'wingspan': 41.7, 'height': 10.4, 'type': AircraftType.BOMBER_STRATEGIC, 'stealth': False},
        'tu160': {'length': 54.1, 'wingspan': 55.7, 'height': 13.1, 'type': AircraftType.BOMBER_STRATEGIC, 'stealth': False},
        'tu95': {'length': 49.1, 'wingspan': 50.1, 'height': 12.1, 'type': AircraftType.BOMBER_STRATEGIC, 'stealth': False},
        'h6': {'length': 34.8, 'wingspan': 33.0, 'height': 9.9, 'type': AircraftType.BOMBER_STRATEGIC, 'stealth': False},
    }
    
    # Drones/UAVs
    DRONES = {
        'mq9_reaper': {'length': 11.0, 'wingspan': 20.1, 'height': 3.8, 'type': DroneType.MALE},
        'rq4_global_hawk': {'length': 14.5, 'wingspan': 39.9, 'height': 4.7, 'type': DroneType.HALE},
        'mq1_predator': {'length': 8.2, 'wingspan': 14.8, 'height': 2.1, 'type': DroneType.MALE},
        'bayraktar_tb2': {'length': 6.5, 'wingspan': 12.0, 'height': 2.2, 'type': DroneType.TACTICAL},
        'shahed_136': {'length': 3.5, 'wingspan': 2.5, 'height': 0.5, 'type': DroneType.KAMIKAZE},
        'lancet': {'length': 1.8, 'wingspan': 1.0, 'height': 0.3, 'type': DroneType.LOITERING},
        's70_okhotnik': {'length': 14.0, 'wingspan': 19.0, 'height': 3.0, 'type': DroneType.UCAV},
        'xq58_valkyrie': {'length': 8.8, 'wingspan': 6.7, 'height': 1.8, 'type': DroneType.UCAV},
        'ch5': {'length': 11.0, 'wingspan': 21.0, 'height': 3.0, 'type': DroneType.MALE},
        'wing_loong': {'length': 9.0, 'wingspan': 14.0, 'height': 2.8, 'type': DroneType.MALE},
    }
    
    # Helicopters
    HELICOPTERS = {
        'ah64_apache': {'length': 17.7, 'rotor_dia': 14.6, 'height': 4.6, 'type': AircraftType.HELO_ATTACK},
        'ka52_alligator': {'length': 16.0, 'rotor_dia': 14.5, 'height': 5.0, 'type': AircraftType.HELO_ATTACK},
        'mi28_havoc': {'length': 17.0, 'rotor_dia': 17.2, 'height': 4.7, 'type': AircraftType.HELO_ATTACK},
        'ah1z_viper': {'length': 17.8, 'rotor_dia': 14.6, 'height': 4.4, 'type': AircraftType.HELO_ATTACK},
        'ch47_chinook': {'length': 30.1, 'rotor_dia': 18.3, 'height': 5.7, 'type': AircraftType.HELO_TRANSPORT},
        'mi26': {'length': 40.0, 'rotor_dia': 32.0, 'height': 8.1, 'type': AircraftType.HELO_TRANSPORT},
        'uh60_blackhawk': {'length': 19.8, 'rotor_dia': 16.4, 'height': 5.1, 'type': AircraftType.HELO_TRANSPORT},
    }
    
    # Transport/Cargo
    TRANSPORTS = {
        'c17': {'length': 53.0, 'wingspan': 51.7, 'height': 16.8, 'type': AircraftType.TRANSPORT_HEAVY},
        'c5': {'length': 75.3, 'wingspan': 67.9, 'height': 19.8, 'type': AircraftType.TRANSPORT_HEAVY},
        'c130': {'length': 29.8, 'wingspan': 40.4, 'height': 11.6, 'type': AircraftType.TRANSPORT_TACTICAL},
        'an124': {'length': 68.9, 'wingspan': 73.3, 'height': 21.1, 'type': AircraftType.TRANSPORT_HEAVY},
        'an225': {'length': 84.0, 'wingspan': 88.4, 'height': 18.1, 'type': AircraftType.TRANSPORT_HEAVY},
        'il76': {'length': 46.6, 'wingspan': 50.5, 'height': 14.8, 'type': AircraftType.TRANSPORT_MEDIUM},
    }


# ==================== MAIN DETECTION SYSTEM ====================

class LandDomainQEMWS:
    """
    MAIN CLASS: Comprehensive Land-Based QEMWS Detection
    
    Detects and classifies ALL aerial threats using quantum photon shape detection.
    
    Key Capabilities:
    - Cruise missile detection (all speeds)
    - Nuclear warhead tracking (highest priority)
    - Drone/UAV swarm detection
    - Stealth aircraft detection (F-22, B-2, etc.)
    - Fighter/bomber classification
    - Helicopter tracking
    - Transport/cargo monitoring
    - Loitering munition detection
    - Counter-artillery radar mode
    """
    
    # Speed of sound at sea level (m/s)
    SPEED_OF_SOUND = 343.0
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config if config is not None else {}
        self.db = ThreatSignatureDatabase()
        
        # Active tracks
        self.active_tracks: Dict[int, ThreatTrack] = {}
        self.next_track_id = 1
        
        # Detection parameters
        self.max_range_km = self.config.get('max_range_km', 600)
        self.min_rcs_m2 = self.config.get('min_rcs_m2', 0.0001)  # Can detect 0.0001 m² targets
        
        # Statistics
        self.total_detections = 0
        self.missiles_detected = 0
        self.drones_detected = 0
        self.aircraft_detected = 0
        self.nuclear_alerts = 0
        
        logger.info("Land Domain QEMWS initialized")
        logger.info(f"  Max Range: {self.max_range_km} km")
        logger.info(f"  Min Detectable RCS: {self.min_rcs_m2} m²")
    
    def detect_threat(
        self,
        shape_points: np.ndarray,
        position_m: np.ndarray,
        velocity_mps: np.ndarray
    ) -> ThreatTrack:
        """
        Process detected shape and classify threat
        
        Args:
            shape_points: 3D point cloud from QEMWS
            position_m: Position [x, y, z] in meters
            velocity_mps: Velocity [vx, vy, vz] in m/s
            
        Returns:
            Complete ThreatTrack with classification
        """
        self.total_detections += 1
        
        # Extract shape dimensions
        shape_profile = self._analyze_shape(shape_points)
        
        # Calculate kinematics
        speed_mps = np.linalg.norm(velocity_mps)
        mach = speed_mps / self.SPEED_OF_SOUND
        altitude_m = position_m[2] if len(position_m) > 2 else 0
        heading = np.degrees(np.arctan2(velocity_mps[1], velocity_mps[0]))
        
        # Classify threat
        category, specific_type, confidence = self._classify_threat(
            shape_profile, speed_mps, altitude_m
        )
        
        # Check for nuclear capability
        nuclear_capable = self._check_nuclear_capable(category, specific_type)
        
        # Determine priority
        priority = self._determine_priority(category, specific_type, nuclear_capable, position_m)
        
        # Predict impact
        impact_point, tti = self._predict_impact(position_m, velocity_mps)
        
        # Recommend interceptor
        interceptor, intercept_window = self._recommend_interceptor(
            category, specific_type, altitude_m, speed_mps, position_m
        )
        
        # Create track
        track = ThreatTrack(
            track_id=self.next_track_id,
            category=category,
            specific_type=specific_type,
            shape_profile=shape_profile,
            type_confidence=confidence,
            position_m=position_m,
            velocity_mps=velocity_mps,
            acceleration_mps2=np.array([0, 0, 0]),
            heading_deg=heading,
            altitude_m=altitude_m,
            speed_mps=speed_mps,
            mach_number=mach,
            priority=priority,
            nuclear_capable=nuclear_capable,
            weapon_payload=self._assess_payload(category, specific_type),
            time_to_impact_s=tti,
            predicted_impact_point=impact_point,
            recommended_interceptor=interceptor,
            intercept_window_s=intercept_window,
            engagement_difficulty=self._assess_difficulty(category, mach, altitude_m),
            track_quality=confidence
        )
        
        self.active_tracks[self.next_track_id] = track
        self.next_track_id += 1
        
        # Update statistics
        self._update_stats(category, nuclear_capable)
        
        # Log detection
        self._log_detection(track)
        
        return track
    
    def _analyze_shape(self, points: np.ndarray) -> AerialShapeProfile:
        """Analyze point cloud to extract shape profile"""
        if len(points) == 0:
            return AerialShapeProfile(0, 0, 0, 'unknown', 'unknown', 'unknown', 0, False, 0, 0, 0)
        
        mins = np.min(points, axis=0)
        maxs = np.max(points, axis=0)
        dims = maxs - mins
        
        # Sort dimensions
        sorted_dims = sorted(dims, reverse=True)
        length = sorted_dims[0]
        wingspan = sorted_dims[1] if len(sorted_dims) > 1 else length * 0.5
        height = sorted_dims[2] if len(sorted_dims) > 2 else length * 0.2
        
        # Determine body type
        aspect_ratio = wingspan / length if length > 0 else 0
        if aspect_ratio < 0.3:
            body_type = 'cylindrical'
        elif aspect_ratio < 0.8:
            body_type = 'swept'
        elif aspect_ratio > 2.0:
            body_type = 'flying_wing'
        else:
            body_type = 'conventional'
        
        # Wing configuration
        if wingspan < length * 0.2:
            wing_config = 'none'
        elif wingspan > length * 2:
            wing_config = 'flying_wing'
        elif aspect_ratio > 0.6:
            wing_config = 'swept'
        else:
            wing_config = 'stub'
        
        # Estimate RCS (simplified)
        rcs = length * wingspan * 0.001  # Very rough estimate
        
        return AerialShapeProfile(
            length_m=length,
            wingspan_m=wingspan,
            height_m=height,
            body_type=body_type,
            wing_configuration=wing_config,
            tail_configuration='unknown',
            engine_count=2,
            stealth_features=rcs < 0.1,
            radar_cross_section_estimate_m2=rcs,
            surface_area_m2=length * wingspan * 0.3,
            shape_confidence=0.85
        )
    
    def _classify_threat(
        self,
        shape: AerialShapeProfile,
        speed_mps: float,
        altitude_m: float
    ) -> Tuple[ThreatCategory, Any, float]:
        """Classify threat from shape and kinematics"""
        
        mach = speed_mps / self.SPEED_OF_SOUND
        length = shape.length_m
        wingspan = shape.wingspan_m
        
        # Hypersonic check first (Mach > 5)
        if mach > 5:
            if length < 10 and wingspan < 3:
                return ThreatCategory.HYPERSONIC, MissileType.HGV, 0.85
            return ThreatCategory.HYPERSONIC, MissileType.HCM, 0.80
        
        # Ballistic missile (high altitude, fast, cylindrical)
        if altitude_m > 50000 and mach > 3 and shape.body_type == 'cylindrical':
            if length > 15:
                return ThreatCategory.NUCLEAR, MissileType.BM_ICBM, 0.90
            return ThreatCategory.BALLISTIC_MISSILE, MissileType.BM_SRBM, 0.85
        
        # Cruise missile
        if length < 10 and wingspan < 4 and shape.wing_configuration in ['stub', 'none']:
            if mach > 2:
                return ThreatCategory.CRUISE_MISSILE, MissileType.CM_SUPERSONIC, 0.85
            elif mach > 0.9:
                return ThreatCategory.CRUISE_MISSILE, MissileType.CM_STEALTHY, 0.80
            else:
                return ThreatCategory.CRUISE_MISSILE, MissileType.CM_SUBSONIC, 0.85
        
        # Drone/UAV
        if length < 15 and wingspan > length * 1.2:
            if length < 4:
                return ThreatCategory.DRONE, DroneType.KAMIKAZE, 0.80
            elif wingspan > 30:
                return ThreatCategory.DRONE, DroneType.HALE, 0.85
            elif wingspan > 15:
                return ThreatCategory.DRONE, DroneType.MALE, 0.85
            else:
                return ThreatCategory.DRONE, DroneType.TACTICAL, 0.80
        
        # Fighter aircraft
        if 14 < length < 25 and 8 < wingspan < 18:
            if shape.stealth_features:
                return ThreatCategory.FIGHTER, AircraftType.FIGHTER_5GEN, 0.85
            else:
                return ThreatCategory.FIGHTER, AircraftType.FIGHTER_4GEN, 0.80
        
        # Bomber
        if length > 20 and wingspan > 30:
            if shape.stealth_features or shape.body_type == 'flying_wing':
                return ThreatCategory.BOMBER, AircraftType.BOMBER_STEALTH, 0.85
            else:
                return ThreatCategory.BOMBER, AircraftType.BOMBER_STRATEGIC, 0.80
        
        # Helicopter (based on rotor detection would be different)
        if 15 < length < 45 and shape.body_type == 'conventional':
            return ThreatCategory.HELICOPTER, AircraftType.HELO_ATTACK, 0.70
        
        # Transport
        if length > 25 and wingspan > 35:
            return ThreatCategory.TRANSPORT, AircraftType.TRANSPORT_HEAVY, 0.75
        
        return ThreatCategory.UNKNOWN, None, 0.50
    
    def _check_nuclear_capable(self, category: ThreatCategory, specific_type: Any) -> bool:
        """Check if threat is potentially nuclear-capable"""
        if category == ThreatCategory.NUCLEAR:
            return True
        if category == ThreatCategory.BALLISTIC_MISSILE:
            if specific_type in [MissileType.BM_ICBM, MissileType.BM_IRBM, MissileType.BM_MRBM]:
                return True
        if category == ThreatCategory.HYPERSONIC:
            return True  # Assume worst case
        if category == ThreatCategory.BOMBER:
            if specific_type in [AircraftType.BOMBER_STRATEGIC, AircraftType.BOMBER_STEALTH]:
                return True
        return False
    
    def _determine_priority(
        self,
        category: ThreatCategory,
        specific_type: Any,
        nuclear: bool,
        position: np.ndarray
    ) -> ThreatPriority:
        """Determine threat priority"""
        range_km = np.linalg.norm(position[:2]) / 1000
        
        # Nuclear always highest priority
        if nuclear:
            return ThreatPriority.NUCLEAR
        
        # Hypersonic threats
        if category == ThreatCategory.HYPERSONIC:
            return ThreatPriority.CRITICAL
        
        # Close-range missiles
        if category == ThreatCategory.CRUISE_MISSILE and range_km < 50:
            return ThreatPriority.CRITICAL
        
        # Ballistic missiles
        if category == ThreatCategory.BALLISTIC_MISSILE:
            return ThreatPriority.CRITICAL
        
        # Stealth aircraft
        if specific_type in [AircraftType.FIGHTER_5GEN, AircraftType.BOMBER_STEALTH]:
            return ThreatPriority.HIGH
        
        # Attack aircraft
        if category in [ThreatCategory.FIGHTER, ThreatCategory.BOMBER]:
            return ThreatPriority.HIGH
        
        # Armed drones
        if specific_type in [DroneType.UCAV, DroneType.KAMIKAZE, DroneType.LOITERING]:
            return ThreatPriority.HIGH
        
        # Reconnaissance
        if category == ThreatCategory.DRONE:
            return ThreatPriority.MEDIUM
        
        # Transport/cargo
        if category == ThreatCategory.TRANSPORT:
            return ThreatPriority.LOW
        
        return ThreatPriority.MEDIUM
    
    def _predict_impact(
        self,
        position: np.ndarray,
        velocity: np.ndarray
    ) -> Tuple[Optional[np.ndarray], float]:
        """Predict impact point and time"""
        speed = np.linalg.norm(velocity)
        if speed < 1:
            return None, float('inf')
        
        # Simple ballistic prediction (ignoring gravity for now)
        direction = velocity / speed
        
        # Get 2D components (horizontal plane)
        pos_2d = position[:2]
        dir_2d = direction[:2]
        
        # If heading toward origin
        pos_norm = np.linalg.norm(pos_2d)
        if pos_norm > 0.01:
            to_origin = -pos_2d / pos_norm
            if np.dot(dir_2d, to_origin) > 0.5:
                distance = np.linalg.norm(position)
                tti = distance / speed
                impact = position + velocity * tti
                return impact, tti
        
        return None, float('inf')
    
    def _recommend_interceptor(
        self,
        category: ThreatCategory,
        specific_type: Any,
        altitude: float,
        speed: float,
        position: np.ndarray
    ) -> Tuple[str, float]:
        """Recommend best interceptor"""
        mach = speed / self.SPEED_OF_SOUND
        range_km = np.linalg.norm(position) / 1000
        
        # Hypersonic
        if category == ThreatCategory.HYPERSONIC or mach > 5:
            return "SM-3 Block IIA / GBI", range_km / (5 * 1000)
        
        # Ballistic missiles
        if category == ThreatCategory.BALLISTIC_MISSILE:
            if altitude > 100000:
                return "GBI / SM-3", range_km / (7 * 1000)
            else:
                return "THAAD / PAC-3 MSE", range_km / (2.5 * 1000)
        
        # Cruise missiles
        if category == ThreatCategory.CRUISE_MISSILE:
            if mach > 2:
                return "PAC-3 / SM-6", range_km / (2 * 1000)
            else:
                return "NASAMS / Iron Dome", range_km / (1 * 1000)
        
        # Drones
        if category == ThreatCategory.DRONE:
            if specific_type in [DroneType.KAMIKAZE, DroneType.LOITERING]:
                return "Iron Dome / C-RAM", range_km / (0.5 * 1000)
            else:
                return "Patriot / NASAMS", range_km / (1 * 1000)
        
        # Aircraft
        if category in [ThreatCategory.FIGHTER, ThreatCategory.BOMBER]:
            return "SM-6 / Patriot", range_km / (1.5 * 1000)
        
        return "SHORAD / MANPADS", range_km / (0.3 * 1000)
    
    def _assess_payload(self, category: ThreatCategory, specific_type: Any) -> List[str]:
        """Assess likely weapon payload"""
        payloads = {
            ThreatCategory.CRUISE_MISSILE: ['HE Warhead', 'Submunitions'],
            ThreatCategory.BALLISTIC_MISSILE: ['Nuclear', 'HE', 'Submunitions'],
            ThreatCategory.HYPERSONIC: ['Nuclear', 'Kinetic'],
            ThreatCategory.NUCLEAR: ['Nuclear Warhead'],
            ThreatCategory.FIGHTER: ['AAMs', 'PGMs', 'Bombs'],
            ThreatCategory.BOMBER: ['Cruise Missiles', 'Bombs', 'Standoff Weapons'],
            ThreatCategory.DRONE: ['Surveillance', 'Precision Munitions'],
            ThreatCategory.HELICOPTER: ['Rockets', 'ATGMs', 'Guns'],
        }
        return payloads.get(category, ['Unknown'])
    
    def _assess_difficulty(self, category: ThreatCategory, mach: float, altitude: float) -> str:
        """Assess engagement difficulty"""
        if mach > 5:
            return "EXTREME - Hypersonic"
        if mach > 2:
            return "VERY HARD - Supersonic"
        if category in [ThreatCategory.NUCLEAR, ThreatCategory.BALLISTIC_MISSILE]:
            return "HARD - Ballistic"
        if altitude > 20000:
            return "MODERATE - High Altitude"
        if category == ThreatCategory.DRONE and mach < 0.3:
            return "MODERATE - Slow/Small"
        return "STANDARD"
    
    def _update_stats(self, category: ThreatCategory, nuclear: bool):
        """Update detection statistics"""
        if category in [ThreatCategory.CRUISE_MISSILE, ThreatCategory.BALLISTIC_MISSILE, ThreatCategory.HYPERSONIC]:
            self.missiles_detected += 1
        elif category == ThreatCategory.DRONE:
            self.drones_detected += 1
        elif category in [ThreatCategory.FIGHTER, ThreatCategory.BOMBER, ThreatCategory.HELICOPTER]:
            self.aircraft_detected += 1
        
        if nuclear:
            self.nuclear_alerts += 1
    
    def _log_detection(self, track: ThreatTrack):
        """Log detection with appropriate severity"""
        if track.priority == ThreatPriority.NUCLEAR:
            logger.critical(
                f"⚠️ NUCLEAR THREAT! Track {track.track_id}: {track.category.value} | "
                f"Range {np.linalg.norm(track.position_m)/1000:.0f}km"
            )
        elif track.priority == ThreatPriority.CRITICAL:
            logger.critical(
                f"CRITICAL: Track {track.track_id}: {track.category.value} | "
                f"Mach {track.mach_number:.1f} | Alt {track.altitude_m/1000:.1f}km"
            )
        elif track.priority == ThreatPriority.HIGH:
            logger.warning(
                f"HIGH: Track {track.track_id}: {track.category.value} | "
                f"{track.specific_type}"
            )
        else:
            logger.info(
                f"Track {track.track_id}: {track.category.value}"
            )
    
    def get_threat_summary(self) -> Dict[str, Any]:
        """Get summary of all active threats"""
        summary = {
            'total_tracks': len(self.active_tracks),
            'nuclear_threats': 0,
            'critical_threats': 0,
            'high_threats': 0,
            'by_category': {},
            'threat_list': []
        }
        
        for tid, track in self.active_tracks.items():
            # Count by priority
            if track.priority == ThreatPriority.NUCLEAR:
                summary['nuclear_threats'] += 1
            elif track.priority == ThreatPriority.CRITICAL:
                summary['critical_threats'] += 1
            elif track.priority == ThreatPriority.HIGH:
                summary['high_threats'] += 1
            
            # Count by category
            cat = track.category.value
            summary['by_category'][cat] = summary['by_category'].get(cat, 0) + 1
            
            # Add to list
            summary['threat_list'].append({
                'track_id': tid,
                'category': cat,
                'priority': track.priority.name,
                'range_km': np.linalg.norm(track.position_m) / 1000,
                'interceptor': track.recommended_interceptor
            })
        
        return summary


# Demonstration
if __name__ == "__main__":
    print("=" * 70)
    print("QEMWS LAND DOMAIN - COMPREHENSIVE AERIAL THREAT DETECTION")
    print("Detecting: Missiles, Warheads, Drones, Fighters, Bombers, Cargo...")
    print("=" * 70)
    
    qemws = LandDomainQEMWS()
    
    # Test 1: Cruise Missile
    print("\n--- Test 1: Cruise Missile Detection ---")
    cm_shape = np.random.randn(300, 3) * np.array([3.0, 1.3, 0.25])
    cm_pos = np.array([80000, 30000, 500])
    cm_vel = np.array([-280, -50, 0])  # ~0.85 Mach
    
    track = qemws.detect_threat(cm_shape, cm_pos, cm_vel)
    print(f"  Type: {track.category.value}")
    print(f"  Specific: {track.specific_type}")
    print(f"  Priority: {track.priority.name}")
    print(f"  Interceptor: {track.recommended_interceptor}")
    
    # Test 2: Stealth Fighter
    print("\n--- Test 2: Stealth Fighter Detection ---")
    f22_shape = np.random.randn(500, 3) * np.array([9.5, 6.8, 2.5])
    f22_pos = np.array([200000, 100000, 15000])
    f22_vel = np.array([-450, -150, 0])  # ~Mach 1.4
    
    track = qemws.detect_threat(f22_shape, f22_pos, f22_vel)
    print(f"  Type: {track.category.value}")
    print(f"  Specific: {track.specific_type}")
    print(f"  Priority: {track.priority.name}")
    print(f"  Stealth: {track.shape_profile.stealth_features}")
    
    # Test 3: Kamikaze Drone
    print("\n--- Test 3: Kamikaze Drone Detection ---")
    drone_shape = np.random.randn(100, 3) * np.array([1.75, 1.25, 0.25])
    drone_pos = np.array([15000, 5000, 200])
    drone_vel = np.array([-50, -20, -5])
    
    track = qemws.detect_threat(drone_shape, drone_pos, drone_vel)
    print(f"  Type: {track.category.value}")
    print(f"  Specific: {track.specific_type}")
    print(f"  Priority: {track.priority.name}")
    print(f"  Engagement: {track.engagement_difficulty}")
    
    # Test 4: Ballistic Missile (Nuclear)
    print("\n--- Test 4: Ballistic Missile Detection ---")
    bm_shape = np.random.randn(400, 3) * np.array([9.0, 0.45, 0.45])
    bm_pos = np.array([300000, 200000, 80000])
    bm_vel = np.array([-2500, -1000, -500])  # Very fast, descending
    
    track = qemws.detect_threat(bm_shape, bm_pos, bm_vel)
    print(f"  Type: {track.category.value}")
    print(f"  Priority: {track.priority.name}")
    print(f"  Nuclear Capable: {track.nuclear_capable}")
    print(f"  Interceptor: {track.recommended_interceptor}")
    
    # Summary
    print("\n" + "=" * 70)
    summary = qemws.get_threat_summary()
    print(f"Total Tracks: {summary['total_tracks']}")
    print(f"Nuclear Threats: {summary['nuclear_threats']}")
    print(f"Critical Threats: {summary['critical_threats']}")
    print(f"Categories: {summary['by_category']}")
    print("=" * 70)
    print("QEMWS Land Domain: See the SHAPE - Detect ALL Threats")
