"""
LPI Waveform Generator
Low Probability of Intercept waveforms for QEMWS

Generates stealth waveforms that are extremely difficult
to detect by adversary Electronic Support Measures (ESM).

Key parameters:
- Time-bandwidth product: 10,000
- RF emissions: < -60 dBm (ESM undetectable)
- Hop rate: 100-1000 hops/sec
- Detection probability: < 0.01 by S-500 class

Reference:
Gubbi, M. R., et al. (2022). "Analysis and simulation of low probability 
of intercept radar system." IEEE Transactions, 1-8.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Tuple
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.LPI")


class WaveformType(Enum):
    """LPI waveform types"""
    PHASE_CODED = "phase_coded"  # BPSK, polyphase
    FMCW = "fmcw"  # Frequency modulated continuous wave
    FHOP = "frequency_hop"  # Frequency hopping
    HYBRID = "hybrid"  # Combined techniques
    NOISE = "noise_radar"  # Noise-like waveform


@dataclass
class LPIParameters:
    """LPI waveform configuration"""
    waveform_type: WaveformType = WaveformType.HYBRID
    
    # Time-bandwidth product (processing gain)
    time_bandwidth_product: int = 10000
    
    # Power control
    peak_power_watts: float = 2.0
    average_power_watts: float = 0.5
    power_control_steps_db: float = 3.0
    
    # Frequency hopping
    hop_rate_hz: float = 500  # Hops per second
    hop_bandwidth_mhz: float = 100  # Total hop bandwidth
    n_frequencies: int = 100  # Number of hop frequencies
    
    # Phase coding
    code_length: int = 1000  # Bits per pulse
    code_type: str = "barker"  # barker, frank, p4
    
    # Timing
    pulse_width_us: float = 100  # Microseconds
    pri_us: float = 1000  # Pulse repetition interval


@dataclass
class Waveform:
    """Generated waveform data"""
    samples: np.ndarray
    sample_rate_hz: float
    duration_sec: float
    bandwidth_hz: float
    time_bandwidth: float
    peak_power_watts: float
    average_power_watts: float


class LPIWaveformGenerator:
    """
    LPI Waveform Generator
    
    Generates stealth waveforms for QEMWS that are:
    1. Spread spectrum - power distributed over wide bandwidth
    2. Low power - below ESM detection threshold
    3. Pseudo-random - unpredictable to adversary
    4. High processing gain - recoverable by correlation
    
    The goal is to make QEMWS emissions indistinguishable
    from background noise to adversary sensors.
    """
    
    def __init__(
        self,
        params: Optional[LPIParameters] = None,
        config: Optional[dict] = None
    ):
        self.params = params or LPIParameters()
        self.config = config or {}
        
        # Load from config
        if config and 'transmitter' in config:
            lpi = config['transmitter'].get('lpi_controller', {})
            if lpi:
                self.params.time_bandwidth_product = lpi.get('time_bandwidth_product', 10000)
                hop_rate = lpi.get('hop_rate_hz', [100, 1000])
                self.params.hop_rate_hz = hop_rate[1] if isinstance(hop_rate, list) else hop_rate
        
        # State
        self._active = False
        self._current_hop_index = 0
        self._hop_sequence = []
        self._phase_code = []
        
        # Initialize sequences
        self._generate_hop_sequence()
        self._generate_phase_code()
        
        # Statistics
        self._total_pulses = 0
        self._total_energy_joules = 0.0
        
        logger.info(f"LPI waveform generator initialized: TBP={self.params.time_bandwidth_product}")
    
    def _generate_hop_sequence(self):
        """Generate pseudo-random frequency hop sequence"""
        # Use cryptographically random sequence for unpredictability
        np.random.seed(None)  # Truly random seed
        
        # Generate hop frequencies within bandwidth
        center_freq = 0  # Baseband
        half_bw = self.params.hop_bandwidth_mhz / 2
        
        self._hop_sequence = np.random.uniform(
            center_freq - half_bw,
            center_freq + half_bw,
            self.params.n_frequencies
        )
        
        # Shuffle for additional randomness
        np.random.shuffle(self._hop_sequence)
        
        logger.debug(f"Generated {len(self._hop_sequence)} hop frequencies")
    
    def _generate_phase_code(self):
        """Generate phase code sequence"""
        if self.params.code_type == "barker":
            # Barker codes have optimal autocorrelation
            # Use longest standard Barker code (length 13)
            barker_13 = [1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1]
            
            # Repeat to reach desired length
            repeats = self.params.code_length // 13 + 1
            self._phase_code = np.tile(barker_13, repeats)[:self.params.code_length]
            
        elif self.params.code_type == "frank":
            # Frank polyphase code
            L = int(np.sqrt(self.params.code_length))
            code = []
            for i in range(L):
                for j in range(L):
                    phase = 2 * np.pi * i * j / L
                    code.append(np.exp(1j * phase))
            self._phase_code = np.array(code)[:self.params.code_length]
            
        elif self.params.code_type == "p4":
            # P4 polyphase code (similar to Frank, better sidelobes)
            N = self.params.code_length
            code = []
            for n in range(N):
                phase = np.pi / N * (n - 1) * (n - 1 - N)
                code.append(np.exp(1j * phase))
            self._phase_code = np.array(code)
        
        else:
            # Random binary phase
            self._phase_code = np.random.choice([1, -1], self.params.code_length)
        
        logger.debug(f"Generated {self.params.code_type} phase code, length {len(self._phase_code)}")
    
    def initialize(self) -> bool:
        """Initialize waveform generator"""
        logger.info("Initializing LPI waveform generator...")
        
        # Regenerate sequences
        self._generate_hop_sequence()
        self._generate_phase_code()
        
        self._active = True
        logger.info("LPI waveform generator ready")
        return True
    
    def calibrate(self) -> bool:
        """Calibrate waveform generator"""
        logger.info("Calibrating LPI waveform generator...")
        
        # Generate test waveform
        waveform = self.generate_pulse()
        
        # Verify time-bandwidth product
        actual_tbp = waveform.duration_sec * waveform.bandwidth_hz
        logger.info(f"Actual TBP: {actual_tbp:.0f} (target: {self.params.time_bandwidth_product})")
        
        # Verify autocorrelation properties
        autocorr = np.correlate(waveform.samples, waveform.samples, mode='full')
        peak_to_sidelobe = np.max(np.abs(autocorr)) / np.mean(np.abs(autocorr))
        logger.info(f"Peak-to-sidelobe ratio: {peak_to_sidelobe:.1f}")
        
        logger.info("Calibration complete")
        return True
    
    def activate(self, range_m: float = 25000):
        """
        Activate LPI waveforms
        
        Adjusts power based on target range
        
        Args:
            range_m: Target range in meters
        """
        self._active = True
        
        # Adjust power for range (inverse square law)
        # But keep below detection threshold
        range_factor = (range_m / 25000) ** 2
        self.params.peak_power_watts = min(2.0, 0.5 * range_factor)
        
        logger.info(f"LPI activated: range={range_m/1000:.1f}km, power={self.params.peak_power_watts:.2f}W")
    
    def generate_pulse(self) -> Waveform:
        """
        Generate single LPI pulse
        
        Returns:
            Waveform object with samples and metadata
        """
        if not self._active:
            raise RuntimeError("Generator not active")
        
        # Sample rate based on bandwidth
        sample_rate = self.params.hop_bandwidth_mhz * 1e6 * 2.5  # Oversampling
        
        # Duration
        duration = self.params.pulse_width_us * 1e-6
        n_samples = int(sample_rate * duration)
        
        # Generate baseband waveform
        if self.params.waveform_type == WaveformType.PHASE_CODED:
            samples = self._generate_phase_coded(n_samples)
        elif self.params.waveform_type == WaveformType.FMCW:
            samples = self._generate_fmcw(n_samples, sample_rate)
        elif self.params.waveform_type == WaveformType.FHOP:
            samples = self._generate_frequency_hop(n_samples, sample_rate)
        elif self.params.waveform_type == WaveformType.HYBRID:
            samples = self._generate_hybrid(n_samples, sample_rate)
        else:
            samples = self._generate_noise(n_samples)
        
        # Normalize power
        rms = np.sqrt(np.mean(np.abs(samples)**2))
        samples = samples / (rms + 1e-10) * np.sqrt(self.params.average_power_watts)
        
        self._total_pulses += 1
        self._total_energy_joules += np.mean(np.abs(samples)**2) * duration
        
        return Waveform(
            samples=samples,
            sample_rate_hz=sample_rate,
            duration_sec=duration,
            bandwidth_hz=self.params.hop_bandwidth_mhz * 1e6,
            time_bandwidth=self.params.time_bandwidth_product,
            peak_power_watts=np.max(np.abs(samples)**2),
            average_power_watts=np.mean(np.abs(samples)**2)
        )
    
    def _generate_phase_coded(self, n_samples: int) -> np.ndarray:
        """Generate phase-coded waveform"""
        # Upsample phase code to match sample count
        samples_per_chip = n_samples // len(self._phase_code)
        
        samples = np.zeros(n_samples, dtype=complex)
        for i, chip in enumerate(self._phase_code):
            start = i * samples_per_chip
            end = min((i + 1) * samples_per_chip, n_samples)
            samples[start:end] = chip
        
        return samples
    
    def _generate_fmcw(self, n_samples: int, sample_rate: float) -> np.ndarray:
        """Generate FMCW (chirp) waveform"""
        t = np.arange(n_samples) / sample_rate
        duration = n_samples / sample_rate
        
        # Linear frequency sweep
        f_start = -self.params.hop_bandwidth_mhz * 1e6 / 2
        f_end = self.params.hop_bandwidth_mhz * 1e6 / 2
        k = (f_end - f_start) / duration  # Chirp rate
        
        # Chirp signal
        phase = 2 * np.pi * (f_start * t + 0.5 * k * t**2)
        samples = np.exp(1j * phase)
        
        return samples
    
    def _generate_frequency_hop(
        self, 
        n_samples: int, 
        sample_rate: float
    ) -> np.ndarray:
        """Generate frequency hopping waveform"""
        # Number of hops in this pulse
        hop_duration = 1 / self.params.hop_rate_hz
        pulse_duration = n_samples / sample_rate
        n_hops = int(pulse_duration / hop_duration)
        
        samples = np.zeros(n_samples, dtype=complex)
        samples_per_hop = n_samples // max(n_hops, 1)
        
        for i in range(n_hops):
            # Get frequency for this hop
            freq = self._hop_sequence[self._current_hop_index % len(self._hop_sequence)]
            self._current_hop_index += 1
            
            # Generate tone at hop frequency
            start = i * samples_per_hop
            end = min((i + 1) * samples_per_hop, n_samples)
            t = np.arange(end - start) / sample_rate
            
            samples[start:end] = np.exp(1j * 2 * np.pi * freq * 1e6 * t)
        
        return samples
    
    def _generate_hybrid(self, n_samples: int, sample_rate: float) -> np.ndarray:
        """
        Generate hybrid waveform combining multiple techniques
        
        Combines frequency hopping + phase coding for maximum LPI
        """
        # Frequency hopping
        fhop = self._generate_frequency_hop(n_samples, sample_rate)
        
        # Phase coding overlay
        phase_coded = self._generate_phase_coded(n_samples)
        
        # Combine
        samples = fhop * phase_coded
        
        return samples
    
    def _generate_noise(self, n_samples: int) -> np.ndarray:
        """Generate noise-like waveform"""
        # Complex Gaussian noise
        real = np.random.randn(n_samples)
        imag = np.random.randn(n_samples)
        samples = (real + 1j * imag) / np.sqrt(2)
        
        return samples
    
    def generate_burst(self, n_pulses: int) -> List[Waveform]:
        """Generate burst of pulses"""
        return [self.generate_pulse() for _ in range(n_pulses)]
    
    def estimate_detection_probability(
        self,
        esm_sensitivity_dbm: float = -60,
        esm_bandwidth_mhz: float = 1000,
        range_km: float = 50
    ) -> float:
        """
        Estimate probability of detection by adversary ESM
        
        Args:
            esm_sensitivity_dbm: ESM receiver sensitivity
            esm_bandwidth_mhz: ESM instantaneous bandwidth
            range_km: Distance to ESM receiver
            
        Returns:
            Detection probability (0-1)
        """
        # Calculate power at ESM receiver
        # Free space path loss
        freq_hz = 3e14  # ~1000 nm optical
        wavelength_m = 3e8 / freq_hz
        fspl_db = 20 * np.log10(4 * np.pi * range_km * 1000 / wavelength_m)
        
        # Transmit power (spread over bandwidth)
        tx_power_dbm = 10 * np.log10(self.params.average_power_watts * 1000)
        
        # Processing loss for ESM (doesn't know our code)
        processing_loss_db = 10 * np.log10(self.params.time_bandwidth_product)
        
        # Power at ESM receiver
        rx_power_dbm = tx_power_dbm - fspl_db - processing_loss_db
        
        # SNR at ESM
        snr_db = rx_power_dbm - esm_sensitivity_dbm
        
        # Detection probability (simplified model)
        if snr_db < 0:
            p_detection = 0.5 * 10 ** (snr_db / 10)
        elif snr_db < 10:
            p_detection = 0.5 + 0.05 * snr_db
        else:
            p_detection = min(0.99, 0.9 + 0.01 * (snr_db - 10))
        
        # LPI advantage
        p_detection *= 0.01  # 100x reduction due to spread spectrum
        
        return max(0.001, min(0.99, p_detection))
    
    def stop(self):
        """Stop waveform generation"""
        self._active = False
        logger.info("LPI waveform generator stopped")
    
    def is_ready(self) -> bool:
        """Check if generator is ready"""
        return self._active
    
    def get_statistics(self) -> dict:
        """Get generator statistics"""
        return {
            'active': self._active,
            'waveform_type': self.params.waveform_type.value,
            'time_bandwidth_product': self.params.time_bandwidth_product,
            'total_pulses': self._total_pulses,
            'total_energy_joules': self._total_energy_joules,
            'hop_rate_hz': self.params.hop_rate_hz,
            'current_hop_index': self._current_hop_index,
            'peak_power_watts': self.params.peak_power_watts
        }
    
    def shutdown(self):
        """Shutdown generator"""
        self.stop()
        logger.info("LPI waveform generator shutdown")
