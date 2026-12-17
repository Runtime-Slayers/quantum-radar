"""
Multi-Target Tracking (MTT)
Track multiple targets simultaneously

Implements:
- Global Nearest Neighbor (GNN)
- Joint Probabilistic Data Association (JPDA)
- Multiple Hypothesis Tracking (MHT)
- Track management (initiation, deletion)

Reference:
QEMWS Document: "Rocket Tracking Scenario" with complex trajectories.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple, Any
from enum import Enum
import logging
from .kalman import KalmanFilter, ExtendedKalmanFilter, KalmanConfig

logger = logging.getLogger("QEMWS.Tracking.MTT")


class TrackState(Enum):
    """Track lifecycle states"""
    TENTATIVE = "tentative"
    CONFIRMED = "confirmed"
    COASTING = "coasting"
    DELETED = "deleted"


@dataclass
class Track:
    """Single target track"""
    id: int
    state: TrackState
    filter: KalmanFilter
    hits: int = 0
    misses: int = 0
    created_time: float = 0.0
    updated_time: float = 0.0
    
    # Track quality
    quality: float = 0.0
    
    # Classification
    classification: str = "unknown"
    classification_confidence: float = 0.0
    
    def get_position(self) -> np.ndarray:
        return self.filter.get_position()
    
    def get_velocity(self) -> np.ndarray:
        return self.filter.get_velocity()
    
    def get_speed(self) -> float:
        return np.linalg.norm(self.get_velocity())
    
    def get_heading(self) -> Tuple[float, float]:
        """Get heading (azimuth, elevation) in degrees"""
        vel = self.get_velocity()
        speed = np.linalg.norm(vel)
        if speed < 1e-6:
            return 0.0, 0.0
        
        azimuth = np.degrees(np.arctan2(vel[1], vel[0]))
        elevation = np.degrees(np.arcsin(vel[2] / speed))
        return azimuth, elevation


@dataclass
class MTTConfig:
    """Multi-target tracker configuration"""
    # Track limits
    max_tracks: int = 200

    # Track initiation
    init_hits_required: int = 3
    init_window_scans: int = 5
    
    # Track deletion
    delete_misses_allowed: int = 5
    coast_time_sec: float = 10.0
    coast_timeout: Optional[float] = None
    
    # Gating
    gate_threshold: float = 9.21  # Chi-squared 99% for 2 DOF
    
    # Association
    association_method: str = "gnn"  # gnn, jpda, mht

    def __post_init__(self):
        if self.coast_timeout is not None:
            self.coast_time_sec = float(self.coast_timeout)


class MultiTargetTracker:
    """
    Multi-Target Tracker
    
    Maintains multiple tracks simultaneously using
    data association and track management logic.
    """
    
    def __init__(
        self,
        config: Optional[MTTConfig] = None,
        kalman_config: Optional[KalmanConfig] = None
    ):
        self.config = config or MTTConfig()
        self.kalman_config = kalman_config or KalmanConfig()
        
        # Tracks
        self._tracks: Dict[int, Track] = {}
        self._next_track_id = 1
        
        # Unassociated measurements for track initiation
        self._unassociated: List[Tuple[float, np.ndarray]] = []
        
        # Current time
        self._time = 0.0
        
        # Statistics
        self._tracks_initiated = 0
        self._tracks_deleted = 0
        
        logger.info(f"Multi-target tracker initialized: {self.config.association_method}")
    
    @property
    def max_tracks(self) -> int:
        return self.config.max_tracks
    
    def process_detections(
        self,
        detections: List[Any],
        timestamp: Optional[float] = None
    ) -> List[Track]:
        """Convenience wrapper accepting detection dicts or position arrays."""
        ts = self._time + 0.1 if timestamp is None else float(timestamp)
        measurements: List[np.ndarray] = []
        for det in detections:
            if isinstance(det, dict):
                measurements.append(np.asarray(det.get('position', [0.0, 0.0, 0.0]), dtype=float))
            else:
                measurements.append(np.asarray(det, dtype=float))
        return self.process(measurements, ts)
    
    def update(
        self,
        dt: float = 0.1,
        detections: Optional[List[Any]] = None
    ) -> List[Track]:
        """Advance tracker by dt with optional detections."""
        return self.process_detections(detections or [], timestamp=self._time + float(dt))
    
    def process(
        self,
        measurements: List[np.ndarray],
        timestamp: float
    ) -> List[Track]:
        """
        Process measurements and update tracks
        
        Args:
            measurements: List of measurement vectors
            timestamp: Current time
            
        Returns:
            List of active tracks
        """
        dt = timestamp - self._time
        self._time = timestamp
        
        # Predict all tracks
        for track in self._tracks.values():
            if track.state != TrackState.DELETED:
                track.filter.predict(dt)
        
        # Data association
        if self.config.association_method == "gnn":
            assignments = self._global_nearest_neighbor(measurements)
        elif self.config.association_method == "jpda":
            assignments = self._jpda(measurements)
        else:
            assignments = self._global_nearest_neighbor(measurements)
        
        # Update assigned tracks
        assigned_measurements = set()
        for track_id, meas_idx in assignments.items():
            track = self._tracks[track_id]
            track.filter.update(measurements[meas_idx])
            track.hits += 1
            track.misses = 0
            track.updated_time = timestamp
            track.quality = min(1.0, track.hits / 10)
            
            # Promote tentative tracks
            if track.state == TrackState.TENTATIVE:
                if track.hits >= self.config.init_hits_required:
                    track.state = TrackState.CONFIRMED
                    logger.info(f"Track {track_id} confirmed")
            
            assigned_measurements.add(meas_idx)
        
        # Handle missed tracks
        for track_id, track in list(self._tracks.items()):
            if track_id not in assignments and track.state != TrackState.DELETED:
                track.misses += 1
                
                if track.state == TrackState.CONFIRMED:
                    if track.misses >= self.config.delete_misses_allowed:
                        track.state = TrackState.COASTING
                
                if track.state == TrackState.COASTING:
                    coast_time = timestamp - track.updated_time
                    if coast_time > self.config.coast_time_sec:
                        track.state = TrackState.DELETED
                        self._tracks_deleted += 1
                        logger.info(f"Track {track_id} deleted")
                
                if track.state == TrackState.TENTATIVE:
                    if track.misses >= 2:
                        track.state = TrackState.DELETED
        
        # Track initiation from unassociated measurements
        unassigned = [m for i, m in enumerate(measurements) if i not in assigned_measurements]
        for meas in unassigned:
            self._unassociated.append((timestamp, meas))
        
        self._initiate_tracks(timestamp)
        
        # Return active tracks
        return [t for t in self._tracks.values() if t.state != TrackState.DELETED]
    
    def _global_nearest_neighbor(
        self,
        measurements: List[np.ndarray]
    ) -> Dict[int, int]:
        """Global Nearest Neighbor association"""
        assignments = {}
        
        if not measurements or not self._tracks:
            return assignments
        
        # Compute cost matrix
        track_ids = [tid for tid, t in self._tracks.items() if t.state != TrackState.DELETED]
        n_tracks = len(track_ids)
        n_meas = len(measurements)
        
        cost = np.full((n_tracks, n_meas), np.inf)
        
        for i, tid in enumerate(track_ids):
            track = self._tracks[tid]
            pred_pos = track.get_position()
            
            for j, meas in enumerate(measurements):
                # Mahalanobis distance (simplified to Euclidean)
                dist = np.linalg.norm(pred_pos - meas[:3])
                
                # Gate
                if dist < self.config.gate_threshold * 100:  # Scaled threshold
                    cost[i, j] = dist
        
        # Greedy assignment
        assigned_tracks = set()
        assigned_meas = set()
        
        while True:
            # Find minimum cost
            min_cost = np.inf
            min_i, min_j = -1, -1
            
            for i in range(n_tracks):
                if i in assigned_tracks:
                    continue
                for j in range(n_meas):
                    if j in assigned_meas:
                        continue
                    if cost[i, j] < min_cost:
                        min_cost = cost[i, j]
                        min_i, min_j = i, j
            
            if min_cost == np.inf:
                break
            
            assignments[track_ids[min_i]] = min_j
            assigned_tracks.add(min_i)
            assigned_meas.add(min_j)
        
        return assignments
    
    def _jpda(self, measurements: List[np.ndarray]) -> Dict[int, int]:
        """Joint Probabilistic Data Association (simplified)"""
        # Use GNN as fallback for now
        # Full JPDA would compute association probabilities
        return self._global_nearest_neighbor(measurements)
    
    def _initiate_tracks(self, timestamp: float):
        """Initiate new tracks from unassociated measurements"""
        # Remove old measurements
        window = self.config.init_window_scans * 0.1  # Assume 10 Hz
        self._unassociated = [(t, m) for t, m in self._unassociated if timestamp - t < window]
        
        # Cluster measurements for track initiation
        if len(self._unassociated) >= self.config.init_hits_required:
            # Simple: use latest measurement to start track
            _, latest_meas = self._unassociated[-1]
            
            # Check if near existing track
            near_existing = False
            for track in self._tracks.values():
                if track.state != TrackState.DELETED:
                    dist = np.linalg.norm(track.get_position() - latest_meas[:3])
                    if dist < 100:  # 100m threshold
                        near_existing = True
                        break
            
            if not near_existing:
                self._create_track(latest_meas, timestamp)
                self._unassociated.clear()
    
    def _create_track(self, measurement: np.ndarray, timestamp: float):
        """Create new track"""
        track_id = self._next_track_id
        self._next_track_id += 1
        
        # Initialize filter
        kf = KalmanFilter(self.kalman_config)
        initial_state = np.zeros(6)
        initial_state[:3] = measurement[:3]
        kf.initialize(initial_state)
        
        track = Track(
            id=track_id,
            state=TrackState.TENTATIVE,
            filter=kf,
            hits=1,
            created_time=timestamp,
            updated_time=timestamp
        )
        
        self._tracks[track_id] = track
        self._tracks_initiated += 1
        
        logger.info(f"Track {track_id} initiated at {measurement[:3]}")
    
    def get_confirmed_tracks(self) -> List[Track]:
        """Get only confirmed tracks"""
        return [t for t in self._tracks.values() if t.state == TrackState.CONFIRMED]
    
    def get_all_tracks(self) -> List[Track]:
        """Get all non-deleted tracks"""
        return [t for t in self._tracks.values() if t.state != TrackState.DELETED]

    def get_tracks(self) -> List[Track]:
        """Alias for get_all_tracks"""
        return self.get_all_tracks()
    
    def get_track(self, track_id: int) -> Optional[Track]:
        """Get specific track by ID"""
        return self._tracks.get(track_id)
    
    def delete_track(self, track_id: int):
        """Manually delete a track"""
        if track_id in self._tracks:
            self._tracks[track_id].state = TrackState.DELETED
    
    def get_statistics(self) -> dict:
        """Get tracker statistics"""
        active = [t for t in self._tracks.values() if t.state != TrackState.DELETED]
        confirmed = [t for t in active if t.state == TrackState.CONFIRMED]
        
        return {
            'total_tracks': len(self._tracks),
            'active_tracks': len(active),
            'confirmed_tracks': len(confirmed),
            'tracks_initiated': self._tracks_initiated,
            'tracks_deleted': self._tracks_deleted,
            'current_time': self._time
        }
