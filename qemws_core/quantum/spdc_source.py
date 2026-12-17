"""
SPDC (Spontaneous Parametric Down-Conversion) Quantum Light Source

Generates entangled photon pairs for quantum imaging:
- Pump laser (532nm) → BBO Crystal → Signal (910nm) + Idler (1550nm)
- Signal photons detected locally for correlation
- Idler photons illuminate target without being detected

Reference:
Lemos, G. B., et al. (2014). "Quantum imaging with undetected photons."
Nature, 512(7515), 409-412.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Tuple, Optional, Generator, List, Union
from enum import Enum
import logging
from datetime import datetime

logger = logging.getLogger("QEMWS.SPDC")


class CrystalType(Enum):
    """Nonlinear crystal types for SPDC"""
    BBO = "beta_barium_borate"  # β-BaB2O4
    KTP = "potassium_titanyl_phosphate"  # KTiOPO4
    PPLN = "periodically_poled_lithium_niobate"
    LBO = "lithium_triborate"


class SPDCType(Enum):
    """SPDC phase matching type"""
    TYPE_0 = "type_0"  # Both photons same polarization
    TYPE_I = "type_i"  # Both photons orthogonal to pump
    TYPE_II = "type_ii"  # Photons orthogonally polarized to each other


@dataclass
class PhotonPair:
    """
    Entangled photon pair from SPDC process
    
    Signal photon: Detected locally (910nm)
    Idler photon: Sent to target, undetected (1550nm)
    """
    pair_id: int
    signal_wavelength_nm: float
    idler_wavelength_nm: float
    signal_energy_ev: float
    idler_energy_ev: float
    creation_time: datetime
    
    # Quantum state properties
    entanglement_fidelity: float = 0.98
    coherence_time_ns: float = 100.0
    
    # Phase information
    signal_phase: float = 0.0
    idler_phase: float = 0.0
    relative_phase: float = 0.0
    
    # Spatial properties
    signal_momentum: Optional[np.ndarray] = None
    idler_momentum: Optional[np.ndarray] = None
    
    # Detection states
    signal_detected: bool = False
    idler_returned: bool = False
    
    @property
    def is_correlated(self) -> bool:
        """Check if pair maintains quantum correlation"""
        return self.signal_detected and self.entanglement_fidelity > 0.5
    
    @property
    def total_energy_ev(self) -> float:
        """Total energy must equal pump photon energy (energy conservation)"""
        return self.signal_energy_ev + self.idler_energy_ev


@dataclass
class SPDCParameters:
    """SPDC source configuration parameters"""
    crystal_type: CrystalType = CrystalType.BBO
    spdc_type: SPDCType = SPDCType.TYPE_II
    
    # Pump laser
    pump_wavelength_nm: float = 532.0
    pump_power_mw: float = 500.0
    pump_beam_waist_um: float = 100.0
    
    # Generated photons
    signal_wavelength_nm: float = 910.0
    idler_wavelength_nm: float = 1550.0
    
    # Performance
    pair_rate_per_sec: float = 1e11
    heralding_efficiency: float = 0.85
    spectral_brightness: float = 1e6  # pairs/s/mW/nm
    
    # Crystal parameters
    crystal_length_mm: float = 10.0
    crystal_temperature_c: float = 25.0
    phase_matching_angle_deg: float = 29.2


class SPDCSource:
    """
    Spontaneous Parametric Down-Conversion Source
    
    Generates time-correlated, energy-entangled photon pairs for
    quantum imaging with undetected photons.
    
    Physics:
    - Pump photon (ωp) → Signal (ωs) + Idler (ωi)
    - Energy conservation: ωp = ωs + ωi
    - Momentum conservation: kp = ks + ki
    - Entanglement: |ψ⟩ = |1⟩s|1⟩i
    
    For QEMWS:
    - Idler photons illuminate target (never detected by adversary)
    - Signal photons measured locally
    - Correlation reveals target information without detecting idler
    """
    
    def __init__(
        self,
        params: Optional[SPDCParameters] = None,
        config: Optional[dict] = None,
        pump_wavelength: Optional[float] = None,
        signal_wavelength: Optional[float] = None,
        idler_wavelength: Optional[float] = None,
        pump_power: Optional[float] = None,
        crystal_type: Optional[Union[CrystalType, str]] = None,
    ):
        """
        Initialize SPDC source
        
        Args:
            params: SPDC configuration parameters
            config: System configuration dictionary
            pump_wavelength: Pump wavelength in meters (or nm if > 1e-3)
            signal_wavelength: Signal wavelength in meters (or nm if > 1e-3)
            idler_wavelength: Idler wavelength in meters (or nm if > 1e-3)
            pump_power: Pump power in Watts (or mW if > 10)
            crystal_type: Nonlinear crystal type
        """
        self.params = params or SPDCParameters()
        self.config = config or {}
        
        # Load config overrides
        if config and 'transmitter' in config:
            qs = config['transmitter'].get('quantum_source', {})
            self.params.signal_wavelength_nm = qs.get('signal_wavelength_nm', 910)
            self.params.idler_wavelength_nm = qs.get('idler_wavelength_nm', 1550)
            self.params.pump_power_mw = qs.get('pump_power_mw', [100, 500])[1]
            self.params.pair_rate_per_sec = qs.get('pair_rate_per_sec', 1e11)
        
        # Apply explicit keyword overrides
        if pump_wavelength is not None:
            if pump_wavelength < 1e-3:
                self._pump_wavelength_m = float(pump_wavelength)
                self.params.pump_wavelength_nm = float(pump_wavelength) * 1e9
            else:
                self.params.pump_wavelength_nm = float(pump_wavelength)
                self._pump_wavelength_m = float(pump_wavelength) / 1e9
        else:
            self._pump_wavelength_m = self.params.pump_wavelength_nm / 1e9
        if signal_wavelength is not None:
            if signal_wavelength < 1e-3:
                self._signal_wavelength_m = float(signal_wavelength)
                self.params.signal_wavelength_nm = float(signal_wavelength) * 1e9
            else:
                self.params.signal_wavelength_nm = float(signal_wavelength)
                self._signal_wavelength_m = float(signal_wavelength) / 1e9
        else:
            self._signal_wavelength_m = self.params.signal_wavelength_nm / 1e9
        if idler_wavelength is not None:
            if idler_wavelength < 1e-3:
                self._idler_wavelength_m = float(idler_wavelength)
                self.params.idler_wavelength_nm = float(idler_wavelength) * 1e9
            else:
                self.params.idler_wavelength_nm = float(idler_wavelength)
                self._idler_wavelength_m = float(idler_wavelength) / 1e9
        else:
            self._idler_wavelength_m = self.params.idler_wavelength_nm / 1e9
        if crystal_type is not None:
            if isinstance(crystal_type, CrystalType):
                self.params.crystal_type = crystal_type
            else:
                try:
                    self.params.crystal_type = CrystalType[str(crystal_type).upper()]
                except KeyError:
                    self.params.crystal_type = CrystalType.BBO
        if pump_power is not None:
            if pump_power <= 10.0:
                self.params.pump_power_mw = float(np.clip(pump_power * 1000.0, 10.0, 2000.0))
                self._pump_power_w = float(pump_power)
            else:
                self.params.pump_power_mw = float(np.clip(pump_power, 10.0, 2000.0))
                self._pump_power_w = self.params.pump_power_mw / 1000.0
        else:
            self._pump_power_w = self.params.pump_power_mw / 1000.0
        
        # State
        self._pair_counter = 0
        self._active = False
        self._pump_enabled = False
        
        # Calculate derived parameters
        self._calculate_phase_matching()
        
        logger.info(f"SPDC source initialized: {self.params.crystal_type.value}")
    
    @property
    def pump_wavelength(self) -> float:
        return self._pump_wavelength_m
    
    @property
    def signal_wavelength(self) -> float:
        return self._signal_wavelength_m
    
    @property
    def idler_wavelength(self) -> float:
        return self._idler_wavelength_m
    
    @property
    def pump_power(self) -> float:
        return self._pump_power_w
    
    def _calculate_phase_matching(self):
        """Calculate phase matching conditions"""
        # Energy conservation
        h = 4.135667696e-15  # Planck constant in eV·s
        c = 299792458  # Speed of light in m/s
        
        # Photon energies
        self.pump_energy_ev = h * c / (self.params.pump_wavelength_nm * 1e-9)
        self.signal_energy_ev = h * c / (self.params.signal_wavelength_nm * 1e-9)
        self.idler_energy_ev = h * c / (self.params.idler_wavelength_nm * 1e-9)
        
        # Verify energy conservation (within tolerance)
        energy_sum = self.signal_energy_ev + self.idler_energy_ev
        energy_diff = abs(self.pump_energy_ev - energy_sum)
        
        if energy_diff / self.pump_energy_ev > 0.01:
            logger.warning(f"Energy mismatch: pump={self.pump_energy_ev:.4f}eV, "
                         f"signal+idler={energy_sum:.4f}eV")
        
        # Calculate pair generation rate based on pump power
        # Rate ∝ P × L² × χ²
        self._actual_pair_rate = (
            self.params.pair_rate_per_sec * 
            (self.params.pump_power_mw / 500) *
            (self.params.crystal_length_mm / 10) ** 2
        )
        
        logger.info(f"Phase matching calculated: {self._actual_pair_rate:.2e} pairs/s")
    
    def start(self) -> bool:
        """Start SPDC source (enable pump laser)"""
        logger.info("Starting SPDC source...")
        
        # Simulate pump laser warm-up
        self._pump_enabled = True
        self._active = True
        
        logger.info(f"SPDC active: {self._actual_pair_rate:.2e} pairs/sec")
        return True
    
    def stop(self):
        """Stop SPDC source"""
        self._active = False
        self._pump_enabled = False
        logger.info("SPDC source stopped")
    
    def generate_pairs(self, duration_sec: float = 0.01) -> Generator[PhotonPair, None, None]:
        """
        Generate entangled photon pairs
        
        Args:
            duration_sec: Generation duration in seconds
            
        Yields:
            PhotonPair: Entangled signal-idler photon pair
        """
        if not self._active:
            raise RuntimeError("SPDC source not active")
        
        # Number of pairs to generate
        n_pairs = int(self._actual_pair_rate * duration_sec)
        
        # Generate pairs with Poissonian statistics
        actual_pairs = np.random.poisson(n_pairs)
        
        for _ in range(actual_pairs):
            self._pair_counter += 1
            
            # Random phases (quantum)
            signal_phase = np.random.uniform(0, 2 * np.pi)
            idler_phase = np.random.uniform(0, 2 * np.pi)
            
            # Momentum vectors (simplified - would use full phase matching)
            signal_momentum = self._generate_momentum(self.params.signal_wavelength_nm)
            idler_momentum = self._generate_momentum(self.params.idler_wavelength_nm)
            
            # Entanglement fidelity (decreases with crystal imperfections)
            fidelity = np.clip(
                self.params.heralding_efficiency * np.random.normal(1.0, 0.02),
                0.8, 1.0
            )
            
            pair = PhotonPair(
                pair_id=self._pair_counter,
                signal_wavelength_nm=self.params.signal_wavelength_nm,
                idler_wavelength_nm=self.params.idler_wavelength_nm,
                signal_energy_ev=self.signal_energy_ev,
                idler_energy_ev=self.idler_energy_ev,
                creation_time=datetime.now(),
                entanglement_fidelity=fidelity,
                coherence_time_ns=self._calculate_coherence_time(),
                signal_phase=signal_phase,
                idler_phase=idler_phase,
                relative_phase=signal_phase - idler_phase,
                signal_momentum=signal_momentum,
                idler_momentum=idler_momentum
            )
            
            yield pair
    
    def _generate_momentum(self, wavelength_nm: float) -> np.ndarray:
        """Generate photon momentum vector"""
        k = 2 * np.pi / (wavelength_nm * 1e-9)  # Wave number
        
        # Emission angle spread (based on phase matching)
        theta = np.random.normal(0, 0.01)  # rad, small divergence
        phi = np.random.uniform(0, 2 * np.pi)
        
        return k * np.array([
            np.sin(theta) * np.cos(phi),
            np.sin(theta) * np.sin(phi),
            np.cos(theta)
        ])
    
    def _calculate_coherence_time(self) -> float:
        """Calculate photon coherence time based on spectral bandwidth"""
        # Coherence time ≈ 1 / Δf
        # For SPDC, bandwidth typically 1-10 nm
        bandwidth_nm = 5.0  # Typical SPDC bandwidth
        bandwidth_hz = (3e8 / self.params.signal_wavelength_nm**2) * bandwidth_nm * 1e9
        coherence_time_s = 1 / bandwidth_hz
        return coherence_time_s * 1e9  # Convert to ns
    
    def get_batch(self, n_pairs: int) -> List[PhotonPair]:
        """
        Get a batch of photon pairs
        
        Args:
            n_pairs: Number of pairs to generate
            
        Returns:
            List of PhotonPair objects
        """
        duration = n_pairs / self._actual_pair_rate
        return list(self.generate_pairs(duration))[:n_pairs]
    
    def set_pump_power(self, power_mw: float):
        """Adjust pump laser power (accepts Watts if <=10 or mW if >10)."""
        if power_mw <= 10.0:
            self._pump_power_w = float(max(0.01, power_mw))
            self.params.pump_power_mw = float(np.clip(power_mw * 1000.0, 10, 2000))
        else:
            self.params.pump_power_mw = float(np.clip(power_mw, 10, 2000))
            self._pump_power_w = self.params.pump_power_mw / 1000.0
        self._calculate_phase_matching()
        logger.info(f"Pump power set to {self.params.pump_power_mw} mW")
    
    def get_pair_rate(self) -> float:
        """Get current photon pair generation rate (pairs/sec)."""
        return float(self._actual_pair_rate)
    
    def enable(self) -> bool:
        """Enable SPDC source."""
        return self.start()
    
    def disable(self):
        """Disable SPDC source."""
        self.stop()
    
    def is_enabled(self) -> bool:
        """Check if SPDC source is enabled."""
        return self._active
    
    def get_statistics(self) -> dict:
        """Get source performance statistics"""
        return {
            'total_pairs_generated': self._pair_counter,
            'pair_rate_per_sec': self._actual_pair_rate,
            'pump_power_mw': self.params.pump_power_mw,
            'heralding_efficiency': self.params.heralding_efficiency,
            'signal_wavelength_nm': self.params.signal_wavelength_nm,
            'idler_wavelength_nm': self.params.idler_wavelength_nm,
            'active': self._active
        }
    
    @property
    def is_active(self) -> bool:
        return self._active


class QuantumStatePreparation:
    """
    Prepare quantum states for imaging
    
    Creates specific quantum states for different imaging modes:
    - Phase-sensitive imaging
    - Amplitude imaging  
    - Holographic reconstruction
    """
    
    def __init__(self, source: SPDCSource):
        self.source = source
    
    def prepare_holographic_state(self, n_photons: int) -> np.ndarray:
        """
        Prepare quantum state for holographic imaging
        
        Returns superposition state for phase-shifting holography
        """
        pairs = self.source.get_batch(n_photons)
        
        # Build quantum state vector
        # |ψ⟩ = Σ αₙ|n⟩s|n⟩i with phase information
        state = np.zeros((n_photons, 4), dtype=complex)
        
        for i, pair in enumerate(pairs):
            # Signal amplitude and phase
            state[i, 0] = np.exp(1j * pair.signal_phase) * pair.entanglement_fidelity
            state[i, 1] = pair.signal_phase
            
            # Idler amplitude and phase
            state[i, 2] = np.exp(1j * pair.idler_phase) * pair.entanglement_fidelity
            state[i, 3] = pair.idler_phase
        
        return state
    
    def prepare_imaging_state(
        self, 
        n_photons: int,
        reference_phase: float = 0.0
    ) -> np.ndarray:
        """
        Prepare quantum state for imaging
        
        Uses reference phase for interference-based imaging
        """
        pairs = self.source.get_batch(n_photons)
        
        # State with reference phase
        state = np.zeros(n_photons, dtype=complex)
        
        for i, pair in enumerate(pairs):
            # Interference between signal and reference
            phase_diff = pair.signal_phase - reference_phase
            state[i] = pair.entanglement_fidelity * np.exp(1j * phase_diff)
        
        return state
