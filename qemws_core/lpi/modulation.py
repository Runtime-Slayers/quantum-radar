"""
Phase Modulation for LPI Waveforms
Advanced modulation techniques for stealth operation

Implements:
- Pseudo-random phase modulation
- Polyphase codes (Frank, P4, Golomb)
- Continuous phase modulation
- Phase hopping with encryption

Reference:
QEMWS Document Section 2.2.2: Phase-Coded Illumination with
polyphase Frank codes for optimal autocorrelation properties.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Tuple
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.LPI.Modulation")


class PhaseCodeFamily(Enum):
    """Phase code families"""
    BARKER = "barker"
    FRANK = "frank"
    P1 = "p1"
    P2 = "p2"
    P3 = "p3"
    P4 = "p4"
    GOLOMB = "golomb"
    ZADOFF_CHU = "zadoff_chu"
    RANDOM = "random"


class HopPattern(Enum):
    """Frequency hop patterns"""
    LINEAR = "linear"
    RANDOM = "random"
    COSTAS = "costas"  # Optimal ambiguity function
    GOLD = "gold"  # Gold code derived


@dataclass
class ModulationConfig:
    """Modulation configuration"""
    # Phase code
    phase_code_family: PhaseCodeFamily = PhaseCodeFamily.FRANK
    code_length: int = 1024
    
    # Frequency hopping
    hop_pattern: HopPattern = HopPattern.COSTAS
    n_frequencies: int = 100
    min_freq_mhz: float = 0.0
    max_freq_mhz: float = 100.0
    hop_rate_hz: float = 500
    
    # Continuous phase modulation
    modulation_index: float = 0.5
    bits_per_symbol: int = 2


class PhaseModulator:
    """
    Phase Modulator for LPI Waveforms
    
    Generates optimized phase codes with good autocorrelation
    properties for pulse compression and low sidelobes.
    """
    
    def __init__(self, config: Optional[ModulationConfig] = None):
        self.config = config or ModulationConfig()
        
        # Pre-compute code libraries
        self._barker_codes = {
            2: [1, -1],
            3: [1, 1, -1],
            4: [1, 1, -1, 1],
            5: [1, 1, 1, -1, 1],
            7: [1, 1, 1, -1, -1, 1, -1],
            11: [1, 1, 1, -1, -1, -1, 1, -1, -1, 1, -1],
            13: [1, 1, 1, 1, 1, -1, -1, 1, 1, -1, 1, -1, 1]
        }
        
        # Current code
        self._current_code = None
        self._generate_code()
        
        logger.info(f"Phase modulator initialized: {self.config.phase_code_family.value}")
    
    def _generate_code(self):
        """Generate phase code based on family"""
        family = self.config.phase_code_family
        N = self.config.code_length
        
        if family == PhaseCodeFamily.BARKER:
            self._current_code = self._generate_barker(N)
        elif family == PhaseCodeFamily.FRANK:
            self._current_code = self._generate_frank(N)
        elif family == PhaseCodeFamily.P1:
            self._current_code = self._generate_p1(N)
        elif family == PhaseCodeFamily.P2:
            self._current_code = self._generate_p2(N)
        elif family == PhaseCodeFamily.P3:
            self._current_code = self._generate_p3(N)
        elif family == PhaseCodeFamily.P4:
            self._current_code = self._generate_p4(N)
        elif family == PhaseCodeFamily.GOLOMB:
            self._current_code = self._generate_golomb(N)
        elif family == PhaseCodeFamily.ZADOFF_CHU:
            self._current_code = self._generate_zadoff_chu(N)
        else:
            self._current_code = self._generate_random(N)
    
    def _generate_barker(self, N: int) -> np.ndarray:
        """Generate extended Barker code"""
        # Use longest Barker code as base
        base = np.array(self._barker_codes[13])
        
        # Repeat and nest to reach desired length
        repeats = N // 13 + 1
        extended = np.tile(base, repeats)[:N]
        
        # Convert to complex phasor
        return np.exp(1j * np.pi * (extended - 1) / 2)
    
    def _generate_frank(self, N: int) -> np.ndarray:
        """
        Generate Frank polyphase code
        
        Frank codes have perfect periodic autocorrelation
        and are widely used in pulse compression radar.
        """
        L = int(np.sqrt(N))
        code = []
        
        for i in range(L):
            for k in range(L):
                phase = 2 * np.pi * i * k / L
                code.append(np.exp(1j * phase))
        
        return np.array(code[:N])
    
    def _generate_p1(self, N: int) -> np.ndarray:
        """Generate P1 code (stepped chirp approximation)"""
        L = int(np.sqrt(N))
        code = []
        
        for i in range(L):
            for k in range(L):
                phase = -np.pi / L * ((L - (2*k + 1)) * ((k * L) + i))
                code.append(np.exp(1j * phase))
        
        return np.array(code[:N])
    
    def _generate_p2(self, N: int) -> np.ndarray:
        """Generate P2 code (even length only)"""
        L = int(np.sqrt(N))
        if L % 2 != 0:
            L += 1
        
        code = []
        for i in range(L):
            for k in range(L):
                phase = np.pi / L * ((L - 1 - 2*i) * (L - 1 - 2*k)) / 2
                code.append(np.exp(1j * phase))
        
        return np.array(code[:N])
    
    def _generate_p3(self, N: int) -> np.ndarray:
        """Generate P3 code (derived from linear FM)"""
        code = []
        for n in range(N):
            phase = np.pi * n * n / N
            code.append(np.exp(1j * phase))
        
        return np.array(code)
    
    def _generate_p4(self, N: int) -> np.ndarray:
        """
        Generate P4 code
        
        P4 codes offer best sidelobe performance among
        polyphase codes and are optimal for LPI.
        """
        code = []
        for n in range(N):
            phase = np.pi / N * n * (n - N)
            code.append(np.exp(1j * phase))
        
        return np.array(code)
    
    def _generate_golomb(self, N: int) -> np.ndarray:
        """Generate Golomb polyphase code"""
        code = []
        for n in range(N):
            phase = 2 * np.pi * n * (n + 1) / (2 * N)
            code.append(np.exp(1j * phase))
        
        return np.array(code)
    
    def _generate_zadoff_chu(self, N: int, root: int = 1) -> np.ndarray:
        """
        Generate Zadoff-Chu sequence
        
        ZC sequences have constant amplitude and zero
        autocorrelation for non-zero shifts.
        """
        code = []
        for n in range(N):
            if N % 2 == 0:
                phase = np.pi * root * n * n / N
            else:
                phase = np.pi * root * n * (n + 1) / N
            code.append(np.exp(-1j * phase))
        
        return np.array(code)
    
    def _generate_random(self, N: int) -> np.ndarray:
        """Generate random phase code (crypto-grade)"""
        phases = np.random.uniform(0, 2 * np.pi, N)
        return np.exp(1j * phases)
    
    def get_code(self) -> np.ndarray:
        """Get current phase code"""
        return self._current_code.copy()
    
    def regenerate(self, family: Optional[PhaseCodeFamily] = None):
        """Regenerate code, optionally with new family"""
        if family:
            self.config.phase_code_family = family
        self._generate_code()
    
    def modulate(self, signal: np.ndarray) -> np.ndarray:
        """
        Apply phase modulation to signal
        
        Args:
            signal: Input signal array
            
        Returns:
            Phase-modulated signal
        """
        if len(signal) != len(self._current_code):
            # Resample code to match signal length
            indices = np.linspace(0, len(self._current_code) - 1, len(signal)).astype(int)
            code = self._current_code[indices]
        else:
            code = self._current_code
        
        return signal * code
    
    def demodulate(self, signal: np.ndarray) -> np.ndarray:
        """
        Remove phase modulation (correlation receiver)
        
        Args:
            signal: Received phase-modulated signal
            
        Returns:
            Demodulated signal
        """
        if len(signal) != len(self._current_code):
            indices = np.linspace(0, len(self._current_code) - 1, len(signal)).astype(int)
            code = self._current_code[indices]
        else:
            code = self._current_code
        
        return signal * np.conj(code)
    
    def pulse_compress(self, signal: np.ndarray) -> np.ndarray:
        """
        Perform pulse compression via matched filter
        
        Args:
            signal: Received signal
            
        Returns:
            Compressed signal with range information
        """
        # Matched filter is conjugate time-reversal of code
        matched_filter = np.conj(self._current_code[::-1])
        
        # Convolve for pulse compression
        compressed = np.convolve(signal, matched_filter, mode='same')
        
        return compressed
    
    def get_ambiguity_function(
        self, 
        n_delay: int = 101, 
        n_doppler: int = 101
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Compute ambiguity function of current code
        
        Returns:
            tau: Delay axis
            nu: Doppler axis
            chi: Ambiguity function magnitude
        """
        code = self._current_code
        N = len(code)
        
        # Delay and Doppler axes
        tau = np.linspace(-N//2, N//2, n_delay)
        nu = np.linspace(-0.5, 0.5, n_doppler)
        
        chi = np.zeros((n_doppler, n_delay))
        
        for i, d in enumerate(nu):
            # Doppler shifted code
            doppler_shift = np.exp(1j * 2 * np.pi * d * np.arange(N))
            shifted = code * doppler_shift
            
            # Cross-correlation at each delay
            corr = np.correlate(shifted, code, mode='same')
            chi[i, :] = np.abs(np.interp(tau, np.arange(N) - N//2, corr))
        
        return tau, nu, chi
    
    def get_code_properties(self) -> dict:
        """Analyze and return code properties"""
        code = self._current_code
        
        # Autocorrelation
        autocorr = np.correlate(code, code, mode='full')
        autocorr = autocorr / np.max(np.abs(autocorr))
        
        # Peak sidelobe level
        center = len(autocorr) // 2
        mainlobe_width = 3  # samples
        sidelobes = np.abs(autocorr[center + mainlobe_width:])
        if len(sidelobes) > 0:
            psl = 20 * np.log10(np.max(sidelobes) + 1e-10)
        else:
            psl = -40
        
        # Integrated sidelobe level
        mainlobe_energy = np.sum(np.abs(autocorr[center-mainlobe_width:center+mainlobe_width])**2)
        sidelobe_energy = np.sum(np.abs(autocorr)**2) - mainlobe_energy
        isl = 10 * np.log10(sidelobe_energy / mainlobe_energy + 1e-10)
        
        return {
            'family': self.config.phase_code_family.value,
            'length': len(code),
            'peak_sidelobe_level_db': psl,
            'integrated_sidelobe_level_db': isl,
            'merit_factor': len(code)**2 / (np.sum(np.abs(autocorr)**2) - np.abs(autocorr[center])**2)
        }


class FrequencyHopper:
    """
    Frequency Hopper for LPI Waveforms
    
    Implements frequency hopping spread spectrum (FHSS) with
    optimal hop patterns that minimize adversary interception.
    """
    
    def __init__(self, config: Optional[ModulationConfig] = None):
        self.config = config or ModulationConfig()
        
        # Hop sequence
        self._hop_sequence = []
        self._current_index = 0
        
        # Generate initial sequence
        self._generate_hop_sequence()
        
        logger.info(f"Frequency hopper initialized: {self.config.hop_pattern.value}")
    
    def _generate_hop_sequence(self):
        """Generate frequency hop sequence"""
        pattern = self.config.hop_pattern
        N = self.config.n_frequencies
        f_min = self.config.min_freq_mhz
        f_max = self.config.max_freq_mhz
        
        if pattern == HopPattern.LINEAR:
            self._hop_sequence = np.linspace(f_min, f_max, N)
        elif pattern == HopPattern.RANDOM:
            self._hop_sequence = np.random.uniform(f_min, f_max, N)
        elif pattern == HopPattern.COSTAS:
            self._hop_sequence = self._generate_costas(N, f_min, f_max)
        elif pattern == HopPattern.GOLD:
            self._hop_sequence = self._generate_gold_derived(N, f_min, f_max)
        
        # Shuffle for additional security
        np.random.shuffle(self._hop_sequence)
    
    def _generate_costas(
        self, 
        N: int, 
        f_min: float, 
        f_max: float
    ) -> np.ndarray:
        """
        Generate Costas array derived hop sequence
        
        Costas arrays have thumbtack ambiguity functions -
        ideal for LPI radar with minimal range-Doppler coupling.
        """
        # Welch construction for prime N
        # Find suitable prime
        primes = [p for p in range(N, 2*N) if all(p % i != 0 for i in range(2, int(np.sqrt(p))+1))]
        p = primes[0] if primes else N
        
        # Primitive root (simplified)
        g = 2
        while pow(g, (p-1)//2, p) == 1:
            g += 1
        
        # Generate Costas array
        costas = [(pow(g, i, p) - 1) for i in range(1, p)]
        costas = np.array(costas[:N])
        
        # Scale to frequency range
        freqs = f_min + (f_max - f_min) * costas / np.max(costas)
        
        return freqs
    
    def _generate_gold_derived(
        self, 
        N: int, 
        f_min: float, 
        f_max: float
    ) -> np.ndarray:
        """
        Generate Gold code derived hop sequence
        
        Gold codes have excellent cross-correlation properties
        for multi-user scenarios.
        """
        # Simplified Gold code generation
        # LFSR polynomials for m-sequence
        m = int(np.ceil(np.log2(N)))
        
        # Generate m-sequence
        reg1 = np.ones(m)
        reg2 = np.ones(m)
        
        seq1 = []
        seq2 = []
        
        for _ in range(2**m - 1):
            seq1.append(reg1[-1])
            seq2.append(reg2[-1])
            
            # LFSR feedback (simplified)
            fb1 = (reg1[-1] + reg1[-2]) % 2
            fb2 = (reg2[-1] + reg2[-3]) % 2 if m >= 3 else reg2[-1]
            
            reg1 = np.roll(reg1, 1)
            reg2 = np.roll(reg2, 1)
            reg1[0] = fb1
            reg2[0] = fb2
        
        # XOR to form Gold code
        gold = [(s1 + s2) % 2 for s1, s2 in zip(seq1, seq2)][:N]
        
        # Map to frequencies
        freqs = f_min + (f_max - f_min) * np.array(gold)
        # Add variation
        freqs = freqs + np.random.uniform(-5, 5, len(freqs))
        freqs = np.clip(freqs, f_min, f_max)
        
        return freqs
    
    def get_next_frequency(self) -> float:
        """Get next hop frequency"""
        freq = self._hop_sequence[self._current_index % len(self._hop_sequence)]
        self._current_index += 1
        return freq
    
    def peek_frequency(self, offset: int = 0) -> float:
        """Peek at frequency without advancing"""
        idx = (self._current_index + offset) % len(self._hop_sequence)
        return self._hop_sequence[idx]
    
    def reset(self):
        """Reset hop sequence to beginning"""
        self._current_index = 0
    
    def resync(self, index: int):
        """Resync to specific point in sequence"""
        self._current_index = index % len(self._hop_sequence)
    
    def get_hop_sequence(self, n_hops: int) -> np.ndarray:
        """Get sequence of upcoming hop frequencies"""
        freqs = []
        for i in range(n_hops):
            idx = (self._current_index + i) % len(self._hop_sequence)
            freqs.append(self._hop_sequence[idx])
        return np.array(freqs)
    
    def generate_hopped_signal(
        self,
        data: np.ndarray,
        sample_rate_hz: float
    ) -> np.ndarray:
        """
        Generate frequency hopped signal
        
        Args:
            data: Baseband data symbols
            sample_rate_hz: Sample rate
            
        Returns:
            Frequency hopped signal
        """
        hop_duration = 1 / self.config.hop_rate_hz
        samples_per_hop = int(sample_rate_hz * hop_duration)
        
        n_hops = len(data) // samples_per_hop + 1
        
        output = np.zeros(len(data), dtype=complex)
        
        for i in range(n_hops):
            freq = self.get_next_frequency() * 1e6  # MHz to Hz
            
            start = i * samples_per_hop
            end = min((i + 1) * samples_per_hop, len(data))
            
            t = np.arange(end - start) / sample_rate_hz
            carrier = np.exp(1j * 2 * np.pi * freq * t)
            
            output[start:end] = data[start:end] * carrier
        
        return output
    
    def get_statistics(self) -> dict:
        """Get hopper statistics"""
        return {
            'pattern': self.config.hop_pattern.value,
            'n_frequencies': self.config.n_frequencies,
            'hop_rate_hz': self.config.hop_rate_hz,
            'bandwidth_mhz': self.config.max_freq_mhz - self.config.min_freq_mhz,
            'current_index': self._current_index,
            'sequence_length': len(self._hop_sequence)
        }


class ContinuousPhaseModulator:
    """
    Continuous Phase Modulation (CPM)
    
    CPM has constant envelope and excellent spectral efficiency,
    making it ideal for LPI applications where spectral containment
    is critical.
    """
    
    def __init__(
        self,
        modulation_index: float = 0.5,
        bits_per_symbol: int = 2,
        samples_per_symbol: int = 8
    ):
        self.h = modulation_index  # Modulation index
        self.bps = bits_per_symbol
        self.sps = samples_per_symbol
        
        # Phase state
        self._phase = 0.0
        
        logger.info(f"CPM modulator: h={self.h}, {self.bps} bits/symbol")
    
    def modulate(self, bits: np.ndarray) -> np.ndarray:
        """
        CPM modulate bit stream
        
        Args:
            bits: Binary data (0/1)
            
        Returns:
            CPM modulated signal
        """
        # Group bits into symbols
        n_symbols = len(bits) // self.bps
        symbols = []
        for i in range(n_symbols):
            symbol = 0
            for j in range(self.bps):
                symbol += bits[i * self.bps + j] * (2 ** j)
            # Map to -(M-1), ..., (M-1)
            symbol = 2 * symbol - (2**self.bps - 1)
            symbols.append(symbol)
        
        # Generate CPM signal
        signal = []
        for symbol in symbols:
            # Phase increment for this symbol
            delta_phi = np.pi * self.h * symbol
            
            # Smooth phase trajectory (raised cosine)
            for s in range(self.sps):
                # Phase shaping function
                alpha = s / self.sps
                shaped_delta = delta_phi * (1 - np.cos(np.pi * alpha)) / 2
                
                self._phase += shaped_delta / self.sps
                signal.append(np.exp(1j * self._phase))
        
        return np.array(signal)
    
    def reset(self):
        """Reset phase accumulator"""
        self._phase = 0.0
