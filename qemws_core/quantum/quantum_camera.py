"""
Quantum Camera for QEMWS
High-sensitivity detector for signal photons from SPDC source

Detects correlated signal photons while idler photons illuminate target.
This enables "imaging with undetected photons" - the target never measures
the photons that reveal its information.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, Tuple, List
from enum import Enum
import logging
from datetime import datetime

logger = logging.getLogger("QEMWS.QuantumCamera")


class CameraState(Enum):
    """Camera operational state"""
    OFF = "off"
    STANDBY = "standby"
    COOLING = "cooling"
    READY = "ready"
    ACQUIRING = "acquiring"
    PROCESSING = "processing"
    FAULT = "fault"


@dataclass
class CameraFrame:
    """Single camera frame with quantum data"""
    frame_id: int
    timestamp: datetime
    exposure_time_ms: float
    
    # Image data
    raw_counts: np.ndarray  # Photon counts per pixel
    processed_image: Optional[np.ndarray] = None
    
    # Quantum correlation data
    coincidence_counts: Optional[np.ndarray] = None
    correlation_map: Optional[np.ndarray] = None
    
    # Phase information (for holography)
    phase_map: Optional[np.ndarray] = None
    
    # Quality metrics
    snr: float = 0.0
    dark_count_rate: float = 0.0
    
    @property
    def shape(self) -> Tuple[int, int]:
        return self.raw_counts.shape


@dataclass
class CameraParameters:
    """Quantum camera configuration"""
    # Sensor
    pixels: Tuple[int, int] = (2048, 2048)
    pixel_pitch_um: float = 6.5
    sensor_type: str = "cooled_cmos"
    
    # Filter
    filter_wavelength_nm: float = 910.0
    filter_bandwidth_nm: float = 10.0
    
    # Performance
    quantum_efficiency: float = 0.70
    dark_count_per_pixel_sec: int = 1000
    read_noise_electrons: float = 2.0
    
    # Operating conditions
    operating_temp_c: float = -20.0
    cooling_power_watts: float = 50.0
    
    # Acquisition
    frame_rate_hz: float = 100.0
    exposure_time_ms: float = 10.0
    dynamic_range_bits: int = 16
    
    # Optics
    fov_deg: Tuple[float, float] = (10.0, 10.0)
    f_number: float = 2.8
    focal_length_mm: float = 100.0


class QuantumCamera:
    """
    High-sensitivity quantum camera for QEMWS
    
    Detects signal photons correlated with idler photons
    that illuminate the target. Enables quantum imaging
    where the detected photons never interact with the target.
    
    Key features:
    - Cooled CMOS for low dark counts
    - 910nm bandpass filter for signal photons
    - Phase-sensitive detection for holography
    - Real-time coincidence counting
    
    Reference:
    Töpfer, S., et al. (2022). "Quantum holography with undetected light."
    Science Advances, 8(2), eabl4301.
    """
    
    def __init__(
        self, 
        params: Optional[CameraParameters] = None,
        config: Optional[dict] = None
    ):
        """
        Initialize quantum camera
        
        Args:
            params: Camera parameters
            config: System configuration
        """
        self.params = params or CameraParameters()
        self.config = config or {}
        
        # Load from config
        if config and 'receiver' in config:
            qc = config['receiver'].get('quantum_camera', {})
            if qc:
                self.params.pixels = tuple(qc.get('pixels', [2048, 2048]))
                self.params.quantum_efficiency = qc.get('quantum_efficiency', 0.70)
                self.params.frame_rate_hz = qc.get('frame_rate_hz', [4, 100])[1]
                self.params.operating_temp_c = qc.get('operating_temp_c', -20)
        
        # State
        self.state = CameraState.OFF
        self._frame_counter = 0
        self._current_temp_c = 25.0  # Room temp initially
        
        # Buffers
        self._dark_frame: Optional[np.ndarray] = None
        self._flat_field: Optional[np.ndarray] = None
        self._frame_buffer: List[CameraFrame] = []
        
        # Performance tracking
        self._total_photons = 0
        self._total_dark_counts = 0
        
        logger.info(f"Quantum camera initialized: {self.params.pixels[0]}x{self.params.pixels[1]}")
    
    def initialize(self) -> bool:
        """Initialize camera hardware"""
        logger.info("Initializing quantum camera...")
        self.state = CameraState.STANDBY
        
        # Start cooling
        self._start_cooling()
        
        return True
    
    def _start_cooling(self):
        """Start camera cooling to operating temperature"""
        self.state = CameraState.COOLING
        logger.info(f"Cooling to {self.params.operating_temp_c}°C...")
        
        # Simulate cooling (instant for now)
        self._current_temp_c = self.params.operating_temp_c
        
        self.state = CameraState.READY
        logger.info("Camera cooled and ready")
    
    def calibrate(self) -> bool:
        """
        Perform camera calibration
        
        Takes dark frames and flat field for correction
        """
        logger.info("Calibrating quantum camera...")
        
        # Take dark frames (no light)
        self._dark_frame = self._acquire_dark_frame()
        
        # Take flat field (uniform illumination)
        self._flat_field = self._acquire_flat_field()
        
        logger.info("Calibration complete")
        return True
    
    def _acquire_dark_frame(self) -> np.ndarray:
        """Acquire dark frame for noise subtraction"""
        # Simulate dark counts based on temperature
        dark_rate = self.params.dark_count_per_pixel_sec
        
        # Dark counts follow Poisson distribution
        exposure_sec = self.params.exposure_time_ms / 1000
        expected_counts = dark_rate * exposure_sec
        
        dark_frame = np.random.poisson(
            expected_counts, 
            self.params.pixels
        ).astype(np.float32)
        
        return dark_frame
    
    def _acquire_flat_field(self) -> np.ndarray:
        """Acquire flat field for uniformity correction"""
        # Simulate pixel-to-pixel variation
        flat = np.ones(self.params.pixels, dtype=np.float32)
        
        # Add slight non-uniformity
        flat *= np.random.normal(1.0, 0.02, self.params.pixels)
        
        # Vignetting at edges
        y, x = np.ogrid[:self.params.pixels[0], :self.params.pixels[1]]
        center_y, center_x = self.params.pixels[0] // 2, self.params.pixels[1] // 2
        r = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        max_r = np.sqrt(center_x**2 + center_y**2)
        vignette = 1 - 0.1 * (r / max_r)**2
        flat *= vignette
        
        return flat
    
    def acquire_frame(
        self, 
        photon_stream: Optional[np.ndarray] = None,
        phase_reference: Optional[float] = None
    ) -> CameraFrame:
        """
        Acquire single frame
        
        Args:
            photon_stream: Incoming photon positions/phases from SPDC
            phase_reference: Reference phase for interference
            
        Returns:
            CameraFrame with raw and processed data
        """
        if self.state not in [CameraState.READY, CameraState.ACQUIRING]:
            raise RuntimeError(f"Camera not ready: {self.state}")
        
        self.state = CameraState.ACQUIRING
        self._frame_counter += 1
        
        # Generate raw photon counts
        raw_counts = self._simulate_photon_detection(photon_stream)
        
        # Apply dark subtraction
        if self._dark_frame is not None:
            corrected = raw_counts - self._dark_frame
            corrected = np.clip(corrected, 0, None)
        else:
            corrected = raw_counts
        
        # Apply flat field correction
        if self._flat_field is not None:
            corrected = corrected / (self._flat_field + 1e-10)
        
        # Calculate phase map if reference provided
        phase_map = None
        if phase_reference is not None:
            phase_map = self._calculate_phase_map(corrected, phase_reference)
        
        # Calculate SNR
        signal = np.mean(corrected[corrected > 0]) if np.any(corrected > 0) else 0
        noise = np.std(corrected) + 1e-10
        snr = signal / noise
        
        frame = CameraFrame(
            frame_id=self._frame_counter,
            timestamp=datetime.now(),
            exposure_time_ms=self.params.exposure_time_ms,
            raw_counts=raw_counts,
            processed_image=corrected,
            phase_map=phase_map,
            snr=snr,
            dark_count_rate=np.mean(self._dark_frame) if self._dark_frame is not None else 0
        )
        
        self._frame_buffer.append(frame)
        if len(self._frame_buffer) > 100:
            self._frame_buffer.pop(0)
        
        self.state = CameraState.READY
        
        return frame
    
    def _simulate_photon_detection(
        self, 
        photon_stream: Optional[np.ndarray] = None
    ) -> np.ndarray:
        """
        Simulate photon detection on camera
        
        Models:
        - Quantum efficiency
        - Shot noise (Poisson)
        - Dark counts
        - Read noise
        """
        # Base photon counts
        if photon_stream is not None:
            # Use provided photon positions
            base_counts = photon_stream
        else:
            # Simulate incoming signal
            exposure_sec = self.params.exposure_time_ms / 1000
            signal_rate = 1e6  # photons/sec (simulated)
            expected = signal_rate * exposure_sec * self.params.quantum_efficiency
            
            # Create spatial distribution (target-dependent)
            base_counts = np.random.poisson(expected / np.prod(self.params.pixels), 
                                           self.params.pixels)
        
        # Apply quantum efficiency
        detected = np.random.binomial(
            base_counts.astype(int), 
            self.params.quantum_efficiency
        )
        
        # Add dark counts
        dark_rate = self.params.dark_count_per_pixel_sec
        exposure_sec = self.params.exposure_time_ms / 1000
        dark_counts = np.random.poisson(dark_rate * exposure_sec, self.params.pixels)
        
        # Total counts
        total = detected + dark_counts
        
        # Add read noise (Gaussian)
        read_noise = np.random.normal(0, self.params.read_noise_electrons, self.params.pixels)
        total = total + read_noise
        
        # Digitize to bit depth
        max_count = 2 ** self.params.dynamic_range_bits - 1
        total = np.clip(total, 0, max_count).astype(np.uint16)
        
        return total
    
    def _calculate_phase_map(
        self, 
        image: np.ndarray, 
        reference_phase: float
    ) -> np.ndarray:
        """Calculate phase map from interference pattern"""
        # Use Fourier analysis for phase extraction
        fft = np.fft.fft2(image)
        fft_shifted = np.fft.fftshift(fft)
        
        # Extract phase
        phase = np.angle(fft_shifted)
        
        # Apply reference correction
        phase = phase - reference_phase
        phase = np.mod(phase + np.pi, 2 * np.pi) - np.pi
        
        return phase
    
    def acquire_sequence(
        self, 
        n_frames: int,
        phase_steps: Optional[List[float]] = None
    ) -> List[CameraFrame]:
        """
        Acquire sequence of frames
        
        For phase-shifting holography, use multiple phase steps
        
        Args:
            n_frames: Number of frames
            phase_steps: Phase reference for each frame (for holography)
            
        Returns:
            List of CameraFrames
        """
        frames = []
        
        if phase_steps is None:
            phase_steps = [None] * n_frames
        
        for i, phase in enumerate(phase_steps):
            frame = self.acquire_frame(phase_reference=phase)
            frames.append(frame)
        
        return frames
    
    def acquire_holographic_set(self, n_steps: int = 4) -> List[CameraFrame]:
        """
        Acquire phase-shifting holographic data set
        
        Standard 4-step phase shifting:
        - 0°, 90°, 180°, 270°
        
        Args:
            n_steps: Number of phase steps (default 4)
            
        Returns:
            List of frames at different reference phases
        """
        phase_steps = [2 * np.pi * i / n_steps for i in range(n_steps)]
        return self.acquire_sequence(n_steps, phase_steps)
    
    def get_coincidence_counts(
        self, 
        signal_times: np.ndarray,
        idler_times: np.ndarray,
        window_ns: float = 10.0
    ) -> np.ndarray:
        """
        Calculate coincidence counts between signal and idler detections
        
        True quantum correlation appears as coincidence peak.
        
        Args:
            signal_times: Signal photon detection times
            idler_times: Idler photon detection times (from target return)
            window_ns: Coincidence window in nanoseconds
            
        Returns:
            Coincidence counts histogram
        """
        # Time differences
        max_delay = 100  # ns
        bins = np.arange(-max_delay, max_delay + window_ns, window_ns)
        
        coincidences = np.zeros(len(bins) - 1)
        
        for s_time in signal_times:
            delays = idler_times - s_time
            valid = np.abs(delays) < max_delay
            hist, _ = np.histogram(delays[valid], bins=bins)
            coincidences += hist
        
        return coincidences
    
    def is_ready(self) -> bool:
        """Check if camera is ready for acquisition"""
        return self.state in [CameraState.READY, CameraState.ACQUIRING]
    
    def get_statistics(self) -> dict:
        """Get camera statistics"""
        return {
            'state': self.state.value,
            'frames_acquired': self._frame_counter,
            'current_temp_c': self._current_temp_c,
            'target_temp_c': self.params.operating_temp_c,
            'quantum_efficiency': self.params.quantum_efficiency,
            'buffer_size': len(self._frame_buffer)
        }
    
    def shutdown(self):
        """Shutdown camera"""
        logger.info("Shutting down quantum camera...")
        self.state = CameraState.OFF
        self._frame_buffer.clear()
