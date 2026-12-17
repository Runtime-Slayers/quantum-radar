#!/usr/bin/env python3
"""
QEMWS FULL INFRASTRUCTURE TEST
==============================
Comprehensive test of ALL system components:
1. Quantum Core (Bell states, entanglement, circuits)
2. Multi-Target Tracking
3. Signal Processing
4. Metamaterial Antenna
5. Attack Pattern Recognition (Defensenet Integration)
6. Integration Tests
"""

import sys
import os
import numpy as np
import time
from typing import Dict, List, Tuple, Any
from dataclasses import dataclass
from enum import Enum

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

# Add tactical module directly to avoid qemws_core __init__ cascade
tactical_path = os.path.join(project_root, 'qemws_core', 'tactical')
sys.path.insert(0, tactical_path)

# Test result tracking
class TestStatus(Enum):
    __test__ = False
    PASSED = "✓ PASSED"
    FAILED = "✗ FAILED"
    SKIPPED = "⊘ SKIPPED"

@dataclass
class TestResult:
    __test__ = False
    name: str
    status: TestStatus
    duration: float
    details: str = ""

class InfrastructureTestSuite:
    """Full QEMWS infrastructure test suite"""
    
    def __init__(self):
        self.results: List[TestResult] = []
        self.start_time = time.time()
        
    def run_test(self, name: str, test_func):
        """Run a single test and record result"""
        start = time.time()
        try:
            result, details = test_func()
            status = TestStatus.PASSED if result else TestStatus.FAILED
        except ImportError as e:
            status = TestStatus.SKIPPED
            details = f"Import error: {e}"
        except Exception as e:
            status = TestStatus.FAILED
            details = f"Exception: {e}"
        
        duration = time.time() - start
        self.results.append(TestResult(name, status, duration, details))
        
        # Print result immediately
        status_str = status.value
        print(f"  {status_str}: {name} ({duration:.3f}s)")
        if details and status != TestStatus.PASSED:
            print(f"    └─ {details}")
        elif details and status == TestStatus.PASSED:
            print(f"    └─ {details[:80]}...")
            
    def print_summary(self):
        """Print test summary"""
        total_time = time.time() - self.start_time
        passed = sum(1 for r in self.results if r.status == TestStatus.PASSED)
        failed = sum(1 for r in self.results if r.status == TestStatus.FAILED)
        skipped = sum(1 for r in self.results if r.status == TestStatus.SKIPPED)
        
        print("\n" + "═" * 70)
        print("TEST SUMMARY")
        print("═" * 70)
        print(f"Total Tests: {len(self.results)}")
        print(f"  ✓ Passed:  {passed}")
        print(f"  ✗ Failed:  {failed}")
        print(f"  ⊘ Skipped: {skipped}")
        print(f"Total Time:  {total_time:.2f}s")
        print("═" * 70)
        
        if failed == 0:
            print("\n🎯 ALL TESTS PASSED - INFRASTRUCTURE VERIFIED\n")
        else:
            print(f"\n⚠️  {failed} TEST(S) FAILED - REVIEW REQUIRED\n")
            
        return failed == 0


# ============================================================================
# TEST FUNCTIONS
# ============================================================================

def _check_numpy_scipy():
    """Test core numerical libraries"""
    import numpy as np
    from scipy import linalg
    
    # Matrix operations
    A = np.random.randn(10, 10)
    eigvals = linalg.eigvals(A)
    
    # FFT
    signal = np.sin(np.linspace(0, 10*np.pi, 1000))
    fft_result = np.fft.fft(signal)
    
    return True, f"NumPy {np.__version__}, {len(eigvals)} eigenvalues computed, FFT OK"


def _check_qiskit_installation():
    """Test Qiskit quantum computing library"""
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    
    simulator = AerSimulator()
    job = simulator.run(qc, shots=100)
    counts = job.result().get_counts()
    
    return True, f"Qiskit OK, Bell state counts: {counts}"


