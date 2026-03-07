"""
Photoacoustic Engine Core
Main controller for photoacoustic imaging subsystem

Integrates:
- Sensor array management
- Transmission matrix computation
- 3D reconstruction
- Material composition analysis

Reference:
QEMWS Document Section 2.3: "Photoacoustic Engine"
"""

import numpy as np
from dataclasses import dataclass
from typing import Optional, List, Dict, Tuple
import logging

from .sensor_array import PhotoacousticArray, ArrayConfig, ArrayData
from .transmission import TransmissionMatrix, SVDProcessor, TransmissionConfig
from .reconstruction import PhotoacousticReconstructor, VolumeData, ReconstructionConfig

logger = logging.getLogger("QEMWS.Photoacoustic")


@dataclass
class PhotoacousticConfig:
    """Photoacoustic engine configuration"""
    # Array
    n_elements: int = 192
    array_radius_m: float = 0.15
    
    # Reconstruction
    n_voxels: int = 64
    voxel_size_mm: float = 1.0
    
    # Acquisition
    sample_rate_mhz: float = 25.0
    acquisition_duration_us: float = 100.0
    
    # Processing
    speed_of_sound_m_s: float = 343.0
    regularization: float = 1e-4


class PhotoacousticEngine:
    """
    Photoacoustic Imaging Engine
    
    Complete system for photoacoustic imaging including:
    1. 192-element acoustic sensor array
    2. SVD-based absorption recovery
    3. 3D volumetric reconstruction
    4. Material composition analysis
    
    The photoacoustic effect occurs when pulsed laser light
    is absorbed by target materials, causing thermoelastic
    expansion and acoustic wave emission. These waves are
    detected by the sensor array and processed to create
    3D images of internal structure.
    """
    
    def __init__(
        self,
        config: Optional[PhotoacousticConfig] = None,
        system_config: Optional[dict] = None
    ):
        self.config = config or PhotoacousticConfig()
        self.system_config = system_config or {}
        
        # Load from system config
        if system_config and 'photoacoustic_processor' in system_config:
            pa_config = system_config['photoacoustic_processor']
            
            array_cfg = pa_config.get('microphone_array', {})
            self.config.n_elements = array_cfg.get('elements', 192)
            
            freq_range = array_cfg.get('frequency_range_mhz', [1.5, 6.0])
            if isinstance(freq_range, list):
                self.config.sample_rate_mhz = freq_range[1] * 4  # 4x Nyquist
            
            recon = pa_config.get('reconstruction', {})
            self.config.n_voxels = recon.get('voxel_grid', [64, 64, 64])[0] if isinstance(
                recon.get('voxel_grid'), list) else 64
        
        # Initialize subsystems
        array_config = ArrayConfig(
            n_elements=self.config.n_elements,
            radius_m=self.config.array_radius_m,
            sample_rate_mhz=self.config.sample_rate_mhz
        )
        self._sensor_array = PhotoacousticArray(array_config, system_config)
        
        recon_config = ReconstructionConfig(
            n_voxels_x=self.config.n_voxels,
            n_voxels_y=self.config.n_voxels,
            n_voxels_z=self.config.n_voxels,
            voxel_size_mm=self.config.voxel_size_mm,
            regularization=self.config.regularization
        )
        self._reconstructor = PhotoacousticReconstructor(
            self._sensor_array.get_element_positions(),
            recon_config,
            system_config
        )
        
        # Transmission matrix (computed on demand)
        self._transmission_matrix = None
        self._svd_processor = None
        
        # State
        self._active = False
        self._last_volume = None
        
        # Statistics
        self._total_scans = 0
        self._total_reconstructions = 0
        
        logger.info(f"Photoacoustic engine initialized: {self.config.n_elements} elements")
    
    def initialize(self) -> bool:
        """Initialize photoacoustic engine"""
        logger.info("Initializing photoacoustic engine...")
        
        # Initialize sensor array
        if not self._sensor_array.initialize():
            logger.error("Sensor array initialization failed")
            return False
        
        # Precompute reconstruction parameters
        self._reconstructor.precompute(self.config.speed_of_sound_m_s)
        
        self._active = True
        logger.info("Photoacoustic engine initialized")
        return True
    
    def calibrate(self) -> bool:
        """Calibrate photoacoustic system"""
        logger.info("Calibrating photoacoustic engine...")
        
        # Calibrate sensor array
        if not self._sensor_array.calibrate():
            logger.warning("Array calibration incomplete")
        
        # Compute transmission matrix
        self._compute_transmission_matrix()
        
        # Analyze resolution
        resolution = self._reconstructor.analyze_resolution()
        logger.info(f"System resolution: {resolution['resolution_mm']:.2f} mm")
        
        logger.info("Photoacoustic calibration complete")
        return True
    
    def _compute_transmission_matrix(self):
        """Compute transmission matrix and SVD"""
        logger.info("Computing transmission matrix...")
        
        trans_config = TransmissionConfig(
            n_voxels_x=self.config.n_voxels,
            n_voxels_y=self.config.n_voxels,
            n_voxels_z=self.config.n_voxels,
            voxel_size_mm=self.config.voxel_size_mm,
            speed_of_sound_m_s=self.config.speed_of_sound_m_s,
            regularization=self.config.regularization
        )
        
        self._transmission_matrix = TransmissionMatrix(
            self._sensor_array.get_element_positions(),
            trans_config
        )
        self._transmission_matrix.compute()
        
        self._svd_processor = SVDProcessor(
            self._transmission_matrix,
            trans_config
        )
        self._svd_processor.compute_svd()
        
        logger.info("Transmission matrix computed")
    
    def acquire(self) -> ArrayData:
        """
        Acquire photoacoustic data
        
        Returns:
            ArrayData with captured signals
        """
        if not self._active:
            raise RuntimeError("Engine not active")
        
        duration_sec = self.config.acquisition_duration_us * 1e-6
        data = self._sensor_array.capture(duration_sec)
        
        self._total_scans += 1
        
        return data
    
    def acquire_with_laser(
        self,
        laser_position: np.ndarray,
        laser_fluence: float = 10.0  # mJ/cm²
    ) -> ArrayData:
        """
        Acquire data with simulated laser pulse
        
        Args:
            laser_position: Position of laser focus
            laser_fluence: Laser fluence in mJ/cm²
            
        Returns:
            ArrayData with photoacoustic signals
        """
        # Acquire background
        data = self.acquire()
        
        # Generate photoacoustic signal
        # Simple model: signal proportional to absorption and fluence
        signal_duration = 0.000001  # 1 microsecond pulse
        n_signal_samples = int(signal_duration * data.sample_rate_hz)
        
        # Gaussian pulse shape
        t = np.linspace(-2, 2, n_signal_samples)
        signal = np.exp(-t**2) * laser_fluence * 0.01  # Absorption coefficient
        
        # Inject into array data
        self._sensor_array.inject_signal(data, laser_position, signal)
        
        return data
    
    def reconstruct(self, data: ArrayData) -> VolumeData:
        """
        Reconstruct 3D volume from acquired data
        
        Args:
            data: Acquired array data
            
        Returns:
            VolumeData with 3D reconstruction
        """
        volume = self._reconstructor.reconstruct(
            data.samples,
            data.sample_rate_hz
        )
        
        self._last_volume = volume
        self._total_reconstructions += 1
        
        return volume
    
    def full_scan(
        self,
        laser_positions: Optional[List[np.ndarray]] = None
    ) -> VolumeData:
        """
        Perform complete photoacoustic scan
        
        Args:
            laser_positions: Optional list of laser scan positions
            
        Returns:
            VolumeData with reconstructed volume
        """
        if laser_positions is None:
            # Single centered acquisition
            laser_positions = [np.array([0, 0, 0])]
        
        # Acquire and accumulate
        accumulated = None
        
        for pos in laser_positions:
            data = self.acquire_with_laser(pos)
            
            if accumulated is None:
                accumulated = data.samples.copy()
            else:
                accumulated += data.samples
        
        # Average
        accumulated /= len(laser_positions)
        
        # Create combined data
        combined_data = ArrayData(
            samples=accumulated,
            sample_rate_hz=data.sample_rate_hz,
            duration_sec=data.duration_sec,
            timestamp=data.timestamp,
            active_elements=data.active_elements
        )
        
        return self.reconstruct(combined_data)
    
    def analyze_composition(
        self,
        volume: VolumeData,
        threshold: float = 0.5
    ) -> Dict:
        """
        Analyze material composition from volume
        
        Args:
            volume: Reconstructed volume
            threshold: Segmentation threshold
            
        Returns:
            Composition analysis results
        """
        data = volume.data
        
        # Basic statistics
        analysis = {
            'volume_mm3': np.sum(data > threshold) * (volume.voxel_size_mm ** 3),
            'max_absorption': float(np.max(data)),
            'mean_absorption': float(np.mean(data[data > threshold])) if np.any(data > threshold) else 0,
            'centroid_mm': None,
            'bounding_box_mm': None
        }
        
        # Centroid
        if np.any(data > threshold):
            coords = np.where(data > threshold)
            analysis['centroid_mm'] = [
                float(np.mean(coords[i]) * volume.voxel_size_mm + volume.origin[i] * 1000)
                for i in range(3)
            ]
            
            # Bounding box
            analysis['bounding_box_mm'] = {
                'x': [float(np.min(coords[0])) * volume.voxel_size_mm,
                      float(np.max(coords[0])) * volume.voxel_size_mm],
                'y': [float(np.min(coords[1])) * volume.voxel_size_mm,
                      float(np.max(coords[1])) * volume.voxel_size_mm],
                'z': [float(np.min(coords[2])) * volume.voxel_size_mm,
                      float(np.max(coords[2])) * volume.voxel_size_mm]
            }
        
        return analysis
    
    def get_absorption_profile(
        self,
        volume: VolumeData,
        axis: int = 2
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Get 1D absorption profile along axis
        
        Args:
            volume: Reconstructed volume
            axis: Axis to project along
            
        Returns:
            (positions, profile) arrays
        """
        # Mean along other axes
        profile = np.mean(volume.data, axis=tuple(i for i in range(3) if i != axis))
        
        # Position array
        n = len(profile)
        positions = np.arange(n) * volume.voxel_size_mm + volume.origin[axis] * 1000
        
        return positions, profile
    
    def get_slice(
        self,
        volume: VolumeData,
        axis: int,
        position_mm: float
    ) -> np.ndarray:
        """
        Get 2D slice at specified position
        
        Args:
            volume: Volume data
            axis: Slice axis
            position_mm: Position along axis in mm
            
        Returns:
            2D slice array
        """
        # Convert position to index
        idx = int((position_mm - volume.origin[axis] * 1000) / volume.voxel_size_mm)
        idx = np.clip(idx, 0, volume.shape[axis] - 1)
        
        return volume.get_slice(axis, idx)
    
    def get_mip(
        self,
        volume: VolumeData,
        axis: int = 2
    ) -> np.ndarray:
        """
        Get Maximum Intensity Projection
        
        Args:
            volume: Volume data
            axis: Projection axis
            
        Returns:
            2D MIP image
        """
        return volume.get_mip(axis)
    
    def get_3d_data(
        self,
        volume: Optional[VolumeData] = None
    ) -> Dict:
        """
        Get 3D visualization data
        
        Args:
            volume: Volume to visualize (default: last reconstructed)
            
        Returns:
            Dictionary with visualization data
        """
        if volume is None:
            volume = self._last_volume
        
        if volume is None:
            return None
        
        return {
            'data': volume.data.tolist(),
            'shape': volume.shape,
            'voxel_size_mm': volume.voxel_size_mm,
            'origin': volume.origin.tolist(),
            'mip_x': volume.get_mip(0).tolist(),
            'mip_y': volume.get_mip(1).tolist(),
            'mip_z': volume.get_mip(2).tolist()
        }
    
    def get_sensor_positions(self) -> np.ndarray:
        """Get sensor array positions"""
        return self._sensor_array.get_element_positions()
    
    def is_ready(self) -> bool:
        """Check if engine is ready"""
        return self._active and self._sensor_array.is_ready()
    
    def get_status(self) -> dict:
        """Get engine status"""
        return {
            'active': self._active,
            'array_status': self._sensor_array.get_status(),
            'reconstructor_status': self._reconstructor.get_status(),
            'total_scans': self._total_scans,
            'total_reconstructions': self._total_reconstructions,
            'has_volume': self._last_volume is not None
        }
    
    def get_statistics(self) -> dict:
        """Get comprehensive statistics"""
        stats = self.get_status()
        
        if self._svd_processor is not None:
            stats['svd'] = self._svd_processor.get_statistics()
        
        return stats
    
    def shutdown(self):
        """Shutdown photoacoustic engine"""
        self._active = False
        self._sensor_array.shutdown()
        self._last_volume = None
        logger.info("Photoacoustic engine shutdown")
