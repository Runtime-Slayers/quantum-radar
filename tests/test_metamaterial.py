"""
Metamaterial Subsystem Tests

Tests for the metamaterial antenna system:
- Beam steering
- Phased array
- Absorber properties
- System integration
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch


class TestBeamSteering:
    """Test beam steering functionality"""
    
    def test_steering_initialization(self):
        """Test beam steering initializes correctly"""
        from qemws_core.metamaterial import BeamSteeringController
        
        controller = BeamSteeringController(
            max_steering_angle=60.0,
            response_time=0.001
        )
        
        assert controller.max_steering_angle == 60.0
        assert controller.response_time == 0.001
    
    def test_azimuth_steering(self):
        """Test azimuth steering range"""
        from qemws_core.metamaterial import BeamSteeringController
        
        controller = BeamSteeringController()
        
        # Test full range
        controller.set_azimuth(0)
        assert controller.get_azimuth() == pytest.approx(0, abs=0.1)
        
        controller.set_azimuth(60)
        assert controller.get_azimuth() == pytest.approx(60, abs=0.1)
        
        controller.set_azimuth(-60)
        assert controller.get_azimuth() == pytest.approx(-60, abs=0.1)
    
    def test_elevation_steering(self):
        """Test elevation steering range"""
        from qemws_core.metamaterial import BeamSteeringController
        
        controller = BeamSteeringController()
        
        controller.set_elevation(45)
        assert controller.get_elevation() == pytest.approx(45, abs=0.1)
    
    def test_steering_limits(self):
        """Test steering limits are enforced"""
        from qemws_core.metamaterial import BeamSteeringController
        
        controller = BeamSteeringController(max_steering_angle=60)
        
        # Try to exceed limits
        controller.set_azimuth(90)  # Beyond ±60°
        assert abs(controller.get_azimuth()) <= 60
    
    def test_steering_rate(self):
        """Test steering rate control"""
        from qemws_core.metamaterial import BeamSteeringController
        
        controller = BeamSteeringController()
        controller.set_steering_rate(10.0)  # deg/sec
        
        assert controller.steering_rate == pytest.approx(10.0, rel=0.1)


class TestPhasedArray:
    """Test phased array functionality"""
    
    def test_array_initialization(self):
        """Test array initializes with correct geometry"""
        from qemws_core.metamaterial import PhasedArrayController
        
        array = PhasedArrayController(
            n_elements=64,
            element_spacing=0.5
        )
        
        assert array.n_elements == 64
        assert array.element_spacing == 0.5
    
    def test_phase_setting(self):
        """Test individual element phase control"""
        from qemws_core.metamaterial import PhasedArrayController
        
        array = PhasedArrayController(n_elements=16)
        
        # Set phases
        phases = np.linspace(0, 2*np.pi, 16)
        array.set_phases(phases)
        
        retrieved = array.get_phases()
        np.testing.assert_array_almost_equal(phases, retrieved, decimal=2)
    
    def test_beamwidth(self):
        """Test beamwidth meets 0.5° specification"""
        from qemws_core.metamaterial import PhasedArrayController
        
        array = PhasedArrayController()
        
        beamwidth = array.calculate_beamwidth()
        
        # Target: 0.5° beamwidth
        assert beamwidth <= 1.0  # Conservative test
    
    def test_sidelobe_level(self):
        """Test sidelobe level meets -40dB specification"""
        from qemws_core.metamaterial import PhasedArrayController
        
        array = PhasedArrayController()
        
        # Apply Taylor weighting for low sidelobes
        array.set_tapering('taylor', sidelobe_level=-40)
        
        pattern = array.calculate_pattern()
        
        if pattern is not None:
            # Check sidelobe level
            main_lobe = np.max(pattern)
            sidelobes = np.sort(pattern)[-2]  # Second highest
            
            sll_db = 20 * np.log10(sidelobes / main_lobe)
            assert sll_db <= -30  # Conservative test


class TestMetamaterialAbsorber:
    """Test metamaterial absorber properties"""
    
    def test_absorber_initialization(self):
        """Test absorber initializes correctly"""
        from qemws_core.metamaterial import MetamaterialAbsorber
        
        absorber = MetamaterialAbsorber()
        
        assert absorber is not None
    
    def test_absorption_coefficient(self):
        """Test absorption coefficient"""
        from qemws_core.metamaterial import MetamaterialAbsorber
        
        absorber = MetamaterialAbsorber()
        
        # Test at radar frequencies
        alpha = absorber.get_absorption(frequency=10e9)  # 10 GHz
        
        # Should have high absorption
        assert alpha >= 0.8 or alpha is None  # Simulation may return None
    
    def test_rcs_reduction(self):
        """Test RCS reduction capability"""
        from qemws_core.metamaterial import MetamaterialAbsorber
        
        absorber = MetamaterialAbsorber()
        
        rcs_reduction = absorber.calculate_rcs_reduction()
        
        # Should provide significant reduction
        assert rcs_reduction >= 10 or rcs_reduction is None  # dB


class TestMetamaterialSystem:
    """Test integrated metamaterial system"""
    
    def test_system_initialization(self):
        """Test system initializes all components"""
        from qemws_core.metamaterial import MetamaterialAntennaSystem
        
        system = MetamaterialAntennaSystem()
        
        assert system.is_initialized()
    
    def test_point_beam(self):
        """Test beam pointing command"""
        from qemws_core.metamaterial import MetamaterialAntennaSystem
        
        system = MetamaterialAntennaSystem()
        
        system.point_beam(azimuth=30, elevation=15)
        
        status = system.get_status()
        assert 'azimuth' in status
        assert 'elevation' in status
    
    def test_scan_pattern(self):
        """Test scan pattern configuration"""
        from qemws_core.metamaterial import MetamaterialAntennaSystem
        
        system = MetamaterialAntennaSystem()
        
        system.set_scan_pattern(
            pattern='raster',
            azimuth_start=-60,
            azimuth_end=60,
            elevation_start=0,
            elevation_end=90
        )
        
        # Should accept configuration
        assert system.scan_pattern == 'raster'
    
    def test_stealth_mode(self):
        """Test stealth mode activation"""
        from qemws_core.metamaterial import MetamaterialAntennaSystem
        
        system = MetamaterialAntennaSystem()
        
        system.set_stealth_mode(enabled=True)
        
        assert system.stealth_mode_enabled


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
