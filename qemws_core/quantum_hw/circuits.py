"""
QEMWS Quantum Circuits
Quantum circuit implementations for QEMWS

Provides quantum circuits for entanglement
generation, distillation, and imaging.

Reference:
QEMWS Document: Quantum imaging with SPDC
and 250:1 noise rejection via distillation.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Any, Tuple
import logging

logger = logging.getLogger("QEMWS.QuantumHW.Circuits")

# Try to import Qiskit
try:
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
    from qiskit.circuit.library import (
        RealAmplitudes, EfficientSU2,
        TwoLocal, PauliTwoDesign
    )
    QISKIT_AVAILABLE = True
except ImportError:
    QISKIT_AVAILABLE = False


@dataclass
class CircuitMetrics:
    """Circuit metrics for analysis"""
    n_qubits: int
    depth: int
    n_gates: int
    n_cx_gates: int


class EntanglementCircuit:
    """
    Entanglement Generation Circuit
    
    Creates Bell states and GHZ states for
    quantum imaging applications.
    
    Reference:
    QEMWS Document: Entangled photon pairs for
    signal/idler wavelength operation.
    """
    
    def __init__(self, n_pairs: int = 1):
        """
        Initialize entanglement circuit
        
        Args:
            n_pairs: Number of entangled pairs to generate
        """
        self.n_pairs = n_pairs
        self._circuit = None
        
        if QISKIT_AVAILABLE:
            self._build_circuit()
    
    def _build_circuit(self):
        """Build entanglement circuit"""
        n_qubits = 2 * self.n_pairs
        
        qr = QuantumRegister(n_qubits, 'q')
        cr = ClassicalRegister(n_qubits, 'c')
        self._circuit = QuantumCircuit(qr, cr)
        
        # Create Bell pairs
        for i in range(self.n_pairs):
            signal_qubit = 2 * i
            idler_qubit = 2 * i + 1
            
            # Hadamard on signal
            self._circuit.h(signal_qubit)
            
            # CNOT to create entanglement
            self._circuit.cx(signal_qubit, idler_qubit)
        
        # Measurement
        self._circuit.measure(qr, cr)
    
    def get_circuit(self) -> Optional['QuantumCircuit']:
        """Get the quantum circuit"""
        return self._circuit
    
    def create_bell_state(self, state_type: str = "phi+") -> Optional['QuantumCircuit']:
        """
        Create specific Bell state
        
        Args:
            state_type: Bell state type (phi+, phi-, psi+, psi-)
            
        Returns:
            Circuit for Bell state
        """
        if not QISKIT_AVAILABLE:
            return None
        
        qc = QuantumCircuit(2)
        
        # Create |Φ+⟩ = (|00⟩ + |11⟩)/√2
        qc.h(0)
        qc.cx(0, 1)
        
        # Modify for other Bell states
        if state_type == "phi-":
            qc.z(0)  # |Φ-⟩ = (|00⟩ - |11⟩)/√2
        elif state_type == "psi+":
            qc.x(1)  # |Ψ+⟩ = (|01⟩ + |10⟩)/√2
        elif state_type == "psi-":
            qc.x(1)
            qc.z(0)  # |Ψ-⟩ = (|01⟩ - |10⟩)/√2
        
        return qc
    
    def create_ghz_state(self, n_qubits: int = 3) -> Optional['QuantumCircuit']:
        """
        Create GHZ state
        
        |GHZ⟩ = (|00...0⟩ + |11...1⟩)/√2
        
        Args:
            n_qubits: Number of qubits
            
        Returns:
            GHZ state circuit
        """
        if not QISKIT_AVAILABLE:
            return None
        
        qc = QuantumCircuit(n_qubits)
        
        qc.h(0)
        for i in range(n_qubits - 1):
            qc.cx(i, i + 1)
        
        return qc
    
    def get_metrics(self) -> Optional[CircuitMetrics]:
        """Get circuit metrics"""
        if self._circuit is None:
            return None
        
        return CircuitMetrics(
            n_qubits=self._circuit.num_qubits,
            depth=self._circuit.depth(),
            n_gates=len(self._circuit.data),
            n_cx_gates=self._circuit.count_ops().get('cx', 0)
        )


class DistillationCircuit:
    """
    Entanglement Distillation Circuit
    
    Implements DEJMPS protocol for improving
    entanglement fidelity with noise rejection.
    
    Reference:
    QEMWS Document: 250:1 noise rejection ratio
    through quantum distillation.
    """
    
    def __init__(self, n_rounds: int = 1):
        """
        Initialize distillation circuit
        
        Args:
            n_rounds: Number of distillation rounds
        """
        self.n_rounds = n_rounds
        self._circuit = None
        
        if QISKIT_AVAILABLE:
            self._build_circuit()
    
    def _build_circuit(self):
        """Build distillation circuit"""
        # DEJMPS protocol requires 4 qubits
        # Two pairs: target pair and sacrifice pair
        qr = QuantumRegister(4, 'q')
        cr = ClassicalRegister(2, 'c')
        self._circuit = QuantumCircuit(qr, cr)
        
        # Assume input is two noisy Bell pairs
        # Apply bilateral CNOT
        self._circuit.cx(0, 2)  # Signal-to-signal
        self._circuit.cx(1, 3)  # Idler-to-idler
        
        # Measure sacrifice pair
        self._circuit.measure([2, 3], [0, 1])
        
        # Post-selection: keep if both measurements agree
        # This is handled classically after execution
    
    def get_circuit(self) -> Optional['QuantumCircuit']:
        """Get the distillation circuit"""
        return self._circuit
    
    def create_recurrence_protocol(
        self,
        n_input_pairs: int = 2
    ) -> Optional['QuantumCircuit']:
        """
        Create recurrence distillation protocol
        
        Combines multiple pairs into higher-fidelity pairs.
        
        Args:
            n_input_pairs: Number of input pairs
            
        Returns:
            Recurrence protocol circuit
        """
        if not QISKIT_AVAILABLE:
            return None
        
        n_qubits = 2 * n_input_pairs
        qc = QuantumCircuit(n_qubits, n_input_pairs)
        
        # Apply bilateral rotations
        for i in range(0, n_qubits, 2):
            qc.ry(np.pi/4, i)
            qc.ry(np.pi/4, i + 1)
        
        # Bilateral CNOT between pairs
        for i in range(0, n_qubits - 2, 2):
            qc.cx(i, i + 2)
            qc.cx(i + 1, i + 3)
        
        # Measure sacrifice qubits
        for i in range(2, n_qubits, 2):
            qc.measure(i, i // 2)
        
        return qc
    
    def calculate_output_fidelity(
        self,
        input_fidelity: float
    ) -> float:
        """
        Calculate expected output fidelity
        
        For DEJMPS protocol:
        F_out = F² / (F² + (1-F)²)
        
        Args:
            input_fidelity: Input pair fidelity
            
        Returns:
            Expected output fidelity
        """
        F = input_fidelity
        F_sq = F * F
        one_minus_F_sq = (1 - F) * (1 - F)
        
        # DEJMPS formula
        F_out = F_sq / (F_sq + one_minus_F_sq)
        
        return F_out
    
    def calculate_success_probability(
        self,
        input_fidelity: float
    ) -> float:
        """
        Calculate distillation success probability
        
        Args:
            input_fidelity: Input pair fidelity
            
        Returns:
            Success probability
        """
        F = input_fidelity
        return F * F + (1 - F) * (1 - F)
    
    def get_metrics(self) -> Optional[CircuitMetrics]:
        """Get circuit metrics"""
        if self._circuit is None:
            return None
        
        return CircuitMetrics(
            n_qubits=self._circuit.num_qubits,
            depth=self._circuit.depth(),
            n_gates=len(self._circuit.data),
            n_cx_gates=self._circuit.count_ops().get('cx', 0)
        )


class QEMWSCircuits:
    """
    QEMWS Quantum Circuit Library
    
    Provides quantum circuits optimized for
    QEMWS quantum imaging and processing.
    
    Features:
    - Entanglement generation
    - Distillation protocols
    - Quantum phase estimation
    - Quantum state tomography
    """
    
    def __init__(self):
        self._circuits: Dict[str, Any] = {}
        logger.info("QEMWS circuit library initialized")
    
    def create_bell_state(self, state_type: str = 'phi+') -> Optional['QuantumCircuit']:
        """Create a Bell state circuit."""
        qc = EntanglementCircuit().create_bell_state(state_type)
        if qc is not None:
            self._circuits[f'bell_{state_type}'] = qc
        return qc
    
    def create_ghz_state(self, n_qubits: int = 3) -> Optional['QuantumCircuit']:
        """Create a GHZ state circuit."""
        qc = EntanglementCircuit().create_ghz_state(n_qubits)
        if qc is not None:
            self._circuits[f'ghz_{n_qubits}'] = qc
        return qc
    
    def create_entanglement_verification(self) -> Optional['QuantumCircuit']:
        """Create a Bell-CHSH entanglement verification circuit."""
        if not QISKIT_AVAILABLE:
            return None
        qc = QuantumCircuit(2, 2)
        qc.h(0)
        qc.cx(0, 1)
        qc.ry(-np.pi / 4, 1)
        qc.measure([0, 1], [0, 1])
        self._circuits['verification'] = qc
        return qc
    
    def create_qpe_circuit(self, n_counting: int = 4) -> Optional['QuantumCircuit']:
        """Create Quantum Phase Estimation circuit alias."""
        return self.create_phase_estimation_circuit(n_precision=n_counting)
    
    def create_imaging_circuit(
        self,
        n_signal_qubits: int = 4,
        n_idler_qubits: int = 4
    ) -> Optional['QuantumCircuit']:
        """
        Create quantum imaging circuit
        
        Models SPDC photon pair generation and
        coincidence detection.
        
        Args:
            n_signal_qubits: Signal register size
            n_idler_qubits: Idler register size
            
        Returns:
            Imaging circuit
        """
        if not QISKIT_AVAILABLE:
            return None
        
        n_total = n_signal_qubits + n_idler_qubits
        
        signal = QuantumRegister(n_signal_qubits, 'signal')
        idler = QuantumRegister(n_idler_qubits, 'idler')
        cr = ClassicalRegister(n_total, 'result')
        
        qc = QuantumCircuit(signal, idler, cr)
        
        # Create entangled pairs
        for i in range(min(n_signal_qubits, n_idler_qubits)):
            qc.h(signal[i])
            qc.cx(signal[i], idler[i])
        
        # Phase encoding (simulates target interaction)
        for i in range(n_signal_qubits):
            qc.rz(np.pi / (i + 1), signal[i])
        
        # Interference
        for i in range(n_signal_qubits - 1):
            qc.cx(signal[i], signal[i + 1])
        
        # Measurement
        qc.measure_all()
        
        self._circuits['imaging'] = qc
        return qc
    
    def create_noise_rejection_circuit(
        self,
        n_qubits: int = 4
    ) -> Optional['QuantumCircuit']:
        """
        Create noise rejection circuit
        
        Implements quantum error detection for
        250:1 noise rejection target.
        
        Args:
            n_qubits: Number of data qubits
            
        Returns:
            Noise rejection circuit
        """
        if not QISKIT_AVAILABLE:
            return None
        
        # Use parity check for noise detection
        data = QuantumRegister(n_qubits, 'data')
        ancilla = QuantumRegister(n_qubits - 1, 'ancilla')
        cr = ClassicalRegister(n_qubits - 1, 'syndrome')
        
        qc = QuantumCircuit(data, ancilla, cr)
        
        # Parity checks
        for i in range(n_qubits - 1):
            qc.cx(data[i], ancilla[i])
            qc.cx(data[i + 1], ancilla[i])
        
        # Measure syndrome
        qc.measure(ancilla, cr)
        
        self._circuits['noise_rejection'] = qc
        return qc
    
    def create_phase_estimation_circuit(
        self,
        n_precision: int = 4
    ) -> Optional['QuantumCircuit']:
        """
        Create quantum phase estimation circuit
        
        For holographic phase recovery.
        
        Args:
            n_precision: Precision qubits
            
        Returns:
            QPE circuit
        """
        if not QISKIT_AVAILABLE:
            return None
        
        precision = QuantumRegister(n_precision, 'precision')
        target = QuantumRegister(1, 'target')
        cr = ClassicalRegister(n_precision, 'result')
        
        qc = QuantumCircuit(precision, target, cr)
        
        # Initialize precision register in superposition
        for i in range(n_precision):
            qc.h(precision[i])
        
        # Initialize target in eigenstate
        qc.x(target[0])
        
        # Controlled unitary applications
        for i in range(n_precision):
            for _ in range(2 ** i):
                qc.cp(np.pi / 4, precision[i], target[0])
        
        # Inverse QFT
        for i in range(n_precision // 2):
            qc.swap(precision[i], precision[n_precision - 1 - i])
        
        for i in range(n_precision):
            for j in range(i):
                qc.cp(-np.pi / (2 ** (i - j)), precision[j], precision[i])
            qc.h(precision[i])
        
        # Measurement
        qc.measure(precision, cr)
        
        self._circuits['phase_estimation'] = qc
        return qc
    
    def create_tomography_circuit(
        self,
        n_qubits: int = 2,
        basis: str = 'z'
    ) -> Optional['QuantumCircuit']:
        """
        Create state tomography measurement circuit
        
        Args:
            n_qubits: Number of qubits
            basis: Measurement basis (x, y, z)
            
        Returns:
            Tomography circuit
        """
        if not QISKIT_AVAILABLE:
            return None
        
        qc = QuantumCircuit(n_qubits, n_qubits)
        
        # Rotate to measurement basis
        if basis == 'x':
            for i in range(n_qubits):
                qc.h(i)
        elif basis == 'y':
            for i in range(n_qubits):
                qc.sdg(i)
                qc.h(i)
        # z basis needs no rotation
        
        qc.measure_all()
        
        return qc
    
    def get_circuit(self, name: str) -> Optional['QuantumCircuit']:
        """Get stored circuit by name"""
        return self._circuits.get(name)
    
    def list_circuits(self) -> List[str]:
        """List available circuits"""
        return list(self._circuits.keys())
    
    def get_all_metrics(self) -> Dict[str, CircuitMetrics]:
        """Get metrics for all circuits"""
        metrics = {}
        for name, circuit in self._circuits.items():
            if circuit is not None:
                metrics[name] = CircuitMetrics(
                    n_qubits=circuit.num_qubits,
                    depth=circuit.depth(),
                    n_gates=len(circuit.data),
                    n_cx_gates=circuit.count_ops().get('cx', 0)
                )
        return metrics
