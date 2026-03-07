"""
QEMWS Border Security Module
============================

Border surveillance and security systems.

Modules:
- maritime_border_security: Indian Maritime Border with underwater QEMWS
"""

from .maritime_border_security import (
    IndianMaritimeBorderSecurity,
    UnderwaterQEMWSSensor,
    SubmarineSignature,
    NavalCommand,
    BorderZone,
    SUBMARINE_DATABASE
)

__all__ = [
    'IndianMaritimeBorderSecurity',
    'UnderwaterQEMWSSensor',
    'SubmarineSignature',
    'NavalCommand',
    'BorderZone',
    'SUBMARINE_DATABASE'
]
