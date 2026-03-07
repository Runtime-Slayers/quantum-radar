"""
Network Controller
Integrated network management for QEMWS

Combines C4ISR, LINK-16, and sensor network
functionality for complete network operations.

Reference:
QEMWS Document: Network integration enables
distributed multi-sensor defense capability.
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Any, Callable
import logging
import time
import threading

from .c4isr import C4ISRInterface, TacticalMessage, MessageType, C4ISRConfig
from .link16 import Link16Interface, Link16Config, SURV, IdentityCode, TrackQuality
from .sensor_network import (
    SensorNetwork, SensorNode, NodeType, NodeStatus,
    NetworkTopology, NetworkConfig as SensorNetConfig
)

logger = logging.getLogger("QEMWS.Network.Controller")


@dataclass
class NetworkConfig:
    """Network controller configuration"""
    # Identity
    unit_id: str = "QEMWS-001"
    unit_track_number: int = 1000
    platform_type: str = "SENSOR"
    
    # Position
    position: Optional[np.ndarray] = None
    
    # Network settings
    network_id: str = "DEFENSE-NET"
    topology: NetworkTopology = NetworkTopology.MESH
    
    # Capabilities
    coverage_range_m: float = 50000.0
    track_capacity: int = 200
    
    # Timing
    heartbeat_interval_s: float = 5.0
    track_report_interval_s: float = 1.0
    
    # Modes
    c4isr_enabled: bool = True
    link16_enabled: bool = True
    sensor_net_enabled: bool = True


class NetworkController:
    """
    QEMWS Network Controller
    
    Provides unified interface for all network
    communications in the QEMWS system.
    
    Features:
    - C4ISR tactical messaging
    - LINK-16 datalink
    - Distributed sensor coordination
    - Track sharing
    - Command reception
    
    Reference:
    QEMWS Document: Defense network requiring
    integration with existing C4ISR systems.
    """
    
    def __init__(self, config: Optional[NetworkConfig] = None):
        self.config = config or NetworkConfig()
        
        # Default position if not specified
        if self.config.position is None:
            self.config.position = np.zeros(3)
        
        # Initialize subsystems
        self._init_c4isr()
        self._init_link16()
        self._init_sensor_network()
        
        # Message handlers
        self._track_handlers: List[Callable] = []
        self._command_handlers: List[Callable] = []
        self._threat_handlers: List[Callable] = []
        
        # Track buffer for network sharing
        self._local_tracks: Dict[int, Dict[str, Any]] = {}
        self._network_tracks: Dict[int, Dict[str, Any]] = {}
        
        # Timing
        self._last_track_report = 0.0
        self._update_count = 0
        
        self._initialized = True
        logger.info(f"Network controller initialized: {self.config.unit_id}")
    
    def _init_c4isr(self):
        """Initialize C4ISR interface"""
        if self.config.c4isr_enabled:
            c4isr_config = C4ISRConfig(
                unit_id=self.config.unit_id,
                unit_type=self.config.platform_type,
                network_id=self.config.network_id,
                heartbeat_interval_s=self.config.heartbeat_interval_s
            )
            self._c4isr = C4ISRInterface(config=c4isr_config)
            
            # Register handlers
            self._c4isr.register_handler(
                MessageType.TRACK_REPORT,
                self._handle_c4isr_track
            )
            self._c4isr.register_handler(
                MessageType.THREAT_WARNING,
                self._handle_c4isr_threat
            )
            self._c4isr.register_handler(
                MessageType.ENGAGE_ORDER,
                self._handle_c4isr_command
            )
        else:
            self._c4isr = None
    
    def _init_link16(self):
        """Initialize LINK-16 interface"""
        if self.config.link16_enabled:
            link16_config = Link16Config(
                unit_track_number=self.config.unit_track_number
            )
            self._link16 = Link16Interface(config=link16_config)
            
            # Set initial PPLI
            self._link16.set_own_ppli(
                position=self.config.position,
                velocity=np.zeros(3),
                heading=0.0,
                platform_type=self.config.platform_type
            )
        else:
            self._link16 = None
    
    def _init_sensor_network(self):
        """Initialize sensor network"""
        if self.config.sensor_net_enabled:
            local_node = SensorNode(
                node_id=self.config.unit_id,
                node_type=NodeType.FULL_QEMWS,
                position=self.config.position,
                status=NodeStatus.ONLINE,
                coverage_range_m=self.config.coverage_range_m,
                track_capacity=self.config.track_capacity
            )
            
            net_config = SensorNetConfig(
                network_id=self.config.network_id,
                topology=self.config.topology
            )
            
            self._sensor_net = SensorNetwork(
                local_node=local_node,
                config=net_config
            )
        else:
            self._sensor_net = None
    
    def _handle_c4isr_track(self, msg: TacticalMessage):
        """Handle received C4ISR track"""
        if msg.track_id is not None:
            self._network_tracks[msg.track_id] = {
                'source': msg.source_id,
                'position': msg.position.tolist() if msg.position is not None else None,
                'velocity': msg.velocity.tolist() if msg.velocity is not None else None,
                'classification': msg.classification,
                'timestamp': msg.timestamp
            }
        
        for handler in self._track_handlers:
            handler(msg)
    
    def _handle_c4isr_threat(self, msg: TacticalMessage):
        """Handle threat warning"""
        logger.warning(f"THREAT WARNING from {msg.source_id}: {msg.classification}")
        
        for handler in self._threat_handlers:
            handler(msg)
    
    def _handle_c4isr_command(self, msg: TacticalMessage):
        """Handle command message"""
        logger.info(f"Command received from {msg.source_id}: {msg.msg_type.name}")
        
        for handler in self._command_handlers:
            handler(msg)
    
    def register_track_handler(self, handler: Callable):
        """Register network track handler"""
        self._track_handlers.append(handler)
    
    def register_command_handler(self, handler: Callable):
        """Register command handler"""
        self._command_handlers.append(handler)
    
    def register_threat_handler(self, handler: Callable):
        """Register threat handler"""
        self._threat_handlers.append(handler)
    
    def update_local_tracks(self, tracks: List[Dict[str, Any]]):
        """
        Update local track database
        
        Args:
            tracks: List of track dicts with:
                - id: Track ID
                - position: [x, y, z]
                - velocity: [vx, vy, vz]
                - classification: String
                - threat_level: ThreatLevel name
        """
        for track in tracks:
            track_id = track.get('id')
            if track_id is not None:
                self._local_tracks[track_id] = {
                    'position': track.get('position'),
                    'velocity': track.get('velocity'),
                    'classification': track.get('classification', 'UNKNOWN'),
                    'threat_level': track.get('threat_level', 'UNKNOWN'),
                    'timestamp': time.time()
                }
    
    def share_tracks(self):
        """Share local tracks to network"""
        if not self._local_tracks:
            return
        
        # C4ISR track reports
        if self._c4isr:
            for track_id, track_data in self._local_tracks.items():
                pos = track_data.get('position')
                vel = track_data.get('velocity')
                
                if pos is not None:
                    msg = self._c4isr.create_track_report(
                        track_id=track_id,
                        position=np.array(pos),
                        velocity=np.array(vel) if vel else np.zeros(3),
                        classification=track_data.get('classification', 'UNKNOWN')
                    )
                    self._c4isr.queue_message(msg)
        
        # LINK-16 surveillance tracks
        if self._link16:
            link16_tracks = []
            for track_id, track_data in self._local_tracks.items():
                threat_level = track_data.get('threat_level', 'UNKNOWN')
                
                # Map threat level to LINK-16 identity
                identity_map = {
                    'FRIENDLY': IdentityCode.FRIEND,
                    'NEUTRAL': IdentityCode.NEUTRAL,
                    'SUSPECT': IdentityCode.SUSPECT,
                    'HOSTILE': IdentityCode.HOSTILE,
                    'CRITICAL': IdentityCode.HOSTILE
                }
                identity = identity_map.get(threat_level, IdentityCode.UNKNOWN)
                
                link16_tracks.append({
                    'track_number': track_id,
                    'position': track_data.get('position', [0, 0, 0]),
                    'velocity': track_data.get('velocity', [0, 0, 0]),
                    'identity': identity.value,
                    'quality': TrackQuality.GOOD.value,
                    'environment': 'AIR',
                    'classification': track_data.get('classification', 'UNKNOWN')
                })
            
            self._link16.transmit_tracks(link16_tracks)
        
        self._last_track_report = time.time()
    
    def broadcast_threat_warning(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        threat_type: str,
        time_to_impact: Optional[float] = None
    ):
        """Broadcast threat warning to network"""
        if self._c4isr:
            msg = self._c4isr.create_threat_warning(
                track_id=track_id,
                position=position,
                velocity=velocity,
                threat_type=threat_type,
                time_to_impact=time_to_impact
            )
            self._c4isr.queue_message(msg)
            logger.warning(f"Threat warning broadcast: {threat_type}")
    
    def update(self) -> Dict[str, Any]:
        """
        Periodic network update
        
        Returns dict with messages to transmit
        """
        result = {
            'c4isr_messages': [],
            'link16_messages': []
        }
        
        # Check if time to share tracks
        if time.time() - self._last_track_report > self.config.track_report_interval_s:
            self.share_tracks()
        
        # C4ISR update
        if self._c4isr:
            result['c4isr_messages'] = self._c4isr.update()
        
        # LINK-16 update
        if self._link16:
            result['link16_messages'] = self._link16.update()
        
        # Sensor network health check
        if self._sensor_net:
            timed_out = self._sensor_net.check_node_health()
            if timed_out:
                logger.warning(f"Nodes timed out: {timed_out}")
        
        self._update_count += 1
        return result
    
    def receive_c4isr_message(self, data: bytes):
        """Process received C4ISR message"""
        if self._c4isr:
            self._c4isr.receive_message(data)
    
    def receive_link16_message(self, data: bytes):
        """Process received LINK-16 message"""
        if self._link16:
            self._link16.receive_message(data)
    
    def register_network_node(self, node: SensorNode):
        """Register a sensor network node"""
        if self._sensor_net:
            self._sensor_net.register_node(node)
    
    def get_network_tracks(self) -> Dict[int, Dict[str, Any]]:
        """Get all tracks received from network"""
        return self._network_tracks.copy()
    
    def get_network_picture(self) -> Dict[str, Any]:
        """Get complete network picture"""
        picture = {
            'timestamp': time.time(),
            'local_tracks': self._local_tracks,
            'network_tracks': self._network_tracks
        }
        
        if self._link16:
            picture['link16'] = self._link16.export_network_picture()
        
        if self._sensor_net:
            picture['sensor_network'] = self._sensor_net.get_network_status()
            picture['coverage'] = self._sensor_net.get_coverage_map()
        
        return picture
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get network statistics"""
        stats = {
            'unit_id': self.config.unit_id,
            'update_count': self._update_count,
            'local_tracks': len(self._local_tracks),
            'network_tracks': len(self._network_tracks)
        }
        
        if self._c4isr:
            stats['c4isr'] = self._c4isr.get_statistics()
        
        if self._link16:
            stats['link16'] = self._link16.get_statistics()
        
        if self._sensor_net:
            stats['sensor_network'] = self._sensor_net.get_network_status()
        
        return stats
    
    def set_position(self, position: np.ndarray, velocity: np.ndarray = None):
        """Update own position"""
        self.config.position = position
        
        if velocity is None:
            velocity = np.zeros(3)
        
        # Update LINK-16 PPLI
        if self._link16:
            heading = np.degrees(np.arctan2(velocity[1], velocity[0]))
            self._link16.set_own_ppli(
                position=position,
                velocity=velocity,
                heading=heading,
                platform_type=self.config.platform_type
            )
        
        # Update sensor network node
        if self._sensor_net:
            self._sensor_net.local_node.position = position
    
    def shutdown(self):
        """Shutdown network controller"""
        logger.info("Network controller shutting down")
        
        # Send final status
        if self._c4isr:
            status = self._c4isr.create_sensor_status(
                status="OFFLINE",
                health=0.0,
                mode="SHUTDOWN",
                coverage={}
            )
            self._c4isr.queue_message(status)
        
        self._initialized = False
