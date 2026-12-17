"""
QEMWS Quantum-Enhanced Attack Pattern Recognition
=================================================
Integrates Defensenet-style GNN threat analysis with quantum classification.

This module provides:
1. Multi-target coordination detection
2. Attack pattern recognition (saturation, pincer, feint)
3. Quantum-enhanced threat classification
4. Real-time tactical assessment

Architecture:
    QEMWS Multi-Target Tracker → Feature Extraction → Quantum GNN → Pattern Classification
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Any
from enum import Enum, auto
from collections import deque
import logging

# Quantum imports
import cirq

logger = logging.getLogger("QEMWS.Tactical.AttackPattern")


# =============================================================================
# ATTACK PATTERN CLASSIFICATIONS
# =============================================================================

class AttackPattern(Enum):
    """Recognized attack patterns"""
    SATURATION = auto()       # Multiple simultaneous threats (swarm/MIRV)
    PINCER = auto()           # Coordinated flanking attack
    FEINT = auto()            # Decoy distracting from main attack
    SEQUENTIAL = auto()       # Timed attack waves
    STANDOFF = auto()         # Long-range cruise missile attack
    HYPERSONIC = auto()       # High-speed terminal approach
    MIXED_DOMAIN = auto()     # Combined air/surface/cyber
    STEALTH_PENETRATION = auto()  # Low-observable infiltration
    UNKNOWN = auto()


class ThreatRole(Enum):
    """Role of threat in coordinated attack"""
    JAMMER = auto()           # Electronic warfare/suppression
    DECOY = auto()            # Distraction/false target
    COMMAND = auto()          # C2 node/leader
    PAYLOAD = auto()          # Main attack asset
    SCOUT = auto()            # Reconnaissance
    ESCORT = auto()           # Defensive escort


class CoordinationType(Enum):
    """How threats are coordinating"""
    SPATIAL = auto()          # Formation/geometry
    TEMPORAL = auto()         # Timed sequence
    SPECTRAL = auto()         # RF/emission coordination
    KINEMATIC = auto()        # Velocity/heading sync
    NONE = auto()


# =============================================================================
# DATA STRUCTURES
# =============================================================================

@dataclass
class SimulatedTarget:
    """Simulated multi-domain target compatible with pattern analyzer and tests."""
    id: int
    position: np.ndarray      # [x, y, z] in meters
    velocity: np.ndarray      # [vx, vy, vz] in m/s
    acceleration: Optional[np.ndarray] = None  # [ax, ay, az] in m/s^2
    rcs: float = 1.0          # Radar cross section (m^2)
    platform_type: str = "unknown"
    target_type: Optional[str] = None
    role: ThreatRole = ThreatRole.PAYLOAD

    def __post_init__(self):
        if self.acceleration is None:
            self.acceleration = np.zeros(3, dtype=float)
        if self.target_type is not None and self.platform_type == "unknown":
            self.platform_type = self.target_type
        elif self.target_type is None:
            self.target_type = self.platform_type

    def get_position(self) -> np.ndarray:
        return self.position

    def get_velocity(self) -> np.ndarray:
        return self.velocity

    def update(self, dt: float):
        self.velocity = self.velocity.astype(float) + self.acceleration * dt
        self.position = self.position.astype(float) + self.velocity * dt


@dataclass
class ThreatNode:
    """Single threat in the network"""
    track_id: int
    position: np.ndarray       # [x, y, z] km
    velocity: np.ndarray       # [vx, vy, vz] m/s
    acceleration: np.ndarray   # [ax, ay, az] m/s²
    
    # Radar signature
    rcs: float = 1.0           # Radar cross section m²
    signature_variance: float = 0.1  # How much RCS varies
    
    # Classification
    platform_type: str = "unknown"
    role: ThreatRole = ThreatRole.PAYLOAD
    threat_level: float = 0.5  # 0-1
    
    # Temporal
    age_seconds: float = 0.0
    maneuver_count: int = 0
    
    # Features for GNN
    def get_feature_vector(self) -> np.ndarray:
        """Extract 16-dim feature vector"""
        speed = np.linalg.norm(self.velocity)
        accel = np.linalg.norm(self.acceleration)
        
        # Heading angles
        if speed > 1e-6:
            az = np.arctan2(self.velocity[1], self.velocity[0])
            el = np.arcsin(np.clip(self.velocity[2] / speed, -1, 1))
        else:
            az, el = 0.0, 0.0
        
        return np.array([
            self.position[0] / 500,  # Normalized x
            self.position[1] / 500,  # Normalized y
            self.position[2] / 50,   # Normalized z (altitude)
            speed / 3000,            # Normalized speed (Mach ~10)
            accel / 100,             # Normalized acceleration
            np.sin(az), np.cos(az),  # Heading vector
            np.sin(el), np.cos(el),
            np.log10(max(self.rcs, 0.001)) / 2 + 1,  # Log RCS normalized
            self.signature_variance,
            self.threat_level,
            float(self.role.value) / 6,  # Role encoding
            self.age_seconds / 60,    # Time factor
            self.maneuver_count / 10,
            1.0 if self.platform_type != "unknown" else 0.0
        ])


@dataclass
class CoordinationEdge:
    """Edge between two threats showing coordination"""
    source_id: int
    target_id: int
    
    # Coordination metrics
    distance_km: float
    relative_velocity: float   # Closing/opening rate
    heading_similarity: float  # Cosine similarity of headings
    time_to_intercept: float   # If converging
    
    # Detected coordination types
    coordination_types: List[CoordinationType] = field(default_factory=list)
    coordination_strength: float = 0.0


@dataclass
class AttackNetworkState:
    """Complete state of detected attack network"""
    timestamp: float
    threats: Dict[int, ThreatNode]
    edges: List[CoordinationEdge]
    
    # Pattern assessment
    detected_pattern: AttackPattern = AttackPattern.UNKNOWN
    pattern_confidence: float = 0.0
    pattern_phase: str = "unknown"
    
    # Threat summary
    total_threat_level: float = 0.0
    estimated_targets: List[str] = field(default_factory=list)
    
    # Time estimates
    time_to_impact_seconds: float = float('inf')
    decision_window_seconds: float = float('inf')


# =============================================================================
# QUANTUM PATTERN CLASSIFIER
# =============================================================================

class QuantumPatternClassifier:
    """
    Quantum-enhanced attack pattern classification.
    
    Uses variational quantum circuits for pattern recognition:
    - Encodes threat features into quantum state
    - Applies parameterized rotations
    - Measures to get classification probabilities
    """
    
    def __init__(self, n_qubits: int = 4):
        self.n_qubits = n_qubits
        self.qubits = cirq.LineQubit.range(n_qubits)
        self.simulator = cirq.Simulator()
        
        # Pattern encoding for 8 attack types
        self.pattern_names = [
            AttackPattern.SATURATION,
            AttackPattern.PINCER,
            AttackPattern.FEINT,
            AttackPattern.SEQUENTIAL,
            AttackPattern.STANDOFF,
            AttackPattern.HYPERSONIC,
            AttackPattern.MIXED_DOMAIN,
            AttackPattern.STEALTH_PENETRATION
        ]
        
        logger.info(f"Quantum pattern classifier initialized: {n_qubits} qubits")
    
    def encode_features(self, features: np.ndarray) -> cirq.Circuit:
        """Encode classical features into quantum state using angle encoding"""
        circuit = cirq.Circuit()
        
        # Normalize features to [0, 2π]
        normalized = (features - features.min()) / (features.max() - features.min() + 1e-8)
        angles = normalized * 2 * np.pi
        
        # Encode into RY rotations on each qubit
        for i, q in enumerate(self.qubits):
            if i < len(angles):
                circuit.append(cirq.ry(angles[i])(q))
            else:
                circuit.append(cirq.H(q))  # Superposition for unused qubits
        
        return circuit
    
    def variational_layer(self, params: np.ndarray) -> cirq.Circuit:
        """Parameterized variational circuit layer"""
        circuit = cirq.Circuit()
        
        # Single-qubit rotations
        for i, q in enumerate(self.qubits):
            idx = i * 3
            if idx + 2 < len(params):
                circuit.append([
                    cirq.rx(params[idx])(q),
                    cirq.ry(params[idx + 1])(q),
                    cirq.rz(params[idx + 2])(q)
                ])
        
        # Entangling layer (circular CNOT)
        for i in range(self.n_qubits):
            j = (i + 1) % self.n_qubits
            circuit.append(cirq.CNOT(self.qubits[i], self.qubits[j]))
        
        return circuit
    
    def classify_pattern(
        self,
        features: np.ndarray,
        shots: int = 1000
    ) -> Tuple[AttackPattern, float, Dict[AttackPattern, float]]:
        """
        Classify attack pattern using quantum circuit.
        
        Args:
            features: Aggregated threat network features
            shots: Number of measurement shots
            
        Returns:
            Tuple of (best_pattern, confidence, all_probabilities)
        """
        # Build circuit
        circuit = cirq.Circuit()
        
        # Feature encoding
        circuit += self.encode_features(features[:self.n_qubits])
        
        # Variational layers (using fixed "trained" parameters)
        # In production, these would be optimized via training
        params = self._get_pretrained_params()
        circuit += self.variational_layer(params)
        
        # Additional layer for better expressivity
        circuit += self.variational_layer(params * 0.5)
        
        # Measurement
        circuit.append(cirq.measure(*self.qubits, key='result'))
        
        # Run circuit
        result = self.simulator.run(circuit, repetitions=shots)
        counts = result.histogram(key='result')
        
        # Convert measurement outcomes to pattern probabilities
        probabilities = {}
        for pattern_idx, pattern in enumerate(self.pattern_names):
            # Map pattern to expected bitstring
            expected_bits = pattern_idx % (2 ** self.n_qubits)
            prob = counts.get(expected_bits, 0) / shots
            probabilities[pattern] = prob
        
        # Normalize probabilities
        total = sum(probabilities.values())
        if total > 0:
            probabilities = {k: v/total for k, v in probabilities.items()}
        
        # Get best pattern
        best_pattern = max(probabilities, key=probabilities.get)
        confidence = probabilities[best_pattern]
        
        return best_pattern, confidence, probabilities
    
    def _get_pretrained_params(self) -> np.ndarray:
        """
        Get pre-trained variational parameters.
        
        In a real system, these would be learned from training data.
        These are tuned for the attack pattern classification task.
        """
        # Parameters optimized for pattern detection
        # 12 params per layer (3 per qubit * 4 qubits)
        return np.array([
            0.5, 1.2, 0.3,    # Qubit 0: rx, ry, rz
            1.1, 0.8, 0.6,    # Qubit 1
            0.7, 1.5, 0.2,    # Qubit 2
            1.3, 0.4, 1.0     # Qubit 3
        ])


# =============================================================================
# COORDINATION DETECTOR
# =============================================================================

class CoordinationDetector:
    """Detects coordination between threats"""
    
    # Thresholds for coordination detection
    SPATIAL_THRESHOLD_KM = 50.0       # Within formation range
    HEADING_SIMILARITY_THRESHOLD = 0.8  # Cosine similarity
    VELOCITY_SYNC_THRESHOLD = 50.0    # m/s difference
    TIME_CORRELATION_SEC = 5.0        # Temporal sync window
    
    def __init__(self):
        # History for temporal correlation
        self._position_history: Dict[int, deque] = {}
        self._max_history = 60  # 60 time steps
        
    def analyze_coordination(
        self,
        threats: Dict[int, ThreatNode]
    ) -> List[CoordinationEdge]:
        """
        Analyze all threat pairs for coordination.
        
        Args:
            threats: Dictionary of threat nodes
            
        Returns:
            List of detected coordination edges
        """
        edges = []
        threat_list = list(threats.values())
        
        for i, t1 in enumerate(threat_list):
            for t2 in threat_list[i+1:]:
                edge = self._analyze_pair(t1, t2)
                if edge.coordination_strength > 0.2:  # Minimum threshold
                    edges.append(edge)
        
        return edges
    
    def _analyze_pair(self, t1: ThreatNode, t2: ThreatNode) -> CoordinationEdge:
        """Analyze coordination between two threats"""
        # Calculate basic metrics
        distance = np.linalg.norm(t1.position - t2.position)
        
        # Relative velocity (closing rate)
        rel_pos = t2.position - t1.position
        rel_vel = t2.velocity - t1.velocity
        if distance > 1e-6:
            closing_rate = -np.dot(rel_pos, rel_vel) / (distance * 1000)  # km/s
        else:
            closing_rate = 0.0
        
        # Heading similarity
        speed1 = np.linalg.norm(t1.velocity)
        speed2 = np.linalg.norm(t2.velocity)
        if speed1 > 1 and speed2 > 1:
            heading_sim = np.dot(t1.velocity, t2.velocity) / (speed1 * speed2)
        else:
            heading_sim = 0.0
        
        # Time to intercept (if converging)
        if closing_rate > 0:
            tti = distance / (closing_rate * 3600)  # hours
        else:
            tti = float('inf')
        
        # Detect coordination types
        coord_types = []
        strength = 0.0
        
        # Spatial coordination (formation)
        if distance < self.SPATIAL_THRESHOLD_KM:
            coord_types.append(CoordinationType.SPATIAL)
            strength += 0.3 * (1 - distance / self.SPATIAL_THRESHOLD_KM)
        
        # Kinematic coordination (parallel heading/speed match)
        if heading_sim > self.HEADING_SIMILARITY_THRESHOLD:
            coord_types.append(CoordinationType.KINEMATIC)
            strength += 0.3 * heading_sim
        
        # Velocity synchronization
        speed_diff = abs(speed1 - speed2)
        if speed_diff < self.VELOCITY_SYNC_THRESHOLD:
            strength += 0.2 * (1 - speed_diff / self.VELOCITY_SYNC_THRESHOLD)
        
        # Converging pattern (pincer detection)
        if closing_rate > 100 and heading_sim < -0.5:
            coord_types.append(CoordinationType.TEMPORAL)
            strength += 0.3
        
        return CoordinationEdge(
            source_id=t1.track_id,
            target_id=t2.track_id,
            distance_km=distance,
            relative_velocity=closing_rate,
            heading_similarity=heading_sim,
            time_to_intercept=tti,
            coordination_types=coord_types,
            coordination_strength=min(1.0, strength)
        )


# =============================================================================
# MAIN ATTACK PATTERN ANALYZER
# =============================================================================

class QuantumAttackPatternAnalyzer:
    """
    Main attack pattern recognition system.
    
    Integrates:
    - QEMWS multi-target tracking data
    - Coordination detection
    - Quantum-enhanced pattern classification
    - Tactical assessment
    """
    
    def __init__(self, use_quantum: bool = True):
        self.use_quantum = use_quantum
        
        # Components
        self.coord_detector = CoordinationDetector()
        self.quantum_classifier = QuantumPatternClassifier() if use_quantum else None
        
        # State history
        self._history: deque = deque(maxlen=100)
        self._current_state: Optional[AttackNetworkState] = None
        
        # Pattern-specific detectors
        self._saturation_threshold = 3    # Min threats for saturation
        self._pincer_angle_threshold = 90  # Degrees
        
        logger.info(f"Attack Pattern Analyzer initialized (quantum={use_quantum})")
    
    def analyze(
        self,
        tracks: List[Any],  # From QEMWS MultiTargetTracker
        timestamp: float
    ) -> AttackNetworkState:
        """
        Analyze tracks for attack patterns.
        
        Args:
            tracks: List of Track objects from QEMWS
            timestamp: Current time
            
        Returns:
            Complete attack network assessment
        """
        # Convert tracks to threat nodes
        threats = {}
        for track in tracks:
            node = self._track_to_threat_node(track)
            threats[node.track_id] = node
        
        # Detect coordination
        edges = self.coord_detector.analyze_coordination(threats)
        
        # Classify attack pattern
        if len(threats) > 0:
            pattern, confidence, probs = self._classify_pattern(threats, edges)
        else:
            pattern = AttackPattern.UNKNOWN
            confidence = 0.0
            probs = {}
        
        # Assess threat level
        total_threat = self._calculate_total_threat(threats, edges)
        
        # Estimate timing
        tti, decision_window = self._estimate_timing(threats)
        
        # Determine pattern phase
        phase = self._determine_phase(threats, pattern)
        
        # Build state
        state = AttackNetworkState(
            timestamp=timestamp,
            threats=threats,
            edges=edges,
            detected_pattern=pattern,
            pattern_confidence=confidence,
            pattern_phase=phase,
            total_threat_level=total_threat,
            estimated_targets=self._estimate_targets(threats),
            time_to_impact_seconds=tti,
            decision_window_seconds=decision_window
        )
        
        self._current_state = state
        self._history.append(state)
        
        return state
    
    def _track_to_threat_node(self, track: Any) -> ThreatNode:
        """Convert QEMWS track to threat node"""
        # Extract from track object
        pos = track.get_position() if hasattr(track, 'get_position') else np.zeros(3)
        vel = track.get_velocity() if hasattr(track, 'get_velocity') else np.zeros(3)
        
        # Estimate acceleration from filter if available
        if hasattr(track, 'filter') and hasattr(track.filter, 'x'):
            state = track.filter.x
            if len(state) >= 9:
                accel = state[6:9]
            else:
                accel = np.zeros(3)
        else:
            accel = np.zeros(3)
        
        # Get classification if available
        platform = getattr(track, 'classification', 'unknown')
        
        return ThreatNode(
            track_id=track.id if hasattr(track, 'id') else 0,
            position=pos / 1000,  # Convert m to km
            velocity=vel,
            acceleration=accel,
            platform_type=platform
        )
    
    def _classify_pattern(
        self,
        threats: Dict[int, ThreatNode],
        edges: List[CoordinationEdge]
    ) -> Tuple[AttackPattern, float, Dict]:
        """Classify the attack pattern"""
        
        # Rule-based pre-classification
        n_threats = len(threats)
        n_coordinated = sum(1 for e in edges if e.coordination_strength > 0.5)
        
        # Quick checks
        if n_threats >= self._saturation_threshold and n_coordinated > n_threats // 2:
            # Likely saturation attack
            rule_pattern = AttackPattern.SATURATION
            rule_confidence = min(0.9, n_threats / 10)
        elif self._detect_pincer(threats, edges):
            rule_pattern = AttackPattern.PINCER
            rule_confidence = 0.8
        elif self._detect_feint(threats, edges):
            rule_pattern = AttackPattern.FEINT
            rule_confidence = 0.7
        else:
            rule_pattern = AttackPattern.UNKNOWN
            rule_confidence = 0.3
        
        # Quantum enhancement
        if self.use_quantum and self.quantum_classifier and n_threats > 0:
            # Aggregate features
            features = np.mean([t.get_feature_vector() for t in threats.values()], axis=0)
            
            # Add network features
            network_features = np.array([
                n_threats / 10,
                n_coordinated / max(1, n_threats),
                np.mean([e.coordination_strength for e in edges]) if edges else 0,
                np.mean([e.distance_km for e in edges]) / 100 if edges else 1
            ])
            
            combined = np.concatenate([features[:4], network_features])
            
            q_pattern, q_confidence, q_probs = self.quantum_classifier.classify_pattern(combined)
            
            # Combine rule-based and quantum results
            if q_confidence > rule_confidence:
                return q_pattern, q_confidence, q_probs
        
        return rule_pattern, rule_confidence, {rule_pattern: rule_confidence}
    
    def _detect_pincer(
        self,
        threats: Dict[int, ThreatNode],
        edges: List[CoordinationEdge]
    ) -> bool:
        """Detect pincer/flanking attack pattern"""
        if len(threats) < 2:
            return False
        
        # Look for threats approaching from opposite directions
        positions = [t.position for t in threats.values()]
        velocities = [t.velocity for t in threats.values()]
        
        for i, (p1, v1) in enumerate(zip(positions, velocities)):
            for p2, v2 in zip(positions[i+1:], velocities[i+1:]):
                # Check if approaching from different angles
                if np.linalg.norm(v1) > 10 and np.linalg.norm(v2) > 10:
                    heading_sim = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2))
                    if heading_sim < -0.5:  # Roughly opposite directions
                        return True
        return False
    
    def _detect_feint(
        self,
        threats: Dict[int, ThreatNode],
        edges: List[CoordinationEdge]
    ) -> bool:
        """Detect feint/decoy pattern"""
        if len(threats) < 2:
            return False
        
        # Look for one threat with much higher RCS (decoy) + stealthy real threat
        rcs_values = [t.rcs for t in threats.values()]
        if max(rcs_values) / (min(rcs_values) + 0.01) > 10:
            return True
        
        return False
    
    def _calculate_total_threat(
        self,
        threats: Dict[int, ThreatNode],
        edges: List[CoordinationEdge]
    ) -> float:
        """Calculate overall threat level (0-1)"""
        if not threats:
            return 0.0
        
        # Base threat from individual threats
        individual = np.mean([t.threat_level for t in threats.values()])
        
        # Coordination multiplier
        if edges:
            coord_factor = np.mean([e.coordination_strength for e in edges])
        else:
            coord_factor = 0.0
        
        # Count factor (more threats = higher danger)
        count_factor = min(1.0, len(threats) / 10)
        
        # Combined
        return min(1.0, individual * (1 + coord_factor + count_factor))
    
    def _estimate_timing(
        self,
        threats: Dict[int, ThreatNode]
    ) -> Tuple[float, float]:
        """Estimate time to impact and decision window"""
        if not threats:
            return float('inf'), float('inf')
        
        min_tti = float('inf')
        
        for t in threats.values():
            speed = np.linalg.norm(t.velocity)
            range_km = np.linalg.norm(t.position)
            
            if speed > 10:  # Moving threat
                tti = (range_km * 1000) / speed  # seconds
                min_tti = min(min_tti, tti)
        
        # Decision window is fraction of time to impact
        decision_window = min_tti * 0.3 if min_tti < float('inf') else float('inf')
        
        return min_tti, decision_window
    
    def _determine_phase(
        self,
        threats: Dict[int, ThreatNode],
        pattern: AttackPattern
    ) -> str:
        """Determine attack phase"""
        if not threats:
            return "none"
        
        avg_range = np.mean([np.linalg.norm(t.position) for t in threats.values()])
        
        if avg_range > 500:
            return "approach"
        elif avg_range > 100:
            return "ingress"
        elif avg_range > 20:
            return "terminal"
        else:
            return "impact"
    
    def _estimate_targets(self, threats: Dict[int, ThreatNode]) -> List[str]:
        """Estimate probable targets based on trajectories"""
        targets = []
        
        for t in threats.values():
            # Simple extrapolation
            if np.linalg.norm(t.velocity) > 10:
                heading = t.velocity / np.linalg.norm(t.velocity)
                if heading[2] < -0.3:
                    targets.append("ground_target")
                elif abs(heading[2]) < 0.3:
                    targets.append("surface_target")
                else:
                    targets.append("air_target")
        
        return list(set(targets))
    
    def get_tactical_summary(self) -> str:
        """Get human-readable tactical summary"""
        if self._current_state is None:
            return "No threat data available"
        
        s = self._current_state
        
        lines = [
            "═" * 60,
            "QUANTUM ATTACK PATTERN ANALYSIS",
            "═" * 60,
            f"Threats Detected: {len(s.threats)}",
            f"Pattern: {s.detected_pattern.name} ({s.pattern_confidence*100:.1f}% confidence)",
            f"Phase: {s.pattern_phase.upper()}",
            f"Total Threat Level: {s.total_threat_level*100:.1f}%",
            f"Time to Impact: {s.time_to_impact_seconds:.1f}s",
            f"Decision Window: {s.decision_window_seconds:.1f}s",
            "",
            "Coordinated Pairs: " + str(len(s.edges)),
        ]
        
        if s.edges:
            lines.append("Key Coordinations:")
            for edge in sorted(s.edges, key=lambda e: -e.coordination_strength)[:3]:
                lines.append(
                    f"  • Track {edge.source_id} ↔ {edge.target_id}: "
                    f"{edge.coordination_strength*100:.0f}% strength"
                )
        
        return "\n".join(lines)


# =============================================================================
# QUICK TEST
# =============================================================================

def test_attack_pattern_analyzer():
    """Quick test of the attack pattern analyzer"""
    print("=" * 70)
    print("QUANTUM ATTACK PATTERN RECOGNITION TEST")
    print("=" * 70)
    
    analyzer = QuantumAttackPatternAnalyzer(use_quantum=True)
    
    # Create simulated threat data (as if from QEMWS tracker)
    class MockTrack:
        def __init__(self, id, pos, vel):
            self.id = id
            self._pos = pos
            self._vel = vel
            self.classification = "fighter"
        
        def get_position(self):
            return self._pos
        
        def get_velocity(self):
            return self._vel
    
    # Saturation attack scenario: Multiple threats converging
    tracks = [
        MockTrack(1, np.array([200000, 50000, 10000]), np.array([-500, -100, -10])),
        MockTrack(2, np.array([180000, -30000, 9000]), np.array([-480, 80, -15])),
        MockTrack(3, np.array([220000, 10000, 11000]), np.array([-520, -50, -12])),
        MockTrack(4, np.array([190000, 80000, 8500]), np.array([-490, -150, -8])),
        MockTrack(5, np.array([210000, -60000, 9500]), np.array([-510, 120, -11])),
    ]
    
    # Analyze
    state = analyzer.analyze(tracks, timestamp=0.0)
    
    # Print results
    print(analyzer.get_tactical_summary())
    
    print("\n" + "=" * 70)
    print("Individual Threat Assessments:")
    print("=" * 70)
    
    for track_id, threat in state.threats.items():
        print(f"Track {track_id}:")
        print(f"  Position: {threat.position} km")
        print(f"  Speed: {np.linalg.norm(threat.velocity):.0f} m/s")
        print(f"  Features shape: {threat.get_feature_vector().shape}")
    
    print("\n✓ Attack Pattern Analyzer test complete!")
    
    return analyzer, state


if __name__ == "__main__":
    test_attack_pattern_analyzer()