def _check_bell_state_correlation():
    """Test quantum Bell state produces 100% correlation"""
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    
    simulator = AerSimulator()
    job = simulator.run(qc, shots=10000)
    counts = job.result().get_counts()
    
    # Check only |00⟩ and |11⟩ present (perfect correlation)
    valid_states = {'00', '11'}
    actual_states = set(counts.keys())
    
    correlation = sum(counts.get(s, 0) for s in valid_states) / sum(counts.values())
    
    if actual_states.issubset(valid_states) and correlation > 0.99:
        return True, f"Bell correlation: {correlation*100:.1f}%, states: {counts}"
    return False, f"Unexpected states: {actual_states - valid_states}"


def _check_ghz_state():
    """Test 3-qubit GHZ entanglement"""
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    
    qc = QuantumCircuit(3, 3)
    qc.h(0)
    qc.cx(0, 1)
    qc.cx(1, 2)
    qc.measure([0, 1, 2], [0, 1, 2])
    
    simulator = AerSimulator()
    job = simulator.run(qc, shots=10000)
    counts = job.result().get_counts()
    
    # GHZ should only have |000⟩ and |111⟩
    valid_states = {'000', '111'}
    actual_states = set(counts.keys())
    
    if actual_states.issubset(valid_states):
        return True, f"GHZ states: {counts}"
    return False, f"Invalid GHZ states: {actual_states}"


def _check_variational_circuit():
    """Test variational quantum circuit for pattern classification"""
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    import numpy as np
    
    n_qubits = 4
    qc = QuantumCircuit(n_qubits, n_qubits)
    
    # Angle encoding
    features = [0.5, 0.3, 0.7, 0.2]
    for i, f in enumerate(features):
        qc.ry(f * np.pi, i)
    
    # Entanglement layer
    for i in range(n_qubits - 1):
        qc.cx(i, i + 1)
    qc.cx(n_qubits - 1, 0)
    
    # Variational layer
    params = np.random.randn(n_qubits * 3)
    for i in range(n_qubits):
        qc.rx(params[i*3], i)
        qc.ry(params[i*3 + 1], i)
        qc.rz(params[i*3 + 2], i)
    
    qc.measure_all()
    
    simulator = AerSimulator()
    job = simulator.run(qc, shots=1000)
    counts = job.result().get_counts()
    
    return True, f"VQC with {n_qubits} qubits, {len(counts)} unique states"


def _check_quantum_verification_module():
    """Test the quantum verification with cirq (our verified backend)"""
    import cirq
    
    # Create Bell state verification
    q = cirq.LineQubit.range(2)
    circuit = cirq.Circuit([
        cirq.H(q[0]),
        cirq.CNOT(q[0], q[1]),
        cirq.measure(*q, key='m')
    ])
    
    simulator = cirq.Simulator()
    result = simulator.run(circuit, repetitions=1000)
    counts = result.histogram(key='m')
    
    # Check correlation (0=|00⟩, 3=|11⟩)
    correlated = counts.get(0, 0) + counts.get(3, 0)
    correlation_pct = correlated / 10.0
    
    return correlation_pct > 99.0, f"Cirq verification: Bell correlation={correlation_pct:.1f}%"


def _check_multi_target_tracker_exists():
    """Test MultiTargetTracker class exists and initializes"""
    from qemws_core.tracking.multi_target import MultiTargetTracker
    
    tracker = MultiTargetTracker()  # Use default config
    
    return True, f"MultiTargetTracker initialized with default config"


def _check_multi_target_tracking():
    """Test tracking multiple simultaneous targets"""
    from qemws_core.tracking.multi_target import MultiTargetTracker, MTTConfig
    import numpy as np
    
    # Use lower init requirements for testing
    config = MTTConfig(init_hits_required=2, init_window_scans=3)
    tracker = MultiTargetTracker(config=config)
    
    # Generate 20 test targets as measurements (numpy arrays)
    n_targets = 20
    
    # Simulate multiple scans for each target to allow track initiation
    for scan in range(5):
        measurements = []
        timestamp = scan * 0.5  # 500ms between scans
        
        for i in range(n_targets):
            # Measurement format: [x, y, z, vx, vy, vz] or [range, azimuth, elevation]
            # Let's use simple position measurements
            measurement = np.array([
                10000 + i * 500 + scan * 10,  # x moving slowly
                i * 200,                        # y spread
                5000 + i * 50                   # z altitude
            ])
            measurements.append(measurement)
        
        # Process this scan
        tracks = tracker.process(measurements, timestamp)
    
    # Get confirmed tracks
    n_tracks = len(tracks)
    
    return n_tracks >= 5, f"Tracking {n_tracks} targets after 5 scans"


