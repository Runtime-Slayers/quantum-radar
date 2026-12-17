"""
QEMWS IBM Quantum Hardware Demo

Demonstrates integration with IBM Quantum computers
for quantum-enhanced radar signal processing.

Prerequisites:
- IBM Quantum account (https://quantum-computing.ibm.com)
- Qiskit installed
- API token configured

Reference: QEMWS Document - Quantum Hardware Integration
"""

import os
import sys
from pathlib import Path

_REPO_ROOT = str(Path(__file__).resolve().parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import numpy as np
from datetime import datetime


def demo_ibm_connection():
    """
    Demonstrate IBM Quantum service connection
    """
    print("\n" + "="*60)
    print("IBM QUANTUM SERVICE CONNECTION")
    print("="*60)
    
    from qemws_core.quantum_hw import IBMQuantumService
    
    # Initialize service
    service = IBMQuantumService()
    
    print(f"\n🔌 Connecting to IBM Quantum...")
    
    # Check if token is configured
    if service.is_connected():
        print(f"   ✓ Connected to IBM Quantum")
        
        # List available backends
        backends = service.get_available_backends()
        
        print(f"\n📟 Available Backends:")
        for backend in backends[:5]:  # Show first 5
            b_name = getattr(backend, "name", str(backend))
            info = service.get_backend_info(b_name)
            print(f"   {b_name}:")
            print(f"      Qubits: {info.n_qubits}")
            print(f"      Operational: {info.operational}")
    else:
        print(f"   ⚠️  Not connected (no API token)")
        print(f"   To configure:")
        print(f"      1. Get token from quantum-computing.ibm.com")
        print(f"      2. Set IBMQ_TOKEN environment variable")
        print(f"      3. Or use service.set_token('YOUR_TOKEN')")
    
    return service


def demo_quantum_circuits():
    """
    Demonstrate QEMWS quantum circuits
    """
    print("\n" + "="*60)
    print("QEMWS QUANTUM CIRCUITS")
    print("="*60)
    
    from qemws_core.quantum_hw import QEMWSCircuits
    
    circuits = QEMWSCircuits()
    
    # Bell State for entanglement verification
    print(f"\n🔷 Bell State Circuit |Φ⁺⟩ = (|00⟩ + |11⟩)/√2")
    bell = circuits.create_bell_state()
    if bell:
        print(f"   Qubits: {bell.num_qubits}")
        print(f"   Depth: {bell.depth()}")
        print(f"   Gates: H, CNOT")
    
    # GHZ State for multi-party entanglement
    print(f"\n🔷 GHZ State Circuit (4-qubit)")
    ghz = circuits.create_ghz_state(n_qubits=4)
    if ghz:
        print(f"   Qubits: {ghz.num_qubits}")
        print(f"   Depth: {ghz.depth()}")
        print(f"   State: (|0000⟩ + |1111⟩)/√2")
    
    # Entanglement verification
    print(f"\n🔷 Entanglement Verification Circuit")
    verify = circuits.create_entanglement_verification()
    if verify:
        print(f"   Measurements: XX, YY, ZZ basis")
        print(f"   Used for: CHSH inequality test")
    
    # Quantum Phase Estimation
    print(f"\n🔷 Quantum Phase Estimation Circuit")
    qpe = circuits.create_qpe_circuit(n_counting=4)
    if qpe:
        print(f"   Counting qubits: 4")
        print(f"   Precision: 2⁻⁴ = 0.0625")
        print(f"   Used for: Target velocity estimation")
    
    return circuits


def demo_circuit_execution():
    """
    Demonstrate circuit execution on quantum hardware
    """
    print("\n" + "="*60)
    print("QUANTUM CIRCUIT EXECUTION")
    print("="*60)
    
    from qemws_core.quantum_hw import QuantumExecutor, QEMWSCircuits
    
    # Use simulator by default
    executor = QuantumExecutor(use_simulator=True)
    circuits = QEMWSCircuits()
    
    print(f"\n🚀 Executing on simulator...")
    
    # Execute Bell state
    bell = circuits.create_bell_state()
    if bell:
        result = executor.execute(bell, shots=1000)
        
        print(f"\n📊 Bell State Results:")
        print(f"   Shots: {result.shots}")
        print(f"   Counts: {result.counts}")
        
        # Expected: ~50% |00⟩, ~50% |11⟩
        p_00 = result.counts.get('00', 0) / result.shots
        p_11 = result.counts.get('11', 0) / result.shots
        
        print(f"\n   P(|00⟩) = {p_00:.3f}")
        print(f"   P(|11⟩) = {p_11:.3f}")
        print(f"   Correlation: {p_00 + p_11:.3f} (ideal: 1.0)")
    
    return executor


def demo_error_mitigation():
    """
    Demonstrate quantum error mitigation
    """
    print("\n" + "="*60)
    print("QUANTUM ERROR MITIGATION")
    print("="*60)
    
    from qemws_core.quantum_hw import ErrorMitigation
    
    em = ErrorMitigation()
    
    print(f"\n🛠️  Error Mitigation Techniques:")
    print(f"   1. Measurement Error Mitigation")
    print(f"   2. Zero-Noise Extrapolation (ZNE)")
    print(f"   3. Randomized Compiling")
    
    # Simulate noisy Bell state measurement
    print(f"\n📊 Simulating Noisy Measurement:")
    
    # Ideal Bell state should give 50% |00⟩, 50% |11⟩
    # Noisy measurement adds readout errors
    
    # Simulated noisy counts
    noisy_counts = {
        '00': 420,  # Should be ~500
        '01': 40,   # Error: |00⟩ → |01⟩
        '10': 35,   # Error: |11⟩ → |10⟩
        '11': 505   # Should be ~500
    }
    
    print(f"   Noisy counts: {noisy_counts}")
    
    # Apply measurement error mitigation
    mitigated = em.mitigate_measurement_errors(noisy_counts)
    
    if mitigated:
        print(f"   Mitigated counts: {mitigated}")
        
        # Calculate fidelity improvement
        total = sum(noisy_counts.values())
        noisy_fidelity = (noisy_counts['00'] + noisy_counts['11']) / total
        
        if mitigated:
            mit_total = sum(mitigated.values())
            mit_fidelity = (mitigated.get('00', 0) + mitigated.get('11', 0)) / mit_total
        else:
            mit_fidelity = noisy_fidelity
        
        print(f"\n   Noisy fidelity: {noisy_fidelity:.3f}")
        print(f"   Mitigated fidelity: {mit_fidelity:.3f}")
        print(f"   Improvement: {(mit_fidelity - noisy_fidelity)*100:.1f}%")
    
    return em


def demo_coincidence_extraction():
    """
    Demonstrate coincidence extraction from quantum data
    """
    print("\n" + "="*60)
    print("QUANTUM COINCIDENCE EXTRACTION")
    print("="*60)
    
    from qemws_core.quantum_hw import QuantumExecutor
    
    executor = QuantumExecutor(use_simulator=True)
    
    print(f"\n🔬 Extracting Quantum Coincidences:")
    print(f"   Coincidences = correlated photon detections")
    print(f"   Used to distinguish signal from noise")
    
    # Simulated measurement results
    # Format: signal_qubit, idler_qubit
    counts = {
        '00': 480,  # Both not detected (most common)
        '01': 5,    # Idler only (noise)
        '10': 8,    # Signal only (noise)
        '11': 507   # Both detected = coincidence!
    }
    
    print(f"\n   Raw counts: {counts}")
    
    # Extract coincidences
    coincidences = executor.extract_coincidences(counts)
    
    print(f"\n📊 Coincidence Analysis:")
    print(f"   Total events: {sum(counts.values())}")
    print(f"   Coincidences (|11⟩): {counts['11']}")
    print(f"   Accidentals (|01⟩+|10⟩): {counts['01'] + counts['10']}")
    print(f"   Coincidence rate: {counts['11']/sum(counts.values()):.3f}")
    
    # Calculate coincidence-to-accidental ratio (CAR)
    car = counts['11'] / (counts['01'] + counts['10'] + 0.1)
    print(f"   CAR: {car:.1f}")
    print(f"   (Target: >100 for quantum advantage)")
    
    return coincidences


def demo_hardware_vs_simulator():
    """
    Compare hardware and simulator performance
    """
    print("\n" + "="*60)
    print("HARDWARE VS SIMULATOR COMPARISON")
    print("="*60)
    
    print(f"\n📊 Performance Comparison:")
    print(f"""
    ┌─────────────────┬─────────────┬──────────────┐
    │ Metric          │ Simulator   │ Hardware     │
    ├─────────────────┼─────────────┼──────────────┤
    │ Qubits          │ 32          │ 127+         │
    │ Gate fidelity   │ 100%        │ ~99.5%       │
    │ Readout error   │ 0%          │ ~1-2%        │
    │ Execution time  │ <1s         │ ~1-10min     │
    │ Cost            │ Free        │ Queue/Credits│
    │ Noise           │ None        │ Real physics │
    └─────────────────┴─────────────┴──────────────┘
    """)
    
    print(f"   Recommendation:")
    print(f"   - Development: Use simulator")
    print(f"   - Validation: Use hardware")
    print(f"   - Production: Hybrid approach")


def run_all_demos():
    """Run all IBM Quantum demonstrations"""
    print("\n" + "="*70)
    print("    QEMWS IBM QUANTUM HARDWARE INTEGRATION DEMO")
    print("    " + datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    print("="*70)
    
    # Run demos
    service = demo_ibm_connection()
    circuits = demo_quantum_circuits()
    executor = demo_circuit_execution()
    em = demo_error_mitigation()
    coincidences = demo_coincidence_extraction()
    demo_hardware_vs_simulator()
    
    print("\n" + "="*70)
    print("    DEMONSTRATION COMPLETE")
    print("="*70)
    
    print("""
    Summary:
    --------
    ✓ IBM Quantum service connection demonstrated
    ✓ QEMWS quantum circuits created (Bell, GHZ, QPE)
    ✓ Circuit execution on simulator
    ✓ Error mitigation techniques applied
    ✓ Coincidence extraction demonstrated
    
    IBM Quantum Integration Enables:
    - True quantum entanglement for QI mode
    - Hardware validation of quantum algorithms
    - Scalable quantum processing
    - Error-mitigated results
    
    To use real hardware:
    1. Get IBM Quantum account
    2. Set API token
    3. Run circuits on ibm_brisbane or similar
    """)
    
    return {
        'service': service,
        'circuits': circuits,
        'executor': executor
    }


if __name__ == '__main__':
    results = run_all_demos()
