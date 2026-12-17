"""
QEMWS Core Package
Quantum Electromagnetic Metamaterial Warfare System

Revolutionary defense sensing technology combining:
- Quantum Imaging with Undetected Photons
- Metamaterial Beam Steering & Stealth
- Low Probability of Intercept Waveforms
- Photoacoustic Absorption Mapping

Architecture:
    qemws_core/
    ├── quantum/           - Quantum imaging (SPDC, coincidence, distillation)
    ├── metamaterial/      - Beam steering, phased array, absorber
    ├── lpi/               - LPI waveforms, frequency hopping
    ├── photoacoustic/     - Through-material sensing
    ├── signal_processing/ - Holography, GPU processing, FPGA
    ├── tracking/          - Multi-target tracking, threat assessment
    ├── network/           - C4ISR, LINK-16, sensor networks
    ├── visualization/     - 3D display, MIL-STD-2525 symbology
    ├── quantum_hw/        - IBM Quantum integration
    └── utils/             - Constants, math, transforms, logging

Performance Specifications:
    - 25-50 km tracking range
    - <0.01 detection probability
    - 250:1 noise rejection ratio
    - 0.5° beamwidth, -40dB sidelobes
    - ±60° electronic beam steering
    - 10,000 time-bandwidth product

Reference:
    QEMWS Document - Quantum Electromagnetic Metamaterial Warfare System
    BRR - Advanced Sensor Technology Division
"""

__version__ = "1.0.0"
__author__ = "BRR - Advanced Sensor Technology Division"
__classification__ = "DEFENSE_GRADE"

# Core system
from .qemws_system import QEMWS

# Quantum imaging subsystem
from .quantum import (
    QuantumImagingCore,
    SPDCSource,
    QuantumCamera,
    EntanglementVerifier,
    DistillationProtocol
)

# Metamaterial antenna subsystem
from .metamaterial import (
    MetamaterialAntennaSystem,
    BeamSteeringController,
    PhasedArrayAntenna,
    MetamaterialAbsorber
)

# Alias for backwards compatibility
PhasedArrayController = PhasedArrayAntenna

# LPI waveform subsystem
from .lpi import (
    LPISubsystem,
    LPIWaveformGenerator,
    FrequencyHopping,
    PhaseCoding,
    StealthAnalyzer
)

# Photoacoustic subsystem
from .photoacoustic import (
    PhotoacousticEngine,
    PhotoacousticArray,
    AcousticTransmission,
    ImageReconstructor
)

# Signal processing subsystem
from .signal_processing import (
    SignalProcessingCore,
    DigitalHolography,
    GPUProcessor,
    FPGAInterface,
    MatchedFilter
)

# Tracking subsystem
from .tracking import (
    TrackingEngine,
    TrackingConfig,
    MultiTargetTracker,
    MTTConfig,
    Track,
    TrackState,
    KalmanFilter,
    ExtendedKalmanFilter,
    UnscentedKalmanFilter,
    TrackFusion,
    FusionConfig,
    ThreatAssessment,
    ThreatLevel,
    ThreatCategory
)

# Network integration
from .network import (
    NetworkController,
    NetworkConfig,
    C4ISRInterface,
    Link16Interface,
    SensorNetwork
)

# Visualization
from .visualization import (
    Display3D,
    DisplayConfig,
    TrackDisplay,
    ThreatVisualization,
    SystemDashboard
)

# IBM Quantum hardware
from .quantum_hw import (
    IBMQuantumService,
    QEMWSCircuits,
    QuantumExecutor,
    ErrorMitigation
)

__all__ = [
    # Core
    'QEMWS',
    
    # Quantum
    'QuantumImagingCore',
    'SPDCSource',
    'QuantumCamera',
    'EntanglementVerifier',
    'DistillationProtocol',
    
    # Metamaterial
    'MetamaterialAntennaSystem',
    'BeamSteeringController',
    'PhasedArrayController',
    'MetamaterialAbsorber',
    
    # LPI
    'LPISubsystem',
    'LPIWaveformGenerator',
    'FrequencyHopping',
    'PhaseCoding',
    'StealthAnalyzer',
    
    # Photoacoustic
    'PhotoacousticEngine',
    'PhotoacousticArray',
    'AcousticTransmission',
    'ImageReconstructor',
    
    # Signal Processing
    'SignalProcessingCore',
    'DigitalHolography',
    'GPUProcessor',
    'FPGAInterface',
    'MatchedFilter',
    
    # Tracking
    'TrackingEngine',
    'TrackingConfig',
    'MultiTargetTracker',
    'MTTConfig',
    'Track',
    'TrackState',
    'KalmanFilter',
    'ExtendedKalmanFilter',
    'UnscentedKalmanFilter',
    'TrackFusion',
    'FusionConfig',
    'ThreatAssessment',
    'ThreatLevel',
    'ThreatCategory',
    
    # Network
    'NetworkController',
    'NetworkConfig',
    'C4ISRInterface',
    'Link16Interface',
    'SensorNetwork',
    
    # Visualization
    'Display3D',
    'DisplayConfig',
    'TrackDisplay',
    'ThreatVisualization',
    'SystemDashboard',
    
    # Quantum Hardware
    'IBMQuantumService',
    'QEMWSCircuits',
    'QuantumExecutor',
    'ErrorMitigation',
]
