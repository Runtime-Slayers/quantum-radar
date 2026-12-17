"""
Metamaterial Antenna System Controller
Integrates beam steering, phased array, and absorber subsystems

Main controller for QEMWS metamaterial antenna capabilities:
- Electronic beam steering
- Dual-band phased array
- Stealth/RCS reduction
"""

import numpy as np
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
import logging

from .beam_steering import BeamSteeringController, BeamPosition, SteeringParameters
from .phased_array import PhasedArrayAntenna, ArrayParameters
from .absorber import MetamaterialAbsorber, AbsorberParameters

logger = logging.getLogger("QEMWS.MetamaterialSystem")


@dataclass
class AntennaStatus:
    """Complete antenna system status"""
    beam_position: BeamPosition
    array_efficiency: float
    stealth_active: bool
    rcs_dbsm: float
    ir_reduction: float
    power_watts: float
    temperature_c: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            'azimuth': self.beam_position.azimuth_deg,
            'elevation': self.beam_position.elevation_deg,
            'beam_position': self.beam_position,
            'array_efficiency': self.array_efficiency,
            'stealth_active': self.stealth_active,
            'rcs_dbsm': self.rcs_dbsm,
            'ir_reduction': self.ir_reduction,
            'power_watts': self.power_watts,
            'temperature_c': self.temperature_c,
        }

    def __contains__(self, key: str) -> bool:
        return key in self.to_dict()

    def __getitem__(self, key: str) -> Any:
        return self.to_dict()[key]


