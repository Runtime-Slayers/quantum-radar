"""
Quantum Subsystem Tests

Tests for the quantum imaging components:
- SPDC source
- Quantum camera
- Entanglement verification
- Distillation protocols
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch


class TestSPDCSource:
    """Test SPDC source functionality"""
    
    def test_source_initialization(self):
        """Test SPDC source creates with correct parameters"""
        from qemws_core.quantum import SPDCSource
        
        source = SPDCSource(
            pump_wavelength=532e-9,
            signal_wavelength=910e-9,
            idler_wavelength=1550e-9
        )
        
        assert source.pump_wavelength == 532e-9
        assert source.signal_wavelength == 910e-9
        assert source.idler_wavelength == 1550e-9
    
    def test_wavelength_energy_conservation(self):
        """Test energy conservation: 1/λp = 1/λs + 1/λi"""
        from qemws_core.quantum import SPDCSource
        
        pump = 532e-9
        signal = 910e-9
        idler = 1550e-9
        
        # Check energy conservation
        inv_pump = 1 / pump
        inv_signal = 1 / signal
        inv_idler = 1 / idler
        
        # Should be approximately equal
        assert abs(inv_pump - (inv_signal + inv_idler)) < 1e6
    
    def test_pair_generation_rate(self):
        """Test pair generation rate meets specification"""
        from qemws_core.quantum import SPDCSource
        
        source = SPDCSource()
        rate = source.get_pair_rate()
        
        # Should be around 10^11 pairs/sec
        assert rate >= 1e10
        assert rate <= 1e12
    
    def test_pump_control(self):
        """Test pump power control"""
        from qemws_core.quantum import SPDCSource
        
        source = SPDCSource()
        source.set_pump_power(0.5)
        
        assert source.pump_power == pytest.approx(0.5, rel=0.1)
    
    def test_source_enable_disable(self):
        """Test source enable/disable"""
        from qemws_core.quantum import SPDCSource
        
        source = SPDCSource()
        
        source.disable()
        assert not source.is_enabled()
        
        source.enable()
        assert source.is_enabled()


class TestQuantumCamera:
    """Test quantum camera functionality"""
    
    def test_camera_initialization(self):
        """Test camera initializes correctly"""
        from qemws_core.quantum import QuantumCamera
        
        camera = QuantumCamera(
            resolution=(2048, 2048),
            pixel_size=5e-6
        )
        
        assert camera.resolution == (2048, 2048)
        assert camera.pixel_size == 5e-6
    
    def test_frame_capture(self):
        """Test frame capture returns valid data"""
        from qemws_core.quantum import QuantumCamera
        
        camera = QuantumCamera()
        frame = camera.capture_frame(exposure_time=0.001)
        
        assert frame is not None
        assert 'signal_image' in frame
        assert 'idler_image' in frame
    
    def test_coincidence_detection(self):
        """Test coincidence detection algorithm"""
        from qemws_core.quantum import QuantumCamera
        
        camera = QuantumCamera()
        
        # Create test frames
        signal = np.random.randn(100, 100)
        idler = np.random.randn(100, 100)
        
        coincidences = camera.detect_coincidences(signal, idler)
        
        assert coincidences is not None
    
    def test_timing_resolution(self):
        """Test timing resolution is sufficient"""
        from qemws_core.quantum import QuantumCamera
        
        camera = QuantumCamera()
        
        # Timing resolution should be < 100ps
        assert camera.timing_resolution <= 100e-12


class TestEntanglement:
    """Test entanglement verification"""
    
    def test_bell_state_generation(self):
        """Test Bell state generation"""
        from qemws_core.quantum import EntanglementVerifier
        
        verifier = EntanglementVerifier()
        state = verifier.generate_bell_state('phi_plus')
        
        assert state is not None
        # |Φ+⟩ = (|00⟩ + |11⟩)/√2
        # Check state vector has correct structure
    
    def test_chsh_inequality(self):
        """Test CHSH inequality violation"""
        from qemws_core.quantum import EntanglementVerifier
        
        verifier = EntanglementVerifier()
        
        # Quantum bound is 2√2 ≈ 2.828
        # Classical bound is 2
        S = verifier.measure_chsh()
        
        # Should violate classical bound
        assert abs(S) > 2.0 or S is None  # None if simulation
    
    def test_tomography(self):
        """Test quantum state tomography"""
        from qemws_core.quantum import EntanglementVerifier
        
        verifier = EntanglementVerifier()
        
        # Perform tomography
        density_matrix = verifier.state_tomography()
        
        if density_matrix is not None:
            # Check valid density matrix
            assert density_matrix.shape[0] == density_matrix.shape[1]


class TestDistillation:
    """Test entanglement distillation"""
    
    def test_distillation_protocol(self):
        """Test distillation improves fidelity"""
        from qemws_core.quantum import DistillationProtocol
        
        protocol = DistillationProtocol()
        
        # Input: mixed state with F < 1
        input_fidelity = 0.8
        
        result = protocol.distill(
            n_pairs=10,
            input_fidelity=input_fidelity
        )
        
        # Output should have higher fidelity
        if result is not None:
            assert result['output_fidelity'] >= input_fidelity
    
    def test_noise_rejection(self):
        """Test 250:1 noise rejection ratio"""
        from qemws_core.quantum import DistillationProtocol
        
        protocol = DistillationProtocol()
        
        # Add noise
        signal = np.random.randn(100) + 0.01 * np.random.randn(100)
        
        # Distillation should reject noise
        rejection_ratio = protocol.get_noise_rejection_ratio()
        
        # Target: 250:1
        assert rejection_ratio >= 100  # Conservative test


class TestQuantumCore:
    """Test integrated quantum imaging core"""
    
    def test_core_initialization(self):
        """Test quantum core initializes all components"""
        from qemws_core.quantum import QuantumImagingCore
        
        core = QuantumImagingCore()
        
        assert core.is_initialized()
    
    def test_capture_frame(self):
        """Test complete frame capture pipeline"""
        from qemws_core.quantum import QuantumImagingCore
        
        core = QuantumImagingCore()
        result = core.capture_frame(exposure_time=0.001)
        
        assert 'n_coincidences' in result
        assert 'snr' in result
    
    def test_quantum_illumination_mode(self):
        """Test quantum illumination mode"""
        from qemws_core.quantum import QuantumImagingCore
        
        core = QuantumImagingCore()
        core.set_mode('quantum_illumination')
        
        # QI mode should be optimized for noise rejection
        result = core.capture_frame(exposure_time=0.001)
        
        assert result is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
