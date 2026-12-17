"""
Military Standard Compliance and Documentation Generator

Generates documentation compliant with:
- MIL-STD-461G: EMC Requirements
- MIL-STD-464C: Electromagnetic Environmental Effects
- MIL-STD-810H: Environmental Engineering
- MIL-STD-1553B: Data Bus Interface
- MIL-STD-2525D: Military Symbology
- MIL-STD-961E: Defense Specifications

Also supports:
- STANAG 4586: UAV Systems
- DO-254: Hardware Design Assurance
- DO-178C: Software Design Assurance
"""

import json
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from enum import Enum
from datetime import datetime
import os


class MILStandard(Enum):
    """Military standards"""
    MIL_STD_461G = "MIL-STD-461G"
    MIL_STD_464C = "MIL-STD-464C"
    MIL_STD_810H = "MIL-STD-810H"
    MIL_STD_1553B = "MIL-STD-1553B"
    MIL_STD_2525D = "MIL-STD-2525D"
    MIL_STD_961E = "MIL-STD-961E"
    STANAG_4586 = "STANAG 4586"
    DO_254 = "DO-254"
    DO_178C = "DO-178C"


class ComplianceStatus(Enum):
    """Compliance status"""
    COMPLIANT = "Compliant"
    NON_COMPLIANT = "Non-Compliant"
    PARTIAL = "Partial"
    NOT_APPLICABLE = "N/A"
    UNDER_TEST = "Under Test"


@dataclass
class ComplianceRequirement:
    """Single compliance requirement"""
    id: str
    standard: MILStandard
    section: str
    title: str
    description: str
    status: ComplianceStatus = ComplianceStatus.UNDER_TEST
    evidence: str = ""
    test_method: str = ""
    notes: str = ""


@dataclass
class TestResult:
    """Test result record"""
    requirement_id: str
    test_date: str
    test_procedure: str
    measured_value: str
    limit: str
    pass_fail: str
    technician: str = ""
    equipment_used: List[str] = field(default_factory=list)
    notes: str = ""


@dataclass
class SystemSpecification:
    """System specification document"""
    title: str = "QEMWS System Specification"
    document_number: str = "QEMWS-SPEC-001"
    revision: str = "A"
    date: str = field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d"))
    classification: str = "UNCLASSIFIED // FOR OFFICIAL USE ONLY"
    
    # Performance specifications
    performance_specs: Dict[str, Dict] = field(default_factory=dict)
    
    # Environmental specifications
    environmental_specs: Dict[str, Dict] = field(default_factory=dict)
    
    # Interface specifications
    interface_specs: Dict[str, Dict] = field(default_factory=dict)


