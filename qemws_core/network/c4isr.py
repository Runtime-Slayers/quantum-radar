"""
C4ISR Interface
Command, Control, Communications, Computers,
Intelligence, Surveillance, and Reconnaissance

Provides tactical message handling and command
integration for QEMWS defense network.

Reference:
QEMWS Document: Network integration enables
distributed multi-sensor fusion.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any, Callable
from enum import Enum, auto
import logging
import time
import json
import struct
from datetime import datetime, timezone

logger = logging.getLogger("QEMWS.Network.C4ISR")


class MessageType(Enum):
    """C4ISR message types"""
    # Track messages
    TRACK_REPORT = auto()
    TRACK_UPDATE = auto()
    TRACK_DROP = auto()
    
    # Command messages
    ENGAGE_ORDER = auto()
    HOLD_FIRE = auto()
    WEAPONS_FREE = auto()
    WEAPONS_TIGHT = auto()
    
    # Status messages
    SENSOR_STATUS = auto()
    SYSTEM_STATUS = auto()
    WEAPONS_STATUS = auto()
    
    # Intelligence
    THREAT_WARNING = auto()
    TARGET_DESIGNATION = auto()
    
    # Network
    HEARTBEAT = auto()
    SYNC_REQUEST = auto()
    ACK = auto()


class MessagePriority(Enum):
    """Message priority levels"""
    FLASH = 1       # Immediate (< 1 sec)
    IMMEDIATE = 2   # Within 10 sec
    PRIORITY = 3    # Within 1 min
    ROUTINE = 4     # As available


@dataclass
class TacticalMessage:
    """
    C4ISR Tactical Message
    
    Standard message format for inter-system
    communication in defense networks.
    """
    msg_type: MessageType
    priority: MessagePriority
    source_id: str
    dest_id: str
    timestamp: float
    sequence_num: int
    payload: Dict[str, Any]
    
    # Optional fields
    track_id: Optional[int] = None
    position: Optional[np.ndarray] = None
    velocity: Optional[np.ndarray] = None
    classification: Optional[str] = None
    
    def to_bytes(self) -> bytes:
        """Serialize message to bytes"""
        msg_dict = {
            'type': self.msg_type.value,
            'priority': self.priority.value,
            'source': self.source_id,
            'dest': self.dest_id,
            'timestamp': self.timestamp,
            'seq': self.sequence_num,
            'payload': self.payload
        }
        
        if self.track_id is not None:
            msg_dict['track_id'] = self.track_id
        if self.position is not None:
            msg_dict['position'] = self.position.tolist()
        if self.velocity is not None:
            msg_dict['velocity'] = self.velocity.tolist()
        if self.classification is not None:
            msg_dict['classification'] = self.classification
        
        json_str = json.dumps(msg_dict)
        return json_str.encode('utf-8')
    
    @classmethod
    def from_bytes(cls, data: bytes) -> 'TacticalMessage':
        """Deserialize message from bytes"""
        msg_dict = json.loads(data.decode('utf-8'))
        
        return cls(
            msg_type=MessageType(msg_dict['type']),
            priority=MessagePriority(msg_dict['priority']),
            source_id=msg_dict['source'],
            dest_id=msg_dict['dest'],
            timestamp=msg_dict['timestamp'],
            sequence_num=msg_dict['seq'],
            payload=msg_dict['payload'],
            track_id=msg_dict.get('track_id'),
            position=np.array(msg_dict['position']) if 'position' in msg_dict else None,
            velocity=np.array(msg_dict['velocity']) if 'velocity' in msg_dict else None,
            classification=msg_dict.get('classification')
        )


@dataclass
class C4ISRConfig:
    """C4ISR interface configuration"""
    unit_id: str = "QEMWS-001"
    unit_type: str = "SENSOR"
    network_id: str = "DEFENSE-NET"
    heartbeat_interval_s: float = 5.0
    ack_timeout_s: float = 10.0
    max_retry: int = 3
    encryption_enabled: bool = False


class C4ISRInterface:
    """
    C4ISR Communication Interface
    
    Provides tactical communication capability for
    QEMWS integration with command structure.
    
    Features:
    - Standard message formatting
    - Priority-based queuing
    - Acknowledgment handling
    - Track data exchange
    """
    
    def __init__(self, config: Optional[C4ISRConfig] = None):
        self.config = config or C4ISRConfig()
        
        # Message queues (priority-based)
        self._tx_queues: Dict[MessagePriority, List[TacticalMessage]] = {
            p: [] for p in MessagePriority
        }
        self._rx_queue: List[TacticalMessage] = []
        
        # Sequence tracking
        self._tx_sequence = 0
        self._rx_sequences: Dict[str, int] = {}
        
        # Pending acknowledgments
        self._pending_acks: Dict[int, TacticalMessage] = {}
        
        # Message handlers
        self._handlers: Dict[MessageType, List[Callable]] = {
            t: [] for t in MessageType
        }
        
        # Statistics
        self._tx_count = 0
        self._rx_count = 0
        self._ack_count = 0
        self._last_heartbeat = 0.0
        
        # Connected units
        self._known_units: Dict[str, Dict[str, Any]] = {}
        
        self._initialized = True
        logger.info(f"C4ISR interface initialized: {self.config.unit_id}")
    
    def register_handler(
        self,
        msg_type: MessageType,
        handler: Callable[[TacticalMessage], None]
    ):
        """Register message handler"""
        self._handlers[msg_type].append(handler)
    
    def create_track_report(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        classification: str = "UNKNOWN",
        priority: MessagePriority = MessagePriority.PRIORITY
    ) -> TacticalMessage:
        """Create track report message"""
        return TacticalMessage(
            msg_type=MessageType.TRACK_REPORT,
            priority=priority,
            source_id=self.config.unit_id,
            dest_id="ALL",  # Broadcast
            timestamp=time.time(),
            sequence_num=self._get_next_sequence(),
            payload={
                'report_time': datetime.now(timezone.utc).isoformat()
            },
            track_id=track_id,
            position=position,
            velocity=velocity,
            classification=classification
        )
    
    def create_threat_warning(
        self,
        track_id: int,
        position: np.ndarray,
        velocity: np.ndarray,
        threat_type: str,
        time_to_impact: Optional[float] = None
    ) -> TacticalMessage:
        """Create threat warning message"""
        return TacticalMessage(
            msg_type=MessageType.THREAT_WARNING,
            priority=MessagePriority.FLASH,  # Highest priority
            source_id=self.config.unit_id,
            dest_id="ALL",
            timestamp=time.time(),
            sequence_num=self._get_next_sequence(),
            payload={
                'threat_type': threat_type,
                'tti': time_to_impact,
                'warning_time': datetime.now(timezone.utc).isoformat()
            },
            track_id=track_id,
            position=position,
            velocity=velocity,
            classification=threat_type
        )
    
    def create_sensor_status(
        self,
        status: str,
        health: float,
        mode: str,
        coverage: Dict[str, float]
    ) -> TacticalMessage:
        """Create sensor status message"""
        return TacticalMessage(
            msg_type=MessageType.SENSOR_STATUS,
            priority=MessagePriority.ROUTINE,
            source_id=self.config.unit_id,
            dest_id="CONTROL",
            timestamp=time.time(),
            sequence_num=self._get_next_sequence(),
            payload={
                'status': status,
                'health': health,
                'mode': mode,
                'coverage': coverage,
                'tracks_held': 0  # Fill from tracker
            }
        )
    
    def queue_message(self, msg: TacticalMessage):
        """Add message to transmit queue"""
        self._tx_queues[msg.priority].append(msg)
        
        # Track for acknowledgment
        if msg.msg_type not in {MessageType.HEARTBEAT, MessageType.ACK}:
            self._pending_acks[msg.sequence_num] = msg
    
    def process_transmit_queue(self) -> List[bytes]:
        """
        Process transmit queue
        
        Returns serialized messages in priority order
        """
        output = []
        
        # Process in priority order
        for priority in MessagePriority:
            queue = self._tx_queues[priority]
            while queue:
                msg = queue.pop(0)
                output.append(msg.to_bytes())
                self._tx_count += 1
        
        return output
    
    def receive_message(self, data: bytes):
        """Process received message"""
        try:
            msg = TacticalMessage.from_bytes(data)
            self._rx_queue.append(msg)
            self._rx_count += 1
            
            # Track sender
            if msg.source_id not in self._known_units:
                self._known_units[msg.source_id] = {
                    'first_seen': time.time(),
                    'last_seen': time.time()
                }
            else:
                self._known_units[msg.source_id]['last_seen'] = time.time()
            
            # Check sequence
            expected_seq = self._rx_sequences.get(msg.source_id, 0)
            if msg.sequence_num < expected_seq:
                logger.warning(f"Out of sequence from {msg.source_id}")
            self._rx_sequences[msg.source_id] = msg.sequence_num + 1
            
            # Handle ACK
            if msg.msg_type == MessageType.ACK:
                ack_seq = msg.payload.get('ack_seq')
                if ack_seq in self._pending_acks:
                    del self._pending_acks[ack_seq]
                    self._ack_count += 1
                return
            
            # Dispatch to handlers
            for handler in self._handlers[msg.msg_type]:
                try:
                    handler(msg)
                except Exception as e:
                    logger.error(f"Handler error: {e}")
            
            # Send ACK for non-routine
            if msg.priority.value <= MessagePriority.PRIORITY.value:
                self._send_ack(msg)
            
        except Exception as e:
            logger.error(f"Failed to process message: {e}")
    
    def _send_ack(self, original_msg: TacticalMessage):
        """Send acknowledgment"""
        ack = TacticalMessage(
            msg_type=MessageType.ACK,
            priority=MessagePriority.IMMEDIATE,
            source_id=self.config.unit_id,
            dest_id=original_msg.source_id,
            timestamp=time.time(),
            sequence_num=self._get_next_sequence(),
            payload={
                'ack_seq': original_msg.sequence_num,
                'ack_type': original_msg.msg_type.name
            }
        )
        self.queue_message(ack)
    
    def send_heartbeat(self):
        """Send heartbeat message"""
        heartbeat = TacticalMessage(
            msg_type=MessageType.HEARTBEAT,
            priority=MessagePriority.ROUTINE,
            source_id=self.config.unit_id,
            dest_id="ALL",
            timestamp=time.time(),
            sequence_num=self._get_next_sequence(),
            payload={
                'unit_type': self.config.unit_type,
                'network': self.config.network_id
            }
        )
        self.queue_message(heartbeat)
        self._last_heartbeat = time.time()
    
    def update(self) -> List[bytes]:
        """
        Periodic update
        
        Returns list of messages to transmit
        """
        # Send heartbeat if needed
        if time.time() - self._last_heartbeat > self.config.heartbeat_interval_s:
            self.send_heartbeat()
        
        # Process transmit queue
        return self.process_transmit_queue()
    
    def _get_next_sequence(self) -> int:
        """Get next sequence number"""
        seq = self._tx_sequence
        self._tx_sequence += 1
        return seq
    
    def get_known_units(self) -> Dict[str, Dict[str, Any]]:
        """Get list of known network units"""
        return self._known_units.copy()
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get interface statistics"""
        return {
            'unit_id': self.config.unit_id,
            'tx_count': self._tx_count,
            'rx_count': self._rx_count,
            'ack_count': self._ack_count,
            'pending_acks': len(self._pending_acks),
            'known_units': len(self._known_units),
            'queued_messages': sum(len(q) for q in self._tx_queues.values())
        }
