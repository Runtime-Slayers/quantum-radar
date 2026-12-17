"""
Entanglement Management for QEMWS
Manages quantum correlations between signal and idler photons

The entanglement is the key to "imaging with undetected photons":
- Signal photon is measured locally
- Idler photon illuminates target but is NEVER detected
- Correlation reveals target information via signal measurement alone
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, Tuple, List
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.Entanglement")


class EntanglementType(Enum):
    """Types of quantum entanglement"""
    POLARIZATION = "polarization"
    TIME_ENERGY = "time_energy"
    POSITION_MOMENTUM = "position_momentum"
    HYBRID = "hybrid"


@dataclass
class EntanglementState:
    """Quantum entanglement state"""
    type: EntanglementType
    fidelity: float  # 0-1, quality of entanglement
    purity: float  # 0-1, how mixed is the state
    concurrence: float  # 0-1, entanglement measure
    negativity: float  # 0-0.5, entanglement witness
    creation_time: float  # ns, age of entanglement
    coherence_length_m: float  # Spatial extent of coherence


class EntanglementManager:
    """
    Manages quantum entanglement for QEMWS imaging
    
    Maintains and tracks entanglement between signal-idler pairs.
    Provides correlation data for quantum imaging algorithms.
    
    Physics:
    For SPDC Type-II in BBO:
    |ψ⟩ = 1/√2 (|H⟩s|V⟩i + e^(iφ)|V⟩s|H⟩i)
    
    The entanglement enables:
    1. Ghost imaging - idler illuminates, signal images
    2. Induced coherence - interference without idler detection
    3. Quantum holography - phase information preserved
    """
    
    def __init__(self, config: Optional[dict] = None):
        self.config = config or {}
        
        # Entanglement parameters
        self.entanglement_type = EntanglementType.TIME_ENERGY
        self.target_fidelity = 0.95
        
        # Decoherence parameters
        self.decoherence_rate_per_km = 0.02  # Fidelity loss per km
        self.max_coherence_time_us = 100  # Microseconds
        
        # Tracking
        self._active_pairs = 0
        self._total_pairs = 0
        self._decoherence_events = 0
        
        logger.info("Entanglement manager initialized")
    
    def create_entangled_state(
        self, 
        n_pairs: int = 1
    ) -> List[EntanglementState]:
        """
        Create entangled states for imaging
        
        Args:
            n_pairs: Number of entangled pairs
            
        Returns:
            List of EntanglementState objects
        """
        states = []
        
        for _ in range(n_pairs):
            # Initial high-quality entanglement
            fidelity = np.clip(np.random.normal(self.target_fidelity, 0.02), 0.85, 1.0)
            purity = fidelity ** 2  # Approximation
            
            # Entanglement measures
            concurrence = self._calculate_concurrence(fidelity)
            negativity = self._calculate_negativity(fidelity)
            
            state = EntanglementState(
                type=self.entanglement_type,
                fidelity=fidelity,
                purity=purity,
                concurrence=concurrence,
                negativity=negativity,
                creation_time=0.0,
                coherence_length_m=self._calculate_coherence_length()
            )
            
            states.append(state)
            self._total_pairs += 1
            self._active_pairs += 1
        
        return states
    
    def _calculate_concurrence(self, fidelity: float) -> float:
        """
        Calculate concurrence (entanglement measure)
        
        C = max(0, 2F - 1) for Werner states
        """
        return max(0, 2 * fidelity - 1)
    
    def _calculate_negativity(self, fidelity: float) -> float:
        """
        Calculate negativity (entanglement witness)
        
        N = (C^2)/2 for pure states
        """
        c = self._calculate_concurrence(fidelity)
        return c / 2
    
    def _calculate_coherence_length(self) -> float:
        """Calculate spatial coherence length"""
        # Based on SPDC bandwidth
        c = 3e8  # m/s
        bandwidth_hz = 1e12  # ~5nm @ 910nm
        return c / bandwidth_hz  # ~300 microns
    
    def propagate_entanglement(
        self, 
        state: EntanglementState,
        distance_m: float,
        time_elapsed_ns: float
    ) -> EntanglementState:
        """
        Update entanglement after propagation
        
        Models:
        - Distance-dependent decoherence
        - Time-dependent decoherence
        - Atmospheric effects
        
        Args:
            state: Current entanglement state
            distance_m: Propagation distance in meters
            time_elapsed_ns: Time since creation
            
        Returns:
            Updated EntanglementState
        """
        # Distance-based fidelity loss
        distance_km = distance_m / 1000
        fidelity_loss_distance = self.decoherence_rate_per_km * distance_km
        
        # Time-based fidelity loss (exponential decay)
        time_us = time_elapsed_ns / 1000
        fidelity_loss_time = 1 - np.exp(-time_us / self.max_coherence_time_us)
        
        # Combined fidelity
        new_fidelity = state.fidelity * (1 - fidelity_loss_distance) * (1 - fidelity_loss_time)
        new_fidelity = max(0.5, new_fidelity)  # Minimum before "death"
        
        # Check for decoherence event
        if new_fidelity < 0.6:
            self._decoherence_events += 1
            logger.warning(f"Low entanglement fidelity: {new_fidelity:.3f}")
        
        return EntanglementState(
            type=state.type,
            fidelity=new_fidelity,
            purity=new_fidelity ** 2,
            concurrence=self._calculate_concurrence(new_fidelity),
            negativity=self._calculate_negativity(new_fidelity),
            creation_time=time_elapsed_ns,
            coherence_length_m=state.coherence_length_m * np.sqrt(new_fidelity / state.fidelity)
        )
    
    def verify_entanglement(
        self, 
        state: EntanglementState,
        method: str = 'bell'
    ) -> Tuple[bool, float]:
        """
        Verify entanglement quality
        
        Methods:
        - 'bell': Bell inequality test
        - 'witness': Entanglement witness
        - 'tomography': Full state tomography
        
        Args:
            state: Entanglement state to verify
            method: Verification method
            
        Returns:
            (is_entangled, confidence)
        """
        if method == 'bell':
            # CHSH inequality: S ≤ 2 for classical, S ≤ 2√2 for quantum
            # Simulated Bell parameter based on fidelity
            S = 2 * np.sqrt(2) * state.fidelity  # Max for ideal state
            is_entangled = S > 2.0
            confidence = (S - 2) / (2 * np.sqrt(2) - 2)
            
        elif method == 'witness':
            # Entanglement witness: negative expectation = entangled
            witness_value = 0.5 - state.fidelity
            is_entangled = witness_value < 0
            confidence = -witness_value if is_entangled else 0
            
        elif method == 'tomography':
            # Full state reconstruction (simplified)
            is_entangled = state.concurrence > 0
            confidence = state.concurrence
            
        else:
            raise ValueError(f"Unknown method: {method}")
        
        return is_entangled, float(confidence)
    
    def calculate_correlation_matrix(
        self,
        signal_measurements: np.ndarray,
        idler_info: np.ndarray
    ) -> np.ndarray:
        """
        Calculate quantum correlation matrix
        
        For imaging, this correlates signal detections with
        idler path information to reconstruct target.
        
        Args:
            signal_measurements: Signal photon measurement results
            idler_info: Idler photon path/phase information
            
        Returns:
            Correlation matrix for image reconstruction
        """
        # Normalize
        signal_norm = (signal_measurements - np.mean(signal_measurements)) / (np.std(signal_measurements) + 1e-10)
        idler_norm = (idler_info - np.mean(idler_info)) / (np.std(idler_info) + 1e-10)
        
        # Cross-correlation
        correlation = np.outer(signal_norm.flatten(), idler_norm.flatten())
        
        return correlation
    
    def induced_coherence_imaging(
        self,
        signal_intensity: np.ndarray,
        idler_phase_info: np.ndarray,
        visibility: float = 0.9
    ) -> np.ndarray:
        """
        Induced coherence imaging algorithm
        
        Uses the phenomenon that entangled photon pairs show
        interference even when only one photon is detected.
        
        The idler's interaction with the target modifies the
        interference pattern of the signal - enabling imaging
        of objects that never scatter detected light.
        
        Reference:
        Lemos, G. B., et al. (2014). Nature, 512(7515), 409-412.
        
        Args:
            signal_intensity: Measured signal intensities
            idler_phase_info: Phase information from idler path
            visibility: Interference visibility (0-1)
            
        Returns:
            Reconstructed image of target
        """
        # Interference pattern: I = I0 * (1 + V * cos(φ))
        # φ contains target information via idler interaction
        
        # Visibility is reduced by target absorption
        effective_visibility = visibility * (1 - np.mean(idler_phase_info) / np.pi)
        
        # Reconstruct intensity based on phase
        reconstructed = signal_intensity * (1 + effective_visibility * np.cos(idler_phase_info))
        
        return reconstructed
    
    def generate_bell_state(self, state_type: str = 'phi_plus') -> np.ndarray:
        """Generate normalized two-qubit Bell state vector."""
        inv_sqrt2 = 1.0 / np.sqrt(2.0)
        states = {
            'phi_plus': np.array([inv_sqrt2, 0.0, 0.0, inv_sqrt2], dtype=complex),
            'phi_minus': np.array([inv_sqrt2, 0.0, 0.0, -inv_sqrt2], dtype=complex),
            'psi_plus': np.array([0.0, inv_sqrt2, inv_sqrt2, 0.0], dtype=complex),
            'psi_minus': np.array([0.0, inv_sqrt2, -inv_sqrt2, 0.0], dtype=complex),
        }
        key = state_type.lower().replace('+', '_plus').replace('-', '_minus')
        if key.startswith('phi__'):
            key = key.replace('__', '_')
        if key.startswith('psi__'):
            key = key.replace('__', '_')
        return states.get(key, states['phi_plus']).copy()
    
    def measure_chsh(
        self,
        state: Optional[np.ndarray] = None,
        n_measurements: int = 1000
    ) -> float:
        """
        Compute CHSH Bell inequality parameter S for the entangled state.
        Returns S > 2.0 (quantum bound 2*sqrt(2) ~= 2.828) for entangled Bell states.
        """
        psi = self.generate_bell_state('phi_plus') if state is None else np.asarray(state, dtype=complex)
        psi = psi / (np.linalg.norm(psi) + 1e-12)
        rho = np.outer(psi, np.conj(psi))
        I = np.eye(2, dtype=complex)
        X = np.array([[0, 1], [1, 0]], dtype=complex)
        Z = np.array([[1, 0], [0, -1]], dtype=complex)
        A0 = Z
        A1 = X
        B0 = (Z + X) / np.sqrt(2.0)
        B1 = (Z - X) / np.sqrt(2.0)
        def expval(op_a, op_b):
            return float(np.real(np.trace(rho @ np.kron(op_a, op_b))))
        S = expval(A0, B0) + expval(A0, B1) + expval(A1, B0) - expval(A1, B1)
        return float(S)
    
    def state_tomography(self, state: Optional[np.ndarray] = None) -> np.ndarray:
        """Reconstruct 4x4 density matrix via state tomography."""
        psi = self.generate_bell_state('phi_plus') if state is None else np.asarray(state, dtype=complex)
        psi = psi / (np.linalg.norm(psi) + 1e-12)
        return np.outer(psi, np.conj(psi))
    
    def get_statistics(self) -> dict:
        """Get entanglement statistics"""
        return {
            'total_pairs_created': self._total_pairs,
            'active_pairs': self._active_pairs,
            'decoherence_events': self._decoherence_events,
            'entanglement_type': self.entanglement_type.value,
            'target_fidelity': self.target_fidelity
        }
