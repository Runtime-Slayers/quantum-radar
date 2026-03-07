"""
QEMWS Advanced Detection Module
===============================

Advanced threat detection for next-generation platforms.

Modules:
- gen6_fighter_detection: 6th/7th generation fighter detection
"""

from .gen6_fighter_detection import (
    Gen6FighterDetector,
    Gen6AircraftSignature,
    FighterGeneration,
    StealthSignatureType,
    Gen6Capability,
    GEN_6_AIRCRAFT_DATABASE
)

__all__ = [
    'Gen6FighterDetector',
    'Gen6AircraftSignature',
    'FighterGeneration',
    'StealthSignatureType',
    'Gen6Capability',
    'GEN_6_AIRCRAFT_DATABASE'
]
