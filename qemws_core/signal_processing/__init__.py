"""
Signal Processing Subsystem
Advanced signal processing for QEMWS

This subsystem implements:
- Digital holography processing
- GPU-accelerated computations
- FPGA interface for real-time processing
- Matched filter pulse compression
"""

from .holography import DigitalHolographyProcessor, HologramData
from .gpu_processing import GPUProcessor, GPUPipeline
from .fpga_interface import FPGAInterface, FPGAStatus
from .matched_filter import MatchedFilterProcessor, PulseCompressor
from .signal_core import SignalProcessingCore

# Aliases for backwards compatibility
DigitalHolography = DigitalHolographyProcessor
MatchedFilter = MatchedFilterProcessor

__all__ = [
    'DigitalHolographyProcessor',
    'HologramData',
    'GPUProcessor',
    'GPUPipeline',
    'FPGAInterface',
    'FPGAStatus',
    'MatchedFilterProcessor',
    'PulseCompressor',
    'SignalProcessingCore',
    # Aliases
    'DigitalHolography',
    'MatchedFilter'
]
