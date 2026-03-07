"""
QEMWS AI Module
===============

Artificial Intelligence for threat analysis and engagement coordination.

Modules:
- defensenet_ai: Formation detection and engagement AI
"""

from .defensenet_ai import (
    DefenseNetAI,
    FormationType,
    FormationIntent,
    ThreatLevel,
    TrainingScenario,
    FORMATION_DATABASE,
    generate_training_data
)

__all__ = [
    'DefenseNetAI',
    'FormationType',
    'FormationIntent',
    'ThreatLevel',
    'TrainingScenario',
    'FORMATION_DATABASE',
    'generate_training_data'
]
