"""
QEMWS Tracking Subsystem
Multi-target tracking for defense applications

This subsystem implements:
- Kalman filter tracking (KF, EKF, UKF)
- Multi-target tracking (MTT) with GNN/JPDA
- Multi-sensor track fusion
- Threat assessment and classification
"""

from .kalman import KalmanFilter, ExtendedKalmanFilter, UnscentedKalmanFilter
from .multi_target import MultiTargetTracker, Track, TrackState, MTTConfig
from .track_fusion import TrackFusion, FusedTrack, FusionConfig
from .threat import (
    ThreatAssessment, ThreatInfo, ThreatLevel,
    ThreatCategory, ThreatDatabase, ThreatSignature
)
from .tracking_core import TrackingEngine, TrackingConfig

__all__ = [
    # Kalman filters
    'KalmanFilter',
    'ExtendedKalmanFilter', 
    'UnscentedKalmanFilter',
    # Multi-target tracking
    'MultiTargetTracker',
    'Track',
    'TrackState',
    'MTTConfig',
    # Track fusion
    'TrackFusion',
    'FusedTrack',
    'FusionConfig',
    # Threat assessment
    'ThreatAssessment',
    'ThreatInfo',
    'ThreatLevel',
    'ThreatCategory',
    'ThreatDatabase',
    'ThreatSignature',
    # Core engine
    'TrackingEngine',
    'TrackingConfig'
]
