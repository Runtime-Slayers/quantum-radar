"""
QEMWS Quantum Imaging Subsystem
Quantum imaging with undetected photons using SPDC (Spontaneous Parametric Down-Conversion)

This module implements the core quantum sensing capability:
- Entangled photon pair generation (Signal + Idler)
- Signal photon detection (local)
- Idler photon target illumination (remote, undetected)
- Quantum correlation for imaging
"""

from .spdc_source import SPDCSource, PhotonPair
from .quantum_camera import QuantumCamera
from .entanglement import EntanglementManager
from .distillation import QuantumDistillation
from .quantum_core import QuantumImagingCore
from .illumination import QuantumIllumination, IlluminationConfig

# Alias for backwards compatibility
EntanglementVerifier = EntanglementManager
DistillationProtocol = QuantumDistillation

__all__ = [
    'SPDCSource',
    'PhotonPair',
    'QuantumCamera', 
    'EntanglementManager',
    'EntanglementVerifier',  # Alias
    'QuantumDistillation',
    'DistillationProtocol',  # Alias
    'QuantumImagingCore',
    'QuantumIllumination',
    'IlluminationConfig',
]
