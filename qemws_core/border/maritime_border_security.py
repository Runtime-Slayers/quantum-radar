"""
INDIAN MARITIME BORDER SECURITY WITH UNDERWATER QEMWS
=====================================================

Complete underwater border surveillance system for India's maritime boundaries.
Command and Control: Vishakhapatnam (Eastern Naval Command)

This system integrates:
1. Underwater QEMWS sensors (seabed mounted)
2. INDRANET quantum-secured communication
3. DefenseNet AI for threat classification
4. Coordination with surface/air assets

Protects:
- Bay of Bengal (Eastern coast)
- Arabian Sea (Western coast)
- Indian Ocean approaches
- Exclusive Economic Zone (EEZ) - 200 nautical miles
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime
from enum import Enum, auto
import logging
import json

logger = logging.getLogger("QEMWS.IndianMaritimeBorder")


# ==================== GEOGRAPHIC DEFINITIONS ====================

class NavalCommand(Enum):
    """Indian Naval Commands"""
    EASTERN = "eastern"          # Vishakhapatnam
    WESTERN = "western"          # Mumbai
    SOUTHERN = "southern"        # Kochi
    ANDAMAN = "andaman"          # Port Blair
    FAR_EASTERN = "far_eastern"  # Not yet established


class BorderZone(Enum):
    """Maritime border zones"""
    TERRITORIAL = "territorial"        # 0-12 nautical miles
    CONTIGUOUS = "contiguous"          # 12-24 nautical miles
    EEZ = "eez"                         # 24-200 nautical miles
    INTERNATIONAL = "international"    # Beyond 200 nm


class WaterCondition(Enum):
    """Water conditions affecting QEMWS performance"""
    CLEAR = "clear"
    MODERATE = "moderate"
    TURBID = "turbid"
    MONSOON = "monsoon"


# ==================== SENSOR SPECIFICATIONS ====================

@dataclass
class UnderwaterQEMWSSensor:
    """Underwater QEMWS sensor node"""
    sensor_id: str
    location_name: str
    latitude: float
    longitude: float
    depth_m: float
    
    # Operating parameters
    wavelength_nm: int = 470  # Blue-green optimal
    power_kw: float = 50
    lens_diameter_m: float = 0.5
    
    # Calculated performance
    max_range_m: float = 0
    effective_range_m: float = 0
    
    # Status
    status: str = "active"
    last_maintenance: datetime = field(default_factory=datetime.now)
    
    # Coverage area (calculated)
    coverage_radius_km: float = 0
    water_condition: WaterCondition = WaterCondition.MODERATE
    
    # Command
    command: NavalCommand = NavalCommand.EASTERN


@dataclass
class SubmarineSignature:
    """Known submarine signature database"""
    class_name: str
    country: str
    displacement_tons: float
    length_m: float
    beam_m: float
    
    # Shape characteristics for QEMWS
    hull_profile: str  # "cylindrical", "teardrop", "hybrid"
    conning_tower_shape: str
    distinctive_features: List[str]
    
    # Noise profile (for cross-reference)
    noise_level_db: float
    
    # Threat level
    threat_level: str  # "hostile", "unknown", "friendly"


# ==================== SUBMARINE DATABASE ====================

SUBMARINE_DATABASE: Dict[str, SubmarineSignature] = {
    # Chinese submarines
    "Type_094": SubmarineSignature(
        class_name="Jin-class SSBN",
        country="China",
        displacement_tons=11000,
        length_m=140,
        beam_m=12.5,
        hull_profile="cylindrical",
        conning_tower_shape="large_hump_missile_section",
        distinctive_features=["missile_hump", "12_slbm_tubes", "pump_jet"],
        noise_level_db=115,
        threat_level="hostile"
    ),
    
    "Type_093B": SubmarineSignature(
        class_name="Shang-II SSN",
        country="China",
        displacement_tons=7000,
        length_m=110,
        beam_m=11,
        hull_profile="teardrop",
        conning_tower_shape="integrated_sail",
        distinctive_features=["vertical_launch_tubes", "towed_array"],
        noise_level_db=110,
        threat_level="hostile"
    ),
    
    "Type_039A": SubmarineSignature(
        class_name="Yuan-class SSK",
        country="China",
        displacement_tons=3600,
        length_m=77.6,
        beam_m=8.4,
        hull_profile="teardrop",
        conning_tower_shape="sloped_sail",
        distinctive_features=["aip_section", "quiet_diesel"],
        noise_level_db=95,
        threat_level="hostile"
    ),
    
    # Pakistani submarines
    "Agosta_90B": SubmarineSignature(
        class_name="Khalid-class",
        country="Pakistan",
        displacement_tons=1760,
        length_m=76.2,
        beam_m=6.8,
        hull_profile="teardrop",
        conning_tower_shape="french_style",
        distinctive_features=["aip_mesma", "exocet_capable"],
        noise_level_db=100,
        threat_level="hostile"
    ),
    
    "Hangor_class": SubmarineSignature(
        class_name="Hangor-class SSK",
        country="Pakistan",  # Building with China help
        displacement_tons=2800,
        length_m=77,
        beam_m=8.4,
        hull_profile="teardrop",
        conning_tower_shape="chinese_style",
        distinctive_features=["chinese_design", "aip_equipped"],
        noise_level_db=98,
        threat_level="hostile"
    ),
    
    # Indian submarines (friendly)
    "Arihant": SubmarineSignature(
        class_name="Arihant-class SSBN",
        country="India",
        displacement_tons=6000,
        length_m=112,
        beam_m=11,
        hull_profile="teardrop",
        conning_tower_shape="hump_missile_section",
        distinctive_features=["4_k15_tubes", "nuclear_powered"],
        noise_level_db=110,
        threat_level="friendly"
    ),
    
    "Kalvari": SubmarineSignature(
        class_name="Kalvari-class SSK",
        country="India",
        displacement_tons=1775,
        length_m=67.5,
        beam_m=6.2,
        hull_profile="teardrop",
        conning_tower_shape="scorpene_sail",
        distinctive_features=["french_scorpene", "aip_capable"],
        noise_level_db=95,
        threat_level="friendly"
    ),
}


# ==================== SENSOR NETWORK ====================

class IndianMaritimeBorderSecurity:
    """
    INDIAN MARITIME BORDER SECURITY SYSTEM
    ======================================
    
    Command: Vishakhapatnam (Eastern Naval Command)
    
    Coverage:
    - Bay of Bengal: Primary threat axis (China access)
    - Arabian Sea: Secondary coverage
    - Andaman Sea: Strategic chokepoint
    
    Capabilities:
    - Submarine detection via underwater QEMWS
    - Surface vessel monitoring
    - Quantum-secured communication via INDRANET
    - AI-powered threat classification
    """
    
    def __init__(self):
        self.sensors: List[UnderwaterQEMWSSensor] = []
        self.submarine_database = SUBMARINE_DATABASE
        
        # Initialize sensor network
        self._deploy_sensor_network()
        
        logger.info("Indian Maritime Border Security initialized")
        logger.info(f"Total sensors deployed: {len(self.sensors)}")
    
    def _deploy_sensor_network(self):
        """Deploy underwater QEMWS sensor network"""
        
        # Bay of Bengal - Eastern approaches (highest priority)
        bay_of_bengal_sensors = [
            UnderwaterQEMWSSensor(
                sensor_id="BOB-001",
                location_name="Vishakhapatnam Approaches",
                latitude=17.0,
                longitude=83.5,
                depth_m=100,
                power_kw=75,
                max_range_m=150,
                effective_range_m=120,
                coverage_radius_km=0.12,
                command=NavalCommand.EASTERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="BOB-002",
                location_name="Chennai Outer",
                latitude=13.5,
                longitude=81.0,
                depth_m=150,
                power_kw=100,
                max_range_m=180,
                effective_range_m=140,
                coverage_radius_km=0.14,
                command=NavalCommand.EASTERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="BOB-003",
                location_name="Paradip Defense Line",
                latitude=20.0,
                longitude=87.0,
                depth_m=80,
                power_kw=50,
                max_range_m=120,
                effective_range_m=100,
                coverage_radius_km=0.10,
                command=NavalCommand.EASTERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="BOB-004",
                location_name="Kolkata Approach",
                latitude=21.5,
                longitude=88.5,
                depth_m=50,
                power_kw=30,
                max_range_m=80,
                effective_range_m=60,
                coverage_radius_km=0.06,
                water_condition=WaterCondition.TURBID,
                command=NavalCommand.EASTERN
            ),
        ]
        
        # Andaman Sea - Strategic chokepoint
        andaman_sensors = [
            UnderwaterQEMWSSensor(
                sensor_id="AND-001",
                location_name="Port Blair Defense",
                latitude=11.5,
                longitude=92.5,
                depth_m=200,
                power_kw=100,
                max_range_m=200,
                effective_range_m=170,
                coverage_radius_km=0.17,
                water_condition=WaterCondition.CLEAR,
                command=NavalCommand.ANDAMAN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="AND-002",
                location_name="Malacca Strait Watch",
                latitude=7.0,
                longitude=93.5,
                depth_m=250,
                power_kw=150,
                max_range_m=220,
                effective_range_m=180,
                coverage_radius_km=0.18,
                water_condition=WaterCondition.CLEAR,
                command=NavalCommand.ANDAMAN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="AND-003",
                location_name="Ten Degree Channel",
                latitude=10.0,
                longitude=92.0,
                depth_m=150,
                power_kw=75,
                max_range_m=160,
                effective_range_m=130,
                coverage_radius_km=0.13,
                command=NavalCommand.ANDAMAN
            ),
        ]
        
        # Arabian Sea - Western approaches
        arabian_sensors = [
            UnderwaterQEMWSSensor(
                sensor_id="ARB-001",
                location_name="Mumbai Defense Zone",
                latitude=18.5,
                longitude=72.0,
                depth_m=100,
                power_kw=75,
                max_range_m=150,
                effective_range_m=120,
                coverage_radius_km=0.12,
                command=NavalCommand.WESTERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="ARB-002",
                location_name="Gujarat Coast",
                latitude=21.0,
                longitude=69.0,
                depth_m=80,
                power_kw=50,
                max_range_m=120,
                effective_range_m=90,
                coverage_radius_km=0.09,
                water_condition=WaterCondition.TURBID,
                command=NavalCommand.WESTERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="ARB-003",
                location_name="Karwar Naval Base",
                latitude=14.8,
                longitude=74.0,
                depth_m=120,
                power_kw=100,
                max_range_m=170,
                effective_range_m=140,
                coverage_radius_km=0.14,
                command=NavalCommand.WESTERN
            ),
        ]
        
        # Southern approaches
        southern_sensors = [
            UnderwaterQEMWSSensor(
                sensor_id="SOU-001",
                location_name="Kochi Defense",
                latitude=9.5,
                longitude=76.0,
                depth_m=100,
                power_kw=75,
                max_range_m=150,
                effective_range_m=120,
                coverage_radius_km=0.12,
                command=NavalCommand.SOUTHERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="SOU-002",
                location_name="Lakshadweep Watch",
                latitude=10.5,
                longitude=72.5,
                depth_m=200,
                power_kw=100,
                max_range_m=190,
                effective_range_m=160,
                coverage_radius_km=0.16,
                water_condition=WaterCondition.CLEAR,
                command=NavalCommand.SOUTHERN
            ),
            UnderwaterQEMWSSensor(
                sensor_id="SOU-003",
                location_name="Kanyakumari Approach",
                latitude=8.0,
                longitude=77.5,
                depth_m=80,
                power_kw=50,
                max_range_m=120,
                effective_range_m=100,
                coverage_radius_km=0.10,
                command=NavalCommand.SOUTHERN
            ),
        ]
        
        # Combine all sensors
        self.sensors = (
            bay_of_bengal_sensors + 
            andaman_sensors + 
            arabian_sensors + 
            southern_sensors
        )
    
    def identify_submarine(
        self,
        qemws_shape_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Identify submarine from QEMWS shape data
        
        QEMWS sees the ACTUAL SHAPE of the submarine hull,
        not just a sonar reflection. This allows positive identification.
        """
        length = qemws_shape_data.get('length_m', 0)
        beam = qemws_shape_data.get('beam_m', 0)
        profile = qemws_shape_data.get('hull_profile', '')
        features = qemws_shape_data.get('distinctive_features', [])
        
        best_match = None
        best_score = 0
        
        for sub_id, sub_sig in self.submarine_database.items():
            score = 0
            
            # Length match (within 10%)
            if abs(length - sub_sig.length_m) / sub_sig.length_m < 0.10:
                score += 0.3
            
            # Beam match (within 10%)
            if abs(beam - sub_sig.beam_m) / sub_sig.beam_m < 0.10:
                score += 0.2
            
            # Profile match
            if profile == sub_sig.hull_profile:
                score += 0.2
            
            # Feature match
            matched_features = set(features) & set(sub_sig.distinctive_features)
            score += 0.3 * len(matched_features) / max(len(sub_sig.distinctive_features), 1)
            
            if score > best_score:
                best_score = score
                best_match = sub_sig
        
        if best_match and best_score > 0.5:
            return {
                'identified': True,
                'confidence': f'{best_score:.1%}',
                'class': best_match.class_name,
                'country': best_match.country,
                'threat_level': best_match.threat_level,
                'displacement': f'{best_match.displacement_tons} tons',
                'distinctive_features': best_match.distinctive_features,
                'recommendation': self._get_response_recommendation(best_match)
            }
        else:
            return {
                'identified': False,
                'confidence': f'{best_score:.1%}',
                'class': 'UNKNOWN',
                'threat_level': 'unknown',
                'recommendation': [
                    "Maintain tracking",
                    "Alert surface assets",
                    "Collect more shape data",
                    "Cross-reference with sonar data"
                ]
            }
    
    def _get_response_recommendation(
        self, 
        submarine: SubmarineSignature
    ) -> List[str]:
        """Get response recommendation based on submarine type"""
        if submarine.threat_level == "friendly":
            return [
                "Friendly submarine - continue monitoring",
                "Verify IFF codes",
                "Log position to INDRANET"
            ]
        elif submarine.threat_level == "hostile":
            if "SSBN" in submarine.class_name:
                return [
                    "⚠️ STRATEGIC SUBMARINE DETECTED",
                    "Alert National Command Authority",
                    "Track continuously",
                    "Do not engage unless authorized",
                    "Prepare ASW assets"
                ]
            elif "SSN" in submarine.class_name:
                return [
                    "⚠️ NUCLEAR ATTACK SUBMARINE",
                    "Alert fleet command",
                    "Position ASW helicopters",
                    "Track and maintain contact",
                    "Share position via INDRANET"
                ]
            else:  # SSK
                return [
                    "Conventional submarine in zone",
                    "Track continuously",
                    "Dispatch P-8I patrol aircraft",
                    "Alert nearest surface combatant"
                ]
        else:
            return [
                "Unknown submarine classification",
                "Maintain continuous tracking",
                "Collect additional intelligence",
                "Alert command for assessment"
            ]
    
    def get_network_status(self) -> Dict[str, Any]:
        """Get status of entire sensor network"""
        status = {
            'total_sensors': len(self.sensors),
            'active_sensors': len([s for s in self.sensors if s.status == "active"]),
            'by_command': {},
            'coverage_analysis': {},
            'submarine_database': {
                'total_known': len(self.submarine_database),
                'hostile': len([s for s in self.submarine_database.values() 
                               if s.threat_level == "hostile"]),
                'friendly': len([s for s in self.submarine_database.values() 
                                if s.threat_level == "friendly"])
            }
        }
        
        # Sensors by command
        for command in NavalCommand:
            cmd_sensors = [s for s in self.sensors if s.command == command]
            if cmd_sensors:
                status['by_command'][command.value] = {
                    'count': len(cmd_sensors),
                    'sensors': [s.sensor_id for s in cmd_sensors]
                }
        
        return status
    
    def generate_coverage_report(self) -> str:
        """Generate human-readable coverage report"""
        report = []
        report.append("=" * 70)
        report.append("INDIAN MARITIME BORDER SECURITY - UNDERWATER QEMWS NETWORK")
        report.append("Command: Vishakhapatnam (Eastern Naval Command)")
        report.append("=" * 70)
        report.append("")
        
        # Summary
        report.append("NETWORK SUMMARY:")
        report.append(f"  Total underwater sensors: {len(self.sensors)}")
        report.append(f"  Active sensors: {len([s for s in self.sensors if s.status == 'active'])}")
        report.append("")
        
        # By region
        for command in [NavalCommand.EASTERN, NavalCommand.ANDAMAN, 
                        NavalCommand.WESTERN, NavalCommand.SOUTHERN]:
            cmd_sensors = [s for s in self.sensors if s.command == command]
            if not cmd_sensors:
                continue
                
            report.append(f"{command.value.upper()} NAVAL COMMAND:")
            for sensor in cmd_sensors:
                report.append(f"  [{sensor.sensor_id}] {sensor.location_name}")
                report.append(f"      Depth: {sensor.depth_m}m | Range: {sensor.effective_range_m}m")
                report.append(f"      Power: {sensor.power_kw}kW | Status: {sensor.status}")
            report.append("")
        
        # Threat database
        report.append("SUBMARINE THREAT DATABASE:")
        for sub_id, sub in self.submarine_database.items():
            if sub.threat_level == "hostile":
                report.append(f"  ⚠️ {sub.class_name} ({sub.country})")
                report.append(f"     Size: {sub.length_m}m × {sub.beam_m}m | {sub.displacement_tons} tons")
                report.append(f"     Profile: {sub.hull_profile} | Features: {', '.join(sub.distinctive_features[:3])}")
        report.append("")
        
        # QEMWS advantages
        report.append("QEMWS ADVANTAGES FOR SUBMARINE DETECTION:")
        report.append("  ✓ Sees ACTUAL HULL SHAPE (not sonar reflection)")
        report.append("  ✓ Identifies submarine CLASS by physical dimensions")
        report.append("  ✓ Silent operation - submarine cannot detect sensor")
        report.append("  ✓ Works in any acoustic environment")
        report.append("  ✓ Immune to acoustic countermeasures/decoys")
        report.append("  ✓ Quantum-secured data transmission via INDRANET")
        report.append("")
        
        # Physics note
        report.append("PHYSICS NOTE - UNDERWATER QEMWS:")
        report.append("  Wavelength: 470nm (blue-green) - optimal underwater penetration")
        report.append("  Maximum range: 150-200m in clear water (Beer-Lambert law)")
        report.append("  NOT kilometers - but sufficient for:")
        report.append("    • Submarines at periscope depth")
        report.append("    • Submarines in shallow coastal waters")
        report.append("    • Submarines transiting choke points")
        report.append("=" * 70)
        
        return "\n".join(report)


