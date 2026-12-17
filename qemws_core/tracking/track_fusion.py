"""
Track Fusion
Multi-sensor track fusion for defense networks

Implements track-to-track fusion for combining tracks
from multiple QEMWS sensors or external systems.

Reference:
QEMWS Document: Network integration for defense systems
requires fusion of tracks from multiple sensors.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Tuple
import logging
from .multi_target import Track, TrackState

logger = logging.getLogger("QEMWS.Tracking.Fusion")


@dataclass
class FusedTrack:
    """Fused track from multiple sensors"""
    id: int
    position: np.ndarray
    velocity: np.ndarray
    covariance: np.ndarray
    contributing_tracks: List[int]
    contributing_sensors: List[str]
    fusion_quality: float
    timestamp: float


@dataclass
class FusionConfig:
    """Track fusion configuration"""
    position_gate_m: float = 500.0
    velocity_gate_m_s: float = 100.0
    fusion_method: str = "covariance_weighted"  # simple, covariance_weighted, federated
    min_contributors: int = 1


class TrackFusion:
    """
    Track Fusion Engine
    
    Combines tracks from multiple sensors for improved
    accuracy and coverage.
    
    Fusion methods:
    - Simple averaging
    - Covariance-weighted (optimal)
    - Federated (scalable)
    """
    
    def __init__(self, config: Optional[FusionConfig] = None):
        self.config = config or FusionConfig()
        
        # Sensor tracks
        self._sensor_tracks: Dict[str, List[Track]] = {}
        
        # Fused tracks
        self._fused_tracks: Dict[int, FusedTrack] = {}
        self._next_fused_id = 1
        
        # Track associations
        self._associations: Dict[int, List[Tuple[str, int]]] = {}
        
        # Statistics
        self._fusion_count = 0
        
        logger.info(f"Track fusion initialized: {self.config.fusion_method}")
    
    @property
    def fusion_method(self) -> str:
        return self.config.fusion_method
    
    def correlate_tracks(self, track_a: dict, track_b: dict) -> bool:
        """Check whether two track dicts satisfy position & velocity gating."""
        pos_a = np.asarray(track_a.get('position', [0, 0, 0]), dtype=float)
        pos_b = np.asarray(track_b.get('position', [0, 0, 0]), dtype=float)
        vel_a = np.asarray(track_a.get('velocity', [0, 0, 0]), dtype=float)
        vel_b = np.asarray(track_b.get('velocity', [0, 0, 0]), dtype=float)
        pos_dist = np.linalg.norm(pos_a - pos_b)
        vel_dist = np.linalg.norm(vel_a - vel_b)
        return bool(pos_dist < self.config.position_gate_m and vel_dist < self.config.velocity_gate_m_s)
    
    def fuse_tracks(self, tracks: List[dict]) -> Optional[dict]:
        """Covariance-weighted fusion of track dicts."""
        if not tracks:
            return None
        p_inv_sum = np.zeros((3, 3), dtype=float)
        weighted_pos = np.zeros(3, dtype=float)
        velocities = []
        for t in tracks:
            pos = np.asarray(t.get('position', [0, 0, 0]), dtype=float)[:3]
            cov = np.asarray(t.get('covariance', np.eye(3) * 100.0), dtype=float)[:3, :3]
            if 'velocity' in t:
                velocities.append(np.asarray(t['velocity'], dtype=float)[:3])
            try:
                p_inv = np.linalg.inv(cov)
            except np.linalg.LinAlgError:
                p_inv = np.eye(3) / 100.0
            p_inv_sum += p_inv
            weighted_pos += p_inv @ pos
        try:
            p_fused = np.linalg.inv(p_inv_sum)
            pos_fused = p_fused @ weighted_pos
        except np.linalg.LinAlgError:
            pos_fused = np.mean([np.asarray(t.get('position', [0, 0, 0]), dtype=float)[:3] for t in tracks], axis=0)
            p_fused = np.eye(3) * 100.0
        vel_fused = np.mean(velocities, axis=0) if velocities else np.zeros(3)
        return {
            'position': pos_fused,
            'velocity': vel_fused,
            'covariance': p_fused,
        }
    
    def update_sensor_tracks(
        self,
        sensor_id: str,
        tracks: List[Track]
    ):
        """
        Update tracks from a sensor
        
        Args:
            sensor_id: Unique sensor identifier
            tracks: List of tracks from sensor
        """
        self._sensor_tracks[sensor_id] = tracks
    
    def fuse(self, timestamp: float) -> List[FusedTrack]:
        """
        Perform track fusion
        
        Args:
            timestamp: Current time
            
        Returns:
            List of fused tracks
        """
        # Collect all tracks
        all_tracks = []
        for sensor_id, tracks in self._sensor_tracks.items():
            for track in tracks:
                if track.state == TrackState.CONFIRMED:
                    all_tracks.append((sensor_id, track))
        
        if not all_tracks:
            return list(self._fused_tracks.values())
        
        # Track-to-track association
        associations = self._associate_tracks(all_tracks)
        
        # Fuse associated tracks
        new_fused = []
        for group in associations:
            if len(group) >= self.config.min_contributors:
                fused = self._fuse_group(group, timestamp)
                new_fused.append(fused)
        
        # Update fused tracks
        self._fused_tracks = {f.id: f for f in new_fused}
        self._fusion_count += 1
        
        return new_fused
    
    def _associate_tracks(
        self,
        tracks: List[Tuple[str, Track]]
    ) -> List[List[Tuple[str, Track]]]:
        """Associate tracks from different sensors"""
        if not tracks:
            return []
        
        # Simple clustering by position
        assigned = set()
        groups = []
        
        for i, (sensor_i, track_i) in enumerate(tracks):
            if i in assigned:
                continue
            
            group = [(sensor_i, track_i)]
            assigned.add(i)
            
            pos_i = track_i.get_position()
            vel_i = track_i.get_velocity()
            
            for j, (sensor_j, track_j) in enumerate(tracks):
                if j in assigned or sensor_j == sensor_i:
                    continue
                
                pos_j = track_j.get_position()
                vel_j = track_j.get_velocity()
                
                # Gate check
                pos_dist = np.linalg.norm(pos_i - pos_j)
                vel_dist = np.linalg.norm(vel_i - vel_j)
                
                if pos_dist < self.config.position_gate_m and vel_dist < self.config.velocity_gate_m_s:
                    group.append((sensor_j, track_j))
                    assigned.add(j)
            
            groups.append(group)
        
        return groups
    
    def _fuse_group(
        self,
        group: List[Tuple[str, Track]],
        timestamp: float
    ) -> FusedTrack:
        """Fuse a group of associated tracks"""
        if self.config.fusion_method == "simple":
            return self._fuse_simple(group, timestamp)
        elif self.config.fusion_method == "covariance_weighted":
            return self._fuse_covariance_weighted(group, timestamp)
        else:
            return self._fuse_simple(group, timestamp)
    
    def _fuse_simple(
        self,
        group: List[Tuple[str, Track]],
        timestamp: float
    ) -> FusedTrack:
        """Simple averaging fusion"""
        positions = np.array([t.get_position() for _, t in group])
        velocities = np.array([t.get_velocity() for _, t in group])
        
        fused_pos = np.mean(positions, axis=0)
        fused_vel = np.mean(velocities, axis=0)
        
        # Simple covariance estimate
        if len(group) > 1:
            cov = np.cov(positions.T) / len(group)
        else:
            cov = np.eye(3) * 100
        
        return FusedTrack(
            id=self._next_fused_id_inc(),
            position=fused_pos,
            velocity=fused_vel,
            covariance=cov,
            contributing_tracks=[t.id for _, t in group],
            contributing_sensors=[s for s, _ in group],
            fusion_quality=len(group) / len(self._sensor_tracks),
            timestamp=timestamp
        )
    
    def _fuse_covariance_weighted(
        self,
        group: List[Tuple[str, Track]],
        timestamp: float
    ) -> FusedTrack:
        """Optimal covariance-weighted fusion"""
        n = len(group)
        
        # Get states and covariances
        positions = []
        covariances = []
        
        for _, track in group:
            state = track.filter.get_state()
            positions.append(state.x[:3])
            covariances.append(state.P[:3, :3])
        
        # Covariance intersection (simplified)
        # Fused covariance: P_f^-1 = sum(P_i^-1)
        P_inv_sum = np.zeros((3, 3))
        weighted_state_sum = np.zeros(3)
        
        for pos, cov in zip(positions, covariances):
            try:
                P_inv = np.linalg.inv(cov)
                P_inv_sum += P_inv
                weighted_state_sum += P_inv @ pos
            except np.linalg.LinAlgError:
                # Singular covariance, use identity
                P_inv_sum += np.eye(3) / 100
                weighted_state_sum += pos / 100
        
        try:
            P_fused = np.linalg.inv(P_inv_sum)
            x_fused = P_fused @ weighted_state_sum
        except np.linalg.LinAlgError:
            # Fallback to simple average
            x_fused = np.mean(positions, axis=0)
            P_fused = np.eye(3) * 100
        
        # Velocity fusion (simple average for now)
        velocities = np.array([t.get_velocity() for _, t in group])
        v_fused = np.mean(velocities, axis=0)
        
        return FusedTrack(
            id=self._next_fused_id_inc(),
            position=x_fused,
            velocity=v_fused,
            covariance=P_fused,
            contributing_tracks=[t.id for _, t in group],
            contributing_sensors=[s for s, _ in group],
            fusion_quality=1.0 - np.trace(P_fused) / 1000,  # Quality metric
            timestamp=timestamp
        )
    
    def _next_fused_id_inc(self) -> int:
        """Get next fused track ID"""
        id = self._next_fused_id
        self._next_fused_id += 1
        return id
    
    def get_fused_tracks(self) -> List[FusedTrack]:
        """Get all fused tracks"""
        return list(self._fused_tracks.values())
    
    def get_statistics(self) -> dict:
        """Get fusion statistics"""
        return {
            'n_sensors': len(self._sensor_tracks),
            'n_fused_tracks': len(self._fused_tracks),
            'fusion_count': self._fusion_count,
            'method': self.config.fusion_method
        }
