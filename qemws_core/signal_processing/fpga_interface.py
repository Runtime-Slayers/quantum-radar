"""
FPGA Interface
Real-time signal processing interface for QEMWS

This module provides an interface to FPGA-based real-time
signal processing hardware for ultra-low-latency operations.

Capabilities:
- Real-time correlation
- Digital beam forming
- Pulse compression
- DDC/DUC operations

Reference:
QEMWS Document: Real-time processing of 10^10 photon-pairs/sec
requires FPGA acceleration for detector coincidence logic.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable
from enum import Enum
import logging
import time

logger = logging.getLogger("QEMWS.SignalProcessing.FPGA")


class FPGAState(Enum):
    """FPGA operational states"""
    UNCONFIGURED = "unconfigured"
    CONFIGURING = "configuring"
    READY = "ready"
    RUNNING = "running"
    ERROR = "error"


@dataclass
class FPGAStatus:
    """FPGA status information"""
    state: FPGAState
    temperature_c: float = 0.0
    utilization_percent: float = 0.0
    clock_freq_mhz: float = 0.0
    power_watts: float = 0.0
    uptime_sec: float = 0.0


@dataclass
class FPGAConfig:
    """FPGA configuration"""
    # Hardware
    device: str = "xcku115"  # Xilinx UltraScale+
    clock_freq_mhz: float = 250.0
    
    # Processing
    sample_rate_msps: float = 1000.0
    adc_bits: int = 14
    dac_bits: int = 16
    
    # Coincidence detection
    coincidence_window_ns: float = 1.0
    max_photon_rate: float = 1e10
    
    # Communication
    interface: str = "pcie"  # pcie, ethernet, aurora
    buffer_size_mb: int = 256


class CoincidenceCounter:
    """
    FPGA Coincidence Counter Simulation
    
    Simulates the FPGA-based coincidence detection logic
    for quantum imaging photon pair correlation.
    """
    
    def __init__(self, window_ns: float = 1.0):
        self.window_ns = window_ns
        self._counts = np.zeros(4)  # [signal_single, idler_single, coincidence, accidental]
        
    def process(
        self,
        signal_times_ns: np.ndarray,
        idler_times_ns: np.ndarray
    ) -> Dict:
        """Process timestamp data for coincidences"""
        # Single counts
        n_signal = len(signal_times_ns)
        n_idler = len(idler_times_ns)
        
        # Find coincidences (within window)
        coincidences = 0
        for t_s in signal_times_ns:
            # Count idler photons within window of signal
            in_window = np.abs(idler_times_ns - t_s) < self.window_ns
            coincidences += np.sum(in_window)
        
        # Estimate accidental coincidences
        # Rate = R_s * R_i * 2 * tau
        total_time_ns = max(np.max(signal_times_ns), np.max(idler_times_ns)) - \
                       min(np.min(signal_times_ns), np.min(idler_times_ns))
        total_time_s = total_time_ns * 1e-9
        
        if total_time_s > 0:
            r_s = n_signal / total_time_s
            r_i = n_idler / total_time_s
            accidental_rate = r_s * r_i * 2 * self.window_ns * 1e-9
            accidentals = accidental_rate * total_time_s
        else:
            accidentals = 0
        
        # Update counts
        self._counts[0] += n_signal
        self._counts[1] += n_idler
        self._counts[2] += coincidences
        self._counts[3] += accidentals
        
        return {
            'signal_singles': n_signal,
            'idler_singles': n_idler,
            'coincidences': coincidences,
            'accidentals': accidentals,
            'true_coincidences': max(0, coincidences - accidentals)
        }
    
    def get_counts(self) -> Dict:
        """Get accumulated counts"""
        return {
            'signal_singles': int(self._counts[0]),
            'idler_singles': int(self._counts[1]),
            'coincidences': int(self._counts[2]),
            'accidentals': float(self._counts[3]),
            'true_coincidences': max(0, self._counts[2] - self._counts[3])
        }
    
    def reset(self):
        """Reset counters"""
        self._counts = np.zeros(4)


class FPGAInterface:
    """
    FPGA Interface for QEMWS
    
    Provides interface to FPGA-based real-time processing
    hardware. In simulation mode, provides software emulation
    of FPGA functions.
    
    Key FPGA functions:
    1. Coincidence detection for quantum imaging
    2. Real-time correlation
    3. Digital beam forming
    4. Pulse compression
    """
    
    def __init__(
        self,
        config: Optional[FPGAConfig] = None,
        simulation: bool = True
    ):
        self.config = config or FPGAConfig()
        self.simulation = simulation
        
        # State
        self._state = FPGAState.UNCONFIGURED
        self._start_time = None
        
        # Processing modules
        self._coincidence_counter = CoincidenceCounter(
            self.config.coincidence_window_ns
        )
        
        # Buffers
        self._tx_buffer = np.zeros(self.config.buffer_size_mb * 1024 * 1024 // 8, dtype=np.complex64)
        self._rx_buffer = np.zeros(self.config.buffer_size_mb * 1024 * 1024 // 8, dtype=np.complex64)
        
        # Registers
        self._registers: Dict[str, int] = {}
        
        # Statistics
        self._samples_processed = 0
        
        logger.info(f"FPGA interface initialized: {'simulation' if simulation else 'hardware'}")
    
    def initialize(self) -> bool:
        """Initialize FPGA"""
        logger.info("Initializing FPGA...")
        
        self._state = FPGAState.CONFIGURING
        
        if self.simulation:
            # Simulation mode - instant configuration
            time.sleep(0.1)  # Simulate config time
        else:
            # Real hardware - would load bitstream
            # self._load_bitstream()
            pass
        
        self._state = FPGAState.READY
        self._start_time = time.time()
        
        logger.info("FPGA initialized")
        return True
    
    def configure(self, parameters: Dict) -> bool:
        """
        Configure FPGA parameters
        
        Args:
            parameters: Configuration dictionary
        """
        if self._state == FPGAState.UNCONFIGURED:
            self.initialize()
        
        for key, value in parameters.items():
            if key == 'coincidence_window_ns':
                self._coincidence_counter.window_ns = value
            elif key == 'sample_rate_msps':
                self.config.sample_rate_msps = value
            else:
                self._registers[key] = value
        
        logger.info(f"FPGA configured with {len(parameters)} parameters")
        return True
    
    def start(self):
        """Start FPGA processing"""
        if self._state != FPGAState.READY:
            raise RuntimeError(f"FPGA not ready: {self._state}")
        
        self._state = FPGAState.RUNNING
        logger.info("FPGA processing started")
    
    def stop(self):
        """Stop FPGA processing"""
        self._state = FPGAState.READY
        logger.info("FPGA processing stopped")
    
    def write_samples(self, samples: np.ndarray) -> int:
        """
        Write samples to FPGA TX buffer
        
        Args:
            samples: Complex samples to transmit
            
        Returns:
            Number of samples written
        """
        n = min(len(samples), len(self._tx_buffer))
        self._tx_buffer[:n] = samples[:n]
        return n
    
    def read_samples(self, n_samples: int) -> np.ndarray:
        """
        Read samples from FPGA RX buffer
        
        Args:
            n_samples: Number of samples to read
            
        Returns:
            Complex samples
        """
        n = min(n_samples, len(self._rx_buffer))
        return self._rx_buffer[:n].copy()
    
    def process_coincidence(
        self,
        signal_timestamps: np.ndarray,
        idler_timestamps: np.ndarray
    ) -> Dict:
        """
        Process photon timestamps for coincidence detection
        
        Args:
            signal_timestamps: Signal photon arrival times (ns)
            idler_timestamps: Idler photon arrival times (ns)
            
        Returns:
            Coincidence count results
        """
        return self._coincidence_counter.process(
            signal_timestamps,
            idler_timestamps
        )
    
    def process_pulse_compression(
        self,
        signal: np.ndarray,
        reference: np.ndarray
    ) -> np.ndarray:
        """
        FPGA-accelerated pulse compression
        
        Args:
            signal: Received signal
            reference: Reference waveform
            
        Returns:
            Compressed signal
        """
        # In simulation, use FFT-based correlation
        n_fft = len(signal) + len(reference) - 1
        n_fft = 2 ** int(np.ceil(np.log2(n_fft)))
        
        signal_fft = np.fft.fft(signal, n_fft)
        ref_fft = np.fft.fft(reference[::-1].conj(), n_fft)
        
        compressed = np.fft.ifft(signal_fft * ref_fft)
        
        self._samples_processed += len(signal)
        
        return compressed[:len(signal)]
    
    def process_beamform(
        self,
        signals: np.ndarray,
        steering_vector: np.ndarray
    ) -> np.ndarray:
        """
        FPGA-accelerated digital beamforming
        
        Args:
            signals: (n_elements, n_samples) array
            steering_vector: Complex weights for each element
            
        Returns:
            Beamformed signal
        """
        # Weighted sum
        beamformed = np.sum(signals * steering_vector[:, None], axis=0)
        
        self._samples_processed += signals.size
        
        return beamformed
    
    def process_ddc(
        self,
        signal: np.ndarray,
        freq_shift_hz: float
    ) -> np.ndarray:
        """
        Digital Down Converter
        
        Args:
            signal: Input signal
            freq_shift_hz: Frequency to shift to baseband
            
        Returns:
            Baseband signal
        """
        sample_rate = self.config.sample_rate_msps * 1e6
        t = np.arange(len(signal)) / sample_rate
        
        # Mix to baseband
        lo = np.exp(-1j * 2 * np.pi * freq_shift_hz * t)
        baseband = signal * lo
        
        self._samples_processed += len(signal)
        
        return baseband
    
    def process_duc(
        self,
        baseband: np.ndarray,
        freq_hz: float
    ) -> np.ndarray:
        """
        Digital Up Converter
        
        Args:
            baseband: Baseband signal
            freq_hz: Output frequency
            
        Returns:
            Upconverted signal
        """
        sample_rate = self.config.sample_rate_msps * 1e6
        t = np.arange(len(baseband)) / sample_rate
        
        # Mix to RF
        lo = np.exp(1j * 2 * np.pi * freq_hz * t)
        rf = baseband * lo
        
        self._samples_processed += len(baseband)
        
        return np.real(rf)
    
    def read_register(self, address: str) -> int:
        """Read FPGA register"""
        return self._registers.get(address, 0)
    
    def write_register(self, address: str, value: int):
        """Write FPGA register"""
        self._registers[address] = value
    
    def get_status(self) -> FPGAStatus:
        """Get FPGA status"""
        uptime = time.time() - self._start_time if self._start_time else 0
        
        # Simulated status
        return FPGAStatus(
            state=self._state,
            temperature_c=45.0 + np.random.randn() * 2,
            utilization_percent=30.0 + np.random.rand() * 20,
            clock_freq_mhz=self.config.clock_freq_mhz,
            power_watts=15.0 + np.random.rand() * 5,
            uptime_sec=uptime
        )
    
    def get_coincidence_counts(self) -> Dict:
        """Get accumulated coincidence counts"""
        return self._coincidence_counter.get_counts()
    
    def reset_counters(self):
        """Reset all counters"""
        self._coincidence_counter.reset()
        self._samples_processed = 0
    
    def get_statistics(self) -> dict:
        """Get interface statistics"""
        status = self.get_status()
        return {
            'state': status.state.value,
            'simulation': self.simulation,
            'device': self.config.device,
            'clock_freq_mhz': status.clock_freq_mhz,
            'temperature_c': status.temperature_c,
            'utilization_percent': status.utilization_percent,
            'power_watts': status.power_watts,
            'uptime_sec': status.uptime_sec,
            'samples_processed': self._samples_processed,
            'coincidences': self.get_coincidence_counts()
        }
    
    def shutdown(self):
        """Shutdown FPGA interface"""
        self.stop()
        self._state = FPGAState.UNCONFIGURED
        logger.info("FPGA interface shutdown")
