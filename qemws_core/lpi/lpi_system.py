"""
LPI Subsystem Core Controller
Integrates all LPI waveform components

This module coordinates:
- LPI Waveform Generation
- Phase Modulation
- Frequency Hopping
- Stealth Analysis
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
import logging

from .waveform import LPIWaveformGenerator, LPIParameters, WaveformType, Waveform
from .modulation import PhaseModulator, FrequencyHopper, ModulationConfig, PhaseCodeFamily
from .stealth import StealthCharacteristics, StealthAnalysisResult, ThreatClass

logger = logging.getLogger("QEMWS.LPI")


@dataclass
class LPISystemConfig:
    """LPI system configuration"""
    # Waveform
    waveform_type: WaveformType = WaveformType.HYBRID
    time_bandwidth_product: int = 10000
    
    # Power
    peak_power_watts: float = 2.0
    average_power_watts: float = 0.5
    
    # Hopping
    hop_rate_hz: float = 500
    hop_bandwidth_mhz: float = 100
    
    # Phase coding
    code_family: PhaseCodeFamily = PhaseCodeFamily.P4
    code_length: int = 1024
    
    # Stealth targets
    target_detection_prob: float = 0.01
    primary_threat: ThreatClass = ThreatClass.S_500


class LPISubsystem:
    """
    Low Probability of Intercept Subsystem
    
    Generates stealth waveforms that make QEMWS extremely
    difficult to detect by adversary ESM systems.
    
    Key capabilities:
    1. Spread spectrum waveforms (10,000 TBP)
    2. Frequency hopping (100-1000 hops/sec)
    3. Phase-coded pulses (P4 polyphase)
    4. Adaptive power control
    5. Real-time stealth analysis
    
    Target: < 0.01 detection probability vs S-500 class
    """
    
    def __init__(
        self,
        config: Optional[LPISystemConfig] = None,
        system_config: Optional[dict] = None
    ):
        self.config = config or LPISystemConfig()
        self.system_config = system_config or {}
        
        # Load from system config
        if system_config and 'transmitter' in system_config:
            tx = system_config['transmitter']
            self.config.peak_power_watts = tx.get('peak_power_watts', 2.0)
            
            lpi_config = tx.get('lpi_controller', {})
            if lpi_config:
                self.config.time_bandwidth_product = lpi_config.get('time_bandwidth_product', 10000)
                hop_rate = lpi_config.get('hop_rate_hz', [100, 1000])
                if isinstance(hop_rate, list):
                    self.config.hop_rate_hz = hop_rate[1]
        
        # Initialize components
        self._waveform_generator = LPIWaveformGenerator(
            params=LPIParameters(
                waveform_type=self.config.waveform_type,
                time_bandwidth_product=self.config.time_bandwidth_product,
                peak_power_watts=self.config.peak_power_watts,
                hop_rate_hz=self.config.hop_rate_hz,
                hop_bandwidth_mhz=self.config.hop_bandwidth_mhz
            ),
            config=system_config
        )
        
        self._phase_modulator = PhaseModulator(
            config=ModulationConfig(
                phase_code_family=self.config.code_family,
                code_length=self.config.code_length
            )
        )
        
        self._frequency_hopper = FrequencyHopper(
            config=ModulationConfig(
                n_frequencies=100,
                hop_rate_hz=self.config.hop_rate_hz,
                min_freq_mhz=0,
                max_freq_mhz=self.config.hop_bandwidth_mhz
            )
        )
        
        self._stealth_analyzer = StealthCharacteristics(
            transmit_power_watts=self.config.peak_power_watts,
            time_bandwidth_product=self.config.time_bandwidth_product,
            config=system_config
        )
        
        # State
        self._active = False
        self._adaptive_power_enabled = True
        self._current_power = self.config.peak_power_watts
        
        # Statistics
        self._total_pulses = 0
        self._stealth_checks = 0
        
        logger.info(f"LPI subsystem initialized: TBP={self.config.time_bandwidth_product}")
    
    def initialize(self) -> bool:
        """Initialize LPI subsystem"""
        logger.info("Initializing LPI subsystem...")
        
        # Initialize waveform generator
        self._waveform_generator.initialize()
        
        # Initialize stealth analyzer
        self._stealth_analyzer = StealthCharacteristics(
            transmit_power_watts=self._current_power,
            time_bandwidth_product=self.config.time_bandwidth_product,
            config=self.system_config
        )
        
        self._active = True
        logger.info("LPI subsystem initialized")
        return True
    
    def calibrate(self) -> bool:
        """Calibrate LPI subsystem"""
        logger.info("Calibrating LPI subsystem...")
        
        # Calibrate waveform generator
        self._waveform_generator.calibrate()
        
        # Verify phase code properties
        props = self._phase_modulator.get_code_properties()
        logger.info(f"Phase code PSL: {props['peak_sidelobe_level_db']:.1f} dB")
        
        # Verify stealth vs primary threat
        result = self._stealth_analyzer.analyze_against_threat(
            self.config.primary_threat
        )
        logger.info(f"Detection prob vs {self.config.primary_threat.value}: {result.detection_probability:.4f}")
        
        if result.detection_probability > self.config.target_detection_prob:
            logger.warning("Detection probability exceeds target!")
            logger.warning(result.assessment)
        
        logger.info("LPI calibration complete")
        return True
    
    def activate(self, range_m: float = 25000, threat: Optional[ThreatClass] = None):
        """
        Activate LPI waveforms
        
        Args:
            range_m: Target/threat range in meters
            threat: Override threat model
        """
        if not self._active:
            self.initialize()
        
        threat = threat or self.config.primary_threat
        
        # Adaptive power control
        if self._adaptive_power_enabled:
            range_km = range_m / 1000
            safe_power = self._stealth_analyzer.calculate_safe_power(
                threat, range_km, self.config.target_detection_prob
            )
            self._current_power = min(safe_power, self.config.peak_power_watts)
            logger.info(f"Adaptive power: {self._current_power:.3f}W for {range_km:.1f}km")
        
        # Activate waveform generator
        self._waveform_generator.activate(range_m)
        
        logger.info(f"LPI activated: range={range_m/1000:.1f}km, threat={threat.value}")
    
    def generate_waveform(self) -> Waveform:
        """
        Generate LPI waveform
        
        Returns:
            Waveform object with stealth waveform
        """
        # Generate base waveform
        waveform = self._waveform_generator.generate_pulse()
        
        self._total_pulses += 1
        
        return waveform
    
    def generate_burst(self, n_pulses: int) -> List[Waveform]:
        """Generate burst of LPI pulses"""
        return [self.generate_waveform() for _ in range(n_pulses)]
    
    def process_echo(self, echo: np.ndarray) -> np.ndarray:
        """
        Process received echo using matched filter
        
        Args:
            echo: Received signal
            
        Returns:
            Pulse-compressed signal
        """
        # Demodulate (remove phase coding)
        demodulated = self._phase_modulator.demodulate(echo)
        
        # Pulse compression
        compressed = self._phase_modulator.pulse_compress(demodulated)
        
        return compressed
    
    def check_stealth(
        self,
        range_km: float = 50,
        threat: Optional[ThreatClass] = None
    ) -> StealthAnalysisResult:
        """
        Check current stealth status
        
        Args:
            range_km: Range to threat
            threat: Threat to check against
            
        Returns:
            Stealth analysis result
        """
        threat = threat or self.config.primary_threat
        
        result = self._stealth_analyzer.analyze_against_threat(
            threat, range_km
        )
        
        self._stealth_checks += 1
        
        return result
    
    def check_all_threats(self, range_km: float = 50) -> Dict[ThreatClass, StealthAnalysisResult]:
        """Check stealth against all known threats"""
        return self._stealth_analyzer.analyze_all_threats(range_km)
    
    def get_stealth_report(
        self,
        threat: Optional[ThreatClass] = None,
        range_km: float = 50
    ) -> str:
        """Get human-readable stealth report"""
        threat = threat or self.config.primary_threat
        return self._stealth_analyzer.get_report(threat, range_km)
    
    def set_adaptive_power(self, enabled: bool):
        """Enable/disable adaptive power control"""
        self._adaptive_power_enabled = enabled
        logger.info(f"Adaptive power control: {'enabled' if enabled else 'disabled'}")
    
    def set_power(self, power_watts: float):
        """Manually set transmit power"""
        self._current_power = min(power_watts, self.config.peak_power_watts)
        self._waveform_generator.params.peak_power_watts = self._current_power
        logger.info(f"Power set to {self._current_power:.3f}W")
    
    def set_waveform_type(self, waveform_type: WaveformType):
        """Change waveform type"""
        self._waveform_generator.params.waveform_type = waveform_type
        logger.info(f"Waveform type: {waveform_type.value}")
    
    def set_phase_code(self, family: PhaseCodeFamily):
        """Change phase code family"""
        self._phase_modulator.regenerate(family)
        logger.info(f"Phase code: {family.value}")
    
    def optimize_for_threat(
        self,
        threat: ThreatClass,
        range_km: float
    ) -> dict:
        """
        Optimize waveform for specific threat scenario
        
        Returns recommendations for improved stealth
        """
        return self._stealth_analyzer.optimize_waveform(
            threat, range_km
        )
    
    def get_ambiguity_function(
        self,
        n_delay: int = 101,
        n_doppler: int = 101
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Get waveform ambiguity function
        
        Returns:
            tau: Delay axis
            nu: Doppler axis
            chi: Ambiguity function
        """
        return self._phase_modulator.get_ambiguity_function(n_delay, n_doppler)
    
    def stop(self):
        """Stop LPI subsystem"""
        self._waveform_generator.stop()
        self._active = False
        logger.info("LPI subsystem stopped")
    
    def is_ready(self) -> bool:
        """Check if subsystem is ready"""
        return self._active and self._waveform_generator.is_ready()
    
    def get_status(self) -> dict:
        """Get subsystem status"""
        return {
            'active': self._active,
            'current_power_watts': self._current_power,
            'adaptive_power_enabled': self._adaptive_power_enabled,
            'waveform_type': self.config.waveform_type.value,
            'time_bandwidth_product': self.config.time_bandwidth_product,
            'hop_rate_hz': self.config.hop_rate_hz,
            'phase_code_family': self.config.code_family.value,
            'total_pulses': self._total_pulses,
            'stealth_checks': self._stealth_checks
        }
    
    def get_statistics(self) -> dict:
        """Get comprehensive statistics"""
        waveform_stats = self._waveform_generator.get_statistics()
        hopper_stats = self._frequency_hopper.get_statistics()
        code_props = self._phase_modulator.get_code_properties()
        stealth_stats = self._stealth_analyzer.get_statistics()
        
        return {
            'subsystem': self.get_status(),
            'waveform': waveform_stats,
            'hopper': hopper_stats,
            'phase_code': code_props,
            'stealth': stealth_stats
        }
    
    def shutdown(self):
        """Shutdown LPI subsystem"""
        self.stop()
        self._waveform_generator.shutdown()
        logger.info("LPI subsystem shutdown complete")
