"""
DefenseNet Integration Module for QEMWS
=======================================
Integrates the DefenseNet AI threat detection and interception
algorithms with the QEMWS quantum radar system.

Components:
- GNN-based threat network detection
- Role classification (jammer, decoy, command, payload)
- Intercept sequence planning
- Coordination score computation
"""

from .intervention import InterceptSequence, DetailedInterventionPlan, InterventionPlanner
from .gnn_model import MultiDomainThreatGNN, ThreatNetworkOutput, ThreatNetworkLoss
from .threat_classifier import ThreatClassifier

__all__ = [
    'InterceptSequence',
    'DetailedInterventionPlan', 
    'InterventionPlanner',
    'MultiDomainThreatGNN',
    'ThreatNetworkOutput',
    'ThreatNetworkLoss',
    'ThreatClassifier'
]
