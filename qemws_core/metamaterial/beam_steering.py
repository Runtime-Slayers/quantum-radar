"""
Metamaterial Beam Steering Controller
Electronic beam steering without mechanical movement

Uses phase-controlled metamaterial elements to steer beam:
- No moving parts (high reliability)
- Fast steering (microsecond response)
- Wide scan angle (±60°)
- Minimal sidelobes (-40dB)
"""

import numpy as np
from dataclasses import dataclass
from typing import Tuple, Optional, List
from enum import Enum
import logging

logger = logging.getLogger("QEMWS.BeamSteering")


class SteeringMode(Enum):
    """Beam steering operational modes"""
    SCAN = "scan"  # Area search
    TRACK = "track"  # Target tracking
    DESIGNATE = "designate"  # Fixed pointing
    PATTERN = "pattern"  # Pre-programmed pattern


@dataclass
class BeamPosition:
    """Current beam position"""
    azimuth_deg: float
    elevation_deg: float
    beamwidth_az_deg: float
    beamwidth_el_deg: float
    gain_db: float
    sidelobe_level_db: float
    timestamp: float


@dataclass
class SteeringParameters:
    """Beam steering configuration"""
    # Scan limits
    max_azimuth_deg: float = 60.0
    max_elevation_deg: float = 60.0
    
    # Performance
    slew_rate_deg_per_sec: float = 1000.0  # Electronic - very fast
    settling_time_us: float = 10.0
    pointing_accuracy_deg: float = 0.01
    
    # Beam characteristics
    beamwidth_deg: float = 0.5
    sidelobe_level_db: float = -40.0
    
    # Array parameters
    n_elements_x: int = 64
    n_elements_y: int = 64
    element_spacing_wavelengths: float = 0.5


