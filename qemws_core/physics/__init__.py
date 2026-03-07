"""
QEMWS Physics Module
====================

Scientific foundations for quantum-enhanced detection.

Modules:
- underwater_physics: Photon behavior in water (Beer-Lambert law)
"""

from .underwater_physics import (
    UnderwaterPhotonPhysics,
    UnderwaterBorderSecurity,
    UnderwaterQEMWSConfig,
    WaterType,
    WATER_PROPERTIES
)

__all__ = [
    'UnderwaterPhotonPhysics',
    'UnderwaterBorderSecurity',
    'UnderwaterQEMWSConfig',
    'WaterType',
    'WATER_PROPERTIES'
]
