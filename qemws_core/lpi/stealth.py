"""
Stealth Characteristics Analysis
Detection probability and intercept analysis for QEMWS

Provides tools for analyzing LPI performance against various
adversary Electronic Support Measures (ESM) systems.

Target: < 0.01 detection probability by S-500 class systems

Reference:
Gubbi, M. R., et al. (2022). "Analysis and simulation of low probability 
of intercept radar system." IEEE Transactions, 1-8.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.LPI.Stealth")


class ThreatClass(Enum):
    """Adversary ESM threat classes"""
    S_300 = "s-300"  # Legacy Russian system
    S_400 = "s-400"  # Modern Russian system
    S_500 = "s-500"  # Advanced Russian system (primary threat)
    HQ_9 = "hq-9"    # Chinese system
    PATRIOT = "patriot"  # US system
    GENERIC = "generic"


@dataclass
class ThreatParameters:
    """Adversary ESM system parameters"""
    name: str
    sensitivity_dbm: float  # Receiver sensitivity
    bandwidth_mhz: float    # Instantaneous bandwidth
    reaction_time_ms: float  # Time to classify signal
    direction_finding_accuracy_deg: float
    max_range_km: float


# Known threat database
THREAT_DATABASE: Dict[ThreatClass, ThreatParameters] = {
    ThreatClass.S_300: ThreatParameters(
        name="S-300 Acquisition Radar",
        sensitivity_dbm=-75,
        bandwidth_mhz=500,
        reaction_time_ms=500,
        direction_finding_accuracy_deg=2.0,
        max_range_km=200
    ),
    ThreatClass.S_400: ThreatParameters(
        name="S-400 91N6E Radar",
        sensitivity_dbm=-80,
        bandwidth_mhz=1000,
        reaction_time_ms=200,
        direction_finding_accuracy_deg=0.5,
        max_range_km=400
    ),
    ThreatClass.S_500: ThreatParameters(
        name="S-500 Prometey",
        sensitivity_dbm=-90,
        bandwidth_mhz=2000,
        reaction_time_ms=100,
        direction_finding_accuracy_deg=0.3,
        max_range_km=600
    ),
    ThreatClass.HQ_9: ThreatParameters(
        name="HQ-9 Fire Control",
        sensitivity_dbm=-78,
        bandwidth_mhz=800,
        reaction_time_ms=300,
        direction_finding_accuracy_deg=1.0,
        max_range_km=250
    ),
    ThreatClass.PATRIOT: ThreatParameters(
        name="AN/MPQ-65 Radar",
        sensitivity_dbm=-82,
        bandwidth_mhz=900,
        reaction_time_ms=150,
        direction_finding_accuracy_deg=0.4,
        max_range_km=300
    ),
    ThreatClass.GENERIC: ThreatParameters(
        name="Generic ESM",
        sensitivity_dbm=-70,
        bandwidth_mhz=2000,
        reaction_time_ms=1000,
        direction_finding_accuracy_deg=5.0,
        max_range_km=100
    )
}


@dataclass
class StealthAnalysisResult:
    """Result of stealth analysis"""
    detection_probability: float
    intercept_probability: float
    track_probability: float
    time_to_detection_sec: float
    esm_snr_db: float
    processing_gain_db: float
    margin_db: float
    assessment: str


class StealthCharacteristics:
    """
    Stealth Analysis for QEMWS
    
    Analyzes the low probability of intercept characteristics
    of QEMWS against various adversary ESM systems.
    
    Key features:
    1. Processing gain from spread spectrum
    2. Low power operation
    3. Quantum noise exploitation
    4. Waveform diversity
    """
    
    def __init__(
        self,
        transmit_power_watts: float = 2.0,
        time_bandwidth_product: int = 10000,
        carrier_freq_hz: float = 3.3e14,  # 910nm optical
        config: Optional[dict] = None
    ):
        self.tx_power = transmit_power_watts
        self.tbp = time_bandwidth_product
        self.freq = carrier_freq_hz
        self.config = config or {}
        
        # Load from config
        if config and 'transmitter' in config:
            tx = config['transmitter']
            self.tx_power = tx.get('peak_power_watts', 2.0)
            lpi = tx.get('lpi_controller', {})
            self.tbp = lpi.get('time_bandwidth_product', 10000)
        
        # Wavelength
        self.wavelength = 3e8 / self.freq
        
        # Statistics
        self._analyses_performed = 0
        
        logger.info(f"Stealth analyzer initialized: TBP={self.tbp}, P_tx={self.tx_power}W")
    
    def analyze_against_threat(
        self,
        threat: ThreatClass,
        range_km: float = 50,
        dwell_time_sec: float = 1.0,
        n_pulses: int = 100
    ) -> StealthAnalysisResult:
        """
        Analyze QEMWS stealth against specific threat
        
        Args:
            threat: Threat class to analyze against
            range_km: Range to threat ESM in km
            dwell_time_sec: Time QEMWS dwells on target
            n_pulses: Number of pulses transmitted
            
        Returns:
            StealthAnalysisResult with detailed analysis
        """
        threat_params = THREAT_DATABASE[threat]
        
        # Calculate link budget
        
        # Transmit power (dBm)
        p_tx_dbm = 10 * np.log10(self.tx_power * 1000)
        
        # Free space path loss
        # For optical frequencies, this is very high
        fspl_db = 20 * np.log10(4 * np.pi * range_km * 1000 / self.wavelength)
        
        # Transmit antenna gain (QEMWS is low directivity toward ESM)
        # Assume ESM is not in main beam
        g_tx_db = -10  # Low gain toward ESM
        
        # ESM antenna gain
        g_rx_db = 30  # High gain ESM antenna
        
        # Received power at ESM
        p_rx_dbm = p_tx_dbm + g_tx_db + g_rx_db - fspl_db
        
        # Processing gain from spread spectrum
        # ESM doesn't know our code, so can't correlate
        processing_gain_db = 10 * np.log10(self.tbp)
        
        # Effective received power (after ESM processing)
        p_eff_dbm = p_rx_dbm - processing_gain_db
        
        # SNR at ESM
        esm_snr_db = p_eff_dbm - threat_params.sensitivity_dbm
        
        # Detection probability (modified Swerling model)
        p_d = self._calculate_detection_probability(
            esm_snr_db,
            n_pulses,
            dwell_time_sec,
            threat_params.reaction_time_ms / 1000
        )
        
        # Intercept probability (detection + classification)
        p_i = p_d * self._calculate_classification_probability(
            esm_snr_db,
            threat_params.bandwidth_mhz
        )
        
        # Track probability (intercept + sustained detection)
        p_t = p_i * self._calculate_track_probability(
            esm_snr_db,
            dwell_time_sec
        )
        
        # Time to detection
        if p_d > 0.001:
            t_detect = threat_params.reaction_time_ms / 1000 / p_d
        else:
            t_detect = float('inf')
        
        # Margin (how much below detection threshold)
        margin_db = threat_params.sensitivity_dbm - p_eff_dbm
        
        # Assessment
        if p_d < 0.01:
            assessment = "EXCELLENT - Meets LPI requirement"
        elif p_d < 0.05:
            assessment = "GOOD - Low detection risk"
        elif p_d < 0.1:
            assessment = "ACCEPTABLE - Moderate risk"
        else:
            assessment = "WARNING - Detection likely"
        
        self._analyses_performed += 1
        
        return StealthAnalysisResult(
            detection_probability=p_d,
            intercept_probability=p_i,
            track_probability=p_t,
            time_to_detection_sec=t_detect,
            esm_snr_db=esm_snr_db,
            processing_gain_db=processing_gain_db,
            margin_db=margin_db,
            assessment=assessment
        )
    
    def _calculate_detection_probability(
        self,
        snr_db: float,
        n_pulses: int,
        dwell_time: float,
        reaction_time: float
    ) -> float:
        """
        Calculate probability of detection by ESM
        
        Uses modified Swerling II model with integration
        """
        # Integration gain
        integration_gain_db = 5 * np.log10(n_pulses)
        
        # Effective SNR after integration
        snr_eff = snr_db + integration_gain_db
        
        # False alarm probability (typical ESM)
        p_fa = 1e-6
        
        # Detection threshold (Neyman-Pearson)
        threshold_db = 10 * np.log10(-np.log(p_fa))
        
        # Detection probability (Marcum Q-function approximation)
        x = snr_eff - threshold_db
        
        if x < -20:
            p_d = 0.001
        elif x < 0:
            p_d = 0.5 * np.exp(x / 4)
        elif x < 10:
            p_d = 0.5 + 0.05 * x
        else:
            p_d = 0.99
        
        # Time factor (ESM needs time to process)
        time_factor = min(1.0, dwell_time / reaction_time)
        
        return max(0.001, min(0.99, p_d * time_factor))
    
    def _calculate_classification_probability(
        self,
        snr_db: float,
        esm_bandwidth_mhz: float
    ) -> float:
        """
        Calculate probability ESM correctly classifies signal
        
        Even if detected, spread spectrum makes classification hard
        """
        # Bandwidth ratio (ESM vs our signal)
        # Our signal is spread over large bandwidth
        bw_ratio = esm_bandwidth_mhz / (self.tbp * 0.001)  # Assume 1 kHz symbol rate
        
        # Classification requires multiple samples
        if snr_db < 0:
            p_class = 0.1 * (1 + snr_db / 10)
        else:
            p_class = 0.1 + 0.05 * snr_db
        
        # Spread spectrum penalty
        p_class *= min(1.0, bw_ratio)
        
        return max(0.01, min(0.9, p_class))
    
    def _calculate_track_probability(
        self,
        snr_db: float,
        dwell_time: float
    ) -> float:
        """
        Calculate probability of establishing track
        
        Tracking requires sustained detection
        """
        # Track requires multiple detections
        n_required_detections = 3
        
        # Probability of n consecutive detections
        p_single = self._calculate_detection_probability(
            snr_db, 1, dwell_time / n_required_detections, 0.1
        )
        
        p_track = p_single ** n_required_detections
        
        return max(0.001, p_track)
    
    def analyze_all_threats(
        self,
        range_km: float = 50,
        dwell_time_sec: float = 1.0
    ) -> Dict[ThreatClass, StealthAnalysisResult]:
        """Analyze against all known threats"""
        results = {}
        for threat in ThreatClass:
            results[threat] = self.analyze_against_threat(
                threat, range_km, dwell_time_sec
            )
        return results
    
    def calculate_safe_power(
        self,
        threat: ThreatClass,
        range_km: float,
        target_p_d: float = 0.01
    ) -> float:
        """
        Calculate maximum safe transmit power
        
        Args:
            threat: Threat to evade
            range_km: Range to threat
            target_p_d: Target detection probability
            
        Returns:
            Maximum safe power in Watts
        """
        threat_params = THREAT_DATABASE[threat]
        
        # Work backwards from target detection probability
        # to find maximum allowable power
        
        # Target SNR for p_d = 0.01 is about -20 dB
        target_snr_db = -20
        
        # Required received power at ESM
        p_rx_required = threat_params.sensitivity_dbm + target_snr_db
        
        # Add processing gain (ESM can't correlate)
        processing_gain_db = 10 * np.log10(self.tbp)
        p_rx_required += processing_gain_db
        
        # Path loss
        fspl_db = 20 * np.log10(4 * np.pi * range_km * 1000 / self.wavelength)
        
        # Antenna gains
        g_tx_db = -10
        g_rx_db = 30
        
        # Required transmit power
        p_tx_dbm = p_rx_required - g_tx_db - g_rx_db + fspl_db
        
        # Convert to Watts
        p_tx_watts = 10 ** ((p_tx_dbm - 30) / 10)
        
        return max(0.001, min(100, p_tx_watts))
    
    def calculate_minimum_range(
        self,
        threat: ThreatClass,
        target_p_d: float = 0.01
    ) -> float:
        """
        Calculate minimum safe range to threat
        
        Args:
            threat: Threat to evade
            target_p_d: Target detection probability
            
        Returns:
            Minimum safe range in km
        """
        # Binary search for range where p_d = target
        low_km = 1.0
        high_km = 1000.0
        
        for _ in range(20):  # Convergence iterations
            mid_km = (low_km + high_km) / 2
            result = self.analyze_against_threat(threat, mid_km)
            
            if result.detection_probability > target_p_d:
                low_km = mid_km
            else:
                high_km = mid_km
        
        return (low_km + high_km) / 2
    
    def optimize_waveform(
        self,
        threat: ThreatClass,
        range_km: float,
        required_snr_db: float = 10
    ) -> dict:
        """
        Optimize waveform parameters for stealth
        
        Returns recommended waveform parameters
        """
        result = self.analyze_against_threat(threat, range_km)
        
        recommendations = {
            'current_p_d': result.detection_probability,
            'target_p_d': 0.01,
            'recommendations': []
        }
        
        if result.detection_probability > 0.01:
            # Need improvement
            
            # Increase time-bandwidth product
            required_tbp = self.tbp * (result.detection_probability / 0.01)
            recommendations['recommended_tbp'] = int(required_tbp)
            recommendations['recommendations'].append(
                f"Increase TBP from {self.tbp} to {int(required_tbp)}"
            )
            
            # Reduce power
            safe_power = self.calculate_safe_power(threat, range_km)
            if safe_power < self.tx_power:
                recommendations['recommended_power_watts'] = safe_power
                recommendations['recommendations'].append(
                    f"Reduce power from {self.tx_power}W to {safe_power:.3f}W"
                )
            
            # Increase range if possible
            min_range = self.calculate_minimum_range(threat)
            if min_range > range_km:
                recommendations['recommended_min_range_km'] = min_range
                recommendations['recommendations'].append(
                    f"Increase standoff range to {min_range:.1f}km"
                )
        else:
            recommendations['recommendations'].append(
                "Current configuration meets LPI requirements"
            )
        
        return recommendations
    
    def get_report(self, threat: ThreatClass, range_km: float = 50) -> str:
        """Generate human-readable stealth analysis report"""
        result = self.analyze_against_threat(threat, range_km)
        threat_params = THREAT_DATABASE[threat]
        
        report = f"""
