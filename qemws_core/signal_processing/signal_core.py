"""
Signal Processing Core
Main controller for QEMWS signal processing subsystem

Integrates:
- Digital holography
- GPU acceleration
- FPGA interface
- Matched filtering

Reference:
QEMWS Document: Signal processing for 10^10 photon-pairs/sec
with real-time correlation and 3D reconstruction.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
import logging

from .holography import DigitalHolographyProcessor, HologramData, HolographyConfig
from .gpu_processing import GPUProcessor, GPUConfig
from .fpga_interface import FPGAInterface, FPGAConfig
from .matched_filter import MatchedFilterProcessor, PulseCompressor, FilterConfig

logger = logging.getLogger("QEMWS.SignalProcessing")


@dataclass
class SignalProcessingConfig:
    """Signal processing configuration"""
    # Processing mode
    use_gpu: bool = True
    use_fpga: bool = True
    
    # Holography
    holography_steps: int = 12
    
    # Matched filter
    time_bandwidth_product: int = 10000
    
    # FPGA
    fpga_simulation: bool = True
    
    # Sample rate
    sample_rate_hz: float = 1e9


class SignalProcessingCore:
    """
    Signal Processing Core
    
    Main controller for all QEMWS signal processing operations.
    Coordinates GPU, FPGA, and CPU processing resources.
    
    Capabilities:
    1. Digital holography for 3D imaging
    2. Matched filtering for pulse compression
    3. Coincidence detection for quantum imaging
    4. Range-Doppler processing
    """
    
    def __init__(
        self,
        config: Optional[SignalProcessingConfig] = None,
        system_config: Optional[dict] = None
    ):
        self.config = config or SignalProcessingConfig()
        self.system_config = system_config or {}
        
        # Load from system config
        if system_config:
            if 'holography' in system_config:
                steps = system_config['holography'].get('phase_steps', [4, 12])
                self.config.holography_steps = steps[1] if isinstance(steps, list) else steps
            
            if 'transmitter' in system_config:
                lpi = system_config['transmitter'].get('lpi_controller', {})
                self.config.time_bandwidth_product = lpi.get('time_bandwidth_product', 10000)
        
        # Initialize subsystems
        self._holography = DigitalHolographyProcessor(
            config=HolographyConfig(),
            system_config=system_config
        )
        
        if self.config.use_gpu:
            self._gpu = GPUProcessor(
                config=GPUConfig(),
                system_config=system_config
            )
        else:
            self._gpu = None
        
        if self.config.use_fpga:
            self._fpga = FPGAInterface(
                config=FPGAConfig(),
                simulation=self.config.fpga_simulation
            )
        else:
            self._fpga = None
        
        self._pulse_compressor = PulseCompressor(
            sample_rate_hz=self.config.sample_rate_hz,
            config=FilterConfig(time_bandwidth_product=self.config.time_bandwidth_product)
        )
        
        # State
        self._active = False
        self._reference_waveform = None
        
        # Statistics
        self._total_processed = 0
        
        logger.info("Signal processing core initialized")
    
    def initialize(self) -> bool:
        """Initialize signal processing subsystem"""
        logger.info("Initializing signal processing...")
        
        # Initialize FPGA
        if self._fpga:
            self._fpga.initialize()
        
        self._active = True
        logger.info("Signal processing initialized")
        return True
    
    def calibrate(self) -> bool:
        """Calibrate signal processing chain"""
        logger.info("Calibrating signal processing...")
        
        # Test holography with synthetic data
        test_interferograms = self._holography.generate_test_interferograms()
        hologram = self._holography.process_interferograms(test_interferograms)
        logger.info(f"Holography test: phase range [{hologram.phase.min():.2f}, {hologram.phase.max():.2f}]")
        
        # Test GPU if available
        if self._gpu:
            info = self._gpu.get_device_info()
            logger.info(f"GPU: {info.get('backend', 'none')}")
        
        # Test FPGA
        if self._fpga:
            status = self._fpga.get_status()
            logger.info(f"FPGA: {status.state.value}")
        
        logger.info("Signal processing calibration complete")
        return True
    
    def set_reference_waveform(self, waveform: np.ndarray):
        """Set reference waveform for matched filtering"""
        self._reference_waveform = waveform
        self._pulse_compressor.set_reference(waveform)
        logger.info(f"Reference waveform set: {len(waveform)} samples")
    
    def process_hologram(
        self,
        interferograms: List[np.ndarray]
    ) -> HologramData:
        """
        Process phase-shifted interferograms
        
        Args:
            interferograms: List of interferogram images
            
        Returns:
            HologramData with recovered phase
        """
        hologram = self._holography.process_interferograms(interferograms)
        hologram = self._holography.unwrap_phase(hologram)
        
        self._total_processed += sum(img.size for img in interferograms)
        
        return hologram
    
    def pulse_compress(self, signal: np.ndarray) -> np.ndarray:
        """
        Perform pulse compression
        
        Args:
            signal: Received signal
            
        Returns:
            Compressed signal
        """
        if self._reference_waveform is None:
            raise RuntimeError("Reference waveform not set")
        
        compressed = self._pulse_compressor.compress(signal)
        
        self._total_processed += len(signal)
        
        return compressed
    
    def range_doppler_process(
        self,
        signals: np.ndarray,
        n_pulses: int
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Create range-Doppler map
        
        Args:
            signals: Concatenated pulse returns
            n_pulses: Number of pulses
            
        Returns:
            (range_axis, doppler_axis, rd_map)
        """
        return self._pulse_compressor.range_doppler_map(signals, n_pulses)
    
    def process_coincidence(
        self,
        signal_times: np.ndarray,
        idler_times: np.ndarray
    ) -> Dict:
        """
        Process coincidence detection
        
        Args:
            signal_times: Signal photon timestamps (ns)
            idler_times: Idler photon timestamps (ns)
            
        Returns:
            Coincidence count results
        """
        if self._fpga:
            return self._fpga.process_coincidence(signal_times, idler_times)
        else:
            # CPU fallback
            window_ns = 1.0
            coincidences = 0
            for t_s in signal_times:
                in_window = np.abs(idler_times - t_s) < window_ns
                coincidences += np.sum(in_window)
            
            return {
                'signal_singles': len(signal_times),
                'idler_singles': len(idler_times),
                'coincidences': coincidences
            }
    
    def detect_targets(
        self,
        signal: np.ndarray,
        threshold_factor: float = 10
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        CFAR target detection
        
        Args:
            signal: Compressed signal
            threshold_factor: CFAR threshold factor
            
        Returns:
            (detection_indices, detection_values)
        """
        return self._pulse_compressor.cfar_detect(signal, threshold_factor)
    
    def estimate_ranges(
        self,
        signal: np.ndarray,
        threshold: float = 0.5
    ) -> List[float]:
        """
        Estimate target ranges
        
        Args:
            signal: Compressed signal
            threshold: Detection threshold
            
        Returns:
            List of range estimates in meters
        """
        return self._pulse_compressor.estimate_range(signal, threshold)
    
    def fft2(self, data: np.ndarray) -> np.ndarray:
        """GPU-accelerated 2D FFT"""
        if self._gpu:
            return self._gpu.fft2(data)
        return np.fft.fft2(data)
    
    def ifft2(self, data: np.ndarray) -> np.ndarray:
        """GPU-accelerated inverse 2D FFT"""
        if self._gpu:
            return self._gpu.ifft2(data)
        return np.fft.ifft2(data)
    
    def correlate2d(
        self,
        signal: np.ndarray,
        kernel: np.ndarray
    ) -> np.ndarray:
        """GPU-accelerated 2D correlation"""
        if self._gpu:
            return self._gpu.correlate2d(signal, kernel)
        from scipy.signal import correlate2d
        return correlate2d(signal, kernel, mode='same')
    
    def svd(
        self,
        matrix: np.ndarray
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """GPU-accelerated SVD"""
        if self._gpu:
            return self._gpu.svd(matrix)
        return np.linalg.svd(matrix, full_matrices=False)
    
    def get_processing_gain(self) -> float:
        """Get current processing gain in dB"""
        return self._pulse_compressor._matched_filter.get_processing_gain()
    
    def is_ready(self) -> bool:
        """Check if processing is ready"""
        return self._active
    
    def get_status(self) -> dict:
        """Get processing status"""
        status = {
            'active': self._active,
            'use_gpu': self.config.use_gpu,
            'use_fpga': self.config.use_fpga,
            'has_reference': self._reference_waveform is not None,
            'total_processed': self._total_processed,
            'holography': self._holography.get_status(),
            'pulse_compressor': self._pulse_compressor.get_status()
        }
        
        if self._gpu:
            status['gpu'] = self._gpu.get_status()
        
        if self._fpga:
            status['fpga'] = self._fpga.get_statistics()
        
        return status
    
    def get_statistics(self) -> dict:
        """Get comprehensive statistics"""
        return self.get_status()
    
    def shutdown(self):
        """Shutdown signal processing"""
        self._active = False
        
        if self._fpga:
            self._fpga.shutdown()
        
        if self._gpu:
            self._gpu.clear_cache()
        
        logger.info("Signal processing shutdown")
