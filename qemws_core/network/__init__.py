"""
QEMWS Network Integration Subsystem

Provides network connectivity for defense applications:
- C4ISR integration
- LINK-16 tactical datalink
- Sensor fusion networking
- Distributed operation support
"""

from .c4isr import C4ISRInterface, TacticalMessage, MessageType
from .link16 import Link16Interface, J_Message, PPLI, SURV
from .sensor_network import SensorNetwork, SensorNode, NetworkTopology
from .network_core import NetworkController, NetworkConfig

__all__ = [
    # C4ISR
    'C4ISRInterface',
    'TacticalMessage',
    'MessageType',
    # LINK-16
    'Link16Interface',
    'J_Message',
    'PPLI',
    'SURV',
    # Sensor network
    'SensorNetwork',
    'SensorNode',
    'NetworkTopology',
    # Core
    'NetworkController',
    'NetworkConfig'
]
