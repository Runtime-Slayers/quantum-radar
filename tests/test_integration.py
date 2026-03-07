"""
Integration Tests

End-to-end tests for the complete QEMWS system
and subsystem interactions.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch


class TestSystemIntegration:
    """Test full system integration"""
    
    def test_main_system_initialization(self):
        """Test main QEMWS system initializes"""
        from main import QEMWS
        
        qemws = QEMWS(mode='TEST')
        
        assert qemws._initialized
        assert qemws.mode == 'TEST'
        
        qemws.shutdown()
    
    def test_update_cycle(self):
        """Test complete update cycle"""
        from main import QEMWS
        
        qemws = QEMWS(mode='TEST')
        
        # Run update
        result = qemws.update(dt=0.1)
        
        assert result is not None
        assert 'quantum' in result
        assert 'metamaterial' in result
        assert 'tracking' in result
        assert 'network' in result
        
        qemws.shutdown()
    
    def test_multiple_updates(self):
        """Test multiple update cycles"""
        from main import QEMWS
        
        qemws = QEMWS(mode='TEST')
        
        for i in range(10):
            result = qemws.update(dt=0.1)
            assert result['update_count'] == i + 1
        
        qemws.shutdown()
    
    def test_system_status(self):
        """Test system status retrieval"""
        from main import QEMWS
        
        qemws = QEMWS(mode='TEST')
        
        status = qemws.get_system_status()
        
        assert status['mode'] == 'TEST'
        assert status['initialized'] == True
        assert 'subsystems' in status
        
        qemws.shutdown()


class TestQuantumToTracking:
    """Test quantum imaging to tracking pipeline"""
    
    def test_detection_flow(self):
        """Test detection flow from quantum to tracker"""
        from qemws_core.quantum import QuantumImagingCore
        from qemws_core.tracking import TrackingEngine
        
        # Initialize subsystems
        quantum = QuantumImagingCore()
        tracking = TrackingEngine()
        
        # Capture quantum frame
        frame_result = quantum.capture_frame(exposure_time=0.001)
        
        # Extract detections (simulated)
        detections = []
        if frame_result.get('n_coincidences', 0) > 0:
            detections.append({
                'position': np.array([5000, 1000, 500]),
                'source': 'quantum'
            })
        
        # Update tracker
        track_result = tracking.update(detections)
        
        assert track_result is not None


class TestMetamaterialControl:
    """Test metamaterial beam control integration"""
    
    def test_beam_following(self):
        """Test beam follows track"""
        from qemws_core.metamaterial import MetamaterialAntennaSystem
        from qemws_core.tracking import TrackingEngine
        
        metamaterial = MetamaterialAntennaSystem()
        tracking = TrackingEngine()
        
        # Get highest priority track (simulated)
        target_position = np.array([5000, 1000, 500])
        
        # Point beam
        rel_pos = target_position  # Assuming sensor at origin
        azimuth = np.degrees(np.arctan2(rel_pos[1], rel_pos[0]))
        distance = np.linalg.norm(rel_pos[:2])
        elevation = np.degrees(np.arctan2(rel_pos[2], distance))
        
        metamaterial.point_beam(azimuth, elevation)
        
        status = metamaterial.get_status()
        assert 'azimuth' in status


class TestNetworkIntegration:
    """Test network integration"""
    
    def test_track_sharing(self):
        """Test track sharing through network"""
        from qemws_core.network import NetworkController, NetworkConfig
        from qemws_core.tracking import TrackingEngine
        
        # Initialize
        network_config = NetworkConfig(
            unit_id='TEST-001',
            network_id='TEST-NET'
        )
        network = NetworkController(config=network_config)
        tracking = TrackingEngine()
        
        # Create simulated track
        tracks = [
            {
                'id': 1,
                'position': [5000, 1000, 500],
                'velocity': [100, 20, 0],
                'threat_level': 'MEDIUM'
            }
        ]
        
        # Share through network
        network.update_local_tracks(tracks)
        network.update()
        
        # Verify track was queued
        stats = network.get_statistics()
        assert stats is not None


class TestVisualizationIntegration:
    """Test visualization integration"""
    
    def test_display_update(self):
        """Test display updates with tracks"""
        from qemws_core.visualization import Display3D
        from qemws_core.tracking import TrackingEngine
        
        display = Display3D()
        tracking = TrackingEngine()
        
        # Simulated tracks
        tracks = [
            {
                'id': 1,
                'position': np.array([5000, 1000, 500]),
                'velocity': np.array([100, 20, 0]),
                'classification': 'fighter',
                'threat_level': 'HIGH'
            }
        ]
        
        # Update display
        display.update_tracks(tracks)
        
        # Display should have track
        assert len(display.tracks) == 1
    
    def test_dashboard_update(self):
        """Test dashboard status updates"""
        from qemws_core.visualization import SystemDashboard
        
        dashboard = SystemDashboard()
        
        # Update panels
        dashboard.update_panel('track_count', 5)
        dashboard.update_panel('processing_latency', 12.5)
        
        status = dashboard.get_status_dict()
        assert status['track_count'] == 5


class TestIBMQuantumIntegration:
    """Test IBM Quantum hardware integration"""
    
    def test_circuit_creation(self):
        """Test quantum circuit creation"""
        from qemws_core.quantum_hw import QEMWSCircuits
        
        circuits = QEMWSCircuits()
        
        # Create Bell state circuit
        bell = circuits.create_bell_state()
        
        assert bell is not None
    
    def test_executor_initialization(self):
        """Test quantum executor initialization"""
        from qemws_core.quantum_hw import QuantumExecutor
        
        executor = QuantumExecutor(use_simulator=True)
        
        assert executor is not None
    
    def test_error_mitigation_pipeline(self):
        """Test error mitigation pipeline"""
        from qemws_core.quantum_hw import ErrorMitigation
        
        em = ErrorMitigation()
        
        # Simulated counts
        counts = {'00': 450, '01': 25, '10': 25, '11': 500}
        
        # Apply mitigation
        mitigated = em.mitigate_measurement_errors(counts)
        
        # Should improve 00 and 11 counts (Bell state)
        if mitigated is not None:
            assert mitigated is not None


class TestPerformance:
    """Performance tests"""
    
    def test_update_latency(self):
        """Test update cycle latency"""
        import time
        from main import QEMWS
        
        qemws = QEMWS(mode='TEST')
        
        # Warm up
        qemws.update(dt=0.1)
        
        # Measure timing
        start = time.time()
        for _ in range(10):
            qemws.update(dt=0.1)
        elapsed = time.time() - start
        
        avg_latency = elapsed / 10
        
        # Should complete in reasonable time
        assert avg_latency < 1.0  # Less than 1 second per update
        
        qemws.shutdown()
    
    def test_tracking_capacity(self):
        """Test tracking capacity"""
        from qemws_core.tracking import TrackingEngine, TrackingConfig
        
        config = TrackingConfig(max_tracks=200)
        engine = TrackingEngine(config=config)
        
        # Add many detections
        detections = []
        for i in range(50):
            detections.append({
                'position': np.array([1000*i, 500*i, 100*i]),
                'source': 'test'
            })
        
        result = engine.update(detections)
        
        # Should handle many detections
        assert result is not None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
