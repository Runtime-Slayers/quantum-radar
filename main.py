"""
QEMWS - Quantum Electromagnetic Metamaterial Warfare System
Main Entry Point

This is the primary entry point for the QEMWS defense
network system. It provides initialization, configuration,
and operation of all subsystems.

Reference:
QEMWS Document: Revolutionary defense sensing technology
combining quantum imaging, metamaterial antennas, LPI
waveforms, and photoacoustic imaging.

Performance Targets:
- 25-50 km tracking range
- <0.01 detection probability
- 250:1 noise rejection ratio
- 0.5° beamwidth with -40dB sidelobes
"""

import numpy as np
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("QEMWS")

# Import all subsystems
from qemws_core.quantum import QuantumImagingCore
from qemws_core.metamaterial import MetamaterialAntennaSystem
from qemws_core.lpi import LPISubsystem
from qemws_core.photoacoustic import PhotoacousticEngine
from qemws_core.signal_processing import SignalProcessingCore
from qemws_core.tracking import TrackingEngine, TrackingConfig
from qemws_core.network import NetworkController, NetworkConfig
from qemws_core.visualization import Display3D, DisplayConfig, SystemDashboard


class QEMWS:
    """
    Quantum Electromagnetic Metamaterial Warfare System
    
    Main controller class integrating all QEMWS
    subsystems for coordinated operation.
    
    Subsystems:
    1. Quantum Imaging (SPDC + coincidence detection)
    2. Metamaterial Antenna (beam steering + stealth)
    3. LPI Waveform (frequency hopping + phase coding)
    4. Photoacoustic Imaging (through-material sensing)
    5. Signal Processing (holography + GPU acceleration)
    6. Multi-Target Tracking (Kalman + threat assessment)
    7. Network Integration (C4ISR + LINK-16)
    8. Visualization (3D display + dashboard)
    """
    
    def __init__(
        self,
        config_path: Optional[str] = None,
        mode: str = "OPERATIONAL"
    ):
        """
        Initialize QEMWS system
        
        Args:
            config_path: Path to configuration file
            mode: Operating mode (OPERATIONAL, TRAINING, TEST)
        """
        self.mode = mode
        self._initialized = False
        
        # Load configuration
        self._config = self._load_config(config_path)
        
        # Initialize subsystems
        self._init_subsystems()
        
        # System state
        self._position = np.zeros(3)
        self._velocity = np.zeros(3)
        
        # Statistics
        self._update_count = 0
        
        logger.info(f"QEMWS initialized in {mode} mode")
        self._initialized = True
    
    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """Load system configuration"""
        default_config = {
            'quantum': {
                'pump_wavelength_nm': 532,
                'signal_wavelength_nm': 910,
                'idler_wavelength_nm': 1550,
                'pair_rate': 1e11
            },
            'metamaterial': {
                'steering_range_deg': 60,
                'beamwidth_deg': 0.5,
                'sidelobe_level_db': -40
            },
            'lpi': {
                'time_bandwidth_product': 10000,
                'detection_threshold': 0.01
            },
            'tracking': {
                'max_tracks': 200,
                'range_km': 50
            },
            'network': {
                'unit_id': 'QEMWS-001',
                'network_id': 'DEFENSE-NET'
            }
        }
        
        if config_path:
            try:
                import yaml
                with open(config_path, 'r') as f:
                    file_config = yaml.safe_load(f)
                default_config.update(file_config)
            except Exception as e:
                logger.warning(f"Failed to load config: {e}")
        
        return default_config
    
    def _init_subsystems(self):
        """Initialize all subsystems"""
        logger.info("Initializing QEMWS subsystems...")
        
        # Quantum Imaging
        self.quantum = QuantumImagingCore()
        
        # Metamaterial Antenna
        self.metamaterial = MetamaterialAntennaSystem()
        
        # LPI Waveform
        self.lpi = LPISubsystem()
        
        # Photoacoustic
        self.photoacoustic = PhotoacousticEngine()
        
        # Signal Processing
        self.signal = SignalProcessingCore()
        
        # Tracking
        tracking_config = TrackingConfig(
            max_tracks=self._config['tracking']['max_tracks'],
            threat_assessment_enabled=True
        )
        self.tracking = TrackingEngine(config=tracking_config)
        
        # Network
        network_config = NetworkConfig(
            unit_id=self._config['network']['unit_id'],
            network_id=self._config['network']['network_id']
        )
        self.network = NetworkController(config=network_config)
        
        # Visualization
        self.display = Display3D()
        self.dashboard = SystemDashboard()
        
        logger.info("All subsystems initialized")
    
    def update(self, dt: float = 0.1) -> Dict[str, Any]:
        """
        Main update cycle
        
        Performs one cycle of:
        1. Quantum imaging frame capture
        2. Signal processing
        3. Track update
        4. Threat assessment
        5. Network sharing
        
        Args:
            dt: Time step in seconds
            
        Returns:
            Update results
        """
        results = {}
        
        # Step 1: Quantum imaging
        quantum_result = self.quantum.capture_frame(
            exposure_time=0.001  # 1ms exposure
        )
        results['quantum'] = {
            'coincidences': quantum_result.get('n_coincidences', 0),
            'snr': quantum_result.get('snr', 0)
        }
        
        # Step 2: Beam steering update
        beam_result = self.metamaterial.update(dt)
        results['metamaterial'] = {
            'azimuth': beam_result.get('azimuth', 0),
            'elevation': beam_result.get('elevation', 0)
        }
        
        # Step 3: Process detections
        detections = self._extract_detections(quantum_result)
        
        # Step 4: Update tracker
        track_result = self.tracking.update(detections)
        results['tracking'] = {
            'track_count': track_result.get('track_count', 0),
            'processing_time_ms': track_result.get('processing_time_ms', 0)
        }
        
        # Step 5: Update network
        tracks_for_network = [
            {
                'id': t.id,
                'position': t.get_position().tolist(),
                'velocity': t.get_velocity().tolist(),
                'threat_level': 'UNKNOWN'
            }
            for t in self.tracking.get_confirmed_tracks()
        ]
        self.network.update_local_tracks(tracks_for_network)
        network_result = self.network.update()
        results['network'] = {
            'messages_sent': len(network_result.get('c4isr_messages', []))
        }
        
        # Step 6: Update visualization
        self.display.update_tracks([
            {
                'id': t.id,
                'position': t.get_position(),
                'velocity': t.get_velocity(),
                'classification': 'UNKNOWN',
                'threat_level': 'UNKNOWN'
            }
            for t in self.tracking.get_confirmed_tracks()
        ])
        
        # Update dashboard
        self.dashboard.update_panel('track_count', track_result.get('track_count', 0))
        self.dashboard.update_panel('processing_latency', track_result.get('processing_time_ms', 0))
        
        self._update_count += 1
        results['update_count'] = self._update_count
        
        return results
    
    def _extract_detections(
        self,
        quantum_result: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Extract target detections from quantum data"""
        detections = []
        
        # Process coincidence data
        coincidences = quantum_result.get('coincidences', [])
        for coin in coincidences:
            if isinstance(coin, np.ndarray):
                detections.append({
                    'position': coin,
                    'source': 'quantum'
                })
        
        return detections
    
    def scan_volume(
        self,
        azimuth_range: tuple = (-60, 60),
        elevation_range: tuple = (-10, 90),
        scan_rate_deg_s: float = 10.0
    ) -> Dict[str, Any]:
        """
        Perform volume scan
        
        Args:
            azimuth_range: Azimuth scan range in degrees
            elevation_range: Elevation scan range in degrees
            scan_rate_deg_s: Scan rate in degrees per second
            
        Returns:
            Scan results
        """
        logger.info(f"Starting volume scan: Az {azimuth_range}, El {elevation_range}")
        
        # Configure beam steering
        self.metamaterial.set_scan_pattern(
            pattern='raster',
            azimuth_start=azimuth_range[0],
            azimuth_end=azimuth_range[1],
            elevation_start=elevation_range[0],
            elevation_end=elevation_range[1],
            scan_rate=scan_rate_deg_s
        )
        
        # Start scan (in practice, would run asynchronously)
        self.metamaterial.start_scan()
        
        return {
            'status': 'scanning',
            'azimuth_range': azimuth_range,
            'elevation_range': elevation_range,
            'scan_rate': scan_rate_deg_s
        }
    
    def track_target(
        self,
        target_position: np.ndarray
    ) -> Dict[str, Any]:
        """
        Track specific target
        
        Args:
            target_position: Target position [x, y, z]
            
        Returns:
            Tracking result
        """
        # Point beam at target
        rel_pos = target_position - self._position
        azimuth = np.degrees(np.arctan2(rel_pos[1], rel_pos[0]))
        distance = np.linalg.norm(rel_pos[:2])
        elevation = np.degrees(np.arctan2(rel_pos[2], distance))
        
        self.metamaterial.point_beam(azimuth, elevation)
        
        return {
            'azimuth': azimuth,
            'elevation': elevation,
            'range': np.linalg.norm(rel_pos)
        }
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status"""
        return {
            'mode': self.mode,
            'initialized': self._initialized,
            'update_count': self._update_count,
            'position': self._position.tolist(),
            'subsystems': {
                'quantum': self.quantum.get_status(),
                'metamaterial': self.metamaterial.get_status(),
                'lpi': self.lpi.get_status(),
                'tracking': self.tracking.get_statistics(),
                'network': self.network.get_statistics()
            },
            'dashboard': self.dashboard.get_status_dict()
        }
    
    def set_position(self, position: np.ndarray, velocity: np.ndarray = None):
        """Set system position"""
        self._position = np.array(position)
        if velocity is not None:
            self._velocity = np.array(velocity)
        
        self.network.set_position(self._position, self._velocity)
    
    def shutdown(self):
        """Graceful shutdown"""
        logger.info("QEMWS shutdown initiated")
        
        self.network.shutdown()
        self.metamaterial.stop_scan()
        
        self._initialized = False
        logger.info("QEMWS shutdown complete")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='QEMWS Defense System')
    parser.add_argument('--config', type=str, help='Configuration file path')
    parser.add_argument('--mode', type=str, default='OPERATIONAL',
                       choices=['OPERATIONAL', 'TRAINING', 'TEST'],
                       help='Operating mode')
    parser.add_argument('--demo', action='store_true',
                       help='Run demonstration')
    
    args = parser.parse_args()
    
    # Initialize system
    qemws = QEMWS(config_path=args.config, mode=args.mode)
    
    if args.demo:
        # Run demonstration
        print("\n" + "="*60)
        print("QEMWS - Quantum Electromagnetic Metamaterial Warfare System")
        print("="*60)
        
        # Run update cycles
        for i in range(10):
            result = qemws.update(dt=0.1)
            print(f"\nUpdate {i+1}: {result['tracking']['track_count']} tracks")
        
        # Print status
        status = qemws.get_system_status()
        print("\n" + "="*60)
        print("SYSTEM STATUS")
        print("="*60)
        print(f"Mode: {status['mode']}")
        print(f"Updates: {status['update_count']}")
        print(f"Tracks: {status['subsystems']['tracking']['mtt']['confirmed_tracks']}")
        
        qemws.shutdown()
    else:
        # Interactive mode
        print("QEMWS initialized. Type 'help' for commands.")
        
        while True:
            try:
                cmd = input("QEMWS> ").strip().lower()
                
                if cmd == 'quit' or cmd == 'exit':
                    break
                elif cmd == 'status':
                    print(qemws.get_system_status())
                elif cmd == 'update':
                    result = qemws.update()
                    print(result)
                elif cmd == 'scan':
                    result = qemws.scan_volume()
                    print(result)
                elif cmd == 'dashboard':
                    print(qemws.dashboard.render_text())
                elif cmd == 'help':
                    print("Commands: status, update, scan, dashboard, quit")
                else:
                    print(f"Unknown command: {cmd}")
                    
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"Error: {e}")
        
        qemws.shutdown()


if __name__ == '__main__':
    main()
