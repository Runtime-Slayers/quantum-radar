"""
QEMWS Integration Module
Connects all QEMWS subsystems for unified operation

Key Integrations:
- Shape-Threat Pipeline: Shape data → DefenseNet AI → Intercept Commands
- Hypersonic Tracking: Specialized plasma-penetrating tracking
- Sensor Fusion: All QEMWS sensors unified

The core QEMWS principle: 
    "See the SHAPE, Not the Blip"
"""

from .shape_threat_pipeline import (
    ShapeThreatPipeline,
    ShapeAnalyzer,
    RoleClassifier,
    ShapeData,
    ThreatAnalysis,
    InterceptCommand,
    AircraftType,
    ThreatRole,
    ThreatPriority,
    create_pipeline
)

__all__ = [
    # Main pipeline
    'ShapeThreatPipeline',
    'create_pipeline',
    
    # Analyzers
    'ShapeAnalyzer',
    'RoleClassifier',
    
    # Data classes
    'ShapeData',
    'ThreatAnalysis',
    'InterceptCommand',
    
    # Enums
    'AircraftType',
    'ThreatRole',
    'ThreatPriority',
]
