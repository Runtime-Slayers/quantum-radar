"""
Sensor Network
Distributed sensor network for QEMWS

Manages connectivity and data exchange between
multiple QEMWS sensor nodes for collaborative
tracking and fusion.

Reference:
QEMWS Document: Distributed multi-sensor operation
enables extended coverage and redundancy.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Tuple
from enum import Enum, auto
import logging
import time

logger = logging.getLogger("QEMWS.Network.SensorNet")


class NodeType(Enum):
    """Sensor node types"""
    FULL_QEMWS = auto()      # Complete QEMWS system
    QUANTUM_ONLY = auto()    # Quantum imaging only
    METAMATERIAL = auto()    # Metamaterial antenna only
    PHOTOACOUSTIC = auto()   # Photoacoustic only
    FUSION_CENTER = auto()   # Data fusion node
    COMMAND = auto()         # Command node
    RELAY = auto()           # Communication relay


class NodeStatus(Enum):
    """Node operational status"""
    OFFLINE = auto()
    INITIALIZING = auto()
    ONLINE = auto()
    DEGRADED = auto()
    MAINTENANCE = auto()
    FAULT = auto()


class NetworkTopology(Enum):
    """Network topology types"""
    STAR = auto()      # Central fusion node
    MESH = auto()      # Full peer-to-peer
    RING = auto()      # Circular connections
    HIERARCHICAL = auto()  # Multi-level


@dataclass
class SensorNode:
    """
    Sensor network node
    
    Represents a QEMWS sensor or fusion node
    in the distributed network.
    """
    node_id: str
    node_type: NodeType
    position: np.ndarray  # Geographic position
    status: NodeStatus = NodeStatus.OFFLINE
    
    # Capabilities
    coverage_range_m: float = 50000.0
    coverage_azimuth: Tuple[float, float] = (0.0, 360.0)
    coverage_elevation: Tuple[float, float] = (-10.0, 90.0)
    
    # Performance
    track_capacity: int = 200
    update_rate_hz: float = 10.0
    latency_ms: float = 50.0
    
    # Current state
    active_tracks: int = 0
    health: float = 1.0
    last_heartbeat: float = 0.0
    
    # Connected peers
    peers: List[str] = field(default_factory=list)
    
    def get_coverage_volume(self) -> Dict[str, Any]:
        """Get coverage volume parameters"""
        return {
            'center': self.position.tolist(),
            'range': self.coverage_range_m,
            'azimuth': self.coverage_azimuth,
            'elevation': self.coverage_elevation
        }
    
    def is_in_coverage(self, target_pos: np.ndarray) -> bool:
        """Check if target is in coverage"""
        rel_pos = target_pos - self.position
        distance = np.linalg.norm(rel_pos)
        
        if distance > self.coverage_range_m:
            return False
        
        # Azimuth check
        azimuth = np.degrees(np.arctan2(rel_pos[1], rel_pos[0])) % 360
        if not (self.coverage_azimuth[0] <= azimuth <= self.coverage_azimuth[1]):
            return False
        
        # Elevation check
        elevation = np.degrees(np.arcsin(rel_pos[2] / max(distance, 1)))
        if not (self.coverage_elevation[0] <= elevation <= self.coverage_elevation[1]):
            return False
        
        return True


@dataclass
class NetworkConfig:
    """Sensor network configuration"""
    network_id: str = "QEMWS-NET"
    topology: NetworkTopology = NetworkTopology.MESH
    heartbeat_interval_s: float = 5.0
    timeout_s: float = 30.0
    max_hops: int = 3
    fusion_enabled: bool = True


class SensorNetwork:
    """
    Distributed Sensor Network Manager
    
    Manages communication and coordination between
    QEMWS sensor nodes for collaborative operation.
    
    Features:
    - Node discovery and registration
    - Health monitoring
    - Data routing
    - Coverage coordination
    - Handoff management
    """
    
    def __init__(
        self,
        local_node: SensorNode,
        config: Optional[NetworkConfig] = None
    ):
        self.config = config or NetworkConfig()
        self.local_node = local_node
        
        # Network nodes
        self._nodes: Dict[str, SensorNode] = {
            local_node.node_id: local_node
        }
        
        # Routing table
        self._routes: Dict[str, List[str]] = {}
        
        # Track handoffs
        self._handoff_requests: List[Dict[str, Any]] = []
        
        # Network metrics
        self._message_count = 0
        self._last_topology_update = 0.0
        
        logger.info(f"Sensor network initialized: {self.config.network_id}")
    
    def register_node(self, node: SensorNode) -> bool:
        """
        Register a new node in the network
        
        Args:
            node: Node to register
            
        Returns:
            Success status
        """
        if node.node_id in self._nodes:
            # Update existing
            self._nodes[node.node_id] = node
            logger.debug(f"Updated node: {node.node_id}")
        else:
            # Add new
            self._nodes[node.node_id] = node
            self._update_topology()
            logger.info(f"Registered new node: {node.node_id}")
        
        return True
    
    def unregister_node(self, node_id: str) -> bool:
        """Remove node from network"""
        if node_id in self._nodes and node_id != self.local_node.node_id:
            del self._nodes[node_id]
            self._update_topology()
            logger.info(f"Unregistered node: {node_id}")
            return True
        return False
    
    def _update_topology(self):
        """Update network topology and routing"""
        if self.config.topology == NetworkTopology.MESH:
            self._build_mesh_routes()
        elif self.config.topology == NetworkTopology.STAR:
            self._build_star_routes()
        elif self.config.topology == NetworkTopology.HIERARCHICAL:
            self._build_hierarchical_routes()
        
        self._last_topology_update = time.time()
    
    def _build_mesh_routes(self):
        """Build mesh network routes"""
        # In mesh, all nodes can communicate directly
        for node_id in self._nodes:
            self._routes[node_id] = [node_id]
            
            # Update peer lists
            node = self._nodes[node_id]
            node.peers = [n for n in self._nodes if n != node_id]
    
    def _build_star_routes(self):
        """Build star topology routes"""
        # Find fusion center
        fusion_nodes = [
            n for n in self._nodes.values()
            if n.node_type == NodeType.FUSION_CENTER
        ]
        
        if fusion_nodes:
            center = fusion_nodes[0]
            for node_id in self._nodes:
                if node_id == center.node_id:
                    self._routes[node_id] = [node_id]
                else:
                    self._routes[node_id] = [center.node_id, node_id]
    
    def _build_hierarchical_routes(self):
        """Build hierarchical routes"""
        # Similar to star but with levels
        self._build_star_routes()
    
    def process_heartbeat(self, node_id: str, heartbeat_data: Dict[str, Any]):
        """Process node heartbeat"""
        if node_id not in self._nodes:
            return
        
        node = self._nodes[node_id]
        node.last_heartbeat = time.time()
        node.status = NodeStatus(heartbeat_data.get('status', NodeStatus.ONLINE.value))
        node.health = heartbeat_data.get('health', 1.0)
        node.active_tracks = heartbeat_data.get('active_tracks', 0)
    
    def check_node_health(self) -> List[str]:
        """
        Check health of all nodes
        
        Returns list of nodes that have timed out
        """
        timed_out = []
        current_time = time.time()
        
        for node_id, node in self._nodes.items():
            if node_id == self.local_node.node_id:
                continue
            
            if current_time - node.last_heartbeat > self.config.timeout_s:
                node.status = NodeStatus.OFFLINE
                timed_out.append(node_id)
        
        return timed_out
    
    def request_handoff(
        self,
        track_id: int,
        target_pos: np.ndarray,
        target_vel: np.ndarray,
        reason: str = "coverage"
    ) -> Optional[str]:
        """
        Request track handoff to another node
        
        Args:
            track_id: Track to hand off
            target_pos: Current target position
            target_vel: Current target velocity
            reason: Handoff reason
            
        Returns:
            Node ID to hand off to, or None
        """
        # Find best candidate
        best_node = None
        best_score = -1
        
        for node_id, node in self._nodes.items():
            if node_id == self.local_node.node_id:
                continue
            if node.status != NodeStatus.ONLINE:
                continue
            if not node.is_in_coverage(target_pos):
                continue
            
            # Score based on capacity and position
            capacity_score = 1.0 - (node.active_tracks / node.track_capacity)
            distance = np.linalg.norm(target_pos - node.position)
            distance_score = 1.0 - (distance / node.coverage_range_m)
            
            score = 0.5 * capacity_score + 0.5 * distance_score
            
            if score > best_score:
                best_score = score
                best_node = node_id
        
        if best_node:
            self._handoff_requests.append({
                'track_id': track_id,
                'target_node': best_node,
                'position': target_pos.tolist(),
                'velocity': target_vel.tolist(),
                'reason': reason,
                'timestamp': time.time()
            })
        
        return best_node
    
    def get_coverage_map(self) -> Dict[str, Any]:
        """
        Generate network coverage map
        
        Returns coverage volumes for all nodes
        """
        coverage = []
        
        for node in self._nodes.values():
            if node.status in {NodeStatus.ONLINE, NodeStatus.DEGRADED}:
                coverage.append({
                    'node_id': node.node_id,
                    'type': node.node_type.name,
                    'coverage': node.get_coverage_volume()
                })
        
        return {
            'network_id': self.config.network_id,
            'topology': self.config.topology.name,
            'nodes': coverage
        }
    
    def find_covering_nodes(self, position: np.ndarray) -> List[str]:
        """Find all nodes that cover a position"""
        covering = []
        
        for node_id, node in self._nodes.items():
            if node.status == NodeStatus.ONLINE and node.is_in_coverage(position):
                covering.append(node_id)
        
        return covering
    
    def get_network_status(self) -> Dict[str, Any]:
        """Get overall network status"""
        online = sum(1 for n in self._nodes.values() if n.status == NodeStatus.ONLINE)
        total = len(self._nodes)
        
        total_tracks = sum(n.active_tracks for n in self._nodes.values())
        total_capacity = sum(n.track_capacity for n in self._nodes.values())
        
        avg_health = np.mean([n.health for n in self._nodes.values()])
        
        return {
            'network_id': self.config.network_id,
            'topology': self.config.topology.name,
            'total_nodes': total,
            'online_nodes': online,
            'total_tracks': total_tracks,
            'total_capacity': total_capacity,
            'utilization': total_tracks / max(total_capacity, 1),
            'average_health': avg_health,
            'pending_handoffs': len(self._handoff_requests)
        }
    
    def get_all_nodes(self) -> List[SensorNode]:
        """Get all network nodes"""
        return list(self._nodes.values())
    
    def get_online_nodes(self) -> List[SensorNode]:
        """Get online nodes only"""
        return [n for n in self._nodes.values() if n.status == NodeStatus.ONLINE]
    
    def get_node(self, node_id: str) -> Optional[SensorNode]:
        """Get specific node"""
        return self._nodes.get(node_id)