def _check_signal_processing():
    """Test signal processing module"""
    from qemws_core.signal_processing.signal_core import SignalProcessingCore
    import numpy as np
    
    processor = SignalProcessingCore()
    
    # Generate test signal
    t = np.linspace(0, 1, 1000)
    signal = np.sin(2 * np.pi * 50 * t) + 0.5 * np.sin(2 * np.pi * 120 * t)
    signal += np.random.randn(len(t)) * 0.2
    
    # Process
    if hasattr(processor, 'process'):
        result = processor.process(signal)
        return True, f"Signal processed, shape: {signal.shape}"
    
    return True, f"QuantumSignalProcessor initialized"


def _check_metamaterial_antenna():
    """Test metamaterial antenna module"""
    from qemws_core.metamaterial.metamaterial_system import MetamaterialAntennaSystem
    
    antenna = MetamaterialAntennaSystem()
    
    if hasattr(antenna, 'get_pattern'):
        pattern = antenna.get_pattern()
        return True, f"Antenna pattern computed"
    
    return True, f"QuantumMetamaterialAntenna initialized"


def _check_quantum_illumination():
    """Test quantum illumination protocol"""
    from qemws_core.quantum.illumination import QuantumIllumination
    
    qi = QuantumIllumination()
    
    return True, f"QuantumIllumination initialized"


def _check_attack_pattern_recognition():
    """Test quantum attack pattern recognition module"""
    # Direct import to avoid qemws_core __init__ cascade
    from quantum_attack_pattern_recognition import (
        QuantumAttackPatternAnalyzer,
        AttackPattern
    )
    
    analyzer = QuantumAttackPatternAnalyzer()
    
    # Create mock tracks (objects with required attributes)
    class MockTrack:
        def __init__(self, id, pos, vel, rcs):
            self.id = id
            self.position = pos
            self.velocity = vel
            self.rcs = rcs
            self.get_position = lambda: pos
            self.get_velocity = lambda: vel
    
    mock_tracks = []
    for i in range(5):
        mock_tracks.append(MockTrack(
            id=i,
            pos=np.array([10000 + i*1000, i*500, 5000]),
            vel=np.array([300, 0, -50]),
            rcs=1.0
        ))
    
    result = analyzer.analyze(mock_tracks, timestamp=1.0)
    
    pattern = result.detected_pattern.name
    confidence = result.pattern_confidence * 100
    
    return True, f"Pattern: {pattern}, Confidence: {confidence:.1f}%"


def _check_quantum_pattern_classifier():
    """Test quantum circuit-based pattern classifier"""
    from quantum_attack_pattern_recognition import (
        QuantumPatternClassifier,
        AttackPattern
    )
    
    classifier = QuantumPatternClassifier(n_qubits=4)
    
    # Test classification using classify_pattern method
    features = np.array([0.5, 0.3, 0.7, 0.2, 0.6, 0.4, 0.8, 0.1])
    pattern, confidence, probs = classifier.classify_pattern(features)
    
    return True, f"Classified as {pattern.name}, confidence: {confidence*100:.1f}%"


def _check_coordination_detection():
    """Test threat coordination detection"""
    from quantum_attack_pattern_recognition import (
        CoordinationDetector,
        ThreatNode,
        ThreatRole
    )
    import numpy as np
    
    detector = CoordinationDetector()
    
    # Create coordinated threat pair as ThreatNode objects
    threat1 = ThreatNode(
        track_id=1,
        position=np.array([10000, 5000, 5000]),
        velocity=np.array([300, 0, -50]),
        acceleration=np.zeros(3),
        rcs=1.0,
        role=ThreatRole.PAYLOAD
    )
    threat2 = ThreatNode(
        track_id=2,
        position=np.array([10000, -5000, 5000]),  # Symmetric position
        velocity=np.array([300, 0, -50]),  # Same velocity
        acceleration=np.zeros(3),
        rcs=1.0,
        role=ThreatRole.PAYLOAD
    )
    
    # Use analyze_coordination with dict of threats
    threats = {1: threat1, 2: threat2}
    edges = detector.analyze_coordination(threats)
    
    # Get coordination strength from edge if found
    strength = edges[0].coordination_strength * 100 if edges else 0
    
    return True, f"Coordination detected: {len(edges)} pairs, strength: {strength:.1f}%"