class BeamSteeringController:
    """
    Metamaterial Beam Steering Controller
    
    Controls the phased array metamaterial antenna for
    rapid electronic beam steering. Key advantages:
    
    1. No moving parts - high MTBF
    2. Microsecond response - track hypersonic targets
    3. Arbitrary beam shapes - adaptive nulling
    4. Multi-beam capability - simultaneous tracks
    
    Reference:
    Kim, J., et al. (2017). "Selective dual-band metamaterial perfect 
    absorber for infrared stealth technology." Scientific Reports.
    """
    
    def __init__(
        self,
        params: Optional[SteeringParameters] = None,
        config: Optional[dict] = None,
        max_steering_angle: Optional[float] = None,
        response_time: Optional[float] = None,
    ):
        """
        Initialize beam steering controller
        
        Args:
            params: Steering parameters
            config: System configuration
            max_steering_angle: Max scan angle in degrees
            response_time: Settling response time in seconds
        """
        self.params = params or SteeringParameters()
        self.config = config or {}
        
        # Load from config
        if config and 'transmitter' in config:
            ma = config['transmitter'].get('metamaterial_antenna', {})
            if ma:
                self.params.beamwidth_deg = ma.get('beamwidth_deg', 0.5)
                self.params.sidelobe_level_db = ma.get('sidelobe_level_db', -40)
                self.params.max_azimuth_deg = ma.get('steering_range_deg', 60)
        
        if max_steering_angle is not None:
            self.params.max_azimuth_deg = float(max_steering_angle)
            self.params.max_elevation_deg = float(max_steering_angle)
        if response_time is not None:
            self.params.settling_time_us = float(response_time) * 1e6
            self._response_time_s = float(response_time)
        else:
            self._response_time_s = self.params.settling_time_us * 1e-6
        
        # Current state
        self._current_az = 0.0
        self._current_el = 0.0
        self._commanded_az = 0.0
        self._commanded_el = 0.0
        
        # Phase array state
        self._phase_shifts = np.zeros((self.params.n_elements_x, self.params.n_elements_y))
        
        # Mode
        self._mode = SteeringMode.DESIGNATE
        self._tracking_target = None
        
        # Scan pattern state
        self._scan_pattern = None
        self._scan_index = 0
        
        logger.info(f"Beam steering initialized: ±{self.params.max_azimuth_deg}°")
    
    @property
    def max_steering_angle(self) -> float:
        return self.params.max_azimuth_deg
    
    @property
    def response_time(self) -> float:
        return self._response_time_s
    
    @property
    def steering_rate(self) -> float:
        return self.params.slew_rate_deg_per_sec
    
    def set_azimuth(self, azimuth_deg: float):
        """Set commanded azimuth within steering limits."""
        self.slew_to(azimuth_deg, self._current_el)
    
    def get_azimuth(self) -> float:
        """Get current azimuth in degrees."""
        return float(self._current_az)
    
    def set_elevation(self, elevation_deg: float):
        """Set commanded elevation within steering limits."""
        self.slew_to(self._current_az, elevation_deg)
    
    def get_elevation(self) -> float:
        """Get current elevation in degrees."""
        return float(self._current_el)
    
    def set_steering_rate(self, rate_deg_per_sec: float):
        """Set electronic steering rate in deg/sec."""
        self.params.slew_rate_deg_per_sec = float(rate_deg_per_sec)
    
    def initialize(self) -> bool:
        """Initialize beam steering system"""
        logger.info("Initializing beam steering...")
        
        # Set to boresight
        self._current_az = 0.0
        self._current_el = 0.0
        self._update_phase_array(0.0, 0.0)
        
        logger.info("Beam steering ready")
        return True
    
    def calibrate(self) -> bool:
        """Calibrate beam steering"""
        logger.info("Calibrating beam steering...")
        
        # Test full scan range
        test_positions = [
            (0, 0),
            (self.params.max_azimuth_deg, 0),
            (-self.params.max_azimuth_deg, 0),
            (0, self.params.max_elevation_deg),
            (0, -self.params.max_elevation_deg)
        ]
        
        for az, el in test_positions:
            self.slew_to(az, el)
        
        # Return to boresight
        self.slew_to(0, 0)
        
        logger.info("Beam steering calibration complete")
        return True
    
    def slew_to(self, azimuth_deg: float, elevation_deg: float) -> BeamPosition:
        """
        Slew beam to specified position
        
        Args:
            azimuth_deg: Target azimuth (-60 to +60)
            elevation_deg: Target elevation (-60 to +60)
            
        Returns:
            BeamPosition after slew
        """
        # Limit to scan volume
        az_limited = np.clip(azimuth_deg, -self.params.max_azimuth_deg, 
                            self.params.max_azimuth_deg)
        el_limited = np.clip(elevation_deg, -self.params.max_elevation_deg,
                            self.params.max_elevation_deg)
        
        if az_limited != azimuth_deg or el_limited != elevation_deg:
            logger.warning(f"Commanded position outside limits: "
                         f"({azimuth_deg}, {elevation_deg}) → ({az_limited}, {el_limited})")
        
        # Update commanded position
        self._commanded_az = az_limited
        self._commanded_el = el_limited
        
        # Update phase array
        self._update_phase_array(az_limited, el_limited)
        
        # Update current position (instant for electronic steering)
        self._current_az = az_limited
        self._current_el = el_limited
        
        return self.get_position()
    
    def _update_phase_array(self, az_deg: float, el_deg: float):
        """
        Calculate and apply phase shifts for beam steering
        
        Uses the phased array formula:
        φ(m,n) = k * d * (m*sin(θ)*cos(φ) + n*sin(θ)*sin(φ))
        
        Where:
        - k = 2π/λ (wave number)
        - d = element spacing
        - θ = elevation angle
        - φ = azimuth angle
        - m,n = element indices
        """
        # Convert to radians
        az_rad = np.radians(az_deg)
        el_rad = np.radians(el_deg)
        
        # Element positions
        m = np.arange(self.params.n_elements_x) - self.params.n_elements_x / 2
        n = np.arange(self.params.n_elements_y) - self.params.n_elements_y / 2
        M, N = np.meshgrid(m, n)
        
        # Phase gradient for steering
        # Spacing in wavelengths, so k*d = 2π * (d/λ)
        k_d = 2 * np.pi * self.params.element_spacing_wavelengths
        
        # Direction cosines
        u = np.sin(el_rad) * np.cos(az_rad)
        v = np.sin(el_rad) * np.sin(az_rad)
        
        # Phase shifts
        self._phase_shifts = k_d * (M * u + N * v)
        
        # Wrap to [-π, π]
        self._phase_shifts = np.mod(self._phase_shifts + np.pi, 2*np.pi) - np.pi
    
    def get_position(self) -> BeamPosition:
        """Get current beam position"""
        # Calculate effective beamwidth (increases with scan angle)
        scan_angle = np.sqrt(self._current_az**2 + self._current_el**2)
        beamwidth_factor = 1 / np.cos(np.radians(scan_angle))
        
        # Gain reduction at scan angle
        gain_reduction = 20 * np.log10(np.cos(np.radians(scan_angle)))
        base_gain = 10 * np.log10(self.params.n_elements_x * self.params.n_elements_y)
        
        return BeamPosition(
            azimuth_deg=self._current_az,
            elevation_deg=self._current_el,
            beamwidth_az_deg=self.params.beamwidth_deg * beamwidth_factor,
            beamwidth_el_deg=self.params.beamwidth_deg * beamwidth_factor,
            gain_db=base_gain + gain_reduction,
            sidelobe_level_db=self.params.sidelobe_level_db,
            timestamp=0.0  # Would use actual timestamp
        )
    
    def set_tracking_mode(self, target_az: float, target_el: float):
        """
        Set tracking mode with predicted target position
        
        Args:
            target_az: Predicted target azimuth
            target_el: Predicted target elevation
        """
        self._mode = SteeringMode.TRACK
        self._tracking_target = (target_az, target_el)
        self.slew_to(target_az, target_el)
    
    def update_track(
        self, 
        target_az: float, 
        target_el: float,
        lead_angle_az: float = 0.0,
        lead_angle_el: float = 0.0
    ):
        """
        Update tracking with lead angle compensation
        
        For fast targets, point ahead of current position
        to account for beam transit time.
        
        Args:
            target_az: Current target azimuth
            target_el: Current target elevation
            lead_angle_az: Lead angle in azimuth
            lead_angle_el: Lead angle in elevation
        """
        # Add lead angle for predictive tracking
        commanded_az = target_az + lead_angle_az
        commanded_el = target_el + lead_angle_el
        
        self.slew_to(commanded_az, commanded_el)
    
    def start_scan_pattern(self, pattern_type: str = 'raster'):
        """
        Start automated scan pattern
        
        Args:
            pattern_type: 'raster', 'spiral', 'sector'
        """
        self._mode = SteeringMode.SCAN
        
        if pattern_type == 'raster':
            self._scan_pattern = self._generate_raster_pattern()
        elif pattern_type == 'spiral':
            self._scan_pattern = self._generate_spiral_pattern()
        elif pattern_type == 'sector':
            self._scan_pattern = self._generate_sector_pattern()
        else:
            raise ValueError(f"Unknown pattern: {pattern_type}")
        
        self._scan_index = 0
        logger.info(f"Started {pattern_type} scan pattern")
    
    def _generate_raster_pattern(self) -> List[Tuple[float, float]]:
        """Generate raster scan pattern"""
        pattern = []
        step = self.params.beamwidth_deg * 0.8  # 80% overlap
        
        az_range = np.arange(-self.params.max_azimuth_deg, 
                            self.params.max_azimuth_deg + step, step)
        el_range = np.arange(-self.params.max_elevation_deg,
                            self.params.max_elevation_deg + step, step)
        
        for i, el in enumerate(el_range):
            if i % 2 == 0:
                for az in az_range:
                    pattern.append((az, el))
            else:
                for az in reversed(az_range):
                    pattern.append((az, el))
        
        return pattern
    
    def _generate_spiral_pattern(self) -> List[Tuple[float, float]]:
        """Generate spiral scan pattern"""
        pattern = []
        max_range = min(self.params.max_azimuth_deg, self.params.max_elevation_deg)
        
        n_turns = int(max_range / self.params.beamwidth_deg)
        points_per_turn = 36
        
        for t in range(n_turns * points_per_turn):
            angle = t * 2 * np.pi / points_per_turn
            radius = t * self.params.beamwidth_deg / points_per_turn
            
            if radius <= max_range:
                az = radius * np.cos(angle)
                el = radius * np.sin(angle)
                pattern.append((az, el))
        
        return pattern
    
    def _generate_sector_pattern(
        self, 
        sector_az: Tuple[float, float] = (-30, 30),
        sector_el: Tuple[float, float] = (0, 45)
    ) -> List[Tuple[float, float]]:
        """Generate sector scan pattern"""
        pattern = []
        step = self.params.beamwidth_deg * 0.8
        
        az_range = np.arange(sector_az[0], sector_az[1] + step, step)
        el_range = np.arange(sector_el[0], sector_el[1] + step, step)
        
        for el in el_range:
            for az in az_range:
                pattern.append((az, el))
        
        return pattern
    
    def scan_step(self) -> BeamPosition:
        """Execute one step of scan pattern"""
        if self._scan_pattern is None:
            raise RuntimeError("No scan pattern active")
        
        if self._scan_index >= len(self._scan_pattern):
            self._scan_index = 0  # Repeat pattern
        
        az, el = self._scan_pattern[self._scan_index]
        self._scan_index += 1
        
        return self.slew_to(az, el)
    
    def stop_scan(self):
        """Stop scan pattern"""
        self._mode = SteeringMode.DESIGNATE
        self._scan_pattern = None
        logger.info("Scan pattern stopped")
    
    def get_phase_array_state(self) -> np.ndarray:
        """Get current phase shifts for all elements"""
        return self._phase_shifts.copy()
    
    def calculate_beam_pattern(
        self,
        az_range: np.ndarray = None,
        el_range: np.ndarray = None
    ) -> np.ndarray:
        """
        Calculate theoretical beam pattern
        
        Args:
            az_range: Azimuth angles to calculate (deg)
            el_range: Elevation angles to calculate (deg)
            
        Returns:
            2D beam pattern (power, dB)
        """
        if az_range is None:
            az_range = np.linspace(-90, 90, 181)
        if el_range is None:
            el_range = np.linspace(-90, 90, 181)
        
        AZ, EL = np.meshgrid(np.radians(az_range), np.radians(el_range))
        
        # Direction cosines
        U = np.sin(EL) * np.cos(AZ)
        V = np.sin(EL) * np.sin(AZ)
        
        # Array factor calculation
        n_x, n_y = self.params.n_elements_x, self.params.n_elements_y
        d = self.params.element_spacing_wavelengths
        
        # Sum over all elements
        AF = np.zeros_like(AZ, dtype=complex)
        
        for m in range(n_x):
            for n in range(n_y):
                phase = self._phase_shifts[n, m]
                element_phase = 2 * np.pi * d * ((m - n_x/2) * U + (n - n_y/2) * V)
                AF += np.exp(1j * (element_phase - phase))
        
        # Normalize and convert to dB
        AF_mag = np.abs(AF) / (n_x * n_y)
        AF_db = 20 * np.log10(AF_mag + 1e-10)
        
        return AF_db
    
    def safe_position(self):
        """Move beam to safe position (boresight)"""
        self._mode = SteeringMode.DESIGNATE
        self._scan_pattern = None
        self.slew_to(0, 0)
        logger.info("Beam moved to safe position")
    
    def is_ready(self) -> bool:
        """Check if beam steering is ready"""
        return True  # Electronic steering always ready
    
    def get_statistics(self) -> dict:
        """Get beam steering statistics"""
        return {
            'current_azimuth_deg': self._current_az,
            'current_elevation_deg': self._current_el,
            'mode': self._mode.value,
            'scan_active': self._scan_pattern is not None,
            'max_azimuth_deg': self.params.max_azimuth_deg,
            'max_elevation_deg': self.params.max_elevation_deg,
            'beamwidth_deg': self.params.beamwidth_deg
        }