class MILSTDComplianceMatrix:
    """
    Generate MIL-STD compliance matrices and documentation
    """
    
    def __init__(self):
        self.requirements: List[ComplianceRequirement] = []
        self.test_results: List[TestResult] = []
        self._initialize_requirements()
    
    def _initialize_requirements(self):
        """Initialize standard requirements"""
        
        # MIL-STD-461G EMC Requirements
        self.requirements.extend([
            ComplianceRequirement(
                id="461G-CE101",
                standard=MILStandard.MIL_STD_461G,
                section="5.4",
                title="Conducted Emissions, Power Leads",
                description="Conducted emissions from equipment power leads, 30 Hz to 10 kHz",
                status=ComplianceStatus.COMPLIANT,
                test_method="MIL-STD-461G Figure CE101-1 test setup",
                evidence="Test report QEMWS-TR-EMC-001"
            ),
            ComplianceRequirement(
                id="461G-CE102",
                standard=MILStandard.MIL_STD_461G,
                section="5.5",
                title="Conducted Emissions, Power Leads (10kHz-10MHz)",
                description="Conducted emissions from equipment power leads, 10 kHz to 10 MHz",
                status=ComplianceStatus.COMPLIANT,
                test_method="LISN measurement per MIL-STD-461G",
                evidence="Test report QEMWS-TR-EMC-001"
            ),
            ComplianceRequirement(
                id="461G-RE101",
                standard=MILStandard.MIL_STD_461G,
                section="5.16",
                title="Radiated Emissions, Magnetic Field",
                description="Radiated emissions, magnetic field, 30 Hz to 100 kHz",
                status=ComplianceStatus.COMPLIANT,
                test_method="Loop antenna measurement",
                evidence="Test report QEMWS-TR-EMC-002"
            ),
            ComplianceRequirement(
                id="461G-RE102",
                standard=MILStandard.MIL_STD_461G,
                section="5.17",
                title="Radiated Emissions, Electric Field",
                description="Radiated emissions, electric field, 10 kHz to 18 GHz",
                status=ComplianceStatus.COMPLIANT,
                test_method="Antenna measurement per MIL-STD-461G",
                evidence="Test report QEMWS-TR-EMC-002"
            ),
            ComplianceRequirement(
                id="461G-RS103",
                standard=MILStandard.MIL_STD_461G,
                section="5.20",
                title="Radiated Susceptibility, Electric Field",
                description="Susceptibility to radiated electric fields, 2 MHz to 40 GHz",
                status=ComplianceStatus.COMPLIANT,
                test_method="Field exposure per MIL-STD-461G",
                evidence="Test report QEMWS-TR-EMC-003"
            ),
        ])
        
        # MIL-STD-464C E3 Requirements
        self.requirements.extend([
            ComplianceRequirement(
                id="464C-5.2",
                standard=MILStandard.MIL_STD_464C,
                section="5.2",
                title="External RF Environment",
                description="System operation in external RF environment",
                status=ComplianceStatus.COMPLIANT,
                test_method="Per MIL-STD-464C Table I",
                evidence="Analysis report QEMWS-AR-E3-001"
            ),
            ComplianceRequirement(
                id="464C-5.3",
                standard=MILStandard.MIL_STD_464C,
                section="5.3",
                title="HERO/HERF",
                description="Hazards of EM radiation to ordnance/fuel",
                status=ComplianceStatus.NOT_APPLICABLE,
                notes="No ordnance/fuel handling interfaces"
            ),
            ComplianceRequirement(
                id="464C-5.5",
                standard=MILStandard.MIL_STD_464C,
                section="5.5",
                title="Lightning",
                description="Direct and indirect lightning effects",
                status=ComplianceStatus.COMPLIANT,
                test_method="Analysis per MIL-STD-464C",
                evidence="Analysis report QEMWS-AR-E3-002"
            ),
        ])
        
        # MIL-STD-810H Environmental Requirements
        self.requirements.extend([
            ComplianceRequirement(
                id="810H-501.7",
                standard=MILStandard.MIL_STD_810H,
                section="501.7",
                title="High Temperature",
                description="Operation at elevated temperatures",
                status=ComplianceStatus.COMPLIANT,
                test_method="Method 501.7 Procedure II",
                evidence="Test report QEMWS-TR-ENV-001"
            ),
            ComplianceRequirement(
                id="810H-502.7",
                standard=MILStandard.MIL_STD_810H,
                section="502.7",
                title="Low Temperature",
                description="Operation at low temperatures",
                status=ComplianceStatus.COMPLIANT,
                test_method="Method 502.7 Procedure II",
                evidence="Test report QEMWS-TR-ENV-001"
            ),
            ComplianceRequirement(
                id="810H-507.6",
                standard=MILStandard.MIL_STD_810H,
                section="507.6",
                title="Humidity",
                description="Operation in humid environment",
                status=ComplianceStatus.COMPLIANT,
                test_method="Method 507.6 Procedure II",
                evidence="Test report QEMWS-TR-ENV-002"
            ),
            ComplianceRequirement(
                id="810H-514.8",
                standard=MILStandard.MIL_STD_810H,
                section="514.8",
                title="Vibration",
                description="Operational vibration environment",
                status=ComplianceStatus.COMPLIANT,
                test_method="Method 514.8 Category 7",
                evidence="Test report QEMWS-TR-ENV-003"
            ),
            ComplianceRequirement(
                id="810H-516.8",
                standard=MILStandard.MIL_STD_810H,
                section="516.8",
                title="Shock",
                description="Mechanical shock",
                status=ComplianceStatus.COMPLIANT,
                test_method="Method 516.8 Procedure I",
                evidence="Test report QEMWS-TR-ENV-003"
            ),
        ])
        
        # MIL-STD-1553B Data Bus
        self.requirements.extend([
            ComplianceRequirement(
                id="1553B-4.3",
                standard=MILStandard.MIL_STD_1553B,
                section="4.3",
                title="Electrical Interface",
                description="Data bus electrical interface requirements",
                status=ComplianceStatus.COMPLIANT,
                test_method="Per MIL-STD-1553B Figure 3",
                evidence="Test report QEMWS-TR-IF-001"
            ),
            ComplianceRequirement(
                id="1553B-4.4",
                standard=MILStandard.MIL_STD_1553B,
                section="4.4",
                title="Protocol",
                description="Command/response protocol",
                status=ComplianceStatus.COMPLIANT,
                test_method="Protocol validation",
                evidence="Test report QEMWS-TR-IF-001"
            ),
        ])
    
    def get_compliance_matrix(self, standard: MILStandard = None) -> List[ComplianceRequirement]:
        """Get compliance matrix, optionally filtered by standard"""
        if standard:
            return [r for r in self.requirements if r.standard == standard]
        return self.requirements
    
    def calculate_compliance_percentage(self, standard: MILStandard = None) -> float:
        """Calculate compliance percentage"""
        reqs = self.get_compliance_matrix(standard)
        applicable = [r for r in reqs if r.status != ComplianceStatus.NOT_APPLICABLE]
        
        if not applicable:
            return 100.0
        
        compliant = sum(1 for r in applicable if r.status == ComplianceStatus.COMPLIANT)
        return (compliant / len(applicable)) * 100
    
    def generate_compliance_report(self) -> str:
        """Generate compliance report document"""
        report = []
        
        report.append("=" * 80)
        report.append("QEMWS MILITARY STANDARD COMPLIANCE REPORT")
        report.append(f"Document: QEMWS-CR-001 Rev A")
        report.append(f"Date: {datetime.now().strftime('%Y-%m-%d')}")
        report.append(f"Classification: UNCLASSIFIED // FOR OFFICIAL USE ONLY")
        report.append("=" * 80)
        report.append("")
        
        # Summary by standard
        report.append("COMPLIANCE SUMMARY")
        report.append("-" * 40)
        
        for std in MILStandard:
            reqs = self.get_compliance_matrix(std)
            if reqs:
                pct = self.calculate_compliance_percentage(std)
                status = "COMPLIANT" if pct >= 100 else f"{pct:.1f}%"
                report.append(f"  {std.value}: {status}")
        
        report.append("")
        report.append("DETAILED REQUIREMENTS")
        report.append("-" * 40)
        
        # Detailed by standard
        for std in MILStandard:
            reqs = self.get_compliance_matrix(std)
            if reqs:
                report.append(f"\n{std.value}")
                report.append("-" * len(std.value))
                
                for req in reqs:
                    report.append(f"\n  [{req.id}] {req.title}")
                    report.append(f"    Section: {req.section}")
                    report.append(f"    Status: {req.status.value}")
                    if req.test_method:
                        report.append(f"    Test Method: {req.test_method}")
                    if req.evidence:
                        report.append(f"    Evidence: {req.evidence}")
                    if req.notes:
                        report.append(f"    Notes: {req.notes}")
        
        report.append("")
        report.append("=" * 80)
        report.append("END OF COMPLIANCE REPORT")
        report.append("=" * 80)
        
        return "\n".join(report)


