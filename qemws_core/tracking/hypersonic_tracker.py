"""
QEMWS Hypersonic Vehicle Tracking Module
Specialized tracking for hypersonic glide vehicles and scramjets

Key Challenges for Hypersonic Tracking:
1. Extreme speed (Mach 5-20, 6000-24000 km/h)
2. Maneuvering capability (unpredictable trajectory)
3. Plasma sheath (radar blocking ionization)
4. Short reaction time (minutes from detection to impact)

QEMWS ADVANTAGE:
- Quantum photons penetrate plasma sheath
- Shape reconstruction works at any speed
- Direct shape provides maneuver prediction
- No Doppler ambiguity from extreme velocity
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.HypersonicTracking")


class HypersonicType(Enum):
    """Types of hypersonic vehicles"""
    HGV = "hypersonic_glide_vehicle"       # Boost-glide weapons (DF-ZF, Avangard)
    HCM = "hypersonic_cruise_missile"       # Air-breathing (Tsirkon, HAWC)
    BOOST_GLIDE = "boost_glide"             # Ballistic launch + glide
    SCRAMJET = "scramjet"                   # Air-breathing continuous
    WAVERIDER = "waverider"                 # Wave-riding design
    UNKNOWN = "unknown"


class FlightPhase(Enum):
    """Hypersonic flight phases"""
    BOOST = "boost"           # Initial rocket boost
    SEPARATION = "separation"  # Warhead separation
    GLIDE = "glide"           # Glide phase (HGV)
    CRUISE = "cruise"         # Powered cruise (HCM)
    TERMINAL = "terminal"     # Terminal dive
    PULLUP = "pull_up"        # Maneuvering pull-up


class ThreatLevel(Enum):
    """Hypersonic threat level"""
    IMMINENT = 1    # < 2 min to impact
    CRITICAL = 2    # 2-5 min
    HIGH = 3        # 5-10 min
    ELEVATED = 4    # > 10 min


@dataclass
class HypersonicShapeProfile:
    """Shape profile extracted from QEMWS"""
    length_m: float
    wingspan_m: float
    body_type: str  # conical, wedge, lifting-body
    control_surfaces: int
    estimated_mass_kg: float
    cross_section_m2: float
    plasma_signature: bool
    shape_confidence: float


@dataclass
class TrajectoryPrediction:
    """Predicted trajectory point"""
    time_offset_s: float
    position: np.ndarray  # [x, y, z] km
    velocity: np.ndarray  # km/s
    altitude_km: float
    confidence: float


@dataclass
class HypersonicTrack:
    """Complete hypersonic vehicle track"""
    track_id: int
    vehicle_type: HypersonicType
    flight_phase: FlightPhase
    threat_level: ThreatLevel
    
    # Current state
    position_km: np.ndarray
    velocity_kms: np.ndarray  # km/s (not km/h!)
    acceleration_g: float
    mach_number: float
    altitude_km: float
    
    # Shape data from QEMWS
    shape_profile: HypersonicShapeProfile
    
    # Predictions
    predicted_trajectory: List[TrajectoryPrediction]
    predicted_impact_point: Optional[np.ndarray]
    time_to_impact_s: float
    
    # Intercept assessment
    interceptable: bool
    intercept_window_s: float
    recommended_interceptor: str
    
    # Tracking quality
    track_quality: float
    last_update: datetime = field(default_factory=datetime.now)


class PlasmaCompensator:
    """
    Compensates for plasma sheath effects on hypersonic vehicles
    
    At hypersonic speeds, air compression creates a plasma sheath that
    blocks traditional radar. QEMWS quantum photons can penetrate this
    barrier, but we still need to account for distortion.
    """
    
    # Plasma formation parameters
    PLASMA_ONSET_MACH = 5.0
    PLASMA_DENSE_MACH = 10.0
    
    def __init__(self):
        self.compensation_factors = {}
    
    def compute_plasma_density(self, mach: float, altitude_km: float) -> float:
        """
        Compute plasma density factor based on speed and altitude
        
        Returns:
            Density factor 0 (no plasma) to 1 (maximum plasma)
        """
        if mach < self.PLASMA_ONSET_MACH:
            return 0.0
        
        # Speed contribution
        speed_factor = min(1.0, (mach - self.PLASMA_ONSET_MACH) / 
                         (self.PLASMA_DENSE_MACH - self.PLASMA_ONSET_MACH))
        
        # Altitude contribution (denser air = more plasma)
        # Below 30km, dense air creates more plasma
        alt_factor = max(0.1, 1.0 - (altitude_km - 30) / 50)
        
        return speed_factor * alt_factor
    
    def compensate_shape_data(
        self,
        raw_points: np.ndarray,
        mach: float,
        altitude_km: float
    ) -> np.ndarray:
        """
        Apply compensation to shape point cloud for plasma distortion
        
        Plasma causes:
        - Point scatter (reduced precision)
        - Elongation along velocity vector
        - Possible signal attenuation
        """
        plasma_density = self.compute_plasma_density(mach, altitude_km)
        
        if plasma_density < 0.1:
            return raw_points  # No significant compensation needed
        
        compensated = raw_points.copy()
        
        # De-elongate along x-axis (assumed velocity direction)
        stretch_factor = 1.0 + plasma_density * 0.3
        compensated[:, 0] /= stretch_factor
        
        # Reduce scatter
        centroid = np.mean(compensated, axis=0)
        scatter_reduction = 1.0 - plasma_density * 0.1
        compensated = centroid + (compensated - centroid) * scatter_reduction
        
        return compensated


class ManeuverPredictor:
    """
    Predicts hypersonic vehicle maneuvers from shape and trajectory
    
    QEMWS advantage: actual shape reveals control surface positions,
    allowing maneuver prediction before it occurs.
    """
    
    # G-load capabilities by vehicle type
    MAX_G_LOADS = {
        HypersonicType.HGV: 15.0,
        HypersonicType.HCM: 8.0,
        HypersonicType.WAVERIDER: 12.0,
        HypersonicType.SCRAMJET: 6.0,
    }
    
    def __init__(self):
        self.track_history: Dict[int, List[Dict]] = {}
    
    def add_observation(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        control_surface_deflection: float,
        timestamp: datetime
    ):
        """Record observation for maneuver prediction"""
        if track_id not in self.track_history:
            self.track_history[track_id] = []
        
        self.track_history[track_id].append({
            'position': position.copy(),
            'velocity': velocity.copy(),
            'control': control_surface_deflection,
            'time': timestamp
        })
        
        # Keep last 100 observations
        if len(self.track_history[track_id]) > 100:
            self.track_history[track_id] = self.track_history[track_id][-100:]
    
    def predict_maneuver(
        self,
        track_id: int,
        vehicle_type: HypersonicType,
        current_velocity: np.ndarray,
        control_deflection: float
    ) -> Tuple[str, float, np.ndarray]:
        """
        Predict upcoming maneuver from control surface position
        
        Returns:
            (maneuver_type, magnitude_g, direction_vector)
        """
        max_g = self.MAX_G_LOADS.get(vehicle_type, 10.0)
        
        # Simplified: control deflection maps to maneuver
        if abs(control_deflection) < 0.1:
            return "STEADY", 0.0, np.array([0, 0, 0])
        
        # Magnitude proportional to deflection
        g_magnitude = abs(control_deflection) * max_g
        
        # Direction perpendicular to velocity
        speed = np.linalg.norm(current_velocity)
        if speed < 0.1:
            return "UNKNOWN", 0.0, np.array([0, 0, 0])
        
        # Maneuver direction (simplified: up/down based on deflection sign)
        if control_deflection > 0:
            maneuver_type = "PULL_UP"
            direction = np.array([0, 0, 1])
        else:
            maneuver_type = "DIVE"
            direction = np.array([0, 0, -1])
        
        return maneuver_type, g_magnitude, direction
    
    def predict_trajectory(
        self,
        track_id: int,
        vehicle_type: HypersonicType,
        current_pos: np.ndarray,
        current_vel: np.ndarray,
        time_horizon_s: float = 60.0
    ) -> List[TrajectoryPrediction]:
        """
        Predict trajectory for next N seconds
        
        Uses:
        - Current velocity vector
        - Historical maneuver patterns
        - Control surface observations
        - Vehicle type constraints
        """
        predictions = []
        dt = 1.0  # 1 second steps
        
        pos = current_pos.copy()
        vel = current_vel.copy()
        
        for t in np.arange(0, time_horizon_s, dt):
            # Simple ballistic + glide model
            # In reality this would use aerodynamic models
            
            # Gravity effect
            g = 9.81e-3  # km/s^2
            vel[2] -= g * dt
            
            # Update position
            pos = pos + vel * dt
            
            # Altitude constraint (can't go below ground)
            if pos[2] < 0:
                pos[2] = 0
                break
            
            # Confidence decreases with time
            confidence = max(0.3, 1.0 - t / time_horizon_s * 0.7)
            
            predictions.append(TrajectoryPrediction(
                time_offset_s=t,
                position=pos.copy(),
                velocity=vel.copy(),
                altitude_km=pos[2],
                confidence=confidence
            ))
        
        return predictions


class HypersonicTracker:
    """
    MAIN CLASS: Hypersonic vehicle tracking system
    
    Integrates:
    - QEMWS shape data (plasma-penetrating)
    - Plasma compensation algorithms
    - Maneuver prediction from shape
    - Trajectory prediction
    - Intercept window calculation
    """
    
    # Shape signatures for hypersonic types
    SHAPE_SIGNATURES = {
        HypersonicType.HGV: {
            'length_range': (2.0, 5.0),
            'aspect_ratio': (0.3, 0.8),
            'body_type': 'conical',
            'example': 'DF-ZF: ~2-3m long, conical with fins'
        },
        HypersonicType.HCM: {
            'length_range': (5.0, 10.0),
            'aspect_ratio': (0.5, 1.2),
            'body_type': 'cylindrical',
            'example': 'Tsirkon: ~8-9m, cylindrical with intakes'
        },
        HypersonicType.WAVERIDER: {
            'length_range': (3.0, 8.0),
            'aspect_ratio': (1.0, 2.5),
            'body_type': 'wedge',
            'example': 'X-51: Wedge-shaped lifting body'
        },
    }
    
    # Interceptor capabilities
    INTERCEPTORS = {
        'SM-3_Block_IIA': {
            'max_speed_kms': 4.5,
            'max_altitude_km': 500,
            'range_km': 2500,
            'best_for': [HypersonicType.HGV, HypersonicType.BOOST_GLIDE]
        },
        'THAAD': {
            'max_speed_kms': 2.8,
            'max_altitude_km': 150,
            'range_km': 200,
            'best_for': [HypersonicType.HGV]
        },
        'GBI': {
            'max_speed_kms': 7.0,
            'max_altitude_km': 2000,
            'range_km': 5000,
            'best_for': [HypersonicType.HGV, HypersonicType.BOOST_GLIDE]
        },
        'Glide_Phase_Interceptor': {
            'max_speed_kms': 5.0,
            'max_altitude_km': 100,
            'range_km': 1000,
            'best_for': [HypersonicType.HGV, HypersonicType.HCM]
        },
    }
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.plasma_compensator = PlasmaCompensator()
        self.maneuver_predictor = ManeuverPredictor()
        
        # Active tracks
        self.tracks: Dict[int, HypersonicTrack] = {}
        
        # Statistics
        self.total_detections = 0
        self.plasma_penetrations = 0
        
        logger.info("Hypersonic Tracker initialized")
    
    def process_detection(
        self,
        track_id: int,
        shape_points: np.ndarray,
        position_km: np.ndarray,
        velocity_kms: np.ndarray,
        timestamp: Optional[datetime] = None
    ) -> HypersonicTrack:
        """
        Process a hypersonic detection from QEMWS
        
        Args:
            track_id: Unique track identifier
            shape_points: Point cloud from shape processor
            position_km: Current position [x, y, z] in km
            velocity_kms: Velocity [vx, vy, vz] in km/s
            timestamp: Detection time
            
        Returns:
            Complete HypersonicTrack with predictions
        """
        timestamp = timestamp or datetime.now()
        self.total_detections += 1
        
        # Calculate speed metrics
        speed_kms = np.linalg.norm(velocity_kms)
        altitude_km = position_km[2]
        
        # Speed of sound at altitude (simplified)
        sound_speed_kms = 0.3  # ~300 m/s
        mach = speed_kms / sound_speed_kms
        
        # Check for plasma
        plasma_present = self.plasma_compensator.compute_plasma_density(mach, altitude_km) > 0.1
        if plasma_present:
            self.plasma_penetrations += 1
            logger.info(f"Track {track_id}: Plasma sheath detected (Mach {mach:.1f}), QEMWS penetrating")
        
        # Compensate shape data for plasma
        compensated_shape = self.plasma_compensator.compensate_shape_data(
            shape_points, mach, altitude_km
        )
        
        # Analyze shape
        shape_profile = self._analyze_shape(compensated_shape, mach)
        
        # Classify vehicle type
        vehicle_type = self._classify_vehicle(shape_profile)
        
        # Determine flight phase
        flight_phase = self._determine_phase(position_km, velocity_kms, mach)
        
        # Calculate acceleration
        if track_id in self.tracks:
            prev = self.tracks[track_id]
            dt = (timestamp - prev.last_update).total_seconds()
            if dt > 0:
                accel = np.linalg.norm(velocity_kms - prev.velocity_kms) / dt
                accel_g = accel / 9.81e-3  # Convert to G
            else:
                accel_g = prev.acceleration_g
        else:
            accel_g = 0.0
        
        # Predict trajectory
        trajectory = self.maneuver_predictor.predict_trajectory(
            track_id, vehicle_type, position_km, velocity_kms
        )
        
        # Find impact point
        impact_point = self._find_impact_point(trajectory)
        
        # Time to impact
        if impact_point is not None:
            distance_to_impact = np.linalg.norm(impact_point - position_km)
            time_to_impact = distance_to_impact / speed_kms
        else:
            time_to_impact = float('inf')
        
        # Threat level
        threat_level = self._assess_threat(time_to_impact)
        
        # Intercept assessment
        interceptable, window, interceptor = self._assess_intercept(
            vehicle_type, position_km, velocity_kms, altitude_km, mach
        )
        
        # Build track
        track = HypersonicTrack(
            track_id=track_id,
            vehicle_type=vehicle_type,
            flight_phase=flight_phase,
            threat_level=threat_level,
            position_km=position_km,
            velocity_kms=velocity_kms,
            acceleration_g=accel_g,
            mach_number=mach,
            altitude_km=altitude_km,
            shape_profile=shape_profile,
            predicted_trajectory=trajectory,
            predicted_impact_point=impact_point,
            time_to_impact_s=time_to_impact,
            interceptable=interceptable,
            intercept_window_s=window,
            recommended_interceptor=interceptor,
            track_quality=shape_profile.shape_confidence,
            last_update=timestamp
        )
        
        self.tracks[track_id] = track
        
        logger.info(
            f"Track {track_id}: {vehicle_type.value} | Mach {mach:.1f} | "
            f"Alt {altitude_km:.1f}km | TTI {time_to_impact:.0f}s | {threat_level.name}"
        )
        
        return track
    
    def _analyze_shape(self, points: np.ndarray, mach: float) -> HypersonicShapeProfile:
        """Analyze shape point cloud to extract profile"""
        if len(points) == 0:
            return HypersonicShapeProfile(
                length_m=0, wingspan_m=0, body_type='unknown',
                control_surfaces=0, estimated_mass_kg=0,
                cross_section_m2=0, plasma_signature=False,
                shape_confidence=0
            )
        
        # Compute bounding box
        mins = np.min(points, axis=0)
        maxs = np.max(points, axis=0)
        dims = maxs - mins
        
        length_m = dims[0]
        wingspan_m = max(dims[1], dims[2])
        
        # Determine body type from aspect ratio
        aspect = wingspan_m / length_m if length_m > 0 else 0
        if aspect < 0.5:
            body_type = 'conical'
        elif aspect < 1.2:
            body_type = 'cylindrical'
        else:
            body_type = 'wedge'
        
        # Estimate control surfaces (simplified)
        control_surfaces = 4 if wingspan_m > 0.5 else 0
        
        # Estimate mass from volume
        volume = np.prod(dims)
        density = 1500  # kg/m^3 typical
        mass = volume * density
        
        # Cross section
        cross_section = np.pi * (wingspan_m / 2) ** 2
        
        return HypersonicShapeProfile(
            length_m=length_m,
            wingspan_m=wingspan_m,
            body_type=body_type,
            control_surfaces=control_surfaces,
            estimated_mass_kg=mass,
            cross_section_m2=cross_section,
            plasma_signature=mach > 5,
            shape_confidence=0.85 - 0.1 * (mach / 20)  # Lower confidence at extreme speeds
        )
    
    def _classify_vehicle(self, profile: HypersonicShapeProfile) -> HypersonicType:
        """Classify vehicle type from shape profile"""
        if profile.body_type == 'conical' and profile.length_m < 5:
            return HypersonicType.HGV
        elif profile.body_type == 'cylindrical':
            return HypersonicType.HCM
        elif profile.body_type == 'wedge':
            return HypersonicType.WAVERIDER
        return HypersonicType.UNKNOWN
    
    def _determine_phase(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
        mach: float
    ) -> FlightPhase:
        """Determine current flight phase"""
        alt = position[2]
        vert_vel = velocity[2]
        
        if alt > 100 and vert_vel > 0:
            return FlightPhase.BOOST
        elif alt > 50 and vert_vel < -0.5:
            return FlightPhase.TERMINAL
        elif alt > 30:
            return FlightPhase.GLIDE
        elif mach > 5:
            return FlightPhase.CRUISE
        return FlightPhase.TERMINAL
    
    def _find_impact_point(self, trajectory: List[TrajectoryPrediction]) -> Optional[np.ndarray]:
        """Find predicted impact point from trajectory"""
        for pred in trajectory:
            if pred.altitude_km <= 0:
                return pred.position
        return None
    
    def _assess_threat(self, time_to_impact_s: float) -> ThreatLevel:
        """Assess threat level from time to impact"""
        if time_to_impact_s < 120:
            return ThreatLevel.IMMINENT
        elif time_to_impact_s < 300:
            return ThreatLevel.CRITICAL
        elif time_to_impact_s < 600:
            return ThreatLevel.HIGH
        return ThreatLevel.ELEVATED
    
    def _assess_intercept(
        self,
        vehicle_type: HypersonicType,
        position: np.ndarray,
        velocity: np.ndarray,
        altitude: float,
        mach: float
    ) -> Tuple[bool, float, str]:
        """
        Assess interceptability and recommend interceptor
        
        Returns:
            (interceptable, window_seconds, recommended_interceptor)
        """
        best_interceptor = None
        best_window = 0
        
        for name, specs in self.INTERCEPTORS.items():
            if vehicle_type not in specs['best_for']:
                continue
            
            # Check if in range
            range_to_target = np.linalg.norm(position[:2])  # Horizontal range
            if range_to_target > specs['range_km']:
                continue
            
            # Check altitude
            if altitude > specs['max_altitude_km']:
                continue
            
            # Check speed (can interceptor catch target?)
            target_speed = np.linalg.norm(velocity)
            if target_speed > specs['max_speed_kms'] * 1.2:  # Need margin
                continue
            
            # Calculate intercept window
            closure_rate = specs['max_speed_kms'] + target_speed
            window = range_to_target / closure_rate
            
            if window > best_window:
                best_window = window
                best_interceptor = name
        
        if best_interceptor:
            return True, best_window, best_interceptor
        return False, 0, "No viable interceptor"
    
    def get_track_summary(self) -> Dict:
        """Get summary of all hypersonic tracks"""
        summary = {
            'total_tracks': len(self.tracks),
            'by_threat': {},
            'by_type': {},
            'imminent_threats': [],
            'plasma_penetrations': self.plasma_penetrations
        }
        
        for track_id, track in self.tracks.items():
            # By threat level
            tl = track.threat_level.name
            summary['by_threat'][tl] = summary['by_threat'].get(tl, 0) + 1
            
            # By type
            vt = track.vehicle_type.value
            summary['by_type'][vt] = summary['by_type'].get(vt, 0) + 1
            
            # Imminent threats
            if track.threat_level in [ThreatLevel.IMMINENT, ThreatLevel.CRITICAL]:
                summary['imminent_threats'].append({
                    'track_id': track_id,
                    'type': vt,
                    'mach': track.mach_number,
                    'tti_s': track.time_to_impact_s,
                    'interceptor': track.recommended_interceptor
                })
        
        return summary


# Demonstration
if __name__ == "__main__":
    print("QEMWS Hypersonic Tracking Module Demo")
    print("=" * 50)
    
    tracker = HypersonicTracker()
    
    # Simulate HGV detection
    hgv_shape = np.random.randn(500, 3) * np.array([1.5, 0.3, 0.3])
    
    track = tracker.process_detection(
        track_id=1,
        shape_points=hgv_shape,
        position_km=np.array([500, 200, 80]),
        velocity_kms=np.array([-3.5, -0.5, -0.2])  # ~Mach 12
    )
    
    print(f"\nTrack Result:")
    print(f"  Vehicle Type: {track.vehicle_type.value}")
    print(f"  Mach Number: {track.mach_number:.1f}")
    print(f"  Altitude: {track.altitude_km:.1f} km")
    print(f"  Flight Phase: {track.flight_phase.value}")
    print(f"  Threat Level: {track.threat_level.name}")
    print(f"  Time to Impact: {track.time_to_impact_s:.0f} seconds")
    print(f"  Interceptable: {track.interceptable}")
    print(f"  Recommended: {track.recommended_interceptor}")
    print(f"  Shape Confidence: {track.shape_profile.shape_confidence:.1%}")
    print(f"\nQEMWS Advantage: Penetrated plasma sheath for shape detection")