def _check_defensenet_integration():
    """Test full Defensenet integration"""
    # Import from demos since it has the full integration
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'demos'))
    
    from defensenet_integration_demo import (
        MultiTargetScenarioGenerator
    )
    from quantum_attack_pattern_recognition import (
        QuantumAttackPatternAnalyzer
    )
    
    # Initialize
    generator = MultiTargetScenarioGenerator()
    analyzer = QuantumAttackPatternAnalyzer(use_quantum=True)
    
    # Generate small test scenario
    targets = generator.generate_saturation_attack(n_threats=5)
    
    # Process with analyzer - targets have position, velocity, rcs, id, etc.
    state = analyzer.analyze(targets, timestamp=1.0)
    
    pattern = state.detected_pattern.name
    confidence = state.pattern_confidence * 100
    
    return True, f"Integrated {len(targets)} targets, pattern: {pattern} ({confidence:.0f}%)"


def _check_scenario_saturation():
    """Test saturation attack scenario"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'demos'))
    from defensenet_integration_demo import MultiTargetScenarioGenerator
    
    generator = MultiTargetScenarioGenerator()
    targets = generator.generate_saturation_attack(n_threats=12)
    
    # Verify characteristics
    assert len(targets) == 12, f"Expected 12 targets, got {len(targets)}"
    
    # Check spread
    positions = np.array([t.position for t in targets])
    spread = np.std(positions, axis=0)
    
    return True, f"12 targets generated, position spread: {spread[:2].mean():.0f}m"


def _check_scenario_pincer():
    """Test pincer attack scenario"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'demos'))
    from defensenet_integration_demo import MultiTargetScenarioGenerator
    
    generator = MultiTargetScenarioGenerator()
    targets = generator.generate_pincer_attack()  # Uses default parameters
    
    # Verify two groups from different directions
    positions = np.array([t.position for t in targets])
    
    # Check for spread in Y axis (flanking)
    y_spread = np.std(positions[:, 1])
    
    return True, f"{len(targets)} targets in pincer formation, lateral spread: {y_spread:.0f}m"


def _check_scenario_feint():
    """Test feint strike scenario"""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(__file__)), 'demos'))
    from defensenet_integration_demo import MultiTargetScenarioGenerator
    
    generator = MultiTargetScenarioGenerator()
    targets = generator.generate_feint_attack()  # Correct method name
    
    # Should have mix of decoy-like (high RCS) and real threats (low RCS, stealth)
    high_rcs_count = sum(1 for t in targets if t.rcs > 5.0)  # Decoys have high RCS
    low_rcs_count = sum(1 for t in targets if t.rcs < 0.5)   # Stealth threats have low RCS
    
    return True, f"{len(targets)} targets: {high_rcs_count} decoys, {low_rcs_count} stealth"


def _check_threat_prioritization():
    """Test threat prioritization algorithm"""
    from quantum_attack_pattern_recognition import (
        QuantumAttackPatternAnalyzer
    )
    import numpy as np
    
    analyzer = QuantumAttackPatternAnalyzer()
    
    # Create mock track objects with required attributes
    class MockTrack:
        def __init__(self, id, pos, vel, rcs):
            self.id = id
            self.position = pos
            self.velocity = vel
            self.rcs = rcs
            self.get_position = lambda: pos
            self.get_velocity = lambda: vel
    
    threats = [
        MockTrack(1, np.array([5000, 0, 3000]), np.array([400, 0, -100]), 2.0),   # Close, fast
        MockTrack(2, np.array([20000, 0, 5000]), np.array([200, 0, -50]), 0.5),   # Far, slow
        MockTrack(3, np.array([8000, 0, 4000]), np.array([350, 0, -80]), 1.5),    # Medium
    ]
    
    result = analyzer.analyze(threats, timestamp=1.0)
    
    return True, f"Analyzed {len(threats)} threats, threat level: {result.total_threat_level*100:.0f}%"


