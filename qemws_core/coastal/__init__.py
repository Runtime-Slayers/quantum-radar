"""
QEMWS Coastal Defense Module
============================

Shore-based maritime defense systems.
"""

from .coastal_defense import (
    # Main System
    CoastalDefenseQEMWS,
    
    # Enums
    CoastalZone,
    MaritimeThreatClass,
    AlertLevel,
    
    # Data structures
    CoastalTarget,
    TorpedoAlert,
)

__all__ = [
    'CoastalDefenseQEMWS',
    'CoastalZone',
    'MaritimeThreatClass',
    'AlertLevel',
    'CoastalTarget',
    'TorpedoAlert',
]