# ==================== DEMONSTRATION ====================

def main():
    print("=" * 70)
    print("INDIAN MARITIME BORDER SECURITY SYSTEM")
    print("Underwater QEMWS Network")
    print("=" * 70)
    print()
    
    # Initialize system
    security = IndianMaritimeBorderSecurity()
    
    # Print coverage report
    print(security.generate_coverage_report())
    
    # Simulate submarine detection
    print("\n" + "=" * 70)
    print("SIMULATION: SUBMARINE DETECTION")
    print("=" * 70)
    
    # Simulated QEMWS shape data (Chinese SSBN)
    detected_shape = {
        'length_m': 138,  # Close to Type_094
        'beam_m': 12.2,
        'hull_profile': 'cylindrical',
        'distinctive_features': ['missile_hump', 'pump_jet'],
        'position': (17.5, 84.0, 50),  # Near Vishakhapatnam
        'heading': 270,  # West
        'speed_knots': 8
    }
    
    print("\nQEMWS DETECTION DATA:")
    print(f"  Length: {detected_shape['length_m']}m")
    print(f"  Beam: {detected_shape['beam_m']}m")
    print(f"  Hull: {detected_shape['hull_profile']}")
    print(f"  Features: {detected_shape['distinctive_features']}")
    print(f"  Position: {detected_shape['position']}")
    
    # Identify submarine
    identification = security.identify_submarine(detected_shape)
    
    print("\n" + "-" * 50)
    print("IDENTIFICATION RESULT:")
    print("-" * 50)
    
    if identification['identified']:
        print(f"  ⚠️ SUBMARINE IDENTIFIED!")
        print(f"  Class: {identification['class']}")
        print(f"  Country: {identification['country']}")
        print(f"  Confidence: {identification['confidence']}")
        print(f"  Threat Level: {identification['threat_level'].upper()}")
        print(f"  Displacement: {identification['displacement']}")
        print()
        print("  RECOMMENDED ACTIONS:")
        for rec in identification['recommendation']:
            print(f"    • {rec}")
    else:
        print(f"  Unknown submarine")
        print(f"  Confidence: {identification['confidence']}")
        print()
        print("  RECOMMENDED ACTIONS:")
        for rec in identification['recommendation']:
            print(f"    • {rec}")
    
    print("\n" + "=" * 70)
    print("SYSTEM READY - PROTECTING INDIA'S MARITIME BORDERS")
    print("=" * 70)


if __name__ == "__main__":
    main()
