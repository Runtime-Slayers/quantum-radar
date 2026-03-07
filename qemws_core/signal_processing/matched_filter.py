"""
Matched Filter and Pulse Compression
High-performance correlation processing for QEMWS

This module implements matched filtering and pulse compression
for optimal detection of radar returns in noise.

Processing gain: Time-Bandwidth product (10,000 for QEMWS)

Reference:
QEMWS Document: "LPI controller with 10,000 time-bandwidth product"
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Tuple
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.SignalProcessing.MatchedFilter")


class FilterType(Enum):
    """Matched filter types"""
    STANDARD = "standard"
    MISMATCHED = "mismatched"
    ADAPTIVE = "adaptive"
    SIDELOBE_SUPPRESSED = "sidelobe_suppressed"


@dataclass
class FilterConfig:
    """Matched filter configuration"""
    filter_type: FilterType = FilterType.STANDARD
    time_bandwidth_product: int = 10000
    sidelobe_level_db: float = -30
    window_function: str = "hamming"  # hamming, kaiser, chebyshev
    doppler_bins: int = 64


class MatchedFilterProcessor:
    """
    Matched Filter Processor
    
    Implements optimal linear filter for detecting known
    waveforms in noise. The matched filter maximizes SNR
    at the output for white Gaussian noise.
    
    Output SNR = 2 * E / N0
    
    where E is signal energy and N0 is noise PSD.
    """
    
    def __init__(
        self,
        reference: Optional[np.ndarray] = None,
        config: Optional[FilterConfig] = None
    ):
        self.config = config or FilterConfig()
        
        # Reference waveform
        self._reference = reference
        self._reference_fft = None
        
        # Filter coefficients
        self._filter = None
        self._filter_fft = None
        
        # Window for sidelobe control
        self._window = None
        
        if reference is not None:
            self.set_reference(reference)
        
        # Statistics
        self._total_processed = 0
        
        logger.info(f"Matched filter processor initialized: {self.config.filter_type.value}")
    
    def set_reference(self, reference: np.ndarray):
        """
        Set reference waveform
        
        Args:
            reference: Reference signal to match
        """
        self._reference = reference
        
        # Compute matched filter coefficients
        # h[n] = s*[N-1-n] (time-reversed conjugate)
        self._filter = np.conj(reference[::-1])
        
        # Apply window for sidelobe control
        if self.config.filter_type == FilterType.SIDELOBE_SUPPRESSED:
            self._apply_window()
        
        # Pre-compute FFT for fast convolution
        n_fft = 2 ** int(np.ceil(np.log2(len(reference) * 2)))
        self._reference_fft = np.fft.fft(reference, n_fft)
        self._filter_fft = np.fft.fft(self._filter, n_fft)
        
        logger.debug(f"Reference set: {len(reference)} samples")
    
    def _apply_window(self):
        """Apply window function to filter for sidelobe control"""
        n = len(self._filter)
        
        if self.config.window_function == "hamming":
            self._window = np.hamming(n)
        elif self.config.window_function == "kaiser":
            # Kaiser beta for desired sidelobe level
            beta = -self.config.sidelobe_level_db / 10
            self._window = np.kaiser(n, beta)
        elif self.config.window_function == "chebyshev":
            # Dolph-Chebyshev window
            from scipy.signal import windows
            self._window = windows.chebwin(n, at=-self.config.sidelobe_level_db)
        else:
            self._window = np.ones(n)
        
        self._filter = self._filter * self._window
    
    def process(self, signal: np.ndarray) -> np.ndarray:
        """
        Apply matched filter to signal
        
        Args:
            signal: Input signal
            
        Returns:
            Filtered signal (pulse compressed)
        """
        if self._reference is None:
            raise RuntimeError("Reference waveform not set")
        
        # FFT-based fast convolution
        n_fft = 2 ** int(np.ceil(np.log2(len(signal) + len(self._filter) - 1)))
        
        signal_fft = np.fft.fft(signal, n_fft)
        filter_fft = np.fft.fft(self._filter, n_fft)
        
        output = np.fft.ifft(signal_fft * filter_fft)
        
        # Normalize
        output = output / np.sqrt(np.sum(np.abs(self._reference)**2))
        
        self._total_processed += len(signal)
        
        return output[:len(signal)]
    
    def process_doppler_bank(
        self,
        signal: np.ndarray,
        doppler_range_hz: Tuple[float, float] = (-1000, 1000),
        sample_rate_hz: float = 1e6
    ) -> np.ndarray:
        """
        Process with Doppler filter bank
        
        Creates multiple matched filters shifted in frequency
        to handle unknown Doppler shift.
        
        Args:
            signal: Input signal
            doppler_range_hz: (min, max) Doppler frequency range
            sample_rate_hz: Sample rate
            
        Returns:
            (n_doppler, n_samples) filter bank output
        """
        if self._reference is None:
            raise RuntimeError("Reference waveform not set")
        
        n_doppler = self.config.doppler_bins
        doppler_freqs = np.linspace(
            doppler_range_hz[0],
            doppler_range_hz[1],
            n_doppler
        )
        
        output = np.zeros((n_doppler, len(signal)), dtype=complex)
        
        t = np.arange(len(self._reference)) / sample_rate_hz
        
        for i, fd in enumerate(doppler_freqs):
            # Doppler-shifted filter
            doppler_shift = np.exp(-1j * 2 * np.pi * fd * t)
            shifted_filter = self._filter * doppler_shift
            
            # Apply filter
            n_fft = 2 ** int(np.ceil(np.log2(len(signal) + len(shifted_filter) - 1)))
            signal_fft = np.fft.fft(signal, n_fft)
            filter_fft = np.fft.fft(shifted_filter, n_fft)
            
            output[i, :] = np.fft.ifft(signal_fft * filter_fft)[:len(signal)]
        
        return output
    
    def estimate_snr(
        self,
        signal: np.ndarray,
        noise_region: Tuple[int, int]
    ) -> float:
        """
        Estimate output SNR
        
        Args:
            signal: Filtered signal
            noise_region: (start, end) indices of noise-only region
            
        Returns:
            Estimated SNR in dB
        """
        # Peak signal power
        peak_power = np.max(np.abs(signal)**2)
        
        # Noise power estimate
        noise = signal[noise_region[0]:noise_region[1]]
        noise_power = np.mean(np.abs(noise)**2)
        
        if noise_power > 0:
            snr_db = 10 * np.log10(peak_power / noise_power)
        else:
            snr_db = float('inf')
        
        return snr_db
    
    def get_processing_gain(self) -> float:
        """Get theoretical processing gain in dB"""
        if self._reference is not None:
            # Processing gain equals time-bandwidth product
            return 10 * np.log10(len(self._reference))
        return 0
    
    def get_impulse_response(self) -> np.ndarray:
        """Get filter impulse response"""
        if self._filter is not None:
            return self._filter.copy()
        return np.array([])
    
    def get_frequency_response(self) -> Tuple[np.ndarray, np.ndarray]:
        """Get filter frequency response"""
        if self._filter is not None:
            n_fft = len(self._filter) * 4
            freq = np.fft.fftfreq(n_fft)
            response = np.fft.fft(self._filter, n_fft)
            return freq, np.abs(response)
        return np.array([]), np.array([])
    
    def get_status(self) -> dict:
        """Get processor status"""
        return {
            'filter_type': self.config.filter_type.value,
            'has_reference': self._reference is not None,
            'reference_length': len(self._reference) if self._reference is not None else 0,
            'processing_gain_db': self.get_processing_gain(),
            'total_processed': self._total_processed
        }


class PulseCompressor:
    """
    Pulse Compression System
    
    Complete pulse compression pipeline including:
    - Stretch processing for wideband signals
    - Range-Doppler processing
    - Sidelobe suppression
    - CFAR detection
    """
    
    def __init__(
        self,
        reference: Optional[np.ndarray] = None,
        sample_rate_hz: float = 1e6,
        config: Optional[FilterConfig] = None
    ):
        self.sample_rate = sample_rate_hz
        self.config = config or FilterConfig()
        
        # Matched filter
        self._matched_filter = MatchedFilterProcessor(reference, config)
        
        # CFAR parameters
        self._cfar_guard_cells = 4
        self._cfar_reference_cells = 16
        self._cfar_threshold_factor = 10
        
        # Statistics
        self._compressions = 0
        
        logger.info("Pulse compressor initialized")
    
    def set_reference(self, reference: np.ndarray):
        """Set reference waveform"""
        self._matched_filter.set_reference(reference)
    
    def compress(
        self,
        signal: np.ndarray,
        apply_window: bool = True
    ) -> np.ndarray:
        """
        Perform pulse compression
        
        Args:
            signal: Received signal
            apply_window: Apply sidelobe suppression window
            
        Returns:
            Compressed signal
        """
        compressed = self._matched_filter.process(signal)
        
        self._compressions += 1
        
        return compressed
    
    def range_doppler_map(
        self,
        signal: np.ndarray,
        n_pulses: int,
        doppler_bins: int = 64
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Create range-Doppler map
        
        Args:
            signal: Concatenated pulse returns
            n_pulses: Number of pulses
            doppler_bins: Number of Doppler bins
            
        Returns:
            (range_axis, doppler_axis, rd_map)
        """
        # Reshape to (n_pulses, samples_per_pulse)
        samples_per_pulse = len(signal) // n_pulses
        pulses = signal[:n_pulses * samples_per_pulse].reshape(n_pulses, samples_per_pulse)
        
        # Range compression (matched filter each pulse)
        range_compressed = np.zeros_like(pulses, dtype=complex)
        for i in range(n_pulses):
            range_compressed[i, :] = self._matched_filter.process(pulses[i, :])
        
        # Doppler processing (FFT across pulses)
        rd_map = np.fft.fftshift(np.fft.fft(range_compressed, doppler_bins, axis=0), axes=0)
        
        # Axes
        range_axis = np.arange(samples_per_pulse) * (3e8 / (2 * self.sample_rate))
        doppler_axis = np.fft.fftshift(np.fft.fftfreq(doppler_bins))
        
        return range_axis, doppler_axis, np.abs(rd_map)
    
    def cfar_detect(
        self,
        signal: np.ndarray,
        threshold_factor: Optional[float] = None
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        CFAR (Constant False Alarm Rate) detection
        
        Args:
            signal: Compressed signal magnitude
            threshold_factor: Override threshold factor
            
        Returns:
            (detection_indices, detection_values)
        """
        if threshold_factor is None:
            threshold_factor = self._cfar_threshold_factor
        
        magnitude = np.abs(signal)
        n = len(magnitude)
        
        guard = self._cfar_guard_cells
        ref = self._cfar_reference_cells
        
        detections = []
        values = []
        
        for i in range(ref + guard, n - ref - guard):
            # Reference cells (excluding guard cells and cell under test)
            leading = magnitude[i - ref - guard:i - guard]
            trailing = magnitude[i + guard + 1:i + guard + ref + 1]
            
            # Noise estimate
            noise_estimate = (np.sum(leading) + np.sum(trailing)) / (2 * ref)
            
            # Threshold
            threshold = threshold_factor * noise_estimate
            
            # Detection
            if magnitude[i] > threshold:
                detections.append(i)
                values.append(magnitude[i])
        
        return np.array(detections), np.array(values)
    
    def estimate_range(
        self,
        compressed: np.ndarray,
        threshold: float = 0.5
    ) -> List[float]:
        """
        Estimate target ranges from compressed signal
        
        Args:
            compressed: Pulse compressed signal
            threshold: Detection threshold (relative to max)
            
        Returns:
            List of estimated ranges in meters
        """
        magnitude = np.abs(compressed)
        threshold_abs = threshold * np.max(magnitude)
        
        # Find peaks above threshold
        from scipy.signal import find_peaks
        peaks, properties = find_peaks(magnitude, height=threshold_abs)
        
        # Convert to range
        ranges = peaks * (3e8 / (2 * self.sample_rate))
        
        return ranges.tolist()
    
    def get_compression_ratio(self) -> float:
        """Get pulse compression ratio"""
        if self._matched_filter._reference is not None:
            # Compression ratio = BT product
            return len(self._matched_filter._reference)
        return 1.0
    
    def get_status(self) -> dict:
        """Get compressor status"""
        return {
            'sample_rate_hz': self.sample_rate,
            'compression_ratio': self.get_compression_ratio(),
            'processing_gain_db': self._matched_filter.get_processing_gain(),
            'cfar_guard_cells': self._cfar_guard_cells,
            'cfar_reference_cells': self._cfar_reference_cells,
            'total_compressions': self._compressions
        }