class MetamaterialAntennaSystem:
    """
    Metamaterial Antenna System
    
    Integrates all metamaterial subsystems for QEMWS:
    
    1. Beam Steering - Electronic pointing control
    2. Phased Array - Beam forming for both wavelengths
    3. Absorber - Platform stealth
    
    Key specifications:
    - Aperture: 30 cm diameter
    - Beamwidth: 0.5°
    - Steering: ±60°
    - Sidelobes: < -40 dB
    - RCS: < -20 dBsm
    """
    
    def __init__(self, config: Optional[dict] = None):
        """
        Initialize metamaterial antenna system
        
        Args:
            config: System configuration
        """
        self.config = config or {}
        
        # Initialize subsystems
        self.beam_steering = BeamSteeringController(config=config)
        self.phased_array = PhasedArrayAntenna(config=config)
        self.absorber = MetamaterialAbsorber(config=config)
        
        # State
        self._initialized = True
        self._hardware_started = False
        self._power_watts = 0.0
        self._temperature_c = 25.0
        self.scan_pattern: Optional[str] = None
        self._scan_config: Dict[str, Any] = {}
        self._scanning: bool = False
        self.stealth_mode_enabled: bool = False
        
        # Performance tracking
        self._total_slews = 0
        self._scan_time_sec = 0.0
        
        logger.info("Metamaterial antenna system created")
    
    def initialize(self) -> bool:
        """Initialize all antenna subsystems"""
        logger.info("Initializing metamaterial antenna system...")
        
        try:
            # Initialize subsystems
            if not self.beam_steering.initialize():
                logger.error("Beam steering initialization failed")
                return False
            
            if not self.phased_array.initialize():
                logger.error("Phased array initialization failed")
                return False
            
            if not self.absorber.initialize():
                logger.error("Absorber initialization failed")
                return False
            
            self._initialized = True
            self._hardware_started = True
            self._power_watts = 50.0  # Idle power
            
            logger.info("Metamaterial antenna system initialized")
            return True
            
        except Exception as e:
            logger.error(f"Initialization error: {e}")
            return False
    
    def calibrate(self) -> bool:
        """Calibrate antenna system"""
        logger.info("Calibrating metamaterial antenna system...")
        
        # Calibrate beam steering
        self.beam_steering.calibrate()
        
        # Verify phased array
        pattern = self.phased_array.calculate_far_field_pattern()
        peak_idx = np.unravel_index(np.argmax(pattern), pattern.shape)
        logger.info(f"Array pattern peak at index {peak_idx}")
        
        # Test absorber at key frequencies
        test_freqs = [10, 18, 35]  # X, Ku, Ka bands
        for freq in test_freqs:
            absorption = self.absorber.calculate_absorption(freq)
            logger.info(f"Absorption at {freq} GHz: {absorption:.3f}")
        
        logger.info("Calibration complete")
        return True
    
    def slew_to(
        self,
        azimuth_deg: float,
        elevation_deg: float,
        lead_angle_az: float = 0.0,
        lead_angle_el: float = 0.0
    ) -> BeamPosition:
        """
        Slew beam to target position with optional lead angle
        
        Args:
            azimuth_deg: Target azimuth
            elevation_deg: Target elevation
            lead_angle_az: Azimuth lead angle for moving targets
            lead_angle_el: Elevation lead angle
            
        Returns:
            Final beam position
        """
        if not self._initialized:
            raise RuntimeError("System not initialized")
        
        # Add lead angles
        final_az = azimuth_deg + lead_angle_az
        final_el = elevation_deg + lead_angle_el
        
        # Slew beam steering
        position = self.beam_steering.slew_to(final_az, final_el)
        
        # Update phased array
        self.phased_array.set_dual_band_beam(final_az, final_el)
        
        self._total_slews += 1
        self._power_watts = 100.0  # Active power
        
        return position
    
    def track_target(
        self,
        target_az: float,
        target_el: float,
        velocity_az_deg_sec: float = 0.0,
        velocity_el_deg_sec: float = 0.0
    ):
        """
        Track moving target with prediction
        
        Args:
            target_az: Current target azimuth
            target_el: Current target elevation
            velocity_az_deg_sec: Angular velocity in azimuth
            velocity_el_deg_sec: Angular velocity in elevation
        """
        # Calculate lead angle based on beam transit time
        # Assuming target at 25 km, transit time ≈ 83 μs
        transit_time_sec = 83e-6
        
        lead_az = velocity_az_deg_sec * transit_time_sec
        lead_el = velocity_el_deg_sec * transit_time_sec
        
        # Set tracking mode
        self.beam_steering.set_tracking_mode(target_az, target_el)
        
        # Slew with lead angle
        self.slew_to(target_az, target_el, lead_az, lead_el)
    
    def start_search_pattern(self, pattern: str = 'sector'):
        """
        Start automated search pattern
        
        Args:
            pattern: 'raster', 'spiral', 'sector'
        """
        self.beam_steering.start_scan_pattern(pattern)
        logger.info(f"Started {pattern} search pattern")
    
    def scan_step(self) -> BeamPosition:
        """Execute one step of search pattern"""
        position = self.beam_steering.scan_step()
        
        # Update phased array for new position
        self.phased_array.set_dual_band_beam(
            position.azimuth_deg,
            position.elevation_deg
        )
        
        return position
    
    def stop_scan(self):
        """Stop search pattern"""
        self.beam_steering.stop_scan()
    
    def get_stealth_status(
        self,
        threat_freq_ghz: float = 10.0,
        threat_angle_deg: float = 0.0
    ) -> Dict[str, float]:
        """
        Get current stealth performance
        
        Args:
            threat_freq_ghz: Threat radar frequency
            threat_angle_deg: Angle to threat
            
        Returns:
            Stealth metrics
        """
        absorption = self.absorber.calculate_absorption(threat_freq_ghz, threat_angle_deg)
        rcs_reduction = self.absorber.calculate_rcs_reduction(0, threat_freq_ghz, threat_angle_deg)
        ir_reduction = self.absorber.calculate_ir_reduction()
        
        return {
            'absorption': absorption,
            'rcs_dbsm': rcs_reduction,
            'ir_reduction_factor': ir_reduction,
            'detection_probability': max(0.01, 1 - absorption)
        }
    
    def get_beam_pattern(
        self,
        wavelength_nm: float = 910.0
    ) -> np.ndarray:
        """
        Get current beam pattern
        
        Args:
            wavelength_nm: Wavelength for pattern
            
        Returns:
            2D beam pattern in dB
        """
        return self.phased_array.calculate_far_field_pattern(wavelength_nm)
    
    def safe_position(self):
        """Move to safe position (boresight)"""
        self.beam_steering.safe_position()
        self.phased_array.set_dual_band_beam(0, 0)
        self._power_watts = 50.0
        logger.info("Antenna moved to safe position")
    
    def get_status(self) -> AntennaStatus:
        """Get complete antenna status"""
        position = self.beam_steering.get_position()
        array_stats = self.phased_array.get_statistics()
        stealth = self.get_stealth_status()
        
        return AntennaStatus(
            beam_position=position,
            array_efficiency=array_stats['element_efficiency'],
            stealth_active=self.absorber.is_ready(),
            rcs_dbsm=stealth['rcs_dbsm'],
            ir_reduction=stealth['ir_reduction_factor'],
            power_watts=self._power_watts,
            temperature_c=self._temperature_c
        )
    
    def is_initialized(self) -> bool:
        """Check if metamaterial system is initialized."""
        return self._initialized
    
    def point_beam(self, azimuth: float, elevation: float) -> BeamPosition:
        """Point beam to target azimuth and elevation."""
        if not self._hardware_started:
            self.initialize()
        return self.slew_to(azimuth, elevation)
    
    def set_scan_pattern(
        self,
        pattern: str = 'raster',
        azimuth_start: float = -60.0,
        azimuth_end: float = 60.0,
        elevation_start: float = -10.0,
        elevation_end: float = 90.0,
        scan_rate: float = 10.0
    ):
        """Configure volume scan pattern."""
        self.scan_pattern = pattern
        self._scan_config = {
            'pattern': pattern,
            'azimuth_start': azimuth_start,
            'azimuth_end': azimuth_end,
            'elevation_start': elevation_start,
            'elevation_end': elevation_end,
            'scan_rate': scan_rate,
        }
    
    def start_scan(self):
        """Start configured scan pattern."""
        if not self._hardware_started:
            self.initialize()
        pat = self.scan_pattern or 'sector'
        self.beam_steering.start_scan_pattern(pat)
        self._scanning = True
    
    def update(self, dt: float = 0.1) -> Dict[str, Any]:
        """Advance electronic beam state by dt."""
        if not self._hardware_started:
            self.initialize()
        if self._scanning and self.beam_steering._scan_pattern:
            pos = self.scan_step()
        else:
            pos = self.beam_steering.get_position()
        return {
            'azimuth': pos.azimuth_deg,
            'elevation': pos.elevation_deg,
            'gain_db': pos.gain_db,
        }
    
    def set_stealth_mode(self, enabled: bool = True):
        """Enable or disable metamaterial absorber stealth mode."""
        self.stealth_mode_enabled = bool(enabled)
        if enabled:
            self.absorber.initialize()
        else:
            self.absorber.shutdown()
    
    def is_ready(self) -> bool:
        """Check if system is ready"""
        return (self._initialized and 
                self.beam_steering.is_ready() and
                self.absorber.is_ready())
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get comprehensive statistics"""
        return {
            'initialized': self._initialized,
            'total_slews': self._total_slews,
            'power_watts': self._power_watts,
            'temperature_c': self._temperature_c,
            'beam_steering': self.beam_steering.get_statistics(),
            'phased_array': self.phased_array.get_statistics(),
            'absorber': self.absorber.get_statistics()
        }
    
    def shutdown(self):
        """Shutdown antenna system"""
        logger.info("Shutting down metamaterial antenna system...")
        
        self.safe_position()
        self.phased_array.shutdown()
        self.absorber.shutdown()
        
        self._initialized = False
        self._power_watts = 0.0
        
        logger.info("Metamaterial antenna system shutdown complete")
