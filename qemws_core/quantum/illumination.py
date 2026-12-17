"""
Quantum Illumination Protocol Module

Implements Gaussian Two-Mode Squeezed Vacuum (TMSV) quantum illumination
for target detection in high thermal background noise (N_B >> 1).
"""

import numpy as np
from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class IlluminationConfig:
    """Configuration for TMSV quantum illumination."""
    signal_photons_per_mode: float = 0.01
    thermal_noise_photons: float = 625.0  # X-band 10 GHz at 300 K
    transmissivity: float = 0.1
    purity_threshold: float = 0.85


class QuantumIllumination:
    """
    TMSV Quantum Illumination Protocol (Tan et al. / Lloyd / QEMWS).
    Computes Quantum Chernoff Bound, effective SNR gain (+6.02 dB),
    and Lindblad target-boundary collapse purity metrics.
    """

    def __init__(self, config: Optional[IlluminationConfig] = None):
        self.config = config or IlluminationConfig()

    def chernoff_exponent_quantum(
        self,
        ns: Optional[float] = None,
        nb: Optional[float] = None,
        kappa: Optional[float] = None,
    ) -> float:
        """Quantum illumination error exponent xi_QCB ~= kappa * N_S / N_B."""
        ns = self.config.signal_photons_per_mode if ns is None else ns
        nb = self.config.thermal_noise_photons if nb is None else nb
        kappa = self.config.transmissivity if kappa is None else kappa
        return float((kappa * ns) / max(nb, 1e-12))

    def chernoff_exponent_classical(
        self,
        ns: Optional[float] = None,
        nb: Optional[float] = None,
        kappa: Optional[float] = None,
    ) -> float:
        """Classical coherent-state error exponent xi_class ~= kappa * N_S / (4 * N_B)."""
        return 0.25 * self.chernoff_exponent_quantum(ns, nb, kappa)

    def snr_advantage_db(self) -> float:
        """Theoretical SNR advantage in dB (10 * log10(4) ~= 6.02 dB)."""
        return float(10.0 * np.log10(4.0))

    def evaluate_hypothesis(self, purity: float) -> Dict[str, object]:
        """Classify free-space (H0) vs target-induced collapse (H1)."""
        target_present = purity < self.config.purity_threshold
        return {
            'purity': float(purity),
            'threshold': self.config.purity_threshold,
            'hypothesis': 'H1_TARGET' if target_present else 'H0_FREE_SPACE',
            'target_present': bool(target_present),
            'snr_gain_db': self.snr_advantage_db(),
        }
