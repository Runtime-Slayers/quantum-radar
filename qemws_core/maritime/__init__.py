"""
QEMWS Maritime Domain Module
Underwater and Surface Detection System
"""

from .maritime_system import (
    # Main system
    MaritimeQEMWS,
    
    # Platforms
    MaritimePlatform,
    MaritimeEnvironment,
    
    # Threat types
    UnderwaterThreatType,
    SurfaceThreatType,
    ThreatPriority,
    
    # Detectors
    TorpedoDetector,
    SubmarineTracker,
    CoastalDefenseSystem,
    UnderwaterPhotonEmitter,
    
    # Data classes
    TorpedoTrack,
    SubmarineTrack,
    CoastalAlert,
    UnderwaterShapeProfile,
)

__all__ = [
    'MaritimeQEMWS',
    'MaritimePlatform',
    'MaritimeEnvironment',
    'UnderwaterThreatType',
    'SurfaceThreatType',
    'ThreatPriority',
    'TorpedoDetector',
    'SubmarineTracker',
    'CoastalDefenseSystem',
    'UnderwaterPhotonEmitter',
    'TorpedoTrack',
    'SubmarineTrack',
    'CoastalAlert',
    'UnderwaterShapeProfile',
]