========================================
QEMWS STEALTH ANALYSIS REPORT
========================================

Threat: {threat_params.name}
Range:  {range_km} km

QEMWS Parameters:
  - Transmit Power:       {self.tx_power} W
  - Time-Bandwidth:       {self.tbp}
  - Processing Gain:      {result.processing_gain_db:.1f} dB

Threat Parameters:
  - Sensitivity:          {threat_params.sensitivity_dbm} dBm
  - Bandwidth:            {threat_params.bandwidth_mhz} MHz
  - Reaction Time:        {threat_params.reaction_time_ms} ms

Analysis Results:
  - Detection Prob:       {result.detection_probability:.4f} ({result.detection_probability*100:.2f}%)
  - Intercept Prob:       {result.intercept_probability:.4f}
  - Track Prob:           {result.track_probability:.6f}
  - ESM SNR:              {result.esm_snr_db:.1f} dB
  - Margin:               {result.margin_db:.1f} dB
  - Time to Detection:    {result.time_to_detection_sec:.1f} sec

Assessment: {result.assessment}

Target: Detection probability < 0.01 (1%)
Status: {'PASS ✓' if result.detection_probability < 0.01 else 'FAIL ✗'}
========================================
"""
        return report
    
    def get_statistics(self) -> dict:
        """Get analyzer statistics"""
        return {
            'tx_power_watts': self.tx_power,
            'time_bandwidth_product': self.tbp,
            'carrier_freq_hz': self.freq,
            'wavelength_m': self.wavelength,
            'analyses_performed': self._analyses_performed
        }
