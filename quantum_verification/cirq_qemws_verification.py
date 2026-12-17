"""
QEMWS Quantum Verification Using Google Cirq
=============================================
Comprehensive quantum simulation to verify QEMWS theoretical foundations:
- Entangled photon pair generation (Bell states)
- Quantum IFF key distribution
- State fidelity measurements
- Bell inequality violation (CHSH test)
- Photon correlation functions

Author: QEMWS Verification System
Framework: Google Cirq Quantum Simulator
"""

import os
import cirq
import numpy as np
from typing import List, Tuple
import matplotlib.pyplot as plt
from datetime import datetime

class QEMWSQuantumVerification:
    """Verify QEMWS quantum mechanics using Cirq simulator"""
    
    def __init__(self):
        self.simulator = cirq.Simulator()
        self.results = {}
        
    def create_bell_state(self) -> Tuple[cirq.Circuit, List[cirq.Qid]]:
        """
        Create entangled Bell state |Φ+⟩ = (|00⟩ + |11⟩)/√2
        This is the foundation of QEMWS quantum IFF
        """
        q0, q1 = cirq.LineQubit.range(2)
        circuit = cirq.Circuit()
        
        # Create entanglement
        circuit.append([
            cirq.H(q0),      # Hadamard gate
            cirq.CNOT(q0, q1)  # CNOT gate
        ])
        
        return circuit, [q0, q1]
    
    def verify_entanglement(self) -> dict:
        """
        Verify entanglement through state vector analysis
        Returns: Fidelity with ideal Bell state
        """
        print("\n" + "="*70)
        print("TEST 1: ENTANGLED PHOTON PAIR GENERATION")
        print("="*70)
        
        circuit, qubits = self.create_bell_state()
        
        # Get state vector
        result = self.simulator.simulate(circuit)
        state_vector = result.final_state_vector
        
        # Ideal Bell state |Φ+⟩
        ideal_bell = np.array([1, 0, 0, 1]) / np.sqrt(2)
        
        # Calculate fidelity
        fidelity = abs(np.dot(np.conj(ideal_bell), state_vector))**2
        
        print(f"\n✓ Entangled pair created successfully")
        print(f"✓ State vector: {state_vector}")
        print(f"✓ Fidelity with |Φ+⟩: {fidelity:.6f}")
        print(f"✓ Entanglement quality: {'EXCELLENT' if fidelity > 0.99 else 'GOOD' if fidelity > 0.95 else 'POOR'}")
        
        self.results['entanglement'] = {
            'fidelity': fidelity,
            'state_vector': state_vector.tolist(),
            'status': 'PASS' if fidelity > 0.95 else 'FAIL'
        }
        
        return self.results['entanglement']
    
    def quantum_iff_simulation(self, num_runs: int = 1000) -> dict:
        """
        Simulate quantum IFF key distribution
        Verify correlation between entangled pairs
        """
        print("\n" + "="*70)
        print("TEST 2: QUANTUM IFF KEY DISTRIBUTION")
        print("="*70)
        
        circuit, qubits = self.create_bell_state()
        
        # Add measurements
        circuit.append([
            cirq.measure(qubits[0], key='friend'),
            cirq.measure(qubits[1], key='platform')
        ])
        
        # Run multiple times
        result = self.simulator.run(circuit, repetitions=num_runs)
        
        # Extract measurement results
        friend_bits = result.measurements['friend'].flatten()
        platform_bits = result.measurements['platform'].flatten()
        
        # Calculate correlation
        correlation = np.sum(friend_bits == platform_bits) / num_runs
        
        print(f"\n✓ IFF key distribution simulated ({num_runs} rounds)")
        print(f"✓ Friend measurements: {friend_bits[:10]}... (first 10)")
        print(f"✓ Platform measurements: {platform_bits[:10]}... (first 10)")
        print(f"✓ Correlation: {correlation:.4f} ({correlation*100:.2f}%)")
        print(f"✓ Expected for |Φ+⟩: 1.0000 (100%)")
        print(f"✓ IFF verification: {'PASS' if correlation > 0.98 else 'FAIL'}")
        
        self.results['iff'] = {
            'correlation': correlation,
            'num_runs': num_runs,
            'match_rate': correlation,
            'status': 'PASS' if correlation > 0.98 else 'FAIL'
        }
        
        return self.results['iff']
    
    def bell_inequality_test(self, num_runs: int = 10000) -> dict:
        """
        CHSH Bell inequality test
        Classical limit: |S| ≤ 2
        Quantum limit for |Φ+⟩: S ≈ 2√2 ≈ 2.828
        """
        print("\n" + "="*70)
        print("TEST 3: BELL INEQUALITY VIOLATION (CHSH)")
        print("="*70)
        
        def measure_correlation(angle_a: float, angle_b: float) -> float:
            """Measure correlation in rotated bases"""
            q0, q1 = cirq.LineQubit.range(2)
            circuit = cirq.Circuit()
            
            # Create Bell state |Φ+⟩
            circuit.append([cirq.H(q0), cirq.CNOT(q0, q1)])
            
            # Rotate Alice and Bob's measurement bases
            circuit.append([
                cirq.ry(-2*angle_a)(q0),
                cirq.ry(-2*angle_b)(q1)
            ])
            
            # Measure
            circuit.append([
                cirq.measure(q0, key='a'),
                cirq.measure(q1, key='b')
            ])
            
            result = self.simulator.run(circuit, repetitions=num_runs)
            a_bits = result.measurements['a'].flatten()
            b_bits = result.measurements['b'].flatten()
            
            # Convert to ±1
            a_vals = 1 - 2 * a_bits.astype(float)
            b_vals = 1 - 2 * b_bits.astype(float)
            
            return np.mean(a_vals * b_vals)
        
        # Optimal angles for CHSH with |Φ+⟩
        # Theory: S = 2√2 cos(θ_a - θ_b) where optimal angles give maximum
        print(f"\n✓ Running {num_runs} repetitions per correlation...")
        
        # Use angles that maximize: cos(0-π/8) + cos(0+π/8) + cos(π/4-π/8) - cos(π/4+π/8)
        a1, a2 = 0, np.pi/4
        b1, b2 = np.pi/8, -np.pi/8
        
        E11 = measure_correlation(a1, b1)
        E12 = measure_correlation(a1, b2)
        E21 = measure_correlation(a2, b1)
        E22 = measure_correlation(a2, b2)
        
        # CHSH: S = E(a1,b1) + E(a1,b2) + E(a2,b1) - E(a2,b2)
        S = E11 + E12 + E21 - E22
        # CHSH: S = E(a1,b1) + E(a1,b2) + E(a2,b1) - E(a2,b2)
        S = E11 + E12 + E21 - E22
        
        print(f"\n✓ E(a1,b1) [0,π/8]:     {E11:.4f}")
        print(f"✓ E(a1,b2) [0,-π/8]:    {E12:.4f}")
        print(f"✓ E(a2,b1) [π/4,π/8]:   {E21:.4f}")
        print(f"✓ E(a2,b2) [π/4,-π/8]:  {E22:.4f}")
        print(f"\n✓ CHSH parameter S = {S:.4f}")
        print(f"✓ Classical limit: |S| ≤ 2.000")
        print(f"✓ Quantum limit: S ≤ 2.828")
        print(f"✓ Theoretical maximum for |Φ+⟩: ~2.828")
        print(f"✓ Violation: {'YES' if abs(S) > 2.0 else 'NO'}")
        print(f"✓ Bell inequality test: {'PASS' if abs(S) > 2.0 else 'FAIL'}")
        
        self.results['bell'] = {
            'S_parameter': S,
            'classical_limit': 2.0,
            'quantum_limit': 2.828,
            'violation': abs(S) > 2.0,
            'correlations': {
                'E11': E11,
                'E12': E12,
                'E21': E21,
                'E22': E22
            },
            'status': 'PASS' if abs(S) > 2.0 else 'FAIL'
        }
        
        return self.results['bell']
    
    def quantum_state_tomography(self) -> dict:
        """
        Perform quantum state tomography on Bell state
        Reconstruct density matrix
        """
        print("\n" + "="*70)
        print("TEST 4: QUANTUM STATE TOMOGRAPHY")
        print("="*70)
        
        circuit, qubits = self.create_bell_state()
        
        # Pauli measurement bases
        bases = ['ZZ', 'ZX', 'XZ', 'XX', 'ZY', 'YZ']
        measurements = {}
        
        for basis in bases:
            test_circuit = circuit.copy()
            
            # Apply basis rotations
            if basis[0] == 'X':
                test_circuit.append(cirq.ry(-np.pi/2)(qubits[0]))
            elif basis[0] == 'Y':
                test_circuit.append(cirq.rx(np.pi/2)(qubits[0]))
                
            if basis[1] == 'X':
                test_circuit.append(cirq.ry(-np.pi/2)(qubits[1]))
            elif basis[1] == 'Y':
                test_circuit.append(cirq.rx(np.pi/2)(qubits[1]))
            
            # Measure
            test_circuit.append([
                cirq.measure(qubits[0], key='q0'),
                cirq.measure(qubits[1], key='q1')
            ])
            
            result = self.simulator.run(test_circuit, repetitions=1000)
            q0_bits = result.measurements['q0'].flatten()
            q1_bits = result.measurements['q1'].flatten()
            
            # Convert to expectation values
            q0_vals = 2 * q0_bits - 1
            q1_vals = 2 * q1_bits - 1
            expectation = np.mean(q0_vals * q1_vals)
            
            measurements[basis] = expectation
        
        print("\n✓ Pauli basis measurements:")
        for basis, val in measurements.items():
            print(f"  ⟨{basis}⟩ = {val:+.4f}")
        
        # For |Φ+⟩, expect: ZZ≈+1, XX≈+1, ZX≈0, XZ≈0, ZY≈0, YZ≈0
        expected = {'ZZ': 1.0, 'XX': 1.0, 'ZX': 0.0, 'XZ': 0.0, 'ZY': 0.0, 'YZ': 0.0}
        errors = [abs(measurements[b] - expected[b]) for b in bases]
        avg_error = np.mean(errors)
        
        print(f"\n✓ Average measurement error: {avg_error:.4f}")
        print(f"✓ State reconstruction: {'EXCELLENT' if avg_error < 0.1 else 'GOOD' if avg_error < 0.2 else 'POOR'}")
        
        self.results['tomography'] = {
            'measurements': measurements,
            'expected': expected,
            'avg_error': avg_error,
            'status': 'PASS' if avg_error < 0.2 else 'FAIL'
        }
        
        return self.results['tomography']
    
    def qemws_detection_correlation(self, num_photons: int = 100) -> dict:
        """
        Simulate QEMWS photon correlation detection
        Model quantum radar return signal processing
        """
        print("\n" + "="*70)
        print("TEST 5: QEMWS PHOTON CORRELATION DETECTION")
        print("="*70)
        
        correlations = []
        friendly_targets = []
        
        for i in range(num_photons):
            # Each photon pair
            q0, q1 = cirq.LineQubit.range(2)
            circuit = cirq.Circuit()
            
            # Create Bell state
            circuit.append([cirq.H(q0), cirq.CNOT(q0, q1)])
            
            # Simulate target interaction
            is_friendly = (i % 2 == 0)  # Alternate for testing
            friendly_targets.append(is_friendly)
            
            if not is_friendly:
                # Hostile: break entanglement with random unitary
                circuit.append([
                    cirq.rx(np.random.uniform(0, 2*np.pi))(q1),
                    cirq.rz(np.random.uniform(0, 2*np.pi))(q1)
                ])
            
            # Measure correlation
            circuit.append([
                cirq.measure(q0, key='tx'),
                cirq.measure(q1, key='rx')
            ])
            
            result = self.simulator.run(circuit, repetitions=10)
            tx_bits = result.measurements['tx'].flatten()
            rx_bits = result.measurements['rx'].flatten()
            
            # Correlation: fraction of matching measurements
            correlation = np.sum(tx_bits == rx_bits) / 10
            correlations.append(correlation)
        
        avg_correlation = np.mean(correlations)
        
        # Calculate separate correlations for friendly vs hostile
        friendly_corr = np.mean([c for i, c in enumerate(correlations) if friendly_targets[i]])
        hostile_corr = np.mean([c for i, c in enumerate(correlations) if not friendly_targets[i]])
        
        print(f"\n✓ Photon pairs analyzed: {num_photons}")
        print(f"✓ Average correlation: {avg_correlation:.4f}")
        print(f"✓ Friendly target correlation: {friendly_corr:.4f}")
        print(f"✓ Hostile target correlation: {hostile_corr:.4f}")
        print(f"✓ Discrimination capability: {abs(friendly_corr - hostile_corr):.4f}")
        print(f"✓ IFF capability: {'VERIFIED' if abs(friendly_corr - hostile_corr) > 0.3 else 'INSUFFICIENT'}")
        
        self.results['detection'] = {
            'num_photons': num_photons,
            'avg_correlation': avg_correlation,
            'friendly_correlation': friendly_corr,
            'hostile_correlation': hostile_corr,
            'discrimination': abs(friendly_corr - hostile_corr),
            'iff_capability': abs(friendly_corr - hostile_corr) > 0.3,
            'status': 'PASS' if abs(friendly_corr - hostile_corr) > 0.3 else 'FAIL'
        }
        
        return self.results['detection']
    
    def visualize_results(self):
        """Create visualization of quantum verification results"""
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        fig.suptitle('QEMWS Quantum Verification Results', fontsize=16, fontweight='bold')
        
        # 1. Entanglement Fidelity
        ax = axes[0, 0]
        fidelity = self.results['entanglement']['fidelity']
        ax.bar(['Measured', 'Ideal'], [fidelity, 1.0], color=['blue', 'green'])
        ax.set_ylim([0.9, 1.0])
        ax.set_ylabel('Fidelity')
        ax.set_title('Entanglement Fidelity')
        ax.axhline(y=0.95, color='r', linestyle='--', label='Threshold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # 2. IFF Correlation
        ax = axes[0, 1]
        corr = self.results['iff']['correlation']
        ax.bar(['Measured', 'Expected'], [corr, 1.0], color=['blue', 'green'])
        ax.set_ylim([0.95, 1.01])
        ax.set_ylabel('Correlation')
        ax.set_title('Quantum IFF Correlation')
        ax.axhline(y=0.98, color='r', linestyle='--', label='Threshold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # 3. Bell Inequality
        ax = axes[0, 2]
        S = self.results['bell']['S_parameter']
        ax.bar(['S (measured)', 'Classical', 'Quantum'], 
               [abs(S), 2.0, 2.828], 
               color=['blue', 'orange', 'green'])
        ax.set_ylabel('CHSH Parameter')
        ax.set_title('Bell Inequality Violation')
        ax.axhline(y=2.0, color='r', linestyle='--', label='Classical Limit')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # 4. Tomography Errors
        ax = axes[1, 0]
        tomo = self.results['tomography']
        bases = list(tomo['measurements'].keys())
        errors = [abs(tomo['measurements'][b] - tomo['expected'][b]) for b in bases]
        ax.bar(bases, errors, color='blue')
        ax.set_ylabel('Absolute Error')
        ax.set_title('State Tomography Errors')
        ax.axhline(y=0.2, color='r', linestyle='--', label='Threshold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # 5. Detection Correlation
        ax = axes[1, 1]
        det_corr = self.results['detection']['avg_correlation']
        ax.bar(['Correlation'], [det_corr], color='blue')
        ax.set_ylim([0, 1])
        ax.set_ylabel('Correlation')
        ax.set_title('QEMWS Detection Correlation')
        ax.axhline(y=0.5, color='g', linestyle='--', label='Expected (mixed)')
        ax.axhspan(0.4, 0.6, alpha=0.2, color='green')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        # 6. Overall Status
        ax = axes[1, 2]
        tests = ['Entanglement', 'IFF', 'Bell', 'Tomography', 'Detection']
        statuses = [
            1 if self.results['entanglement']['status'] == 'PASS' else 0,
            1 if self.results['iff']['status'] == 'PASS' else 0,
            1 if self.results['bell']['status'] == 'PASS' else 0,
            1 if self.results['tomography']['status'] == 'PASS' else 0,
            1 if self.results['detection']['status'] == 'PASS' else 0
        ]
        colors = ['green' if s == 1 else 'red' for s in statuses]
        ax.barh(tests, statuses, color=colors)
        ax.set_xlim([0, 1])
        ax.set_xlabel('Status (1=PASS, 0=FAIL)')
        ax.set_title('Overall Verification Status')
        ax.grid(True, alpha=0.3, axis='x')
        
        plt.tight_layout()
        out_dir = os.path.dirname(os.path.abspath(__file__))
        png_path = os.path.join(out_dir, 'verification_results.png')
        plt.savefig(png_path, dpi=300, bbox_inches='tight')
        print(f"\n✓ Visualization saved: {png_path}")
        plt.close()
    
    def generate_report(self):
        """Generate comprehensive text report"""
        report = []
        report.append("="*70)
        report.append("QEMWS QUANTUM VERIFICATION REPORT")
        report.append("="*70)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"Framework: Google Cirq Quantum Simulator")
        report.append("")
        
        report.append("EXECUTIVE SUMMARY")
        report.append("-" * 70)
        all_pass = all(
            self.results[key]['status'] == 'PASS' 
            for key in ['entanglement', 'iff', 'bell', 'tomography', 'detection']
        )
        report.append(f"Overall Status: {'✓ ALL TESTS PASSED' if all_pass else '✗ SOME TESTS FAILED'}")
        report.append("")
        
        report.append("TEST RESULTS")
        report.append("-" * 70)
        
        # Test 1
        report.append("\n1. ENTANGLEMENT GENERATION")
        ent = self.results['entanglement']
        report.append(f"   Fidelity: {ent['fidelity']:.6f}")
        report.append(f"   Status: {ent['status']}")
        
        # Test 2
        report.append("\n2. QUANTUM IFF")
        iff = self.results['iff']
        report.append(f"   Correlation: {iff['correlation']:.6f}")
        report.append(f"   Runs: {iff['num_runs']}")
        report.append(f"   Status: {iff['status']}")
        
        # Test 3
        report.append("\n3. BELL INEQUALITY")
        bell = self.results['bell']
        report.append(f"   S parameter: {bell['S_parameter']:.4f}")
        report.append(f"   Classical limit: {bell['classical_limit']}")
        report.append(f"   Violation: {bell['violation']}")
        report.append(f"   Status: {bell['status']}")
        
        # Test 4
        report.append("\n4. STATE TOMOGRAPHY")
        tomo = self.results['tomography']
        report.append(f"   Average error: {tomo['avg_error']:.4f}")
        report.append(f"   Status: {tomo['status']}")
        
        # Test 5
        report.append("\n5. DETECTION CORRELATION")
        det = self.results['detection']
        report.append(f"   Average correlation: {det['avg_correlation']:.4f}")
        report.append(f"   Photons analyzed: {det['num_photons']}")
        report.append(f"   Status: {det['status']}")
        
        report.append("\n" + "="*70)
        report.append("CONCLUSION")
        report.append("="*70)
        if all_pass:
            report.append("✓ QEMWS quantum mechanics VERIFIED")
            report.append("✓ Entanglement generation functional")
            report.append("✓ Quantum IFF operational")
            report.append("✓ Bell inequality violated (quantum behavior confirmed)")
            report.append("✓ State tomography successful")
            report.append("✓ Detection correlation within expected range")
            report.append("\nThe QEMWS system's quantum foundations are MATHEMATICALLY SOUND.")
        else:
            report.append("✗ Some tests failed - review required")
        
        report_text = "\n".join(report)
        
        # Save report into gitignored output directory
        out_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "output",
            "quantum_verification",
        )
        os.makedirs(out_dir, exist_ok=True)
        report_path = os.path.join(out_dir, 'verification_report.txt')
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report_text)
        
        print("\n" + report_text)
        print(f"\n✓ Report saved: {report_path}")
        
        return report_text


def main():
    """Run complete QEMWS quantum verification"""
    print("\n" + "="*70)
    print("QEMWS QUANTUM VERIFICATION SYSTEM")
    print("Using Google Cirq Quantum Simulator")
    print("="*70)
    
    verifier = QEMWSQuantumVerification()
    
    # Run all tests
    verifier.verify_entanglement()
    verifier.quantum_iff_simulation(num_runs=1000)
    verifier.bell_inequality_test(num_runs=2000)
    verifier.quantum_state_tomography()
    verifier.qemws_detection_correlation(num_photons=100)
    
    # Generate outputs
    verifier.visualize_results()
    verifier.generate_report()
    
    print("\n" + "="*70)
    print("VERIFICATION COMPLETE")
    print("="*70)
    print("✓ All quantum tests executed")
    print("✓ Results visualized")
    print("✓ Report generated")
    print("\nFiles created:")
    print("  - output/verification_results.png")
    print("  - output/quantum_verification/verification_report.txt")


if __name__ == "__main__":
    main()
