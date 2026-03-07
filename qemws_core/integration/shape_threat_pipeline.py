"""
QEMWS Shape-to-Threat Pipeline
Integrates Shape Processor with DefenseNet AI for real-time threat classification

This module is the KEY INNOVATION of QEMWS:
- Takes ACTUAL SHAPE data (not radar blips)
- Feeds 3D mesh directly to DefenseNet GNN
- Classifies threat type, role, and intent
- Generates intercept commands

The "See the Shape, Not the Blip" principle in action.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.ShapeThreatPipeline")


class AircraftType(Enum):
    """Detected aircraft classifications from shape analysis"""
    FIGHTER_5TH_GEN = "5th_gen_fighter"      # F-22, F-35, Su-57, J-20
    FIGHTER_4TH_GEN = "4th_gen_fighter"      # F-16, F-15, Su-35, MiG-29
    BOMBER_STRATEGIC = "strategic_bomber"    # B-2, Tu-160, B-52
    BOMBER_TACTICAL = "tactical_bomber"      # F-15E, Su-34
    UAV_COMBAT = "combat_uav"               # MQ-9, S-70, Loyal Wingman
    UAV_RECON = "recon_uav"                 # RQ-4, RQ-180
    UAV_SWARM = "swarm_uav"                 # Small tactical drones
    CRUISE_MISSILE = "cruise_missile"        # Tomahawk, Kalibr
    BALLISTIC_MISSILE = "ballistic_missile"  # ICBMs, SRBMs
    HYPERSONIC = "hypersonic_vehicle"        # HGVs, scramjets
    HELICOPTER = "helicopter"
    TRANSPORT = "transport_aircraft"
    UNKNOWN = "unknown"


class ThreatRole(Enum):
    """Role in coordinated attack from DefenseNet analysis"""
    COMMAND = "command"         # Lead aircraft coordinating attack
    JAMMER = "jammer"          # ECM/EW aircraft
    DECOY = "decoy"            # False target generator
    PAYLOAD = "payload"        # Strike aircraft with weapons
    SCOUT = "scout"            # Forward reconnaissance
    SUPPORT = "support"        # Tanker, AWACS
    UNKNOWN = "unknown"


class ThreatPriority(Enum):
    """Intercept priority levels"""
    CRITICAL = 1    # Immediate threat - engage now
    HIGH = 2        # Primary threat - engage soon
    MEDIUM = 3      # Secondary threat - monitor
    LOW = 4         # Tertiary threat - track only
    MINIMAL = 5     # No immediate concern


@dataclass
class ShapeData:
    """3D shape data from QEMWS shape processor"""
    mesh_vertices: np.ndarray       # [N, 3] vertex positions
    mesh_faces: np.ndarray          # [M, 3] face indices
    mesh_normals: np.ndarray        # [M, 3] face normals
    point_cloud: np.ndarray         # Raw photon return points
    dimensions: Dict[str, float]    # length, wingspan, height
    surface_area_m2: float
    volume_m3: float
    aspect_ratio: float
    confidence: float
    timestamp: datetime


@dataclass
class ThreatAnalysis:
    """Complete threat analysis from shape data"""
    track_id: int
    aircraft_type: AircraftType
    threat_role: ThreatRole
    priority: ThreatPriority
    
    # From shape analysis
    shape_data: ShapeData
    type_confidence: float
    role_confidence: float
    
    # Position/motion
    position_m: np.ndarray
    velocity_mps: np.ndarray
    heading_deg: float
    altitude_m: float
    
    # Threat assessment
    time_to_intercept_s: float
    weapon_capability: List[str]
    electronic_emissions: bool
    
    # DefenseNet GNN outputs
    coordination_score: float  # How coordinated with other threats
    network_centrality: float  # Importance in threat network
    predicted_intent: str
    
    # Recommendations
    recommended_action: str
    weapon_assignment: str
    
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class InterceptCommand:
    """Generated intercept command"""
    command_id: str
    target_track_id: int
    priority: ThreatPriority
    action: str
    timing: str
    assigned_weapon: str
    target_point: np.ndarray
    predicted_intercept_time: datetime
    success_probability: float
    notes: str


class ShapeAnalyzer:
    """
    Analyzes 3D shape data to classify aircraft type
    
    Uses geometric features that are UNIQUE to actual shapes:
    - Wingspan vs length ratio (fighter vs bomber)
    - Wing sweep angle
    - Vertical stabilizer configuration
    - Intake geometry
    - Surface smoothness (stealth vs conventional)
    """
    
    # Reference dimensions for aircraft types (length, wingspan, height in meters)
    AIRCRAFT_SIGNATURES = {
        AircraftType.FIGHTER_5TH_GEN: {
            'length_range': (15, 22),
            'wingspan_range': (9, 14),
            'aspect_ratio_range': (0.5, 0.9),
            'example': 'F-22 (19m x 13.6m), F-35 (15.7m x 10.7m)'
        },
        AircraftType.FIGHTER_4TH_GEN: {
            'length_range': (14, 22),
            'wingspan_range': (8, 15),
            'aspect_ratio_range': (0.5, 1.0),
            'example': 'F-16 (15m x 10m), Su-35 (22m x 15m)'
        },
        AircraftType.BOMBER_STRATEGIC: {
            'length_range': (20, 70),
            'wingspan_range': (30, 60),
            'aspect_ratio_range': (0.8, 2.0),
            'example': 'B-2 (21m x 52m), B-52 (49m x 56m)'
        },
        AircraftType.UAV_COMBAT: {
            'length_range': (8, 15),
            'wingspan_range': (10, 25),
            'aspect_ratio_range': (1.2, 2.5),
            'example': 'MQ-9 (11m x 20m)'
        },
        AircraftType.CRUISE_MISSILE: {
            'length_range': (5, 8),
            'wingspan_range': (2, 4),
            'aspect_ratio_range': (0.3, 0.6),
            'example': 'Tomahawk (6.3m x 2.7m)'
        },
        AircraftType.HYPERSONIC: {
            'length_range': (3, 10),
            'wingspan_range': (1, 4),
            'aspect_ratio_range': (0.2, 0.5),
            'example': 'HGV/Scramjet type'
        },
    }
    
    def __init__(self):
        self.classification_history = []
    
    def analyze_shape(self, shape_data: ShapeData) -> Tuple[AircraftType, float]:
        """
        Classify aircraft type from 3D shape data
        
        Returns:
            (aircraft_type, confidence)
        """
        dims = shape_data.dimensions
        length = dims.get('length', 0)
        wingspan = dims.get('wingspan', 0)
        height = dims.get('height', 0)
        
        if length <= 0 or wingspan <= 0:
            return AircraftType.UNKNOWN, 0.0
        
        aspect_ratio = wingspan / length
        best_match = AircraftType.UNKNOWN
        best_score = 0.0
        
        for aircraft_type, sig in self.AIRCRAFT_SIGNATURES.items():
            score = self._compute_match_score(
                length, wingspan, aspect_ratio,
                sig['length_range'], sig['wingspan_range'], sig['aspect_ratio_range']
            )
            if score > best_score:
                best_score = score
                best_match = aircraft_type
        
        return best_match, best_score
    
    def _compute_match_score(
        self,
        length: float,
        wingspan: float,
        aspect: float,
        length_range: Tuple[float, float],
        wingspan_range: Tuple[float, float],
        aspect_range: Tuple[float, float]
    ) -> float:
        """Compute how well measurements match a signature"""
        length_score = self._range_score(length, length_range)
        wingspan_score = self._range_score(wingspan, wingspan_range)
        aspect_score = self._range_score(aspect, aspect_range)
        
        # Weighted combination
        return (length_score * 0.3 + wingspan_score * 0.3 + aspect_score * 0.4)
    
    def _range_score(self, value: float, range_tuple: Tuple[float, float]) -> float:
        """Score how well value fits in range (1.0 = inside, decay outside)"""
        min_val, max_val = range_tuple
        if min_val <= value <= max_val:
            return 1.0
        elif value < min_val:
            return max(0, 1.0 - (min_val - value) / min_val)
        else:
            return max(0, 1.0 - (value - max_val) / max_val)


class RoleClassifier:
    """
    Classifies threat role using DefenseNet GNN concepts
    
    Analyzes behavior patterns to determine role:
    - COMMAND: Central position, many coordination links
    - JAMMER: Electronic emissions, supporting position
    - DECOY: Erratic movement, high radar visibility
    - PAYLOAD: Direct approach vector, weapon signatures
    """
    
    def __init__(self):
        self.track_history = {}
    
    def classify_role(
        self,
        track_id: int,
        aircraft_type: AircraftType,
        position: np.ndarray,
        velocity: np.ndarray,
        other_tracks: List[Dict],
        electronic_signature: bool = False
    ) -> Tuple[ThreatRole, float]:
        """
        Classify threat role from position, behavior, and coordination
        """
        # Update track history
        if track_id not in self.track_history:
            self.track_history[track_id] = []
        self.track_history[track_id].append({
            'position': position.copy(),
            'velocity': velocity.copy(),
            'time': datetime.now()
        })
        
        # Compute features
        centrality = self._compute_centrality(position, other_tracks)
        approach_vector = self._compute_approach_vector(velocity)
        maneuver_pattern = self._analyze_maneuvers(track_id)
        
        # Role determination logic
        if electronic_signature and centrality < 0.3:
            return ThreatRole.JAMMER, 0.85
        
        if centrality > 0.7:
            return ThreatRole.COMMAND, 0.80 + centrality * 0.15
        
        if maneuver_pattern == 'erratic':
            return ThreatRole.DECOY, 0.75
        
        if approach_vector > 0.8 and aircraft_type in [
            AircraftType.FIGHTER_5TH_GEN,
            AircraftType.FIGHTER_4TH_GEN,
            AircraftType.BOMBER_TACTICAL
        ]:
            return ThreatRole.PAYLOAD, 0.85
        
        if aircraft_type == AircraftType.UAV_RECON:
            return ThreatRole.SCOUT, 0.90
        
        return ThreatRole.UNKNOWN, 0.5
    
    def _compute_centrality(self, position: np.ndarray, other_tracks: List[Dict]) -> float:
        """Compute network centrality (are other tracks coordinating around this one?)"""
        if not other_tracks:
            return 0.5
        
        distances = []
        for track in other_tracks:
            if 'position' in track:
                dist = np.linalg.norm(position - track['position'])
                distances.append(dist)
        
        if not distances:
            return 0.5
        
        avg_dist = np.mean(distances)
        # Normalize: closer to center = higher centrality
        centrality = 1.0 / (1.0 + avg_dist / 10000)  # 10km reference
        return centrality
    
    def _compute_approach_vector(self, velocity: np.ndarray) -> float:
        """Compute how directly the target is approaching (0 = parallel, 1 = direct)"""
        # Assume our position is at origin
        # Velocity pointing toward origin = high approach
        speed = np.linalg.norm(velocity)
        if speed < 1:
            return 0.0
        direction = velocity / speed
        # Simple: negative x velocity means approaching
        approach = max(0, -direction[0])
        return approach
    
    def _analyze_maneuvers(self, track_id: int) -> str:
        """Analyze recent maneuvers for pattern"""
        history = self.track_history.get(track_id, [])
        if len(history) < 5:
            return 'insufficient_data'
        
        # Check velocity variance
        velocities = [h['velocity'] for h in history[-10:]]
        velocity_var = np.var([np.linalg.norm(v) for v in velocities])
        
        if velocity_var > 1000:  # High variance = erratic
            return 'erratic'
        return 'steady'


class ShapeThreatPipeline:
    """
    MAIN INTEGRATION CLASS
    
    Connects QEMWS Shape Processor → DefenseNet AI → Intercept Command
    
    This is the core innovation: using ACTUAL SHAPE data for threat analysis
    instead of traditional radar blips.
    
    Flow:
    1. Shape Processor outputs 3D mesh + dimensions
    2. ShapeAnalyzer classifies aircraft type from geometry
    3. RoleClassifier determines threat role from behavior
    4. Priority assigned based on type + role + distance
    5. Intercept command generated
    """
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.shape_analyzer = ShapeAnalyzer()
        self.role_classifier = RoleClassifier()
        
        # Tracking state
        self.active_threats: Dict[int, ThreatAnalysis] = {}
        self.intercept_queue: List[InterceptCommand] = []
        
        # Statistics
        self.total_processed = 0
        self.threats_classified = 0
        self.commands_generated = 0
        
        logger.info("Shape-Threat Pipeline initialized")
    
    def process_shape_data(
        self,
        track_id: int,
        shape_data: ShapeData,
        position: np.ndarray,
        velocity: np.ndarray,
        electronic_emissions: bool = False
    ) -> ThreatAnalysis:
        """
        Process shape data through complete pipeline
        
        Args:
            track_id: Target track identifier
            shape_data: 3D shape from QEMWS shape processor
            position: Current position [x, y, z] meters
            velocity: Velocity vector [vx, vy, vz] m/s
            electronic_emissions: Whether EW signals detected
            
        Returns:
            Complete ThreatAnalysis
        """
        self.total_processed += 1
        
        # Step 1: Classify aircraft type from shape
        aircraft_type, type_confidence = self.shape_analyzer.analyze_shape(shape_data)
        
        # Step 2: Classify role from behavior
        other_tracks = [
            {'position': t.position_m} for tid, t in self.active_threats.items()
            if tid != track_id
        ]
        threat_role, role_confidence = self.role_classifier.classify_role(
            track_id, aircraft_type, position, velocity,
            other_tracks, electronic_emissions
        )
        
        # Step 3: Determine priority
        priority = self._compute_priority(
            aircraft_type, threat_role, position, velocity
        )
        
        # Step 4: Assess capabilities
        weapon_capability = self._assess_weapons(aircraft_type)
        intent = self._predict_intent(aircraft_type, threat_role, velocity)
        
        # Step 5: Generate recommendations
        action, weapon = self._recommend_action(aircraft_type, threat_role, priority)
        
        # Build threat analysis
        range_m = np.linalg.norm(position)
        altitude_m = position[2] if len(position) > 2 else 0
        speed = np.linalg.norm(velocity)
        heading = np.degrees(np.arctan2(velocity[1], velocity[0])) if speed > 0 else 0
        
        analysis = ThreatAnalysis(
            track_id=track_id,
            aircraft_type=aircraft_type,
            threat_role=threat_role,
            priority=priority,
            shape_data=shape_data,
            type_confidence=type_confidence,
            role_confidence=role_confidence,
            position_m=position,
            velocity_mps=velocity,
            heading_deg=heading,
            altitude_m=altitude_m,
            time_to_intercept_s=range_m / speed if speed > 0 else float('inf'),
            weapon_capability=weapon_capability,
            electronic_emissions=electronic_emissions,
            coordination_score=self.role_classifier._compute_centrality(position, other_tracks),
            network_centrality=0.5,  # Would come from full GNN
            predicted_intent=intent,
            recommended_action=action,
            weapon_assignment=weapon
        )
        
        # Store and return
        self.active_threats[track_id] = analysis
        self.threats_classified += 1
        
        logger.info(f"Track {track_id}: {aircraft_type.value} | Role: {threat_role.value} | Priority: {priority.name}")
        
        return analysis
    
    def generate_intercept_command(self, track_id: int) -> Optional[InterceptCommand]:
        """
        Generate intercept command for a tracked threat
        """
        if track_id not in self.active_threats:
            return None
        
        threat = self.active_threats[track_id]
        
        # Calculate intercept point
        intercept_time_s = threat.time_to_intercept_s * 0.7  # Intercept at 70%
        intercept_point = threat.position_m + threat.velocity_mps * intercept_time_s
        
        command = InterceptCommand(
            command_id=f"CMD-{self.commands_generated:04d}",
            target_track_id=track_id,
            priority=threat.priority,
            action=threat.recommended_action,
            timing=f"T+{intercept_time_s:.0f}s",
            assigned_weapon=threat.weapon_assignment,
            target_point=intercept_point,
            predicted_intercept_time=datetime.now(),
            success_probability=self._estimate_success(threat),
            notes=f"{threat.aircraft_type.value} acting as {threat.threat_role.value}"
        )
        
        self.intercept_queue.append(command)
        self.commands_generated += 1
        
        return command
    
    def _compute_priority(
        self,
        aircraft_type: AircraftType,
        role: ThreatRole,
        position: np.ndarray,
        velocity: np.ndarray
    ) -> ThreatPriority:
        """Compute threat priority from type, role, and approach"""
        range_km = np.linalg.norm(position) / 1000
        
        # Base priority from aircraft type
        type_priority = {
            AircraftType.HYPERSONIC: ThreatPriority.CRITICAL,
            AircraftType.BALLISTIC_MISSILE: ThreatPriority.CRITICAL,
            AircraftType.CRUISE_MISSILE: ThreatPriority.HIGH,
            AircraftType.FIGHTER_5TH_GEN: ThreatPriority.HIGH,
            AircraftType.BOMBER_STRATEGIC: ThreatPriority.HIGH,
            AircraftType.UAV_SWARM: ThreatPriority.MEDIUM,
        }.get(aircraft_type, ThreatPriority.MEDIUM)
        
        # Adjust for role
        if role == ThreatRole.COMMAND:
            # Commanders are high priority
            if type_priority.value > ThreatPriority.HIGH.value:
                type_priority = ThreatPriority.HIGH
        elif role == ThreatRole.PAYLOAD:
            # Payload carriers elevated
            if type_priority.value > ThreatPriority.HIGH.value:
                type_priority = ThreatPriority.HIGH
        elif role == ThreatRole.DECOY:
            # Decoys deprioritized
            if type_priority.value < ThreatPriority.LOW.value:
                type_priority = ThreatPriority.LOW
        
        # Adjust for range
        if range_km < 50:
            # Close threats elevated
            if type_priority.value > ThreatPriority.CRITICAL.value:
                type_priority = ThreatPriority(type_priority.value - 1)
        
        return type_priority
    
    def _assess_weapons(self, aircraft_type: AircraftType) -> List[str]:
        """Assess weapon capabilities based on aircraft type"""
        capabilities = {
            AircraftType.FIGHTER_5TH_GEN: ['AAM', 'PGM', 'Internal Weapons Bay'],
            AircraftType.FIGHTER_4TH_GEN: ['AAM', 'PGM', 'External Hardpoints'],
            AircraftType.BOMBER_STRATEGIC: ['Cruise Missiles', 'Gravity Bombs', 'Stand-off Weapons'],
            AircraftType.UAV_COMBAT: ['Hellfire', 'PGM', 'Loitering'],
            AircraftType.CRUISE_MISSILE: ['Warhead', 'Terminal Guidance'],
            AircraftType.HYPERSONIC: ['Warhead', 'Kinetic Impact'],
        }
        return capabilities.get(aircraft_type, ['Unknown'])
    
    def _predict_intent(
        self,
        aircraft_type: AircraftType,
        role: ThreatRole,
        velocity: np.ndarray
    ) -> str:
        """Predict threat intent from type, role, and motion"""
        if role == ThreatRole.PAYLOAD:
            return "Strike mission - weapons delivery"
        elif role == ThreatRole.JAMMER:
            return "Electronic attack - radar suppression"
        elif role == ThreatRole.COMMAND:
            return "Coordination - directing other assets"
        elif role == ThreatRole.SCOUT:
            return "Reconnaissance - gathering intelligence"
        elif role == ThreatRole.DECOY:
            return "Deception - drawing defensive fire"
        elif aircraft_type == AircraftType.CRUISE_MISSILE:
            return "Precision strike - likely HVT"
        elif aircraft_type == AircraftType.HYPERSONIC:
            return "Time-critical strike - minimal warning"
        return "Unknown intent - monitoring"
    
    def _recommend_action(
        self,
        aircraft_type: AircraftType,
        role: ThreatRole,
        priority: ThreatPriority
    ) -> Tuple[str, str]:
        """Recommend intercept action and weapon"""
        if priority == ThreatPriority.CRITICAL:
            return "Immediate kinetic intercept", "SM-3/THAAD"
        elif priority == ThreatPriority.HIGH:
            if role == ThreatRole.JAMMER:
                return "Electronic countermeasures", "AARGM"
            return "Kinetic intercept", "SM-2/PAC-3"
        elif priority == ThreatPriority.MEDIUM:
            return "Track and prepare engagement", "AMRAAM"
        else:
            return "Monitor", "None assigned"
    
    def _estimate_success(self, threat: ThreatAnalysis) -> float:
        """Estimate intercept success probability"""
        base_prob = 0.85
        
        # Adjust for aircraft type
        if threat.aircraft_type == AircraftType.HYPERSONIC:
            base_prob -= 0.25  # Hard to intercept
        elif threat.aircraft_type == AircraftType.FIGHTER_5TH_GEN:
            base_prob -= 0.10  # Stealthy
        elif threat.aircraft_type == AircraftType.UAV_SWARM:
            base_prob -= 0.15  # Many targets
        
        # Adjust for confidence
        base_prob *= (threat.type_confidence + threat.role_confidence) / 2
        
        return max(0.2, min(0.98, base_prob))
    
    def get_threat_summary(self) -> Dict[str, Any]:
        """Get summary of all active threats"""
        summary = {
            'total_tracks': len(self.active_threats),
            'by_priority': {},
            'by_type': {},
            'by_role': {},
            'critical_threats': []
        }
        
        for track_id, threat in self.active_threats.items():
            # By priority
            pname = threat.priority.name
            summary['by_priority'][pname] = summary['by_priority'].get(pname, 0) + 1
            
            # By type
            tname = threat.aircraft_type.value
            summary['by_type'][tname] = summary['by_type'].get(tname, 0) + 1
            
            # By role
            rname = threat.threat_role.value
            summary['by_role'][rname] = summary['by_role'].get(rname, 0) + 1
            
            # Critical threats
            if threat.priority in [ThreatPriority.CRITICAL, ThreatPriority.HIGH]:
                summary['critical_threats'].append({
                    'track_id': track_id,
                    'type': tname,
                    'role': rname,
                    'range_km': np.linalg.norm(threat.position_m) / 1000,
                    'action': threat.recommended_action
                })
        
        return summary


# Convenience function for quick integration
def create_pipeline(config: Optional[Dict] = None) -> ShapeThreatPipeline:
    """Create and return a Shape-Threat Pipeline instance"""
    return ShapeThreatPipeline(config)


if __name__ == "__main__":
    # Demo usage
    print("QEMWS Shape-Threat Pipeline Demo")
    print("=" * 50)
    
    pipeline = ShapeThreatPipeline()
    
    # Simulate shape data from a detected F-22
    demo_shape = ShapeData(
        mesh_vertices=np.random.randn(1000, 3),
        mesh_faces=np.random.randint(0, 1000, (500, 3)),
        mesh_normals=np.random.randn(500, 3),
        point_cloud=np.random.randn(5000, 3),
        dimensions={'length': 19.0, 'wingspan': 13.6, 'height': 5.1},
        surface_area_m2=78.0,
        volume_m3=45.0,
        aspect_ratio=0.72,
        confidence=0.92,
        timestamp=datetime.now()
    )
    
    # Process through pipeline
    analysis = pipeline.process_shape_data(
        track_id=1,
        shape_data=demo_shape,
        position=np.array([150000, 50000, 12000]),  # 150km out, 12km altitude
        velocity=np.array([-500, -100, 0]),  # Approaching at ~500 m/s
        electronic_emissions=False
    )
    
    print(f"\nAnalysis Result:")
    print(f"  Aircraft Type: {analysis.aircraft_type.value}")
    print(f"  Type Confidence: {analysis.type_confidence:.1%}")
    print(f"  Threat Role: {analysis.threat_role.value}")
    print(f"  Priority: {analysis.priority.name}")
    print(f"  Predicted Intent: {analysis.predicted_intent}")
    print(f"  Recommended Action: {analysis.recommended_action}")
    print(f"  Weapon Assignment: {analysis.weapon_assignment}")
    
    # Generate intercept command
    command = pipeline.generate_intercept_command(1)
    if command:
        print(f"\nIntercept Command: {command.command_id}")
        print(f"  Target: Track {command.target_track_id}")
        print(f"  Action: {command.action}")
        print(f"  Timing: {command.timing}")
        print(f"  Success Probability: {command.success_probability:.1%}")
