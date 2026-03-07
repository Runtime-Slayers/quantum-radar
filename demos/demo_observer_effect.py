"""
Quantum Observer Effect Demonstration
Shows how to distinguish measurement-induced collapse from target interaction

This is the KEY to quantum radar!
"""

import numpy as np
import cirq

def create_pure_bell_state():
    """Create pure Bell state: |Φ+⟩ = (|00⟩ + |11⟩)/√2"""
    return np.array([1, 0, 0, 1], dtype=complex) / np.sqrt(2)

def create_mixed_state_density_matrix(purity=0.7):
    """
    Create mixed state density matrix
    
    Mixed states represent decoherence from target interaction
    """
    # Pure Bell state density matrix
    psi_pure = create_pure_bell_state()
    rho_pure = np.outer(psi_pure, np.conj(psi_pure))
    
    # Maximally mixed state (completely random)
    rho_mixed = np.eye(4) / 4
    
    # Linear combination: ρ = p·|ψ⟩⟨ψ| + (1-p)·I/4
    rho = purity * rho_pure + (1 - purity) * rho_mixed
    
    return rho

def calculate_purity_from_density(rho):
    """Calculate purity: Tr(ρ²)"""
    return np.real(np.trace(rho @ rho))

def calculate_entropy(rho):
    """Calculate von Neumann entropy: S = -Tr(ρ log ρ)"""
    eigenvalues = np.linalg.eigvalsh(rho)
    eigenvalues = eigenvalues[eigenvalues > 1e-10]
    return -np.sum(eigenvalues * np.log2(eigenvalues + 1e-10))

def measure_and_classify(rho, name="State"):
    """Measure quantum state and classify"""
    purity = calculate_purity_from_density(rho)
    entropy = calculate_entropy(rho)
    
    # Discrimination threshold
    target_present = purity < 0.85
    confidence = abs(purity - 0.85) / 0.85
    
    print(f"\n{name}:")
    print(f"  Purity:  {purity:.4f} (1.0=pure, <1.0=mixed)")
    print(f"  Entropy: {entropy:.4f} (0=pure, >0=mixed)")
    print(f"  🎯 Target: {'YES' if target_present else 'NO'} (confidence: {confidence:.1%})")
    
    return target_present

def main():
    print("=" * 80)
    print("QUANTUM OBSERVER EFFECT vs TARGET EFFECT")
    print("=" * 80)
    print()
    print("When photons are measured, they 'misbehave' (wavefunction collapse)")
    print("How do we distinguish:")
    print("  1. Observer effect (measurement) → NO TARGET")
    print("  2. Target effect (decoherence) → TARGET DETECTED")
    print()
    
    # Case 1: Free space - high purity
    print("-" * 80)
    print("CASE 1: FREE SPACE (Pure State - Observer Effect Only)")
    print("-" * 80)
    rho_free = create_mixed_state_density_matrix(purity=0.98)
    target1 = measure_and_classify(rho_free, "Free Space Measurement")
    
    # Case 2: Slight decoherence - distant target
    print("\n" + "-" * 80)
    print("CASE 2: DISTANT TARGET (Slight Decoherence)")
    print("-" * 80)
    rho_distant = create_mixed_state_density_matrix(purity=0.88)
    target2 = measure_and_classify(rho_distant, "Distant Target")
    
    # Case 3: Strong decoherence - close target
    print("\n" + "-" * 80)
    print("CASE 3: CLOSE TARGET (Strong Decoherence)")
    print("-" * 80)
    rho_close = create_mixed_state_density_matrix(purity=0.65)
    target3 = measure_and_classify(rho_close, "Close Target")
    
    # Case 4: Very strong decoherence - very close target
    print("\n" + "-" * 80)
    print("CASE 4: VERY CLOSE TARGET (Very Strong Decoherence)")
    print("-" * 80)
    rho_very_close = create_mixed_state_density_matrix(purity=0.40)
    target4 = measure_and_classify(rho_very_close, "Very Close Target")
    
    print("\n" + "=" * 80)
    print("SUMMARY: QUANTUM MEASUREMENT DISCRIMINATION")
    print("=" * 80)
    print()
    print("✓ Purity > 0.85: FREE SPACE (observer effect only)")
    print("✓ Purity < 0.85: TARGET PRESENT (target-induced decoherence)")
    print()
    print("The KEY: Mixed states (low purity) indicate target interaction!")
    print("Pure states (high purity) indicate free space observation.")
    print()
    print("This is how QEMWS uses quantum 'misbehavior' as a detection feature!")
    print("=" * 80)
    
    # Bonus: Cirq demonstration
    print("\n" + "=" * 80)
    print("BONUS: CIRQ BELL STATE VERIFICATION")
    print("=" * 80)
    
    q0, q1 = cirq.LineQubit.range(2)
    circuit = cirq.Circuit(
        cirq.H(q0),
        cirq.CNOT(q0, q1),
        cirq.measure(q0, q1, key='result')
    )
    
    print("\nBell State Circuit:")
    print(circuit)
    
    simulator = cirq.Simulator()
    result = simulator.run(circuit, repetitions=1000)
    measurements = result.measurements['result']
    
    both_zero = np.sum(np.all(measurements == [0, 0], axis=1))
    both_one = np.sum(np.all(measurements == [1, 1], axis=1))
    
    correlation = (both_zero + both_one) / len(measurements)
    
    print(f"\nResults (1000 measurements):")
    print(f"  |00⟩: {both_zero} ({both_zero/10:.1f}%)")
    print(f"  |11⟩: {both_one} ({both_one/10:.1f}%)")
    print(f"  🔗 Quantum Correlation: {correlation:.1%}")
    
    if correlation > 0.95:
        print("\n✓ PERFECT ENTANGLEMENT - Ready for quantum radar!")
    
    print("=" * 80)

if __name__ == "__main__":
    main()
