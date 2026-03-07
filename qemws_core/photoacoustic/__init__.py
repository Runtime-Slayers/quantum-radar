"""
Photoacoustic Imaging Subsystem
QEMWS Photoacoustic Engine

This subsystem implements acoustic-based imaging for material
composition analysis and 3D reconstruction of target internals.

Key capabilities:
- 192-element microphone array
- 1.5-6.0 MHz frequency sweep
- SVD-based absorption matrix recovery
- 3D volumetric reconstruction
"""

from .sensor_array import PhotoacousticArray, MicrophoneElement
from .transmission import TransmissionMatrix, SVDProcessor
from .reconstruction import PhotoacousticReconstructor, VolumeData
from .photoacoustic_core import PhotoacousticEngine

# Aliases for backwards compatibility
AcousticTransmission = TransmissionMatrix
ImageReconstructor = PhotoacousticReconstructor

__all__ = [
    'PhotoacousticArray',
    'MicrophoneElement',
    'TransmissionMatrix',
    'SVDProcessor',
    'PhotoacousticReconstructor',
    'VolumeData',
    'PhotoacousticEngine',
    # Aliases
    'AcousticTransmission',
    'ImageReconstructor'
]
