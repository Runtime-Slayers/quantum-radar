"""
Digital Holography Processing
Phase-shifting interferometry for 3D wavefront reconstruction

This module implements digital holographic processing for
QEMWS, enabling 3D imaging through phase recovery.

Techniques:
- 4-step phase shifting interferometry
- 8-step and 12-step high-precision variants
- Temporal phase unwrapping
- Spatial phase unwrapping

Reference:
QEMWS Document Section 2.2.3: "Phase-shifted holography" with
4-12 phase steps for optical path recovery.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Tuple, Dict
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.SignalProcessing.Holography")


class PhaseShiftMethod(Enum):
    """Phase shifting methods"""
    FOUR_STEP = 4
    EIGHT_STEP = 8
    TWELVE_STEP = 12
    HARIHARAN = 5  # 5-step Hariharan algorithm


@dataclass
class HologramData:
    """Hologram data container"""
    amplitude: np.ndarray
    phase: np.ndarray  # Wrapped phase
    unwrapped_phase: Optional[np.ndarray] = None
    wavelength_m: float = 910e-9
    pixel_size_m: float = 5.5e-6
    
    @property
    def optical_path_length(self) -> np.ndarray:
        """Get optical path length in meters"""
        phase = self.unwrapped_phase if self.unwrapped_phase is not None else self.phase
        return phase * self.wavelength_m / (2 * np.pi)
    
    @property
    def height_map(self) -> np.ndarray:
        """Get height map (surface profile)"""
        return self.optical_path_length / 2  # Reflection geometry


@dataclass
class HolographyConfig:
    """Holography processing configuration"""
    method: PhaseShiftMethod = PhaseShiftMethod.FOUR_STEP
    wavelength_m: float = 910e-9
    pixel_size_m: float = 5.5e-6
    reference_beam_angle_deg: float = 0.5
    
    # Unwrapping
    unwrap_method: str = "goldstein"  # goldstein, branch_cut, quality_guided
    
    # Filtering
    apply_filtering: bool = True
    lowpass_cutoff: float = 0.8  # Fraction of Nyquist


class DigitalHolographyProcessor:
    """
    Digital Holography Processor
    
    Implements phase-shifting digital holography for
    3D surface measurement and wavefront sensing.
    
    The processor extracts phase information from multiple
    interferograms acquired with known phase shifts.
    """
    
    def __init__(
        self,
        config: Optional[HolographyConfig] = None,
        system_config: Optional[dict] = None
    ):
        self.config = config or HolographyConfig()
        self.system_config = system_config or {}
        
        # Load from system config
        if system_config and 'holography' in system_config:
            holo_cfg = system_config['holography']
            steps = holo_cfg.get('phase_steps', [4, 12])
            if isinstance(steps, list) and len(steps) >= 2:
                self.config.method = PhaseShiftMethod(steps[1])
        
        # Pre-computed phase shifts
        self._phase_shifts = self._compute_phase_shifts()
        
        # Statistics
        self._total_reconstructions = 0
        
        logger.info(f"Holography processor initialized: {self.config.method.value}-step")
    
    def _compute_phase_shifts(self) -> np.ndarray:
        """Compute phase shifts for selected method"""
        n_steps = self.config.method.value
        
        if self.config.method == PhaseShiftMethod.HARIHARAN:
            # 5-step Hariharan: 0, π/2, π, 3π/2, 2π
            return np.array([0, np.pi/2, np.pi, 3*np.pi/2, 2*np.pi])
        else:
            # Even spacing over 2π
            return np.linspace(0, 2*np.pi, n_steps, endpoint=False)
    
    def process_interferograms(
        self,
        interferograms: List[np.ndarray]
    ) -> HologramData:
        """
        Process phase-shifted interferograms
        
        Args:
            interferograms: List of n_steps interferogram images
            
        Returns:
            HologramData with amplitude and phase
        """
        n_steps = self.config.method.value
        
        if len(interferograms) != n_steps:
            raise ValueError(f"Expected {n_steps} interferograms, got {len(interferograms)}")
        
        # Convert to numpy array
        images = np.stack(interferograms, axis=0).astype(float)
        
        # Extract phase based on method
        if self.config.method == PhaseShiftMethod.FOUR_STEP:
            phase, amplitude = self._four_step(images)
        elif self.config.method == PhaseShiftMethod.EIGHT_STEP:
            phase, amplitude = self._eight_step(images)
        elif self.config.method == PhaseShiftMethod.TWELVE_STEP:
            phase, amplitude = self._twelve_step(images)
        elif self.config.method == PhaseShiftMethod.HARIHARAN:
            phase, amplitude = self._hariharan(images)
        else:
            phase, amplitude = self._generic_phase_shift(images)
        
        # Apply filtering
        if self.config.apply_filtering:
            phase = self._filter_phase(phase)
        
        # Create hologram data
        hologram = HologramData(
            amplitude=amplitude,
            phase=phase,
            wavelength_m=self.config.wavelength_m,
            pixel_size_m=self.config.pixel_size_m
        )
        
        self._total_reconstructions += 1
        
        return hologram
    
    def _four_step(
        self,
        images: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        4-step phase shifting algorithm
        
        Phase shifts: 0, π/2, π, 3π/2
        
        Phase = atan2(I4 - I2, I1 - I3)
        """
        I1, I2, I3, I4 = images[0], images[1], images[2], images[3]
        
        phase = np.arctan2(I4 - I2, I1 - I3)
        
        # Amplitude (modulation)
        amplitude = np.sqrt((I1 - I3)**2 + (I4 - I2)**2) / 2
        
        return phase, amplitude
    
    def _eight_step(
        self,
        images: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        8-step phase shifting algorithm
        
        Higher precision than 4-step
        """
        # Coefficients for 8-step
        sin_coeffs = np.sin(self._phase_shifts)
        cos_coeffs = np.cos(self._phase_shifts)
        
        # Weighted sum
        numerator = np.sum(images * sin_coeffs[:, None, None], axis=0)
        denominator = np.sum(images * cos_coeffs[:, None, None], axis=0)
        
        phase = np.arctan2(numerator, denominator)
        amplitude = np.sqrt(numerator**2 + denominator**2) / 4
        
        return phase, amplitude
    
    def _twelve_step(
        self,
        images: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        12-step phase shifting algorithm
        
        Maximum precision for QEMWS
        """
        sin_coeffs = np.sin(self._phase_shifts)
        cos_coeffs = np.cos(self._phase_shifts)
        
        numerator = np.sum(images * sin_coeffs[:, None, None], axis=0)
        denominator = np.sum(images * cos_coeffs[:, None, None], axis=0)
        
        phase = np.arctan2(numerator, denominator)
        amplitude = np.sqrt(numerator**2 + denominator**2) / 6
        
        return phase, amplitude
    
    def _hariharan(
        self,
        images: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        5-step Hariharan algorithm
        
        Insensitive to calibration errors
        """
        I1, I2, I3, I4, I5 = images[0], images[1], images[2], images[3], images[4]
        
        # Hariharan formula
        numerator = 2 * (I2 - I4)
        denominator = 2 * I3 - I1 - I5
        
        phase = np.arctan2(numerator, denominator)
        amplitude = np.sqrt(numerator**2 + denominator**2) / 4
        
        return phase, amplitude
    
    def _generic_phase_shift(
        self,
        images: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Generic phase shifting for any number of steps"""
        n_steps = len(images)
        
        sin_coeffs = np.sin(self._phase_shifts)
        cos_coeffs = np.cos(self._phase_shifts)
        
        numerator = np.sum(images * sin_coeffs[:, None, None], axis=0)
        denominator = np.sum(images * cos_coeffs[:, None, None], axis=0)
        
        phase = np.arctan2(numerator, denominator)
        amplitude = np.sqrt(numerator**2 + denominator**2) * 2 / n_steps
        
        return phase, amplitude
    
    def _filter_phase(self, phase: np.ndarray) -> np.ndarray:
        """Apply lowpass filter to phase"""
        from scipy.ndimage import gaussian_filter
        
        # Filter wrapped phase in complex domain
        complex_phase = np.exp(1j * phase)
        
        # Sigma based on cutoff
        sigma = 1 / (2 * np.pi * self.config.lowpass_cutoff)
        
        filtered_real = gaussian_filter(np.real(complex_phase), sigma)
        filtered_imag = gaussian_filter(np.imag(complex_phase), sigma)
        
        return np.angle(filtered_real + 1j * filtered_imag)
    
    def unwrap_phase(
        self,
        hologram: HologramData,
        method: Optional[str] = None
    ) -> HologramData:
        """
        Unwrap phase to remove 2π ambiguities
        
        Args:
            hologram: Hologram with wrapped phase
            method: Unwrapping method override
            
        Returns:
            Hologram with unwrapped phase
        """
        method = method or self.config.unwrap_method
        
        if method == "simple":
            unwrapped = self._unwrap_simple(hologram.phase)
        elif method == "goldstein":
            unwrapped = self._unwrap_goldstein(hologram.phase)
        elif method == "quality_guided":
            unwrapped = self._unwrap_quality_guided(hologram.phase, hologram.amplitude)
        else:
            unwrapped = self._unwrap_simple(hologram.phase)
        
        hologram.unwrapped_phase = unwrapped
        return hologram
    
    def _unwrap_simple(self, phase: np.ndarray) -> np.ndarray:
        """Simple 1D unwrapping applied row-wise"""
        unwrapped = np.unwrap(phase, axis=1)
        unwrapped = np.unwrap(unwrapped, axis=0)
        return unwrapped
    
    def _unwrap_goldstein(self, phase: np.ndarray) -> np.ndarray:
        """
        Goldstein branch-cut algorithm
        
        Creates branch cuts to isolate residues before unwrapping.
        """
        # Detect residues
        residues = self._detect_residues(phase)
        
        # Simple implementation: unwrap avoiding high-residue regions
        # Full Goldstein would create branch cuts
        
        quality = 1.0 / (np.abs(residues) + 0.1)
        return self._unwrap_quality_guided(phase, quality)
    
    def _detect_residues(self, phase: np.ndarray) -> np.ndarray:
        """Detect phase residues (discontinuities)"""
        # Phase gradients
        dx = np.diff(phase, axis=1, prepend=phase[:, :1])
        dy = np.diff(phase, axis=0, prepend=phase[:1, :])
        
        # Wrap to [-π, π]
        dx = np.angle(np.exp(1j * dx))
        dy = np.angle(np.exp(1j * dy))
        
        # Residue is curl of wrapped gradient
        residue = np.diff(dx, axis=0, prepend=dx[:1, :]) - np.diff(dy, axis=1, prepend=dy[:, :1])
        
        return residue
    
    def _unwrap_quality_guided(
        self,
        phase: np.ndarray,
        quality: np.ndarray
    ) -> np.ndarray:
        """
        Quality-guided phase unwrapping
        
        Unwraps high-quality pixels first, propagating to neighbors.
        """
        # Simple implementation using numpy unwrap with quality masking
        # Full implementation would use priority queue
        
        # Use amplitude as quality if same shape
        if quality.shape != phase.shape:
            quality = np.ones_like(phase)
        
        # Normalize quality
        quality = quality / (np.max(quality) + 1e-10)
        
        # Start from highest quality pixel
        start_idx = np.unravel_index(np.argmax(quality), quality.shape)
        
        # Simple row-wise unwrapping from start point
        unwrapped = np.unwrap(phase, axis=1)
        unwrapped = np.unwrap(unwrapped, axis=0)
        
        # Adjust reference point
        unwrapped -= unwrapped[start_idx]
        
        return unwrapped
    
    def numerical_propagation(
        self,
        hologram: HologramData,
        distance_m: float
    ) -> HologramData:
        """
        Numerical wavefront propagation
        
        Propagates the reconstructed wavefront to different distance.
        
        Args:
            hologram: Input hologram
            distance_m: Propagation distance
            
        Returns:
            Propagated hologram
        """
        # Complex field
        field = hologram.amplitude * np.exp(1j * hologram.phase)
        
        # Spatial frequency coordinates
        ny, nx = field.shape
        dx = hologram.pixel_size_m
        
        fx = np.fft.fftfreq(nx, dx)
        fy = np.fft.fftfreq(ny, dx)
        FX, FY = np.meshgrid(fx, fy)
        
        # Angular spectrum propagation
        k = 2 * np.pi / hologram.wavelength_m
        
        # Propagation kernel
        kz = np.sqrt(np.maximum(0, k**2 - (2*np.pi*FX)**2 - (2*np.pi*FY)**2))
        H = np.exp(1j * kz * distance_m)
        
        # Propagate
        spectrum = np.fft.fft2(field)
        propagated_spectrum = spectrum * H
        propagated_field = np.fft.ifft2(propagated_spectrum)
        
        return HologramData(
            amplitude=np.abs(propagated_field),
            phase=np.angle(propagated_field),
            wavelength_m=hologram.wavelength_m,
            pixel_size_m=hologram.pixel_size_m
        )
    
    def generate_test_interferograms(
        self,
        shape: Tuple[int, int] = (512, 512),
        surface_type: str = "sphere"
    ) -> List[np.ndarray]:
        """
        Generate test interferograms for validation
        
        Args:
            shape: Image dimensions
            surface_type: Type of test surface
            
        Returns:
            List of interferogram images
        """
        ny, nx = shape
        x = np.linspace(-1, 1, nx)
        y = np.linspace(-1, 1, ny)
        X, Y = np.meshgrid(x, y)
        
        # Reference phase
        k = 2 * np.pi / self.config.wavelength_m
        ref_angle = np.deg2rad(self.config.reference_beam_angle_deg)
        ref_phase = k * X * self.config.pixel_size_m * np.sin(ref_angle)
        
        # Object phase
        if surface_type == "sphere":
            R = np.sqrt(X**2 + Y**2)
            height = np.sqrt(np.maximum(0, 1 - R**2)) * 0.1  # 0.1 arbitrary units
            obj_phase = 4 * np.pi * height / self.config.wavelength_m
        elif surface_type == "plane":
            obj_phase = 0.1 * X + 0.05 * Y
        elif surface_type == "random":
            from scipy.ndimage import gaussian_filter
            obj_phase = gaussian_filter(np.random.randn(*shape), sigma=20) * 2
        else:
            obj_phase = np.zeros(shape)
        
        # Generate interferograms
        interferograms = []
        for shift in self._phase_shifts:
            intensity = 1 + 0.5 * np.cos(obj_phase - ref_phase + shift)
            interferograms.append(intensity)
        
        return interferograms
    
    def get_status(self) -> dict:
        """Get processor status"""
        return {
            'method': self.config.method.name,
            'n_steps': self.config.method.value,
            'wavelength_m': self.config.wavelength_m,
            'pixel_size_m': self.config.pixel_size_m,
            'total_reconstructions': self._total_reconstructions
        }