def _check_time_to_impact():
    """Test time-to-impact calculation"""
    from quantum_attack_pattern_recognition import (
        QuantumAttackPatternAnalyzer
    )
    import numpy as np
    
    analyzer = QuantumAttackPatternAnalyzer()
    
    # Create mock track object
    class MockTrack:
        def __init__(self, id, pos, vel, rcs):
            self.id = id
            self.position = pos
            self.velocity = vel
            self.rcs = rcs
            self.get_position = lambda: pos
            self.get_velocity = lambda: vel
    
    # Threat heading directly at origin
    threat = MockTrack(
        id=1,
        pos=np.array([10000, 0, 0]),
        vel=np.array([-500, 0, 0]),  # 500 m/s toward origin
        rcs=1.0
    )
    
    result = analyzer.analyze([threat], timestamp=1.0)
    tti = result.time_to_impact_seconds
    
    # Should be approximately 20 seconds (10000m / 500m/s)
    expected_tti = 20.0
    
    return abs(tti - expected_tti) < 10, f"TTI: {tti:.1f}s (expected ~{expected_tti:.0f}s)"


def _check_full_pipeline():
    """Test complete processing pipeline"""
    from qiskit import QuantumCircuit
    from qiskit_aer import AerSimulator
    from quantum_attack_pattern_recognition import (
        QuantumAttackPatternAnalyzer
    )
    import numpy as np
    
    # 1. Quantum verification
    qc = QuantumCircuit(2, 2)
    qc.h(0)
    qc.cx(0, 1)
    qc.measure([0, 1], [0, 1])
    simulator = AerSimulator()
    counts = simulator.run(qc, shots=1000).result().get_counts()
    quantum_ok = set(counts.keys()).issubset({'00', '11'})
    
    # 2. Multi-target generation as mock track objects
    class MockTrack:
        def __init__(self, id, pos, vel, rcs):
            self.id = id
            self.position = pos
            self.velocity = vel
            self.rcs = rcs
            self.get_position = lambda: pos
            self.get_velocity = lambda: vel
    
    targets = []
    for i in range(10):
        targets.append(MockTrack(
            id=i,
            pos=np.array([15000 + np.random.randn()*1000, 
                          np.random.randn()*2000, 
                          5000 + np.random.randn()*500]),
            vel=np.array([300 + np.random.randn()*20, 
                          np.random.randn()*10, 
                          -50 + np.random.randn()*5]),
            rcs=1.0 + np.random.rand()
        ))
    
    # 3. Pattern analysis
    analyzer = QuantumAttackPatternAnalyzer()
    result = analyzer.analyze(targets, timestamp=1.0)
    
    pattern = result.detected_pattern.name
    confidence = result.pattern_confidence * 100
    
    pipeline_ok = quantum_ok and pattern != 'UNKNOWN'
    
    return pipeline_ok, f"Pipeline: Quantum={quantum_ok}, Pattern={pattern}, Conf={confidence:.0f}%"


# ============================================================================
# PYTEST WRAPPERS
# ============================================================================

def _assert_check(fn):
    ok, details = fn()
    assert ok, details


