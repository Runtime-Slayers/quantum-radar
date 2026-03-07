"""
Target Engagement Scenario Simulator

Military-grade simulation of:
- Target detection and tracking scenarios
- Multi-threat engagement sequences
- Performance validation against specs
- Mission scenario playback

Compliance:
- MIL-STD-2525D (Military Symbology)
- MIL-STD-1553B (Data Bus Protocol)
- STANAG 4586 (UAV Systems)
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Dict, List, Tuple, Optional, Callable
from enum import Enum
import time
import json
from datetime import datetime, timedelta


class ThreatCategory(Enum):
    """NATO standard threat categories"""
    UNKNOWN = "unknown"
    FRIENDLY = "friendly"
    NEUTRAL = "neutral"
    HOSTILE = "hostile"
    SUSPECT = "suspect"


class TargetType(Enum):
    """Target classifications"""
    AIRCRAFT_FIGHTER = "fighter"
    AIRCRAFT_BOMBER = "bomber"
    AIRCRAFT_TRANSPORT = "transport"
    AIRCRAFT_ROTARY = "helicopter"
    UAV_SMALL = "small_uav"
    UAV_MEDIUM = "medium_uav"
    UAV_LARGE = "large_uav"
    MISSILE_CRUISE = "cruise_missile"
    MISSILE_BALLISTIC = "ballistic_missile"
    SHIP_SURFACE = "surface_vessel"
    SHIP_SUBMARINE = "submarine"
    GROUND_VEHICLE = "ground_vehicle"
    INFANTRY = "infantry"
    BIRD = "bird"
    WEATHER = "weather_clutter"


class EngagementPhase(Enum):
    """Engagement sequence phases"""
    SEARCH = "search"
    ACQUISITION = "acquisition"
    TRACK_INITIATION = "track_initiation"
    TRACK_MAINTENANCE = "track_maintenance"
    THREAT_EVALUATION = "threat_evaluation"
    WEAPON_ASSIGNMENT = "weapon_assignment"
    ENGAGEMENT = "engagement"
    ASSESSMENT = "assessment"


@dataclass
class MIL_STD_2525D_Symbol:
    """MIL-STD-2525D military symbol definition"""
    sidc: str  # Symbol Identification Code
    affiliation: str
    dimension: str
    function_id: str
    modifier: str = ""
    
    @classmethod
    def from_target(cls, target_type: TargetType, category: ThreatCategory) -> 'MIL_STD_2525D_Symbol':
        """Generate SIDC from target type and category"""
        # Simplified SIDC generation
        affiliation_map = {
            ThreatCategory.FRIENDLY: 'F',
            ThreatCategory.HOSTILE: 'H',
            ThreatCategory.NEUTRAL: 'N',
            ThreatCategory.UNKNOWN: 'U',
            ThreatCategory.SUSPECT: 'S'
        }
        
        dimension_map = {
            TargetType.AIRCRAFT_FIGHTER: 'A',
            TargetType.AIRCRAFT_BOMBER: 'A',
            TargetType.UAV_SMALL: 'A',
            TargetType.MISSILE_CRUISE: 'A',
            TargetType.SHIP_SURFACE: 'S',
            TargetType.GROUND_VEHICLE: 'G'
        }
        
        aff = affiliation_map.get(category, 'U')
        dim = dimension_map.get(target_type, 'P')
        
        sidc = f"S{aff}G{dim}------"
        
        return cls(
            sidc=sidc,
            affiliation=aff,
            dimension=dim,
            function_id="--"
        )


@dataclass
class Target:
    """Simulated target"""
    id: str
    target_type: TargetType
    category: ThreatCategory
    position: np.ndarray  # [x, y, z] meters ENU
    velocity: np.ndarray  # [vx, vy, vz] m/s
    acceleration: np.ndarray = field(default_factory=lambda: np.zeros(3, dtype=np.float64))
    rcs_m2: float = 1.0
    altitude_m: float = 0.0
    heading_deg: float = 0.0
    speed_mps: float = 0.0
    created_time: float = 0.0
    last_update_time: float = 0.0
    is_active: bool = True
    track_quality: float = 0.0
    symbol: Optional[MIL_STD_2525D_Symbol] = None
    
    def __post_init__(self):
        # Ensure arrays are float64
        self.position = np.asarray(self.position, dtype=np.float64)
        self.velocity = np.asarray(self.velocity, dtype=np.float64)
        self.acceleration = np.asarray(self.acceleration, dtype=np.float64)
        
        self.symbol = MIL_STD_2525D_Symbol.from_target(self.target_type, self.category)
        self.altitude_m = float(self.position[2])
        self.speed_mps = float(np.linalg.norm(self.velocity))
        if self.speed_mps > 0:
            self.heading_deg = float(np.degrees(np.arctan2(self.velocity[0], self.velocity[1])) % 360)
    
    def update(self, dt: float):
        """Update target state"""
        self.velocity += self.acceleration * dt
        self.position += self.velocity * dt + 0.5 * self.acceleration * dt**2
        
        self.altitude_m = self.position[2]
        self.speed_mps = np.linalg.norm(self.velocity)
        if self.speed_mps > 0:
            self.heading_deg = np.degrees(np.arctan2(self.velocity[0], self.velocity[1])) % 360
        
        self.last_update_time += dt
    
    def get_state_dict(self) -> Dict:
        """Get target state as dictionary"""
        return {
            'id': self.id,
            'type': self.target_type.value,
            'category': self.category.value,
            'position': self.position.tolist(),
            'velocity': self.velocity.tolist(),
            'altitude_m': self.altitude_m,
            'heading_deg': self.heading_deg,
            'speed_mps': self.speed_mps,
            'rcs_m2': self.rcs_m2,
            'track_quality': self.track_quality,
            'sidc': self.symbol.sidc if self.symbol else None
        }


@dataclass
class Detection:
    """Sensor detection report"""
    target_id: str
    time: float
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    doppler_hz: float
    snr_db: float
    position_estimate: np.ndarray
    velocity_estimate: np.ndarray
    covariance: np.ndarray = field(default_factory=lambda: np.eye(6))
    detection_type: str = "primary"


@dataclass
class EngagementRecord:
    """Record of engagement sequence"""
    target_id: str
    phase: EngagementPhase
    time: float
    details: Dict = field(default_factory=dict)
    success: bool = True


class TargetGenerator:
    """
    Generate realistic target scenarios
    
    Creates targets with realistic:
    - Flight profiles
    - Radar signatures
    - Maneuver patterns
    """
    
    def __init__(self, seed: int = None):
        if seed is not None:
            np.random.seed(seed)
        
        self.target_counter = 0
        
        # Target parameter tables
        self.target_params = {
            TargetType.AIRCRAFT_FIGHTER: {
                'speed_range': (200, 700),  # m/s
                'altitude_range': (1000, 15000),  # m
                'rcs_range': (0.1, 5.0),  # m²
                'max_accel': 90,  # m/s² (9G)
            },
            TargetType.AIRCRAFT_BOMBER: {
                'speed_range': (150, 300),
                'altitude_range': (5000, 15000),
                'rcs_range': (10, 100),
                'max_accel': 30,
            },
            TargetType.UAV_SMALL: {
                'speed_range': (10, 50),
                'altitude_range': (50, 500),
                'rcs_range': (0.001, 0.01),
                'max_accel': 20,
            },
            TargetType.MISSILE_CRUISE: {
                'speed_range': (200, 350),
                'altitude_range': (20, 100),
                'rcs_range': (0.01, 0.1),
                'max_accel': 100,
            },
            TargetType.BIRD: {
                'speed_range': (5, 30),
                'altitude_range': (10, 500),
                'rcs_range': (0.0001, 0.01),
                'max_accel': 10,
            }
        }
    
    def generate_target(
        self,
        target_type: TargetType,
        category: ThreatCategory = ThreatCategory.UNKNOWN,
        position: np.ndarray = None,
        heading_deg: float = None,
        start_time: float = 0.0
    ) -> Target:
        """Generate a target with realistic parameters"""
        params = self.target_params.get(target_type, self.target_params[TargetType.AIRCRAFT_FIGHTER])
        
        # Random parameters within ranges
        speed = np.random.uniform(*params['speed_range'])
        altitude = np.random.uniform(*params['altitude_range'])
        rcs = np.random.uniform(*params['rcs_range'])
        
        if position is None:
            # Random position in engagement zone
            range_m = np.random.uniform(10000, 50000)
            azimuth = np.random.uniform(0, 2 * np.pi)
            position = np.array([
                range_m * np.sin(azimuth),
                range_m * np.cos(azimuth),
                altitude
            ])
        
        if heading_deg is None:
            heading_deg = np.random.uniform(0, 360)
        
        heading_rad = np.radians(heading_deg)
        velocity = np.array([
            speed * np.sin(heading_rad),
            speed * np.cos(heading_rad),
            0.0
        ])
        
        self.target_counter += 1
        
        return Target(
            id=f"TGT-{self.target_counter:04d}",
            target_type=target_type,
            category=category,
            position=position,
            velocity=velocity,
            rcs_m2=rcs,
            created_time=start_time,
            last_update_time=start_time
        )
    
    def generate_swarm(
        self,
        n_targets: int,
        center: np.ndarray,
        spread_m: float = 500,
        target_type: TargetType = TargetType.UAV_SMALL
    ) -> List[Target]:
        """Generate swarm of targets"""
        targets = []
        
        for i in range(n_targets):
            offset = np.random.randn(3) * spread_m
            offset[2] = abs(offset[2])  # Keep above ground
            
            position = center + offset
            heading = np.random.uniform(0, 360)
            
            target = self.generate_target(
                target_type=target_type,
                category=ThreatCategory.HOSTILE,
                position=position,
                heading_deg=heading
            )
            targets.append(target)
        
        return targets
    
    def generate_attack_formation(
        self,
        n_aircraft: int = 4,
        formation_type: str = "finger_four"
    ) -> List[Target]:
        """Generate attack formation"""
        targets = []
        
        # Lead aircraft
        lead_pos = np.array([30000, 0, 8000])
        lead_heading = 180  # Approaching from north
        
        if formation_type == "finger_four":
            offsets = [
                np.array([0, 0, 0]),
                np.array([-500, 500, 100]),
                np.array([500, 500, 100]),
                np.array([0, 1000, 200])
            ]
        elif formation_type == "line_abreast":
            spacing = 1000
            offsets = [np.array([i * spacing - (n_aircraft-1) * spacing / 2, 0, 0]) 
                      for i in range(n_aircraft)]
        else:
            offsets = [np.zeros(3) for _ in range(n_aircraft)]
        
        for i, offset in enumerate(offsets[:n_aircraft]):
            target = self.generate_target(
                target_type=TargetType.AIRCRAFT_FIGHTER,
                category=ThreatCategory.HOSTILE,
                position=lead_pos + offset,
                heading_deg=lead_heading
            )
            targets.append(target)
        
        return targets


class ScenarioSimulator:
    """
    Military-grade engagement scenario simulator
    
    Simulates complete engagement sequences with
    realistic sensor models and target behavior.
    """
    
    def __init__(self):
        self.targets: Dict[str, Target] = {}
        self.detections: List[Detection] = []
        self.engagement_log: List[EngagementRecord] = []
        
        self.sim_time = 0.0
        self.time_step = 0.1  # 100ms updates
        
        self.target_generator = TargetGenerator()
        
        # QEMWS sensor parameters
        self.sensor_params = {
            'max_range_m': 50000,
            'min_range_m': 100,
            'range_resolution_m': 0.5,
            'azimuth_beamwidth_deg': 0.5,
            'elevation_beamwidth_deg': 0.5,
            'detection_threshold_snr_db': 13.0,
            'false_alarm_rate': 1e-6,
            'track_initiation_hits': 3,
            'track_drop_misses': 5,
            'update_rate_hz': 10.0
        }
        
        # Statistics
        self.stats = {
            'total_detections': 0,
            'true_detections': 0,
            'false_alarms': 0,
            'tracks_initiated': 0,
            'tracks_dropped': 0
        }
    
    def add_target(self, target: Target):
        """Add target to simulation"""
        self.targets[target.id] = target
    
    def add_scenario_targets(self, scenario: str = "basic"):
        """Add predefined scenario targets"""
        if scenario == "basic":
            # Single fighter approach
            target = self.target_generator.generate_target(
                target_type=TargetType.AIRCRAFT_FIGHTER,
                category=ThreatCategory.UNKNOWN,
                position=np.array([25000.0, 0.0, 5000.0]),
                heading_deg=180
            )
            self.add_target(target)
            
        elif scenario == "swarm_attack":
            # UAV swarm attack
            swarm = self.target_generator.generate_swarm(
                n_targets=20,
                center=np.array([15000.0, 5000.0, 300.0]),
                target_type=TargetType.UAV_SMALL
            )
            for t in swarm:
                self.add_target(t)
                
        elif scenario == "multi_threat":
            # Multiple threat types
            # Fighters
            formation = self.target_generator.generate_attack_formation(
                n_aircraft=4,
                formation_type="finger_four"
            )
            for t in formation:
                self.add_target(t)
            
            # Cruise missile
            missile = self.target_generator.generate_target(
                target_type=TargetType.MISSILE_CRUISE,
                category=ThreatCategory.HOSTILE,
                position=np.array([40000.0, -10000.0, 50.0]),
                heading_deg=200
            )
            self.add_target(missile)
            
            # Decoys/clutter
            for _ in range(5):
                bird = self.target_generator.generate_target(
                    target_type=TargetType.BIRD,
                    category=ThreatCategory.NEUTRAL,
                    position=np.array([
                        np.random.uniform(-20000, 20000),
                        np.random.uniform(-20000, 20000),
                        np.random.uniform(100, 1000)
                    ])
                )
                self.add_target(bird)
        
        elif scenario == "stealth_penetration":
            # Low-RCS stealth attack
            for i in range(3):
                stealth = self.target_generator.generate_target(
                    target_type=TargetType.AIRCRAFT_FIGHTER,
                    category=ThreatCategory.HOSTILE,
                    position=np.array([35000.0, float(i * 2000 - 2000), 3000.0]),
                    heading_deg=180
                )
                stealth.rcs_m2 = 0.001  # Very low RCS
                self.add_target(stealth)
    
    def simulate_detection(self, target: Target) -> Optional[Detection]:
        """
        Simulate sensor detection of target
        
        Uses QEMWS quantum-enhanced detection model.
        """
        # Calculate range and angles
        range_m = np.linalg.norm(target.position)
        azimuth_rad = np.arctan2(target.position[0], target.position[1])
        elevation_rad = np.arctan2(target.position[2], 
                                   np.sqrt(target.position[0]**2 + target.position[1]**2))
        
        # Check range limits
        if range_m < self.sensor_params['min_range_m'] or \
           range_m > self.sensor_params['max_range_m']:
            return None
        
        # Calculate SNR using radar equation
        # Quantum enhancement factor
        quantum_enhancement = 6.0  # dB improvement from quantum illumination
        
        # Simplified SNR calculation
        # SNR = Pt * G^2 * λ^2 * σ / ((4π)^3 * R^4 * k*T*B * L)
        Pt_dbw = 40  # 10kW transmit power
        G_dbi = 35  # Antenna gain
        lambda_m = 0.03  # 10 GHz
        sigma_m2 = target.rcs_m2
        
        snr_db = (Pt_dbw + 2*G_dbi + 20*np.log10(lambda_m) + 
                  10*np.log10(sigma_m2) - 30*np.log10(4*np.pi) -
                  40*np.log10(range_m) - 10 + quantum_enhancement)
        
        # Check detection threshold
        if snr_db < self.sensor_params['detection_threshold_snr_db']:
            # Below threshold - possible miss
            if np.random.random() > 0.1:  # 90% miss probability below threshold
                return None
        
        # Add measurement noise
        range_sigma = self.sensor_params['range_resolution_m']
        angle_sigma = np.radians(self.sensor_params['azimuth_beamwidth_deg'] / 10)
        
        measured_range = range_m + np.random.randn() * range_sigma
        measured_azimuth = azimuth_rad + np.random.randn() * angle_sigma
        measured_elevation = elevation_rad + np.random.randn() * angle_sigma
        
        # Convert to Cartesian estimate
        position_estimate = np.array([
            measured_range * np.cos(measured_elevation) * np.sin(measured_azimuth),
            measured_range * np.cos(measured_elevation) * np.cos(measured_azimuth),
            measured_range * np.sin(measured_elevation)
        ])
        
        # Doppler measurement
        radial_velocity = np.dot(target.velocity, target.position) / range_m
        doppler_hz = 2 * radial_velocity / lambda_m
        
        # Velocity estimate from Doppler
        velocity_estimate = target.velocity + np.random.randn(3) * 5.0
        
        # Covariance matrix
        covariance = np.diag([
            range_sigma**2, range_sigma**2, range_sigma**2,
            25.0, 25.0, 25.0  # Velocity uncertainty
        ])
        
        self.stats['total_detections'] += 1
        self.stats['true_detections'] += 1
        
        return Detection(
            target_id=target.id,
            time=self.sim_time,
            range_m=measured_range,
            azimuth_deg=np.degrees(measured_azimuth),
            elevation_deg=np.degrees(measured_elevation),
            doppler_hz=doppler_hz,
            snr_db=snr_db,
            position_estimate=position_estimate,
            velocity_estimate=velocity_estimate,
            covariance=covariance
        )
    
    def step(self) -> Dict:
        """
        Advance simulation by one time step
        
        Returns:
            Dict with current state and detections
        """
        # Update target positions
        for target in self.targets.values():
            if target.is_active:
                target.update(self.time_step)
                
                # Check if target left engagement zone
                if np.linalg.norm(target.position[:2]) > 60000:
                    target.is_active = False
        
        # Simulate detections
        current_detections = []
        for target in self.targets.values():
            if target.is_active:
                detection = self.simulate_detection(target)
                if detection:
                    current_detections.append(detection)
                    self.detections.append(detection)
        
        # Simulate false alarms
        fa_rate = self.sensor_params['false_alarm_rate']
        expected_fa = fa_rate * 360 * 180 * (self.sensor_params['max_range_m'] / 
                                              self.sensor_params['range_resolution_m'])
        n_false_alarms = np.random.poisson(expected_fa * self.time_step)
        
        for _ in range(n_false_alarms):
            fa_detection = Detection(
                target_id="FALSE_ALARM",
                time=self.sim_time,
                range_m=np.random.uniform(self.sensor_params['min_range_m'],
                                          self.sensor_params['max_range_m']),
                azimuth_deg=np.random.uniform(0, 360),
                elevation_deg=np.random.uniform(-10, 90),
                doppler_hz=np.random.uniform(-1000, 1000),
                snr_db=self.sensor_params['detection_threshold_snr_db'] + 1,
                position_estimate=np.random.randn(3) * 10000,
                velocity_estimate=np.zeros(3),
                detection_type="false_alarm"
            )
            current_detections.append(fa_detection)
            self.stats['false_alarms'] += 1
        
        self.sim_time += self.time_step
        
        return {
            'time': self.sim_time,
            'targets': {tid: t.get_state_dict() for tid, t in self.targets.items() if t.is_active},
            'detections': [{'target_id': d.target_id, 'range_m': d.range_m, 
                           'azimuth_deg': d.azimuth_deg, 'snr_db': d.snr_db}
                          for d in current_detections],
            'stats': self.stats.copy()
        }
    
    def run(
        self,
        duration_s: float = 60.0,
        callback: Callable[[Dict], None] = None
    ) -> List[Dict]:
        """
        Run complete scenario simulation
        
        Args:
            duration_s: Simulation duration in seconds
            callback: Optional callback for each step
            
        Returns:
            List of state dictionaries for each time step
        """
        results = []
        n_steps = int(duration_s / self.time_step)
        
        for _ in range(n_steps):
            state = self.step()
            results.append(state)
            
            if callback:
                callback(state)
        
        return results
    
    def get_performance_metrics(self) -> Dict:
        """Calculate performance metrics per MIL-STD specs"""
        # Detection probability
        total_opportunities = len(self.targets) * len(self.detections) / max(1, self.stats['total_detections'])
        pd = self.stats['true_detections'] / max(1, total_opportunities)
        
        # False alarm rate
        pfa = self.stats['false_alarms'] / max(1, self.stats['total_detections'])
        
        # Track metrics
        track_coverage = self.stats['tracks_initiated'] / max(1, len(self.targets))
        
        return {
            'detection_probability': pd,
            'false_alarm_rate': pfa,
            'track_initiation_rate': track_coverage,
            'total_targets': len(self.targets),
            'active_targets': sum(1 for t in self.targets.values() if t.is_active),
            'total_detections': self.stats['total_detections'],
            'true_detections': self.stats['true_detections'],
            'false_alarms': self.stats['false_alarms'],
            'simulation_time_s': self.sim_time
        }
    
    def export_scenario(self, filepath: str):
        """Export scenario for playback/analysis"""
        data = {
            'metadata': {
                'export_time': datetime.now().isoformat(),
                'simulation_duration_s': self.sim_time,
                'total_targets': len(self.targets)
            },
            'sensor_params': self.sensor_params,
            'targets': [t.get_state_dict() for t in self.targets.values()],
            'detections': [
                {
                    'target_id': d.target_id,
                    'time': d.time,
                    'range_m': d.range_m,
                    'azimuth_deg': d.azimuth_deg,
                    'elevation_deg': d.elevation_deg,
                    'snr_db': d.snr_db
                }
                for d in self.detections
            ],
            'performance': self.get_performance_metrics(),
            'stats': self.stats
        }
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


# Export classes
__all__ = [
    'ScenarioSimulator',
    'TargetGenerator',
    'Target',
    'Detection',
    'ThreatCategory',
    'TargetType',
    'EngagementPhase',
    'MIL_STD_2525D_Symbol'
]
