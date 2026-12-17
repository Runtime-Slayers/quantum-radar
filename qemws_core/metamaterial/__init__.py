"""
QEMWS Metamaterial Antenna Subsystem
Adaptive beam steering and stealth coatings

Provides:
- Electronic beam steering (±60°)
- Metamaterial perfect absorbers for stealth
- Dual-band operation (910nm/1550nm)
- Ultra-low sidelobe design (-40dB)
"""

from .beam_steering import BeamSteeringController
from .phased_array import PhasedArrayAntenna
from .absorber import MetamaterialAbsorber
from .metamaterial_system import MetamaterialAntennaSystem

PhasedArrayController = PhasedArrayAntenna

__all__ = [
    'BeamSteeringController',
    'PhasedArrayAntenna',
    'PhasedArrayController',
    'MetamaterialAbsorber',
    'MetamaterialAntennaSystem'
]
