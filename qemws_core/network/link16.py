"""
LINK-16 Tactical Datalink Interface
NATO Standard tactical datalink simulation

Implements J-series messages for tactical data
exchange between defense systems.

Reference:
STANAG 5516 / MIL-STD-6016
QEMWS Document: Network integration for distributed sensing
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from enum import Enum, auto
import logging
import time
import struct

logger = logging.getLogger("QEMWS.Network.LINK16")


class JMessageType(Enum):
    """J-series message types (simplified)"""
    # Network management
    J0_0 = "Initial Entry"
    J0_2 = "Indirect PPLI"
    J0_3 = "PPLI Assignment"
    
    # Precise participant location
    J2_0 = "Indirect PPLI"
    J2_2 = "Air PPLI"
    J2_3 = "Surface PPLI"
    J2_4 = "Subsurface PPLI"
    J2_5 = "Land PPLI"
    J2_6 = "Space PPLI"
    
    # Surveillance
    J3_0 = "Reference Point"
    J3_1 = "Emergency Point"
    J3_2 = "Air Track"
    J3_3 = "Surface Track"
    J3_4 = "Subsurface Track"
    J3_5 = "Land Track"
    J3_6 = "Space Track"
    J3_7 = "Electronic Warfare"
    
    # Weapons coordination
    J7_0 = "Attack Warning"
    J7_1 = "Controlling Unit Report"
    J7_2 = "Weapons Engagement Status"
    J7_3 = "Weapons Engagement Zone"
    
    # Information management
    J28_0 = "Target Sorting"
    J28_2 = "Amplifying Info"


class TrackQuality(Enum):
    """Track quality indicators"""
    POOR = 0
    FAIR = 1
    GOOD = 2
    EXCELLENT = 3


class IdentityCode(Enum):
    """Track identity codes"""
    UNKNOWN = 0
    ASSUMED_FRIEND = 1
    FRIEND = 2
    NEUTRAL = 3
    SUSPECT = 4
    HOSTILE = 5


@dataclass
class J_Message:
    """
    Base LINK-16 J-series message
    
    Contains common header fields and payload.
    """
    msg_type: JMessageType
    source_track_number: int
    timestamp: float
    jtids_time: int  # Time slot
    net: int = 1
    label: int = 0
    sub_label: int = 0
    
    # Track data
    track_number: Optional[int] = None
    position: Optional[np.ndarray] = None
    velocity: Optional[np.ndarray] = None
    identity: IdentityCode = IdentityCode.UNKNOWN
    quality: TrackQuality = TrackQuality.FAIR
    
    # Extension data
    payload: Dict[str, Any] = field(default_factory=dict)
    
    def encode(self) -> bytes:
        """Encode to LINK-16 format (simplified)"""
        # Header: 16 bytes
        header = struct.pack(
            '>BBBBHHI',
            self.net,
            self.label,
            self.sub_label,
            self.identity.value,
            self.source_track_number,
            self.track_number or 0,
            self.jtids_time
        )
        
        # Position: 12 bytes (3 x float32)
        if self.position is not None:
            pos_data = struct.pack('>fff', *self.position[:3])
        else:
            pos_data = struct.pack('>fff', 0.0, 0.0, 0.0)
        
        # Velocity: 12 bytes (3 x float32)
        if self.velocity is not None:
            vel_data = struct.pack('>fff', *self.velocity[:3])
        else:
            vel_data = struct.pack('>fff', 0.0, 0.0, 0.0)
        
        return header + pos_data + vel_data
    
    @classmethod
    def decode(cls, data: bytes) -> 'J_Message':
        """Decode from LINK-16 format"""
        # Parse header
        net, label, sub_label, identity, src_tn, track_num, jtids_time = struct.unpack(
            '>BBBBHHI', data[:16]
        )
        
        # Parse position
        pos = np.array(struct.unpack('>fff', data[16:28]))
        
        # Parse velocity
        vel = np.array(struct.unpack('>fff', data[28:40]))
        
        return cls(
            msg_type=JMessageType.J3_2,  # Default
            source_track_number=src_tn,
            timestamp=time.time(),
            jtids_time=jtids_time,
            net=net,
            label=label,
            sub_label=sub_label,
            track_number=track_num,
            position=pos,
            velocity=vel,
            identity=IdentityCode(identity)
        )


@dataclass
class PPLI:
    """
    Precise Participant Location and Identification
    
    J2.2 Air PPLI message for platform position reporting.
    """
    track_number: int
    position: np.ndarray  # [lat, lon, alt]
    velocity: np.ndarray  # [vx, vy, vz]
    heading: float  # degrees
    fuel_state: float  # percentage
    identity: IdentityCode
    platform_type: str
    weapons_state: int
    timestamp: float
    
    def to_j_message(self) -> J_Message:
        """Convert to J-series message"""
        return J_Message(
            msg_type=JMessageType.J2_2,
            source_track_number=self.track_number,
            timestamp=self.timestamp,
            jtids_time=int(time.time() * 128) % (2**32),
            track_number=self.track_number,
            position=self.position,
            velocity=self.velocity,
            identity=self.identity,
            payload={
                'heading': self.heading,
                'fuel_state': self.fuel_state,
                'platform_type': self.platform_type,
                'weapons_state': self.weapons_state
            }
        )


@dataclass
class SURV:
    """
    Surveillance Track Report
    
    J3.2/J3.3 track message for air/surface contacts.
    """
    track_number: int
    position: np.ndarray
    velocity: np.ndarray
    identity: IdentityCode
    quality: TrackQuality
    strength: int  # 1-15
    environment: str  # AIR, SURFACE, SUBSURFACE, LAND, SPACE
    classification: str
    timestamp: float
    
    # Optional
    iff_mode: Optional[int] = None
    altitude: Optional[float] = None
    heading: Optional[float] = None
    
    def to_j_message(self) -> J_Message:
        """Convert to J-series message"""
        msg_type = {
            'AIR': JMessageType.J3_2,
            'SURFACE': JMessageType.J3_3,
            'SUBSURFACE': JMessageType.J3_4,
            'LAND': JMessageType.J3_5,
            'SPACE': JMessageType.J3_6
        }.get(self.environment, JMessageType.J3_2)
        
        return J_Message(
            msg_type=msg_type,
            source_track_number=0,  # Reporting unit
            timestamp=self.timestamp,
            jtids_time=int(time.time() * 128) % (2**32),
            track_number=self.track_number,
            position=self.position,
            velocity=self.velocity,
            identity=self.identity,
            quality=self.quality,
            payload={
                'strength': self.strength,
                'classification': self.classification,
                'iff_mode': self.iff_mode,
                'altitude': self.altitude,
                'heading': self.heading
            }
        )


@dataclass
class Link16Config:
    """LINK-16 interface configuration"""
    unit_track_number: int = 1000
    net_assignment: int = 1
    time_slot_assignment: int = 0
    ppli_rate_hz: float = 0.5  # Every 2 seconds
    crypto_enabled: bool = False


class Link16Interface:
    """
    LINK-16 Tactical Datalink Interface
    
    Provides J-series message handling for tactical
    data exchange with other defense systems.
    
    Simulates JTIDS/MIDS terminal operation:
    - PPLI transmission
    - Surveillance track exchange
    - Weapons coordination
    
    Reference:
    QEMWS Document: Network integration for defense systems
    """
    
    def __init__(self, config: Optional[Link16Config] = None):
        self.config = config or Link16Config()
        
        # Track database from network
        self._network_tracks: Dict[int, J_Message] = {}
        
        # PPLI database
        self._participant_pplis: Dict[int, PPLI] = {}
        
        # Own ship PPLI
        self._own_ppli: Optional[PPLI] = None
        
        # Message queues
        self._tx_queue: List[J_Message] = []
        self._rx_queue: List[J_Message] = []
        
        # Timing
        self._last_ppli_time = 0.0
        self._time_slot_counter = 0
        
        # Statistics
        self._tx_count = 0
        self._rx_count = 0
        
        self._initialized = True
        logger.info(f"LINK-16 interface initialized: TN={self.config.unit_track_number}")
    
    def set_own_ppli(
        self,
        position: np.ndarray,
        velocity: np.ndarray,
        heading: float,
        platform_type: str = "SENSOR"
    ):
        """Set own platform PPLI data"""
        self._own_ppli = PPLI(
            track_number=self.config.unit_track_number,
            position=position,
            velocity=velocity,
            heading=heading,
            fuel_state=100.0,
            identity=IdentityCode.FRIEND,
            platform_type=platform_type,
            weapons_state=0,
            timestamp=time.time()
        )
    
    def transmit_ppli(self):
        """Transmit own PPLI"""
        if self._own_ppli is None:
            logger.warning("No PPLI data set")
            return
        
        # Update timestamp
        self._own_ppli.timestamp = time.time()
        msg = self._own_ppli.to_j_message()
        self._tx_queue.append(msg)
        self._last_ppli_time = time.time()
    
    def transmit_track(
        self,
        track_number: int,
        position: np.ndarray,
        velocity: np.ndarray,
        identity: IdentityCode = IdentityCode.UNKNOWN,
        quality: TrackQuality = TrackQuality.FAIR,
        environment: str = "AIR",
        classification: str = "UNKNOWN"
    ):
        """Transmit surveillance track"""
        surv = SURV(
            track_number=track_number,
            position=position,
            velocity=velocity,
            identity=identity,
            quality=quality,
            strength=10,
            environment=environment,
            classification=classification,
            timestamp=time.time(),
            altitude=position[2] if len(position) > 2 else None
        )
        
        msg = surv.to_j_message()
        self._tx_queue.append(msg)
    
    def transmit_tracks(self, tracks: List[Dict[str, Any]]):
        """Transmit multiple tracks"""
        for track in tracks:
            self.transmit_track(
                track_number=track.get('track_number', 0),
                position=np.array(track['position']),
                velocity=np.array(track.get('velocity', [0, 0, 0])),
                identity=IdentityCode(track.get('identity', 0)),
                quality=TrackQuality(track.get('quality', 1)),
                environment=track.get('environment', 'AIR'),
                classification=track.get('classification', 'UNKNOWN')
            )
    
    def receive_message(self, data: bytes):
        """Process received LINK-16 message"""
        try:
            msg = J_Message.decode(data)
            self._rx_queue.append(msg)
            self._rx_count += 1
            
            # Update track database
            if msg.track_number is not None:
                self._network_tracks[msg.track_number] = msg
            
            # Update PPLI database
            if msg.msg_type in {JMessageType.J2_2, JMessageType.J2_3, JMessageType.J2_5}:
                self._process_ppli(msg)
            
        except Exception as e:
            logger.error(f"Failed to decode LINK-16 message: {e}")
    
    def _process_ppli(self, msg: J_Message):
        """Process received PPLI"""
        ppli = PPLI(
            track_number=msg.source_track_number,
            position=msg.position if msg.position is not None else np.zeros(3),
            velocity=msg.velocity if msg.velocity is not None else np.zeros(3),
            heading=msg.payload.get('heading', 0.0),
            fuel_state=msg.payload.get('fuel_state', 0.0),
            identity=msg.identity,
            platform_type=msg.payload.get('platform_type', 'UNKNOWN'),
            weapons_state=msg.payload.get('weapons_state', 0),
            timestamp=msg.timestamp
        )
        
        self._participant_pplis[ppli.track_number] = ppli
    
    def get_transmit_messages(self) -> List[bytes]:
        """Get encoded messages for transmission"""
        output = []
        
        while self._tx_queue:
            msg = self._tx_queue.pop(0)
            output.append(msg.encode())
            self._tx_count += 1
        
        return output
    
    def update(self) -> List[bytes]:
        """
        Periodic update
        
        Handles PPLI timing and message processing.
        Returns list of messages to transmit.
        """
        # Check PPLI timing
        if time.time() - self._last_ppli_time > 1.0 / self.config.ppli_rate_hz:
            self.transmit_ppli()
        
        # Get pending transmissions
        return self.get_transmit_messages()
    
    def get_network_tracks(self) -> Dict[int, J_Message]:
        """Get all tracks from network"""
        return self._network_tracks.copy()
    
    def get_participants(self) -> Dict[int, PPLI]:
        """Get all network participants"""
        return self._participant_pplis.copy()
    
    def get_friendly_tracks(self) -> List[J_Message]:
        """Get friendly tracks"""
        return [
            t for t in self._network_tracks.values()
            if t.identity in {IdentityCode.FRIEND, IdentityCode.ASSUMED_FRIEND}
        ]
    
    def get_hostile_tracks(self) -> List[J_Message]:
        """Get hostile tracks"""
        return [
            t for t in self._network_tracks.values()
            if t.identity in {IdentityCode.HOSTILE, IdentityCode.SUSPECT}
        ]
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get interface statistics"""
        return {
            'unit_tn': self.config.unit_track_number,
            'tx_count': self._tx_count,
            'rx_count': self._rx_count,
            'network_tracks': len(self._network_tracks),
            'participants': len(self._participant_pplis),
            'queued_tx': len(self._tx_queue)
        }
    
    def export_network_picture(self) -> Dict[str, Any]:
        """Export complete network picture"""
        tracks_data = []
        for tn, msg in self._network_tracks.items():
            tracks_data.append({
                'track_number': tn,
                'position': msg.position.tolist() if msg.position is not None else [0, 0, 0],
                'velocity': msg.velocity.tolist() if msg.velocity is not None else [0, 0, 0],
                'identity': msg.identity.name,
                'quality': msg.quality.name,
                'timestamp': msg.timestamp
            })
        
        participants_data = []
        for tn, ppli in self._participant_pplis.items():
            participants_data.append({
                'track_number': tn,
                'position': ppli.position.tolist(),
                'platform_type': ppli.platform_type,
                'identity': ppli.identity.name
            })
        
        return {
            'timestamp': time.time(),
            'own_tn': self.config.unit_track_number,
            'tracks': tracks_data,
            'participants': participants_data
        }
