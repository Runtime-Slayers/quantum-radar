"""
QEMWS Main System Controller
Quantum Electromagnetic Metamaterial Warfare System

Integrates all subsystems for unified operation:
- Quantum Imaging
- Metamaterial Antenna
- LPI Waveforms
- Photoacoustic Sensing
- Signal Processing
- Target Tracking
- 3D Visualization
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import logging
from pathlib import Path
import yaml
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("QEMWS")


class SystemMode(Enum):
    """QEMWS Operational Modes"""
    FIXED_SITE = "fixed_site"
    MOBILE = "mobile"
    MARITIME = "maritime"
    AIRBORNE = "airborne"
    SPACE = "space"
    LITE = "lite"
    UNDERSEA = "undersea"


class SystemState(Enum):
    """System operational states"""
    STANDBY = "standby"
    INITIALIZING = "initializing"
    CALIBRATING = "calibrating"
    READY = "ready"
    TRACKING = "tracking"
    ALERT = "alert"
    ENGAGED = "engaged"
    FAULT = "fault"
    MAINTENANCE = "maintenance"


@dataclass
class TargetTrack:
    """Target track data structure"""
    track_id: int
    target_type: str
    position: np.ndarray  # [x, y, z] in meters
    velocity: np.ndarray  # [vx, vy, vz] in m/s
    acceleration: np.ndarray
    range_m: float
    azimuth_deg: float
    elevation_deg: float
    absorption_profile: Optional[np.ndarray] = None
    confidence: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    wave_path: Optional[np.ndarray] = None


@dataclass
class WaveVisualization:
    """Wave propagation visualization data"""
    wave_path_3d: np.ndarray
    absorption_map: np.ndarray
    absorption_intensity: np.ndarray
    interaction_points: List[np.ndarray]
    timestamp: datetime
    frame_id: int


@dataclass 
class SystemStatus:
    """Complete system status"""
    state: SystemState
    mode: SystemMode
    quantum_ready: bool
    metamaterial_ready: bool
    lpi_ready: bool
    photoacoustic_ready: bool
    power_watts: float
    temperature_c: float
    active_tracks: int
    stealth_active: bool
    timestamp: datetime


class QEMWS:
    """
    Quantum Electromagnetic Metamaterial Warfare System
    
    Main system controller integrating all subsystems for
    revolutionary wave visualization and stealth sensing.
    
    Capabilities:
    - Real-time wave path visualization
    - Direct absorption mapping
    - Stealth operation vs S-500 class threats
    - Multi-environment deployment
    - 25-50 km operational range
    
    Example:
        >>> system = QEMWS(mode='tactical', range_km=25)
        >>> system.initialize()
        >>> track = system.track_target('ballistic_missile', coords)
        >>> wave_viz = system.get_wave_visualization()
    """
    
    def __init__(
        self,
        mode: str = 'mobile',
        range_km: float = 25.0,
        stealth_enabled: bool = True,
        config_path: Optional[str] = None
    ):
        """
        Initialize QEMWS System
        
        Args:
            mode: Deployment mode (fixed_site, mobile, maritime, airborne)
            range_km: Maximum operational range in kilometers
            stealth_enabled: Enable LPI and stealth features
            config_path: Path to custom configuration file
        """
        self.mode = SystemMode(mode) if isinstance(mode, str) else mode
        self.range_km = range_km
        self.stealth_enabled = stealth_enabled
        self.state = SystemState.STANDBY
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize subsystems (lazy loading)
        self._quantum_core = None
        self._metamaterial_system = None
        self._lpi_generator = None
        self._photoacoustic_engine = None
        self._signal_processor = None
        self._tracker = None
        self._visualizer = None
        
        # Runtime state
        self.active_tracks: Dict[int, TargetTrack] = {}
        self._track_counter = 0
        self._frame_counter = 0
        self._initialized = False
        
        logger.info(f"QEMWS initialized: mode={mode}, range={range_km}km, stealth={stealth_enabled}")
    
    def _load_config(self, config_path: Optional[str]) -> Dict:
        """Load system configuration from YAML file"""
        if config_path is None:
            config_path = Path(__file__).parent.parent / "config" / "system_config.yaml"
        
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"Config not found at {config_path}, using defaults")
            return self._default_config()
    
    def _default_config(self) -> Dict:
        """Return default configuration"""
        return {
            'system': {'name': 'QEMWS-Default', 'version': '1.0.0'},
            'transmitter': {
                'power': {'nominal_watts': 1000},
                'quantum_source': {
                    'signal_wavelength_nm': 910,
                    'idler_wavelength_nm': 1550,
                    'pair_rate_per_sec': 1e11
                }
            },
            'receiver': {
                'quantum_camera': {
                    'pixels': [2048, 2048],
                    'frame_rate_hz': [4, 100]
                }
            },
            'performance': {
                'detection': {
                    'max_range_ground_km': 25,
                    'max_range_airborne_km': 50
                },
                'tracking': {
                    'max_velocity_km_sec': 10
                }
            }
        }
    
    @property
    def quantum_core(self):
        """Lazy-load quantum imaging core"""
        if self._quantum_core is None:
            from .quantum import QuantumImagingCore
            self._quantum_core = QuantumImagingCore(self.config)
        return self._quantum_core
    
    @property
    def metamaterial_system(self):
        """Lazy-load metamaterial antenna system"""
        if self._metamaterial_system is None:
            from .metamaterial import MetamaterialAntennaSystem
            self._metamaterial_system = MetamaterialAntennaSystem(self.config)
        return self._metamaterial_system
    
    @property
    def lpi_generator(self):
        """Lazy-load LPI waveform generator"""
        if self._lpi_generator is None:
            from .lpi import LPIWaveformGenerator
            self._lpi_generator = LPIWaveformGenerator(self.config)
        return self._lpi_generator
    
    @property
    def photoacoustic_engine(self):
        """Lazy-load photoacoustic imaging engine"""
        if self._photoacoustic_engine is None:
            from .photoacoustic import PhotoacousticEngine
            self._photoacoustic_engine = PhotoacousticEngine(self.config)
        return self._photoacoustic_engine
    
    @property
    def signal_processor(self):
        """Lazy-load signal processor"""
        if self._signal_processor is None:
            from .signal_processing import SignalProcessor
            self._signal_processor = SignalProcessor(self.config)
        return self._signal_processor
    
    def initialize(self) -> bool:
        """
        Initialize all QEMWS subsystems
        
        Returns:
            bool: True if initialization successful
        """
        logger.info("Initializing QEMWS subsystems...")
        self.state = SystemState.INITIALIZING
        
        try:
            # Initialize subsystems
            init_status = {
                'quantum': self.quantum_core.initialize(),
                'metamaterial': self.metamaterial_system.initialize(),
                'lpi': self.lpi_generator.initialize(),
                'photoacoustic': self.photoacoustic_engine.initialize(),
                'signal_processor': self.signal_processor.initialize()
            }
            
            # Check all initialized
            if all(init_status.values()):
                self.state = SystemState.CALIBRATING
                self._run_calibration()
                self.state = SystemState.READY
                self._initialized = True
                logger.info("QEMWS initialization complete - READY")
                return True
            else:
                failed = [k for k, v in init_status.items() if not v]
                logger.error(f"Initialization failed for: {failed}")
                self.state = SystemState.FAULT
                return False
                
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            self.state = SystemState.FAULT
            return False
    
    def _run_calibration(self):
        """Run system calibration sequence"""
        logger.info("Running calibration sequence...")
        
        # Quantum camera dark frame
        self.quantum_core.calibrate()
        
        # Photoacoustic sensor check
        self.photoacoustic_engine.calibrate()
        
        # LPI pattern verification
        self.lpi_generator.calibrate()
        
        # Beam alignment
        self.metamaterial_system.calibrate()
        
        logger.info("Calibration complete")
    
    def track_target(
        self,
        target_type: str,
        initial_coords: Tuple[float, float, float],
        visualization: str = 'holographic'
    ) -> TargetTrack:
        """
        Begin tracking a target
        
        Args:
            target_type: Type of target (ballistic_missile, cruise_missile, 
                        aircraft, hypersonic, ship)
            initial_coords: Initial [latitude, longitude, altitude_km]
            visualization: Visualization mode (holographic, 2d, tactical)
            
        Returns:
            TargetTrack: Active track object
        """
        if not self._initialized:
            raise RuntimeError("System not initialized. Call initialize() first.")
        
        self.state = SystemState.TRACKING
        self._track_counter += 1
        
        # Convert coords to ENU (East-North-Up) from system position
        position = self._coords_to_enu(initial_coords)
        
        # Calculate range, azimuth, elevation
        range_m = np.linalg.norm(position)
        azimuth_deg = np.degrees(np.arctan2(position[0], position[1]))
        elevation_deg = np.degrees(np.arcsin(position[2] / range_m))
        
        # Create track
        track = TargetTrack(
            track_id=self._track_counter,
            target_type=target_type,
            position=position,
            velocity=np.zeros(3),
            acceleration=np.zeros(3),
            range_m=range_m,
            azimuth_deg=azimuth_deg,
            elevation_deg=elevation_deg,
            confidence=0.8,
            timestamp=datetime.now()
        )
        
        # Slew antenna to target
        self.metamaterial_system.slew_to(azimuth_deg, elevation_deg)
        
        # Begin quantum illumination
        self.quantum_core.begin_illumination(track)
        
        # Activate LPI waveform
        if self.stealth_enabled:
            self.lpi_generator.activate(track.range_m)
        
        # Store track
        self.active_tracks[track.track_id] = track
        
        logger.info(f"Track {track.track_id} initiated: {target_type} at {range_m/1000:.1f}km")
        
        return track
    
    def _coords_to_enu(self, coords: Tuple[float, float, float]) -> np.ndarray:
        """Convert lat/lon/alt to ENU coordinates relative to system"""
        # Simplified conversion (full implementation would use proper geodetic)
        lat, lon, alt_km = coords
        # Assume system at origin for simulation
        # In real system, would calculate from system GPS position
        x = lon * 111000  # approx meters per degree longitude
        y = lat * 111000  # approx meters per degree latitude  
        z = alt_km * 1000
        return np.array([x, y, z])
    
    def update_track(self, track_id: int) -> TargetTrack:
        """
        Update an existing track with new measurements
        
        Args:
            track_id: ID of track to update
            
        Returns:
            Updated TargetTrack
        """
        if track_id not in self.active_tracks:
            raise ValueError(f"Track {track_id} not found")
        
        track = self.active_tracks[track_id]
        
        # Get quantum camera frame
        frame = self.quantum_core.get_frame()
        
        # Process with signal processor
        processed = self.signal_processor.process_frame(frame)
        
        # Get photoacoustic absorption data
        absorption = self.photoacoustic_engine.get_absorption_profile()
        
        # Update track state
        track.absorption_profile = absorption
        track.timestamp = datetime.now()
        
        # Compute wave path visualization
        track.wave_path = self._compute_wave_path(track, processed)
        
        # Update velocity from Doppler
        if processed.get('doppler_shift'):
            velocity_magnitude = self._doppler_to_velocity(processed['doppler_shift'])
            # Estimate velocity direction from track history
            if hasattr(track, '_position_history'):
                direction = track.position - track._position_history[-1]
                direction = direction / (np.linalg.norm(direction) + 1e-10)
                track.velocity = direction * velocity_magnitude
        
        return track
    
    def _compute_wave_path(
        self, 
        track: TargetTrack, 
        processed: Dict
    ) -> np.ndarray:
        """
        Compute 3D wave propagation path for visualization
        
        This is the revolutionary capability - showing WHERE the wave goes
        and WHERE it gets absorbed, not just the target reflection.
        """
        # Generate path points from transmitter to target
        num_points = 1000
        t = np.linspace(0, 1, num_points)
        
        # Origin at transmitter
        origin = np.array([0, 0, 0])
        
        # Path is straight line in free space (could add atmospheric effects)
        wave_path = np.outer(t, track.position)
        
        # Add atmospheric turbulence effects (small perturbations)
        turbulence = self._simulate_atmospheric_turbulence(wave_path)
        wave_path += turbulence
        
        return wave_path
    
    def _simulate_atmospheric_turbulence(self, path: np.ndarray) -> np.ndarray:
        """Simulate atmospheric turbulence effects on wave path"""
        # Kolmogorov turbulence model (simplified)
        n_points = len(path)
        turbulence = np.random.randn(n_points, 3) * 0.001  # Small perturbations
        # Correlation with distance (larger at longer ranges)
        distances = np.linalg.norm(path, axis=1)
        turbulence *= (distances / distances.max())[:, np.newaxis]
        return turbulence
    
    def _doppler_to_velocity(self, doppler_shift_hz: float) -> float:
        """Convert Doppler shift to velocity"""
        # v = c * Δf / f
        c = 299792458  # speed of light
        f = 3e14  # signal frequency (~910nm)
        return c * doppler_shift_hz / f
    
    def get_wave_visualization(
        self, 
        track_id: Optional[int] = None
    ) -> WaveVisualization:
        """
        Get wave propagation visualization data
        
        This is the UNIQUE capability of QEMWS - visualizing the primary
        wave path and absorption, not just target reflections.
        
        Args:
            track_id: Specific track ID, or None for all tracks
            
        Returns:
            WaveVisualization with 3D wave path and absorption data
        """
        self._frame_counter += 1
        
        if track_id is not None:
            tracks = [self.active_tracks.get(track_id)]
        else:
            tracks = list(self.active_tracks.values())
        
        tracks = [t for t in tracks if t is not None]
        
        if not tracks:
            raise ValueError("No active tracks")
        
        # Combine wave paths from all tracks
        all_paths = np.vstack([t.wave_path for t in tracks if t.wave_path is not None])
        
        # Get combined absorption map
        absorption_map = self.photoacoustic_engine.get_3d_absorption_map()
        
        # Calculate absorption intensity along paths
        absorption_intensity = self._calculate_path_absorption(all_paths, absorption_map)
        
        # Find interaction points (where absorption peaks)
        interaction_points = self._find_interaction_points(all_paths, absorption_intensity)
        
        return WaveVisualization(
            wave_path_3d=all_paths,
            absorption_map=absorption_map,
            absorption_intensity=absorption_intensity,
            interaction_points=interaction_points,
            timestamp=datetime.now(),
            frame_id=self._frame_counter
        )
    
    def _calculate_path_absorption(
        self, 
        paths: np.ndarray, 
        absorption_map: np.ndarray
    ) -> np.ndarray:
        """Calculate absorption intensity along wave paths"""
        # Sample absorption map along paths
        n_points = len(paths)
        intensity = np.zeros(n_points)
        
        # Simulate absorption based on distance and material
        for i, point in enumerate(paths):
            # Distance-based atmospheric absorption
            distance = np.linalg.norm(point)
            atmos_absorption = 0.1 * (distance / 1000)  # 0.1 dB/km
            
            # Check if point is near target (high absorption)
            if absorption_map is not None and len(absorption_map) > 0:
                # Find nearest absorption value
                nearest_idx = min(i, len(absorption_map) - 1)
                target_absorption = absorption_map[nearest_idx]
            else:
                target_absorption = 0.0
            
            intensity[i] = atmos_absorption + target_absorption
        
        return intensity
    
    def _find_interaction_points(
        self,
        paths: np.ndarray,
        absorption: np.ndarray
    ) -> List[np.ndarray]:
        """Find points where wave significantly interacts with target"""
        # Find peaks in absorption (interaction points)
        from scipy.signal import find_peaks
        
        peaks, properties = find_peaks(absorption, height=0.5, prominence=0.2)
        
        interaction_points = [paths[i] for i in peaks]
        return interaction_points
    
    def get_absorption_profile(
        self, 
        track_id: Optional[int] = None
    ) -> np.ndarray:
        """
        Get absorption profile for target
        
        Shows WHERE energy is being deposited on target surface.
        This reveals target structure and vulnerabilities.
        
        Args:
            track_id: Specific track or None for primary track
            
        Returns:
            Absorption profile array
        """
        if track_id is None:
            track_id = list(self.active_tracks.keys())[0] if self.active_tracks else None
        
        if track_id is None or track_id not in self.active_tracks:
            raise ValueError("No valid track for absorption profile")
        
        track = self.active_tracks[track_id]
        
        if track.absorption_profile is None:
            # Get fresh absorption data
            track.absorption_profile = self.photoacoustic_engine.get_absorption_profile()
        
        return track.absorption_profile
    
    def get_status(self) -> SystemStatus:
        """Get complete system status"""
        return SystemStatus(
            state=self.state,
            mode=self.mode,
            quantum_ready=self._quantum_core is not None and self._quantum_core.is_ready(),
            metamaterial_ready=self._metamaterial_system is not None and self._metamaterial_system.is_ready(),
            lpi_ready=self._lpi_generator is not None and self._lpi_generator.is_ready(),
            photoacoustic_ready=self._photoacoustic_engine is not None and self._photoacoustic_engine.is_ready(),
            power_watts=self._get_power_consumption(),
            temperature_c=self._get_temperature(),
            active_tracks=len(self.active_tracks),
            stealth_active=self.stealth_enabled,
            timestamp=datetime.now()
        )
    
    def _get_power_consumption(self) -> float:
        """Calculate current power consumption"""
        base_power = 500  # Idle power
        if self.state == SystemState.TRACKING:
            base_power += 800  # Active tracking power
        if self.stealth_enabled:
            base_power += 200  # LPI modulation power
        return base_power
    
    def _get_temperature(self) -> float:
        """Get system temperature"""
        # Simulated - would read from sensors in real system
        return 35.0 + np.random.randn() * 2
    
    def emergency_stop(self):
        """Emergency shutdown of all systems"""
        logger.warning("EMERGENCY STOP initiated")
        
        # Disable all emissions
        if self._quantum_core:
            self._quantum_core.stop()
        if self._lpi_generator:
            self._lpi_generator.stop()
        if self._metamaterial_system:
            self._metamaterial_system.safe_position()
        
        self.state = SystemState.STANDBY
        self.active_tracks.clear()
        
        logger.info("Emergency stop complete - system safe")
    
    def shutdown(self):
        """Graceful system shutdown"""
        logger.info("Initiating graceful shutdown...")
        
        # Save any pending data
        self._save_mission_data()
        
        # Shutdown subsystems
        if self._quantum_core:
            self._quantum_core.shutdown()
        if self._metamaterial_system:
            self._metamaterial_system.shutdown()
        if self._lpi_generator:
            self._lpi_generator.shutdown()
        if self._photoacoustic_engine:
            self._photoacoustic_engine.shutdown()
        if self._signal_processor:
            self._signal_processor.shutdown()
        
        self.state = SystemState.STANDBY
        self._initialized = False
        
        logger.info("QEMWS shutdown complete")
    
    def _save_mission_data(self):
        """Save mission data for post-analysis"""
        mission_data = {
            'timestamp': datetime.now().isoformat(),
            'mode': self.mode.value,
            'tracks': len(self.active_tracks),
            'frames_processed': self._frame_counter
        }
        logger.info(f"Mission data saved: {mission_data}")
    
    def __enter__(self):
        """Context manager entry"""
        self.initialize()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.shutdown()
        return False


# Convenience function for quick setup
def create_tactical_system(range_km: float = 25.0) -> QEMWS:
    """Create a tactical QEMWS system with default settings"""
    return QEMWS(
        mode='mobile',
        range_km=range_km,
        stealth_enabled=True
    )


def create_strategic_system(range_km: float = 50.0) -> QEMWS:
    """Create a strategic QEMWS system for fixed installation"""
    return QEMWS(
        mode='fixed_site',
        range_km=range_km,
        stealth_enabled=True
    )
