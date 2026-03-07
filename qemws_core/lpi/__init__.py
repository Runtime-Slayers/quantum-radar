"""
QEMWS LPI (Low Probability of Intercept) Subsystem
Stealth waveforms for undetectable operation

Implements:
- Pseudo-random phase modulation
- Frequency hopping
- Power management
- Time-bandwidth product optimization
"""

from .waveform import LPIWaveformGenerator
from .modulation import PhaseModulator, FrequencyHopper
from .stealth import StealthCharacteristics
from .lpi_system import LPISubsystem

# Aliases for backwards compatibility
LPISystem = LPISubsystem
FrequencyHopping = FrequencyHopper
PhaseCoding = PhaseModulator
StealthAnalyzer = StealthCharacteristics

__all__ = [
    'LPIWaveformGenerator',
    'PhaseModulator',
    'FrequencyHopper',
    'StealthCharacteristics',
    'LPISubsystem',
    # Aliases
    'LPISystem',
    'FrequencyHopping',
    'PhaseCoding',
    'StealthAnalyzer'
]