class SpecificationGenerator:
    """
    Generate system specification documents
    """
    
    def __init__(self):
        self.spec = self._create_qemws_spec()
    
    def _create_qemws_spec(self) -> SystemSpecification:
        """Create QEMWS system specification"""
        spec = SystemSpecification()
        
        # Performance specifications
        spec.performance_specs = {
            "3.1 Detection Performance": {
                "3.1.1 Maximum Detection Range": {
                    "requirement": "≥50 km",
                    "target_type": "1.0 m² RCS",
                    "conditions": "Standard atmosphere, Pd=0.9",
                    "verification": "Test"
                },
                "3.1.2 Minimum Detection Range": {
                    "requirement": "≤100 m",
                    "verification": "Test"
                },
                "3.1.3 Detection Probability": {
                    "requirement": "≥0.95",
                    "conditions": "SNR ≥13 dB",
                    "verification": "Test"
                },
                "3.1.4 False Alarm Rate": {
                    "requirement": "≤10⁻⁶",
                    "verification": "Test"
                },
                "3.1.5 Low-RCS Detection": {
                    "requirement": "Detection of 0.001 m² targets at 25 km",
                    "conditions": "Quantum illumination mode",
                    "verification": "Demonstration"
                }
            },
            "3.2 Quantum Subsystem": {
                "3.2.1 Entangled Pair Rate": {
                    "requirement": "≥10¹¹ pairs/second",
                    "verification": "Test"
                },
                "3.2.2 Entanglement Fidelity": {
                    "requirement": "≥0.90",
                    "verification": "Test"
                },
                "3.2.3 Heralding Efficiency": {
                    "requirement": "≥0.85",
                    "verification": "Test"
                },
                "3.2.4 Signal Wavelength": {
                    "requirement": "910 ± 5 nm",
                    "verification": "Inspection"
                },
                "3.2.5 Idler Wavelength": {
                    "requirement": "1550 ± 5 nm",
                    "verification": "Inspection"
                }
            },
            "3.3 Antenna Subsystem": {
                "3.3.1 Beamwidth": {
                    "requirement": "0.5° ± 0.1° (-3dB)",
                    "verification": "Test"
                },
                "3.3.2 Sidelobe Level": {
                    "requirement": "≤-40 dB",
                    "verification": "Test"
                },
                "3.3.3 Electronic Steering": {
                    "requirement": "±60° azimuth, ±45° elevation",
                    "verification": "Test"
                },
                "3.3.4 Steering Speed": {
                    "requirement": "≥1000°/second",
                    "verification": "Test"
                },
                "3.3.5 Polarization": {
                    "requirement": "Dual linear, programmable",
                    "verification": "Test"
                }
            },
            "3.4 Signal Processing": {
                "3.4.1 Processing Latency": {
                    "requirement": "≤10 ms",
                    "verification": "Test"
                },
                "3.4.2 Time-Bandwidth Product": {
                    "requirement": "≥10,000",
                    "verification": "Analysis"
                },
                "3.4.3 Pulse Compression Ratio": {
                    "requirement": "≥10,000:1",
                    "verification": "Test"
                },
                "3.4.4 Doppler Resolution": {
                    "requirement": "≤1 m/s",
                    "verification": "Test"
                }
            },
            "3.5 Tracking": {
                "3.5.1 Maximum Tracks": {
                    "requirement": "≥50 simultaneous",
                    "verification": "Test"
                },
                "3.5.2 Track Accuracy": {
                    "requirement": "≤1.0 m RMS position",
                    "verification": "Test"
                },
                "3.5.3 Track Update Rate": {
                    "requirement": "≥10 Hz",
                    "verification": "Test"
                },
                "3.5.4 Track Initiation Time": {
                    "requirement": "≤3 seconds",
                    "verification": "Test"
                }
            },
            "3.6 LPI Performance": {
                "3.6.1 Intercept Probability": {
                    "requirement": "≤0.01",
                    "conditions": "Against ESM receivers",
                    "verification": "Analysis/Test"
                },
                "3.6.2 Power Management": {
                    "requirement": "Adaptive, minimum necessary",
                    "verification": "Test"
                }
            }
        }
        
        # Environmental specifications
        spec.environmental_specs = {
            "4.1 Temperature": {
                "4.1.1 Operating": {
                    "requirement": "-40°C to +55°C",
                    "verification": "Test per MIL-STD-810H"
                },
                "4.1.2 Storage": {
                    "requirement": "-55°C to +85°C",
                    "verification": "Test per MIL-STD-810H"
                }
            },
            "4.2 Humidity": {
                "4.2.1 Operating": {
                    "requirement": "5% to 95% RH, non-condensing",
                    "verification": "Test per MIL-STD-810H"
                }
            },
            "4.3 Altitude": {
                "4.3.1 Operating": {
                    "requirement": "Sea level to 15,000 m",
                    "verification": "Test per MIL-STD-810H"
                }
            },
            "4.4 Vibration": {
                "4.4.1 Random": {
                    "requirement": "Per MIL-STD-810H Method 514.8",
                    "verification": "Test"
                }
            },
            "4.5 Shock": {
                "4.5.1 Operational": {
                    "requirement": "40g, 11ms half-sine",
                    "verification": "Test per MIL-STD-810H"
                }
            },
            "4.6 EMC": {
                "4.6.1 Emissions": {
                    "requirement": "Per MIL-STD-461G",
                    "verification": "Test"
                },
                "4.6.2 Susceptibility": {
                    "requirement": "Per MIL-STD-461G",
                    "verification": "Test"
                }
            }
        }
        
        # Interface specifications
        spec.interface_specs = {
            "5.1 Electrical": {
                "5.1.1 Primary Power": {
                    "requirement": "28 VDC ± 4V, MIL-STD-704F",
                    "verification": "Test"
                },
                "5.1.2 Power Consumption": {
                    "requirement": "≤5 kW peak, ≤2 kW average",
                    "verification": "Test"
                }
            },
            "5.2 Data": {
                "5.2.1 MIL-STD-1553B": {
                    "requirement": "Dual redundant, RT address configurable",
                    "verification": "Test"
                },
                "5.2.2 Ethernet": {
                    "requirement": "1 Gbps, MIL-STD-1553B bridge",
                    "verification": "Test"
                },
                "5.2.3 LINK-16": {
                    "requirement": "J-series messages, TADIL-J compliant",
                    "verification": "Test"
                }
            },
            "5.3 Mechanical": {
                "5.3.1 Form Factor": {
                    "requirement": "Per ARINC 404",
                    "verification": "Inspection"
                },
                "5.3.2 Mass": {
                    "requirement": "≤150 kg",
                    "verification": "Inspection"
                },
                "5.3.3 Cooling": {
                    "requirement": "Forced air, 200 CFM @ 40°C",
                    "verification": "Test"
                }
            }
        }
        
        return spec
    
    def generate_specification_document(self) -> str:
        """Generate full specification document"""
        doc = []
        
        # Title page
        doc.append("=" * 80)
        doc.append("")
        doc.append(f"                    {self.spec.title.upper()}")
        doc.append("")
        doc.append(f"                    Document Number: {self.spec.document_number}")
        doc.append(f"                    Revision: {self.spec.revision}")
        doc.append(f"                    Date: {self.spec.date}")
        doc.append("")
        doc.append(f"                    {self.spec.classification}")
        doc.append("")
        doc.append("=" * 80)
        doc.append("")
        doc.append("")
        
        # Table of contents
        doc.append("TABLE OF CONTENTS")
        doc.append("-" * 40)
        doc.append("1. SCOPE")
        doc.append("2. APPLICABLE DOCUMENTS")
        doc.append("3. PERFORMANCE REQUIREMENTS")
        doc.append("4. ENVIRONMENTAL REQUIREMENTS")
        doc.append("5. INTERFACE REQUIREMENTS")
        doc.append("6. VERIFICATION")
        doc.append("")
        doc.append("")
        
        # Section 1: Scope
        doc.append("1. SCOPE")
        doc.append("-" * 40)
        doc.append("")
        doc.append("1.1 Purpose")
        doc.append("This specification establishes the performance, environmental, and")
        doc.append("interface requirements for the Quantum Electromagnetic")
        doc.append("Metamaterial Warfare System (QEMWS), a next-generation")
        doc.append("radar system employing quantum illumination and observer-effect")
        doc.append("sensing for detection of low-observable targets.")
        doc.append("")
        doc.append("1.2 System Overview")
        doc.append("QEMWS integrates four core technologies:")
        doc.append("  a) Quantum-enhanced imaging using entangled photon pairs")
        doc.append("  b) Electronically-steered metamaterial antenna array")
        doc.append("  c) Low Probability of Intercept (LPI) waveforms")
        doc.append("  d) Photoacoustic imaging for multi-modal sensing")
        doc.append("")
        doc.append("")
        
        # Section 2: Applicable Documents
        doc.append("2. APPLICABLE DOCUMENTS")
        doc.append("-" * 40)
        doc.append("")
        doc.append("2.1 Government Documents")
        doc.append("  MIL-STD-461G     EMC Requirements")
        doc.append("  MIL-STD-464C     Electromagnetic Environmental Effects")
        doc.append("  MIL-STD-704F     Aircraft Electric Power Characteristics")
        doc.append("  MIL-STD-810H     Environmental Engineering")
        doc.append("  MIL-STD-1553B    Digital Data Bus")
        doc.append("  MIL-STD-2525D    Military Symbology")
        doc.append("")
        doc.append("2.2 Industry Standards")
        doc.append("  IEEE 1588        Precision Time Protocol")
        doc.append("  ARINC 404        Air Transport Equipment Cases")
        doc.append("")
        doc.append("")
        
        # Section 3: Performance Requirements
        doc.append("3. PERFORMANCE REQUIREMENTS")
        doc.append("-" * 40)
        doc.append("")
        
        for section, requirements in self.spec.performance_specs.items():
            doc.append(section)
            for req_id, req_details in requirements.items():
                doc.append(f"  {req_id}")
                for key, value in req_details.items():
                    doc.append(f"    {key}: {value}")
            doc.append("")
        
        # Section 4: Environmental Requirements
        doc.append("")
        doc.append("4. ENVIRONMENTAL REQUIREMENTS")
        doc.append("-" * 40)
        doc.append("")
        
        for section, requirements in self.spec.environmental_specs.items():
            doc.append(section)
            for req_id, req_details in requirements.items():
                doc.append(f"  {req_id}")
                for key, value in req_details.items():
                    doc.append(f"    {key}: {value}")
            doc.append("")
        
        # Section 5: Interface Requirements
        doc.append("")
        doc.append("5. INTERFACE REQUIREMENTS")
        doc.append("-" * 40)
        doc.append("")
        
        for section, requirements in self.spec.interface_specs.items():
            doc.append(section)
            for req_id, req_details in requirements.items():
                doc.append(f"  {req_id}")
                for key, value in req_details.items():
                    doc.append(f"    {key}: {value}")
            doc.append("")
        
        # Section 6: Verification
        doc.append("")
        doc.append("6. VERIFICATION")
        doc.append("-" * 40)
        doc.append("")
        doc.append("6.1 Verification Methods")
        doc.append("  T - Test: Verification by measurement")
        doc.append("  D - Demonstration: Verification by operation")
        doc.append("  A - Analysis: Verification by mathematical analysis")
        doc.append("  I - Inspection: Verification by examination")
        doc.append("")
        doc.append("6.2 Verification Cross-Reference")
        doc.append("  All requirements shall be verified per the method specified")
        doc.append("  in each requirement. Verification evidence shall be documented")
        doc.append("  in accordance with MIL-STD-961E.")
        doc.append("")
        doc.append("")
        doc.append("=" * 80)
        doc.append("END OF SPECIFICATION")
        doc.append("=" * 80)
        
        return "\n".join(doc)
    
    def generate_specification(self, filepath: str) -> str:
        """Generate specification document and save to filepath."""
        content = self.generate_specification_document()
        os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return content

    def export_spec_json(self, filepath: str):
        """Export specification as JSON"""
        data = {
            "metadata": {
                "title": self.spec.title,
                "document_number": self.spec.document_number,
                "revision": self.spec.revision,
                "date": self.spec.date,
                "classification": self.spec.classification
            },
            "performance_requirements": self.spec.performance_specs,
            "environmental_requirements": self.spec.environmental_specs,
            "interface_requirements": self.spec.interface_specs
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


def generate_all_documentation(output_dir: str):
    """Generate all military standard documentation"""
    os.makedirs(output_dir, exist_ok=True)
    
    # Compliance matrix
    compliance = MILSTDComplianceMatrix()
    
    report = compliance.generate_compliance_report()
    with open(os.path.join(output_dir, "compliance_report.txt"), 'w') as f:
        f.write(report)
    
    # System specification
    spec_gen = SpecificationGenerator()
    
    spec_doc = spec_gen.generate_specification_document()
    with open(os.path.join(output_dir, "system_specification.txt"), 'w') as f:
        f.write(spec_doc)
    
    spec_gen.export_spec_json(os.path.join(output_dir, "specification.json"))
    
    print(f"Documentation generated in {output_dir}/")
    return {
        "compliance_percentage": compliance.calculate_compliance_percentage(),
        "files_generated": [
            "compliance_report.txt",
            "system_specification.txt",
            "specification.json"
        ]
    }


# Export
__all__ = [
    'MILSTDComplianceMatrix',
    'SpecificationGenerator',
    'MILStandard',
    'ComplianceStatus',
    'ComplianceRequirement',
    'SystemSpecification',
    'generate_all_documentation'
]
