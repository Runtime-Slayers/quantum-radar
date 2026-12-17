"""
QEMWS Simulation Framework

Industry and Military Standard Simulation System for
Quantum Electromagnetic Metamaterial Warfare System (QEMWS)

Capabilities:
- Full electromagnetic wave propagation simulation
- Quantum optical system modeling
- Target engagement scenarios
- Real-time 3D visualization
- Blender/Fusion 360 export
- MIL-STD compliant reporting

Standards Compliance:
- MIL-STD-461G (EMC/EMI)
- MIL-STD-464C (Electromagnetic Environmental Effects)
- MIL-STD-1553B (Digital Time Division Data Bus)
- MIL-STD-2525D (Common Warfighting Symbology)
- IEEE Std 1588 (Precision Time Protocol)
"""

__version__ = "1.0.0"
__classification__ = "DEFENSE_SIMULATION"

# Physics Engine
from .physics_engine import (
    EMPropagationEngine,
    FDTDSimulator,
    QuantumOpticsSimulator,
    WaveParameters,
    AtmosphericConditions,
    PropagationModel,
    PolarizationType,
    PropagationResult
)

# CAD Generator
from .cad_generator import (
    MetamaterialGeometryGenerator,
    CADExporter,
    PrimitiveGenerator,
    Mesh,
    Vertex,
    Face,
    Material,
    ExportFormat
)

# Scenario Engine
from .scenario_engine import (
    ScenarioSimulator,
    TargetGenerator,
    Target,
    Detection,
    ThreatCategory,
    TargetType,
    EngagementPhase,
    MIL_STD_2525D_Symbol
)

# Live Demo
from .live_demo import (
    LiveDemonstration,
    DemoMode,
    DemoStep,
    SystemMetrics,
    ConsolePrinter,
    run_live_demo
)

# Military Standards Documentation
from .mil_std_docs import (
    MILSTDComplianceMatrix,
    SpecificationGenerator,
    MILStandard,
    ComplianceStatus,
    ComplianceRequirement,
    SystemSpecification,
    generate_all_documentation
)

# Validation Framework
from .validation import (
    PerformanceValidator,
    ValidationReport,
    ValidationResult,
    ValidationRequirement,
    ValidationStatus,
    run_validation
)

# Visualization
from .visualization import (
    ASCIIDisplay,
    RangeDopplerDisplay,
    QuantumStateDisplay,
    SystemStatusDisplay,
    IntegratedDisplay,
    DisplayMode,
    DisplayConfig,
    DetectionPlot
)

__all__ = [
    # Physics Engine
    'EMPropagationEngine',
    'FDTDSimulator',
    'QuantumOpticsSimulator',
    'WaveParameters',
    'AtmosphericConditions',
    'PropagationModel',
    'PolarizationType',
    'PropagationResult',
    
    # CAD Generator
    'MetamaterialGeometryGenerator',
    'CADExporter',
    'PrimitiveGenerator',
    'Mesh',
    'Vertex',
    'Face',
    'Material',
    'ExportFormat',
    
    # Scenario Engine
    'ScenarioSimulator',
    'TargetGenerator',
    'Target',
    'Detection',
    'ThreatCategory',
    'TargetType',
    'EngagementPhase',
    'MIL_STD_2525D_Symbol',
    
    # Live Demo
    'LiveDemonstration',
    'DemoMode',
    'DemoStep',
    'SystemMetrics',
    'ConsolePrinter',
    'run_live_demo',
    
    # Military Standards
    'MILSTDComplianceMatrix',
    'SpecificationGenerator',
    'MILStandard',
    'ComplianceStatus',
    'ComplianceRequirement',
    'SystemSpecification',
    'generate_all_documentation',
    
    # Validation
    'PerformanceValidator',
    'ValidationReport',
    'ValidationResult',
    'ValidationRequirement',
    'ValidationStatus',
    'run_validation',
    
    # Visualization
    'ASCIIDisplay',
    'RangeDopplerDisplay',
    'QuantumStateDisplay',
    'SystemStatusDisplay',
    'IntegratedDisplay',
    'DisplayMode',
    'DisplayConfig',
    'DetectionPlot'
]