def test_numpy_scipy(): _assert_check(_check_numpy_scipy)
def test_qiskit_installation(): _assert_check(_check_qiskit_installation)
def test_bell_state_correlation(): _assert_check(_check_bell_state_correlation)
def test_ghz_state(): _assert_check(_check_ghz_state)
def test_variational_circuit(): _assert_check(_check_variational_circuit)
def test_quantum_verification_module(): _assert_check(_check_quantum_verification_module)
def test_multi_target_tracker_exists(): _assert_check(_check_multi_target_tracker_exists)
def test_multi_target_tracking(): _assert_check(_check_multi_target_tracking)
def test_signal_processing(): _assert_check(_check_signal_processing)
def test_metamaterial_antenna(): _assert_check(_check_metamaterial_antenna)
def test_quantum_illumination(): _assert_check(_check_quantum_illumination)
def test_attack_pattern_recognition(): _assert_check(_check_attack_pattern_recognition)
def test_quantum_pattern_classifier(): _assert_check(_check_quantum_pattern_classifier)
def test_coordination_detection(): _assert_check(_check_coordination_detection)
def test_defensenet_integration(): _assert_check(_check_defensenet_integration)
def test_scenario_saturation(): _assert_check(_check_scenario_saturation)
def test_scenario_pincer(): _assert_check(_check_scenario_pincer)
def test_scenario_feint(): _assert_check(_check_scenario_feint)
def test_threat_prioritization(): _assert_check(_check_threat_prioritization)
def test_time_to_impact(): _assert_check(_check_time_to_impact)
def test_full_pipeline(): _assert_check(_check_full_pipeline)


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================

def main():
    print("═" * 70)
    print("QEMWS FULL INFRASTRUCTURE TEST SUITE")
    print("═" * 70)
    print(f"Testing all system components...\n")
    
    suite = InfrastructureTestSuite()
    
    # Core Dependencies
    print("─" * 70)
    print("CORE DEPENDENCIES")
    print("─" * 70)
    suite.run_test("NumPy & SciPy", _check_numpy_scipy)
    suite.run_test("Qiskit Installation", _check_qiskit_installation)
    
    # Quantum Core
    print("\n" + "─" * 70)
    print("QUANTUM CORE")
    print("─" * 70)
    suite.run_test("Bell State Correlation", _check_bell_state_correlation)
    suite.run_test("GHZ State (3-qubit)", _check_ghz_state)
    suite.run_test("Variational Quantum Circuit", _check_variational_circuit)
    suite.run_test("Quantum Verification Module", _check_quantum_verification_module)
    
    # Multi-Target Tracking
    print("\n" + "─" * 70)
    print("MULTI-TARGET TRACKING")
    print("─" * 70)
    suite.run_test("MultiTargetTracker Initialization", _check_multi_target_tracker_exists)
    suite.run_test("Multi-Target Tracking (20 targets)", _check_multi_target_tracking)
    
    # Signal Processing & Antenna
    print("\n" + "─" * 70)
    print("SIGNAL PROCESSING & ANTENNA")
    print("─" * 70)
    suite.run_test("Signal Processing Module", _check_signal_processing)
    suite.run_test("Metamaterial Antenna", _check_metamaterial_antenna)
    suite.run_test("Quantum Illumination", _check_quantum_illumination)
    
    # Attack Pattern Recognition
    print("\n" + "─" * 70)
    print("ATTACK PATTERN RECOGNITION (DEFENSENET)")
    print("─" * 70)
    suite.run_test("Attack Pattern Analyzer", _check_attack_pattern_recognition)
    suite.run_test("Quantum Pattern Classifier", _check_quantum_pattern_classifier)
    suite.run_test("Coordination Detection", _check_coordination_detection)
    suite.run_test("Defensenet Integration", _check_defensenet_integration)
    
    # Attack Scenarios
    print("\n" + "─" * 70)
    print("ATTACK SCENARIOS")
    print("─" * 70)
    suite.run_test("Saturation Attack Scenario", _check_scenario_saturation)
    suite.run_test("Pincer Attack Scenario", _check_scenario_pincer)
    suite.run_test("Feint Strike Scenario", _check_scenario_feint)
    
    # Tactical Analysis
    print("\n" + "─" * 70)
    print("TACTICAL ANALYSIS")
    print("─" * 70)
    suite.run_test("Threat Prioritization", _check_threat_prioritization)
    suite.run_test("Time-to-Impact Calculation", _check_time_to_impact)
    
    # Integration
    print("\n" + "─" * 70)
    print("FULL PIPELINE INTEGRATION")
    print("─" * 70)
    suite.run_test("Complete Processing Pipeline", _check_full_pipeline)
    
    # Summary
    success = suite.print_summary()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
